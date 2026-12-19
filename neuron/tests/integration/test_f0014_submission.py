"""F0014-S0004/S0005/S0006 end to end on a migrated, owned PostgreSQL database:
the trusted submitter's classification, selection and job, and a real content-only
job through the worker (Docling conversion, `ingest` only, no run, zero model calls).

The supervised converter is replaced by an in-process stand-in that calls the same
Docling adapter; process isolation is F0005's proof. Synthetic PDFs only.
"""

from __future__ import annotations

from pathlib import Path
from threading import Event
from typing import Any
from uuid import UUID, uuid4

import pytest
from brain_documents import store as documents
from brain_documents.authority import AuthorityDenied
from brain_documents.classification import Declared
from brain_documents.errors import DocumentReason, DocumentRefused
from brain_domain.principal import PrincipalKind
from brain_ingestion.document_worker import DocumentWorker
from brain_ingestion.submission import declare_package
from brain_jobs.queue import jobs, outbox
from brain_persistence.models import AuditEventRow, ContentArtifact, SemanticInterpretationRun
from brain_testing import fixtures
from brain_testing.documents import (
    COVERAGE_FORM,
    DECLARATIONS,
    ENDORSEMENT,
    GL,
    LOSS_RUN,
    PROPERTY,
    WORKERS_COMP,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[3]
POLICY = ROOT / "planning-mds/security/policies"


import sys  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from f0014_support import (  # type: ignore[import-not-found]  # noqa: E402,F401 - pytest fixtures
    Env,
    InProcessSupervisor,
    database,
    env,
)


def pdf(folder: Path, name: str, text: str) -> Path:
    from f0014_support import pdf as make

    return make(folder, name, text)


def payload(env: Env, job_id: UUID) -> dict[str, Any]:
    with Session(env.engine) as session:
        return session.scalar(select(jobs.c.payload).where(jobs.c.id == str(job_id)))  # type: ignore[return-value]


def test_declarations_select_interpret_and_record_everything(env: Env) -> None:
    result = env.submit(pdf(env.folder, "dec", "Declarations"), Declared(DECLARATIONS, GL))
    assert (result.outcome, result.job_mode) == ("ENQUEUED", "INTERPRET")
    task = payload(env, result.job_id)
    assert task["profile_id"] == "gl-limits-a" and task["pipeline"] == "direct-baseline"
    assert task["document_profile_ref"] == "gl-declarations@1" and task[
        "profile_selection_id"
    ] == str(result.selection_id)
    selection = env.rows(
        "SELECT outcome, job_id, job_mode, extraction_ref, resolved_modules::text FROM document_profile_selection"
    )
    assert selection[0][:4] == ("SELECTED", result.job_id, "INTERPRET", "gl-limits-a@1")
    assert "general-liability" in selection[0][4]
    classification = env.rows(
        "SELECT document_kind, basis, declared_by, attributed_to FROM document_classification"
    )
    assert classification == [(DECLARATIONS, "DECLARED", env.actor, env.operator)]
    with Session(env.engine) as session:
        events = session.scalars(
            select(AuditEventRow.event_type).where(AuditEventRow.event_type.like("document_%"))
        ).all()
        decisions = sorted(
            session.scalars(
                select(AuditEventRow.action).where(
                    AuditEventRow.event_type == "authorization_decision"
                )
            ).all()
        )
    assert sorted(e or "" for e in events) == [
        "document_classification_declared",
        "document_profile_selection",
    ]
    assert decisions == ["ingest", "interpret"]


def test_resubmission_is_idempotent_and_changes_need_a_reason(env: Env) -> None:
    path = pdf(env.folder, "dec", "Declarations")
    first = env.submit(path, Declared(DECLARATIONS, GL))
    again = env.submit(path, Declared(DECLARATIONS, GL))
    assert again.job_id == first.job_id and again.selection_id is None
    assert env.count(jobs) == 1
    assert env.rows("SELECT count(*) FROM document_classification") == [(1,)]
    assert env.rows("SELECT count(*) FROM document_profile_selection") == [(1,)]
    with pytest.raises(DocumentRefused, match=DocumentReason.CHANGE_REASON_REQUIRED.value):
        env.submit(path, Declared(ENDORSEMENT, GL, "iso:form-number:CG 20 10"))
    assert env.rows("SELECT count(*) FROM document_classification") == [(1,)]
    corrected = env.submit(
        path,
        Declared(ENDORSEMENT, GL, "iso:form-number:CG 20 10"),
        correction=True,
        change_reason="corrected",
        rationale="the page is an endorsement",
    )
    assert corrected.outcome == "CORRECTED" and corrected.job_id is None
    assert env.count(jobs) == 1  # A5: a correction alone enqueues nothing
    chain = env.rows(
        "SELECT supersedes IS NULL, change_reason FROM document_classification ORDER BY recorded_at"
    )
    assert chain == [(True, None), (False, "corrected")]
    # The earlier job keeps its selection and classification (S0004 AC5).
    assert payload(env, first.job_id)["document_profile_ref"] == "gl-declarations@1"
    # A new submission uses the corrected classification.
    later = env.submit(path, Declared(ENDORSEMENT, GL, "iso:form-number:CG 20 10"))
    assert later.job_mode == "CONTENT_ONLY" and later.job_id != first.job_id


def test_refusals_record_selection_or_nothing(env: Env) -> None:
    rejected = env.submit(
        pdf(env.folder, "prop-end", "Endorsement"),
        Declared(ENDORSEMENT, PROPERTY, "iso:form-number:CP 10 30"),
    )
    assert (rejected.outcome, rejected.reason, rejected.job_id) == ("REJECTED", "NO_PROFILE", None)
    assert env.count(jobs) == 0
    assert env.rows("SELECT outcome, reason FROM document_profile_selection") == [
        ("REJECTED", "NO_PROFILE")
    ]
    for declared, reason in (
        (Declared(None, GL), DocumentReason.DOCUMENT_KIND_REQUIRED),
        (Declared(COVERAGE_FORM, GL), DocumentReason.FORM_IDENTIFIER_REQUIRED),
        (
            Declared("insurance.document-kind.binder", GL),
            DocumentReason.CLASSIFICATION_CODE_UNKNOWN,
        ),
    ):
        with pytest.raises(DocumentRefused, match=reason.value):
            env.submit(pdf(env.folder, reason.value, reason.value), declared)
    # NO_ACTIVE_RELEASE: another KB with the grant but no activation records no classification.
    other = uuid4()
    with Session(env.engine) as session, session.begin():
        fixtures.seed_scope(session, env.tenant, other)
        fixtures.seed_grant(session, env.actor, env.tenant, other, "ServicePrincipal")
    none = env.submit(pdf(env.folder, "kb2", "Declarations"), Declared(DECLARATIONS, GL), kb=other)
    assert (none.outcome, none.reason) == ("REJECTED", "NO_ACTIVE_RELEASE")
    assert env.rows(
        "SELECT count(*) FROM document_classification WHERE knowledge_base_id = %s", other
    ) == [(0,)]
    assert env.rows(
        "SELECT reason_code FROM audit_event WHERE event_type = 'document_profile_selection' AND reason_code = 'NO_ACTIVE_RELEASE'"
    ) == [("NO_ACTIVE_RELEASE",)]
    # A principal without submission authority is refused generically.
    with Session(env.engine) as session, session.begin():
        stranger = fixtures.seed_principal(
            session, issuer="local", subject=f"stranger-{uuid4()}", kind=PrincipalKind.SERVICE
        )
    with pytest.raises(PermissionError):
        env.submit(
            pdf(env.folder, "stranger", "Declarations"),
            Declared(DECLARATIONS, GL),
            actor=stranger.id,
        )
    assert env.rows(
        "SELECT count(*) FROM document_classification WHERE declared_by = %s", stranger.id
    ) == [(0,)]


def test_loss_run_module_sets(env: Env) -> None:
    cases = {
        PROPERTY: {"loss-run", "loss-run-property"},
        WORKERS_COMP: {"loss-run", "loss-run-casualty", "loss-run-workers-comp"},
        GL: {"loss-run", "loss-run-casualty"},
    }
    for lob, expected in cases.items():
        result = env.submit(
            pdf(env.folder, f"lr-{lob}", f"Loss run {lob}"), Declared(LOSS_RUN, lob)
        )
        assert result.job_mode == "CONTENT_ONLY"
        (modules,) = env.rows(
            "SELECT resolved_modules FROM document_profile_selection WHERE id = %s",
            result.selection_id,
        )[0]
        assert {m for m in modules if m.startswith("loss-run")} == expected
        task = payload(env, result.job_id)
        assert (
            task["job_mode"] == "content-only"
            and "profile_id" not in task
            and "pipeline" not in task
        )


def test_content_only_job_retains_content_without_a_run(env: Env) -> None:
    result = env.submit(
        pdf(env.folder, "cg", "CG 00 01 Commercial General Liability Coverage Form"),
        Declared(COVERAGE_FORM, GL, "iso:form-number:CG 00 01"),
    )
    with Session(env.engine) as session:
        decisions_before = session.scalar(
            select(func.count())
            .select_from(AuditEventRow)
            .where(AuditEventRow.action == "interpret")
        )
    models: list[str] = []
    supervisor = InProcessSupervisor()

    def no_model(_: Event) -> Any:
        models.append("client")
        raise AssertionError("a content-only job must not create a model client")

    def load_selection(selection_id: UUID) -> Any:
        with Session(env.engine) as session:
            return documents.selection_binding(session, selection_id)

    worker = DocumentWorker(
        queue=env.queue,
        store=env.store,
        authorize_for_job=env.authorization.for_job,
        client_factory=no_model,
        publish_content=env.publisher.publish_manifest,
        load_accepted=env.access.resolve,
        supervisor=supervisor,
        load_selection=load_selection,
    )
    assert worker.run_one() is True, worker.last_reason
    assert worker.last_reason is None
    assert supervisor.conversions == 1 and models == []
    with Session(env.engine) as session:
        state = session.scalar(select(jobs.c.state).where(jobs.c.id == str(result.job_id)))
        artifact = session.get(ContentArtifact, result.artifact_id)
        runs = session.scalar(select(func.count()).select_from(SemanticInterpretationRun))
        delivered = session.scalar(select(func.count()).select_from(outbox))
        interprets = session.scalar(
            select(func.count())
            .select_from(AuditEventRow)
            .where(AuditEventRow.action == "interpret")
        )
    assert state == "complete" and artifact is not None and runs == 0 and delivered == 0
    assert interprets == decisions_before == 0  # ingest-only authority, never interpret
    # A resubmission of the same bytes and classification reuses the retained artifact.
    again = env.submit(
        env.folder / "cg.pdf", Declared(COVERAGE_FORM, GL, "iso:form-number:CG 00 01")
    )
    assert again.job_id == result.job_id and again.artifact_id == result.artifact_id


def test_package_declaration_from_fresh_submissions(env: Env) -> None:
    dec = env.submit(pdf(env.folder, "dec", "Declarations"), Declared(DECLARATIONS, GL))
    cg = env.submit(
        pdf(env.folder, "cg", "CG 00 01"), Declared(COVERAGE_FORM, GL, "iso:form-number:CG 00 01")
    )
    with pytest.raises(DocumentRefused, match=DocumentReason.PACKAGE_MEMBERS_REQUIRED.value):
        declare_package(
            env.engine,
            env.authorization,
            tenant_id=env.tenant,
            knowledge_base_id=env.kb,
            actor_id=env.actor,
            package_profile="gl-policy-package",
            policy_identifier="naic:policy-number:P1",
            term_start=__import__("datetime").date(2026, 1, 1),
            term_end=__import__("datetime").date(2027, 1, 1),
            members=[],
        )
    with pytest.raises(AuthorityDenied):
        declare_package(
            env.engine,
            env.authorization,
            tenant_id=env.tenant,
            knowledge_base_id=env.kb,
            actor_id=env.actor,
            package_profile="gl-policy-package",
            policy_identifier="naic:policy-number:P1",
            term_start=__import__("datetime").date(2026, 1, 1),
            term_end=__import__("datetime").date(2027, 1, 1),
            members=[dec.artifact_id, uuid4()],
        )
    recorded = declare_package(
        env.engine,
        env.authorization,
        tenant_id=env.tenant,
        knowledge_base_id=env.kb,
        actor_id=env.actor,
        package_profile="gl-policy-package",
        policy_identifier="naic:policy-number:P1",
        term_start=__import__("datetime").date(2026, 1, 1),
        term_end=__import__("datetime").date(2027, 1, 1),
        members=[dec.artifact_id, cg.artifact_id],
    )
    assert recorded.result is not None and recorded.result.state == "UNDETERMINED"
    processing = {p["artifact_id"]: p["status"] for p in recorded.result.processing}
    assert processing == {
        str(dec.artifact_id): "NOT_PROCESSED",
        str(cg.artifact_id): "NOT_INTERPRETED",
    }
    assert env.rows(
        "SELECT event_type FROM audit_event WHERE event_type = 'document_package_declared'"
    ) == [("document_package_declared",)]
