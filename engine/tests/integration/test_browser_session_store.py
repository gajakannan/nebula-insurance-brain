"""F0021 Step 1: the browser-session store on PostgreSQL (S0001, S0003, S0005 persistence)."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from alembic import command
from brain_domain.principal import PrincipalKind
from brain_persistence.browser_sessions import (
    ABSOLUTE_LIMIT,
    BrowserSessionStore,
    ConsumedAttempt,
    digest,
)
from brain_security.bff.token_crypto import KeyRing, TokenCipher, generate_key_ring_entry
from brain_testing import fixtures
from engine.tests.fixtures.assertions.harness import _clean_fact_tables, configuration, database
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

__all__ = ["_clean_fact_tables", "database"]

T0 = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)


class World:
    def __init__(self, url: str) -> None:
        self.url = url
        self.engine = create_async_engine(url.replace("postgresql://", "postgresql+asyncpg://"))
        self.cipher = TokenCipher(KeyRing.parse(generate_key_ring_entry("k1")))
        self.store = BrowserSessionStore(
            async_sessionmaker(self.engine, expire_on_commit=False), self.cipher
        )
        sync = create_engine(url.replace("postgresql://", "postgresql+psycopg://"))
        with Session(sync) as session, session.begin():
            self.alice = fixtures.seed_principal(
                session, issuer="https://idp/", subject="alice", kind=PrincipalKind.USER
            ).id
            self.bob = fixtures.seed_principal(
                session, issuer="https://idp/", subject="bob", kind=PrincipalKind.USER
            ).id
        sync.dispose()

    def sql(self, query: str, *params: object) -> list[tuple]:
        with psycopg.connect(self.url) as connection:
            return connection.execute(query, params).fetchall()

    async def sign_in(self, who: uuid.UUID, *, previous: str | None = None, now=T0):  # type: ignore[no-untyped-def]
        return await self.store.create_session(
            principal_id=who,
            issuer="https://idp/",
            subject="s",
            display_name="Alice",
            token_bundle=b'{"access_token":"a","refresh_token":"r"}',
            access_expires_at=now + timedelta(minutes=5),
            previous_cookie_value=previous,
            now=now,
        )

    async def events(self, session_id: uuid.UUID) -> list[str]:
        rows = self.sql(
            "SELECT event_type FROM session_event WHERE session_id = %s "
            "ORDER BY occurred_at, event_id",
            session_id,
        )
        return sorted(r[0] for r in rows)


@pytest.fixture
async def world(database):  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "head")
    instance = World(database)
    yield instance
    await instance.engine.dispose()


async def test_attempt_is_single_use_and_stores_no_clear_secret(world: World) -> None:
    started = await world.store.start_attempt(mode="redirect", return_to="/reviews/1", now=T0)
    stored = world.sql("SELECT * FROM browser_login_attempt")[0]
    flat = repr(stored)
    for secret in (started.state, started.binding, started.nonce, started.code_verifier):
        assert secret not in flat
    first = await world.store.consume_attempt(state=started.state, binding=started.binding, now=T0)
    assert isinstance(first, ConsumedAttempt)
    assert first.code_verifier == started.code_verifier
    assert first.nonce_digest == digest(started.nonce) and first.return_to == "/reviews/1"
    again = await world.store.consume_attempt(state=started.state, binding=started.binding, now=T0)
    assert again == "state_invalid"


async def test_expired_attempts_are_purged_in_bounded_batches(world: World) -> None:
    """`/auth/login` is open to anyone: its rows must not accumulate."""
    for _ in range(3):
        await world.store.start_attempt(mode="redirect", return_to="/", now=T0)
    assert world.sql("SELECT count(*) FROM browser_login_attempt") == [(3,)]
    later = T0 + timedelta(hours=2)  # past the 10 minute lifetime plus one hour retention
    await world.store.start_attempt(mode="redirect", return_to="/", now=later)
    assert world.sql("SELECT count(*) FROM browser_login_attempt") == [(1,)]
    await world.store.start_attempt(
        mode="redirect", return_to="/", now=later + timedelta(minutes=5)
    )
    assert world.sql("SELECT count(*) FROM browser_login_attempt") == [(2,)]  # recent ones stay


async def test_attempt_failures_spend_the_state(world: World) -> None:
    a = await world.store.start_attempt(mode="redirect", return_to="/", now=T0)
    assert (
        await world.store.consume_attempt(state=a.state, binding="wrong", now=T0)
        == "binding_mismatch"
    )
    assert (
        await world.store.consume_attempt(state=a.state, binding=a.binding, now=T0)
        == "state_invalid"
    )
    b = await world.store.start_attempt(mode="popup", return_to="/", reauth_ref="r" * 22, now=T0)
    late = T0 + timedelta(minutes=10)
    assert (
        await world.store.consume_attempt(state=b.state, binding=b.binding, now=late)
        == "state_invalid"
    )
    assert await world.store.consume_attempt(state=None, binding=None) == "state_invalid"
    assert await world.store.consume_attempt(state="unknown", binding="x") == "state_invalid"


async def test_concurrent_consume_has_one_winner(world: World) -> None:
    a = await world.store.start_attempt(mode="redirect", return_to="/", now=T0)
    results = await asyncio.gather(
        *[world.store.consume_attempt(state=a.state, binding=a.binding, now=T0) for _ in range(8)]
    )
    assert sum(isinstance(r, ConsumedAttempt) for r in results) == 1


async def test_session_holds_digest_and_ciphertext_only(world: World) -> None:
    created = await world.sign_in(world.alice)
    row = world.sql("SELECT cookie_digest, token_ciphertext, csrf_ciphertext FROM browser_session")[
        0
    ]
    assert bytes(row[0]) == digest(created.cookie_value)
    flat = repr(row)
    assert (
        created.cookie_value not in flat
        and created.csrf_token not in flat
        and "refresh_token" not in flat
    )
    record = await world.store.lookup(created.cookie_value, now=T0 + timedelta(seconds=1))
    assert record and record.is_live and record.principal_id == world.alice
    assert world.store.csrf_token(record) == created.csrf_token
    assert world.store.verify_csrf(record, created.csrf_token)
    assert not world.store.verify_csrf(record, created.csrf_token + "x")
    assert not world.store.verify_csrf(record, None)
    assert await world.store.lookup("not-a-cookie") is None
    assert await world.events(created.session_id) == ["session_created"]


@pytest.mark.parametrize(
    ("same_principal", "reason"), [(True, "replaced"), (False, "principal_changed")]
)
async def test_new_session_ends_the_old_one(
    world: World, same_principal: bool, reason: str
) -> None:
    first = await world.sign_in(world.alice)
    second = await world.sign_in(
        world.alice if same_principal else world.bob,
        previous=first.cookie_value,
        now=T0 + timedelta(minutes=1),
    )
    old = await world.store.lookup(first.cookie_value, now=T0 + timedelta(minutes=1))
    assert old and old.ended_at and old.end_reason == reason and old.token_ciphertext is None
    assert second.replaced_session_id == first.session_id
    expected = "session_replaced" if same_principal else "ended_principal_changed"
    assert expected in await world.events(first.session_id)
    assert (await world.store.lookup(second.cookie_value, now=T0 + timedelta(minutes=1))).is_live  # type: ignore[union-attr]


async def test_idle_and_absolute_limits_are_enforced_at_lookup(world: World) -> None:
    idle = await world.sign_in(world.alice)
    record = await world.store.lookup(idle.cookie_value, now=T0 + timedelta(minutes=30))
    assert record and record.end_reason == "idle_timeout"
    assert await world.events(idle.session_id) == ["ended_idle", "session_created"]
    # A second lookup keeps the stored reason and writes no second event.
    again = await world.store.lookup(idle.cookie_value, now=T0 + timedelta(hours=1))
    assert again and again.end_reason == "idle_timeout"
    assert await world.events(idle.session_id) == ["ended_idle", "session_created"]

    absolute = await world.sign_in(world.alice)
    # Activity every 29 minutes keeps it idle-live but never past the absolute limit.
    moment = T0
    while moment + timedelta(minutes=29) < T0 + ABSOLUTE_LIMIT:
        moment += timedelta(minutes=29)
        live = await world.store.lookup(absolute.cookie_value, now=moment)
        assert live and live.is_live
        await world.store.touch(absolute.session_id, now=moment)
    record = await world.store.lookup(absolute.cookie_value, now=T0 + ABSOLUTE_LIMIT)
    assert record and record.end_reason == "absolute_timeout"
    assert "ended_absolute" in await world.events(absolute.session_id)


async def test_touch_is_rate_limited_and_never_exceeds_the_absolute_limit(world: World) -> None:
    created = await world.sign_in(world.alice)
    assert not await world.store.touch(created.session_id, now=T0 + timedelta(seconds=10))
    assert await world.store.touch(created.session_id, now=T0 + timedelta(seconds=31))
    record = await world.store.get(created.session_id)
    assert record and record.idle_expires_at == T0 + timedelta(seconds=31) + timedelta(minutes=30)
    near_end = T0 + ABSOLUTE_LIMIT - timedelta(minutes=5)
    assert await world.store.touch(created.session_id, now=near_end)
    record = await world.store.get(created.session_id)
    assert record and record.idle_expires_at == record.absolute_expires_at == T0 + ABSOLUTE_LIMIT


async def test_end_is_idempotent_and_clears_secrets(world: World) -> None:
    created = await world.sign_in(world.alice)
    results = await asyncio.gather(
        *[world.store.end(created.session_id, "principal_disabled", now=T0) for _ in range(5)]
    )
    assert results.count(True) == 1
    record = await world.store.get(created.session_id)
    assert record and record.ended_at and record.csrf_ciphertext is None
    assert world.store.csrf_token(record) is None
    assert (await world.events(created.session_id)).count("ended_principal_disabled") == 1
    with pytest.raises(ValueError):
        await world.store.end((await world.sign_in(world.alice)).session_id, "logout")


async def test_session_event_is_append_only(world: World) -> None:
    created = await world.sign_in(world.alice)
    with psycopg.connect(world.url) as connection, pytest.raises(psycopg.errors.Error):
        connection.execute(
            "UPDATE session_event SET trace_id = 'x' WHERE session_id = %s",
            (created.session_id,),
        )
    with psycopg.connect(world.url) as connection, pytest.raises(psycopg.errors.Error):
        connection.execute("DELETE FROM session_event WHERE session_id = %s", (created.session_id,))


async def _logged_out(world: World, now=T0):  # type: ignore[no-untyped-def]
    created = await world.sign_in(world.alice, now=now)
    await world.store.end(
        created.session_id,
        "logout",
        now=now,
        event_type="logout",
        payload={"revocation": {"status": "succeeded"}, "end_session": {"status": "pending"}},
    )
    state = await world.store.begin_end_session(created.session_id, now=now)
    return created, state


async def test_end_session_return_rules(world: World) -> None:
    ok, ok_state = await _logged_out(world)
    assert (
        await world.store.complete_end_session(ok_state, now=T0 + timedelta(seconds=119))
        == "completed"
    )
    assert await world.store.complete_end_session(ok_state, now=T0) is None  # single use
    late, late_state = await _logged_out(world)
    assert (
        await world.store.complete_end_session(late_state, now=T0 + timedelta(minutes=3))
        == "unconfirmed"
    )
    err, err_state = await _logged_out(world)
    assert await world.store.complete_end_session(err_state, error=True, now=T0) == "failed"
    assert await world.store.complete_end_session(None) is None
    assert await world.store.complete_end_session("unknown") is None
    assert "end_session_completed" in await world.events(ok.session_id)
    assert "end_session_unconfirmed" in await world.events(late.session_id)
    assert "end_session_failed" in await world.events(err.session_id)


async def test_sweep_marks_only_stale_pending_once(world: World) -> None:
    stale, _ = await _logged_out(world, now=T0)
    fresh, _ = await _logged_out(world, now=T0 + timedelta(minutes=3))
    now = T0 + timedelta(minutes=3, seconds=30)
    assert await world.store.sweep_unconfirmed(now=now) == 1
    assert await world.store.sweep_unconfirmed(now=now) == 0
    assert (await world.store.get(stale.session_id)).end_session_outcome == "unconfirmed"  # type: ignore[union-attr]
    assert (await world.store.get(fresh.session_id)).end_session_outcome == "pending"  # type: ignore[union-attr]
    assert (await world.events(stale.session_id)).count("end_session_unconfirmed") == 1


async def test_renewal_lock_serializes_and_keeps_the_csrf_token(world: World) -> None:
    created = await world.sign_in(world.alice)
    order: list[str] = []

    async def renew(label: str, hold: float) -> None:
        async with world.store.renewal_lock(created.session_id) as locked:
            order.append(f"{label}-in")
            record = locked.record
            assert record and record.is_live
            await locked.store_tokens(b'{"access_token":"b"}', T0 + timedelta(minutes=10), now=T0)
            await asyncio.sleep(hold)
            order.append(f"{label}-out")

    await asyncio.gather(renew("a", 0.3), renew("b", 0))
    assert order[0].endswith("-in") and order[1] == order[0].replace("-in", "-out")
    record = await world.store.get(created.session_id)
    assert record and record.renewal_count == 2
    assert world.store.csrf_token(record) == created.csrf_token
    assert (await world.events(created.session_id)).count("renewed") == 2


async def test_waiter_sees_an_ended_session_after_the_lock(world: World) -> None:
    created = await world.sign_in(world.alice)
    seen: list[str | None] = []

    async def failing() -> None:
        async with world.store.renewal_lock(created.session_id) as locked:
            await asyncio.sleep(0.3)
            await locked.end("renewal_failed", now=T0)

    async def waiter() -> None:
        await asyncio.sleep(0.1)
        async with world.store.renewal_lock(created.session_id) as locked:
            assert locked.record
            seen.append(locked.record.end_reason)

    await asyncio.gather(failing(), waiter())
    assert seen == ["renewal_failed"]
    assert (await world.events(created.session_id)).count("renewal_failed") == 1


async def test_downgrade_refused_while_sessions_exist(world: World) -> None:
    await world.sign_in(world.alice)
    with pytest.raises(Exception, match="refusing to downgrade 0018"):
        command.downgrade(configuration(), "0017")
