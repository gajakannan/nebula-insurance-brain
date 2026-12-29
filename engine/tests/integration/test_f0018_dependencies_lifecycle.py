"""F0018-S0007 exact derivation inputs and S0008 lifecycle records and tombstones."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from brain_commits.derivations import DELIVERED_RULES
from brain_contracts.schema_runtime import ContractRef, validate_contract
from brain_domain.commits import (
    DerivationDependencies,
    DerivationInput,
    OperatorAction,
    OperatorRefused,
)
from brain_persistence.commits import SqlAlchemyCommitStore
from brain_persistence.operator_commands import SqlAlchemyOperatorStore
from engine.tests.fixtures.commits import harness as h
from engine.tests.fixtures.commits.harness import BUSINESS, START
from engine.tests.fixtures.temporal.harness import bound, money
from engine.tests.integration.test_f0010_retraction import missing
from engine.tests.integration.test_f0018_commits import decide, reviewer_of
from sqlalchemy.ext.asyncio import AsyncSession

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits
_clean_fact_tables = h._clean_fact_tables
LATER = "2026-06-01T05:00:00Z"
LIFECYCLE = (
    "lifecycle_record",
    "source_tombstone",
    "canonical_commit",
    "outbox_event",
    "operator_command",
)
UNTOUCHED = ("canonical_fact_version", "canonical_fact_change", "assertion", "assertion_evidence")


# --- S0007 ------------------------------------------------------------------------------


async def an_input(w, amount="1", **restrictions):  # type: ignore[no-untyped-def]
    slot, evidence = await w.slot(), await w.source(money(amount), **restrictions)
    result = await w.accepted(slot, amount, evidence=[evidence])
    return slot, evidence, UUID(result["fact_version_ids"][0])


async def derived_body(w, slot, inputs, *, evidence, amount="5", decision=None, **changes):  # type: ignore[no-untyped-def]
    """A synthetic derived result; F0018 ships no producer of one, so the test registers
    its rule. The result cites nothing of its own: it rests on its inputs."""
    w.derivation_rules = frozenset({("synthetic-rule", "3")})
    body = await w.prepared(slot, w.body(money(amount), start=bound(START), evidence=evidence))
    body["evidence_refs"] = []
    document = {
        "contract": "derivation-dependencies/v1",
        "tenant_id": str(w.a.tenant_id),
        "knowledge_base_id": str(w.a.knowledge_base_id),
        "rule_ref": "synthetic-rule",
        "rule_version": "3",
        "decision_record_id": str(decision or w.seed_decision(evidence[0], "ACCEPT")),
        "inputs": [{"slot_id": str(s), "version_id": str(v)} for s, v in inputs],
        "evidence_refs": [str(e) for e in evidence],
        **changes,
    }
    # The basis of a derived result also names the sources behind its inputs.
    declared = DerivationDependencies(
        UUID(document["tenant_id"]),
        UUID(document["knowledge_base_id"]),
        document["rule_ref"],
        document["rule_version"],
        UUID(document["decision_record_id"]),
        tuple(DerivationInput(s, v) for s, v in inputs),
        tuple(UUID(e) for e in document["evidence_refs"]),
    )
    # Inputs that do not exist give no basis; the one of the evidence stands in.
    body["basis"] = await w.governance.basis(slot, body, declared) or body["basis"]
    body["basis"]["derivation"] = document
    return body


async def test_s0007_ac1_ac5_ac7_the_old_input_stays_the_input(commits):
    w = commits
    source_slot, evidence, first = await an_input(w)
    slot = await w.slot()
    body = await derived_body(w, slot, [(source_slot, first)], evidence=[evidence])
    accepted = await w.post(slot, body)
    assert accepted.status_code == 201, accepted.text
    result = accepted.json()
    (record,) = w.rows("SELECT to_jsonb(d) FROM derivation_record d")[0]
    assert (record["rule_ref"], record["rule_version"]) == ("synthetic-rule", "3")
    assert (record["commit_id"], record["result_version_id"]) == (
        result["commit_id"],
        result["fact_version_ids"][0],
    )
    link = "SELECT input_slot_id, input_version_id, evidence_refs FROM derivation_input"
    assert w.rows(link) == [(source_slot, first, [str(evidence)])]
    before = w.versions(slot)
    # The input changes. Neither the link nor the derived result moves with it.
    await w.accepted(source_slot, "9", start=bound(LATER))
    assert w.rows(link) == [(source_slot, first, [str(evidence)])]
    assert w.versions(slot) == before
    for statement in (
        "UPDATE derivation_input SET input_version_id = gen_random_uuid()",
        "DELETE FROM derivation_record",
    ):
        with pytest.raises(Exception, match="append-only"):
            w.execute(statement)
    # A replay adds no second link.
    assert (await w.post(slot, body)).status_code == 200
    assert w.count("derivation_record", "derivation_input") == {
        "derivation_record": 1,
        "derivation_input": 1,
    }
    assert w.scalar("SELECT count(*) FROM learning_candidate_reservation") == 0


async def test_s0007_ac2_impossible_dependencies_are_refused_whole(commits):
    w = commits
    source_slot, evidence, version = await an_input(w)
    slot, other = await w.slot(), await w.slot()
    rejected = w.seed_decision(evidence, "REJECT")
    good = [(source_slot, version)]
    cases = [
        {"inputs": [(source_slot, uuid4())]},
        {"inputs": [(other, version)]},
        {"inputs": [*good, *good]},
        {"inputs": good, "knowledge_base_id": str(uuid4())},
        {"inputs": good, "evidence_refs": [str(uuid4())]},
        {"inputs": good, "decision": uuid4()},
        {"inputs": good, "decision": rejected},
        {"inputs": good, "rule_ref": "invented-rule"},
        {"inputs": good, "rule_version": "4"},
    ]
    for case in cases:
        body = await derived_body(w, slot, case.pop("inputs"), evidence=[evidence], **case)
        before = w.count(*BUSINESS)
        refused = await w.post(slot, body)
        assert (refused.status_code, refused.json()["code"]) == (
            422,
            "derivation_closure_refused",
        ), (case, refused.text)
        assert w.written(before) == {}, case


async def test_s0007_ac6_no_submitted_rule_accepts_an_unsupported_answer(commits):
    """SEC-F18-11, CR-F18-11: as shipped, no rule is registered. With one, the result may
    still not contradict a source that it cites itself."""
    w = commits
    source_slot, evidence, version = await an_input(w, "2000000")
    slot = await w.slot()
    unrelated = w.seed_decision(await w.source(money("7")), "ACCEPT")
    body = await derived_body(
        w,
        slot,
        [(source_slot, version)],
        evidence=[evidence],
        amount="5000000",
        decision=unrelated,
    )
    before = w.count(*BUSINESS)
    w.derivation_rules = DELIVERED_RULES
    shipped = await w.post(slot, body)
    assert (shipped.status_code, shipped.json()["code"]) == (422, "derivation_closure_refused")
    assert w.written(before) == {}
    w.derivation_rules = frozenset({("synthetic-rule", "3")})
    citing = {**body, "evidence_refs": [str(evidence)], "idempotency_key": "cites-its-input"}
    contradicted = await w.post(slot, citing)
    assert contradicted.status_code == 202, contradicted.text
    assert "source_authority_conflict" in contradicted.text
    assert w.count("canonical_fact_version")["canonical_fact_version"] == 1


async def test_s0007_ac3_one_restricted_input_denies_the_result(commits):
    w = commits
    open_slot, evidence, version = await an_input(w)
    secret_slot, _, secret = await an_input(w, classifications=("restricted",))
    slot = await w.slot()
    actor = w.person(
        "ServicePrincipal", "TenantMember", kind=w.service.kind, classifications=("internal",)
    )
    await w.governance.grant(actor.id, w.a.scope)
    body = await derived_body(
        w, slot, [(open_slot, version), (secret_slot, secret)], evidence=[evidence]
    )
    before = w.count(*BUSINESS)
    assert (await w.post(slot, body, principal=actor)).status_code == 404
    assert w.written(before) == {}
    assert (await w.post(slot, body)).status_code == 201
    # The accepted result is then as restricted as its most restricted input.
    assert (await w.read(slot, principal=actor)).status_code == 404
    assert (await w.read(slot)).status_code == 200


async def test_s0007_ac2_slots_that_would_depend_on_each_other_are_refused(commits):
    w = commits
    first_slot, evidence, first = await an_input(w)
    second_slot = await w.slot()
    body = await derived_body(w, second_slot, [(first_slot, first)], evidence=[evidence])
    second = (await w.post(second_slot, body)).json()["fact_version_ids"][0]
    back = await derived_body(
        w,
        first_slot,
        [(second_slot, UUID(second))],
        evidence=[evidence],
        amount="6",
        evidence_refs=[],
    )
    before = w.count(*BUSINESS)
    assert (await w.post(first_slot, back)).status_code == 404
    assert w.written(before) == {}
    for slot in (first_slot, second_slot):  # neither slot was left unreadable
        assert (await w.read(slot)).status_code == 200


async def test_s0007_ac4_failure_leaves_no_partial_dependency_set(commits):
    w = commits
    source_slot, evidence, version = await an_input(w)
    slot = await w.slot()
    body = await derived_body(w, slot, [(source_slot, version)], evidence=[evidence])
    before = w.count(*BUSINESS)
    for table in ("derivation_record", "derivation_input", "outbox_event", "audit_event"):
        fresh = {**body, "idempotency_key": f"fail-{table}"}
        w.execute(
            f"CREATE FUNCTION fail_{table}() RETURNS trigger LANGUAGE plpgsql AS "
            f"$$ BEGIN RAISE EXCEPTION 'injected'; END $$"
        )
        w.execute(
            f"CREATE TRIGGER fail_now BEFORE INSERT ON {table} FOR EACH ROW "
            f"EXECUTE FUNCTION fail_{table}()"
        )
        response = await w.post(slot, fresh)
        w.execute(f"DROP TRIGGER fail_now ON {table}")
        assert response.status_code == 503, (table, response.text)
        assert w.written(before) == {}, table
    assert (await w.post(slot, body)).status_code == 201


async def test_s0007_ac6_a_direct_result_claims_no_derivation(commits):
    w = commits
    await an_input(w)
    assert w.count("derivation_record", "derivation_input") == {
        "derivation_record": 0,
        "derivation_input": 0,
    }


# --- S0008 ------------------------------------------------------------------------------


def event(w, kind, **fields):  # type: ignore[no-untyped-def]
    effects = {
        "SOURCE_WITHDRAWN": {
            "evidence_content": "KEPT_MARKED_WITHDRAWN",
            "canonical_versions": "NONE_CHANGED",
            "derived_results": "IDENTIFIED_NOT_INVALIDATED",
        },
        "ACCESS_REVOKED": {
            "evidence_content": "KEPT",
            "canonical_versions": "NONE_CHANGED",
            "reads": "CURRENT_GRANTS_DENY",
        },
        "AUTHORIZED_DELETION": {
            "evidence_content": "REMOVED_OR_TOMBSTONED",
            "canonical_versions": "PER_DEPENDENCY_INVENTORY",
            "retraction_substitute": False,
        },
    }[kind]
    return {
        "contract": "lifecycle-event/v1",
        "event_type": kind,
        "tenant_id": str(w.a.tenant_id),
        "knowledge_base_id": str(w.a.knowledge_base_id),
        "occurred_at": datetime.now(UTC).isoformat(),
        "initiator_kind": "OPERATOR",
        "effects": effects,
        **fields,
    }


def request(event_, tombstones=(), **changes):  # type: ignore[no-untyped-def]
    return {
        "contract": "lifecycle-record/v1",
        "record_id": str(uuid4()),
        "reason": "synthetic lifecycle reason",
        "event": event_,
        "tombstones": list(tombstones),
        **changes,
    }


def withdrawal(w, document):  # type: ignore[no-untyped-def]
    return request(
        event(w, "SOURCE_WITHDRAWN", document_version_id=str(document), affected_version_ids=[])
    )


def deletion(w, kind, target):  # type: ignore[no-untyped-def]
    stone = str(uuid4())
    return request(
        event(w, "AUTHORIZED_DELETION", deletion_record_id=str(uuid4()), tombstone_ids=[stone]),
        [{"tombstone_id": stone, "target_kind": kind, "target_id": str(target)}],
    )


async def record(w, payload, **kwargs):  # type: ignore[no-untyped-def]
    return await w.governance.command("record-lifecycle", w.a.scope, payload, **kwargs)


async def refused(w, payload, **kwargs) -> str:  # type: ignore[no-untyped-def]
    with pytest.raises(OperatorRefused) as refusal:
        await record(w, payload, **kwargs)
    return refusal.value.code


async def test_s0008_ac1_events_cannot_stand_in_for_one_another(commits):
    w = commits
    _, evidence, version = await an_input(w)
    document = await w.document(evidence)
    good = withdrawal(w, document)
    before = w.count(*LIFECYCLE)
    substituted = {
        **good,
        "event": {
            **good["event"],
            "effects": {**good["event"]["effects"], "evidence_content": "REMOVED_OR_TOMBSTONED"},
        },
    }
    unknown = {**good, "event": {**good["event"], "event_type": "SOURCE_PURGED"}}
    retraction = request(
        {
            **event(w, "ACCESS_REVOKED"),
            "event_type": "CANONICAL_RETRACTED",
            "effects": {
                "evidence_content": "KEPT",
                "canonical_versions": "NAMED_VERSION_CLOSED_RECORDED_TIME_ONLY",
                "derived_results": "IDENTIFIED_NOT_INVALIDATED",
            },
            "retracted_version_id": str(version),
            "successor_version_id": str(uuid4()),
            "change_id": str(uuid4()),
            "review_decision_id": str(uuid4()),
        }
    )
    unmatched = deletion(w, "DOCUMENT_VERSION", document)
    unmatched["tombstones"][0]["tombstone_id"] = str(uuid4())
    codes = [
        await refused(w, p)
        for p in (
            substituted,
            unknown,
            retraction,
            unmatched,
            {**good, "tombstones": deletion(w, "DOCUMENT_VERSION", document)["tombstones"]},
            withdrawal(w, uuid4()),
        )
    ]
    # The closed command contract refuses a dressed-up event before the vocabulary does.
    assert codes == [
        "invalid_request",
        "invalid_request",
        "lifecycle_event_reserved",
        "lifecycle_event_invalid",
        "lifecycle_event_invalid",
        "not_found",
    ]
    assert w.written(before) == {}


async def test_s0008_ac2_withdrawal_changes_no_read_and_stops_new_support(commits):
    w = commits
    slot, evidence, _ = await an_input(w)
    history = {t: w.rows(f"SELECT to_jsonb(x) FROM {t} x ORDER BY id") for t in UNTOUCHED}
    shown = await w.read(slot, "2026-02-01T00:00:00Z", datetime.now(UTC).isoformat())
    payload = withdrawal(w, await w.document(evidence))
    receipt = await record(w, payload)
    stage = w.scalar("SELECT stage FROM lifecycle_record WHERE id = %s", receipt.record_id)
    assert stage == "RECORDED"  # nothing is claimed to be restricted or purged
    assert history == {t: w.rows(f"SELECT to_jsonb(x) FROM {t} x ORDER BY id") for t in UNTOUCHED}
    again = await w.read(slot, "2026-02-01T00:00:00Z", datetime.now(UTC).isoformat())
    same = [k for k in shown.json() if k not in ("known_at", "as_of")]
    assert {k: again.json()[k] for k in same} == {k: shown.json()[k] for k in same}
    body = w.body(money("2"), start=bound(LATER), evidence=[evidence])
    outcome = await w.submit(slot, body)
    assert (outcome.status_code, outcome.json()["code"]) == (202, "source_withdrawn")
    assert await refused(w, withdrawal(w, await w.document(evidence))) == "already_recorded"


async def test_s0008_ac2_ac5_access_revocation_names_one_exact_grant(commits):
    w = commits
    slot, *_ = await an_input(w)
    reader, bystander = w.person("TenantMember"), w.person("TenantMember")
    grant = w.scalar("SELECT id FROM membership WHERE principal_id = %s", reader.id)

    def revocation(principal, membership):  # type: ignore[no-untyped-def]
        return request(
            event(w, "ACCESS_REVOKED", principal_id=str(principal), grant_id=str(membership))
        )

    assert await refused(w, revocation(bystander.id, grant)) == "not_found"
    assert (await w.read(slot, principal=reader)).status_code == 200
    history = w.versions(slot)
    receipt = await record(w, revocation(reader.id, grant))
    assert w.scalar("SELECT stage FROM lifecycle_record WHERE id = %s", receipt.record_id) == (
        "RESTRICTION_APPLIED"
    )
    assert (await w.read(slot, principal=reader)).status_code == 404
    assert (await w.read(slot, principal=bystander)).status_code == 200
    assert w.versions(slot) == history


@pytest.mark.parametrize(
    "kind", ["DOCUMENT_VERSION", "CONTENT_ARTIFACT", "ASSERTION", "FACT_VERSION"]
)
async def test_s0008_ac3_ac5_a_tombstone_denies_everything_that_depends_on_it(commits, kind):
    w = commits
    source_slot, evidence, version = await an_input(w, "7654321")
    slot = await w.slot()
    body = await derived_body(w, slot, [(source_slot, version)], evidence=[evidence])
    assert (await w.post(slot, body)).status_code == 201
    unrelated, *_ = await an_input(w)
    known = datetime.now(UTC).isoformat()
    target = {
        "DOCUMENT_VERSION": await w.document(evidence),
        "CONTENT_ARTIFACT": w.artifact_of(evidence),
        "ASSERTION": w.scalar(
            "SELECT assertion_id FROM assertion_evidence WHERE id = %s", evidence
        ),
        "FACT_VERSION": version,
    }[kind]
    history = {t: w.rows(f"SELECT to_jsonb(x) FROM {t} x ORDER BY id") for t in UNTOUCHED}
    await record(w, deletion(w, kind, target))
    before = w.count(*BUSINESS)
    for denied in (source_slot, slot):
        assert (await w.read(denied)).status_code == 404
        # An old business and recorded time reaches the same denial.
        assert (await w.read(denied, "2026-02-01T00:00:00Z", known)).status_code == 404
    assert (await w.post(slot, body)).status_code == 404  # an exact replay
    assert w.written(before) == {}
    assert (await w.read(unrelated)).status_code == 200
    # History is still there: a tombstone records intent, purge is F0026's.
    assert history == {t: w.rows(f"SELECT to_jsonb(x) FROM {t} x ORDER BY id") for t in UNTOUCHED}
    (stone,) = w.rows("SELECT to_jsonb(s) FROM source_tombstone s")[0]
    assert (stone["target_kind"], stone["target_id"]) == (kind, str(target))
    (kept,) = w.rows("SELECT to_jsonb(r) FROM lifecycle_record r")[0]
    assert kept["actor_principal_id"] and kept["authorization_ref"].startswith("capability:")
    assert kept["reason"] and kept["recorded_at"] and "7654321" not in json.dumps([stone, kept])
    assert await refused(w, deletion(w, kind, target)) == "not_found"


async def test_s0008_ac5_no_commit_rests_on_a_deleted_assertion(commits):
    """CR-F18-13: only the assertion is deleted; its document and artifact are still there."""
    w = commits
    slot, evidence, _ = await an_input(w)
    issued = await w.source(money("2"))
    await w.attest(issued)
    body = await w.based(slot, w.body(money("2"), start=bound(LATER), evidence=[issued]))
    assertion = w.scalar("SELECT assertion_id FROM assertion_evidence WHERE id = %s", issued)
    await record(w, deletion(w, "ASSERTION", assertion))
    before = w.count(*BUSINESS)
    denied = await w.post(slot, body)
    assert (denied.status_code, denied.json()["code"]) == (422, "ASSERTION_INELIGIBLE")
    assert w.written(before) == {}
    assert (await w.read(slot)).status_code == 200  # the older fact stays readable


async def test_s0008_ac4_one_event_per_request_and_nothing_on_failure(commits):
    w = commits
    _, evidence, _ = await an_input(w)
    await w.governance.operator(w.a.scope)
    payload = deletion(w, "DOCUMENT_VERSION", await w.document(evidence))
    before = w.count(*LIFECYCLE)
    position = 0
    while True:
        try:
            with w.failing_write(position) as seen:
                first = await record(w, payload, key="deletion-0001")
        except Exception:  # noqa: BLE001 - any storage failure
            assert w.written(before) == {}, seen[position]
            position += 1
            assert position < 40
            continue
        break
    assert position >= 6
    again = await record(w, payload, key="deletion-0001")
    assert (first.status, again.status) == ("RECORDED", "REPLAYED")
    assert w.written(before) == dict.fromkeys(LIFECYCLE, 1)


async def test_s0008_ac6_only_the_named_capability_records_lifecycle(commits):
    w = commits
    slot, evidence, _ = await an_input(w)
    person = w.person("Reviewer", "TenantMember")
    document = await w.document(evidence)
    before = w.count(*LIFECYCLE)
    payload = deletion(w, "DOCUMENT_VERSION", document)
    assert await refused(w, payload, principal=person) == "denied"
    # Authority to withdraw a source is not authority to delete it.
    await w.governance.grant(person.id, w.a.scope, OperatorAction.WITHDRAW_SOURCE)
    assert await refused(w, payload, principal=person) == "denied"
    absent = deletion(w, "DOCUMENT_VERSION", uuid4())
    assert await refused(w, absent, principal=person) == "denied"
    assert w.written(before) == {}
    assert (await w.read(slot)).status_code == 200
    await record(w, withdrawal(w, document), principal=person)


async def test_s0008_ac6_a_narrowed_deletion_reaches_only_its_target(commits):
    """The record ID is the caller's choice, so it never widens the capability."""
    w = commits
    _, first, _ = await an_input(w)
    slot, second, _ = await an_input(w)
    allowed, other = await w.document(first), await w.document(second)
    person = w.person()
    await w.governance.grant(
        person.id, w.a.scope, OperatorAction.RECORD_DELETION, target_id=allowed
    )
    before = w.count(*LIFECYCLE)
    disguised = deletion(w, "DOCUMENT_VERSION", other)
    disguised["event"]["deletion_record_id"] = str(allowed)
    assert await refused(w, disguised, principal=person) == "denied"
    both, extra = deletion(w, "DOCUMENT_VERSION", allowed), deletion(w, "DOCUMENT_VERSION", other)
    both["tombstones"] += extra["tombstones"]
    both["event"]["tombstone_ids"] += extra["event"]["tombstone_ids"]
    assert await refused(w, both, principal=person) == "denied"
    assert w.written(before) == {}
    assert (await w.read(slot)).status_code == 200
    await record(w, deletion(w, "DOCUMENT_VERSION", allowed), principal=person)


