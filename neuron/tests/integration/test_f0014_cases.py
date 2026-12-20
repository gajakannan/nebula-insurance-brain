"""F0014-S0008 AC1/AC2: the profile and package cases on PostgreSQL.

Run through `scripts/validation/f0014_profile_cases.py`; each test is one named
case set and fails with the case name. Every package member is submitted fresh
through the trusted entry point. The declarations interpretation uses a recorded
model answer; schedule entries and coverage triggers are synthetic assertions
admitted through the F0006 admission service on a synthetic or imported run, in
this owned database only (A9). Nothing here is a holdout or a real document.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from brain_documents.authority import AuthorityDenied
from brain_documents.classification import Declared
from brain_documents.errors import DocumentReason, DocumentRefused
from brain_ingestion.submission import declare_package, recompute_package
from brain_persistence.document_models import DocumentProfileRow
from brain_testing import fixtures
from brain_testing.documents import (
    COVERAGE_FORM,
    DECLARATIONS,
    ENDORSEMENT,
    FORMS_SCHEDULE,
    GL,
    LOSS_RUN,
    PROPERTY,
    WORKERS_COMP,
    seed_documents_release,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from f0014_support import (  # type: ignore[import-not-found]  # noqa: E402,F401
    Env,
    database,
    make_env,
    pdf,
)

FACT_TABLES = ("fact_slot", "canonical_fact_version", "canonical_commit", "canonical_fact_change")
OCCURRENCE = {"type": "code", "value": "insurance.coverage-trigger.occurrence"}
CLAIMS_MADE = {"type": "code", "value": "insurance.coverage-trigger.claims-made"}


def form(value: str, scheme: str = "iso") -> dict[str, str]:
    return {
        "type": "identifier",
        "scheme": scheme,
        "identifier_type": "form-number",
        "value": value,
    }


def counts(env: Env, tables: tuple[str, ...]) -> dict[str, int]:
    return {t: env.rows(f"SELECT count(*) FROM {t}")[0][0] for t in tables}


def audit_types(env: Env) -> list[str]:
    return [
        r[0]
        for r in env.rows(
            "SELECT event_type FROM audit_event WHERE event_type LIKE 'document_%%' ORDER BY occurred_at, id"
        )
    ]


def package(env: Env, members: list[Any], policy: str) -> Any:
    return declare_package(
        env.engine,
        env.authorization,
        tenant_id=env.tenant,
        knowledge_base_id=env.kb,
        actor_id=env.actor,
        package_profile="gl-policy-package",
        policy_identifier=f"naic:policy-number:{policy}",
        term_start=date(2026, 1, 1),
        term_end=date(2027, 1, 1),
        members=[m.artifact_id for m in members],
    )


def latest(env: Env, package_id: Any) -> tuple[str, list[dict[str, Any]], str]:
    ((state, components, cause),) = env.rows(
        "SELECT state, components, cause FROM package_completeness_result WHERE package_id = %s "
        "ORDER BY sequence DESC LIMIT 1",
        package_id,
    )
    return state, components, cause


@pytest.fixture
def v2env(database: Any, tmp_path: Path) -> Env:
    return make_env(database, tmp_path, v2=True)


def test_ac1_selection_cases(database: Any, tmp_path: Path) -> None:
    env = make_env(database, tmp_path)
    # GL declarations: INTERPRET under gl-limits-a.
    dec = env.submit(
        pdf(env.folder, "dec", "GL DECLARATIONS", "Each Occurrence Limit $1,000,000"),
        Declared(DECLARATIONS, GL),
    )
    assert (dec.outcome, dec.job_mode) == ("ENQUEUED", "INTERPRET"), (
        "case: gl-declarations-selection"
    )
    # Loss runs: property vs casualty (section 7) and casualty with workers comp (section 83).
    loss = {
        lob: env.submit(
            pdf(env.folder, f"lr-{n}", f"LOSS RUN {n}", "Claim 0001 closed"),
            Declared(LOSS_RUN, lob),
        )
        for n, lob in (("p", PROPERTY), ("c", GL), ("w", WORKERS_COMP))
    }
    modules = {
        lob: set(
            env.rows(
                "SELECT resolved_modules FROM document_profile_selection WHERE id = %s",
                r.selection_id,
            )[0][0]
        )
        for lob, r in loss.items()
    }
    assert {m for m in modules[PROPERTY] if m.startswith("loss-run")} == {
        "loss-run",
        "loss-run-property",
    }, "case: property-loss-run"
    assert {m for m in modules[GL] if m.startswith("loss-run")} == {
        "loss-run",
        "loss-run-casualty",
    }, "case: casualty-loss-run"
    assert {m for m in modules[WORKERS_COMP] if m.startswith("loss-run")} == {
        "loss-run",
        "loss-run-casualty",
        "loss-run-workers-comp",
    }, "case: casualty-workers-comp"
    env.drain()
    for lob, result in loss.items():
        assert result.job_mode == "CONTENT_ONLY" and env.run_for(result.artifact_id) is None, (
            f"case: loss-run-retained {lob}"
        )
        assert env.rows(
            "SELECT count(*) FROM content_artifact WHERE id = %s", result.artifact_id
        ) == [(1,)]
    run_id = env.run_for(dec.artifact_id)
    assert run_id is not None, "case: gl-declarations-interpreted"
    ((bound,),) = env.rows(
        "SELECT document_profile_selection_id FROM semantic_interpretation_run WHERE id = %s",
        run_id,
    )
    assert bound == dec.selection_id, "case: run-records-selection"
    assert len(env.model_calls) >= 1 and env.supervisor.conversions == 4
    # Refusals.
    no_profile = env.submit(
        pdf(env.folder, "pe", "PROPERTY ENDORSEMENT"),
        Declared(ENDORSEMENT, PROPERTY, "iso:form-number:CP 10 30"),
    )
    assert (no_profile.outcome, no_profile.reason) == ("REJECTED", "NO_PROFILE"), "case: no-profile"
    other, twin_kb = uuid4(), uuid4()
    with Session(env.engine) as session, session.begin():
        for kb in (other, twin_kb):
            fixtures.seed_scope(session, env.tenant, kb)
            fixtures.seed_grant(session, env.actor, env.tenant, kb, "ServicePrincipal")
        release = seed_documents_release(session, env.tenant, twin_kb, env.actor)
        gl_dec = session.scalars(
            select(DocumentProfileRow).where(
                DocumentProfileRow.knowledge_base_id == twin_kb,
                DocumentProfileRow.profile_id == "gl-declarations",
            )
        ).one()
        # Synthetic overlap the compiler refuses: only a direct seed can create it.
        session.add(
            DocumentProfileRow(
                id=uuid4(),
                tenant_id=env.tenant,
                knowledge_base_id=twin_kb,
                release_id=release,
                profile_id="gl-declarations-twin",
                version=1,
                kind="document",
                digest="0" * 64,
                normalized=gl_dec.normalized,
                created_at=gl_dec.created_at,
            )
        )
    none = env.submit(
        pdf(env.folder, "nar", "GL DECLARATIONS B"), Declared(DECLARATIONS, GL), kb=other
    )
    assert (none.outcome, none.reason) == ("REJECTED", "NO_ACTIVE_RELEASE"), (
        "case: no-active-release"
    )
    twin = env.submit(
        pdf(env.folder, "amb", "GL DECLARATIONS C"), Declared(DECLARATIONS, GL), kb=twin_kb
    )
    assert (twin.outcome, twin.reason) == ("REJECTED", "AMBIGUOUS_PROFILE"), (
        "case: ambiguous-profile"
    )
    # A correction leaves the earlier run's selection unchanged and enqueues nothing.
    jobs_before = env.rows("SELECT count(*) FROM document_job")[0][0]
    corrected = env.submit(
        env.folder / "dec.pdf",
        Declared(ENDORSEMENT, GL, "iso:form-number:CG 20 10"),
        correction=True,
        change_reason="corrected",
        rationale="synthetic misfile",
    )
    assert corrected.outcome == "CORRECTED", "case: correction"
    assert env.rows(
        "SELECT document_profile_selection_id FROM semantic_interpretation_run WHERE id = %s",
        run_id,
    ) == [(dec.selection_id,)], "case: correction-keeps-run-selection"
    assert env.rows("SELECT count(*) FROM document_job")[0][0] == jobs_before
    events = audit_types(env)
    assert (
        events.count("document_classification_declared") == 5 + 1
    )  # 4 accepted + NO_PROFILE + AMBIGUOUS
    assert (
        events.count("document_profile_selection") == 4 + 3
        and "document_classification_corrected" in events
    )


def test_ac2_package_cases(v2env: Env) -> None:
    env = v2env
    submit = env.submit
    dec = submit(
        pdf(env.folder, "dec", "GL DECLARATIONS", "Coverage trigger occurrence"),
        Declared(DECLARATIONS, GL),
    )
    dec2 = submit(
        pdf(
            env.folder,
            "dec2",
            "GL DECLARATIONS AMENDED",
            "Coverage trigger occurrence and claims made",
        ),
        Declared(DECLARATIONS, GL),
    )
    cg = submit(
        pdf(env.folder, "cg", "CG 00 01 COMMERCIAL GENERAL LIABILITY COVERAGE FORM"),
        Declared(COVERAGE_FORM, GL, "iso:form-number:CG 00 01"),
    )
    sched = submit(
        pdf(env.folder, "sched", "FORMS SCHEDULE", "CG 00 01", "EX-ERP-01 04 13"),
        Declared(FORMS_SCHEDULE, GL),
    )
    sched2 = submit(
        pdf(env.folder, "sched2", "FORMS SCHEDULE PENDING", "CG 00 01"),
        Declared(FORMS_SCHEDULE, GL),
    )
    erp = submit(
        pdf(env.folder, "erp", "EX-ERP-01 EXTENDED REPORTING ENDORSEMENT"),
        Declared(ENDORSEMENT, GL, "iso:form-number:EX-ERP-01", "04 13"),
    )
    assert [m.job_mode for m in (dec, dec2, cg, sched, sched2, erp)] == ["INTERPRET"] * 2 + [
        "CONTENT_ONLY"
    ] * 4
    env.drain()
    facts_before = counts(env, FACT_TABLES)
    ex_own = package(env, [dec, cg, sched], "EX-OWN-002")
    complete = package(env, [dec, cg, sched, erp], "COMPLETE-1")
    pending = package(env, [dec, cg, sched2], "UNDETERMINED-1")
    conflict = package(env, [dec2, cg], "CONFLICT-1")
    assert latest(env, ex_own.package_id)[0] == "UNDETERMINED", "case: before-schedule-processing"
    # Synthetic triggers on the imported declarations runs, and a synthetic COMPLETE
    # schedule run with its entries, all through the admission service (A9).
    env.admit(
        dec.artifact_id,
        env.run_for(dec.artifact_id),
        [[("ins:coverageTrigger@v1", OCCURRENCE, "Coverage trigger occurrence")]],
    )
    env.admit(
        dec2.artifact_id,
        env.run_for(dec2.artifact_id),
        [
            [("ins:coverageTrigger@v1", OCCURRENCE, "Coverage trigger occurrence")],
            [("ins:coverageTrigger@v1", CLAIMS_MADE, "claims made")],
        ],
    )
    schedule_run = env.synthetic_run(sched.artifact_id)
    env.admit(
        sched.artifact_id,
        schedule_run,
        [
            [("ins:formIdentifier@v1", form("CG 00 01"), "CG 00 01")],
            [
                ("ins:formIdentifier@v1", form("EX-ERP-01"), "EX-ERP-01"),
                ("ins:formEdition@v1", {"type": "text", "value": "04 13"}, "04 13"),
            ],
        ],
    )
    for recorded in (ex_own, complete, pending, conflict):
        recompute_package(
            env.engine,
            env.authorization,
            tenant_id=env.tenant,
            knowledge_base_id=env.kb,
            actor_id=env.actor,
            package_id=recorded.package_id,
        )
    state, components, _ = latest(env, ex_own.package_id)
    missing = [c for c in components if c["status"] == "MISSING"]
    assert state == "INCOMPLETE" and [c["expected"]["form"]["value"] for c in missing] == [
        "EX-ERP-01"
    ], "case: EX-OWN-002"
    assert latest(env, complete.package_id)[0] == "COMPLETE", "case: complete-package"
    state, components, _ = latest(env, pending.package_id)
    assert state == "UNDETERMINED" and any(
        c.get("reason") == "SCHEDULE_NOT_PROCESSED" for c in components
    ), "case: unprocessed-schedule"
    state, components, _ = latest(env, conflict.package_id)
    assert state == "UNDETERMINED" and any(
        c.get("reason") == "COVERAGE_TRIGGER_CONFLICT" for c in components
    ), "case: trigger-conflict"
    # D5: a correction turns COMPLETE into INCOMPLETE in its own transaction; history kept.
    corrected = submit(
        env.folder / "erp.pdf",
        Declared(LOSS_RUN, GL),
        correction=True,
        change_reason="corrected",
        rationale="synthetic: the endorsement was a loss run",
    )
    assert complete.package_id in corrected.recomputed_packages, "case: correction-recompute"
    state, _, cause = latest(env, complete.package_id)
    assert (state, cause) == ("INCOMPLETE", "classification_corrected"), (
        "case: complete-to-incomplete"
    )
    assert ("COMPLETE",) in env.rows(
        "SELECT state FROM package_completeness_result WHERE package_id = %s", complete.package_id
    )
    # D6, D8 refusals write nothing.
    packages_before = env.rows("SELECT count(*) FROM document_package")[0][0]
    with pytest.raises(DocumentRefused, match=DocumentReason.DECLARATIONS_MEMBER_DUPLICATE.value):
        package(env, [dec, dec2], "DUPLICATE-1")
    with pytest.raises(DocumentRefused, match=DocumentReason.PACKAGE_MEMBERS_REQUIRED.value):
        package(env, [], "EMPTY-1")
    with pytest.raises(AuthorityDenied):
        declare_package(
            env.engine,
            env.authorization,
            tenant_id=env.tenant,
            knowledge_base_id=env.kb,
            actor_id=env.actor,
            package_profile="gl-policy-package",
            policy_identifier="naic:policy-number:X",
            term_start=date(2026, 1, 1),
            term_end=date(2027, 1, 1),
            members=[uuid4()],
        )
    assert env.rows("SELECT count(*) FROM document_package")[0][0] == packages_before
    # A10: no FactSlot answer, canonical fact or negative fact from completeness.
    assert counts(env, FACT_TABLES) == facts_before, "case: no-negative-fact"
