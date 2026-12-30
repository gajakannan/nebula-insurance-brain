"""F0010 Step 2 on PostgreSQL: reviewed retraction and correction through the commit
service (ADR-0083 D2-D3a). EX-CHG-001..003; reads at four coordinates; refusals write
no row. Expectations come from the F0010 stories and examples, not from the code."""

from __future__ import annotations

import pytest
from brain_domain.temporal import TemporalReason
from engine.tests.fixtures.temporal import harness as h
from engine.tests.fixtures.temporal.harness import bound, money

_clean_fact_tables = h._clean_fact_tables
database = h.database
world = h.world

START = bound("2026-01-01T06:00:00Z")


def missing(w, state: str = "NOT_FOUND") -> dict:
    return {
        "answer_contract": "fact-answer/v1",
        "state": state,
        "scope": {
            "content_artifact_id": str(w.a.artifact_id),
            "profile_release_ref": "gl-policy-profile/1",
            "pages": [1, 2, 3],
        },
    }


async def seeded(w):  # type: ignore[no-untyped-def]
    """A PRESENT limit committed at 2026-02-01, with one dated source."""
    slot = await w.slot()
    evidence = w.evidence(("2026-01-01", "DAY"))
    first = await w.commit_at(
        slot,
        w.body(money("2000000"), start=START, evidence=[evidence]),
        "2026-02-01T12:00:00Z",
    )
    return slot, evidence, first.fact_version_ids[-1]


def retraction(w, slot, decision, **kw):  # type: ignore[no-untyped-def]
    body = w.body(
        kw.pop("value", None) or missing(w),
        start=kw.pop("start", START),
        change_reason=kw.pop("reason", "retracted"),
        **kw,
    )
    body["review_decision_id"] = str(decision) if decision else None
    return body


async def test_ex_chg_003_retraction_is_a_recorded_time_change(world):
    w = world
    slot, evidence, original = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    result = await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    (successor,) = result.fact_version_ids
    rows = {r["id"]: r for r in w.versions(slot)}
    old, new = rows[str(original)], rows[str(successor)]
    # Same valid range and start basis, new state, no positive evidence, decision linked.
    assert old["valid"] == new["valid"]
    assert new["value"]["state"] == "NOT_FOUND"
    assert new["evidence"] == {"refs": [], "ending_refs": []} or not new["evidence"].get("refs")
    assert new["review_decision_id"] == str(decision)
    assert new["valid_from_basis"] == old["valid_from_basis"]
    assert new["attested_from_value"] == old["attested_from_value"]
    # Close-only: the predecessor's recorded interval ended at the retraction.
    assert old["recorded"].endswith('"2026-03-01 12:00:00+00")')
    # One `retracted` change row links predecessor to successor; nothing else was written.
    assert w.changes(slot)[-1] == ("retracted", original, successor)
    assert [c[0] for c in w.changes(slot)].count("retracted") == 1
    # Four coordinates (S0003 AC2): recorded time decides, valid time does not.
    for valid in ("2026-01-15T12:00:00Z", "2026-06-01T12:00:00Z"):
        before = await w.read(slot, valid, "2026-02-15T00:00:00Z")
        after = await w.read(slot, valid, "2026-03-02T00:00:00Z")
        assert before.json()["value"]["state"] == "PRESENT", (valid, before.text)
        assert after.json()["value"]["state"] == "NOT_FOUND", (valid, after.text)


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"decision": None}, TemporalReason.REVIEW_DECISION_REQUIRED),
        ({"action": "CORRECT"}, TemporalReason.CHANGE_REASON_DECISION_MISMATCH),
        ({"action": "ACCEPT"}, TemporalReason.CHANGE_REASON_DECISION_MISMATCH),
        ({"stale": True}, TemporalReason.REVIEW_DECISION_INVALID),
        ({"value": "explicit"}, TemporalReason.RETRACTION_STATE_INVALID),
        ({"start": bound("2026-01-02T06:00:00Z")}, TemporalReason.RETRACTION_RANGE_MISMATCH),
        ({"reason": None}, TemporalReason.CHANGE_REASON_REQUIRED),
        ({"reason": "split"}, TemporalReason.CHANGE_REASON_RESERVED),
        ({"reason": "merged"}, TemporalReason.CHANGE_REASON_NOT_AVAILABLE),
    ],
)
async def test_refusal_matrix_writes_nothing(world, kwargs, code):
    w = world
    slot, evidence, _ = await seeded(w)
    kw = dict(kwargs)
    decision = (
        None
        if "decision" in kw
        else w.seed_decision(evidence, kw.pop("action", "REJECT"), stale=kw.pop("stale", False))
    )
    kw.pop("decision", None)
    if kw.pop("value", None) == "explicit":
        kw["value"] = {**missing(w), "state": "EXPLICIT_NEGATIVE"}
        kw["value"].pop("scope")
    before = (w.versions(slot), w.changes(slot))
    with pytest.raises(Exception) as refused:
        await w.commit_at(slot, retraction(w, slot, decision, **kw), "2026-03-01T12:00:00Z")
    assert refused.value.code is code, refused.value
    assert (w.versions(slot), w.changes(slot)) == before


