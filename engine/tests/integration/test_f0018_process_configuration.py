"""F0018-S0009: each process starts only with its own complete configuration."""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from brain_domain.commits import OperatorRefused
from brain_domain.principal import Principal
from brain_ontology.runtime import run_command
from brain_persistence import operator_runtime
from brain_persistence.runtime_scope import RuntimeScopeError
from brain_security.verification import OidcJwksVerifier, VerifiedCredential
from brain_testing import runtime_roles
from engine.tests.fixtures.commits import harness as h
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from brain_api import deps
from brain_api.config import SettingsError
from brain_worker import outbox_projector
from brain_worker.identity import WorkerIdentity, WorkerIdentityError

PRODUCT = Path(__file__).resolve().parents[3]
ISSUER = "http://localhost:9010/application/o/brain/"


@pytest.fixture
def environment(tmp_path: Path) -> dict[str, str]:
    credential = tmp_path / "worker.json"
    credential.write_text(json.dumps({"client_id": "brain", "client_secret": "synthetic"}))
    credential.chmod(0o600)
    return {
        "BRAIN_IDENTITY_PROFILE_PATH": str(PRODUCT / "config/authx-identity-profile.yaml"),
        "BRAIN_OIDC_ISSUER": ISSUER,
        "BRAIN_WORKER_CREDENTIAL_FILE": str(credential),
        "BRAIN_WORKER_PRINCIPAL_ID": str(uuid4()),
    }


def test_a_complete_worker_configuration_loads(environment: dict[str, str]) -> None:
    WorkerIdentity.from_environment(environment)


def test_every_worker_setting_is_required(environment: dict[str, str]) -> None:
    for name in environment:
        partial = {k: v for k, v in environment.items() if k != name}
        with pytest.raises(WorkerIdentityError, match=f"{name} is required"):
            WorkerIdentity.from_environment(partial)


def test_a_wrong_worker_setting_is_a_fixed_code(environment: dict[str, str]) -> None:
    credential = Path(environment["BRAIN_WORKER_CREDENTIAL_FILE"])
    for change, reason in (
        ({"BRAIN_OIDC_ISSUER": "http://elsewhere/"}, "not declared in the identity profile"),
        ({"BRAIN_WORKER_PRINCIPAL_ID": "alice"}, "not a UUID"),
        ({"BRAIN_WORKER_CREDENTIAL_FILE": "/absent"}, "credential_file_invalid"),
    ):
        with pytest.raises(WorkerIdentityError, match=reason):
            WorkerIdentity.from_environment({**environment, **change})
    credential.chmod(0o644)
    with pytest.raises(WorkerIdentityError, match="credential_file_permissions") as refused:
        WorkerIdentity.from_environment(environment)
    assert "synthetic" not in str(refused.value)


