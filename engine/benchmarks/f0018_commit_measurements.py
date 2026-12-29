"""F0018-S0010 AC6: latency, statements and delivery of the governed commit path.

A measurement, not a budget: no production target is approved. Requests go through the real
API application with the real runtime logins, one at a time, against an owned database that
is dropped afterwards. The numbers describe the machine they ran on.

    BRAIN_MIGRATION_ADMIN_URL=... python -m engine.benchmarks.f0018_commit_measurements out.json
"""

from __future__ import annotations

import asyncio
import json
import os
import platform
import statistics
import sys
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
from alembic import command
from brain_testing import runtime_roles
from engine.tests.fixtures.assertions import harness as f0006
from engine.tests.fixtures.commits.harness import START, CommitWorld, owned_database
from engine.tests.fixtures.temporal.harness import bound, money
from sqlalchemy import event

from brain_worker.outbox_projector import deliver_next

SAMPLES = 40


class Statements:
    """Counts the statements of the API's two pools."""

    def __init__(self, world: CommitWorld) -> None:
        self.count = 0
        pools = world.runtime("brain_app")
        for engine in (pools.data.sync_engine, pools.issuer.sync_engine):
            event.listen(engine, "before_cursor_execute", self._seen)

    def _seen(self, *_: Any) -> None:
        self.count += 1


async def measure(
    counter: Statements, operation: Callable[[int], Awaitable[int]], expected: int
) -> dict[str, Any]:
    times, statements = [], []
    for index in range(SAMPLES):
        before, start = counter.count, time.perf_counter()
        status = await operation(index)
        times.append((time.perf_counter() - start) * 1000)
        statements.append(counter.count - before)
        if status != expected:
            raise SystemExit(f"unexpected status {status}, expected {expected}")
    ordered = sorted(times)
    return {
        "samples": SAMPLES,
        "median_ms": round(statistics.median(ordered), 1),
        "p95_ms": round(ordered[int(0.95 * SAMPLES) - 1], 1),
        "max_ms": round(ordered[-1], 1),
        "statements_median": statistics.median(statements),
        "statements_max": max(statements),
    }


async def run(url: str) -> dict[str, Any]:
    world = CommitWorld(url)
    results: dict[str, Any] = {}
    try:
        slots = [await world.slot() for _ in range(SAMPLES)]
        bodies = [
            await world.prepared(slot, world.body(money("2000000"), start=bound(START)))
            for slot in slots
        ]
        stranger = world.person("TenantMember")
        counter = Statements(world)

        async def commit(i: int) -> int:
            return (await world.post(slots[i], bodies[i])).status_code

        async def stale(i: int) -> int:
            body = {
                **bodies[i],
                "idempotency_key": f"stale-{i}",
                "expected_current_version_id": str(uuid4()),
            }
            return (await world.post(slots[i], body)).status_code

        async def read(i: int) -> int:
            return (await world.get(slots[i])).status_code

        async def denied(i: int) -> int:
            body = {**bodies[i], "idempotency_key": f"denied-{i}"}
            return (await world.post(slots[i], body, principal=stranger)).status_code

        results["commit"] = await measure(counter, commit, 201)
        results["replay_of_the_same_request"] = await measure(counter, commit, 200)
        results["stale_version_conflict"] = await measure(counter, stale, 409)
        results["refused_without_a_capability"] = await measure(counter, denied, 404)
        results["read_the_fact"] = await measure(counter, read, 200)

        runtime_roles.bind(url, "brain_worker_issuer", world.service.id)
        pools = world.runtime("brain_worker")
        start, passes, delivered = time.perf_counter(), 0, 0
        while (report := await deliver_next(pools, world.service.id)) is not None:
            passes, delivered = passes + 1, delivered + report.delivered
        elapsed = time.perf_counter() - start
        results["delivery"] = {
            "events": delivered,
            "passes": passes,
            "seconds": round(elapsed, 2),
            "events_per_second": round(delivered / elapsed, 1),
            "undelivered": world.scalar(
                "SELECT count(*) FROM outbox_event e LEFT JOIN outbox_delivery d "
                "ON d.event_id = e.id WHERE d.delivered_at IS NULL"
            ),
        }
    finally:
        await world.close()
    return results


def main() -> None:
    with owned_database() as url:
        with psycopg.connect(url, autocommit=True) as connection:
            connection.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
            version = connection.info.server_version
        os.environ["BRAIN_MIGRATION_DATABASE_URL"] = url.replace("://", "+psycopg://", 1)
        command.upgrade(f0006.configuration(), "head")
        document = {
            "note": "Measurement on one development machine; no service level is approved.",
            "python": platform.python_version(),
            "postgresql": version,
            "results": asyncio.run(run(url)),
        }
    Path(sys.argv[1]).write_text(json.dumps(document, indent=2) + "\n")
    print(json.dumps(document["results"], indent=2))


if __name__ == "__main__":
    main()
