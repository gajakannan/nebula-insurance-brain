"""F0010 on PostgreSQL: reviewed `corrected`/`retracted` replacement of an ETERNAL fact
through the real route (ADR-0083 D3a; fixtures C15, C16, C17, C22; EX-CHG-007).
Closes code-review finding CR-M1: ETERNAL was previously proven at service level only."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from engine.tests.fixtures import ontology as fx
from engine.tests.fixtures.factslots.harness import _clean_fact_tables, database

onto_world = fx.onto_world
__all__ = ["_clean_fact_tables", "database"]

ORG_KEY = "fnd:accountOrganization@v1"
ETERNAL = {"contract": "fact-temporal/v1", "valid_to_state": "OPEN"}


def present(entity_id: UUID) -> dict:
    return {
        "answer_contract": "fact-answer/v1",
        "state": "PRESENT",
        "value": {"type": "entity_ref", "entity_id": str(entity_id)},
    }


def missing(w: Any) -> dict:
    return {
        "answer_contract": "fact-answer/v1",
        "state": "NOT_FOUND",
        "scope": {
            "content_artifact_id": str(w.a.artifact_id),
            "profile_release_ref": "gl-policy-profile/1",
            "pages": [1],
        },
    }


def seed_decision(
    w: Any, action: str, *, assertion: UUID | None = None, corrected_value: dict | None = None
) -> tuple[UUID, UUID]:
    """A review decision with its review-route audit event. `assertion` reuses an
    existing assertion so a second decision targets the same fact."""
    import psycopg

    tenant, kb = w.a.scope
    reviewer = w.steward.id
    batch, item, decision = uuid4(), uuid4(), uuid4()
    sha = hashlib.sha256(str(decision).encode()).hexdigest()
    with psycopg.connect(w.url) as c:
        if assertion is None:
            assertion = uuid4()
            c.execute(
                "INSERT INTO assertion (id, origin, version, subject_type, slot_type, value, "
                "interpretation_basis, tenant_id, knowledge_base_id, semantic_contract_version) "
                "VALUES (%s, 'MACHINE_EXTRACTION', 1, 'Policy', 'x', '{}'::jsonb, 'EXPLICIT', "
                "%s, %s, 1)",
                (assertion, tenant, kb),
            )
            # F0018: a reviewed missing answer rests on the source that was reviewed.
            c.execute(
                "INSERT INTO assertion_evidence (id, assertion_id, artifact_id, precision, "
                "tenant_id, knowledge_base_id) VALUES (%s, %s, %s, 'block', %s, %s)",
                (uuid4(), assertion, w.a.artifact_id, tenant, kb),
            )
        corrected = None
        if corrected_value is not None:
            corrected = uuid4()
            c.execute(
                "INSERT INTO assertion (id, origin, version, subject_type, slot_type, value, "
                "interpretation_basis, tenant_id, knowledge_base_id, semantic_contract_version, "
                "original_assertion_id) VALUES (%s, 'HUMAN_REVIEW', 1, 'Policy', 'x', '{}'::jsonb, "
                "'EXPLICIT', %s, %s, 1, %s)",
                (corrected, tenant, kb, assertion),
            )
        c.execute(
            "INSERT INTO review_batch (id, assembling_principal_id, tenant_id, knowledge_base_id) "
            "VALUES (%s, %s, %s, %s)",
            (batch, reviewer, tenant, kb),
        )
        c.execute(
            "INSERT INTO review_item (id, type, status, assertion_id, assertion_version, "
            "tenant_id, knowledge_base_id, review_batch_id) VALUES "
            "(%s, 'EXTRACTION_CORRECTION', 'decided', %s, 1, %s, %s, %s)",
            (item, assertion, tenant, kb, batch),
        )
        c.execute(
            "INSERT INTO review_decision (id, review_item_id, review_batch_id, action, "
            "reason_code, corrected_value, corrected_assertion_id, reviewer_principal_id, "
            "assertion_version, stale, event_sha256, tenant_id, knowledge_base_id) VALUES "
            "(%s, %s, %s, %s, %s, %s::jsonb, %s, %s, 1, false, %s, %s, %s)",
            (
                decision,
                item,
                batch,
                action,
                "MISREAD_VALUE" if action != "ACCEPT" else None,
                json.dumps(corrected_value) if corrected_value is not None else None,
                corrected,
                reviewer,
                sha,
                tenant,
                kb,
            ),
        )
        c.execute(
            "INSERT INTO audit_event (id, actor_principal_id, resource_type, resource_id, action, "
            "decision, reason_code, policy_hash, grant_revision, trace_id, event_type, "
            "operation_outcome, payload) VALUES (%s, %s, 'review_item', %s, %s, true, 'n/a', "
            "'f0010-fixture', 1, %s, 'review_decision_recorded', 'succeeded', %s::jsonb)",
            (
                uuid4(),
                reviewer,
                item,
                action,
                sha,
                json.dumps({"review_decision_id": str(decision)}),
            ),
        )
        if corrected is not None:
            c.execute(
                "INSERT INTO learning_candidate_reservation (id, tenant_id, knowledge_base_id, "
                "review_decision_id, original_assertion_id, corrected_assertion_id, "
                "reviewer_principal_id, reserved_at) VALUES (%s, %s, %s, %s, %s, %s, %s, "
                "(SELECT decided_at AT TIME ZONE 'UTC' FROM review_decision WHERE id = %s))",
                (uuid4(), tenant, kb, decision, assertion, corrected, reviewer, decision),
            )
    return decision, assertion


async def commit(w: Any, slot: UUID, value: dict, *, reason: str | None, decision: UUID | None):
    now = datetime.now(UTC).isoformat()
    body = {
        "value": value,
        "temporal": ETERNAL,
        "change_reason": reason,
        "evidence_refs": [],
        "review_decision_id": str(decision) if decision else None,
        "source_received_at": now,
        "artifact_created_at": now,
        "assertion_created_at": now,
        "expected_current_version_id": None,
        "idempotency_key": f"f0010-{uuid4()}",
    }
    actor = w.service
    return await w.post(slot, body, principal=actor, client=w.release_client(actor))


async def started(w: Any) -> tuple[UUID, UUID, UUID, UUID]:
    """An ETERNAL slot holding `org`, its first version cited a decision on assertion A."""
    from engine.tests.integration.test_temporal_kind_activation import key, resolve

    release = fx.foundation()
    await w.install(release)
    slot = (await resolve(w, key(w, ORG_KEY, release.ref))).slot_id
    org, other = w.entity(w.a), w.entity(w.a)
    first, assertion = seed_decision(w, "ACCEPT")
    ok = await commit(w, slot, present(org), reason=None, decision=first)
    assert ok.status_code == 201, ok.text
    return slot, org, other, assertion


def current(w: Any, slot: UUID) -> list[tuple]:
    return w.rows(
        "SELECT value->>'state', lower_inf(valid), upper_inf(valid), temporal_kind, "
        "review_decision_id FROM canonical_fact_version WHERE slot_id = %s "
        "AND upper_inf(recorded)",
        slot,
    )


async def test_c15_reviewed_retraction_keeps_the_unbounded_valid_range(onto_world):
    w = onto_world
    slot, org, _, assertion = await started(w)
    decision, _ = seed_decision(w, "REJECT", assertion=assertion)
    response = await commit(w, slot, missing(w), reason="retracted", decision=decision)
    assert response.status_code == 201, response.text
    assert current(w, slot) == [("NOT_FOUND", True, True, "ETERNAL", decision)]
    reasons = w.rows(
        "SELECT c.reason FROM canonical_fact_change c JOIN canonical_fact_version v "
        "ON v.id = c.to_version_id WHERE v.slot_id = %s ORDER BY c.created_at",
        slot,
    )
    assert [r[0] for r in reasons][-1] == "retracted"
    # The original is still readable at its earlier recorded time (recorded-time only).
    async with w.release_client(w.service) as client:
        now = await client.get(f"/facts/{slot}")
        assert now.json()["value"]["state"] == "NOT_FOUND"
        earlier = w.scalar(
            "SELECT lower(recorded) FROM canonical_fact_version WHERE slot_id = %s "
            "ORDER BY lower(recorded) LIMIT 1",
            slot,
        )
        before = await client.get(
            f"/facts/{slot}", params={"knownAsOf": earlier.astimezone(UTC).isoformat()}
        )
    assert before.json()["value"]["state"] == "PRESENT"


async def test_c16_c22_reviewed_correction_must_match_the_reviewed_value(onto_world):
    w = onto_world
    slot, org, other, assertion = await started(w)
    third = w.entity(w.a)
    decision, _ = seed_decision(w, "CORRECT", assertion=assertion, corrected_value=present(other))
    wrong = await commit(w, slot, present(third), reason="corrected", decision=decision)
    assert wrong.status_code == 422 and wrong.json()["code"] == "correction_content_mismatch"
    assert current(w, slot)[0][0] == "PRESENT"
    ok = await commit(w, slot, present(other), reason="corrected", decision=decision)
    assert ok.status_code == 201, ok.text
    (row,) = current(w, slot)
    assert row[1:4] == (True, True, "ETERNAL") and row[4] == decision


async def test_c17_unreviewed_changed_answer_is_still_a_conflict(onto_world):
    w = onto_world
    slot, _, other, _ = await started(w)
    for reason in (None, "superseded"):
        refused = await commit(w, slot, present(other), reason=reason, decision=None)
        assert refused.status_code == 422 and refused.json()["code"] == "eternal_conflict"
    assert len(current(w, slot)) == 1
