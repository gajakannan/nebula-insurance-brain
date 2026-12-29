"""F0018 PostgreSQL harness: governed commits with every control in the test's hands.

One database is migrated to head per session and cloned per test. Nothing here writes a
governance row directly: operators act through `CommitGovernance.command` and committers
through the HTTP route.
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from alembic import command
from brain_domain.principal import Principal, PrincipalKind
from brain_testing import fixtures, runtime_roles
from engine.tests.fixtures.assertions import harness as f0006
from engine.tests.fixtures.temporal.harness import TemporalWorld, bound, money
from psycopg import sql
from sqlalchemy import event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

_clean_fact_tables = f0006._clean_fact_tables  # each database is dropped instead

BUSINESS = (
    "canonical_fact_version",
    "canonical_fact_change",
    "canonical_commit",
    "outbox_event",
    "commit_source_basis",
    "derivation_record",
    "derivation_input",
    "lifecycle_record",
)
"""Rows only a successful commit writes."""
RECORDS = (
    "commit_attempt",
    "commit_attempt_event",
    "commit_review_referral",
    "commit_referral_event",
    "review_item",
)
GUARD_WRITES = tuple(
    f"select * from brain_guard.{name}"
    for name in (
        "append_decision",
        "append_event",
        "register_resource_access",
        "revoke_membership",
        "tighten_slot",
    )
)
REFUSED = {"commit_attempt": 1, "commit_attempt_event": 1}
REFERRED = {**REFUSED, "commit_review_referral": 1, "commit_referral_event": 1, "review_item": 1}
START = "2026-01-01T06:00:00Z"


def _admin() -> str:
    admin = os.environ.get("BRAIN_MIGRATION_ADMIN_URL")
    if not admin:
        if os.environ.get("BRAIN_REQUIRE_POSTGRES") == "1":
            pytest.fail("BRAIN_REQUIRE_POSTGRES=1 but BRAIN_MIGRATION_ADMIN_URL is unset")
        pytest.skip("Set BRAIN_MIGRATION_ADMIN_URL for owned F0018 PostgreSQL test databases")
    return admin.replace("postgresql+psycopg://", "postgresql://")


@contextmanager
def owned_database(template: str | None = None) -> Iterator[str]:
    admin, name = _admin(), "f0018_qe_" + secrets.token_hex(6)
    create = sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name))
    if template:
        create += sql.SQL(" TEMPLATE {}").format(sql.Identifier(template))
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(create)
    try:
        yield admin.rsplit("/", 1)[0] + "/" + name
    finally:
        with psycopg.connect(admin, autocommit=True) as connection:
            connection.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name))
            )


@pytest.fixture(scope="session")
def migrated() -> Iterator[str]:
    """The name of a database at head that no test writes to."""
    with owned_database() as url:
        with psycopg.connect(url, autocommit=True) as connection:
            connection.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
        with pytest.MonkeyPatch.context() as patch:
            patch.setenv(
                "BRAIN_MIGRATION_DATABASE_URL",
                url.replace("postgresql://", "postgresql+psycopg://"),
            )
            command.upgrade(f0006.configuration(), "head")
        name = url.rsplit("/", 1)[1]
        with psycopg.connect(_admin(), autocommit=True) as connection:
            # A template must have no session; the migration's pool still holds one.
            connection.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s", (name,)
            )
        yield name


@pytest.fixture
def governed_database(migrated: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    with owned_database(migrated) as url:
        monkeypatch.setenv(
            "BRAIN_MIGRATION_DATABASE_URL", url.replace("postgresql://", "postgresql+psycopg://")
        )
        yield url


@pytest.fixture
async def commits(governed_database: str):  # type: ignore[no-untyped-def]
    world = CommitWorld(governed_database)
    try:
        yield world
    finally:
        await world.close()


class CommitWorld(TemporalWorld):
    async def source(self, value: dict[str, Any] | None = None, **restrictions: Any) -> UUID:
        """Evidence on its own unattested document, optionally stating an answer."""
        evidence = await self.governance.evidence(self.a.scope, value, **restrictions)
        artifact = self.scalar("SELECT artifact_id FROM assertion_evidence WHERE id = %s", evidence)
        self._artifacts[evidence] = (artifact, self.a)
        return evidence

    async def document(self, evidence: UUID) -> UUID:
        (found,) = await self.governance.documents([evidence])
        return found

    async def attest(self, evidence: UUID, family: Any = None, **kwargs: Any) -> UUID:
        arguments = (family,) if family is not None else ()
        return await self.governance.attest(
            self.a.scope, await self.document(evidence), *arguments, **kwargs
        )

    async def based(self, slot: UUID, body: dict[str, Any], **changes: Any) -> dict[str, Any]:
        """`body` with the basis as it is now. Unlike `prepared` it creates no authority."""
        await self.governance.state_answers(slot, body)
        basis = await self.governance.basis(slot, body)
        return {**body, "basis": {**basis, **changes} if basis else None}

    async def submit(self, slot: UUID, body: dict[str, Any], *, principal=None):  # type: ignore[no-untyped-def]
        return await self.post(slot, await self.based(slot, body), principal=principal)

    async def accepted(self, slot: UUID, amount: str = "2000000", **kwargs: Any) -> dict[str, Any]:
        response = await self.commit_v1(
            slot, money(amount), start=kwargs.pop("start", bound(START)), **kwargs
        )
        assert response.status_code == 201, response.text
        return response.json()

    def person(self, *roles: str, kind: PrincipalKind = PrincipalKind.USER, **grant: Any):  # type: ignore[no-untyped-def]
        with Session(self.sync_engine) as session, session.begin():
            principal = fixtures.seed_principal(
                session, issuer="urn:f0018:test", subject=str(uuid4()), kind=kind
            )
            for role in roles:
                fixtures.seed_grant(session, principal.id, *self.a.scope, role, **grant)
        return principal

    def execute(self, statement: str, *params: object) -> None:
        with psycopg.connect(self.url) as connection:
            connection.execute(statement, params)

    def count(self, *tables: str) -> dict[str, int]:
        return {t: self.scalar(f"SELECT count(*) FROM {t}") for t in tables}

    def written(self, before: dict[str, int]) -> dict[str, int]:
        after = self.count(*before)
        return {t: after[t] - before[t] for t in before if after[t] != before[t]}

    def attempt(self) -> dict[str, Any]:
        """The latest attempt event with the audit row it was written beside."""
        return self.rows(
            "SELECT to_jsonb(e) || jsonb_build_object('audit', to_jsonb(a), 'key', "
            "c.idempotency_key, 'principal_id', c.principal_id) FROM commit_attempt_event e "
            "JOIN commit_attempt c ON c.id = e.attempt_id "
            "JOIN audit_event a ON a.id = e.audit_event_id ORDER BY e.sequence DESC LIMIT 1"
        )[0][0]

    @contextmanager
    def failing_write(self, position: int | None) -> Iterator[list[str]]:
        """Record every write of the block; the write at `position` raises once."""
        seen: list[str] = []
        prefixes = ("insert", "update", "delete", "select brain_tighten_slot", *GUARD_WRITES)

        def hook(_conn, _cursor, statement, parameters, *_rest):  # type: ignore[no-untyped-def]
            flat = " ".join(statement.split())
            if not flat.lower().startswith(prefixes):
                return
            seen.append(flat[:90])
            if position is not None and len(seen) - 1 == position:
                raise OperationalError(statement, parameters, Exception("injected"))

        engines = [self.engine.sync_engine]
        if runtime_roles.isolated(self.url):
            engines += [self.runtime(r).data.sync_engine for r in ("brain_app", "brain_operator")]
        for engine in engines:
            event.listen(engine, "before_cursor_execute", hook)
        try:
            yield seen
        finally:
            for engine in engines:
                event.remove(engine, "before_cursor_execute", hook)


def committer(world: CommitWorld) -> Principal:
    return world.person("ServicePrincipal", "TenantMember", kind=PrincipalKind.SERVICE)
