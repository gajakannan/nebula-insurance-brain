"""F0010 Step 2 service-level proof over the in-memory repository: ETERNAL reviewed change
(ADR-0083 D3a, fixtures C15-C17, C21, C22), content binding (D2 step 4) and legacy
refusals. PostgreSQL proof of STATE retraction is in tests/integration/test_f0010_*."""

from __future__ import annotations

from uuid import uuid4

import pytest
from brain_domain.facts import ChangeReason, ReviewDecisionFacts
from brain_domain.temporal import (
    DatePrecision,
    DocumentDate,
    TemporalKind,
    TemporalReason,
    TemporalRejected,
)
from brain_temporal.commit import CanonicalCommitService

from .conftest import commit_with_proof  # noqa: TID252
from .test_temporal_service import block, current, money, proposal, utc  # noqa: TID252

ETERNAL = {"contract": "fact-temporal/v1", "valid_to_state": "OPEN"}


def code(value: str) -> dict:
    return {
        "answer_contract": "fact-answer/v1",
        "state": "PRESENT",
        "value": {"type": "code", "value": value},
    }


def absent(name: str = "NOT_FOUND") -> dict:
    return {"answer_contract": "fact-answer/v1", "state": name, "scope": {"pages": [1]}}


class Policy:
    """Pass-through answer policy; `kind` plays the F0012 predicate-contract kind."""

    def __init__(self, kind: TemporalKind) -> None:
        self.kind = kind

    async def canonical_value(self, slot_id, value, *, authorized_scope):  # type: ignore[no-untyped-def]
        return value

    async def temporal_kind(self, slot_id, *, authorized_scope):  # type: ignore[no-untyped-def]
        return self.kind


@pytest.fixture
def clock():  # type: ignore[no-untyped-def]
    return [utc("2026-01-10T00:00:00Z")]


@pytest.fixture
def eternal(repository, clock):  # type: ignore[no-untyped-def]
    slot = uuid4()
    repository.seed_slot(slot, identity_v1=True)
    service = CanonicalCommitService(
        repository, clock=lambda: clock[0], answer_policy=Policy(TemporalKind.ETERNAL)
    )
    return service, slot


async def run(service, repository, slot, value, temporal, clock, at, **kw):  # type: ignore[no-untyped-def]
    clock[0] = utc(at)
    return await commit_with_proof(
        service,
        proposal(slot, value, temporal, **kw),
        authorized_scope=repository.scope,
    )


def decide(repository, action, corrected=None):  # type: ignore[no-untyped-def]
    decision = uuid4()
    repository.decisions = getattr(repository, "decisions", {})
    repository.decisions[decision] = ReviewDecisionFacts(action=action, corrected_value=corrected)
    return decision


async def seed(service, repository, slot, clock):  # type: ignore[no-untyped-def]
    await run(service, repository, slot, code("GL"), ETERNAL, clock, "2026-01-10T00:00:00Z")


async def refused(coro, expected: TemporalReason) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(TemporalRejected) as error:
        await coro
    assert error.value.code is expected


async def test_c17_changed_eternal_answer_is_still_a_conflict(eternal, repository, clock):  # type: ignore[no-untyped-def]
    service, slot = eternal
    await seed(service, repository, slot, clock)
    await refused(
        run(
            service,
            repository,
            slot,
            code("Property"),
            ETERNAL,
            clock,
            "2026-02-01T00:00:00Z",
            reason=ChangeReason.SUPERSEDED,
        ),
        TemporalReason.ETERNAL_CONFLICT,
    )
    await refused(
        run(service, repository, slot, code("Property"), ETERNAL, clock, "2026-02-01T00:00:00Z"),
        TemporalReason.ETERNAL_CONFLICT,
    )


async def test_c21_unchanged_eternal_answer_replaces_whole(eternal, repository, clock):  # type: ignore[no-untyped-def]
    service, slot = eternal
    await seed(service, repository, slot, clock)
    await run(
        service,
        repository,
        slot,
        code("GL"),
        ETERNAL,
        clock,
        "2026-02-01T00:00:00Z",
        reason=ChangeReason.SUPERSEDED,
    )
    (only,) = current(repository, slot)
    assert only.value == code("GL") and only.valid_start is None and only.valid_end is None


