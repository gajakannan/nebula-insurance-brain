from __future__ import annotations

import os
from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from brain_persistence.session import make_engine, make_session_factory, session_scope
from brain_testing import fixtures
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def _database_url() -> str:
    """The administrator of the disposable test database; the app has its own logins."""
    url = os.environ.get("BRAIN_TEST_POSTGRES_URL", "postgresql://brain:brain@localhost:5432/brain")
    return "postgresql+asyncpg://" + url.split("://", 1)[1]


def _display_url() -> str:
    # F0013 SEC-R6: messages name the database without its password.
    return make_url(_database_url()).render_as_string(hide_password=True)


@pytest.fixture
async def pg_session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Skips the test (not a failure) when the compose Postgres isn't reachable —
    same "skip, don't fail" convention as F0001-S0003's live vLLM proof, since
    these tables (`canonical_fact_version`'s `tstzrange` + gist exclusion
    constraint) only exist against real Postgres, never sqlite. Function-scoped:
    pytest-asyncio gives each test its own event loop, and an asyncpg engine
    can't be reused across loops."""
    engine = make_engine(_database_url())
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - any connection failure means "skip"
        # F0013 RM-06: CI sets BRAIN_REQUIRE_POSTGRES=1 so a required PostgreSQL
        # proof step fails instead of passing with every test skipped.
        if os.environ.get("BRAIN_REQUIRE_POSTGRES") == "1":
            pytest.fail(f"Postgres required but not reachable at {_display_url()}: {exc}")
        pytest.skip(f"Postgres not reachable at {_display_url()}: {exc}")
    yield make_session_factory(engine)
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _clean_fact_tables(
    pg_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[None]:
    yield
    async with pg_session_factory() as session:
        # F0008 (ADR-0078 D5): the version and change tables refuse TRUNCATE.
        # Test cleanup alone bypasses that as a superuser; app roles cannot.
        await session.execute(text("SET LOCAL session_replication_role = replica"))
        await session.execute(
            text(
                "TRUNCATE TABLE outbox_event, canonical_fact_change, canonical_fact_version, "
                "canonical_commit, resource_access, fact_slot CASCADE"
            )
        )
        await session.commit()


@pytest.fixture
def tenant_id() -> UUID:
    return uuid4()


@pytest.fixture
def knowledge_base_id() -> UUID:
    return uuid4()


@pytest.fixture
def owner(tenant_id: UUID, knowledge_base_id: UUID) -> tuple[UUID, UUID]:
    """The scope `CanonicalCommitService` is told was authorized (F0002: the facade
    authorizes; these tests prove the temporal algorithm on real PostgreSQL)."""
    return (tenant_id, knowledge_base_id)


@pytest.fixture
async def slot_id(
    pg_session_factory: async_sessionmaker[AsyncSession],
    tenant_id: UUID,
    knowledge_base_id: UUID,
) -> UUID:
    async with session_scope(pg_session_factory) as session:
        return await session.run_sync(
            lambda s: fixtures.seed_fact_slot(s, tenant_id, knowledge_base_id)
        )
