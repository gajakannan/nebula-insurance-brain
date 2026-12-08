"""Pure domain lifecycle vocabulary; payload schema tests live in brain-contracts."""

from brain_domain.lifecycle import SUBSTITUTION_CODE, LifecycleEventRejected, LifecycleEventType


def test_the_four_event_types_are_distinct() -> None:
    assert {kind.value for kind in LifecycleEventType} == {
        "SOURCE_WITHDRAWN",
        "CANONICAL_RETRACTED",
        "ACCESS_REVOKED",
        "AUTHORIZED_DELETION",
    }


def test_rejection_carries_only_the_stable_code() -> None:
    error = LifecycleEventRejected(SUBSTITUTION_CODE)
    assert error.code == str(error) == "lifecycle_event_substitution"