async def test_c16_reviewed_correction_replaces_eternal_whole(eternal, repository, clock):  # type: ignore[no-untyped-def]
    service, slot = eternal
    await seed(service, repository, slot, clock)
    decision = decide(repository, "CORRECT", code("Property"))
    await run(
        service,
        repository,
        slot,
        code("Property"),
        ETERNAL,
        clock,
        "2026-02-01T00:00:00Z",
        reason=ChangeReason.CORRECTED,
        decision=decision,
    )
    (only,) = current(repository, slot)
    assert only.value == code("Property") and only.valid_start is None
    assert only.temporal is not None and only.temporal.kind is TemporalKind.ETERNAL
    assert only.review_decision_id == decision
    assert repository.changes[-1]["reason"] is ChangeReason.CORRECTED


async def test_c22_correction_must_match_the_reviewed_content(eternal, repository, clock):  # type: ignore[no-untyped-def]
    service, slot = eternal
    await seed(service, repository, slot, clock)
    decision = decide(repository, "CORRECT", code("Property"))
    before = dict(repository.versions)
    await refused(
        run(
            service,
            repository,
            slot,
            code("Marine"),
            ETERNAL,
            clock,
            "2026-02-01T00:00:00Z",
            reason=ChangeReason.CORRECTED,
            decision=decision,
        ),
        TemporalReason.CORRECTION_CONTENT_MISMATCH,
    )
    assert repository.versions == before


async def test_c15_reviewed_retraction_keeps_eternal_valid_time(eternal, repository, clock):  # type: ignore[no-untyped-def]
    service, slot = eternal
    await seed(service, repository, slot, clock)
    (original,) = current(repository, slot)
    decision = decide(repository, "REJECT")
    await run(
        service,
        repository,
        slot,
        absent(),
        ETERNAL,
        clock,
        "2026-02-01T00:00:00Z",
        reason=ChangeReason.RETRACTED,
        decision=decision,
    )
    (successor,) = current(repository, slot)
    assert successor.id != original.id and successor.value["state"] == "NOT_FOUND"
    assert successor.valid_start is None and successor.valid_end is None
    assert successor.evidence_refs == () and successor.review_decision_id == decision
    assert repository.versions[original.id].recorded_end == utc("2026-02-01T00:00:00Z")
    assert repository.changes[-1] == {
        "reason": ChangeReason.RETRACTED,
        "from_version_id": original.id,
        "to_version_id": successor.id,
        "scope": repository.scope,
    }
    assert len(repository.outbox) == 2  # the seed commit and the retraction, once each


async def test_eternal_retraction_refusals_write_nothing(eternal, repository, clock):  # type: ignore[no-untyped-def]
    service, slot = eternal
    await seed(service, repository, slot, clock)
    snapshot = (dict(repository.versions), list(repository.changes))
    cases = [
        (None, TemporalReason.REVIEW_DECISION_REQUIRED, absent()),
        (
            decide(repository, "CORRECT", absent()),
            TemporalReason.CHANGE_REASON_DECISION_MISMATCH,
            absent(),
        ),
        (decide(repository, "REJECT"), TemporalReason.RETRACTION_STATE_INVALID, code("GL")),
        (uuid4(), TemporalReason.REVIEW_DECISION_INVALID, absent()),  # unresolvable id
    ]
    for decision, expected, value in cases:
        await refused(
            run(
                service,
                repository,
                slot,
                value,
                ETERNAL,
                clock,
                "2026-02-01T00:00:00Z",
                reason=ChangeReason.RETRACTED,
                decision=decision,
            ),
            expected,
        )
    assert (dict(repository.versions), list(repository.changes)) == snapshot


async def test_corrected_to_missing_needs_the_decisions_missing_answer(repository, clock):  # type: ignore[no-untyped-def]
    slot = uuid4()
    repository.seed_slot(slot, identity_v1=True)
    service = CanonicalCommitService(
        repository, clock=lambda: clock[0], answer_policy=Policy(TemporalKind.STATE)
    )
    await run(service, repository, slot, money("2"), block(), clock, "2026-01-10T00:00:00Z")
    different_scope = decide(
        repository, "CORRECT", {**absent("NOT_STATED"), "scope": {"pages": [9]}}
    )
    await refused(
        run(
            service,
            repository,
            slot,
            absent("NOT_STATED"),
            block(),
            clock,
            "2026-02-01T00:00:00Z",
            reason=ChangeReason.CORRECTED,
            decision=different_scope,
        ),
        TemporalReason.CORRECTION_CONTENT_MISMATCH,
    )


