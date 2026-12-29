"""F0014 on PostgreSQL: release install/activation (S0003 AC5-AC7), declared
classification (S0004), selection (S0005), packages (S0006) and the read routes
(S0007). Every persistence assertion is a fresh query; synthetic data only.
"""

from __future__ import annotations

import copy
import threading
from datetime import date
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from brain_documents import packages
from brain_documents import store as documents
from brain_documents.authority import AuthorityDenied
from brain_documents.errors import DocumentReason, DocumentRefused
from brain_documents.selection import choose
from brain_domain.ontology import OntologyReason, OntologyRefused
from brain_security.execution import AuthorizationDenied
from engine.tests.fixtures import documents as dx
from engine.tests.fixtures import ontology as fx
from engine.tests.fixtures.factslots.harness import _clean_fact_tables, database
from sqlalchemy.orm import Session

docs_world = dx.docs_world
__all__ = ["_clean_fact_tables", "database"]
FACT_TABLES = ("fact_slot", "canonical_fact_version", "canonical_commit", "canonical_fact_change")


def refused(reason: DocumentReason):  # type: ignore[no-untyped-def]
    return pytest.raises(DocumentRefused, match=reason.value)


# --- S0003 AC5-AC7 ------------------------------------------------------------------


async def test_s0003_ac5_install_writes_profiles_activation_needs_review(docs_world: Any) -> None:
    w = docs_world
    for release in (fx.foundation(), dx.gl()):
        await w.install_release(release)
        _, review = await w.approve(release)
        await w.activate(release, review)
    result = await w.install_release(dx.docs())
    assert result.status == "installed"
    assert w.scalar("SELECT count(*) FROM document_profile") == 7
    assert sorted(
        r[0] for r in w.rows("SELECT profile_id || '@' || version FROM document_profile")
    ) == sorted(p["ref"] for p in dx.profiles_lock()["profiles"])
    again = await w.install_release(dx.docs())
    assert (
        again.status == "already_installed"
        and w.scalar("SELECT count(*) FROM document_profile") == 7
    )
    # The ServicePrincipal cannot activate; nor can a steward without a reviewed report.
    with pytest.raises((AuthorizationDenied, OntologyRefused)):
        await w.run(
            lambda s: s.activate(w.service, w.a.scope, dx.docs().ref, uuid4(), trace_id="t")
        )
    with pytest.raises(OntologyRefused):
        await w.run(
            lambda s: s.activate(w.steward, w.a.scope, dx.docs().ref, uuid4(), trace_id="t")
        )
    report, review = await w.approve(dx.docs())
    assert [p["change"] for p in report.report["profiles"]] == ["added"] * 7
    await w.activate(dx.docs(), review)
    events = {
        e[0]
        for e in w.rows(
            "SELECT event_type FROM audit_event WHERE event_type LIKE 'ontology_release_%%'"
        )
    }
    assert {
        "ontology_release_install",
        "ontology_release_report",
        "ontology_release_review",
        "ontology_release_activate",
    } <= events
    with Session(w.sync_engine) as session:
        active = documents.active_release(session, w.a.scope)
        assert active is not None and active.release_ref == dx.docs().ref


async def test_s0003_install_refuses_a_tampered_profiles_lock(docs_world: Any) -> None:
    w = docs_world
    for release in (fx.foundation(), dx.gl()):
        await w.install_release(release)
    release = dx.docs()
    lock = dx.profiles_lock()
    tampered = copy.deepcopy(lock)
    tampered["profiles"][0]["normalized"]["profile"]["label"] = "tampered"
    async with w.ontology() as service:
        with pytest.raises(OntologyRefused) as refusal:
            await service.install(
                w.service,
                w.a.scope,
                release.manifest,
                release.normalized,
                trace_id="t",
                profiles=tampered,
            )
        assert refusal.value.reason == OntologyReason.MANIFEST_DIGEST_MISMATCH
    async with w.ontology() as service:
        with pytest.raises(OntologyRefused):
            await service.install(
                w.service, w.a.scope, release.manifest, release.normalized, trace_id="t"
            )
    assert (
        w.scalar("SELECT count(*) FROM ontology_release WHERE release_ref = %s", release.ref) == 0
    )
    assert w.scalar("SELECT count(*) FROM document_profile") == 0


