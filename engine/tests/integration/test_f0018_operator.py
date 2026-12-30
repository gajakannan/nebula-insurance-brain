"""F0018-S0001 and S0008: operator capabilities, commands and their command lines."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from brain_commits import operator_cli
from brain_domain.commits import OperatorAction, OperatorRefused
from brain_security.identity_profile import load_identity_profile
from brain_testing import runtime_roles
from brain_testing.commits import CONTEXT
from brain_testing.runtime_roles import login
from engine.tests.fixtures.commits import harness as h
from sqlalchemy.exc import IntegrityError

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits
_clean_fact_tables = h._clean_fact_tables
PRODUCT = Path(__file__).resolve().parents[3]
GOVERNED = (
    "source_authority_release",
    "source_authority_selection",
    "source_attestation",
    "source_attestation_event",
    "commit_context",
    "lifecycle_record",
    "source_tombstone",
    "operator_command",
    "canonical_commit",
    "outbox_event",
)
APPROVAL = {"approval_ref": "synthetic-approval"}


def release(version=1, policy_id=None, **changes):  # type: ignore[no-untyped-def]
    return {
        "contract": "source-authority-policy/v1",
        "policy_id": str(policy_id or uuid4()),
        "version": version,
        "domain": "commercial-pc",
        "predicate_key": "gl:limit@v1",
        "context_key": CONTEXT,
        "effective": {"from": None, "to": None},
        "rules": [
            {
                "rule_id": "issued",
                "source_family": "AUTHENTICATED_ISSUED_PACKAGE",
                "disposition": "AUTHORITATIVE",
            }
        ],
        **APPROVAL,
        **changes,
    }


def activation(policy_id, version=1, expected=None):  # type: ignore[no-untyped-def]
    return {
        "release": {"policy_id": str(policy_id), "version": version},
        "expected_active": {"policy_id": str(policy_id), "version": expected} if expected else None,
        **APPROVAL,
    }


async def refused(awaitable) -> str:  # type: ignore[no-untyped-def]
    with pytest.raises(OperatorRefused) as refusal:
        await awaitable
    return refusal.value.code


@pytest.mark.parametrize(
    "held", ["none", "expired", "revoked", "other-command", "other-target", "other-kb", "role-only"]
)
async def test_s0001_ac7_s0008_ac6_a_command_needs_its_own_current_capability(commits, held):
    w = commits
    operator = w.person("Reviewer", "TenantMember")
    grant = OperatorAction.RELEASE_SOURCE_POLICY
    if held == "expired":
        await w.governance.grant(
            operator.id, w.a.scope, grant, lifetime=timedelta(milliseconds=300)
        )
        await asyncio.sleep(0.5)
    elif held == "revoked":
        capability = await w.governance.grant(operator.id, w.a.scope, grant)
        w.execute("SELECT * FROM brain_capability_revoke(%s, 'ops', 'test')", capability)
    elif held == "other-command":
        await w.governance.grant(operator.id, w.a.scope, OperatorAction.ACTIVATE_SOURCE_POLICY)
    elif held == "other-target":
        await w.governance.grant(operator.id, w.a.scope, grant, target_id=uuid4())
    elif held == "other-kb":
        await w.governance.grant(operator.id, w.b.scope, grant)
    before = w.count(*GOVERNED)
    payload = release()
    code = await refused(
        w.governance.command("release-policy", w.a.scope, payload, principal=operator)
    )
    assert code == "denied"
    assert w.written(before) == {}
    (audit,) = w.rows("SELECT to_jsonb(a) FROM audit_event a WHERE event_type = 'operator_command'")
    assert (audit[0]["decision"], audit[0]["operation_outcome"]) == (False, "denied")
    assert payload["policy_id"] not in json.dumps(audit[0])


async def test_s0001_ac1_a_release_is_immutable_and_activation_is_separate(commits):
    w, scope = commits, commits.a.scope
    policy_id = uuid4()
    first = await w.governance.command("release-policy", scope, release(1, policy_id))
    row = w.rows("SELECT to_jsonb(r) FROM source_authority_release r")[0][0]
    assert row["approval_ref"] == "synthetic-approval" and row["id"] == str(first.record_id)
    assert row["approved_by"] == str((await w.governance.operator(scope)).id)
    assert w.scalar("SELECT count(*) FROM source_authority_selection") == 0
    assert (
        await refused(w.governance.command("release-policy", scope, release(1, policy_id)))
        == "policy_version_exists"
    )
    for statement in (
        "UPDATE source_authority_release SET rules = '[]'",
        "DELETE FROM source_authority_release",
    ):
        with pytest.raises(Exception, match="append-only"):
            w.execute(statement)
    await w.governance.command("activate-policy", scope, activation(policy_id))
    await w.governance.command("release-policy", scope, release(2, policy_id))
    assert (
        await refused(w.governance.command("activate-policy", scope, activation(policy_id, 2)))
        == "policy_activation_conflict"
    )
    # Replacement and rollback are each one atomic pair of selection rows.
    await w.governance.command("activate-policy", scope, activation(policy_id, 2, expected=1))
    await w.governance.command("activate-policy", scope, activation(policy_id, 1, expected=2))
    assert w.rows(
        "SELECT r.version, s.action FROM source_authority_selection s "
        "JOIN source_authority_release r ON r.id = s.release_id ORDER BY s.sequence"
    ) == [
        (1, "ACTIVATED"),
        (1, "DEACTIVATED"),
        (2, "ACTIVATED"),
        (2, "DEACTIVATED"),
        (1, "ACTIVATED"),
    ]


async def test_concurrent_activations_leave_one_active_release(commits):
    w, scope = commits, commits.a.scope
    policies = [uuid4() for _ in range(4)]
    for policy_id in policies:
        await w.governance.command("release-policy", scope, release(1, policy_id))
    outcomes = await asyncio.gather(
        *(w.governance.command("activate-policy", scope, activation(p)) for p in policies),
        return_exceptions=True,
    )
    codes = [o.code for o in outcomes if isinstance(o, OperatorRefused)]
    assert codes == ["policy_activation_conflict"] * 3
    assert w.scalar("SELECT count(*) FROM source_authority_selection") == 1


async def test_a_repeated_command_returns_its_first_receipt(commits):
    w, scope = commits, commits.a.scope
    payload = release()
    first = await w.governance.command("release-policy", scope, payload, key="command-0001")
    before = w.count(*GOVERNED)
    again = await w.governance.command("release-policy", scope, payload, key="command-0001")
    assert (first.status, again.status) == ("RECORDED", "REPLAYED")
    assert (again.record_id, again.event_id) == (first.record_id, first.event_id)
    other = {**payload, "approval_ref": "another"}
    assert (
        await refused(w.governance.command("release-policy", scope, other, key="command-0001"))
        == "idempotency_payload_mismatch"
    )
    assert w.written(before) == {}
    burst = await asyncio.gather(
        *(
            w.governance.command(
                "release-policy", scope, release(3, UUID(payload["policy_id"])), key="command-0002"
            )
            for _ in range(3)
        )
    )
    assert sorted(r.status for r in burst) == ["RECORDED", "REPLAYED", "REPLAYED"]


async def test_attestations_bind_an_exact_version_and_context(commits):
    w, scope = commits, commits.a.scope
    slot, evidence = await w.slot(), await w.source()
    foreign = w.scalar(
        "SELECT document_version_id FROM content_artifact WHERE id = %s", w.b.artifact_id
    )
    with pytest.raises(OperatorRefused, match="not_found"):
        await w.governance.attest(scope, foreign)
    with pytest.raises(OperatorRefused, match="not_found"):
        await w.governance.attest(scope, uuid4())
    attestation = await w.attest(evidence)
    with pytest.raises(OperatorRefused, match="context_mismatch"):
        await w.governance.bind(scope, slot, attestation, context_key="another")
    with pytest.raises(OperatorRefused, match="not_found"):
        await w.governance.bind(scope, uuid4(), attestation)
    await w.governance.bind(scope, slot, attestation)
    revocation = {"attestation_id": str(attestation), "reason": "error", **APPROVAL}
    await w.governance.command("revoke-attestation", scope, revocation)
    assert (
        await refused(w.governance.command("revoke-attestation", scope, revocation))
        == "attestation_not_current"
    )
    with pytest.raises(OperatorRefused, match="attestation_not_current"):
        await w.governance.bind(scope, slot, attestation)
    (row,) = w.rows("SELECT to_jsonb(s) FROM source_attestation s")
    assert row[0]["actor_principal_id"] and row[0]["attested_at"]
    assert (row[0]["tenant_id"], row[0]["knowledge_base_id"]) == tuple(map(str, scope))


async def test_failure_at_every_write_leaves_no_command_effect(commits):
    w, scope = commits, commits.a.scope
    await w.governance.operator(scope)
    before = w.count(*GOVERNED)
    position = 0
    while True:
        try:
            with w.failing_write(position) as seen:
                await w.governance.command("release-policy", scope, release())
        except Exception:  # noqa: BLE001 - any storage failure
            assert w.written(before) == {}, seen[position]
            position += 1
            assert position < 40
            continue
        break
    assert position >= 5


async def test_every_event_follows_its_contract_and_stays_content_free(commits):
    from brain_contracts.schema_runtime import ContractRef, validate_contract

    w = commits
    slot = await w.slot()
    await w.accepted(slot, "7654321")
    events = [r[0] for r in w.rows("SELECT payload FROM outbox_event")]
    for payload in events:
        validate_contract(
            ContractRef("semantic-commit-event-v1", "1"), payload, profile="portable-json/v1"
        )
    assert {e["event_type"] for e in events} == {
        "SOURCE_POLICY_RELEASED",
        "SOURCE_POLICY_ACTIVATED",
        "SOURCE_ATTESTED",
        "COMMIT_CONTEXT_BOUND",
        "CANONICAL_COMMITTED",
    }
    assert "7654321" not in json.dumps(events)


# --- provisioning rules -----------------------------------------------------------------


async def test_provisioning_needs_a_principal_scope_expiry_and_attribution(commits):
    w = commits
    person = w.person()
    later = datetime.now(UTC) + timedelta(hours=1)
    good = [person.id, *w.a.scope, "attest_source", None, later, "ops", "approval"]
    for position, value, code in (
        (0, uuid4(), "capability_principal_invalid"),
        (2, uuid4(), "capability_scope_invalid"),
        (3, "own_everything", "capability_action_unknown"),
        (5, datetime.now(UTC) - timedelta(seconds=1), "capability_expiry_invalid"),
        (6, "", "capability_attribution_required"),
        (7, "", "capability_attribution_required"),
    ):
        arguments = list(good)
        arguments[position] = value
        with pytest.raises(Exception, match=code):
            w.execute(
                "SELECT * FROM brain_capability_grant(%s::uuid, %s::uuid, %s::uuid, %s, %s::uuid,"
                " %s, %s, %s)",
                *arguments,
            )
    assert w.scalar("SELECT count(*) FROM operator_capability") == 0
    with pytest.raises(IntegrityError):
        await w.governance.grant(uuid4(), w.a.scope)


def in_days(days: int) -> str:
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


def test_provision_capability_command_line(commits):
    w = commits
    person = w.person()
    runtime_roles.enable(w.url)
    provisioner = runtime_roles.login(w.url, "brain_provisioner")

    def run(*arguments, url=provisioner):  # type: ignore[no-untyped-def]
        process = subprocess.run(  # noqa: S603
            [sys.executable, str(PRODUCT / "scripts/ops/provision_capability.py"), *arguments],
            capture_output=True,
            text=True,
            check=False,
            env={
                "PATH": "/usr/bin:/bin",
                **({"BRAIN_PROVISIONER_DATABASE_URL": url} if url else {}),
            },
        )
        assert "Traceback" not in process.stderr, process.stderr
        return process.returncode, json.loads(process.stdout)

    scope = ("--tenant", str(w.a.tenant_id), "--knowledge-base", str(w.a.knowledge_base_id))
    who = ("--operator", "ops", "--approval-ref", "CHG-1")
    grant = ("grant", "--principal", str(person.id), *scope, "--action", "attest_source", *who)
    code, granted = run(*grant, "--expires-at", in_days(30))
    assert (code, granted["status"], granted["revision"]) == (0, "OK", 1)
    code, listed = run("list", *scope)
    assert code == 0 and [c["capability_id"] for c in listed["capabilities"]] == [
        granted["capability_id"]
    ]
    # Past, or longer than any grant may last.
    for expiry in ("2000-01-01T00:00:00Z", in_days(91)):
        code, late = run(*grant, "--expires-at", expiry)
        assert (code, late) == (1, {"status": "REFUSED", "code": "capability_expiry_invalid"})
    # A repeated grant would survive the revocation of the first.
    code, twice = run(*grant, "--expires-at", in_days(30))
    assert (code, twice) == (1, {"status": "REFUSED", "code": "capability_already_active"})
    revoke = ("revoke", "--capability", granted["capability_id"], *who)
    assert run(*revoke)[1]["revision"] == 2
    assert run(*revoke) == (1, {"status": "REFUSED", "code": "capability_not_active"})
    events = w.rows(
        "SELECT event_type, asserted_operator, session_login, client_address IS NOT NULL "
        "FROM operator_capability_event ORDER BY revision"
    )
    login = "brain_provisioner"
    assert events == [("GRANTED", "ops", login, True), ("REVOKED", "ops", login, True)]
    assert run("list", *scope, url=None) == (1, {"status": "REFUSED", "code": "credential_missing"})

    # Issuer bindings: only a service, only the two logins that need one, once.
    bind = ("bind-issuer", "--login", "brain_worker_issuer", *who)
    code, bound = run(*bind, "--principal", str(w.service.id))
    assert (code, bound["status"]) == (0, "OK"), bound
    for principal, reason in (
        (w.service.id, "issuer_already_bound"),
        (person.id, "issuer_principal_invalid"),
    ):
        refused = {"status": "REFUSED", "code": reason}
        assert run(*bind, "--principal", str(principal)) == (1, refused)
    unbind = ("unbind-issuer", *bind[1:], "--principal", str(w.service.id))
    assert run(*unbind)[0] == 0
    assert run(*unbind)[0] == 1
    assert (
        w.scalar("SELECT count(*) FROM brain_guard.issuer_principal WHERE unbound_at IS NULL") == 0
    )


# --- operator command line --------------------------------------------------------------


def run_cli(monkeypatch, capsys, compose, *arguments):  # type: ignore[no-untyped-def]
    monkeypatch.setattr(operator_cli, "COMPOSE", lambda: compose)
    code = operator_cli.main(list(arguments))
    return code, capsys.readouterr()


async def test_the_command_line_runs_a_request_file(commits, monkeypatch, capsys, tmp_path):
    from contextlib import asynccontextmanager

    from brain_commits.commands import OperatorCommandRunner
    from brain_persistence.operator_commands import SqlAlchemyOperatorStore
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.pool import NullPool

    w, scope = commits, commits.a.scope
    operator = await w.governance.operator(scope)

    @asynccontextmanager
    async def compose(token_file):  # type: ignore[no-untyped-def]
        if token_file.read_text() != "synthetic-token":
            raise OperatorRefused("unauthenticated")
        engine = create_async_engine(w.engine.url, poolclass=NullPool)
        async with AsyncSession(engine) as session:
            yield (
                OperatorCommandRunner(SqlAlchemyOperatorStore(session), lambda: datetime.now(UTC)),
                operator,
            )

    payload = {"tenant_id": str(scope[0]), "knowledge_base_id": str(scope[1]), **release()}
    request, token = tmp_path / "request.json", tmp_path / "token"
    request.write_text(
        json.dumps(
            {"operation": "release-policy", "payload": payload, "idempotency_key": "cli-command-1"}
        )
    )
    token.write_text("synthetic-token")
    files = ("--request-file", str(request), "--token-file", str(token))

    async def run(*arguments):  # type: ignore[no-untyped-def]
        return await asyncio.to_thread(run_cli, monkeypatch, capsys, compose, *arguments)

    code, output = await run("release-policy", *files, "--trace-id", "trace-cli")
    receipt = json.loads(output.out)
    assert (code, receipt["status"], receipt["trace_id"]) == (0, "RECORDED", "trace-cli")
    assert json.loads((await run("release-policy", *files))[1].out)["status"] == "REPLAYED"
    # The file's operation must be the command; the token never reaches the output.
    code, output = await run("activate-policy", *files)
    assert (code, json.loads(output.out)["code"]) == (1, "invalid_request")
    token.write_text("wrong-token")
    code, output = await run("release-policy", *files)
    assert (code, json.loads(output.out)["code"]) == (1, "unauthenticated")
    assert "wrong-token" not in output.out + output.err
    assert (await run("release-policy"))[0] == 2
    for trace_id in ("x" * 129, "two words", "line\nbreak"):
        assert (await run("release-policy", *files, "--trace-id", trace_id))[0] == 2
    request.write_text("not json")
    assert json.loads((await run("release-policy", *files))[1].out)["code"] == "invalid_request"


async def test_the_runtime_has_no_default_credential(monkeypatch, tmp_path):
    from brain_persistence.operator_runtime import compose

    token = tmp_path / "token"
    token.write_text("synthetic")
    token.chmod(0o600)
    monkeypatch.delenv("BRAIN_OPERATOR_DATABASE_URL", raising=False)
    with pytest.raises(OperatorRefused, match="configuration_missing"):
        async with compose(token):
            pass


async def test_a_token_file_others_can_read_is_refused(commits, monkeypatch, tmp_path):
    from brain_persistence.operator_runtime import compose

    token = tmp_path / "token"
    token.write_text("synthetic")
    token.chmod(0o644)
    monkeypatch.setenv("BRAIN_OPERATOR_DATABASE_URL", login(commits.url, "brain_operator"))
    monkeypatch.setenv(
        "BRAIN_OPERATOR_ISSUER_DATABASE_URL", login(commits.url, "brain_operator_issuer")
    )
    profile = PRODUCT / "config/authx-identity-profile.yaml"
    monkeypatch.setenv("BRAIN_IDENTITY_PROFILE_PATH", str(profile))
    monkeypatch.setenv("BRAIN_OIDC_ISSUER", load_identity_profile(profile).issuers[0].issuer)
    with pytest.raises(OperatorRefused, match="unauthenticated"):
        async with compose(token):
            pass
