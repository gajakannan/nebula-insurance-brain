"""F0018 S0001-S0005 over HTTP and PostgreSQL. Test names carry story and criterion."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from brain_commits.coordinator import AttemptNotFound, basis_document
from brain_domain.commits import Disposition, SourceFamily
from brain_domain.facts import CommitProposal
from brain_persistence.authx import SqlAlchemyAuthorityStore
from brain_persistence.commit_runtime import commit_coordinator
from brain_persistence.commits import SqlAlchemyCommitStore
from brain_persistence.grants import revoke_membership
from brain_security.execution import AuthorizationDenied, AuthorizationExecution
from brain_testing import fixtures
from brain_testing.commits import CONTEXT
from engine.tests.fixtures.commits import harness as h
from engine.tests.fixtures.commits.harness import BUSINESS, RECORDS, REFERRED, REFUSED, START
from engine.tests.fixtures.temporal.harness import ENVELOPE, bound, money
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits
_clean_fact_tables = h._clean_fact_tables
ISSUED, REQUESTED = SourceFamily.AUTHENTICATED_ISSUED_PACKAGE, SourceFamily.SUBMISSION
GL_RULES = {
    ISSUED.value: Disposition.AUTHORITATIVE.value,
    REQUESTED.value: Disposition.REQUESTED_TERMS.value,
    SourceFamily.BROKER_CORRESPONDENCE.value: Disposition.REQUESTED_TERMS.value,
}


async def governed_slot(w, rules=None, **kwargs):  # type: ignore[no-untyped-def]
    """A slot whose predicate has an active policy, with the ceiling granted."""
    slot = await w.slot()
    predicate = w.scalar("SELECT predicate_key FROM fact_slot WHERE id = %s", slot)
    await w.governance.activate(w.a.scope, predicate, rules or GL_RULES, **kwargs)
    await w.governance.grant(w.service.id, w.a.scope)
    return slot


def referred(response, code):  # type: ignore[no-untyped-def]
    assert response.status_code == 202, response.text
    body = response.json()
    assert body["contract"] == "canonical-commit-outcome/v1"
    assert (body["outcome"], body["code"]) == ("REVIEW_REQUIRED", code)
    return body


# --- S0001 source authority -----------------------------------------------------------


async def test_s0001_ac2_s0010_ac2_issued_answer_wins_over_a_requested_one(commits):
    """EX-GL-001: $5M is requested, $2M is issued. The request has the higher confidence."""
    w = commits
    slot = await governed_slot(w)
    asked = await w.source(money("5000000"), confidence=0.99)
    issued = await w.source(money("2000000"), confidence=0.4)
    await w.attest(asked, REQUESTED)
    attestation = await w.attest(issued, ISSUED)
    await w.governance.bind(w.a.scope, slot, attestation)
    assertions = w.rows("SELECT id, value, version FROM assertion ORDER BY id")
    before = w.count(*BUSINESS)

    refused = await w.submit(slot, w.body(money("5000000"), start=bound(START), evidence=[asked]))
    referred(refused, "source_not_authoritative")
    assert w.written(before) == {}

    accepted = await w.submit(slot, w.body(money("2000000"), start=bound(START), evidence=[issued]))
    assert accepted.status_code == 201, accepted.text
    shown = await w.read(slot, "2026-02-01T00:00:00Z")
    assert shown.json()["value"] == money("2000000")
    # Both statements and their lineage stay; only the issued answer became the fact.
    assert w.rows("SELECT id, value, version FROM assertion ORDER BY id") == assertions
    (basis,) = w.rows(
        "SELECT policy_version, rule_id, disposition, attestation_ids FROM commit_source_basis"
    )
    assert basis == (1, "rule-0", "AUTHORITATIVE", [str(attestation)])


async def test_s0002_ac4_a_fact_never_contradicts_the_source_it_cites(commits):
    """$5M proposed on the issued package that says $2M (review finding CR-F18-01)."""
    w = commits
    slot = await governed_slot(w)
    issued = await w.source(money("2000000"))
    await w.governance.bind(w.a.scope, slot, await w.attest(issued, ISSUED))
    before = w.count("canonical_fact_version", "canonical_fact_change", "commit_source_basis")
    wrong = w.body(money("5000000"), start=bound(START), evidence=[issued])
    referred(await w.submit(slot, wrong), "source_authority_conflict")
    # One agreeing source does not outvote a contradicting one.
    agreeing = await w.source(money("5000000"))
    await w.attest(agreeing, ISSUED)
    both = w.body(money("5000000"), start=bound(START), evidence=[issued, agreeing])
    referred(await w.submit(slot, both), "source_authority_conflict")
    # The right amount for another predicate supports nothing.
    other = await w.source(money("5000000"), predicate="test:hasOccurrenceLimit@v1")
    await w.attest(other, ISSUED)
    unrelated = await w.submit(slot, w.body(money("5000000"), start=bound(START), evidence=[other]))
    assert (unrelated.status_code, unrelated.json()["code"]) == (422, "ASSERTION_INELIGIBLE")
    # Text that is no answer of this slot is never interpreted.
    prose = await w.source({"literal": "$5,000,000"})
    await w.attest(prose, ISSUED)
    vague = w.body(money("5000000"), start=bound(START), evidence=[prose])
    referred(await w.submit(slot, vague), "source_authority_conflict")
    assert w.written(before) == {}
    # CR-F18-12: nor does it agree that there is no answer.
    searched = {
        "content_artifact_id": str(w.artifact_of(prose)),
        "profile_release_ref": "gl-policy-profile/1",
        "pages": [1],
    }
    missing = w.body(
        {"answer_contract": ENVELOPE, "state": "NOT_FOUND", "scope": searched},
        start=bound(START),
        evidence=[prose],
    )
    referred(await w.submit(slot, missing), "source_authority_conflict")
    # CR-F18-10: a source cited only for the end of the period supports no answer.
    note = w.evidence(("2026-08-02", "DAY"))
    await w.attest(note, ISSUED)
    ended = w.body(
        money("5000000"),
        start=bound(START),
        evidence=[],
        ending=[note],
        end_state="UNKNOWN",
        attestation_zone="America/Chicago",
    )
    unsupported = await w.submit(slot, ended)
    assert (unsupported.status_code, unsupported.json()["code"]) == (422, "ASSERTION_INELIGIBLE")
    assert w.written(before) == {}
    # Another spelling of the same amount is the same answer.
    right = w.body(money("2000000.00"), start=bound(START), evidence=[issued])
    assert (await w.submit(slot, right)).status_code == 201


@pytest.mark.parametrize("mismatch", ["predicate", "context", "interval", "domain", "tenant"])
async def test_s0001_ac3_a_rule_for_anything_else_never_matches(commits, mismatch):
    w = commits
    slot = await w.slot()
    predicate = w.scalar("SELECT predicate_key FROM fact_slot WHERE id = %s", slot)
    await w.governance.grant(w.service.id, w.a.scope)
    evidence = await w.source(money("1"))
    scope = w.b.scope if mismatch == "tenant" else w.a.scope
    release = {
        "contract": "source-authority-policy/v1",
        "policy_id": str(uuid4()),
        "version": 1,
        "domain": "surety" if mismatch == "domain" else "commercial-pc",
        "predicate_key": "some:other@v1" if mismatch == "predicate" else predicate,
        "context_key": "another-context" if mismatch == "context" else CONTEXT,
        # Covers the start of the fact but not its open end.
        "effective": {
            "from": None,
            "to": "2027-01-01T00:00:00Z" if mismatch == "interval" else None,
        },
        "rules": [{"rule_id": "r", "source_family": ISSUED.value, "disposition": "AUTHORITATIVE"}],
        "approval_ref": "synthetic",
    }
    await w.governance.command("release-policy", scope, release)
    await w.governance.command(
        "activate-policy",
        scope,
        {
            "release": {"policy_id": release["policy_id"], "version": 1},
            "expected_active": None,
            "approval_ref": "synthetic",
        },
    )
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = await w.based(
        slot,
        w.body(money("1"), start=bound(START), evidence=[evidence]),
        expected_source_policy=None,
    )
    before = w.count(*BUSINESS, *RECORDS)
    referred(await w.post(slot, body), "source_authority_no_rule")
    assert w.written(before) == REFERRED
    assert (await w.read(slot)).status_code == 404


async def test_s0001_ac1_a_released_policy_matches_only_while_it_is_active(commits):
    w = commits
    slot = await w.slot()
    predicate = w.scalar("SELECT predicate_key FROM fact_slot WHERE id = %s", slot)
    await w.governance.grant(w.service.id, w.a.scope)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    policy_id, version = await w.governance.activate(w.a.scope, predicate, GL_RULES)
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    stale = await w.based(slot, body)
    await w.governance.command(
        "deactivate-policy",
        w.a.scope,
        {
            "release": {"policy_id": str(policy_id), "version": version},
            "reason": "withdrawn by the approver",
            "approval_ref": "synthetic",
        },
    )
    before = w.count(*BUSINESS)
    refused = await w.post(slot, stale)
    assert refused.status_code == 409 and refused.json()["code"] == "source_basis_stale"
    assert refused.json()["current_basis"]["expected_source_policy"] is None
    referred(
        await w.submit(slot, {**body, "idempotency_key": "second-key"}), "source_authority_no_rule"
    )
    assert w.written(before) == {}


async def test_s0001_ac4_contradicting_authoritative_sources_go_to_a_person(commits):
    """Newest document and highest confidence would each pick a winner; neither may."""
    w = commits
    slot = await governed_slot(w)
    first, second = await w.source(money("2000000")), await w.source(money("3000000"))
    await w.governance.bind(w.a.scope, slot, await w.attest(first))
    await w.attest(second)
    before = w.count(*BUSINESS)
    body = w.body(money("3000000"), start=bound(START), evidence=[first, second])
    referred(await w.submit(slot, body), "source_authority_conflict")
    assert w.written(before) == {}
    # A mixed pair of dispositions is a conflict too, never "the authoritative one wins".
    third = await w.source(money("3000000"))
    await w.attest(third, REQUESTED)
    before = w.count(*BUSINESS)
    mixed = w.body(money("3000000"), start=bound(START), evidence=[second, third])
    referred(await w.submit(slot, mixed), "source_authority_conflict")
    assert w.written(before) == {}


async def test_s0001_ac5_underwriter_judgment_needs_a_decision_record(commits):
    w = commits
    slot = await governed_slot(w, {SourceFamily.AUTHORIZED_DECISION_RECORD.value: "AUTHORITATIVE"})
    issued = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(issued))
    before = w.count(*BUSINESS)
    body = w.body(money("1"), start=bound(START), evidence=[issued])
    referred(await w.submit(slot, body), "source_authority_no_rule")
    assert w.written(before) == {}


@pytest.mark.parametrize("state", ["missing", "revoked", "other-context", "superseded"])
async def test_s0001_ac6_only_a_current_attestation_establishes_the_family(commits, state):
    w = commits
    slot = await governed_slot(w)
    # A document label or model output, however confident, is no attestation.
    anchor = await w.source(money("1"))
    evidence = await w.source({**money("1"), "label": "issued policy"}, confidence=1.0)
    await w.governance.bind(w.a.scope, slot, await w.attest(anchor))
    code = "source_attestation_required"
    if state == "revoked":
        await w.governance.command(
            "revoke-attestation",
            w.a.scope,
            {
                "attestation_id": str(await w.attest(evidence)),
                "reason": "attested in error",
                "approval_ref": "synthetic",
            },
        )
    elif state == "other-context":
        await w.attest(evidence, context_key="another-context")
    elif state == "superseded":
        await w.attest(evidence)
        await w.attest(evidence, REQUESTED)
        code = "source_not_authoritative"
    before = w.count(*BUSINESS)
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    referred(await w.submit(slot, body), code)
    assert w.written(before) == {}


# --- S0002 current authority ----------------------------------------------------------


@pytest.mark.parametrize(
    "missing",
    [
        "role",
        "ceiling",
        "expired-ceiling",
        "other-slot-ceiling",
        "classification",
        "source",
        "membership",
        "resource",
    ],
)
async def test_s0002_ac1_ac2_every_control_is_required(commits, missing):
    """Everything else holds; the one missing control refuses with the generic 404."""
    w = commits
    slot = await governed_slot(w)
    secret = missing in ("classification", "source")
    restriction = (
        {"classifications": ("restricted",)}
        if missing == "classification"
        else ({"source_acl_ids": ("acl-secret",)} if secret else {})
    )
    evidence = await w.source(money("1"), **restriction)
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    grant = {}
    if missing == "classification":
        grant["classifications"] = ("internal",)
    if missing == "source":
        grant["source_acl_ids"] = ()
    if missing == "membership":
        grant["expires_at"] = datetime.now(UTC) + timedelta(milliseconds=1500)
    role = "TenantMember" if missing == "role" else "ServicePrincipal"
    actor = w.person(role, "TenantMember", kind=w.service.kind, **grant)
    if missing == "expired-ceiling":
        await w.governance.grant(actor.id, w.a.scope, lifetime=timedelta(milliseconds=400))
        await asyncio.sleep(0.6)
    elif missing == "other-slot-ceiling":
        await w.governance.grant(actor.id, w.a.scope, target_id=await w.slot())
    elif missing != "ceiling":
        await w.governance.grant(actor.id, w.a.scope)
    if missing == "resource":
        w.execute(
            "UPDATE resource_access SET classifications = '[\"board-only\"]'::jsonb "
            "WHERE resource_type = 'fact_slot' AND resource_id = %s",
            slot,
        )
        actor = w.person("ServicePrincipal", kind=w.service.kind, classifications=("internal",))
        await w.governance.grant(actor.id, w.a.scope)
    body = await w.based(slot, w.body(money("1"), start=bound(START), evidence=[evidence]))
    if missing == "membership":
        await asyncio.sleep(1.6)
    before = w.count(*BUSINESS, *RECORDS)
    refused = await w.post(slot, body, principal=actor)
    absent = await w.post(uuid4(), body, principal=actor)
    assert refused.status_code == absent.status_code == 404
    volatile = {"traceId", "instance"}
    assert {k: v for k, v in refused.json().items() if k not in volatile} == {
        k: v for k, v in absent.json().items() if k not in volatile
    }
    assert w.written(before) == {}
    assert (await w.post(slot, body)).status_code == 201  # the same proposal, fully entitled


async def test_s0002_ac2_a_denied_ending_source_refuses_the_whole_commit(commits):
    w = commits
    slot = await governed_slot(w)
    support = w.evidence(("2026-06-01", "DAY"))
    ending = w.evidence(("2026-08-02", "DAY"), classifications=("restricted",))
    await w.governance.bind(w.a.scope, slot, await w.attest(support))
    await w.attest(ending)
    actor = w.person("ServicePrincipal", kind=w.service.kind, classifications=("internal",))
    await w.governance.grant(actor.id, w.a.scope)
    body = await w.based(
        slot,
        w.body(
            money("1"),
            start=bound(START),
            evidence=[support],
            ending=[ending],
            end_state="UNKNOWN",
            attestation_zone="America/Chicago",
        ),
    )
    before = w.count(*BUSINESS, *RECORDS)
    assert (await w.post(slot, body, principal=actor)).status_code == 404
    assert w.written(before) == {}


async def test_s0002_ac3_a_later_restricted_source_tightens_the_slot(commits):
    w = commits
    slot = await w.slot()
    await w.accepted(slot, "1", end_state="BOUNDED", end=bound("2026-03-01T06:00:00Z"))
    reader = w.person("TenantMember", classifications=("internal",))
    assert (await w.read(slot, "2026-02-01T00:00:00Z", principal=reader)).status_code == 200
    secret = w.evidence(classifications=("restricted",), source_acl_ids=("acl-secret",))
    await w.accepted(slot, "2", start=bound("2026-03-01T06:00:00Z"), evidence=[secret])
    dependencies = w.access(slot)[2]
    assert {"type": "content_artifact", "id": str(w.artifact_of(secret))} in dependencies
    # The earlier broad grant no longer reaches any version, old coordinates included.
    for valid in ("2026-02-01T00:00:00Z", "2026-04-01T00:00:00Z"):
        assert (await w.read(slot, valid, principal=reader)).status_code == 404
    assert (await w.read(slot, "2026-04-01T00:00:00Z")).status_code == 200


async def test_s0002_ac3_a_source_restricted_afterwards_restricts_the_slot(commits):
    """The slot depends on its sources; it holds no copy of their labels."""
    w = commits
    slot, evidence = await w.slot(), await w.source(money("1"))
    await w.accepted(slot, "1", evidence=[evidence])
    reader = w.person("TenantMember", classifications=("internal",))
    assert (await w.read(slot, "2026-04-01T00:00:00Z", principal=reader)).status_code == 200
    w.execute(
        "UPDATE resource_access SET classifications = '[\"restricted\"]'::jsonb "
        "WHERE resource_type = 'content_artifact' AND resource_id = %s",
        w.artifact_of(evidence),
    )
    assert (await w.read(slot, "2026-04-01T00:00:00Z", principal=reader)).status_code == 404


@pytest.mark.parametrize(
    "field",
    [
        "context_key",
        "assertions",
        "ontology_release_ref",
        "contract_bundle_sha256",
        "source_attestation_ids",
        "expected_source_policy",
    ],
)
async def test_s0002_ac4_every_basis_member_is_an_exact_expectation(commits, field):
    w = commits
    slot = await governed_slot(w)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = await w.based(slot, w.body(money("1"), start=bound(START), evidence=[evidence]))
    current = body["basis"]
    (assertion,) = current["assertions"]
    wrong = {
        "context_key": "another-context",
        "assertions": [{**assertion, "revision": assertion["revision"] + 1}],
        "ontology_release_ref": "unknown@0.0.0",
        "contract_bundle_sha256": "0" * 64,
        "source_attestation_ids": [str(uuid4())],
        "expected_source_policy": {"policy_id": str(uuid4()), "version": 1},
    }[field]
    before = w.count(*BUSINESS, *RECORDS)
    refused = await w.post(slot, {**body, "basis": {**current, field: wrong}})
    assert refused.status_code == 409, refused.text
    problem = refused.json()
    assert problem["code"] == "source_basis_stale" and problem["current_basis"] == current
    assert w.written(before) == REFUSED
    # The answer names the current basis; nothing newer was substituted for the caller.
    assert (await w.post(slot, {**body, "idempotency_key": "retry-key"})).status_code == 201


async def test_s0002_ac4_an_absent_basis_never_bypasses_authority(commits):
    w = commits
    slot = await governed_slot(w)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    before = w.count(*BUSINESS)
    referred(await w.post(slot, {**body, "basis": None}), "source_authority_required")
    assert w.written(before) == {}


async def test_s0002_ac5_revocation_linearizes_with_the_commit(commits, monkeypatch):
    """Every response is either an acceptance decided before the revocation or a 404."""
    w = commits
    slots = [await w.slot() for _ in range(5)]
    actor = h.committer(w)
    bodies = [
        await w.prepared(s, w.body(money("1"), start=bound(START)), principal=actor) for s in slots
    ]
    ceiling = w.scalar(
        "SELECT id FROM operator_capability WHERE principal_id = %s "
        "AND action = 'execute_canonical_commit'",
        actor.id,
    )

    landed = asyncio.Event()
    record = SqlAlchemyCommitStore.record_acceptance

    async def recorded(self, *args):  # type: ignore[no-untyped-def]
        await record(self, *args)
        landed.set()

    monkeypatch.setattr(SqlAlchemyCommitStore, "record_acceptance", recorded)

    async def revoke():  # type: ignore[no-untyped-def]
        await landed.wait()  # one commit holds the capability, uncommitted
        await asyncio.to_thread(
            w.execute, "SELECT * FROM brain_capability_revoke(%s, 'ops', 'race')", ceiling
        )

    *responses, _ = await asyncio.gather(
        *(w.post(s, b, principal=actor) for s, b in zip(slots, bodies, strict=True)), revoke()
    )
    accepted = [r for r in responses if r.status_code == 201]
    assert accepted and {r.status_code for r in responses} <= {201, 404}
    assert w.scalar("SELECT count(*) FROM canonical_fact_version") == len(accepted)
    late = w.scalar(
        "SELECT count(*) FROM canonical_commit c, operator_capability o WHERE o.id = %s AND "
        "c.id IN (SELECT commit_id FROM canonical_fact_version) AND c.created_at > o.revoked_at",
        ceiling,
    )
    assert late == 0
    after = await w.post(slots[0], {**bodies[0], "idempotency_key": "after-key"}, principal=actor)
    assert after.status_code == 404


async def test_s0002_ac6_extraction_principals_never_hold_the_ceiling(commits):
    w = commits
    worker = h.committer(w)
    capability = await w.governance.grant(worker.id, w.a.scope)
    artifact = w.a.artifact_id
    w.execute(
        "INSERT INTO document_job (id, tenant_id, knowledge_base_id, artifact_id, request_key, "
        "payload, state, attempt, max_attempts, generation, available_at, leased_until) "
        "SELECT %s, tenant_id, knowledge_base_id, id, %s, jsonb_build_object('actor_id', "
        "%s::text), 'queued', 0, 1, 0, 0, 0 FROM content_artifact WHERE id = %s",
        uuid4(),
        str(uuid4()),
        str(worker.id),
        artifact,
    )
    with pytest.raises(IntegrityError, match="capability_extraction_principal"):
        await w.governance.grant(worker.id, w.a.scope)
    # A ceiling granted before the principal started extracting stops working too.
    assert w.scalar("SELECT revoked_at IS NULL FROM operator_capability WHERE id = %s", capability)
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1"), start=bound(START)))
    assert (await w.post(slot, body, principal=worker)).status_code == 404
    assert w.scalar("SELECT count(*) FROM canonical_fact_version") == 0


async def test_s0001_ac7_s0002_ac7_success_audit_is_complete_and_content_free(commits):
    w = commits
    slot = await governed_slot(w)
    evidence = await w.source(money("7654321"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = await w.based(slot, w.body(money("7654321"), start=bound(START), evidence=[evidence]))
    result = (await w.post(slot, body)).json()
    event = w.attempt()
    audit = event["audit"]
    assert (event["outcome"], event["reason_code"]) == ("ACCEPTED", None)
    assert event["commit_id"] == result["commit_id"]
    policy = body["basis"]["expected_source_policy"]
    assert (event["policy_id"], event["policy_version"]) == (policy["policy_id"], 1)
    assert audit["actor_principal_id"] == str(w.service.id) == event["principal_id"]
    assert audit["grant_revision"] >= 1 and len(audit["policy_hash"]) == 64
    assert audit["operation_outcome"] == "succeeded" and audit["trace_id"] == event["trace_id"]
    assert (
        w.scalar(
            "SELECT authorization_decision_id::text FROM canonical_commit WHERE id = %s",
            UUID(result["commit_id"]),
        )
        == audit["decision_id"]
    )
    assert (event["tenant_id"], event["knowledge_base_id"]) == tuple(map(str, w.a.scope))
    assert "7654321" not in json.dumps(event)


# --- S0003 review stays a separate act --------------------------------------------------


def reviewer_of(w):  # type: ignore[no-untyped-def]
    return w.person("Reviewer")


async def decide(w, item, action, principal, **extra):  # type: ignore[no-untyped-def]
    batch, version = w.rows(
        "SELECT review_batch_id, assertion_version FROM review_item WHERE id = %s", item
    )[0]
    async with w.client(principal) as client:
        return await client.post(
            f"/reviews/batches/{batch}/decisions",
            json={
                "decisions": [
                    {
                        "review_item_id": str(item),
                        "action": action,
                        "assertion_version": version,
                        **extra,
                    }
                ]
            },
        )


async def refused_slot(w):  # type: ignore[no-untyped-def]
    """A slot, its body and the open review item of a no-rule refusal."""
    slot = await w.slot()
    await w.governance.grant(w.service.id, w.a.scope)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    outcome = referred(await w.submit(slot, body), "source_authority_no_rule")
    item = w.scalar(
        "SELECT review_item_id FROM commit_review_referral WHERE id = %s",
        UUID(outcome["referral_id"]),
    )
    return slot, body, item, UUID(outcome["referral_id"])


def referral_events(w, referral):  # type: ignore[no-untyped-def]
    return [
        r[0]
        for r in w.rows(
            "SELECT event_type FROM commit_referral_event WHERE referral_id = %s ORDER BY sequence",
            referral,
        )
    ]


async def test_s0003_ac1_ac2_ac6_ac7_an_accepting_review_commits_nothing(commits):
    w = commits
    slot, body, item, referral = await refused_slot(w)
    reviewer = reviewer_of(w)
    before = w.count(*BUSINESS)
    annotated = await decide(w, item, "ACCEPT", reviewer)
    assert annotated.status_code == 200, annotated.text
    assert w.written(before) == {}
    assert referral_events(w, referral) == ["OPENED", "ANNOTATED"]
    # Neither the reviewer (role or ceiling) nor their ACCEPT carries the commit.
    denied = await w.submit(slot, {**body, "idempotency_key": "by-reviewer"}, principal=reviewer)
    assert denied.status_code == 404
    await w.governance.grant(reviewer.id, w.a.scope)
    denied = await w.submit(slot, {**body, "idempotency_key": "by-reviewer"}, principal=reviewer)
    assert denied.status_code == 404
    again = await w.submit(slot, {**body, "idempotency_key": "still-no-rule"})
    referred(again, "source_authority_no_rule")
    assert w.written(before) == {}
    # A new approved policy, re-evaluated by a fresh submission, resolves it.
    predicate = w.scalar("SELECT predicate_key FROM fact_slot WHERE id = %s", slot)
    await w.governance.activate(w.a.scope, predicate, GL_RULES)
    accepted = await w.submit(slot, {**body, "idempotency_key": "after-policy"})
    assert accepted.status_code == 201, accepted.text
    assert referral_events(w, referral)[-1] == "CLOSED_ACCEPTED"
    assert (
        w.scalar(
            "SELECT reviewer_principal_id FROM review_decision WHERE review_item_id = %s", item
        )
        == reviewer.id
    )
    assert w.attempt()["principal_id"] == str(w.service.id)
    original = w.scalar(
        "SELECT convert_from(a.proposal, 'UTF8')::jsonb->'value' FROM commit_attempt a JOIN "
        "commit_review_referral r ON r.first_attempt_id = a.id WHERE r.id = %s",
        referral,
    )
    assert original == money("1")


async def test_s0003_ac3_a_foreign_or_mismatched_decision_changes_nothing(commits):
    w = commits
    slot, other = await w.slot(), await w.slot()
    evidence = w.evidence(("2026-06-01", "DAY"))
    (original,) = (await w.accepted(slot, "1", evidence=[evidence]))["fact_version_ids"]
    await w.accepted(other, "1", evidence=[w.evidence()])
    decision = w.seed_decision(evidence, "CORRECT", corrected_value=money("2"))
    unrelated = w.seed_decision(w.evidence(), "CORRECT", corrected_value=money("2"))
    for review, amount in ((unrelated, "2"), (decision, "3")):
        body = w.body(
            money(amount),
            start=bound(START),
            evidence=[evidence],
            change_reason="corrected",
            expected_current=UUID(original),
        )
        body = await w.prepared(slot, {**body, "review_decision_id": str(review)})
        before = w.count(*BUSINESS)
        refused = await w.post(slot, body)
        assert refused.status_code == 422, refused.text
        assert w.written(before) == {}


async def test_s0003_ac5_a_replayed_review_adds_no_second_decision(commits):
    w = commits
    _slot, _body, item, referral = await refused_slot(w)
    reviewer = reviewer_of(w)
    assert (await decide(w, item, "ACCEPT", reviewer)).status_code == 200
    await decide(w, item, "ACCEPT", reviewer)
    effective = w.scalar(
        "SELECT count(*) FROM review_decision WHERE review_item_id = %s AND NOT stale", item
    )
    assert effective == 1
    assert referral_events(w, referral).count("ANNOTATED") == 1
    assert w.scalar("SELECT count(*) FROM learning_candidate_reservation") == 0


async def test_referral_closes_on_reject_never_before_a_decision(commits):
    w = commits
    slot, body, item, referral = await refused_slot(w)
    rejected = await decide(w, item, "REJECT", reviewer_of(w), reason_code="MISREAD_VALUE")
    assert rejected.status_code == 200, rejected.text
    assert referral_events(w, referral) == ["OPENED", "CLOSED_REJECTED"]
    # The same proposal keeps pointing at the closed task instead of opening another.
    outcome = referred(
        await w.submit(slot, {**body, "idempotency_key": "after-reject"}),
        "source_authority_no_rule",
    )
    assert outcome["referral_id"] == str(referral)


async def test_a_referral_follows_the_task_that_replaces_its_own(commits):
    """A decision about an outdated assertion opens a new task; the referral moves to it."""
    w = commits
    slot, body, item, referral = await refused_slot(w)
    w.execute(
        "UPDATE assertion SET version = version + 1 WHERE id = "
        "(SELECT assertion_id FROM review_item WHERE id = %s)",
        item,
    )
    await decide(w, item, "ACCEPT", reviewer_of(w))
    current = w.scalar("SELECT review_item_id FROM commit_review_referral WHERE id = %s", referral)
    assert current != item
    assert referral_events(w, referral) == ["OPENED", "ITEM_REPLACED"]
    rejected = await decide(w, current, "REJECT", reviewer_of(w), reason_code="MISREAD_VALUE")
    assert rejected.status_code == 200, rejected.text
    assert referral_events(w, referral)[-1] == "CLOSED_REJECTED"


# --- S0004 durable refusals ---------------------------------------------------------------


async def test_s0004_ac1_ac3_adjudicable_temporal_refusal_keeps_its_422(commits):
    w = commits
    slot = await governed_slot(w)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = w.body(money("1"), start=None, evidence=[evidence], attestation_zone="America/Chicago")
    before = w.count(*BUSINESS, *RECORDS)
    refused = await w.submit(slot, body)
    assert (refused.status_code, refused.json()["code"]) == (422, "start_unattested")
    assert "referral" not in refused.text
    assert w.written(before) == REFERRED
    event = w.attempt()
    assert (event["outcome"], event["reason_code"]) == ("REFUSED", "start_unattested")
    assert event["audit"]["operation_outcome"] == "failed" and event["referral_id"]


async def test_s0004_ac3_malformed_missing_and_denied_requests_open_no_task(commits):
    w = commits
    slot = await governed_slot(w)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = await w.based(slot, w.body(money("1"), start=bound(START), evidence=[evidence]))
    before = w.count(*BUSINESS, *RECORDS)
    assert (await w.post(slot, {**body, "basis": {"contract": "nope"}})).status_code == 422
    assert (await w.post(uuid4(), body)).status_code == 404
    assert (await w.post(slot, body, principal=w.person("TenantMember"))).status_code == 404
    assert w.written(before) == {}
    unknown = await w.post(slot, {**body, "evidence_refs": [str(uuid4())]})
    assert unknown.status_code == 422
    assert w.written(before) == REFUSED  # recorded, but nothing for a person to act on


async def test_s0004_ac2_ac4_one_task_per_proposal_across_keys(commits):
    w = commits
    slot, body, _item, referral = await refused_slot(w)
    before = w.count(*RECORDS)
    for key in ("same-key-2", "same-key-3"):
        outcome = referred(
            await w.submit(slot, {**body, "idempotency_key": key}), "source_authority_no_rule"
        )
        assert outcome["referral_id"] == str(referral)
    assert w.written(before) == {"commit_attempt": 2, "commit_attempt_event": 2}
    other = {**body, "value": money("9"), "idempotency_key": "other-proposal"}
    outcome = referred(await w.submit(slot, other), "source_authority_no_rule")
    assert outcome["referral_id"] != str(referral)
    # Another reason of the same family joins the same task as an event.
    predicate = w.scalar("SELECT predicate_key FROM fact_slot WHERE id = %s", slot)
    await w.governance.activate(
        w.a.scope, predicate, {REQUESTED.value: "ADVISORY", ISSUED.value: "ADVISORY"}
    )
    outcome = referred(
        await w.submit(slot, {**body, "idempotency_key": "advisory-now"}),
        "source_not_authoritative",
    )
    assert outcome["referral_id"] == str(referral)
    assert referral_events(w, referral) == ["OPENED", "REASON_CHANGED"]


async def test_s0004_ac5_the_task_inherits_every_source_restriction(commits):
    w = commits
    slot = await w.slot()
    await w.governance.grant(w.service.id, w.a.scope)
    secret = await w.source(money("1"), classifications=("restricted",))
    await w.governance.bind(w.a.scope, slot, await w.attest(secret))
    body = w.body(money("1"), start=bound(START), evidence=[secret])
    outcome = referred(await w.submit(slot, body), "source_authority_no_rule")
    item = w.scalar("SELECT review_item_id FROM commit_review_referral")
    for principal, status in (
        (w.person("Reviewer"), 200),
        (w.person("Reviewer", classifications=("internal",)), 404),
    ):
        async with w.client(principal) as client:
            assert (await client.get(f"/reviews/{item}")).status_code == status
    # A committer who may not read the task is not told that it exists.
    blind = w.person("ServicePrincipal", kind=w.service.kind)
    await w.governance.grant(blind.id, w.a.scope)
    hidden = referred(
        await w.submit(slot, {**body, "idempotency_key": "blind-key"}, principal=blind),
        "source_authority_no_rule",
    )
    assert "referral_id" in outcome and "referral_id" not in hidden


async def test_s0004_ac6_a_failing_refusal_sink_reports_no_referral(commits):
    w = commits
    slot = await w.slot()
    await w.governance.grant(w.service.id, w.a.scope)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    probe = await w.based(slot, body)
    with w.failing_write(None) as writes:
        referred(
            await w.post(slot, {**probe, "idempotency_key": "probe-key"}),
            "source_authority_no_rule",
        )
    fresh = await w.based(slot, {**body, "value": money("2"), "idempotency_key": "sink-key"})
    before = w.count(*BUSINESS, *RECORDS)
    referrals = {k: v for k, v in before.items() if "referral" in k or k == "review_item"}
    rolled_back = 0
    for position in range(len(writes)):
        with w.failing_write(position) as seen:
            response = await w.post(slot, {**fresh, "idempotency_key": f"sink-{position}"})
        assert len(seen) > position, position
        assert response.status_code == 503, (position, seen[position], response.text)
        assert "referral" not in response.text
        # A failure before the refusal is itself recorded, but opens no task.
        assert w.written(referrals) == {}, (position, seen[position])
        rolled_back += w.written(before) == {}
    assert rolled_back


async def test_s0004_ac7_refusal_records_are_append_only(commits):
    w = commits
    await refused_slot(w)
    for table in ("commit_attempt", "commit_attempt_event", "commit_referral_event"):
        for statement in (f"DELETE FROM {table}", f"TRUNCATE {table} CASCADE"):
            with pytest.raises(Exception, match="append-only"):
                w.execute(statement)
    with pytest.raises(Exception, match="append-only|immutable"):
        w.execute("UPDATE commit_attempt_event SET reason_code = 'edited'")


# --- S0005 atomicity and replay -------------------------------------------------------------


async def test_s0005_ac1_s0002_ac7_failure_at_every_write_leaves_no_success(commits):
    w = commits
    slot = await w.slot()
    await w.accepted(slot, "1")
    evidence = w.evidence()
    template = w.body(money("2"), start=bound("2026-06-01T05:00:00Z"), evidence=[evidence])

    async def once(position):  # type: ignore[no-untyped-def]
        body = await w.prepared(slot, {**template, "idempotency_key": f"write-{uuid4()}"})
        before = w.count(*BUSINESS)
        with w.failing_write(position) as seen:
            response = await w.post(slot, body)
        return response, w.written(before), seen

    position, covered = 0, []
    while True:
        response, written, seen = await once(position)
        if response.status_code == 201:
            break
        assert response.status_code == 503, (seen[position], response.text)
        assert written == {}, seen[position]
        covered.append(seen[position].lower())
        position += 1
        assert position < 60
    for write in (
        "insert into commit_attempt ",
        "insert into commit_attempt_event",
        "insert into commit_source_basis",
        "insert into canonical_commit",
        "insert into canonical_fact_version",
        "update canonical_fact_version",
        "insert into canonical_fact_change",
        "insert into outbox_event",
        "select * from brain_guard.append_decision",
        "select * from brain_guard.tighten_slot",
    ):
        assert any(c.startswith(write) for c in covered), (write, "\n".join(covered))
    assert written["canonical_commit"] == 1 and written["outbox_event"] == 1


async def test_s0005_ac2_replay_returns_the_original_result(commits):
    """Also the dropped-response case: by now the expected revision is stale."""
    w = commits
    slot = await w.slot()
    first = await w.accepted(slot, "1")
    body = await w.prepared(
        slot,
        w.body(
            money("2"),
            start=bound("2026-06-01T05:00:00Z"),
            expected_current=UUID(first["fact_version_ids"][0]),
        ),
    )
    original = await w.post(slot, body)
    assert original.status_code == 201, original.text
    before = w.count(*BUSINESS, *RECORDS)
    replay = await w.post(slot, body)
    assert replay.status_code == 200 and replay.json() == original.json()
    assert w.written(before) == {}
    # Order of members and of evidence is not part of the proposal's identity.
    shuffled = dict(reversed(list(body.items())))
    assert (await w.post(slot, shuffled)).status_code == 200
    different = await w.post(slot, {**body, "value": money("3")})
    assert (different.status_code, different.json()["code"]) == (
        409,
        "idempotency_payload_mismatch",
    )
    assert w.written(before) == {"commit_attempt_event": 1}
    # The key belongs to its principal: another committer's request is its own attempt.
    actor = h.committer(w)
    other = await w.prepared(slot, {**body, "basis": None}, principal=actor)
    assert other["idempotency_key"] == body["idempotency_key"]
    attempts = w.count("commit_attempt")
    theirs = await w.post(slot, other, principal=actor)
    assert (theirs.status_code, theirs.json()["code"]) == (409, "stale_version")
    assert w.written(attempts) == {"commit_attempt": 1}


async def test_s0004_ac6_a_landed_commit_is_never_recorded_as_refused(commits, monkeypatch):
    """A resend that fails, and the loser of two identical requests (CR-F18-02)."""
    w = commits
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1"), start=bound(START)))
    refuse, winner = AuthorizationExecution._refused, []

    async def overtaken(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        if not winner:
            winner.append(None)
            await self._safe_rollback()
            winner[0] = (await w.post(slot, body)).status_code
        return await refuse(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(AuthorizationExecution, "_refused", overtaken)
        with w.failing_write(8):
            assert (await w.post(slot, body)).status_code == 503
    assert winner == [201]
    with w.failing_write(None) as writes:
        assert (await w.post(slot, body)).status_code == 200
    for position in range(len(writes)):
        with w.failing_write(position):
            assert (await w.post(slot, body)).status_code == 503
    assert w.rows("SELECT outcome FROM commit_attempt_event") == [("ACCEPTED",)]
    async with coordinator(w) as service:
        attempt = w.scalar("SELECT id FROM commit_attempt")
        found = await service.read_attempt(w.service, slot, attempt, trace_id="resend")
    assert found.outcome == "ACCEPTED" and found.commit_result is not None


@pytest.mark.parametrize("lost", ["ceiling", "membership", "source"])
async def test_s0005_ac3_a_replay_needs_current_authority(commits, lost):
    w = commits
    slot = await w.slot()
    actor = h.committer(w)
    evidence = w.evidence(("2026-06-01", "DAY"))
    body = await w.prepared(
        slot, w.body(money("1"), start=bound(START), evidence=[evidence]), principal=actor
    )
    assert (await w.post(slot, body, principal=actor)).status_code == 201
    assert (await w.post(slot, body, principal=actor)).status_code == 200
    if lost == "ceiling":
        w.execute(
            "SELECT brain_capability_revoke(id, 'ops', 'test') FROM operator_capability "
            "WHERE principal_id = %s",
            actor.id,
        )
    elif lost == "membership":
        with Session(w.sync_engine) as session, session.begin():
            for (membership,) in w.rows(
                "SELECT id FROM membership WHERE principal_id = %s", actor.id
            ):
                revoke_membership(
                    session,
                    membership,
                    operator_id=fixtures.SYNTHETIC_OPERATOR,
                    approval_ref="test",
                    at=datetime.now(UTC),
                )
    else:
        w.execute(
            "UPDATE resource_access SET source_acl_ids = '[\"acl-new\"]'::jsonb "
            "WHERE resource_type = 'content_artifact' AND resource_id = %s",
            w.artifact_of(evidence),
        )
        w.execute(
            "UPDATE membership SET source_acl_ids = '[]'::jsonb WHERE principal_id = %s", actor.id
        )
    before = w.count(*BUSINESS, *RECORDS)
    denied = await w.post(slot, body, principal=actor)
    assert denied.status_code == 404, denied.text
    assert "fact_version" not in denied.text
    assert w.written(before) == {}


async def test_s0005_ac4_two_racing_revisions_have_one_winner(commits):
    w = commits
    slot = await w.slot()
    (current,) = (await w.accepted(slot, "1"))["fact_version_ids"]
    bodies = [
        await w.prepared(
            slot,
            w.body(money(a), start=bound("2026-06-01T05:00:00Z"), expected_current=UUID(current)),
        )
        for a in ("2", "3")
    ]
    before = w.count(*BUSINESS)
    responses = await asyncio.gather(*(w.post(slot, b) for b in bodies))
    assert sorted(r.status_code for r in responses) == [201, 409]
    loser = next(r for r in responses if r.status_code == 409)
    assert loser.json()["code"] in {"stale_version", "concurrent_commit", "temporal_conflict"}
    assert w.written(before)["canonical_commit"] == 1
    failed = w.rows(
        "SELECT e.reason_code, a.operation_outcome FROM commit_attempt_event e "
        "JOIN audit_event a ON a.id = e.audit_event_id WHERE e.outcome = 'REFUSED'"
    )
    assert failed == [(loser.json()["code"], "failed")]


async def test_s0005_ac4_the_same_request_twice_at_once_commits_once(commits):
    w = commits
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1"), start=bound(START)))
    before = w.count(*BUSINESS)
    responses = await asyncio.gather(*(w.post(slot, body) for _ in range(4)))
    assert sorted(r.status_code for r in responses) == [200, 200, 200, 201]
    assert len({r.json()["commit_id"] for r in responses}) == 1
    assert w.written(before)["canonical_commit"] == 1


async def test_s0005_ac7_timestamps_stay_separate_and_reads_are_immediate(commits):
    w = commits
    slot = await w.slot()
    body = await w.prepared(slot, w.body(money("1"), start=bound(START)))
    body.update(
        source_received_at="2026-06-01T01:00:00Z",
        artifact_created_at="2026-06-01T02:00:00Z",
        assertion_created_at="2026-06-01T03:00:00Z",
    )
    accepted = await w.post(slot, body)
    assert accepted.status_code == 201, accepted.text
    (row,) = w.versions(slot)
    stamps = [
        row[k]
        for k in (
            "source_received_at",
            "artifact_created_at",
            "assertion_created_at",
            "canonical_accepted_at",
        )
    ]
    assert [s[:13] for s in stamps[:3]] == ["2026-06-01T01", "2026-06-01T02", "2026-06-01T03"]
    assert len(set(stamps)) == 4
    known = w.scalar("SELECT clock_timestamp()")
    assert (await w.read(slot, "2026-07-01T00:00:00Z")).json()["value"] == money("1")
    assert w.scalar("SELECT count(*) FROM projection_receipt") == 0
    await w.accepted(slot, "2", start=bound("2026-06-01T05:00:00Z"))
    assert (await w.read(slot, "2026-07-01T00:00:00Z")).json()["value"] == money("2")
    past = await w.read(slot, "2026-07-01T00:00:00Z", known.isoformat())
    assert past.json()["value"] == money("1")


async def test_an_acceptance_proof_works_once_and_only_for_its_slot(commits):
    from brain_persistence.repositories import SqlAlchemyFactCommitRepository
    from brain_temporal.commit import AcceptanceProof, AcceptanceRefused
    from sqlalchemy.ext.asyncio import AsyncSession

    w = commits
    slot = await w.slot()
    await w.accepted(slot, "1")
    event = w.attempt()
    used = UUID(event["attempt_id"]), UUID(event["audit"]["decision_id"])
    async with AsyncSession(w.engine) as session:
        repository = SqlAlchemyFactCommitRepository(session)
        for attempt, decision, target in (
            (*used, slot),
            (uuid4(), uuid4(), slot),
            (*used, await w.slot()),
        ):
            with pytest.raises(AcceptanceRefused):
                await repository.verify_acceptance(
                    AcceptanceProof(attempt, decision, *w.a.scope, target)
                )


# --- internal reads of the coordinator -----------------------------------------------------


@asynccontextmanager
async def coordinator(w):  # type: ignore[no-untyped-def]
    """The coordinator as an in-process caller composes it, with the real API logins."""
    async with w.unit_of_work() as session:
        execution = AuthorizationExecution(
            SqlAlchemyAuthorityStore(session), w.policy, w.policy.release
        )
        yield commit_coordinator(session, execution, w.registry)


def proposal_of(slot, body):  # type: ignore[no-untyped-def]
    def at(name):  # type: ignore[no-untyped-def]
        return datetime.fromisoformat(body[name].replace("Z", "+00:00"))

    return CommitProposal(
        slot_id=slot,
        value=body["value"],
        valid_from=None,
        valid_to=None,
        change_reason=None,
        evidence_refs=tuple(UUID(e) for e in body["evidence_refs"]),
        review_decision_id=None,
        source_received_at=at("source_received_at"),
        artifact_created_at=at("artifact_created_at"),
        assertion_created_at=at("assertion_created_at"),
        expected_current_version_id=None,
        idempotency_key=body["idempotency_key"],
        temporal=body["temporal"],
    )


async def test_read_basis_is_what_submit_then_accepts(commits):
    w = commits
    slot = await governed_slot(w)
    evidence = await w.source(money("1"))
    await w.governance.bind(w.a.scope, slot, await w.attest(evidence))
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    before = w.count(*BUSINESS, *RECORDS)
    async with coordinator(w) as service:
        basis = await service.read_basis(w.service, proposal_of(slot, body), trace_id="basis")
    assert w.written(before) == {}
    assert basis_document(basis) == (await w.based(slot, body))["basis"]
    accepted = await w.post(slot, {**body, "basis": basis_document(basis)})
    assert accepted.status_code == 201, accepted.text
    # It needs the commit capability, exactly as `submit` does.
    reader = w.person("ServicePrincipal", kind=w.service.kind)
    async with coordinator(w) as service:
        with pytest.raises(AuthorizationDenied):
            await service.read_basis(reader, proposal_of(slot, body), trace_id="basis")
    # CR-F18-07: the missing capability is audited as a denial, not as an allowed failure.
    audited = w.rows(
        "SELECT decision, operation_outcome FROM audit_event WHERE actor_principal_id = %s "
        "AND resource_type = 'fact_slot'",
        reader.id,
    )
    assert audited == [(False, "denied")]


async def test_read_attempt_shows_the_callers_own_outcome_only(commits):
    w = commits
    accepted_slot = await w.slot()
    accepted = await w.accepted(accepted_slot)
    accepted_attempt = w.scalar("SELECT id FROM commit_attempt WHERE slot_id = %s", accepted_slot)
    slot, evidence = await w.slot(), await w.source(money("1"))
    outcome = referred(
        await w.submit(slot, w.body(money("1"), start=bound(START), evidence=[evidence])),
        "source_authority_no_rule",
    )
    refused_attempt = w.scalar("SELECT id FROM commit_attempt WHERE slot_id = %s", slot)

    async def read(principal, slot_id, attempt):  # type: ignore[no-untyped-def]
        async with coordinator(w) as service:
            return await service.read_attempt(principal, slot_id, attempt, trace_id="read")

    landed = await read(w.service, accepted_slot, accepted_attempt)
    assert (landed.outcome, str(landed.commit_result.commit_id)) == (
        "ACCEPTED",
        accepted["commit_id"],
    )
    waiting = await read(w.service, slot, refused_attempt)
    assert (waiting.outcome, waiting.reason_code) == (
        "REVIEW_REQUIRED",
        "source_authority_no_rule",
    )
    assert str(waiting.referral_id) == outcome["referral_id"]
    # Another committer, who may not read the task, sees their outcome without its ID.
    blind = w.person("ServicePrincipal", kind=w.service.kind)
    await w.governance.grant(blind.id, w.a.scope)
    body = w.body(money("1"), start=bound(START), evidence=[evidence])
    referred(await w.submit(slot, body, principal=blind), "source_authority_no_rule")
    blind_attempt = w.scalar("SELECT id FROM commit_attempt WHERE principal_id = %s", blind.id)
    hidden = await read(blind, slot, blind_attempt)
    assert (hidden.outcome, hidden.referral_id) == ("REVIEW_REQUIRED", None)
    other = w.person("ServicePrincipal", kind=w.service.kind)
    for principal, slot_id, attempt in (
        (other, slot, refused_attempt),
        (w.service, accepted_slot, refused_attempt),
        (w.service, slot, uuid4()),
    ):
        with pytest.raises(AttemptNotFound):
            await read(principal, slot_id, attempt)
    with pytest.raises(AuthorizationDenied):
        await read(w.service_b, slot, refused_attempt)
