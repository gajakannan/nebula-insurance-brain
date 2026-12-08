"""F0010 Step 1: the pure change-reason policy over the shared `change-reason-policy/v1`
cases (ADR-0083 D1-D3a, D8). Expectations come from the planning fixtures in the
feature's `contract-examples.json`, not from the code."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from brain_domain.facts import ChangeReason
from brain_domain.temporal import TemporalKind
from brain_temporal.change_policy import (
    Allow,
    PolicyInput,
    RefusalCode,
    Refuse,
    evaluate,
)

ROOT = Path(__file__).resolve().parents[4]
FIXTURES = json.loads(
    (
        ROOT
        / "planning-mds/features/archive/F0010-change-and-retraction-semantics"
        / "contract-examples.json"
    ).read_text()
)
CASES = FIXTURES["evaluation_cases"]


def build(case: dict) -> PolicyInput:
    return PolicyInput(
        reason=ChangeReason(case["reason"]) if case["reason"] else None,
        caller_supplied=case["caller_supplied"],
        temporal_kind=TemporalKind(case["temporal_kind"]),
        identity_v1=case["identity_v1"],
        predecessor_state=case["predecessor_state"],
        successor_state=case["successor_state"],
        same_range=case["same_range"],
        end_revision=case["end_revision"],
        answer_changed=case["answer_changed"],
        decision_action=case["decision_action"],
        reviewed_answer_matches=case["reviewed_answer_matches"],
    )


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_shared_policy_cases(case: dict) -> None:
    result = evaluate(build(case))
    expected = case["expected"]
    if expected["outcome"] == "ALLOW":
        assert isinstance(result, Allow)
    else:
        assert result == Refuse(RefusalCode(expected["code"]))


def test_refusal_codes_are_the_contract_set() -> None:
    assert {c.value for c in RefusalCode} == set(FIXTURES["policy_positive"]["refusal_codes"])


def test_every_contract_code_is_exercised_or_a_placement_code() -> None:
    exercised = {c["expected"]["code"] for c in CASES if "code" in c["expected"]}
    untested = {c.value for c in RefusalCode} - exercised
    # `review_decision_invalid` is service-derived (decision resolution) and tested below;
    # `succession_start_unanchored` is the shipped placement guard.
    assert untested == {"review_decision_invalid", "succession_start_unanchored"}


def test_invalid_decision_is_refused_before_action_mismatch() -> None:
    base = build(CASES[4])  # C05 retracted ok
    refused = evaluate(_with(base, decision_valid=False))
    assert refused == Refuse(RefusalCode.REVIEW_DECISION_INVALID)


@pytest.mark.parametrize("predecessor", [None, "NOT_STATED", "NOT_FOUND", "EXPLICIT_NEGATIVE"])
def test_corrected_missing_answer_requires_present_predecessor(predecessor: str | None) -> None:
    result = evaluate(
        PolicyInput(
            reason=ChangeReason.CORRECTED,
            caller_supplied=True,
            temporal_kind=TemporalKind.STATE,
            identity_v1=True,
            predecessor_state=predecessor,
            successor_state="NOT_FOUND",
            same_range=True,
            end_revision=False,
            answer_changed=True,
            decision_action="CORRECT",
            reviewed_answer_matches=True,
        )
    )
    assert result == Refuse(RefusalCode.RETRACTION_PREDECESSOR_NOT_PRESENT)


def _with(i: PolicyInput, **changes: object) -> PolicyInput:
    from dataclasses import replace

    return replace(i, **changes)


def test_policy_table_matches_the_positive_document() -> None:
    rules = {r["reason"]: r for r in FIXTURES["policy_positive"]["rules"]}
    active = {r for r, rule in rules.items() if rule["status"] == "ACTIVE"}
    assert active == {"superseded", "corrected", "retracted"}
    for reason in ChangeReason:
        assert reason.value in rules, reason  # three-way enum agreement (domain side)
    assert len(rules) == len(ChangeReason)