async def test_s0008_ac1_ac7_reviewed_retraction_and_the_export(commits):
    w = commits
    source_slot, evidence, version = await an_input(w)
    slot = await w.slot()
    body = await derived_body(w, slot, [(source_slot, version)], evidence=[evidence])
    derived = (await w.post(slot, body)).json()["fact_version_ids"][0]
    await record(w, withdrawal(w, await w.document(evidence)))
    # A withdrawn source still supports taking the fact back.
    decision = w.seed_decision(evidence, "REJECT")
    retraction = w.body(
        missing(w), start=bound(START), change_reason="retracted", expected_current=version
    )
    retraction["review_decision_id"] = str(decision)
    response = await w.post(source_slot, retraction)
    assert response.status_code == 201, response.text
    successor = response.json()["fact_version_ids"][-1]
    async with AsyncSession(w.engine) as session:
        store = SqlAlchemyOperatorStore(session)
        exported = await store.lifecycle_records(w.a.scope)
        assert await store.lifecycle_records(w.b.scope) == ()
    for document in exported:
        validate_contract(
            ContractRef("lifecycle-record-v1", "1"), dict(document), profile="portable-json/v1"
        )
    withdrawn, retracted = exported
    assert withdrawn["event"]["event_type"] == "SOURCE_WITHDRAWN"
    fact = retracted["event"]
    assert fact["event_type"] == "CANONICAL_RETRACTED"
    assert (fact["retracted_version_id"], fact["successor_version_id"]) == (str(version), successor)
    assert fact["review_decision_id"] == str(decision)
    assert fact["affected_derived_ids"] == [derived]  # identified, not invalidated
    assert (await w.read(slot)).json()["value"] == money("5")


