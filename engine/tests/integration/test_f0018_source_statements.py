"""F0018-S0002 AC4 with stored version 2 assertions: what the source says, its qualifiers
and its silence decide whether it supports an answer (review findings CR-F18-15, -16)."""

from __future__ import annotations

import pytest
from brain_testing.factslots import AGGREGATE_LIMIT
from engine.tests.fixtures.assertions import harness as f6
from engine.tests.fixtures.commits.harness import START
from engine.tests.fixtures.temporal.harness import ENVELOPE, TemporalWorld, bound, money
from engine.tests.integration import test_factslot_names as f7

database, world_factory, world, names = f6.database, f6.world_factory, f6.world, f7.names

NEGATIVE = {"answer_contract": ENVELOPE, "state": "EXPLICIT_NEGATIVE"}


@pytest.mark.parametrize(
    ("qualifiers", "stated", "proposed", "status", "code"),
    [
        ({}, money("2000000"), money("2000000"), 201, None),
        ({}, money("2000000"), money("5000000"), 202, "source_authority_conflict"),
        ({"basis": "per project"}, money("2"), money("2"), 422, "ASSERTION_INELIGIBLE"),
        ({}, NEGATIVE, NEGATIVE, 201, None),
        ({}, {}, NEGATIVE, 202, "source_authority_conflict"),
    ],
    ids=["agrees", "contradicts", "qualified", "says-no", "says-nothing"],
)
async def test_s0002_ac4_a_stored_assertion_supports_only_what_it_states(
    world, names, qualifiers, stated, proposed, status, code
):
    batch = await world.admit(
        [
            world.candidate(
                predicate_id=str(AGGREGATE_LIMIT.key),
                qualifiers=qualifiers,
                object={"kind": "LITERAL", "value": stated},
            )
        ]
    )
    evidence = batch.accepted[0].server_evidence[0].evidence_id
    slot = (await names.resolve(AGGREGATE_LIMIT)).slot_id
    body = TemporalWorld.body(names.http, proposed, start=bound(START), evidence=[evidence])
    response = await names.http.post(slot, body, principal=names.committer)
    assert (response.status_code, response.json().get("code")) == (status, code), response.text