@pytest.mark.parametrize(
    ("script", "name"),
    [
        ("scripts/dev/seed_restore_drill_fixture.py", "BRAIN_MIGRATION_DATABASE_URL"),
        ("scripts/dev/enable_local_logins.py", "BRAIN_MIGRATION_ADMIN_URL"),
    ],
)
def test_an_offline_script_has_no_default_database(script: str, name: str) -> None:
    refused = subprocess.run(  # noqa: S603
        [sys.executable, str(PRODUCT / script)],
        env={"PATH": "/usr/bin:/bin", "BRAIN_DATABASE_URL": "postgresql://brain_app@localhost/x"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert refused.returncode != 0 and name in refused.stderr, refused.stderr


def test_local_passwords_are_never_set_on_another_host() -> None:
    refused = subprocess.run(  # noqa: S603
        [sys.executable, str(PRODUCT / "scripts/dev/enable_local_logins.py")],
        env={
            "BRAIN_MIGRATION_ADMIN_URL": "postgresql://brain:secret@db.example/brain",
            "BRAIN_LOCAL_LOGIN_PASSWORD": "synthetic",
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert refused.returncode != 0 and "local database only" in refused.stderr
    assert "secret" not in refused.stderr


# --- the processes themselves, with their real logins ----------------------------------------

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits


def logins(monkeypatch, w, prefix: str, role: str) -> None:  # type: ignore[no-untyped-def]
    runtime_roles.enable(w.url)
    monkeypatch.setenv(f"{prefix}_DATABASE_URL", runtime_roles.login(w.url, role))
    monkeypatch.setenv(
        f"{prefix}_ISSUER_DATABASE_URL", runtime_roles.login(w.url, f"{role}_issuer")
    )


def signed_in(monkeypatch, principal) -> None:  # type: ignore[no-untyped-def]
    """Only the signature check is synthetic; it is proved in the security suites."""

    async def verify(_self, _token):  # type: ignore[no-untyped-def]
        now = datetime.now(UTC)
        return VerifiedCredential(
            issuer=principal.issuer,
            subject=principal.subject,
            audience="brain-api",
            expires_at=now + timedelta(minutes=5),
            not_before=now,
            key_id="synthetic",
        )

    monkeypatch.setattr(OidcJwksVerifier, "verify", verify)
    monkeypatch.setenv(
        "BRAIN_IDENTITY_PROFILE_PATH", str(PRODUCT / "config/authx-identity-profile.yaml")
    )
    monkeypatch.setenv("BRAIN_OIDC_ISSUER", ISSUER)


async def test_the_ontology_command_line_runs_as_its_own_login(commits, monkeypatch, tmp_path):
    w = commits
    token = tmp_path / "token"
    token.write_text("synthetic")
    arguments = argparse.Namespace(
        command="history", tenant=w.a.tenant_id, kb=w.a.knowledge_base_id, token_file=token
    )
    seen: list[dict[str, object]] = []
    for name in ("BRAIN_ONTOLOGY_DATABASE_URL", "BRAIN_ONTOLOGY_ISSUER_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    assert await run_command(arguments, seen.append) == 1
    assert seen.pop()["reason"] == "CONFIGURATION"
    logins(monkeypatch, w, "BRAIN_ONTOLOGY", "brain_ontology")
    signed_in(monkeypatch, w.service)
    # Registered, but not bound to this command line's issuer login.
    assert await run_command(arguments, seen.append) == 1
    assert seen.pop()["reason"] == "UNAUTHENTICATED"
    runtime_roles.bind(w.url, "brain_ontology_issuer", w.service.id)
    assert await run_command(arguments, seen.append) in (0, 1)
    assert seen.pop().get("reason") in (None, "DENIED")  # reached authorization


async def test_the_operator_command_line_runs_as_its_own_login(commits, monkeypatch, tmp_path):
    w = commits
    token = tmp_path / "token"
    token.write_text("synthetic")
    token.chmod(0o600)
    for name in ("BRAIN_OPERATOR_DATABASE_URL", "BRAIN_OPERATOR_ISSUER_DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(OperatorRefused, match="configuration_missing"):
        async with operator_runtime.compose(token):
            pass
    operator = await w.governance.operator(w.a.scope)
    logins(monkeypatch, w, "BRAIN_OPERATOR", "brain_operator")
    signed_in(monkeypatch, operator)
    document = await w.document(await w.source())
    request = {
        "operation": "attest-source",
        "idempotency_key": "composed",
        "payload": {
            "tenant_id": str(w.a.tenant_id),
            "knowledge_base_id": str(w.a.knowledge_base_id),
            "contract": "source-attestation/v1",
            "attestation_id": str(uuid4()),
            "document_version_id": str(document),
            "source_family": "AUTHENTICATED_ISSUED_PACKAGE",
            "context_key": "synthetic-issued-package",
            "approval_ref": "SYNTHETIC-APPROVAL",
        },
    }
    async with operator_runtime.compose(token) as (runner, principal):
        assert principal.id == operator.id
        await runner.run(principal, request, trace_id="composed")
    assert w.scalar("SELECT count(*) FROM source_attestation") == 1
    # The API's login in place of the operator's is refused before any work.
    monkeypatch.setenv("BRAIN_OPERATOR_DATABASE_URL", runtime_roles.login(w.url, "brain_app"))
    with pytest.raises(OperatorRefused, match="configuration_invalid"):
        async with operator_runtime.compose(token):
            pass
    logins(monkeypatch, w, "BRAIN_OPERATOR", "brain_operator")
    unknown = Principal(uuid4(), operator.kind, ISSUER, "nobody", operator.status)
    signed_in(monkeypatch, unknown)
    with pytest.raises(OperatorRefused, match="unauthenticated"):
        async with operator_runtime.compose(token):
            pass
    assert w.scalar("SELECT count(*) FROM principal WHERE subject = 'nobody'") == 0


async def test_the_api_verifies_both_logins_before_it_serves(commits, monkeypatch):
    w = commits
    runtime_roles.enable(w.url)
    data, issuer = (runtime_roles.login(w.url, r) for r in ("brain_app", "brain_app_issuer"))

    def configured(**urls):  # type: ignore[no-untyped-def]
        deps.runtime.cache_clear()
        monkeypatch.setattr(deps, "settings", dataclasses.replace(deps.settings, **urls))

    try:
        configured(database_url=None, issuer_database_url=issuer)
        with pytest.raises(SettingsError, match="are required"):
            async with deps.verify_startup(None):
                pass
        configured(database_url=issuer, issuer_database_url=data)
        with pytest.raises(RuntimeScopeError):
            async with deps.verify_startup(None):
                pass
        configured(database_url=data, issuer_database_url=issuer)
        async with deps.verify_startup(None):
            async for session in deps.get_db_session():
                with pytest.raises(DBAPIError, match="brain_scope_missing"):
                    await session.execute(text("SELECT * FROM fact_slot"))
        w.execute("ALTER TABLE fact_slot NO FORCE ROW LEVEL SECURITY")
        configured(database_url=data, issuer_database_url=issuer)
        with pytest.raises(RuntimeScopeError):
            async with deps.verify_startup(None):
                pass
    finally:
        deps.runtime.cache_clear()


async def test_the_outbox_process_delivers_and_survives_a_failed_pass(commits, monkeypatch, caplog):
    w = commits
    logins(monkeypatch, w, "BRAIN_WORKER", "brain_worker")
    runtime_roles.bind(w.url, "brain_worker_issuer", w.service.id)
    await w.attest(await w.source())
    failures = [WorkerIdentityError("issuer_unavailable")]

    class Identity(runtime_roles.SyntheticIdentity):
        calls = 0

        def resolve(self, issuer):  # type: ignore[no-untyped-def]
            Identity.calls += 1
            if Identity.calls == 2:  # the first pass; the call before it is the start-up check
                raise failures[0]
            return super().resolve(issuer)

    identity = Identity(w.service)
    monkeypatch.setattr(WorkerIdentity, "from_environment", lambda: identity)
    process = asyncio.create_task(outbox_projector.serve())
    try:
        for _ in range(100):
            await asyncio.sleep(0.1)
            if w.scalar("SELECT count(*) FROM projection_receipt") == 1 or process.done():
                break
    finally:
        process.cancel()
    with pytest.raises(asyncio.CancelledError):
        await process
    assert w.scalar("SELECT count(*) FROM projection_receipt") == 1
    assert [r.message for r in caplog.records if "outbox" in r.name] == ["outbox_pass_failed"]
    monkeypatch.delenv("BRAIN_WORKER_DATABASE_URL")
    with pytest.raises(WorkerIdentityError, match="BRAIN_WORKER_DATABASE_URL is required"):
        await outbox_projector.serve()
