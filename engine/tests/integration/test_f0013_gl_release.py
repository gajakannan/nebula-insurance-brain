"""F0013 S0004/S0006: composed GL release and money at real PostgreSQL boundaries.

Synthetic principals and private migrated databases use the shipped harness.
These cases deliberately use fresh service/session calls and the real commit API.
"""

from __future__ import annotations

import asyncio
from time import perf_counter
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from brain_domain.ontology import OntologyReason, OntologyRefused
from brain_factslots.answers import FactAnswerPolicy
from brain_persistence.ontology_releases import OntologyReleaseStore
from brain_security.execution import AuthorizationDenied
from engine.tests.fixtures import ontology as fx
from engine.tests.fixtures.factslots.harness import _clean_fact_tables, database
from engine.tests.integration.test_temporal_kind_activation import (
    commit,
    day,
    key,
    present,
    resolve,
)

onto_world = fx.onto_world
__all__ = ["_clean_fact_tables", "database"]

EACH = "insurance.limit-basis.each-occurrence"
AGGREGATE = "insurance.limit-basis.general-aggregate"
PER_PERSON = "insurance.limit-basis.per-person"
GL = "gl:limit@v1"
PERIOD = day("2026-01-01T00:00:00+00:00")


def release() -> fx.Release:
    return fx.load_release(fx.PRODUCT / "ontology/releases/insurance-gl/1")


def gl_key(w: Any, ref: str, basis: str = EACH, predicate: str = GL, **extra: Any) -> dict:
    qualifiers = {"basis": {"type": "code", "value": basis}, **extra}
    return key(w, predicate, ref, qualifiers=qualifiers)


def money(amount: Any = "1000000.00", currency: str = "USD", basis: str = EACH) -> dict:
    return {"type": "money", "amount": amount, "currency": currency, "basis": basis}


async def test_gl_install_is_atomic_idempotent_and_reuses_foundation(
    onto_world: Any, record_property: Any
) -> None:
    w = onto_world
    foundation, gl = fx.foundation(), release()
    await w.install(foundation)
    with psycopg.connect(w.url) as connection:
        for slot_type in ("limit", "each_occurrence_limit", "general_aggregate_limit"):
            connection.execute(
                "INSERT INTO fact_slot (id, tenant_id, knowledge_base_id, entity_id, slot_type) "
                "VALUES (%s, %s, %s, %s, %s)",
                (uuid4(), w.a.tenant_id, w.a.knowledge_base_id, w.subject, slot_type),
            )
    legacy_before = w.rows(
        "SELECT to_jsonb(fact_slot)::text FROM fact_slot WHERE identity_version IS NULL ORDER BY id"
    )
    assert len(legacy_before) == 3
    canonical_before = w.table_counts(fx.CANONICAL_TABLES)
    start = perf_counter()
    installed = await w.install(gl)
    record_property("gl_install_seconds", perf_counter() - start)
    assert installed.status == "installed"
    counts = w.table_counts()
    assert counts["ontology_module_version"] == 3
    assert counts["ontology_release"] == 2
    assert counts["ontology_release_module"] == 4
    assert counts["ontology_release_selection"] == 0
    assert w.table_counts(fx.CANONICAL_TABLES) == canonical_before
    assert (
        w.rows(
            "SELECT to_jsonb(fact_slot)::text FROM fact_slot "
            "WHERE identity_version IS NULL ORDER BY id"
        )
        == legacy_before
    )
    again = await w.install(gl)
    assert again.status == "already_installed" and w.table_counts() == counts
    assert [row[0] for row in w.audit_events("ontology_release_install")] == [
        "installed",
        "installed",
        "already_installed",
    ]


