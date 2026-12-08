"""F0010 Step 4 on PostgreSQL: the internal change-history reader (ADR-0083 D5).

S0005 AC1-AC6: ordered history including the retraction row, evidence identity
without content, whole-read non-disclosing refusal, recorded-as-of bound, zero
canonical writes with the AuthX audit present. Expected rows come from stored-basis
SQL, not from the reader."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
from uuid import uuid4

import pytest
from brain_domain.provenance import LineageNotFound
from brain_persistence.authx import SqlAlchemyAuthorityStore
from brain_persistence.change_history import SqlAlchemyChangeHistoryRepository
from brain_provenance.change_history import ChangeHistoryReader
from brain_security.execution import AuthorizationDenied, AuthorizationExecution
from engine.tests.fixtures import f0009_provenance as qe
from engine.tests.fixtures.temporal import harness as h
from engine.tests.fixtures.temporal.harness import money
from engine.tests.integration.test_f0010_retraction import (
    START,
    limited_reader,
    retraction,
    seeded,
)
from sqlalchemy.ext.asyncio import AsyncSession

_clean_fact_tables = h._clean_fact_tables
database = h.database
world = h.world

NOT_FOUND = (AuthorizationDenied, LineageNotFound)
CANONICAL = ("canonical_fact_version", "canonical_fact_change", "canonical_commit", "outbox_event")
DOMAIN = ("assertion", "review_decision", "review_item", "learning_candidate_reservation")


@asynccontextmanager
async def history(w):  # type: ignore[no-untyped-def]
    async with AsyncSession(w.engine, expire_on_commit=False) as session:
        execution = AuthorizationExecution(
            SqlAlchemyAuthorityStore(session), w.policy, w.policy.release
        )
        yield ChangeHistoryReader(SqlAlchemyChangeHistoryRepository(session), execution)


async def read(w, principal, slot, **kw):  # type: ignore[no-untyped-def]
    async with history(w) as reader:
        return await reader.read(principal, slot, trace_id=f"f0010-{uuid4()}", **kw)


async def retracted_slot(w):  # type: ignore[no-untyped-def]
    slot, evidence, original = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    result = await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    return slot, evidence, original, decision, result.fact_version_ids[-1]


async def test_history_lists_the_retraction_in_deterministic_order(world):
    w = world
    slot, evidence, original, decision, successor = await retracted_slot(w)
    result = await read(w, w.service, slot)
    assert result["contract"] == "change-history-result/v2"
    # Direct service fixtures intentionally have no linked authorization decision.
    assert result["completeness"] == "INCOMPLETE"
    assert result["incomplete_reasons"] == ["METADATA_UNAVAILABLE"]
    assert [c["reason"] for c in result["changes"]] == ["superseded", "retracted"]
    first, last = result["changes"]
    assert first["actor_kind"] is None and last["actor_kind"] is None
    assert first["from_version_id"] is None and first["evidence_refs"] == [str(evidence)]
    assert (last["from_version_id"], last["to_version_id"]) == (str(original), str(successor))
    assert last["review_decision_id"] == str(decision)
    # S0005 AC2: the retracted version's evidence is named, never copied as support.
    assert last["evidence_refs"] == [] and last["retracted_evidence_refs"] == [str(evidence)]
    expected = w.rows(
        "SELECT c.id::text FROM canonical_fact_change c JOIN canonical_fact_version v "
        "ON v.id = c.to_version_id WHERE v.slot_id = %s ORDER BY lower(v.recorded), c.id",
        slot,
    )
    assert [c["change_id"] for c in result["changes"]] == [r[0] for r in expected]


async def test_history_actor_kind_is_from_commit_audit_not_current_reader(world):
    """S0005 AC1: current user READ authority never changes the original service actor."""
    w = world
    slot = await w.slot()
    evidence = w.evidence(("2026-01-01", "DAY"))
    committed = await w.post(slot, w.body(money("2000000"), start=START, evidence=[evidence]))
    assert committed.status_code == 201, committed.text
    result = await read(w, limited_reader(w), slot)
    assert result["completeness"] == "COMPLETE"
    assert [row["actor_kind"] for row in result["changes"]] == ["service"]
    expected = w.rows(
        "SELECT a.payload->>'actor_kind' FROM canonical_fact_version v "
        "JOIN canonical_commit c ON c.id = v.commit_id "
        "JOIN audit_event a ON a.decision_id = c.authorization_decision_id "
        "WHERE v.slot_id = %s AND a.event_type = 'authorization_decision'",
        slot,
    )
    assert [row["actor_kind"] for row in result["changes"]] == [r[0] for r in expected]


async def test_recorded_as_of_bounds_the_history(world):
    w = world
    slot, *_ = await retracted_slot(w)
    before = await read(
        w, w.service, slot, recorded_as_of=datetime.fromisoformat("2026-02-15T00:00:00+00:00")
    )
    after = await read(
        w, w.service, slot, recorded_as_of=datetime.fromisoformat("2026-03-02T00:00:00+00:00")
    )
    assert [c["reason"] for c in before["changes"]] == ["superseded"]
    assert [c["reason"] for c in after["changes"]] == ["superseded", "retracted"]


async def test_version_root_lists_only_its_changes(world):
    w = world
    slot, _, original, _, successor = await retracted_slot(w)
    result = await read(w, w.service, slot, version_id=successor)
    assert result["root"] == {"kind": "fact_version", "id": str(successor)}
    assert [c["reason"] for c in result["changes"]] == ["retracted"]
    with pytest.raises(NOT_FOUND):
        await read(w, w.service, slot, version_id=uuid4())


async def test_one_denied_source_refuses_the_whole_history_non_disclosingly(world, monkeypatch):
    """S0005 AC4: a retracted version's source the reader cannot READ refuses everything,
    like a missing slot, though the slot grant itself is held."""
    w = world
    slot = await w.slot()
    secret = w.evidence(("2026-01-01", "DAY"), source_acl_ids=("acl-secret",))
    await w.commit_at(
        slot, w.body(money("2000000"), start=START, evidence=[secret]), "2026-02-01T12:00:00Z"
    )
    decision = w.seed_decision(secret, "REJECT")
    await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    limited = limited_reader(w)

    async def forbidden_materialize(*args):
        pytest.fail("Denied history must not materialize actor or evidence metadata")

    with monkeypatch.context() as patch:
        patch.setattr(SqlAlchemyChangeHistoryRepository, "materialize", forbidden_materialize)
        with pytest.raises(NOT_FOUND) as refused:
            await read(w, limited, slot)
    assert str(secret) not in str(refused.value)
    with pytest.raises(NOT_FOUND):
        await read(w, limited, uuid4())  # an absent slot is indistinguishable
    assert (await read(w, w.service, slot))["incomplete_reasons"] == ["METADATA_UNAVAILABLE"]


async def test_cross_tenant_reader_cannot_read_the_history(world):
    w = world
    slot, *_ = await retracted_slot(w)
    with pytest.raises(NOT_FOUND):
        await read(w, w.service_b, slot)


async def test_read_writes_no_canonical_domain_or_learning_row_but_audits(world):
    """S0005 AC6: zero canonical/domain/learning writes; the AuthX audit is present."""
    w = world
    slot, *_ = await retracted_slot(w)
    tables = (*CANONICAL, *DOMAIN)
    before = qe.snapshot(w.url, tables)
    audits = qe.count(w.url, "SELECT count(*) FROM audit_event")
    await read(w, w.service, slot)
    assert qe.snapshot(w.url, tables) == before
    assert qe.count(w.url, "SELECT count(*) FROM audit_event") > audits


async def test_audit_write_failure_refuses_the_read_without_disclosure(world):
    w = world
    slot, *_ = await retracted_slot(w)

    class FailingAudit(SqlAlchemyAuthorityStore):  # type: ignore[misc]
        async def append_decision(self, decision):  # type: ignore[no-untyped-def]
            raise RuntimeError("audit store unavailable")

    async with AsyncSession(w.engine, expire_on_commit=False) as session:
        execution = AuthorizationExecution(FailingAudit(session), w.policy, w.policy.release)
        reader = ChangeHistoryReader(SqlAlchemyChangeHistoryRepository(session), execution)
        with pytest.raises(Exception) as refused:  # noqa: PT011
            await reader.read(w.service, slot, trace_id="f0010-audit-failure")
    assert "2000000" not in str(refused.value) and str(slot) not in str(refused.value)


def test_no_route_registers_the_reader() -> None:
    from brain_api.app import create_app

    paths = {getattr(route, "path", "") for route in create_app().routes}
    assert not any("change-history" in p or "history" in p for p in paths)