async def test_unlinked_decision_is_invalid(world):
    w = world
    slot, _, _ = await seeded(w)
    other_slot = await w.slot()
    other = w.evidence(("2026-01-01", "DAY"))
    await w.commit_at(
        other_slot, w.body(money("1"), start=START, evidence=[other]), "2026-02-01T12:00:00Z"
    )
    foreign = w.seed_decision(other, "REJECT")
    with pytest.raises(Exception) as refused:
        await w.commit_at(slot, retraction(w, slot, foreign), "2026-03-01T12:00:00Z")
    assert refused.value.code is TemporalReason.REVIEW_DECISION_INVALID


async def test_superseded_present_to_missing_stays_refused(world):
    """S0003 AC4: the ADR-0078 D8 guard is unchanged for `superseded`."""
    w = world
    slot, _, _ = await seeded(w)
    with pytest.raises(Exception) as refused:
        await w.commit_at(
            slot,
            w.body(missing(w), start=bound("2026-06-01T05:00:00Z"), change_reason="superseded"),
            "2026-03-01T12:00:00Z",
        )
    assert refused.value.code is TemporalReason.STATE_SUPERSESSION_REFUSED


def limited_reader(w):  # type: ignore[no-untyped-def]
    """Slot grant and ordinary source READ, but not the `acl-secret` source ACL."""
    from uuid import uuid4

    from brain_domain.principal import PrincipalKind
    from brain_testing import fixtures
    from sqlalchemy.orm import Session

    with Session(w.sync_engine) as session, session.begin():
        principal = fixtures.seed_principal(
            session, issuer="urn:f0010:test", subject=f"limited-{uuid4()}", kind=PrincipalKind.USER
        )
        fixtures.seed_grant(
            session, principal.id, *w.a.scope, "TenantMember", source_acl_ids=("acl-public",)
        )
    return principal


async def test_source_closure_denies_copied_attestation_without_the_original_source(world):
    """S0003 AC10 / ADR-0083 D4a: after a retraction, the successor holds no evidence but
    returns the predecessor's attestation dates. A reader who keeps the slot grant but
    cannot read the original source gets the non-disclosing 404 on GET, on the
    validity-unknown read path and on a commit whose response would repeat the dates."""
    w = world
    slot = await w.slot()
    secret = w.evidence(("2026-01-01", "DAY"), source_acl_ids=("acl-secret",))
    await w.commit_at(
        slot, w.body(money("2000000"), start=START, evidence=[secret]), "2026-02-01T12:00:00Z"
    )
    decision = w.seed_decision(secret, "REJECT")
    await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    limited = limited_reader(w)
    full = await w.read(slot, "2026-06-01T12:00:00Z")
    assert full.status_code == 200 and full.json()["value"]["state"] == "NOT_FOUND"
    denied = await w.read(slot, "2026-06-01T12:00:00Z", principal=limited)
    assert denied.status_code == 404, denied.text
    assert str(secret) not in denied.text and "2026-01-01" not in denied.text
    # The same principal reads an ordinary slot whose source is public.
    other = await w.slot()
    public = w.evidence(("2026-01-01", "DAY"))
    ok = await w.commit_v1(other, money("1"), start=START, evidence=[public])
    assert ok.status_code == 201
    assert (await w.read(other, "2026-06-01T12:00:00Z", principal=limited)).status_code == 200
    # A commit by the limited principal whose response would repeat the dates is refused.
    before = w.versions(slot)
    cut = await w.commit_v1(
        slot,
        money("3"),
        start=bound("2026-06-01T05:00:00Z"),
        evidence=[public],
        principal=limited,
    )
    assert cut.status_code == 404, cut.text
    assert w.versions(slot) == before