async def test_gl_failed_and_denied_install_writes_no_release(
    onto_world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    w = onto_world
    for principal in (w.member, w.steward, w.service_c):
        with pytest.raises(AuthorizationDenied):
            await w.install(release(), principal=principal)
    assert set(w.table_counts().values()) == {0}
    assert len(w.audit_events("ontology_release_install")) == 3
    original = OntologyReleaseStore.install

    async def fail_after_insert(self: Any, *args: Any, **kwargs: Any) -> Any:
        await original(self, *args, **kwargs)
        raise RuntimeError("F0013 injected post-install failure")

    monkeypatch.setattr(OntologyReleaseStore, "install", fail_after_insert)
    with pytest.raises(RuntimeError, match="F0013 injected"):
        await w.install(release())
    assert set(w.table_counts().values()) == {0}
    assert w.rows(
        "SELECT operation_outcome FROM audit_event WHERE event_type = "
        "'authorization_decision' AND action = 'install' ORDER BY occurred_at"
    )[-1] == ("failed",)


async def test_gl_registry_requires_installed_scoped_recorded_release(onto_world: Any) -> None:
    w, gl = onto_world, release()
    before = await resolve(w, gl_key(w, gl.ref))
    assert before.reason.value == "PREDICATE_UNREGISTERED"
    await w.install(gl, owner=w.b, principal=w.service_b)
    assert (await resolve(w, gl_key(w, gl.ref))).reason.value == "PREDICATE_UNREGISTERED"
    await w.install(gl)
    assert (await resolve(w, gl_key(w, gl.ref))).outcome == "CREATED"
    for predicate, ref in (("gl:unknown@v1", gl.ref), (GL, "ontrel:sha256-" + "0" * 64)):
        result = await resolve(w, gl_key(w, ref, predicate=predicate))
        assert result.reason.value == "PREDICATE_UNREGISTERED"


async def test_gl_basis_membership_and_location_distinguish_slot_identity(onto_world: Any) -> None:
    w, gl = onto_world, release()
    await w.install(gl)
    before = w.scalar("SELECT count(*) FROM fact_slot")
    unknown = await resolve(w, gl_key(w, gl.ref, "insurance.limit-basis.not-a-code"))
    assert unknown.reason.value == "QUALIFIER_CODE_UNKNOWN"
    assert w.scalar("SELECT count(*) FROM fact_slot") == before
    missing = await resolve(w, key(w, GL, gl.ref))
    assert missing.outcome == "REJECTED"
    slots = [
        await resolve(w, gl_key(w, gl.ref, basis, predicate))
        for predicate, basis in (
            (GL, EACH),
            (GL, AGGREGATE),
            ("gl:deductible@v1", EACH),
            ("gl:retention@v1", EACH),
            (GL, PER_PERSON),
        )
    ]
    assert len({s.slot_id for s in slots}) == 5
    place = w.entity(w.a)
    located = await resolve(
        w, gl_key(w, gl.ref, location={"type": "entity_ref", "entity_id": str(place)})
    )
    assert located.slot_id not in {s.slot_id for s in slots}
    again = await resolve(w, gl_key(w, gl.ref))
    assert again.outcome == "RESOLVED" and again.slot_id == slots[0].slot_id


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ({"type": "money", "amount": "1", "currency": "USD"}, "basis_required"),
        ({"type": "money", "amount": "1", "basis": EACH}, "currency_invalid"),
        (money(1.5), "money_float_rejected"),
        (money("-1"), "decimal_invalid"),
        (money("1.001"), "decimal_invalid"),
        (money("1.1", "JPY"), "decimal_invalid"),
        (money("1.0001", "KWD"), "decimal_invalid"),
        ({"type": "money", "amount": "-1", "currency": "USD"}, "basis_required"),
        (money("-1", basis=AGGREGATE), "decimal_invalid"),
        (money(basis=AGGREGATE), "basis_qualifier_mismatch"),
    ],
)
async def test_gl_money_refusal_at_commit_writes_no_version(
    onto_world: Any, value: dict, reason: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    w, gl = onto_world, release()
    await w.install(gl)
    slot = (await resolve(w, gl_key(w, gl.ref))).slot_id
    # FR-QE-05 (run 2026-12-13-bc44f6c0): record every answer-boundary slot
    # resolution so the denied commit's ordering is observed, not inferred.
    resolutions: list[Any] = []
    original = FactAnswerPolicy.canonical_value

    async def spy(self: Any, slot_id: Any, *args: Any, **kwargs: Any) -> Any:
        resolutions.append(slot_id)
        return await original(self, slot_id, *args, **kwargs)

    monkeypatch.setattr(FactAnswerPolicy, "canonical_value", spy)
    before = w.scalar("SELECT count(*) FROM canonical_fact_version")
    response = await commit(w, slot, present(value), PERIOD)
    assert response.status_code == 422, response.text
    assert response.json()["code"] == reason
    assert response.json().get("detail") is None
    assert w.scalar("SELECT count(*) FROM canonical_fact_version") == before
    assert resolutions == [slot]
    # The same bad value under a principal lacking commit permission is hidden,
    # and is denied before the answer boundary resolves the slot (S0004 AC3, R4).
    denied = await commit(w, slot, present(value), PERIOD, principal=w.member)
    assert denied.status_code == 404 and denied.json()["code"] == "not_found"
    assert w.scalar("SELECT count(*) FROM canonical_fact_version") == before
    assert resolutions == [slot]


async def test_gl_exact_money_readback_and_currency_remain_separate(onto_world: Any) -> None:
    w, gl = onto_world, release()
    await w.install(gl)
    for basis, amount, currency in (
        (EACH, "1000000.00", "USD"),
        (AGGREGATE, "2000000", "EUR"),
        (PER_PERSON, "12.34", "USD"),
    ):
        slot = (await resolve(w, gl_key(w, gl.ref, basis))).slot_id
        response = await commit(w, slot, present(money(amount, currency, basis)), PERIOD)
        assert response.status_code == 201, response.text
        async with w.release_client(w.service) as client:
            read = await client.get(f"/facts/{slot}")
        assert read.status_code == 200, read.text
        answer = read.json()["value"]
        assert answer["value"] == money(amount.removesuffix(".00"), currency, basis)
        assert w.scalar("SELECT predicate_release_ref FROM fact_slot WHERE id = %s", slot) == gl.ref
    assert w.scalar("SELECT count(*) FROM canonical_commit") == 3
    # FR-QE-05 (S0004 AC5): each stored GL money version sits under its own
    # commit, and that commit's authorization decision is an allowed audit row.
    linked = w.rows(
        "SELECT v.value->'value'->>'basis', a.decision, a.action FROM canonical_fact_version v "
        "JOIN canonical_commit c ON c.id = v.commit_id "
        "JOIN audit_event a ON a.decision_id = c.authorization_decision_id "
        "WHERE a.event_type = 'authorization_decision' ORDER BY 1"
    )
    assert sorted(row[0] for row in linked) == sorted([EACH, AGGREGATE, PER_PERSON])
    assert all(row[1] is True for row in linked)
    assert len({row[2] for row in linked}) == 1


async def test_gl_same_basis_is_one_slot_with_preserved_temporal_successors(
    onto_world: Any,
) -> None:
    w, gl = onto_world, release()
    await w.install(gl)
    first = await resolve(w, gl_key(w, gl.ref))
    same_basis = await resolve(w, gl_key(w, gl.ref))
    assert same_basis.slot_id == first.slot_id
    assert (await commit(w, first.slot_id, present(money("1000000")), PERIOD)).status_code == 201
    before = w.rows(
        "SELECT id, value::text, lower(recorded) FROM canonical_fact_version WHERE slot_id = %s",
        first.slot_id,
    )
    competing = await commit(w, same_basis.slot_id, present(money("2000000")), PERIOD)
    assert competing.status_code == 201, competing.text
    versions = w.rows(
        "SELECT id, value::text, lower(recorded), upper(recorded) "
        "FROM canonical_fact_version WHERE slot_id = %s ORDER BY lower(recorded)",
        first.slot_id,
    )
    assert len(versions) == 2
    assert versions[0][:3] == before[0]
    assert versions[0][3] == versions[1][2]
    assert versions[1][3] is None
    assert w.scalar("SELECT cardinality FROM fact_slot WHERE id = %s", first.slot_id) == "SINGLE"
    assert (
        w.scalar(
            "SELECT count(*) FROM canonical_fact_version "
            "WHERE slot_id = %s AND upper_inf(recorded)",
            first.slot_id,
        )
        == 1
    )
    async with w.release_client(w.service) as client:
        current = await client.get(f"/facts/{first.slot_id}")
    assert current.status_code == 200
    assert current.json()["value"]["value"] == money("2000000")


@pytest.mark.parametrize(
    ("amount", "currency", "canonical"),
    [
        ("1", "JPY", "1"),
        ("1.001", "KWD", "1.001"),
        ("1.0001", "CLF", "1.0001"),
        ("-0.000", "USD", "0"),
        ("1.2300", "USD", "1.23"),
        ("9" * 63, "USD", "9" * 63),
    ],
)
async def test_gl_currency_precision_is_exact_and_never_rounded(
    onto_world: Any, amount: str, currency: str, canonical: str
) -> None:
    w, gl = onto_world, release()
    await w.install(gl)
    slot = (await resolve(w, gl_key(w, gl.ref))).slot_id
    response = await commit(w, slot, present(money(amount, currency)), PERIOD)
    assert response.status_code == 201, response.text
    assert (
        w.scalar(
            "SELECT value->'value'->>'amount' FROM canonical_fact_version WHERE slot_id = %s", slot
        )
        == canonical
    )


async def test_gl_review_activation_concurrency_and_rollback_preserve_slot_pin(
    onto_world: Any,
) -> None:
    w, gl, foundation = onto_world, release(), fx.foundation()
    await w.install(foundation)
    _, baseline_review = await w.approve(foundation)
    await w.activate(foundation, baseline_review)
    await w.install(gl)
    with pytest.raises(OntologyRefused) as missing_review:
        await w.activate(gl, uuid4())
    assert missing_review.value.reason is OntologyReason.ACTIVATION_REPORT_REQUIRED
    report, review = await w.approve(gl)
    assert report.status == "complete"
    changes = report.report["changes"]
    assert len(changes) >= 89
    foundation_changes = [
        c for c in changes if c["term_iri"].startswith("urn:nebula:ont:foundation.")
    ]
    # The new authoring-only disjoint constraint truthfully tightens the party
    # subject without changing foundation declarations or its pinned digest.
    assert foundation_changes == [
        {
            "term_iri": "urn:nebula:ont:foundation.party",
            "class": "constraint_tightening",
            "detail": "a constraint on this term is stricter",
        }
    ]
    assert all(c["class"] == "additive" for c in changes if c not in foundation_changes)
    foundation_terms = {row["term"]["id"]: row["term"] for row in foundation.normalized["terms"]}
    candidate_foundation = {
        row["term"]["id"]: row["term"]
        for row in gl.normalized["terms"]
        if row["term"]["id"].startswith("foundation.")
    }
    assert candidate_foundation == foundation_terms
    assert report.report["unexamined"]
    outcomes = await asyncio.gather(
        w.activate(gl, review), w.activate(gl, review), return_exceptions=True
    )
    assert sum(not isinstance(r, BaseException) for r in outcomes) == 1
    failures = [r for r in outcomes if isinstance(r, OntologyRefused)]
    assert len(failures) == 1 and failures[0].reason is OntologyReason.SELECTION_CONFLICT
    slot = (await resolve(w, gl_key(w, gl.ref))).slot_id
    assert (await commit(w, slot, present(money()), PERIOD)).status_code == 201
    before = w.rows("SELECT id, value::text FROM canonical_fact_version WHERE slot_id = %s", slot)
    await w.run(lambda s: s.rollback(w.steward, w.a.scope, foundation.ref, trace_id="f0013"))
    assert (
        w.rows("SELECT id, value::text FROM canonical_fact_version WHERE slot_id = %s", slot)
        == before
    )
    again = await resolve(w, gl_key(w, gl.ref))
    assert again.slot_id == slot and again.outcome == "RESOLVED"
    assert w.scalar("SELECT predicate_release_ref FROM fact_slot WHERE id = %s", slot) == gl.ref
    history = await w.run(lambda s: s.history(w.member, w.a.scope, trace_id="f0013"))
    assert [(h.sequence, h.action) for h in history] == [
        (1, "activate"),
        (2, "activate"),
        (3, "rollback"),
    ]
    # FR-QE-05 (S0006 AC6): the GL review and its activation are each one row whose
    # decision is an allowed authorization plus its audited operation record.
    audited = w.rows(
        "SELECT 'review', a.event_type, a.decision, a.operation_outcome, a.reason_code "
        "FROM ontology_release_review r JOIN audit_event a ON a.decision_id = r.decision_id "
        "WHERE r.id = %s "
        "UNION ALL "
        "SELECT 'selection', a.event_type, a.decision, a.operation_outcome, a.reason_code "
        "FROM ontology_release_selection s JOIN audit_event a ON a.decision_id = s.decision_id "
        "WHERE s.review_id = %s AND s.action = 'activate'",
        review,
        review,
    )
    by_kind: dict[str, list[tuple]] = {}
    for kind, *event in audited:
        by_kind.setdefault(kind, []).append(tuple(event))
    assert set(by_kind) == {"review", "selection"}
    expected = {
        "review": ("ontology_release_review", "succeeded", "recorded"),
        "selection": ("ontology_release_activate", "succeeded", "selected"),
    }
    for kind, events in by_kind.items():
        assert [e for e in events if e[0] == "authorization_decision"][0][1] is True
        operations = [e for e in events if e[0] != "authorization_decision"]
        assert len(operations) == 1
        event_type, _, outcome, reason = operations[0]
        assert (event_type, outcome, reason) == expected[kind]