async def test_s0007_ac3_a_result_without_evidence_of_its_own_rests_on_its_inputs_sources(commits):
    """Every document behind every input, at any depth, is a source of the result."""
    w = commits
    source_slot, evidence, first = await an_input(w)
    middle, last = await w.slot(), await w.slot()
    decision = w.seed_decision(evidence, "ACCEPT")
    body = await derived_body(
        w, middle, [(source_slot, first)], evidence=[], decision=decision, evidence_refs=[]
    )
    accepted = await w.post(middle, body)
    assert accepted.status_code == 201, accepted.text
    second = UUID(accepted.json()["fact_version_ids"][0])
    nested = await derived_body(
        w, last, [(middle, second)], evidence=[], decision=decision, evidence_refs=[]
    )
    # The document of the first input is out of reach: nothing that rests on it is accepted,
    # although the direct input names no document itself.
    actor = w.person("ServicePrincipal", kind=w.service.kind, classifications=("internal",))
    await w.governance.grant(actor.id, w.a.scope)
    w.execute(
        "UPDATE resource_access SET classifications = '[\"restricted\"]'::jsonb "
        "WHERE resource_type = 'content_artifact' AND resource_id = %s",
        w.artifact_of(evidence),
    )
    before = w.count(*UNTOUCHED, "canonical_commit", "derivation_record")
    refused = await w.post(last, nested, principal=actor)
    assert refused.status_code == 404, refused.text
    assert w.written(before) == {}
    assert (await w.post(last, nested)).status_code == 201


