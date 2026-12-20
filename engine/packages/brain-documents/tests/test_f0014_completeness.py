"""F0014-S0006 pure evaluator: states, components, triggers, schedule and processing.

Synthetic members and assertions only; the profile is the committed
`gl-policy-package@1` from `insurance-documents@1`.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from brain_documents.authority import AuthorityDenied, require_all, require_keys
from brain_documents.completeness import (
    COVERAGE_FORM,
    DECLARATIONS,
    EDITION_PREDICATE,
    ENDORSEMENT,
    FORM_PREDICATE,
    FORMS_SCHEDULE,
    TRIGGER_PREDICATE,
    Member,
    MemberClassification,
    TypedAssertion,
    evaluate,
    form_identity,
)

REPO = Path(__file__).resolve().parents[4]
LOCK = json.loads((REPO / "ontology/releases/insurance-documents/1/profiles.json").read_text())
PACKAGE = next(p for p in LOCK["profiles"] if p["id"] == "gl-policy-package")
PROFILE, DIGEST = PACKAGE["normalized"], PACKAGE["digest"]
OCCURRENCE = "insurance.coverage-trigger.occurrence"
CLAIMS_MADE = "insurance.coverage-trigger.claims-made"
T0 = datetime(2026, 12, 1, tzinfo=UTC)


def form(value: str, scheme: str = "iso") -> dict[str, str]:
    return {
        "type": "identifier",
        "scheme": scheme,
        "identifier_type": "form-number",
        "value": value,
    }


def member(
    kind: str,
    *,
    form_id: dict[str, str] | None = None,
    edition: str | None = None,
    run: str | None = None,
    mode: str | None = None,
    at: datetime = T0,
) -> Member:
    return Member(
        artifact_id=uuid4(),
        document_version_id=uuid4(),
        classification=MemberClassification(uuid4(), kind, form_id, edition, at),
        latest_run_status=run,
        job_mode=mode,
    )


def fact(m: Member, predicate: str, value: Any, subject: UUID | None = None) -> TypedAssertion:
    return TypedAssertion(uuid4(), m.document_version_id, predicate, subject or uuid4(), value)


def trigger(m: Member, value: str) -> TypedAssertion:
    return fact(m, TRIGGER_PREDICATE, {"type": "code", "value": value})


def scheduled(m: Member, number: str, edition: str | None = None) -> list[TypedAssertion]:
    subject = uuid4()
    out = [fact(m, FORM_PREDICATE, form(number), subject)]
    if edition is not None:
        out.append(fact(m, EDITION_PREDICATE, {"type": "text", "value": edition}, subject))
    return out


def by_id(result: Any) -> dict[str, dict[str, Any]]:
    return {c["id"]: c for c in result.components}


def run(members: list[Member], facts: list[TypedAssertion]) -> Any:
    return evaluate(PROFILE, members, facts, profile_digest=DIGEST)


def test_ac2_complete_with_schedule_entries_received() -> None:
    dec = member(DECLARATIONS, run="COMPLETE")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"), mode="CONTENT_ONLY")
    sched = member(FORMS_SCHEDULE, run="COMPLETE")
    erp = member(
        ENDORSEMENT, form_id=form("EX-ERP-01", "example"), edition="04 13", mode="CONTENT_ONLY"
    )
    facts = [
        trigger(dec, OCCURRENCE),
        *scheduled(sched, "CG 00 01"),
        fact(sched, FORM_PREDICATE, form("EX-ERP-01", "example"), (s := uuid4())),
        fact(sched, EDITION_PREDICATE, {"type": "text", "value": "04 13"}, s),
    ]
    result = run([dec, cg, sched, erp], facts)
    assert result.state == "COMPLETE", result.components
    assert {c["status"] for c in result.components} == {"RECEIVED"}
    assert by_id(result)["coverage-form"]["received_by"] == str(cg.artifact_id)
    assert by_id(result)["coverage-form"]["expected"]["form"] == {
        "scheme": "iso",
        "identifier_type": "form-number",
        "value": "CG 00 01",
    }


def test_ac3_ex_own_002_missing_endorsement_is_named() -> None:
    dec = member(DECLARATIONS, run="COMPLETE")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"))
    sched = member(FORMS_SCHEDULE, run="COMPLETE")
    facts = [trigger(dec, OCCURRENCE), *scheduled(sched, "EX-ERP-01")]
    result = run([dec, cg, sched], facts)
    assert result.state == "INCOMPLETE"
    missing = [c for c in result.components if c["status"] == "MISSING"]
    assert len(missing) == 1
    assert missing[0]["expected"]["form"]["value"] == "EX-ERP-01"
    assert missing[0]["id"] == "scheduled-forms:iso:form-number:EX-ERP-01"


def test_ac4_unprocessed_schedule_and_unknown_trigger_are_undetermined() -> None:
    dec = member(DECLARATIONS, run="COMPLETE")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"))
    sched = member(FORMS_SCHEDULE, mode="CONTENT_ONLY")
    result = run([dec, cg, sched], [trigger(dec, OCCURRENCE)])
    assert result.state == "UNDETERMINED"
    assert by_id(result)["scheduled-forms"]["reason"] == "SCHEDULE_NOT_PROCESSED"
    # A COMPLETE schedule run with no entries yet is not evidence of an empty schedule.
    empty = run([dec, cg, member(FORMS_SCHEDULE, run="COMPLETE")], [trigger(dec, OCCURRENCE)])
    assert by_id(empty)["scheduled-forms"]["reason"] == "SCHEDULE_NOT_PROCESSED"
    unknown = run([dec, cg], [])
    assert unknown.state == "UNDETERMINED"
    assert by_id(unknown)["coverage-form"]["reason"] == "COVERAGE_TRIGGER_UNKNOWN"
    # A known missing component still makes it INCOMPLETE (A7).
    assert run([cg], []).state == "INCOMPLETE"


def test_ac6_edition_rule_and_form_identity() -> None:
    dec = member(DECLARATIONS, run="COMPLETE")
    sched = member(FORMS_SCHEDULE, run="COMPLETE")
    wrong = member(ENDORSEMENT, form_id=form("EX-ERP-01"), edition="01 01")
    right = member(ENDORSEMENT, form_id=form("EX-ERP-01"), edition="04 13")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"), edition="any edition")
    facts = [trigger(dec, OCCURRENCE), *scheduled(sched, "EX-ERP-01", "04 13")]
    assert run([dec, cg, sched, wrong], facts).state == "INCOMPLETE"
    assert run([dec, cg, sched, right], facts).state == "COMPLETE"
    # R5: the trigger-matched form states no edition, so any edition satisfies it.
    assert (
        by_id(run([dec, cg], [trigger(dec, OCCURRENCE)]))["coverage-form"]["status"] == "RECEIVED"
    )
    # Another issuer is another form; a coverage form never satisfies an endorsement kind
    # it is not classified as.
    other = member(COVERAGE_FORM, form_id=form("CG 00 01", "acme"))
    assert (
        by_id(run([dec, other], [trigger(dec, OCCURRENCE)]))["coverage-form"]["status"] == "MISSING"
    )
    assert form_identity({"scheme": "iso"}) is None and form_identity(None) is None


def test_ac8_corrected_classification_removes_satisfaction() -> None:
    dec = member(DECLARATIONS, run="COMPLETE")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"))
    before = run([dec, cg], [trigger(dec, OCCURRENCE)])
    assert before.state == "COMPLETE"
    corrected = Member(
        cg.artifact_id,
        cg.document_version_id,
        MemberClassification(uuid4(), "insurance.document-kind.loss-run", None, None, T0),
    )
    after = run([dec, corrected], [trigger(dec, OCCURRENCE)])
    assert after.state == "INCOMPLETE" and after.inputs_digest != before.inputs_digest


def test_ac10_trigger_set_empty_one_conflict_and_same_value_pair() -> None:
    dec, dec2 = member(DECLARATIONS, run="COMPLETE"), member(DECLARATIONS, run="COMPLETE")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"))
    cm = member(COVERAGE_FORM, form_id=form("CG 00 02"))
    conflict = run([dec, cg, cm], [trigger(dec, OCCURRENCE), trigger(dec, CLAIMS_MADE)])
    assert by_id(conflict)["coverage-form"] == {
        "id": "coverage-form",
        "status": "UNDETERMINED",
        "expected": {"document_kind": COVERAGE_FORM},
        "reason": "COVERAGE_TRIGGER_CONFLICT",
    }
    assert conflict.state == "UNDETERMINED"
    two_members = run([dec, dec2, cg], [trigger(dec, OCCURRENCE), trigger(dec2, CLAIMS_MADE)])
    assert by_id(two_members)["coverage-form"]["reason"] == "COVERAGE_TRIGGER_CONFLICT"
    same = run([dec, dec2, cg], [trigger(dec, OCCURRENCE), trigger(dec2, OCCURRENCE)])
    assert same.state == "COMPLETE"
    claims = run([dec, cm], [trigger(dec, CLAIMS_MADE)])
    assert by_id(claims)["coverage-form"]["received_by"] == str(cm.artifact_id)
    # Conflict never yields COMPLETE, and a known missing component still wins.
    assert run([dec], [trigger(dec, OCCURRENCE), trigger(dec, CLAIMS_MADE)]).state == "UNDETERMINED"
    lone = run([cg], [])
    assert lone.state == "INCOMPLETE"
    # Triggers asserted on non-declarations members are ignored.
    stray = run([dec, cg], [trigger(cg, CLAIMS_MADE), trigger(dec, OCCURRENCE)])
    assert stray.state == "COMPLETE"


def test_processing_freshness_and_digest_stability() -> None:
    dec = member(DECLARATIONS, run="COMPLETE", at=T0)
    cg = member(
        COVERAGE_FORM, form_id=form("CG 00 01"), mode="CONTENT_ONLY", at=T0 + timedelta(days=1)
    )
    pending = member(ENDORSEMENT, form_id=form("X"), at=T0 - timedelta(days=1))
    result = run([dec, cg, pending], [trigger(dec, OCCURRENCE)])
    statuses = {p["artifact_id"]: p["status"] for p in result.processing}
    assert statuses == {
        str(dec.artifact_id): "COMPLETE",
        str(cg.artifact_id): "NOT_INTERPRETED",
        str(pending.artifact_id): "NOT_PROCESSED",
    }
    assert result.source_freshness == T0 + timedelta(days=1)
    again = run([pending, cg, dec], [trigger(dec, OCCURRENCE)])
    assert again.inputs_digest == result.inputs_digest and again.components == result.components
    assert run([], []).source_freshness is None


def test_no_schedule_member_expects_declarations_and_trigger_form_only() -> None:
    dec = member(DECLARATIONS, run="COMPLETE")
    cg = member(COVERAGE_FORM, form_id=form("CG 00 01"))
    result = run([dec, cg], [trigger(dec, OCCURRENCE)])
    assert [c["id"] for c in result.components] == ["declarations", "coverage-form"]


def test_unclassified_member_satisfies_nothing() -> None:
    ghost = Member(uuid4(), uuid4(), None)
    result = run([ghost], [])
    assert by_id(result)["declarations"]["status"] == "MISSING"
    assert result.processing[0]["status"] == "NOT_PROCESSED"


def test_require_all_denies_empty_and_any_denial() -> None:
    calls: list[list[UUID]] = []

    def decide(keys: Any) -> list[bool]:
        calls.append(list(keys))
        return [True] * len(keys)

    with pytest.raises(AuthorityDenied):
        require_all(decide, [])
    assert calls == []  # D8: decide is never called with no key
    a, b = uuid4(), uuid4()
    require_all(decide, [a, b, a])
    assert calls == [[a, b]]
    with pytest.raises(AuthorityDenied):
        require_all(lambda keys: [True, False], [a, b])
    with pytest.raises(AuthorityDenied):
        require_all(lambda keys: [True], [a, b])  # a short answer is a denial
    with pytest.raises(AuthorityDenied):
        require_keys([])
    assert require_keys([a, a, b]) == [a, b]
