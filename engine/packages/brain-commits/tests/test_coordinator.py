"""F0018: refusal taxonomy, request identity and basis form, without a database."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from brain_commits.coordinator import basis_document, fingerprint, normalize
from brain_commits.derivations import DELIVERED_RULES, MAX_DEPTH, DerivationRecorder
from brain_commits.ports import AuthorizedMutation, CitedDocument, CitedSources
from brain_contracts.schema_runtime import ContractRef, validate_contract
from brain_domain.commits import (
    REFUSALS,
    AssertionRevision,
    CommitBasis,
    CommitReason,
    CommitRefused,
    DerivationDependencies,
    DerivationInput,
    PolicyVersionRef,
    ReasonFamily,
    ResultRef,
)
from brain_domain.fact_answers import AnswerReason
from brain_domain.facts import ChangeReason, CommitProposal
from brain_domain.temporal import TemporalReason

NOW = datetime(2026, 6, 1, tzinfo=UTC)


def proposal(**changes) -> CommitProposal:  # type: ignore[no-untyped-def]
    base = CommitProposal(
        slot_id=uuid4(),
        value={"b": 1, "a": "é"},
        valid_from=NOW,
        valid_to=None,
        change_reason=None,
        evidence_refs=(uuid4(), uuid4()),
        review_decision_id=None,
        source_received_at=NOW,
        artifact_created_at=NOW,
        assertion_created_at=NOW,
        expected_current_version_id=None,
        idempotency_key="key-00001",
    )
    return replace(base, **changes)


def basis(**changes) -> CommitBasis:  # type: ignore[no-untyped-def]
    base = CommitBasis(
        context_key="EX-GL-001:issued-terms",
        assertions=(AssertionRevision(uuid4(), 1), AssertionRevision(uuid4(), 2)),
        ontology_release_ref="none",
        contract_bundle_sha256="a" * 64,
        source_attestation_ids=(uuid4(), uuid4()),
        expected_source_policy=PolicyVersionRef(uuid4(), 3),
    )
    return replace(base, **changes)


def test_every_reason_has_exactly_one_status_and_only_two_families_refer() -> None:
    reasons = (
        {r.value for r in CommitReason}
        | {r.value for r in TemporalReason}
        | {r.value.lower() for r in AnswerReason}
    )
    assert set(REFUSALS) == reasons
    for code, refusal in REFUSALS.items():
        assert refusal.status in {202, 400, 409, 422, 500, 503}, code
        if refusal.status == 202:
            assert refusal.family is ReasonFamily.SOURCE_AUTHORITY, code
        if refusal.family is ReasonFamily.TEMPORAL_ADJUDICATION:
            assert refusal.status == 422, code
        if refusal.status in {400, 409, 500, 503}:
            assert refusal.family is None, code


def test_order_and_zone_do_not_change_the_identity_of_a_request() -> None:
    original, stated = proposal(), basis()
    bytes_ = normalize(original, stated)
    chicago = timezone(timedelta(hours=-6))
    same = replace(
        original,
        value={"a": "é", "b": 1},
        evidence_refs=(*original.evidence_refs[::-1], original.evidence_refs[0]),
        source_received_at=NOW.astimezone(chicago),
    )
    reordered = replace(
        stated,
        assertions=stated.assertions[::-1],
        source_attestation_ids=stated.source_attestation_ids[::-1],
    )
    assert normalize(same, reordered) == bytes_


@pytest.mark.parametrize(
    "change",
    [
        {"value": {"b": 1.0, "a": "é"}},
        {"value": {"b": 2, "a": "é"}},
        {"valid_to": NOW},
        {"change_reason": ChangeReason.CORRECTED},
        {"evidence_refs": (uuid4(),)},
        {"review_decision_id": uuid4()},
        {"expected_current_version_id": uuid4()},
        {"temporal": {"contract": "fact-temporal/v1"}},
        {"source_received_at": NOW + timedelta(microseconds=1)},
    ],
)
def test_any_other_difference_is_another_request(change) -> None:  # type: ignore[no-untyped-def]
    original = proposal()
    assert normalize(replace(original, **change), None) != normalize(original, None)


def test_the_basis_is_part_of_the_request_but_not_of_the_proposal() -> None:
    original = proposal()
    cited = CitedSources((AssertionRevision(uuid4(), 1),), (CitedDocument(uuid4(), ()),), ())
    assert normalize(original, None) != normalize(original, basis())
    # One task per proposal: neither the key nor the expected version makes another.
    retried = replace(original, idempotency_key="other-key", expected_current_version_id=uuid4())
    assert fingerprint(retried, cited) == fingerprint(original, cited)
    revised = replace(cited, assertions=(replace(cited.assertions[0], revision=2),))
    assert fingerprint(original, revised) != fingerprint(original, cited)


def test_a_value_without_a_json_form_is_an_invalid_request() -> None:
    with pytest.raises(CommitRefused, match="invalid_request"):
        normalize(proposal(value={"amount": float("nan")}), None)


def test_the_basis_document_follows_its_contract() -> None:
    derivation = DerivationDependencies(
        uuid4(), uuid4(), "rule", "1", uuid4(), (DerivationInput(uuid4(), uuid4()),), ()
    )
    for stated in (
        basis(),
        basis(context_key=None, expected_source_policy=None, source_attestation_ids=()),
        basis(derivation=derivation),
    ):
        validate_contract(
            ContractRef("canonical-commit-basis-v1", "1"),
            basis_document(stated),
            profile="portable-json/v1",
        )


# --- derivation closure (S0007 AC2) -------------------------------------------------------


class Edges:
    """version -> (slot, inputs, evidence); every decision is current."""

    def __init__(self, edges) -> None:  # type: ignore[no-untyped-def]
        self.edges = edges

    async def decision_is_current(self, _decision, _scope) -> bool:  # type: ignore[no-untyped-def]
        return True

    async def input_edges(self, versions, _scope):  # type: ignore[no-untyped-def]
        return {v: self.edges[v] for v in versions if v in self.edges}


RULES = frozenset({("rule", "1")})


async def closure(edges, *inputs, scope=None, evidence=(), rules=RULES):  # type: ignore[no-untyped-def]
    own = (uuid4(), uuid4())
    dependencies = DerivationDependencies(
        *(scope or own), "rule", "1", uuid4(), tuple(inputs), tuple(evidence)
    )
    context = AuthorizedMutation(uuid4(), own, uuid4(), uuid4(), "trace")
    recorder = DerivationRecorder(Edges(edges), lambda: NOW, rules)  # type: ignore[arg-type]
    return await recorder.validate(context, dependencies)


async def test_the_input_closure_is_exact_bounded_and_acyclic() -> None:
    slot, evidence = uuid4(), uuid4()
    chain = [uuid4() for _ in range(MAX_DEPTH + 1)]

    def linked(length, loop=False):  # type: ignore[no-untyped-def]
        used = chain[:length]
        after = [*used[1:], used[0] if loop else None]
        return {v: (slot, (n,) if n else (), (evidence,)) for v, n in zip(used, after, strict=True)}

    first = DerivationInput(slot, chain[0])
    assert await closure(linked(MAX_DEPTH), first) == {chain[0]: (evidence,)}
    refused = [
        closure(linked(MAX_DEPTH + 1), first),  # too deep
        closure(linked(3, loop=True), first),  # cyclic
        closure({}, first),  # missing or foreign
        closure(linked(2)),  # no input
        closure(linked(2), first, first),  # repeated
        closure(linked(2), DerivationInput(uuid4(), chain[0])),  # another slot's version
        closure(linked(2), first, scope=(uuid4(), uuid4())),  # another owner
        closure(linked(2), first, evidence=[uuid4()]),  # evidence no input has
        closure({chain[0]: (slot, (), tuple(uuid4() for _ in range(256)))}, first),  # too many
        closure(linked(2), first, rules=DELIVERED_RULES),  # F0018 delivers no rule
    ]
    for attempt in refused:
        with pytest.raises(CommitRefused, match="derivation_closure_refused"):
            await attempt


async def test_an_assessment_result_has_no_producer_yet() -> None:
    context = AuthorizedMutation(uuid4(), (uuid4(), uuid4()), uuid4(), uuid4(), "trace")
    recorder = DerivationRecorder(Edges({}), lambda: NOW)  # type: ignore[arg-type]
    with pytest.raises(CommitRefused, match="derivation_closure_refused"):
        await recorder.record(context, ResultRef("ASSESSMENT", uuid4()), None)  # type: ignore[arg-type]