async def test_s0003_ac6_ac7_eligibility_follows_the_active_release(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    artifact = w.artifact(w.a)
    w.declare(artifact, dx.DECLARATIONS, dx.GL)
    first = w.select(artifact, dx.DECLARATIONS, dx.GL, job_id=uuid4())
    assert first.outcome == "SELECTED" and first.profile.ref == "gl-declarations@1"
    # KB B and tenant U have no activation, so nothing is eligible there.
    with Session(w.sync_engine) as session:
        assert documents.active_release(session, w.b.scope) is None
        assert choose(None, [], {}).reason == DocumentReason.NO_ACTIVE_RELEASE
    # Roll back to insurance-gl@1: its release carries no profiles.
    await w.run(lambda s: s.rollback(w.steward, w.a.scope, dx.gl().ref, trace_id="t"))
    with Session(w.sync_engine) as session:
        active = documents.active_release(session, w.a.scope)
        assert active is not None and active.release_ref == dx.gl().ref
        assert documents.release_profiles(session, w.a.scope, active.release_id) == []
    assert w.select(artifact, dx.DECLARATIONS, dx.GL).reason == DocumentReason.NO_PROFILE
    # A6: the earlier selection, its profile and release stay readable and unchanged.
    rows = w.rows(
        "SELECT s.outcome, p.profile_id, r.release_ref FROM document_profile_selection s "
        "JOIN document_profile p ON p.id = s.profile_row_id JOIN ontology_release r ON r.id = s.release_id"
    )
    assert rows == [("SELECTED", "gl-declarations", dx.docs().ref)]


# --- S0004 ---------------------------------------------------------------------------


async def test_s0004_ac1_ac7_declaration_is_recorded_and_audited(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    artifact = w.artifact(w.a)
    outcome, _ = w.declare(
        artifact, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01", edition="04 13"
    )
    row = w.rows(
        "SELECT document_kind, line_of_business, form_identifier->>'value', form_edition, basis, declared_by, "
        "attributed_to, supersedes FROM document_classification WHERE artifact_id = %s",
        artifact,
    )
    assert row == [
        (dx.COVERAGE_FORM, dx.GL, "CG 00 01", "04 13", "DECLARED", w.service.id, w.steward.id, None)
    ]
    events = w.audit_events("document_classification_declared")
    assert len(events) == 1 and str(outcome.row.id) in events[0][2]
    # Identical resubmission records nothing.
    again, _ = w.declare(
        artifact, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01", edition="04 13"
    )
    assert not again.created and w.scalar("SELECT count(*) FROM document_classification") == 1


async def test_s0004_ac2_ac3_refusals_write_nothing(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    artifact = w.artifact(w.a)
    with refused(DocumentReason.DOCUMENT_KIND_REQUIRED):
        w.declare(artifact, None)
    for kind in (dx.COVERAGE_FORM, dx.ENDORSEMENT):
        with refused(DocumentReason.FORM_IDENTIFIER_REQUIRED):
            w.declare(artifact, kind, dx.GL)
    with refused(DocumentReason.CLASSIFICATION_CODE_UNKNOWN):
        w.declare(artifact, "insurance.document-kind.binder", dx.GL)
    with refused(DocumentReason.CLASSIFICATION_CODE_UNKNOWN):
        w.declare(artifact, dx.DECLARATIONS, "insurance.line-of-business.marine")
    with refused(DocumentReason.FORM_IDENTIFIER_INVALID):
        w.declare(artifact, dx.ENDORSEMENT, dx.GL, form="no-colons")
    assert w.scalar("SELECT count(*) FROM document_classification") == 0


async def test_s0004_ac3_key_without_a_profile_is_unsupported(docs_world: Any) -> None:
    w = docs_world
    for release in (fx.foundation(), dx.gl()):
        await w.install_release(release)
        _, review = await w.approve(release)
        await w.activate(release, review)
    from brain_documents.classification import Declared, check_codes

    with Session(w.sync_engine) as session:
        active = documents.active_release(session, w.a.scope)
        codes = documents.release_codes(session, w.a.scope, active.release_id)
        with refused(DocumentReason.CLASSIFICATION_KEY_UNSUPPORTED):
            check_codes(Declared(dx.DECLARATIONS), codes, [])


async def test_s0004_ac4_ac5_correction_supersedes_and_recomputes(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg, outsider = w.artifact(w.a), w.artifact(w.a), w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    first, _ = w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    w.declare(outsider, dx.ENDORSEMENT, dx.GL, form="iso:form-number:CG 20 10")
    pkg = w.package([dec, cg])
    with refused(DocumentReason.CHANGE_REASON_REQUIRED):
        w.declare(cg, dx.ENDORSEMENT, dx.GL, form="iso:form-number:CG 00 01")
    with refused(DocumentReason.CHANGE_REASON_REQUIRED):
        w.declare(
            cg,
            dx.ENDORSEMENT,
            dx.GL,
            form="iso:form-number:CG 00 01",
            change_reason="corrected",
            rationale=" ",
        )
    corrected, results = w.declare(
        cg,
        dx.LOSS_RUN,
        dx.GL,
        change_reason="corrected",
        rationale="operator misfiled the form",
        correction=True,
    )
    assert corrected.corrected and corrected.row.supersedes == first.row.id
    assert [r.package_id for r in results] == [pkg.package_id]
    history = w.rows(
        "SELECT id, supersedes, change_reason FROM document_classification WHERE artifact_id = %s ORDER BY recorded_at",
        cg,
    )
    assert history == [(first.row.id, None, None), (corrected.row.id, first.row.id, "corrected")]
    assert w.results(pkg.package_id)[-1][2:] == ("classification_corrected", corrected.row.id)
    # A correction of a non-member records no completeness result.
    _, none = w.declare(
        outsider,
        dx.ENDORSEMENT,
        dx.GL,
        form="iso:form-number:CG 20 11",
        change_reason="corrected",
        rationale="typo",
        correction=True,
    )
    assert none == []
    assert (
        w.audit_events("document_classification_corrected")
        and w.scalar("SELECT count(*) FROM document_job") == 0
    )  # A5: nothing is enqueued by a correction


async def test_s0004_concurrent_corrections_serialize(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    artifact = w.artifact(w.a)
    w.declare(artifact, dx.ENDORSEMENT, dx.GL, form="iso:form-number:A")
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []

    def correct(value: str) -> None:
        try:
            barrier.wait()
            w.declare(
                artifact,
                dx.ENDORSEMENT,
                dx.GL,
                form=f"iso:form-number:{value}",
                change_reason="corrected",
                rationale=f"set {value}",
                correction=True,
            )
        except BaseException as exc:  # noqa: BLE001 - collected for the assertion
            errors.append(exc)

    threads = [threading.Thread(target=correct, args=(v,)) for v in ("B", "C")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    chain = w.rows(
        "SELECT id, supersedes FROM document_classification WHERE artifact_id = %s", artifact
    )
    assert len(chain) == 3
    parents = {s for _, s in chain if s is not None}
    assert len(parents) == 2  # a single chain: exactly one supersedes the other, none lost


async def test_s0004_ac6_cross_scope_declaration_is_refused(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    artifact_b = w.artifact(w.b)
    decision = w.ingest(w.service, w.a, artifact_b)
    assert not decision.allowed
    assert w.scalar("SELECT count(*) FROM document_classification") == 0


@pytest.mark.parametrize("table", dx.F0014_TABLES)
async def test_f0014_rows_are_append_only(docs_world: Any, table: str) -> None:
    w = docs_world
    await w.ready()
    a = w.artifact(w.a)
    w.declare(a, dx.DECLARATIONS, dx.GL)
    w.select(a, dx.DECLARATIONS, dx.GL, job_id=uuid4())
    w.package([a])
    for statement in (
        f"UPDATE {table} SET tenant_id = tenant_id",
        f"DELETE FROM {table}",
        f"TRUNCATE {table} CASCADE",
    ):
        with psycopg.connect(w.url) as connection, pytest.raises(psycopg.errors.CheckViolation):
            connection.execute(statement)
    assert w.scalar(f"SELECT count(*) FROM {table}") >= 1


# --- S0005 ---------------------------------------------------------------------------


async def test_s0005_selection_outcomes_and_module_sets(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    cases = [
        (dx.DECLARATIONS, dx.GL, "gl-declarations@1", "INTERPRET"),
        (dx.LOSS_RUN, dx.PROPERTY, "loss-run-property@1", "CONTENT_ONLY"),
        (dx.LOSS_RUN, dx.WORKERS_COMP, "loss-run-casualty@1", "CONTENT_ONLY"),
        (dx.LOSS_RUN, dx.GL, "loss-run-casualty@1", "CONTENT_ONLY"),
        (dx.FORMS_SCHEDULE, dx.GL, "gl-forms-schedule@1", "CONTENT_ONLY"),
    ]
    for kind, lob, ref, mode in cases:
        artifact = w.artifact(w.a)
        w.declare(artifact, kind, lob)
        choice = w.select(artifact, kind, lob, job_id=uuid4())
        assert (choice.profile.ref, choice.job_mode) == (ref, mode)
        # AC5: deterministic, the same inputs give the same selection and modules.
        assert w.select(artifact, kind, lob, job_id=uuid4()).modules == choice.modules
    modules = dict(
        w.rows(
            "SELECT p.profile_id || ':' || coalesce(c.line_of_business, ''), s.resolved_modules::text "
            "FROM document_profile_selection s JOIN document_profile p ON p.id = s.profile_row_id "
            "JOIN document_classification c ON c.id = s.classification_id"
        )
    )
    assert "loss-run-workers-comp" in modules[f"loss-run-casualty:{dx.WORKERS_COMP}"]
    assert "loss-run-workers-comp" not in modules[f"loss-run-casualty:{dx.GL}"]
    assert "loss-run-property" in modules[f"loss-run-property:{dx.PROPERTY}"]
    interpret = w.rows(
        "SELECT extraction_ref, extraction_schema_sha256 FROM document_profile_selection WHERE job_mode = 'INTERPRET' LIMIT 1"
    )
    assert interpret[0][0] == "gl-limits-a@1" and len(interpret[0][1].strip()) == 64
    # NO_PROFILE: an endorsement for property has no released profile.
    artifact = w.artifact(w.a)
    w.declare(artifact, dx.ENDORSEMENT, dx.PROPERTY, form="iso:form-number:CP 10 30")
    assert w.select(artifact, dx.ENDORSEMENT, dx.PROPERTY).reason == DocumentReason.NO_PROFILE
    rejected = w.rows(
        "SELECT outcome, reason, job_id, job_mode FROM document_profile_selection WHERE reason IS NOT NULL"
    )
    assert rejected == [("REJECTED", "NO_PROFILE", None, None)]


async def test_s0005_ambiguous_profile_is_rejected(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    with Session(w.sync_engine) as session:
        active = documents.active_release(session, w.a.scope)
        profiles = documents.release_profiles(session, w.a.scope, active.release_id)
    gl = next(p for p in profiles if p.profile_id == "gl-declarations")
    twin = type(gl)(
        uuid4(), gl.release_id, "gl-declarations-twin", 1, "document", gl.digest, gl.normalized
    )
    choice = choose(
        active, [*profiles, twin], {"document_kind": dx.DECLARATIONS, "line_of_business": dx.GL}
    )
    assert choice.outcome == "REJECTED" and choice.reason == DocumentReason.AMBIGUOUS_PROFILE


async def test_s0005_selection_check_constraints(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    a = w.artifact(w.a)
    w.declare(a, dx.DECLARATIONS, dx.GL)
    with pytest.raises(Exception, match="ck_f0014_selection_outcome"):
        w.select(a, dx.DECLARATIONS, dx.GL, job_id=None)  # SELECTED without its job
    with psycopg.connect(w.url) as connection, pytest.raises(psycopg.errors.CheckViolation):
        connection.execute(
            "INSERT INTO document_profile_selection (id, tenant_id, knowledge_base_id, artifact_id, document_version_id, "
            "classification_id, outcome, reason, resolved_modules, recorded_at) SELECT gen_random_uuid(), tenant_id, "
            "knowledge_base_id, artifact_id, document_version_id, id, 'REJECTED', 'EXTRACTION_PROFILE_UNBOUND', '[]', now() "
            "FROM document_classification LIMIT 1"
        )


# --- S0006 ---------------------------------------------------------------------------


async def test_s0006_declaration_rules_and_first_result(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg, dec2, loss = (w.artifact(w.a) for _ in range(4))
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.declare(dec2, dx.DECLARATIONS, dx.GL)
    w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    w.declare(loss, dx.LOSS_RUN, dx.PROPERTY)
    before = w.table_counts(FACT_TABLES)
    with refused(DocumentReason.PACKAGE_MEMBERS_REQUIRED):
        w.package([])
    with refused(DocumentReason.DECLARATIONS_MEMBER_DUPLICATE):
        w.package([dec, dec2])
    with refused(DocumentReason.MEMBER_KIND_INVALID):
        w.package([dec, loss])
    with refused(DocumentReason.PACKAGE_PROFILE_UNKNOWN):
        w.package([dec], profile="gl-declarations")
    with refused(DocumentReason.MEMBER_SCOPE_INVALID):
        w.package([dec, w.artifact(w.a)])  # an undeclared artifact of this KB
    with pytest.raises(AuthorityDenied):
        w.package([dec, w.artifact(w.b)])  # a member of another KB
    assert w.f0014_counts()["document_package"] == 0
    recorded = w.package([dec, cg])
    assert recorded.result is not None and recorded.result.sequence == 1
    state, components = w.rows(
        "SELECT state, components::text FROM package_completeness_result WHERE package_id = %s",
        recorded.package_id,
    )[0]
    assert state == "UNDETERMINED" and "COVERAGE_TRIGGER_UNKNOWN" in components
    with refused(DocumentReason.PACKAGE_EXISTS):
        w.package([dec2])
    # A10: completeness writes no FactSlot answer, canonical fact or negative fact.
    assert w.table_counts(FACT_TABLES) == before
    events = w.audit_events("document_classification_declared")
    assert len(events) == 4


async def test_s0006_members_results_and_digest_gating(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg, sched, dec2 = (w.artifact(w.a) for _ in range(4))
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.declare(dec2, dx.DECLARATIONS, dx.GL)
    w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    w.declare(sched, dx.FORMS_SCHEDULE, dx.GL)
    pkg = w.package([dec]).package_id
    assert w.add_member(pkg, cg).result is not None
    assert w.add_member(pkg, cg).result is None  # duplicate member is a no-op
    with refused(DocumentReason.DECLARATIONS_MEMBER_DUPLICATE):
        w.add_member(pkg, dec2)
    w.add_member(pkg, sched)
    with Session(w.sync_engine) as session, session.begin():
        assert (
            packages.recompute(session, w.a.scope, pkg, cause="recompute") is None
        )  # inputs unchanged
    results = w.results(pkg)
    assert [r[:1] + r[2:3] for r in results] == [
        (1, "declared"),
        (2, "member_added"),
        (3, "member_added"),
    ]
    # AC5: earlier results stay readable and unchanged.
    assert (
        w.scalar(
            "SELECT state FROM package_completeness_result WHERE package_id = %s AND sequence = 1",
            pkg,
        )
        == "UNDETERMINED"
    )


async def test_s0006_ac11_deferred_member_trigger(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    with Session(w.sync_engine) as session:
        active = documents.active_release(session, w.a.scope)
        profile = next(
            p
            for p in documents.release_profiles(
                session, w.a.scope, active.release_id, kind="package"
            )
        )
    with (
        psycopg.connect(w.url) as connection,
        pytest.raises(psycopg.errors.CheckViolation, match="PACKAGE_MEMBERS_REQUIRED"),
    ):
        connection.execute(
            "INSERT INTO document_package (id, tenant_id, knowledge_base_id, package_profile_row_id, policy_identifier, "
            "policy_identifier_key, term_start, term_end, declared_by, created_at) VALUES (gen_random_uuid(), %s, %s, %s, "
            "'{}', 'k', '2026-01-01', '2027-01-01', %s, now())",
            (w.a.tenant_id, w.a.knowledge_base_id, profile.row_id, w.service.id),
        )
        connection.commit()
    assert w.scalar("SELECT count(*) FROM document_package") == 0


async def test_s0006_concurrent_correction_and_recompute_serialize(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg = w.artifact(w.a), w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    pkg = w.package([dec, cg]).package_id
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []

    def correction() -> None:
        try:
            barrier.wait()
            w.declare(
                cg,
                dx.ENDORSEMENT,
                dx.GL,
                form="iso:form-number:CG 20 10",
                change_reason="corrected",
                rationale="misfiled",
                correction=True,
            )
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def recompute() -> None:
        try:
            barrier.wait()
            with Session(w.sync_engine) as session, session.begin():
                packages.recompute(session, w.a.scope, pkg, cause="recompute")
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=correction), threading.Thread(target=recompute)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    sequences = [r[0] for r in w.results(pkg)]
    assert sequences == list(range(1, len(sequences) + 1)) and len(sequences) == 2
    assert w.results(pkg)[-1][2] == "classification_corrected"


# --- S0007 routes -----------------------------------------------------------------------


async def _get(w: Any, principal: Any, path: str) -> Any:
    async with w.release_client(principal) as client:
        return await client.get(path)


def _limited_member(w: Any) -> Any:
    """A tenant member cleared for `internal` only: denied on a restricted member."""
    from brain_domain.principal import PrincipalKind
    from brain_testing import fixtures

    with Session(w.sync_engine) as session, session.begin():
        limited = fixtures.seed_principal(
            session, issuer="urn:f0014:test", subject=f"limited-{uuid4()}", kind=PrincipalKind.USER
        )
        fixtures.seed_grant(
            session,
            limited.id,
            *w.a.scope,
            "TenantMember",
            classifications=["internal"],
            source_acl_ids=[],
        )
    return limited


async def test_s0007_profile_and_package_reads(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg = w.artifact(w.a), w.artifact(w.a)
    first, _ = w.declare(dec, dx.ENDORSEMENT, dx.GL, form="iso:form-number:X")
    w.declare(
        dec,
        dx.DECLARATIONS,
        dx.GL,
        change_reason="corrected",
        rationale="was the dec page",
        correction=True,
    )
    w.select(dec, dx.DECLARATIONS, dx.GL, job_id=uuid4())
    w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    pkg = w.package([dec, cg]).package_id
    response = await _get(w, w.member, f"/content/{dec}/profile")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["contract"] == "document-profile-read/v1"
    assert body["classification"]["document_kind"] == dx.DECLARATIONS
    assert [h["superseded_by"] is None for h in body["classification_history"]] == [False, True]
    assert body["classification_history"][0]["id"] == str(first.row.id)
    assert body["selections"][0]["profile_ref"] == "gl-declarations@1"
    assert body["selections"][0]["release_ref"] == dx.docs().ref
    assert body["package_ids"] == [str(pkg)]
    package = await _get(w, w.member, f"/packages/{pkg}")
    assert package.status_code == 200, package.text
    assert package.json()["result"]["state"] == "UNDETERMINED"
    assert package.json()["package_profile_ref"] == "gl-policy-package@1"
    before = w.results(pkg)
    assert (await _get(w, w.member, f"/packages/{pkg}")).json() == package.json()
    assert w.results(pkg) == before  # AC6: reads never recompute
    lone = w.artifact(w.a)
    assert (await _get(w, w.member, f"/content/{lone}/profile")).json()["classification"] is None


async def test_s0007_ac3_not_found_is_uniform(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec = w.artifact(w.a)
    secret = w.artifact(w.a, classifications=["restricted"])
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.declare(secret, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    open_pkg = w.package([dec]).package_id
    mixed = w.package([dec, secret], policy="naic:policy-number:GL-2").package_id
    outsider = w.reader_b
    limited = _limited_member(w)
    assert (await _get(w, limited, f"/packages/{open_pkg}")).status_code == 200
    cases = [
        (outsider, f"/content/{dec}/profile"),
        (outsider, f"/packages/{open_pkg}"),
        (limited, f"/packages/{mixed}"),  # one member is denied (R6)
        (limited, f"/content/{secret}/profile"),
        (w.member, f"/packages/{uuid4()}"),
        (w.member, f"/content/{uuid4()}/profile"),
        (w.steward_c, f"/packages/{open_pkg}"),
    ]
    bodies = []
    for principal, path in cases:
        response = await _get(w, principal, path)
        assert response.status_code == 404, (path, response.text)
        body = response.json()
        body.pop("instance", None)
        body.pop("traceId", None)  # per request by design
        bodies.append(body)
    assert all(b == bodies[0] for b in bodies), [sorted(b.items()) for b in bodies]
    for text in ("CG 00 01", "coverage-form", "declarations", "EX-"):
        assert all(text not in str(b) for b in bodies)
    assert (await _get(w, w.member, f"/packages/{open_pkg}")).status_code == 200
    async with w.release_client(w.member) as client:
        assert (await client.post(f"/packages/{open_pkg}")).status_code == 405
        assert (await client.delete(f"/content/{dec}/profile")).status_code == 405
    for path in ("/packages/not-a-uuid", "/content/not-a-uuid/profile"):
        # ARC-F14-02: the documented sanitized 400, with no validation detail or echo.
        async with w.release_client(w.member) as client:
            malformed = await client.get(path)
        assert malformed.status_code == 400, (path, malformed.text)
        problem = malformed.json()
        assert problem["code"] == "invalid_request" and problem.get("detail") is None
        assert "not-a-uuid" not in malformed.text


async def test_s0007_ac3_member_added_mid_read_never_leaks(
    docs_world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SEC-FR14-01: a restricted member committed between member discovery and the body
    load never appears in the response; the next read sees it and is denied."""
    w = docs_world
    await w.ready()
    dec = w.artifact(w.a)
    secret = w.artifact(w.a, classifications=["restricted"])
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.declare(secret, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    pkg = w.package([dec]).package_id
    limited = _limited_member(w)
    from brain_documents import reads

    discover = reads.package_read_snapshot
    added: list[Any] = []

    def racing(session: Session, package_id: Any) -> Any:
        snapshot = discover(session, package_id)
        if not added:  # commit the restricted member before authorization and load
            added.append(w.add_member(pkg, secret))
        return snapshot

    monkeypatch.setattr(reads, "package_read_snapshot", racing)
    response = await _get(w, limited, f"/packages/{pkg}")
    assert added, "the interleaving did not run"
    assert response.status_code == 200, response.text
    assert str(secret) not in response.text
    body = response.json()
    assert [p["artifact_id"] for p in body["result"]["processing"]] == [str(dec)]
    assert body["result"]["sequence"] < w.results(pkg)[-1][0]  # the pinned, earlier result
    monkeypatch.undo()
    assert (await _get(w, limited, f"/packages/{pkg}")).status_code == 404
    with Session(w.sync_engine) as session:
        latest = w.results(pkg)[-1][0]
        # The load-side guard: a result naming an unauthorized artifact is never built.
        assert (
            reads.package_view(
                session, w.a.scope, pkg, sequence=latest, authorized=frozenset({dec})
            )
            is None
        )
        assert reads.package_view(
            session, w.a.scope, pkg, sequence=latest, authorized=frozenset({dec, secret})
        )


async def test_s0007_ac3_empty_member_set_fails_closed(
    docs_world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    w = docs_world
    await w.ready()
    dec = w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    pkg = w.package([dec]).package_id
    from brain_documents import reads

    monkeypatch.setattr(reads.store, "members", lambda session, package_id: [])
    decisions = w.scalar(
        "SELECT count(*) FROM audit_event WHERE event_type = 'authorization_decision'"
    )
    assert (await _get(w, w.member, f"/packages/{pkg}")).status_code == 404
    assert (
        w.scalar("SELECT count(*) FROM audit_event WHERE event_type = 'authorization_decision'")
        == decisions
    )


async def test_s0007_ac3_revoked_membership_is_not_found(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec = w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    pkg = w.package([dec]).package_id
    assert (await _get(w, w.member, f"/packages/{pkg}")).status_code == 200
    from datetime import UTC, datetime

    from brain_persistence.grants import revoke_membership
    from brain_persistence.models import MembershipRow
    from brain_testing import fixtures
    from sqlalchemy import select

    with Session(w.sync_engine) as session, session.begin():
        for membership in session.scalars(
            select(MembershipRow).where(MembershipRow.principal_id == w.member.id)
        ):
            revoke_membership(
                session,
                membership.id,
                operator_id=fixtures.SYNTHETIC_OPERATOR,
                approval_ref=fixtures.FIXTURE_APPROVAL,
                at=datetime.now(UTC),
            )
    assert (await _get(w, w.member, f"/packages/{pkg}")).status_code == 404
    assert (await _get(w, w.member, f"/content/{dec}/profile")).status_code == 404


async def test_s0007_ac4_unauthenticated_is_rejected(docs_world: Any) -> None:
    import httpx2 as httpx
    from brain_security.identity_profile import IdentityProfile, IssuerProfile

    from brain_api.app import create_app
    from brain_api.deps import get_db_session, get_identity_profile, get_session_factory

    w = docs_world
    app = create_app(enable_bff=False)

    async def session_override():  # type: ignore[no-untyped-def]
        # The rejection writes its authentication event; bind it to this owned database.
        async with w.unit_of_work() as session:
            yield session

    issuer = IssuerProfile(
        issuer="https://authentik.local/application/o/brain/",
        audiences=frozenset({"brain"}),
        human_clients=frozenset({"brain"}),
    )
    app.dependency_overrides[get_db_session] = session_override
    app.dependency_overrides[get_session_factory] = lambda: w.runtime("brain_app").identities
    app.dependency_overrides[get_identity_profile] = lambda: IdentityProfile((issuer,))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        for path in (f"/packages/{uuid4()}", f"/content/{uuid4()}/profile"):
            response = await client.get(path)
            assert response.status_code == 401
            assert response.json()["code"] == "unauthenticated"


def _date(value: str) -> date:
    return date.fromisoformat(value)


async def test_s0006_policy_identity_and_term_refusals(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec = w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    with refused(DocumentReason.POLICY_IDENTIFIER_INVALID):
        w.package([dec], policy="GL-1")
    with refused(DocumentReason.POLICY_TERM_INVALID):
        w.package([dec], start=_date("2027-01-01"), end=_date("2026-01-01"))
    with refused(DocumentReason.PACKAGE_NOT_FOUND):
        w.add_member(uuid4(), dec)
    assert w.f0014_counts()["document_package"] == 0


async def test_an_unreachable_package_is_refused_with_an_audited_404(docs_world: Any) -> None:
    """F0018: finding the package needs an open knowledge base; a refusal keeps its cause."""
    w = docs_world
    await w.ready()
    dec = w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    package = w.package([dec]).package_id
    for principal, target, cause in (
        (w.reader_b, package, "not_a_member"),
        (w.member, uuid4(), "resource_unknown"),
    ):
        assert (await _get(w, principal, f"/packages/{target}")).status_code == 404
        recorded = w.scalar(
            "SELECT payload->>'denial_cause' FROM audit_event WHERE NOT decision "
            "AND resource_id = %s AND actor_principal_id = %s",
            target,
            principal.id,
        )
        assert recorded == cause
