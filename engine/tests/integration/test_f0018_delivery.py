"""F0018-S0006: consumer-specific, fenced and restartable outbox delivery."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from brain_commits.delivery import CANONICAL_IDENTIFIERS, Consumer, OutboxDeliveryService
from brain_persistence.commit_delivery import SqlAlchemyDeliveryStore
from brain_testing.factslots import AGGREGATE_LIMIT
from engine.tests.fixtures.commits import harness as h
from engine.tests.fixtures.temporal.harness import bound, money
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits
_clean_fact_tables = h._clean_fact_tables
OTHER = Consumer("another-receiver", "v1")
TABLES = ("outbox_delivery", "outbox_delivery_attempt", "projection_receipt", *h.BUSINESS)


class Clock:
    def __init__(self) -> None:
        self.now = datetime.now(UTC)

    def __call__(self) -> datetime:
        return self.now


class Crash(BaseException):
    """The process dies: nothing after this point runs."""


def worker(w, clock=None, store=SqlAlchemyDeliveryStore):  # type: ignore[no-untyped-def]
    clock = clock or Clock()
    sessions = async_sessionmaker(w.engine, class_=AsyncSession, expire_on_commit=False)
    return OutboxDeliveryService(store(sessions, clock=clock), clock)


async def test_s0006_ac1_ac5_the_event_is_atomic_and_only_reserves_identifiers(commits):
    w = commits
    slot = await w.slot()
    result = await w.accepted(slot)
    (payload,) = w.rows(
        "SELECT payload FROM outbox_event WHERE commit_id = %s", UUID(result["commit_id"])
    )[0]
    assert payload["contract"] == "semantic-commit-event/v1"
    assert payload["version_ids"] == result["fact_version_ids"]
    assert (payload["tenant_id"], payload["knowledge_base_id"]) == tuple(map(str, w.a.scope))
    reserved = payload["projection_ids"]
    assert UUID(reserved["age_source_commit"])
    # Nothing delivers a graph: the receiver stores identifiers and a digest.
    run = await worker(w).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert run.failed == 0 and run.delivered == w.scalar("SELECT count(*) FROM outbox_event")
    receipt = w.rows(
        "SELECT to_jsonb(r) FROM projection_receipt r WHERE event_id = %s",
        UUID(payload["event_id"]),
    )[0][0]
    assert receipt["age_source_commit_id"] == reserved["age_source_commit"]
    assert set(receipt) == {
        "id",
        "tenant_id",
        "knowledge_base_id",
        "event_id",
        "commit_id",
        "consumer_id",
        "consumer_version",
        "generation",
        "age_source_commit_id",
        "payload_sha256",
        "received_at",
    }


async def test_s0006_ac2_a_worker_killed_before_the_effect_is_replaced(commits):
    w, clock = commits, Clock()
    slot = await w.slot()
    await w.accepted(slot)

    class DiesFirst(SqlAlchemyDeliveryStore):
        async def deliver(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            raise Crash

    with pytest.raises(Crash):
        await worker(w, clock, DiesFirst).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert w.count("projection_receipt") == {"projection_receipt": 0}
    assert (await w.read(slot)).json()["value"] == money("2000000")
    # Leased work stays with its lease; after it expires another worker takes it.
    assert (await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)).delivered == 0
    clock.now += timedelta(minutes=2)
    run = await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    events = w.scalar("SELECT count(*) FROM outbox_event")
    assert run.delivered == events == w.scalar("SELECT count(*) FROM projection_receipt")


async def test_s0006_ac3_a_lost_acknowledgement_converges(commits):
    w, clock = commits, Clock()
    await w.accepted(await w.slot())

    class DiesAfter(SqlAlchemyDeliveryStore):
        async def deliver(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            await super().deliver(*args, **kwargs)
            raise Crash

    with pytest.raises(Crash):
        await worker(w, clock, DiesAfter).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    clock.now += timedelta(minutes=2)
    await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert w.scalar("SELECT count(*) FROM outbox_event") == w.scalar(
        "SELECT count(*) FROM projection_receipt"
    )
    assert (
        w.scalar(
            "SELECT max(n) FROM (SELECT count(*) n FROM outbox_delivery_attempt "
            "WHERE outcome = 'DELIVERED' GROUP BY delivery_id) x"
        )
        == 1
    )
    # A second consumer has its own complete work list.
    run = await worker(w, clock).run_once(OTHER, 1, w.a.scope)
    assert run.delivered == w.scalar("SELECT count(*) FROM outbox_event")


async def test_a_worker_whose_lease_expired_cannot_acknowledge(commits):
    w, clock = commits, Clock()
    await w.accepted(await w.slot())
    slow, fast = worker(w, clock), worker(w, clock)
    held = await slow._store.lease("canonical-identifiers", "v1", 1, w.a.scope, limit=100)
    clock.now += timedelta(minutes=2)
    assert (await fast.run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)).delivered == len(held)
    before = w.count(*TABLES)

    async def returns_the_old_lease(*_args, **_kwargs):  # type: ignore[no-untyped-def]
        return held

    slow._store.lease = returns_the_old_lease
    run = await slow.run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert (run.delivered, run.failed, run.lost) == (0, 0, len(held))
    assert w.written(before) == {}


async def test_parallel_workers_share_the_queue_without_duplicates(commits):
    w, clock = commits, Clock()
    for amount in ("1", "2"):
        await w.accepted(await w.slot(), amount)
    runs = await asyncio.gather(
        *(worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope) for _ in range(4))
    )
    await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    events = w.scalar("SELECT count(*) FROM outbox_event")
    assert sum(r.failed for r in runs) == 0
    assert w.scalar("SELECT count(*) FROM projection_receipt") == events
    assert w.scalar("SELECT count(*) FROM outbox_delivery_attempt") == events


async def test_s0006_ac4_failure_is_durable_and_inspectable(commits):
    w, clock = commits, Clock()
    await w.accepted(await w.slot())

    class Broken(SqlAlchemyDeliveryStore):
        async def deliver(self, *args, **kwargs):  # type: ignore[no-untyped-def]
            raise RuntimeError("receiver said: secret 7654321")

    commits_before = w.count(*h.BUSINESS)
    events = w.scalar("SELECT count(*) FROM outbox_event")
    run = await worker(w, clock, Broken).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert (run.delivered, run.failed) == (0, events)
    backlog = await worker(w, clock).backlog(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert (backlog.pending, backlog.failed_attempts) == (events, events)
    rows = w.rows("SELECT outcome, reason FROM outbox_delivery_attempt")
    assert set(rows) == {("FAILED", "receiver_failed")}
    # Backoff: not due at once, delivered later, and never a second commit.
    assert (await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)).delivered == 0
    clock.now += timedelta(minutes=2)
    assert (
        await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    ).delivered == events
    done = await worker(w, clock).backlog(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert (done.pending, done.failed_attempts) == (0, events)
    assert w.written(commits_before) == {}


async def test_s0006_ac6_a_new_generation_rebuilds_from_the_event_history(commits):
    w, clock = commits, Clock()
    slot = await w.slot()
    await w.accepted(slot)
    await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    first = w.rows(
        "SELECT event_id, payload_sha256, age_source_commit_id FROM projection_receipt "
        "WHERE generation = 1 ORDER BY event_id"
    )
    await worker(w, clock).run_once(CANONICAL_IDENTIFIERS, 2, w.a.scope)
    assert first == w.rows(
        "SELECT event_id, payload_sha256, age_source_commit_id FROM "
        "projection_receipt WHERE generation = 2 ORDER BY event_id"
    )
    # A projection never answers a read, so an old receipt revives nothing.
    outsider = w.person("TenantMember", classifications=())
    assert (await w.read(slot, principal=outsider)).status_code == 404


async def test_s0006_ac7_delivery_stays_in_its_scope_and_logs_identifiers_only(commits, caplog):
    w = commits
    resolved = await w.resolve(
        w.key(w.b, AGGREGATE_LIMIT, subject=w.entity(w.b)), owner=w.b, principal=w.service_b
    )
    assert resolved.slot_id, resolved
    evidence = await w.governance.evidence(w.b.scope, money("7654321"))
    body = w.body(money("7654321"), start=bound(h.START), evidence=[evidence])
    accepted = await w.post(resolved.slot_id, body, principal=w.service_b)
    assert accepted.status_code == 201, accepted.text
    foreign = w.rows(
        "SELECT id FROM canonical_commit WHERE knowledge_base_id = %s", w.b.knowledge_base_id
    )
    assert foreign
    with caplog.at_level(logging.INFO, logger="brain_commits.delivery"):
        run = await worker(w).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
        assert run.delivered == 0
        run = await worker(w).run_once(CANONICAL_IDENTIFIERS, 1, w.b.scope)
        assert run.delivered == len(foreign)
    assert (
        w.scalar(
            "SELECT count(*) FROM projection_receipt WHERE knowledge_base_id = %s",
            w.a.knowledge_base_id,
        )
        == 0
    )
    record = caplog.records[-1]
    assert (record.consumer, record.outcome) == ("canonical-identifiers/v1", "delivered")
    assert "7654321" not in json.dumps([r.__dict__ for r in caplog.records], default=str)


async def test_a_legacy_event_is_read_and_an_unknown_one_is_refused(commits):
    w = commits
    commit_id, version_id = uuid4(), uuid4()
    for event_id, commit, payload in (
        (uuid4(), commit_id, {"commit_id": str(commit_id), "fact_version_ids": [str(version_id)]}),
        (uuid4(), uuid4(), {"contract": "semantic-commit-event/v9"}),
    ):
        w.execute(
            "INSERT INTO canonical_commit (id, tenant_id, knowledge_base_id, created_at) "
            "VALUES (%s, %s, %s, now())",
            commit,
            *w.a.scope,
        )
        w.execute(
            "INSERT INTO outbox_event (id, commit_id, payload, created_at) "
            "VALUES (%s, %s, %s::jsonb, now())",
            event_id,
            commit,
            json.dumps(payload),
        )
    run = await worker(w).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    assert (run.delivered, run.failed) == (1, 1)
    assert w.rows("SELECT commit_id, age_source_commit_id FROM projection_receipt") == [
        (commit_id, commit_id)
    ]
    assert w.scalar("SELECT reason FROM outbox_delivery_attempt WHERE outcome = 'FAILED'") == (
        "event_unreadable"
    )


async def test_delivery_state_cannot_be_forged_or_rewound(commits):
    w = commits
    await w.accepted(await w.slot())
    await worker(w).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    for statement in (
        "UPDATE outbox_delivery SET delivered_at = NULL",
        "UPDATE outbox_delivery SET fence = fence - 1",
        "UPDATE outbox_delivery SET event_id = gen_random_uuid()",
        "DELETE FROM outbox_delivery",
        "UPDATE projection_receipt SET payload_sha256 = repeat('0', 64)",
        "DELETE FROM outbox_delivery_attempt",
    ):
        with pytest.raises(Exception, match="backwards|immutable|append-only"):
            w.execute(statement)


async def test_a_row_cannot_name_an_event_of_another_commit(commits):
    """The pair proves the event's owner, so no row can reach into another tenant."""
    w = commits
    await w.accepted(await w.slot())
    await w.accepted(await w.slot())
    await worker(w).run_once(CANONICAL_IDENTIFIERS, 1, w.a.scope)
    for table in ("outbox_delivery", "projection_receipt"):
        columns = [
            name
            for (name,) in w.rows(
                "SELECT column_name::text FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = %s",
                table,
            )
        ]
        fresh = {
            "id": "gen_random_uuid()",
            "generation": "9",
            "commit_id": "(SELECT c.id FROM canonical_commit c WHERE c.id <> r.commit_id"
            " AND (c.tenant_id, c.knowledge_base_id) = (r.tenant_id, r.knowledge_base_id) LIMIT 1)",
        }
        values = ", ".join(fresh.get(name, f"r.{name}") for name in columns)
        with pytest.raises(Exception, match="foreign key"):
            w.execute(
                f"INSERT INTO {table} ({', '.join(columns)}) SELECT {values} FROM {table} r LIMIT 1"
            )
