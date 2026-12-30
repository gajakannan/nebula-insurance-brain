"""F0007 PostgreSQL harness: an owned database per test, migrated to head.

Never touches the shared development database. Requires
`BRAIN_MIGRATION_ADMIN_URL` (skips without it, like the F0006 suites).
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx2 as httpx
import psycopg
import pytest
from alembic import command
from brain_commits.derivations import DELIVERED_RULES
from brain_domain.authx import ResourceKey, ResourceType
from brain_domain.facts import CommitProposal
from brain_domain.principal import Principal, PrincipalKind
from brain_factslots.answers import FactAnswerPolicy, FactAnswerReader
from brain_factslots.names import NameFactReader
from brain_factslots.resolution import FactSlotResolver
from brain_factslots.service import AuthorizedFactSlots
from brain_persistence.authx import SqlAlchemyAuthorityStore
from brain_persistence.fact_slots import SqlAlchemyFactSlotStore
from brain_persistence.runtime_scope import AsyncRuntime
from brain_security.casbin_adapter import CasbinAuthorizationAdapter
from brain_security.execution import AuthorizationExecution
from brain_temporal.commit import CanonicalCommitService
from brain_testing import fixtures, runtime_roles
from brain_testing.commits import (
    FACT_COMMITS,
    CommitGovernance,
    UnverifiedCommitRepository,
    acceptance,
)
from brain_testing.factslots import seed_subject, slot_key, test_registry
from engine.tests.fixtures.assertions import harness as f0006
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session

from brain_api.app import create_app
from brain_api.deps import (
    current_principal,
    get_db_session,
    get_derivation_rules,
    get_predicate_registry,
)

PRODUCT = Path(__file__).resolve().parents[4]
POLICIES = PRODUCT / "planning-mds/security/policies"
FIXTURES = Path(__file__).resolve().parent

_clean_fact_tables = f0006._clean_fact_tables
database = f0006.database


def configuration():  # type: ignore[no-untyped-def]
    """The Alembic configuration. Every migration step first removes the shim below."""
    _shim("DROP FUNCTION IF EXISTS brain_tombstoned(text, uuid)")
    return f0006.configuration()


def stand_in_tombstones() -> None:
    """Authorization reads tombstones since F0018. On an older schema, where no tombstone
    can exist, these tests stand in a function that finds none."""
    _shim(
        "CREATE OR REPLACE FUNCTION brain_tombstoned(text, uuid) RETURNS boolean "
        "LANGUAGE sql AS 'SELECT false'"
    )


def _shim(statement: str) -> None:
    url = os.environ["BRAIN_MIGRATION_DATABASE_URL"].replace("+asyncpg", "").replace("+psycopg", "")
    with psycopg.connect(url) as connection:
        if connection.execute("SELECT to_regclass('source_tombstone') IS NULL").fetchone()[0]:
            connection.execute(statement)


@dataclass
class Owner:
    tenant_id: UUID
    knowledge_base_id: UUID
    artifact_id: UUID

    @property
    def scope(self) -> tuple[UUID, UUID]:
        return (self.tenant_id, self.knowledge_base_id)


class FactSlotWorld:
    """Tenant T with KB A and KB B; entity E associated with both."""

    def __init__(self, url: str) -> None:
        self.url = url
        stand_in_tombstones()
        self.sync_engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://"))
        self.engine = create_async_engine(url.replace("postgresql://", "postgresql+asyncpg://"))
        self.policy = CasbinAuthorizationAdapter(POLICIES / "model.conf", POLICIES / "policy.csv")
        self.registry = test_registry()
        self._runtimes: dict[str, AsyncRuntime] = {}
        self.governance = CommitGovernance(self.engine, lambda: self.unit_of_work("brain_operator"))
        self._artifacts: dict[UUID, tuple[UUID, Owner]] = {}
        tenant = uuid4()
        with Session(self.sync_engine) as session, session.begin():
            fixtures.activate_policy(session, POLICIES / "model.conf", POLICIES / "policy.csv")
            kb_a, kb_b = uuid4(), uuid4()
            fixtures.seed_scope(session, tenant, kb_a)
            fixtures.seed_scope(session, tenant, kb_b)
            self.a = Owner(tenant, kb_a, fixtures.seed_content_artifact(session, tenant, kb_a))
            self.b = Owner(tenant, kb_b, fixtures.seed_content_artifact(session, tenant, kb_b))
            self.subject = seed_subject(session, tenant, [kb_a, kb_b])
            self.service = self._principal(session, "service", PrincipalKind.SERVICE, [self.a])
            self.service_b = self._principal(session, "service-b", PrincipalKind.SERVICE, [self.b])
            self.reader_b = self._principal(
                session, "reader-b", PrincipalKind.USER, [self.b], roles=("TenantMember",)
            )

    def runtime(self, role: str) -> AsyncRuntime:
        if role not in self._runtimes:
            self._runtimes[role] = runtime_roles.runtime(self.url, role)
        return self._runtimes[role]

    def unit_of_work(self, role: str = "brain_app") -> AsyncSession:
        """A session as production opens it: the role's own login, with no scope yet. A
        database before 0022 has no such login, so its tests use the administrator."""
        if runtime_roles.isolated(self.url):
            return self.runtime(role).session()
        return AsyncSession(self.engine, expire_on_commit=False)

    def _principal(
        self,
        session: Session,
        name: str,
        kind: PrincipalKind,
        owners: list[Owner],
        roles: tuple[str, ...] = ("ServicePrincipal", "TenantMember"),
    ) -> Principal:
        principal = fixtures.seed_principal(
            session, issuer="urn:f0007:test", subject=f"{name}-{uuid4()}", kind=kind
        )
        for owner in owners:
            for role in roles:
                fixtures.seed_grant(session, principal.id, *owner.scope, role)
        return principal

    def entity(self, *owners: Owner) -> UUID:
        with Session(self.sync_engine) as session, session.begin():
            return seed_subject(session, self.a.tenant_id, [o.knowledge_base_id for o in owners])

    def artifact(self, owner: Owner, **restrictions: object) -> UUID:
        with Session(self.sync_engine) as session, session.begin():
            return fixtures.seed_content_artifact(
                session, owner.tenant_id, owner.knowledge_base_id, **restrictions
            )

    def evidence(
        self,
        date: tuple[str, str] | None = None,
        *,
        owner: Owner | None = None,
        **restrictions: object,
    ) -> UUID:
        """A legacy assertion evidence row on its own document. `date` is
        `(value, precision)` and becomes the document's current selection."""
        owner = owner or self.a
        artifact = self.artifact(owner, **restrictions)
        evidence_id, assertion_id = uuid4(), uuid4()
        with psycopg.connect(self.url) as connection:
            connection.execute(
                "INSERT INTO assertion (id, origin, version, subject_type, slot_type, value, "
                "interpretation_basis, tenant_id, knowledge_base_id, semantic_contract_version) "
                "VALUES (%s, 'MACHINE_EXTRACTION', 1, 'Policy', 'each_occurrence_limit', "
                "'{}'::jsonb, 'EXPLICIT', %s, %s, 1)",
                (assertion_id, owner.tenant_id, owner.knowledge_base_id),
            )
            connection.execute(
                "INSERT INTO assertion_evidence (id, assertion_id, artifact_id, precision, "
                "tenant_id, knowledge_base_id) VALUES (%s, %s, %s, 'block', %s, %s)",
                (evidence_id, assertion_id, artifact, owner.tenant_id, owner.knowledge_base_id),
            )
        self._artifacts[evidence_id] = (artifact, owner)
        if date is not None:
            self.select_date(evidence_id, date)  # type: ignore[attr-defined]
        return evidence_id

    def artifact_of(self, evidence_id: UUID) -> UUID:
        return self._artifacts[evidence_id][0]

    def key(self, owner: Owner, predicate, subject: UUID | None = None, **kwargs):  # type: ignore[no-untyped-def]
        return slot_key(owner.knowledge_base_id, subject or self.subject, predicate, **kwargs)

    @asynccontextmanager
    async def slots(self, *, fingerprint=None, registry=None):  # type: ignore[no-untyped-def]
        stand_in_tombstones()
        async with AsyncSession(self.engine, expire_on_commit=False) as session:
            store = SqlAlchemyFactSlotStore(session)
            kwargs = {"fingerprint": fingerprint} if fingerprint else {}
            resolver = FactSlotResolver(registry or self.registry, store, **kwargs)
            execution = AuthorizationExecution(
                SqlAlchemyAuthorityStore(session), self.policy, self.policy.release
            )
            yield AuthorizedFactSlots(
                execution, resolver, NameFactReader(store), FactAnswerReader(store)
            )

    async def resolve(  # type: ignore[no-untyped-def]
        self, key, *, principal=None, sources=None, owner=None, fingerprint=None, registry=None
    ):
        owner = owner or self.a
        async with self.slots(fingerprint=fingerprint, registry=registry) as service:
            return await service.resolve(
                principal or self.service,
                key,
                source_artifact_ids=sources or [owner.artifact_id],
                trace_id="f0007-test",
            )

    derivation_rules = DELIVERED_RULES  # a test of a derivation registers its own

    def client(self, principal: Principal):  # type: ignore[no-untyped-def]
        app = create_app()

        async def session_override():  # type: ignore[no-untyped-def]
            async with self.unit_of_work() as session:
                yield session

        app.dependency_overrides[get_db_session] = session_override
        app.dependency_overrides[current_principal] = lambda: principal
        app.dependency_overrides[get_predicate_registry] = lambda: self.registry
        app.dependency_overrides[get_derivation_rules] = lambda: self.derivation_rules
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    async def commit(self, slot_id: UUID, value: dict, *, principal=None, valid_from=None):  # type: ignore[no-untyped-def]
        now = datetime.now(UTC)
        start = valid_from or now - timedelta(days=1)
        time_shape: dict[str, object] = {"valid_from": start.isoformat(), "valid_to": None}
        if self.scalar("SELECT identity_version FROM fact_slot WHERE id = %s", slot_id) == 1:
            # F0008 S0007 AC3: identity-v1 slots take the fact-temporal/v1 block. The
            # start keeps this helper's meaning, truncated to a UTC day.
            day = start.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
            time_shape = {
                "temporal": {
                    "contract": "fact-temporal/v1",
                    "valid_from": {"instant": day.isoformat(), "granularity": "DAY", "zone": "UTC"},
                    "valid_from_basis": "TEMPLATE_FIELD",
                    "valid_to_state": "OPEN",
                }
            }
        body = {
            "value": value,
            **time_shape,
            "change_reason": None,
            "evidence_refs": [],
            "review_decision_id": None,
            "source_received_at": now.isoformat(),
            "artifact_created_at": now.isoformat(),
            "assertion_created_at": now.isoformat(),
            "expected_current_version_id": None,
            "idempotency_key": f"f0007-{uuid4()}",
        }
        return await self.post(slot_id, body, principal=principal)

    async def post(self, slot_id: UUID, body: dict[str, Any], *, principal=None, client=None):  # type: ignore[no-untyped-def]
        """Post under full governance (F0018). A body that states `basis` is sent as is.
        Before 0021 no governed commit can exist, so the low-level service seeds the rows."""
        actor = principal or self.service
        if not self.scalar("SELECT to_regclass('commit_attempt') IS NOT NULL"):
            return await self.seed_commit(slot_id, body)
        if "basis" not in body:
            body = await self.governance.govern(actor, slot_id, body)
        async with client or self.client(actor) as http:
            return await http.post(f"/facts/{slot_id}/commits", json=body)

    async def prepared(self, slot_id: UUID, body: dict[str, Any], *, principal=None) -> dict:  # type: ignore[no-untyped-def]
        """The body with its governance in place, so that a test can count rows before it
        posts and see only what the post itself wrote."""
        return await self.governance.govern(principal or self.service, slot_id, body)

    async def seed_commit(self, slot_id: UUID, body: dict[str, Any]) -> httpx.Response:
        """A commit as it was written before F0018: no policy, attempt or tightened slot."""

        def instant(raw: str | None) -> datetime | None:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None

        scope = self.rows(
            "SELECT tenant_id, knowledge_base_id FROM fact_slot WHERE id = %s", slot_id
        )[0]
        proposal = CommitProposal(
            slot_id=slot_id,
            value=body["value"],
            valid_from=instant(body.get("valid_from")),
            valid_to=instant(body.get("valid_to")),
            change_reason=None,
            evidence_refs=tuple(UUID(r) for r in body["evidence_refs"]),
            review_decision_id=None,
            source_received_at=instant(body["source_received_at"]),
            artifact_created_at=instant(body["artifact_created_at"]),
            assertion_created_at=instant(body["assertion_created_at"]),
            expected_current_version_id=None,
            idempotency_key=body["idempotency_key"],
            temporal=body.get("temporal"),
        )
        async with AsyncSession(self.engine, expire_on_commit=False) as session, session.begin():
            result = await CanonicalCommitService(
                UnverifiedCommitRepository(session),
                answer_policy=FactAnswerPolicy(self.registry, SqlAlchemyFactSlotStore(session)),
            ).commit(proposal, **acceptance(slot_id, scope))
        return httpx.Response(
            201,
            json={
                "commit_id": str(result.commit_id),
                "fact_version_ids": [str(v) for v in result.fact_version_ids],
            },
        )

    async def get(self, slot_id: UUID, *, principal=None):  # type: ignore[no-untyped-def]
        async with self.client(principal or self.service) as client:
            return await client.get(f"/facts/{slot_id}")

    def scalar(self, sql: str, *params: object):  # type: ignore[no-untyped-def]
        with psycopg.connect(self.url) as connection:
            row = connection.execute(sql, params).fetchone()
            return row[0] if row else None

    def rows(self, sql: str, *params: object) -> list[tuple]:
        with psycopg.connect(self.url) as connection:
            return list(connection.execute(sql, params).fetchall())

    def counts(self) -> dict[str, int]:
        counts = {
            t: self.scalar(f"SELECT count(*) FROM {t}")
            for t in ("fact_slot", "fact_slot_qualifier", "canonical_fact_version")
        }
        return {**counts, "canonical_commit": self.fact_commits()}

    def fact_commits(self) -> int:
        """Registry rows of fact commits; operator commands register theirs too (F0018)."""
        if not self.scalar("SELECT to_regclass('operator_command') IS NOT NULL"):
            return self.scalar("SELECT count(*) FROM canonical_commit")
        return self.scalar(f"SELECT count(*) FROM {FACT_COMMITS}")

    def access(self, slot_id: UUID) -> tuple:
        return self.rows(
            "SELECT classifications, source_acl_ids, dependency_keys FROM resource_access "
            "WHERE resource_type = 'fact_slot' AND resource_id = %s",
            slot_id,
        )[0]

    async def close(self) -> None:
        for pools in self._runtimes.values():
            await pools.dispose()
        await self.engine.dispose()
        self.sync_engine.dispose()


def artifact_key(artifact_id: UUID) -> ResourceKey:
    return ResourceKey(ResourceType.CONTENT_ARTIFACT, artifact_id)


@pytest.fixture
async def slot_world(database):  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "head")
    world = FactSlotWorld(database)
    try:
        yield world
    finally:
        await world.close()