@pytest.mark.parametrize("kind", list(TemporalKind))
@pytest.mark.parametrize("state", ["NOT_STATED", "NOT_FOUND"])
async def test_corrected_missing_answer_copies_predecessor_temporal(repository, clock, kind, state):  # type: ignore[no-untyped-def]
    slot = uuid4()
    repository.seed_slot(slot, identity_v1=True)
    service = CanonicalCommitService(repository, clock=lambda: clock[0], answer_policy=Policy(kind))
    temporal = (
        ETERNAL
        if kind is TemporalKind.ETERNAL
        else block(end_state="BOUNDED", end="2026-01-02T06:00:00Z")
    )
    evidence = uuid4()
    repository.document_dates[evidence] = DocumentDate("2026-01-01", DatePrecision.DAY)
    await run(
        service,
        repository,
        slot,
        money("2"),
        temporal,
        clock,
        "2026-01-10T00:00:00Z",
        evidence=(evidence,),
    )
    (original,) = current(repository, slot)
    corrected = absent(state)
    decision = decide(repository, "CORRECT", corrected)
    requested = dict(temporal)
    if kind is not TemporalKind.ETERNAL:
        requested["valid_from_basis"] = "HUMAN"
    await run(
        service,
        repository,
        slot,
        corrected,
        requested,
        clock,
        "2026-02-01T00:00:00Z",
        reason=ChangeReason.CORRECTED,
        decision=decision,
    )
    (successor,) = current(repository, slot)
    assert successor.temporal == original.temporal
    assert successor.value == corrected and successor.evidence_refs == ()
    assert successor.change_reason is ChangeReason.CORRECTED
    assert repository.changes[-1]["reason"] is ChangeReason.CORRECTED
    assert repository.versions[original.id].recorded_end == utc("2026-02-01T00:00:00Z")


@pytest.mark.parametrize("bound_name", ["valid_from", "valid_to"])
async def test_corrected_missing_answer_refuses_changed_bound_metadata(
    repository, clock, bound_name
):  # type: ignore[no-untyped-def]
    slot = uuid4()
    repository.seed_slot(slot, identity_v1=True)
    service = CanonicalCommitService(
        repository, clock=lambda: clock[0], answer_policy=Policy(TemporalKind.STATE)
    )
    temporal = block(end_state="BOUNDED", end="2026-01-02T06:00:00Z")
    await run(service, repository, slot, money("2"), temporal, clock, "2026-01-10T00:00:00Z")
    corrected = absent()
    decision = decide(repository, "CORRECT", corrected)
    requested = {**temporal, bound_name: {**temporal[bound_name], "zone": "America/Winnipeg"}}
    before = (dict(repository.versions), list(repository.changes), list(repository.outbox))
    await refused(
        run(
            service,
            repository,
            slot,
            corrected,
            requested,
            clock,
            "2026-02-01T00:00:00Z",
            reason=ChangeReason.CORRECTED,
            decision=decision,
        ),
        TemporalReason.RETRACTION_RANGE_MISMATCH,
    )
    assert (repository.versions, repository.changes, repository.outbox) == before


async def test_legacy_slot_cannot_be_retracted(repository, clock):  # type: ignore[no-untyped-def]
    slot = uuid4()
    repository.seed_slot(slot)
    service = CanonicalCommitService(repository, clock=lambda: clock[0])
    await refused(
        commit_with_proof(
            service,
            proposal(
                slot,
                {"amount": 1},
                None,
                valid_from=utc("2026-01-01T00:00:00Z"),
                reason=ChangeReason.RETRACTED,
            ),
            authorized_scope=repository.scope,
        ),
        TemporalReason.RETRACTION_LEGACY_SLOT,
    )
    assert not repository.versions


async def test_reserved_and_server_only_reasons_are_refused_before_any_effect(repository, clock):  # type: ignore[no-untyped-def]
    slot = uuid4()
    repository.seed_slot(slot, identity_v1=True)
    service = CanonicalCommitService(
        repository, clock=lambda: clock[0], answer_policy=Policy(TemporalKind.STATE)
    )
    for reason, expected in (
        (ChangeReason.SPLIT, TemporalReason.CHANGE_REASON_RESERVED),
        (ChangeReason.EXPIRED, TemporalReason.CHANGE_REASON_NOT_AVAILABLE),
        (ChangeReason.INVALIDATED, TemporalReason.CHANGE_REASON_NOT_AVAILABLE),
        (ChangeReason.MERGED, TemporalReason.CHANGE_REASON_NOT_AVAILABLE),
    ):
        await refused(
            run(
                service,
                repository,
                slot,
                money("2"),
                block(),
                clock,
                "2026-01-10T00:00:00Z",
                reason=reason,
            ),
            expected,
        )
    assert not repository.versions and not repository.commits
