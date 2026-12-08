"""F0010 change-reason policy (Proposed ADR-0083 D1-D3a).

One pure function decides every canonical commit's change reason: no I/O, no clock,
no database. The commit service derives the inputs under the slot lock (including
the server-derived `answer_changed` and `reviewed_answer_matches`, which a caller
never supplies) and refuses before any effect. The shared fixture cases of the
`change-reason-policy/v1` contract run through `evaluate` unchanged.

Precedence (ADR-0083 D3a): reason availability, then review decision, then
information state and range, then the existing placement guards (which stay in
`brain_temporal.commit`)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from brain_domain.facts import ChangeReason
from brain_domain.temporal import TemporalKind

MISSING_STATES = frozenset({"NOT_STATED", "NOT_FOUND"})
SUPERSESSION_STATES = frozenset({"PRESENT", "EXPLICIT_NEGATIVE"})


class RefusalCode(StrEnum):
    """The closed `change-reason-policy/v1` refusal-code set (RFC 7807 `code`).

    `state_supersession_refused`, `succession_start_unanchored` and
    `eternal_conflict` are shipped F0008/F0012 codes; the policy emits the first
    and last, the placement guard keeps emitting the middle one."""

    CHANGE_REASON_RESERVED = "change_reason_reserved"
    CHANGE_REASON_NOT_AVAILABLE = "change_reason_not_available"
    CHANGE_REASON_REQUIRED = "change_reason_required"
    CHANGE_REASON_DECISION_MISMATCH = "change_reason_decision_mismatch"
    CORRECTION_CONTENT_MISMATCH = "correction_content_mismatch"
    REVIEW_DECISION_REQUIRED = "review_decision_required"
    REVIEW_DECISION_INVALID = "review_decision_invalid"
    RETRACTION_STATE_INVALID = "retraction_state_invalid"
    RETRACTION_RANGE_MISMATCH = "retraction_range_mismatch"
    RETRACTION_PREDECESSOR_NOT_PRESENT = "retraction_predecessor_not_present"
    RETRACTION_LEGACY_SLOT = "retraction_legacy_slot"
    STATE_SUPERSESSION_REFUSED = "state_supersession_refused"
    SUCCESSION_START_UNANCHORED = "succession_start_unanchored"
    ETERNAL_CONFLICT = "eternal_conflict"


# Reasons a caller may not supply, and why (ADR-0083 D1).
_SERVER_ONLY = frozenset({ChangeReason.SPLIT})
_RESERVED = frozenset({ChangeReason.EXPIRED, ChangeReason.INVALIDATED, ChangeReason.MERGED})
# The review decision action that selects each reviewed reason (D1 selection rule).
REQUIRED_DECISION_ACTION = {
    ChangeReason.CORRECTED: "CORRECT",
    ChangeReason.RETRACTED: "REJECT",
}


@dataclass(frozen=True, slots=True)
class Allow:
    """The proposal may proceed to the placement guards."""

    reason: ChangeReason


@dataclass(frozen=True, slots=True)
class Refuse:
    code: RefusalCode


@dataclass(frozen=True, slots=True)
class PolicyInput:
    """One evaluation. `predecessor_state`/`successor_state` are the fact-answer/v1
    information states; `predecessor_state` is None when no current version
    overlaps. `decision_action` is None when no decision resolved (absent id);
    `decision_valid` is False when an id was given but fails ADR-0083 D2 steps 1-3
    or 4's resolution. `reviewed_answer_matches` is None when not evaluated."""

    reason: ChangeReason | None
    caller_supplied: bool
    temporal_kind: TemporalKind
    identity_v1: bool
    predecessor_state: str | None
    successor_state: str | None
    same_range: bool
    end_revision: bool
    answer_changed: bool
    decision_action: str | None = None
    decision_valid: bool = True
    reviewed_answer_matches: bool | None = None


def default_reason(reason: ChangeReason | None) -> ChangeReason:
    """A succession or end revision with no explicit reason is `superseded` (shipped)."""
    return reason or ChangeReason.SUPERSEDED


def evaluate(i: PolicyInput) -> Allow | Refuse:
    # Stage 1 - the reason itself.
    reason = i.reason
    if reason is None:
        if i.predecessor_state == "PRESENT" and i.successor_state in MISSING_STATES:
            return Refuse(RefusalCode.CHANGE_REASON_REQUIRED)
        reason = ChangeReason.SUPERSEDED
    if reason in _SERVER_ONLY:
        return Refuse(RefusalCode.CHANGE_REASON_RESERVED)
    if reason in _RESERVED:
        return Refuse(RefusalCode.CHANGE_REASON_NOT_AVAILABLE)

    # A legacy pilot slot keeps the pilot shape: it has no information state to retract.
    if reason is ChangeReason.RETRACTED and not i.identity_v1:
        return Refuse(RefusalCode.RETRACTION_LEGACY_SLOT)

    # Stage 2 - the review decision (D2). Legacy pilot slots cannot carry reviewed
    # `corrected` (no information state), so the decision stage is identity-v1 only.
    required = REQUIRED_DECISION_ACTION.get(reason)
    if required is not None and i.identity_v1:
        if i.decision_action is None and i.decision_valid:
            return Refuse(RefusalCode.REVIEW_DECISION_REQUIRED)
        if not i.decision_valid:
            return Refuse(RefusalCode.REVIEW_DECISION_INVALID)
        if i.decision_action != required:
            return Refuse(RefusalCode.CHANGE_REASON_DECISION_MISMATCH)
        if reason is ChangeReason.CORRECTED and i.reviewed_answer_matches is not True:
            return Refuse(RefusalCode.CORRECTION_CONTENT_MISMATCH)

    # Stage 3 - information state and range (D3, D3a).
    if reason is ChangeReason.RETRACTED:
        if i.predecessor_state != "PRESENT":
            return Refuse(RefusalCode.RETRACTION_PREDECESSOR_NOT_PRESENT)
        if i.successor_state not in MISSING_STATES:
            return Refuse(RefusalCode.RETRACTION_STATE_INVALID)
        if not i.same_range:
            return Refuse(RefusalCode.RETRACTION_RANGE_MISMATCH)
        return Allow(reason)
    if not i.identity_v1:
        return Allow(reason)
    if reason is ChangeReason.CORRECTED:
        if i.successor_state in MISSING_STATES:
            if i.predecessor_state != "PRESENT":
                return Refuse(RefusalCode.RETRACTION_PREDECESSOR_NOT_PRESENT)
            if not i.same_range:
                return Refuse(RefusalCode.RETRACTION_RANGE_MISMATCH)
        return Allow(reason)
    # superseded
    if i.temporal_kind is TemporalKind.ETERNAL:
        if i.answer_changed:
            return Refuse(RefusalCode.ETERNAL_CONFLICT)
        return Allow(reason)
    if i.predecessor_state == "PRESENT" and i.successor_state not in SUPERSESSION_STATES:
        return Refuse(RefusalCode.STATE_SUPERSESSION_REFUSED)
    return Allow(reason)
