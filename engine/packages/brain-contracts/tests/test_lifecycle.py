"""F0010 Step 3: the four-event vocabulary (ADR-0083 D7). Expectations are EX-CHG-004 and
the effects matrix, drawn from the feature's shared conformance cases."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from brain_contracts.lifecycle import validate_event
from brain_domain.lifecycle import LifecycleEventRejected, LifecycleEventType

ROOT = Path(__file__).resolve().parents[4]
CASES = json.loads(
    (
        ROOT
        / "planning-mds/features/archive/F0010-change-and-retraction-semantics"
        / "contract-examples.json"
    ).read_text()
)["lifecycle_cases"]
VALID = [c for c in CASES if c["valid"]]
INVALID = [c for c in CASES if not c["valid"]]


@pytest.mark.parametrize("case", VALID, ids=[c["id"] for c in VALID])
def test_valid_events_return_their_type(case: dict) -> None:
    assert validate_event(case["input"]).value == case["input"]["event_type"]


def test_the_four_event_types_are_distinct() -> None:
    assert {t.value for t in LifecycleEventType} == {c["input"]["event_type"] for c in VALID}


@pytest.mark.parametrize(
    ("case_id", "code"),
    [
        ("lifecycle-deletion-with-retracted-reason", "lifecycle_event_substitution"),
        ("lifecycle-retraction-removes-content", "lifecycle_event_substitution"),
        ("lifecycle-deletion-as-retraction", "lifecycle_event_substitution"),
        ("lifecycle-unknown-event", "lifecycle_event_invalid"),
    ],
)
def test_substitution_and_unknown_events_are_refused(case_id: str, code: str) -> None:
    case = next(c for c in INVALID if c["id"] == case_id)
    with pytest.raises(LifecycleEventRejected) as refused:
        validate_event(case["input"])
    assert refused.value.code == code


def test_a_retraction_carrying_a_deletion_field_is_substitution() -> None:
    retraction = next(c for c in VALID if c["input"]["event_type"] == "CANONICAL_RETRACTED")
    event = dict(retraction["input"])
    event["tombstone_ids"] = []
    with pytest.raises(LifecycleEventRejected) as refused:
        validate_event(event)
    assert refused.value.code == "lifecycle_event_substitution"


def test_only_retraction_names_a_changed_canonical_version() -> None:
    changed = {
        c["input"]["event_type"]
        for c in VALID
        if c["input"]["effects"]["canonical_versions"].startswith("NAMED_VERSION_CLOSED")
    }
    assert changed == {"CANONICAL_RETRACTED"}
