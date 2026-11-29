"""F0021-S0008 persistence: read-first counting, one crossing event, no writes while throttled."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from alembic import command
from brain_persistence.credential_throttle import CredentialThrottle, window_start
from engine.tests.fixtures.assertions.harness import _clean_fact_tables, configuration, database
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

__all__ = ["_clean_fact_tables", "database"]

T0 = datetime(2026, 11, 28, 12, 0, 5, tzinfo=UTC)


@pytest.fixture
async def throttle(database):  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "head")
    engine = create_async_engine(database.replace("postgresql://", "postgresql+asyncpg://"))
    yield CredentialThrottle(async_sessionmaker(engine, expire_on_commit=False)), database
    await engine.dispose()


def rows(url: str) -> list[tuple]:
    with psycopg.connect(url) as c:
        return c.execute(
            "SELECT client_key, rejected_count FROM credential_rejection_window"
        ).fetchall()


def test_window_alignment() -> None:
    assert window_start(T0, 60) == datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    assert window_start(T0, 30) == datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    assert window_start(T0 + timedelta(seconds=40), 30) == datetime(
        2026, 11, 28, 12, 0, 30, tzinfo=UTC
    )


def test_bad_settings_refused() -> None:
    for limit, window in ((0, 60), (20, 7), (20, 0)):
        with pytest.raises(ValueError):
            CredentialThrottle(None, limit=limit, window_seconds=window)  # type: ignore[arg-type]


async def test_first_twenty_are_normal_then_one_crossing_then_silent(throttle) -> None:  # type: ignore[no-untyped-def]
    store, url = throttle
    kinds = [(await store.record_rejection("c1", now=T0)).verdict for _ in range(25)]
    assert kinds[:20] == ["rejected"] * 20
    assert kinds[20] == "limit_crossed"
    assert kinds[21:] == ["throttled"] * 4
    # The counter stops at limit + 1: throttled requests wrote nothing (BUILD-02).
    assert rows(url) == [("c1", 21)]
    assert await store.is_throttled("c1", now=T0)
    assert not await store.is_throttled("c2", now=T0)
    assert not await store.is_throttled("c1", now=T0 + timedelta(seconds=60))  # next window


async def test_no_row_writes_while_throttled(throttle) -> None:  # type: ignore[no-untyped-def]
    store, url = throttle
    for _ in range(21):
        await store.record_rejection("c1", now=T0)
    with psycopg.connect(url) as c:
        before = c.execute(
            "SELECT xmin::text FROM credential_rejection_window WHERE client_key='c1'"
        ).fetchone()
    for _ in range(100):
        assert (await store.record_rejection("c1", now=T0)).verdict == "throttled"
    with psycopg.connect(url) as c:
        after = c.execute(
            "SELECT xmin::text FROM credential_rejection_window WHERE client_key='c1'"
        ).fetchone()
    assert before == after


async def test_concurrent_rejections_cross_the_limit_once(throttle) -> None:  # type: ignore[no-untyped-def]
    store, url = throttle
    decisions = await asyncio.gather(*[store.record_rejection("c1", now=T0) for _ in range(200)])
    assert [d.verdict for d in decisions].count("limit_crossed") == 1
    assert [d.verdict for d in decisions].count("rejected") == 20
    count = rows(url)[0][1]
    assert 21 <= count <= 200  # overshoot only by requests already in flight


async def test_retry_after_and_pruning(throttle) -> None:  # type: ignore[no-untyped-def]
    store, url = throttle
    decision = await store.record_rejection("c1", now=T0)
    assert decision.retry_after_seconds == 55
    await store.record_rejection("old", now=T0 - timedelta(hours=2))
    await store.record_rejection(
        "new", now=T0 + timedelta(minutes=1)
    )  # first in its window: prunes
    assert {r[0] for r in rows(url)} == {"c1", "new"}
