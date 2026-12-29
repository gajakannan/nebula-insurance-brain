"""F0011 real PostgreSQL consumer integration and invariant fault injection.

Each test owns a migrated database. A refusal is checked through authoritative
state and the existing authorization audit, including failures after writes.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from brain_contracts.schema_runtime import ContractError
from brain_testing import fixtures
from engine.tests.fixtures.temporal import harness as h
from engine.tests.fixtures.temporal.harness import bound, money
from scripts.contracts import check_stored_fact_versions as sweep
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

_clean_fact_tables = h._clean_fact_tables
database = h.database
world = h.world


def _fail(*args, **kwargs):
    raise ContractError("CONTRACT_INSTANCE_INVALID")


def _audit(w, slot, action):
    return w.scalar(
        "SELECT operation_outcome FROM audit_event WHERE resource_type = 'fact_slot' "
        "AND resource_id = %s AND action = %s ORDER BY occurred_at DESC LIMIT 1",
        slot,
        action,
    )


async def test_result_contract_failure_rolls_back_slots_and_qualifiers(world, monkeypatch):
    from brain_factslots import resolution

    w = world
    before = w.counts()
    validate = resolution.validate_contract

    def result_failure(ref, value, *, profile):
        if ref.name == "fact-slot-resolution-result-v1":
            _fail()
        validate(ref, value, profile=profile)

    monkeypatch.setattr(resolution, "validate_contract", result_failure)
    with pytest.raises(ContractError):
        await w.slot()
    assert w.counts() == before
    assert w.scalar("SELECT count(*) FROM audit_event WHERE operation_outcome = 'failed'") > 0


@pytest.mark.parametrize("boundary", ["answer", "temporal"])
async def test_normalized_contract_failure_leaves_no_business_write(world, monkeypatch, boundary):
    from brain_factslots import answers
    from brain_temporal import commit

    w = world
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1000000.00"), start=bound("2026-06-01T05:00:00Z")))
    before = w.counts()
    outbox_before = w.scalar("SELECT count(*) FROM outbox_event")
    changes_before = w.scalar("SELECT count(*) FROM canonical_fact_change")
    monkeypatch.setattr(answers if boundary == "answer" else commit, "validate_contract", _fail)
    response = await w.post(slot, body)
    assert response.status_code == 500
    assert response.json()["code"] == "contract_invariant_failed"
    assert w.counts() == before
    assert w.scalar("SELECT count(*) FROM outbox_event") == outbox_before
    assert w.scalar("SELECT count(*) FROM canonical_fact_change") == changes_before
    assert _audit(w, slot, "commit") == "failed"


async def test_serialized_commit_guard_failure_rolls_back_effects_before_outer_commit(
    world, monkeypatch
):
    from brain_api.routes import facts

    w = world
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1"), start=bound("2026-06-01T05:00:00Z")))
    before = w.counts()
    outbox_before = w.scalar("SELECT count(*) FROM outbox_event")
    changes_before = w.scalar("SELECT count(*) FROM canonical_fact_change")
    monkeypatch.setattr(facts, "guard_commit_response", _fail)
    response = await w.post(slot, body)
    assert response.status_code == 500
    assert response.json()["code"] == "contract_invariant_failed"
    assert w.counts() == before
    assert w.scalar("SELECT count(*) FROM outbox_event") == outbox_before
    assert w.scalar("SELECT count(*) FROM canonical_fact_change") == changes_before
    assert _audit(w, slot, "commit") == "failed"


async def test_pr_l3_read_audit_precedes_safe_http_failure_and_denied_source_precedes_guard(
    world, monkeypatch
):
    from brain_api.routes import facts

    w = world
    slot = await w.slot()
    restricted = w.artifact(w.a, classifications=("restricted",))
    value = {
        "answer_contract": "fact-answer/v1",
        "state": "NOT_FOUND",
        "scope": {
            "content_artifact_id": str(restricted),
            "profile_release_ref": "gl-policy-profile/1",
            "pages": [1],
        },
    }
    created = await w.commit_v1(slot, value, start=bound("2026-06-01T05:00:00Z"))
    assert created.status_code == 201, created.text
    with Session(w.sync_engine) as session, session.begin():
        limited = fixtures.seed_principal(
            session, issuer="urn:f0011:test", subject=f"limited-{uuid4()}"
        )
        fixtures.seed_grant(
            session, limited.id, *w.a.scope, "TenantMember", classifications=("internal",)
        )
    calls = []

    def response_failure(*args, **kwargs):
        calls.append(True)
        _fail()

    monkeypatch.setattr(facts, "guard_fact_response", response_failure)
    before = w.counts()
    authorized = await w.read(slot, "2026-07-01T00:00:00Z")
    assert authorized.status_code == 500
    assert authorized.json()["code"] == "contract_invariant_failed"
    assert authorized.json()["detail"] is None and authorized.json()["instance"] is None
    assert str(restricted) not in authorized.text and "schema_pointer" not in authorized.text
    assert _audit(w, slot, "read") == "succeeded"
    assert len(calls) == 1
    denied = await w.read(slot, "2026-07-01T00:00:00Z", principal=limited)
    assert denied.status_code == 404 and denied.json()["code"] == "not_found"
    assert str(restricted) not in denied.text
    assert len(calls) == 1
    assert w.counts() == before


async def test_domain_reason_stays_ahead_of_normalized_schema_guard(world, monkeypatch):
    from brain_factslots import answers

    w = world
    slot = await w.slot()
    before = w.counts()
    monkeypatch.setattr(answers, "validate_contract", _fail)
    invalid = {"answer_contract": "fact-answer/v1", "state": "ACCESS_DENIED"}
    response = await w.commit_v1(slot, invalid, start=bound("2026-06-01T05:00:00Z"))
    assert response.status_code == 422
    assert response.json()["code"] == "information_state_invalid"
    assert w.counts() == before


async def _history(w):
    slot = await w.slot()
    await w.commit_at(
        slot,
        w.body(money("1"), start=bound("2026-01-01T06:00:00Z")),
        "2026-02-01T00:00:00Z",
    )
    await w.commit_at(
        slot,
        w.body(money("2"), start=bound("2026-06-01T05:00:00Z")),
        "2026-07-01T00:00:00Z",
    )
    with Session(w.sync_engine) as session, session.begin():
        legacy = fixtures.seed_fact_slot(session, *w.a.scope)
    body = w.body({"amount": 1})
    del body["temporal"]
    body["valid_from"] = "2026-01-01T00:00:00Z"
    assert (await w.post(legacy, body)).status_code == 201
    successor = w.body({"amount": 2})
    del successor["temporal"]
    successor["valid_from"] = "2026-06-01T00:00:00Z"
    assert (await w.post(legacy, successor)).status_code == 201


async def _sweep(w, **kwargs):
    async with AsyncSession(w.engine, expire_on_commit=False) as session:
        return await sweep.sweep_session(
            session,
            environment="integration",
            expected_database=make_url(w.url).database,
            bundle_digest=sweep.ContractBundle.installed().digest,
            code_revision="f0011-owned-database-test",
            **kwargs,
        )


async def test_stored_sweep_checks_closed_history_legacy_and_remainders_without_writes(world):
    w = world
    await _history(w)
    before = w.counts()
    audit_before = w.scalar("SELECT count(*) FROM audit_event")
    report, code = await _sweep(w)
    assert code == 0, report
    assert report["read_only"] is True and report["isolation"] == "repeatable read"
    assert report["rows_expected"] == report["selected"] == report["checked"] == 6
    assert report["groups"] == {"legacy": 3, "temporal": 3, "closed_recorded": 2, "remainders": 2}
    assert w.counts() == before
    assert w.scalar("SELECT count(*) FROM audit_event") == audit_before


async def test_stored_serializer_format_mismatch_refuses_rollout_and_retains_history(
    world, monkeypatch
):
    w = world
    await _history(w)
    before = w.counts()
    original = sweep.FactVersionOut

    class BrokenSerializer(original):
        def model_dump(self, **kwargs):
            result = super().model_dump(**kwargs)
            result["valid_start"] = "protected-invalid-date"
            return result

    monkeypatch.setattr(sweep, "FactVersionOut", BrokenSerializer)
    report, code = await _sweep(w)
    assert code == 1 and report["guard_failures"] == 6
    assert report["selected"] == report["checked"] == 6
    assert "protected-invalid-date" not in str(report)
    assert w.counts() == before


async def test_read_only_snapshot_is_database_enforced_even_for_local_admin(world):
    w = world
    before = w.counts()
    async with AsyncSession(w.engine) as session:
        await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        assert await session.scalar(text("SHOW transaction_read_only")) == "on"
        with pytest.raises(DBAPIError) as failed:
            await session.execute(
                text("UPDATE canonical_fact_version SET value = value WHERE false")
            )
        original = failed.value.orig
        sqlstate = getattr(original, "sqlstate", None) or getattr(
            getattr(original, "__cause__", None), "sqlstate", None
        )
        assert sqlstate == "25006"
        await session.rollback()
    assert w.counts() == before


def _model_mismatch(*args, **kwargs):
    raise ValueError("response model could not represent the domain value")


async def test_commit_response_model_mismatch_is_invariant_failure_and_rolls_back(
    world, monkeypatch
):
    from brain_api.routes import facts

    w = world
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1"), start=bound("2026-06-01T05:00:00Z")))
    before = w.counts()
    outbox_before = w.scalar("SELECT count(*) FROM outbox_event")
    changes_before = w.scalar("SELECT count(*) FROM canonical_fact_change")
    guard_calls = []
    monkeypatch.setattr(facts.CommitResponseOut, "from_domain", _model_mismatch)
    monkeypatch.setattr(facts, "guard_commit_response", lambda *a, **k: guard_calls.append(1))
    response = await w.post(slot, body)
    assert response.status_code == 500
    assert response.json()["code"] == "contract_invariant_failed"
    assert "could not represent" not in response.text
    assert guard_calls == []
    assert w.counts() == before
    assert w.scalar("SELECT count(*) FROM outbox_event") == outbox_before
    assert w.scalar("SELECT count(*) FROM canonical_fact_change") == changes_before


async def test_read_response_model_mismatch_is_invariant_failure_before_guard(world, monkeypatch):
    from brain_api.routes import facts

    w = world
    slot = await w.slot()
    created = await w.commit_v1(slot, money("1"), start=bound("2026-06-01T05:00:00Z"))
    assert created.status_code == 201, created.text
    before = w.counts()
    guard_calls = []
    monkeypatch.setattr(facts.FactVersionOut, "from_domain", _model_mismatch)
    monkeypatch.setattr(facts, "guard_fact_response", lambda *a, **k: guard_calls.append(1))
    response = await w.read(slot, "2026-07-01T00:00:00Z")
    assert response.status_code == 500
    assert response.json()["code"] == "contract_invariant_failed"
    assert "could not represent" not in response.text
    assert guard_calls == []
    assert w.counts() == before
