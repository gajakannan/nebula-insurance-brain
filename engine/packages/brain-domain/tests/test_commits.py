"""F0018 governed-commit carriers: refusal taxonomy, intervals and basis comparison."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from brain_domain.commits import (
    CLOSING_EVENTS,
    REFUSALS,
    AssertionRevision,
    CommitBasis,
    CommitReason,
    CommitRefused,
    DerivationDependencies,
    EffectiveInterval,
    OperatorRefused,
    PolicyVersionRef,
    ReasonFamily,
    ReferralEventType,
)
from brain_domain.fact_answers import AnswerReason
from brain_domain.temporal import TemporalReason

SOURCE_AUTHORITY = {
    "source_authority_required",
    "source_authority_no_rule",
    "source_attestation_required",
    "source_withdrawn",
    "source_authority_conflict",
    "source_not_authoritative",
}
ADJUDICABLE = {
    TemporalReason.START_UNATTESTED.value,
    TemporalReason.ATTESTATION_MISMATCH.value,
    TemporalReason.SUCCESSION_START_UNANCHORED.value,
    TemporalReason.STATE_SUPERSESSION_REFUSED.value,
    TemporalReason.ETERNAL_CONFLICT.value,
}


def day(number: int) -> datetime:
    return datetime(2026, 1, number, tzinfo=UTC)


def interval(start: int | None, end: int | None) -> EffectiveInterval:
    return EffectiveInterval(
        None if start is None else day(start), None if end is None else day(end)
    )


def test_refusal_taxonomy() -> None:
    known = (
        {reason.value for reason in CommitReason}
        | {reason.value for reason in TemporalReason}
        | {reason.value.lower() for reason in AnswerReason}
    )
    assert set(REFUSALS) == known


def test_only_source_authority_and_adjudicable_temporal_codes_refer() -> None:
    by_family = {
        family: {code for code, refusal in REFUSALS.items() if refusal.family is family}
        for family in ReasonFamily
    }
    assert by_family == {
        ReasonFamily.SOURCE_AUTHORITY: SOURCE_AUTHORITY,
        ReasonFamily.TEMPORAL_ADJUDICATION: ADJUDICABLE,
    }
    assert {code for code, refusal in REFUSALS.items() if refusal.refers} == (
        SOURCE_AUTHORITY | ADJUDICABLE
    )


def test_a_source_authority_referral_is_accepted_for_review_and_no_refusal_is_a_success() -> None:
    assert {REFUSALS[code].status for code in SOURCE_AUTHORITY} == {202}
    assert all(
        refusal.status >= 400 for code, refusal in REFUSALS.items() if code not in SOURCE_AUTHORITY
    )


@pytest.mark.parametrize(
    ("reason", "status"),
    [
        (CommitReason.INVALID_REQUEST, 400),
        (CommitReason.ASSERTION_INELIGIBLE, 422),
        (CommitReason.DERIVATION_CLOSURE_REFUSED, 422),
        (CommitReason.CONCURRENT_COMMIT, 409),
        (CommitReason.IDEMPOTENCY_PAYLOAD_MISMATCH, 409),
        (CommitReason.UNAVAILABLE, 503),
        (CommitReason.CONTRACT_INVARIANT_FAILED, 500),
    ],
)
def test_a_refusal_carries_its_code_and_class_only(reason: CommitReason, status: int) -> None:
    cited = (uuid4(),)
    refused = CommitRefused(reason.value, assertion_ids=cited)
    assert (str(refused), refused.code) == (reason.value, reason.value)
    assert refused.classification.status == status
    assert not refused.classification.refers
    assert refused.assertion_ids == cited
    assert refused.current_basis is None


def test_an_unclassified_code_cannot_be_raised() -> None:
    with pytest.raises(KeyError):
        CommitRefused("not_a_known_code")


def test_an_operator_refusal_shows_its_code_only() -> None:
    refused = OperatorRefused("capability_missing")
    assert (str(refused), refused.code) == ("capability_missing", "capability_missing")


def test_closing_events_are_the_three_closed_types() -> None:
    assert {event for event in ReferralEventType if event.value.startswith("CLOSED_")} == (
        CLOSING_EVENTS
    )


@pytest.mark.parametrize(
    ("policy", "proposed", "covers"),
    [
        ((None, None), (None, None), True),
        ((1, 10), (1, 10), True),
        ((1, 10), (2, 9), True),
        ((5, 10), (4, 9), False),
        ((1, 10), (2, 11), False),
        ((1, 10), (None, 9), False),
        ((1, 10), (2, None), False),
        ((1, None), (2, None), True),
        ((None, 10), (None, 10), True),
    ],
)
def test_a_policy_covers_only_the_complete_proposed_interval(
    policy: tuple[int | None, int | None], proposed: tuple[int | None, int | None], covers: bool
) -> None:
    other = interval(*proposed)
    assert interval(*policy).covers(other.start, other.end) is covers


@pytest.mark.parametrize(
    ("left", "right", "overlaps"),
    [
        ((1, 5), (4, 9), True),
        ((1, 5), (5, 9), False),
        ((1, 5), (6, 9), False),
        ((None, 5), (4, None), True),
        ((None, 5), (5, None), False),
        ((None, None), (3, 4), True),
    ],
)
def test_overlap_is_half_open_and_symmetric(
    left: tuple[int | None, int | None], right: tuple[int | None, int | None], overlaps: bool
) -> None:
    first, second = interval(*left), interval(*right)
    assert first.overlaps(second) is overlaps
    assert second.overlaps(first) is overlaps


A, B = AssertionRevision(UUID(int=1), 1), AssertionRevision(UUID(int=2), 1)
BASIS = CommitBasis(
    context_key="gl",
    assertions=(A, B),
    ontology_release_ref="insurance-gl@1",
    contract_bundle_sha256="0" * 64,
    source_attestation_ids=(UUID(int=3), UUID(int=4)),
    expected_source_policy=PolicyVersionRef(UUID(int=5), 1),
)


def test_a_basis_matches_without_regard_to_the_order_of_its_sets() -> None:
    assert BASIS.matches(
        replace(BASIS, assertions=(B, A), source_attestation_ids=(UUID(int=4), UUID(int=3)))
    )


def test_a_submitted_derivation_does_not_change_the_comparison() -> None:
    derivation = DerivationDependencies(uuid4(), uuid4(), "rule", "1", uuid4(), (), ())
    assert replace(BASIS, derivation=derivation).matches(BASIS)


@pytest.mark.parametrize(
    "current",
    [
        replace(BASIS, context_key=None),
        replace(BASIS, assertions=(A,)),
        replace(BASIS, assertions=(A, AssertionRevision(B.assertion_id, 2))),
        replace(BASIS, ontology_release_ref="insurance-gl@2"),
        replace(BASIS, contract_bundle_sha256="1" * 64),
        replace(BASIS, source_attestation_ids=(UUID(int=3),)),
        replace(BASIS, expected_source_policy=PolicyVersionRef(UUID(int=5), 2)),
        replace(BASIS, expected_source_policy=None),
    ],
)
def test_any_changed_member_makes_the_basis_stale(current: CommitBasis) -> None:
    assert not BASIS.matches(current)