@pytest.mark.parametrize("kind", ["CONTENT_ARTIFACT", "DOCUMENT_VERSION", "ASSERTION"])
async def test_s0008_ac5_a_deletion_waits_for_a_commit_that_cites_its_target(
    commits, monkeypatch, kind
):
    """Review finding CR-F18-03: the deletion lands after the commit, or the commit fails."""
    w = commits
    slot = await w.slot()
    evidence = await w.source(money("1"))
    body = await w.prepared(slot, w.body(money("1"), start=bound(START), evidence=[evidence]))
    target = {
        "CONTENT_ARTIFACT": w.artifact_of(evidence),
        "DOCUMENT_VERSION": await w.document(evidence),
        "ASSERTION": w.scalar(
            "SELECT assertion_id FROM assertion_evidence WHERE id = %s", evidence
        ),
    }[kind]
    accept, started = SqlAlchemyCommitStore.record_acceptance, []

    async def deleting(self, *args):  # type: ignore[no-untyped-def]
        await accept(self, *args)
        started.append(asyncio.create_task(record(w, deletion(w, kind, target))))
        done, _ = await asyncio.wait(started, timeout=1.0)
        assert not done  # it waits for this transaction

    monkeypatch.setattr(SqlAlchemyCommitStore, "record_acceptance", deleting)
    assert (await w.post(slot, body)).status_code == 201
    await started[0]
    assert w.scalar("SELECT count(*) FROM source_tombstone") == 1
    assert (await w.read(slot, "2026-02-01T00:00:00Z")).status_code == 404