async def test_http_route_retraction_and_replay(world):
    """S0003 AC8 through the unchanged route: the retraction commits once. Since F0018
    the same request replayed returns the original result and still writes nothing."""
    w = world
    slot, evidence, original = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    body = retraction(w, slot, decision)
    body["expected_current_version_id"] = str(original)
    first = await w.post(slot, body)
    assert first.status_code == 201, first.text
    after = (w.versions(slot), w.changes(slot))
    assert [c[0] for c in after[1]].count("retracted") == 1
    replay = await w.post(slot, body)
    assert replay.status_code == 200, replay.text
    assert replay.json()["fact_version_ids"] == first.json()["fact_version_ids"]
    assert (w.versions(slot), w.changes(slot)) == after
    # The wire refusals keep the problem `code` only.
    unreviewed = retraction(w, slot, None)
    refused = await w.post(slot, unreviewed)
    assert refused.status_code == 422 and refused.json()["code"] in {
        "review_decision_required",
        "retraction_predecessor_not_present",
    }


async def test_rollback_injection_leaves_no_partial_retraction(world):
    """S0003 AC8: a failure after the version and change rows are written rolls back the
    whole commit; the predecessor is still the one current version."""
    from brain_testing.commits import UnverifiedCommitRepository

    class FailsAtOutbox(UnverifiedCommitRepository):
        async def write_outbox(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            raise RuntimeError("injected")

    w = world
    slot, evidence, original = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    before = (w.versions(slot), w.changes(slot))
    with pytest.raises(RuntimeError, match="injected"):
        await w.commit_at(
            slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z", repo=FailsAtOutbox
        )
    assert (w.versions(slot), w.changes(slot)) == before


async def test_retraction_races_a_supersession_without_corruption(world):
    """ADR-0083 proof gate 3: eight writers on one slot, half retractions and half
    supersessions. The slot lock serializes them; whatever interleaving wins, exactly
    one retraction is recorded at most, current versions never overlap, and the
    original value stays readable at its earlier recorded time."""
    import asyncio

    w = world
    slot, evidence, original = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    jobs = []
    for index in range(8):
        accepted = f"2026-03-01T12:00:{index:02d}Z"
        if index % 2:
            body = retraction(w, slot, decision)
        else:
            body = w.body(
                money(str(3000000 + index)),
                start=bound("2026-06-01T05:00:00Z"),
                change_reason="superseded",
            )
        jobs.append(w.commit_at(slot, body, accepted))
    outcomes = await asyncio.gather(*jobs, return_exceptions=True)
    assert any(not isinstance(o, BaseException) for o in outcomes)
    assert [c[0] for c in w.changes(slot)].count("retracted") <= 1
    current = [r for r in w.versions(slot) if r["recorded"].endswith(",)")]
    spans = sorted(r["valid"] for r in current)
    assert len(spans) == len(set(spans))
    old = await w.read(slot, "2026-01-15T12:00:00Z", "2026-02-15T00:00:00Z")
    assert old.json()["value"]["state"] == "PRESENT"


async def test_ex_chg_002_correction_differs_from_supersession_in_stored_rows(world):
    """S0002 AC2/AC4/AC5: the same successor values are `corrected` with a matching CORRECT
    decision and `superseded` without one; stored rows alone tell the two apart."""
    w = world
    rows = {}
    for label in ("corrected", "superseded"):
        slot, evidence, original = await seeded(w)
        kw = {}
        if label == "corrected":
            kw["decision"] = w.seed_decision(evidence, "CORRECT", corrected_value=money("1000000"))
        body = w.body(money("1000000"), start=START, evidence=[evidence], change_reason=label)
        body["review_decision_id"] = str(kw["decision"]) if kw else None
        result = await w.commit_at(slot, body, "2026-03-01T12:00:00Z")
        new = next(r for r in w.versions(slot) if r["id"] == str(result.fact_version_ids[-1]))
        rows[label] = (w.changes(slot)[-1][0], new["review_decision_id"], new["valid"])
    assert rows["corrected"][0] == "corrected" and rows["superseded"][0] == "superseded"
    assert rows["corrected"][1] is not None and rows["superseded"][1] is None
    assert rows["corrected"][2] == rows["superseded"][2]  # same valid range either way


async def test_correction_with_a_different_value_than_reviewed_is_refused(world):
    """S0001 AC7 / fixture C19: same action, slot and state, different value."""
    w = world
    slot, evidence, _ = await seeded(w)
    decision = w.seed_decision(evidence, "CORRECT", corrected_value=money("1000000"))
    body = w.body(money("5000000"), start=START, evidence=[evidence], change_reason="corrected")
    body["review_decision_id"] = str(decision)
    before = (w.versions(slot), w.changes(slot))
    with pytest.raises(Exception) as refused:
        await w.commit_at(slot, body, "2026-03-01T12:00:00Z")
    assert refused.value.code is TemporalReason.CORRECTION_CONTENT_MISMATCH
    assert (w.versions(slot), w.changes(slot)) == before


@pytest.mark.parametrize("state", ["NOT_STATED", "NOT_FOUND"])
async def test_corrected_missing_answer_preserves_temporal_metadata(world, state):
    """Rule R: a reviewed missing answer copies bounds, basis and attestation."""
    w = world
    slot, evidence, original = await seeded(w)
    answer = missing(w, state)
    decision = w.seed_decision(evidence, "CORRECT", corrected_value=answer)
    body = retraction(w, slot, decision, value=answer, reason="corrected", basis="HUMAN")
    result = await w.commit_at(slot, body, "2026-03-01T12:00:00Z")
    (successor,) = result.fact_version_ids
    rows = {row["id"]: row for row in w.versions(slot)}
    old, new = rows[str(original)], rows[str(successor)]
    temporal_fields = [
        key for key in old if key == "valid" or key.startswith(("valid_", "attested_"))
    ]
    assert {key: new[key] for key in temporal_fields} == {key: old[key] for key in temporal_fields}
    assert new["value"] == answer and not new["evidence"].get("refs")
    assert new["change_reason"] == "corrected"
    assert w.changes(slot)[-1] == ("corrected", original, successor)
    before = await w.read(slot, "2026-01-15T12:00:00Z", "2026-02-15T00:00:00Z")
    after = await w.read(slot, "2026-01-15T12:00:00Z", "2026-03-02T00:00:00Z")
    assert before.json()["value"]["state"] == "PRESENT"
    assert after.json()["value"]["state"] == state
    assert before.json()["temporal"] == after.json()["temporal"]


@pytest.mark.parametrize("change", [{"granularity": "MONTH"}, {"zone": "America/Winnipeg"}])
async def test_corrected_missing_answer_refuses_same_instant_with_changed_bound(world, change):
    w = world
    slot, evidence, _ = await seeded(w)
    answer = missing(w)
    decision = w.seed_decision(evidence, "CORRECT", corrected_value=answer)
    body = retraction(
        w, slot, decision, value=answer, reason="corrected", start={**START, **change}
    )
    before = (w.versions(slot), w.changes(slot))
    with pytest.raises(Exception) as refused:
        await w.commit_at(slot, body, "2026-03-01T12:00:00Z")
    assert refused.value.code is TemporalReason.RETRACTION_RANGE_MISMATCH
    assert (w.versions(slot), w.changes(slot)) == before


async def test_decision_without_its_review_audit_is_invalid(world):
    """ADR-0083 D2 step 1: a decision row alone is not proof of reviewer authority."""
    w = world
    slot, evidence, _ = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT", no_audit=True)
    before = (w.versions(slot), w.changes(slot))
    with pytest.raises(Exception) as refused:
        await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    assert refused.value.code is TemporalReason.REVIEW_DECISION_INVALID
    assert (w.versions(slot), w.changes(slot)) == before


def _chain(w, slot, root, length, *, cycle=False):  # type: ignore[no-untyped-def]
    """Replica-role fixture: `length` evidence-less ancestors behind `root`, linked by
    `retracted` change rows (root <- a1 <- a2 ...). With `cycle`, the last ancestor
    links back to the root. Test setup only; app roles cannot do this."""
    import json
    from uuid import uuid4

    import psycopg

    ids = [root]
    with psycopg.connect(w.url, autocommit=True) as c:
        c.execute("SET session_replication_role = replica")
        tenant, kb = c.execute(
            "SELECT tenant_id, knowledge_base_id FROM canonical_fact_version WHERE id = %s", (root,)
        ).fetchone()
        for index in range(length):
            new = uuid4()
            override = {
                "id": str(new),
                "recorded": f'["2024-01-{index + 1:02d}","2024-01-{index + 2:02d}")',
                "evidence": {"refs": [], "ending_refs": []},
            }
            c.execute(
                "INSERT INTO canonical_fact_version SELECT (jsonb_populate_record("
                "NULL::canonical_fact_version, to_jsonb(v) || %s::jsonb)).* "
                "FROM canonical_fact_version v WHERE v.id = %s",
                (json.dumps(override), root),
            )
            c.execute(
                "INSERT INTO canonical_fact_change (id, reason, from_version_id, to_version_id, "
                "tenant_id, knowledge_base_id) VALUES (%s, 'retracted', %s, %s, %s, %s)",
                (uuid4(), new, ids[-1], tenant, kb),
            )
            ids.append(new)
        if cycle:
            c.execute(
                "INSERT INTO canonical_fact_change (id, reason, from_version_id, to_version_id, "
                "tenant_id, knowledge_base_id) VALUES (%s, 'retracted', %s, %s, %s, %s)",
                (uuid4(), ids[-1], root, tenant, kb),
            )
    return ids


async def _retracted(w):  # type: ignore[no-untyped-def]
    slot, evidence, _ = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    result = await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    return slot, result.fact_version_ids[-1]


async def test_source_closure_depth_and_cycle_refuse_non_disclosingly(world):
    """CR-M2 / SEC-L1 (ADR-0083 D4a): a closure deeper than 8 or one that revisits a
    version refuses the whole read, even for a fully authorized reader."""
    w = world
    # Within the depth bound the read still works (7 evidence-less ancestors).
    slot, root = await _retracted(w)
    _chain(w, slot, root, 7)
    ok = await w.read(slot, "2026-06-01T12:00:00Z")
    assert ok.status_code == 200, ok.text
    # Past depth 8.
    slot, root = await _retracted(w)
    _chain(w, slot, root, 10)
    deep = await w.read(slot, "2026-06-01T12:00:00Z")
    assert deep.status_code == 404, deep.text
    # A cycle.
    slot, root = await _retracted(w)
    _chain(w, slot, root, 2, cycle=True)
    cyclic = await w.read(slot, "2026-06-01T12:00:00Z")
    assert cyclic.status_code == 404, cyclic.text
    assert "retracted" not in cyclic.text and str(root) not in cyclic.text


async def test_refusal_is_audited_as_failed_and_writes_no_fact_row(world):
    """S0001 AC6: a policy refusal returns its stable code through the unchanged route,
    the existing durable authorization decision records `operation_outcome = failed`,
    and no version, change, commit or outbox row is written."""
    w = world
    slot, *_ = await seeded(w)
    tables = "canonical_fact_version", "canonical_fact_change", "canonical_commit", "outbox_event"

    def counts():  # type: ignore[no-untyped-def]
        return [w.scalar(f"SELECT count(*) FROM {t}") for t in tables]

    failed_before = w.scalar("SELECT count(*) FROM audit_event WHERE operation_outcome = 'failed'")
    body = await w.prepared(
        slot, w.body(money("3"), start=bound("2026-06-01T05:00:00Z"), change_reason="split")
    )
    before = counts()
    refused = await w.post(slot, body)
    assert refused.status_code == 422 and refused.json()["code"] == "change_reason_reserved"
    assert counts() == before
    failed_after = w.scalar("SELECT count(*) FROM audit_event WHERE operation_outcome = 'failed'")
    assert failed_after > failed_before  # the existing durable decision, not new machinery
