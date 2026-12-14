"""F0013-S0004: release-qualified money identity and answer-boundary guards."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from brain_domain.authx import ResourceKey, ResourceType
from brain_domain.fact_answers import AnswerReason, FactAnswerRejected
from brain_domain.fact_slots import PredicateKey, SlotReason, SlotRejected
from brain_factslots.answers import FactAnswerPolicy
from brain_factslots.predicates import StaticPredicateRegistry, contract_from_row
from brain_factslots.resolution import FactSlotResolver

EACH = "insurance.limit-basis.each-occurrence"
AGGREGATE = "insurance.limit-basis.general-aggregate"
CLASS = "insurance.limit-basis"
NOW = datetime(2026, 12, 11, tzinfo=UTC)
SOURCES = (ResourceKey(ResourceType.CONTENT_ARTIFACT, UUID(int=7)),)


def row(*, release="insurance-gl/1", codes=frozenset({EACH, AGGREGATE})):
    return SimpleNamespace(
        release_ref=release,
        predicate_key="gl:limit@v1",
        cardinality="SINGLE",
        value_type="money",
        temporal_kind="STATE",
        normalized={
            "qualifiers": [
                {"name": "basis", "value_type": "code", "required": True, "code_of": CLASS},
                {
                    "name": "location",
                    "value_type": "entity_ref",
                    "required": False,
                    "range": "insurance.location",
                },
            ]
        },
        qualifier_code_values={CLASS: codes},
    )


def key(scene, contract, basis=EACH, **extra):
    return {
        "schema_version": 1,
        "knowledge_base_id": str(scene.kb),
        "subject_entity_id": str(scene.subject),
        "predicate_key": str(contract.key),
        "predicate_release_ref": contract.release_ref,
        "qualifiers": {"basis": {"type": "code", "value": basis}},
        **extra,
    }


def answer(basis=EACH, *, amount="1000000", currency="USD"):
    return {
        "answer_contract": "fact-answer/v1",
        "state": "PRESENT",
        "value": {"type": "money", "amount": amount, "currency": currency, "basis": basis},
    }


async def resolve(scene, registry, request):
    return await FactSlotResolver(registry, scene.store, clock=lambda: NOW).resolve(
        request,
        authorized_scope=(scene.tenant, scene.kb),
        source_keys=SOURCES,
        actor_id=uuid4(),
    )


async def test_recorded_release_code_membership_is_closed_before_any_slot_write(scene):
    first = contract_from_row(row(codes=frozenset({EACH})))
    later = contract_from_row(row(release="insurance-gl/2", codes=frozenset({EACH, AGGREGATE})))
    registry = StaticPredicateRegistry((first, later))
    with pytest.raises(SlotRejected) as exc:
        await resolve(scene, registry, key(scene, first, AGGREGATE))
    assert exc.value.reason == SlotReason.QUALIFIER_CODE_UNKNOWN
    assert not scene.store.slots and not scene.store.events
    assert (await resolve(scene, registry, key(scene, later, AGGREGATE))).outcome == "CREATED"


@pytest.mark.parametrize("codes", [frozenset(), frozenset({"unrelated.class.code"})])
async def test_empty_or_different_release_code_class_never_accepts_unknown_value(scene, codes):
    contract = contract_from_row(row(codes=codes))
    with pytest.raises(SlotRejected) as exc:
        await resolve(scene, StaticPredicateRegistry((contract,)), key(scene, contract))
    assert exc.value.reason == SlotReason.QUALIFIER_CODE_UNKNOWN
    assert not scene.store.slots


async def test_distinct_bases_have_distinct_slots_and_matching_answers_round_trip(scene):
    contract = contract_from_row(row())
    registry = StaticPredicateRegistry((contract,))
    each = await resolve(scene, registry, key(scene, contract, EACH))
    aggregate = await resolve(scene, registry, key(scene, contract, AGGREGATE))
    assert each.slot_id != aggregate.slot_id
    policy = FactAnswerPolicy(registry, scene.store)
    canonical = await policy.canonical_value(
        each.slot_id, answer(), authorized_scope=(scene.tenant, scene.kb)
    )
    assert canonical["value"] == answer()["value"]
    with pytest.raises(FactAnswerRejected) as exc:
        await policy.canonical_value(
            each.slot_id, answer(AGGREGATE), authorized_scope=(scene.tenant, scene.kb)
        )
    assert exc.value.reason == AnswerReason.BASIS_QUALIFIER_MISMATCH
    assert not scene.store.answers


async def test_missing_basis_precedes_stored_basis_comparison(scene):
    contract = contract_from_row(row())
    registry = StaticPredicateRegistry((contract,))
    slot = await resolve(scene, registry, key(scene, contract))
    raw = answer()
    del raw["value"]["basis"]
    with pytest.raises(FactAnswerRejected) as exc:
        await FactAnswerPolicy(registry, scene.store).canonical_value(
            slot.slot_id, raw, authorized_scope=(scene.tenant, scene.kb)
        )
    assert exc.value.reason == AnswerReason.BASIS_REQUIRED


async def test_no_declared_basis_keeps_static_money_compatibility(scene):
    contract = replace(contract_from_row(row()), qualifiers=())
    registry = StaticPredicateRegistry((contract,))
    slot = await resolve(scene, registry, key(scene, contract, qualifiers={}))
    canonical = await FactAnswerPolicy(registry, scene.store).canonical_value(
        slot.slot_id, answer(AGGREGATE, amount="-1.2345"), authorized_scope=(scene.tenant, scene.kb)
    )
    assert canonical["value"]["amount"] == "-1.2345"


async def test_non_present_answer_has_no_basis_value_to_compare(scene):
    contract = contract_from_row(row())
    registry = StaticPredicateRegistry((contract,))
    slot = await resolve(scene, registry, key(scene, contract))
    raw = {"answer_contract": "fact-answer/v1", "state": "NOT_PROCESSED"}
    assert (
        await FactAnswerPolicy(registry, scene.store).canonical_value(
            slot.slot_id, raw, authorized_scope=(scene.tenant, scene.kb)
        )
        == raw
    )


@pytest.mark.parametrize(
    ("amount", "currency"),
    [("-1", "USD"), ("1.001", "USD"), ("1.1", "JPY"), ("1.0001", "KWD")],
)
async def test_gl_money_refuses_negative_and_excess_minor_units_without_rounding(
    scene, amount, currency
):
    contract = contract_from_row(row())
    registry = StaticPredicateRegistry((contract,))
    slot = await resolve(scene, registry, key(scene, contract))
    with pytest.raises(FactAnswerRejected) as exc:
        await FactAnswerPolicy(registry, scene.store).canonical_value(
            slot.slot_id,
            answer(amount=amount, currency=currency),
            authorized_scope=(scene.tenant, scene.kb),
        )
    assert exc.value.reason == AnswerReason.DECIMAL_INVALID
    assert not scene.store.answers


@pytest.mark.parametrize(
    ("amount", "currency", "expected"),
    [
        ("1.000", "USD", "1"),
        ("-0.00", "USD", "0"),
        ("123456789012345678901234567890.12", "USD", "123456789012345678901234567890.12"),
        ("1.234", "KWD", "1.234"),
        ("1.2345", "CLF", "1.2345"),
        ("1.23456789", "XAU", "1.23456789"),
    ],
)
async def test_gl_money_preserves_exact_declared_scale_and_unbounded_na_values(
    scene, amount, currency, expected
):
    contract = contract_from_row(row())
    registry = StaticPredicateRegistry((contract,))
    slot = await resolve(scene, registry, key(scene, contract))
    canonical = await FactAnswerPolicy(registry, scene.store).canonical_value(
        slot.slot_id,
        answer(amount=amount, currency=currency),
        authorized_scope=(scene.tenant, scene.kb),
    )
    assert canonical["value"]["amount"] == expected


@pytest.mark.parametrize("namespace", ["test", "fnd", "prop"])
@pytest.mark.parametrize("amount", ["-1", "1.234"])
async def test_any_basis_qualified_money_is_guarded_whatever_its_namespace(
    scene, namespace, amount
):
    # ADR-0084 amendment (run 2026-12-13-bc44f6c0, FR-ARCH-01): the guard keys on
    # the declared basis qualifier, so a future line-of-business module's coverage
    # amount is refused the same way as gl:limit, with no engine change.
    contract = replace(contract_from_row(row()), key=PredicateKey(namespace, "limit", 1))
    registry = StaticPredicateRegistry((contract,))
    slot = await resolve(scene, registry, key(scene, contract))
    with pytest.raises(FactAnswerRejected) as exc:
        await FactAnswerPolicy(registry, scene.store).canonical_value(
            slot.slot_id, answer(amount=amount), authorized_scope=(scene.tenant, scene.kb)
        )
    assert exc.value.reason == AnswerReason.DECIMAL_INVALID