async def test_s0007_every_input_source_is_checked_beside_the_results_own(commits):
    """Review finding CR-F18-05: an input whose source has no attestation."""
    w = commits
    legacy = await w.slot()
    unattested = await w.source(money("5"))
    seeded = await w.seed_commit(
        legacy, w.body(money("5"), start=bound(START), evidence=[unattested])
    )
    version = UUID(seeded.json()["fact_version_ids"][0])
    own = await w.source(money("5"))
    slot = await w.slot()
    decision = w.seed_decision(own, "ACCEPT")
    body = await derived_body(
        w, slot, [(legacy, version)], evidence=[own], decision=decision, evidence_refs=[]
    )
    cited = {a["assertion_id"] for a in body["basis"]["assertions"]}
    behind = w.scalar("SELECT assertion_id FROM assertion_evidence WHERE id = %s", unattested)
    assert str(behind) in cited
    refused = await w.post(slot, body)
    assert (refused.status_code, refused.json()["code"]) == (202, "source_attestation_required")


async def test_s0007_accepting_a_commit_referral_is_no_decision_record(commits):
    """Review finding CR-F18-04."""
    w = commits
    input_slot, evidence, version = await an_input(w)
    refused = await w.slot()
    stated = await w.source(money("1"))
    outcome = await w.submit(refused, w.body(money("1"), start=bound(START), evidence=[stated]))
    assert outcome.status_code == 202
    item = w.scalar("SELECT review_item_id FROM commit_review_referral")
    assert (await decide(w, item, "ACCEPT", reviewer_of(w))).status_code == 200
    decision = w.scalar("SELECT id FROM review_decision WHERE review_item_id = %s", item)
    slot = await w.slot()
    body = await derived_body(
        w, slot, [(input_slot, version)], evidence=[evidence], decision=decision
    )
    response = await w.post(slot, body)
    assert (response.status_code, response.json()["code"]) == (422, "derivation_closure_refused")
