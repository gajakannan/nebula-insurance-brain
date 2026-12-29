"""The outbox process: delivers canonical events to the built-in receiver (F0018-S0006).

Each pass asks the database for one knowledge base with due events, then delivers them
in short transactions bound to it. The process may be killed at any point: a receipt and
its acknowledgement commit together, and an unfinished lease expires.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import UUID

from brain_commits.delivery import (
    CANONICAL_IDENTIFIERS,
    Consumer,
    DeliveryRun,
    OutboxDeliveryService,
)
from brain_domain.principal import Principal
from brain_persistence.commit_delivery import SqlAlchemyDeliveryStore
from brain_persistence.runtime_scope import AsyncRuntime, ScopeRequest
from sqlalchemy.exc import SQLAlchemyError

from brain_worker.identity import WorkerIdentity, WorkerIdentityError, required

logger = logging.getLogger("brain_worker.outbox_projector")

GENERATION = 1


def _now() -> datetime:
    return datetime.now(UTC)


async def deliver_next(
    runtime: AsyncRuntime,
    principal_id: UUID,
    consumer: Consumer = CANONICAL_IDENTIFIERS,
    generation: int = GENERATION,
    *,
    limit: int = 100,
) -> DeliveryRun | None:
    """One pass over one knowledge base, or None when nothing is due anywhere."""
    scope = await runtime.dispatch(principal_id, consumer.consumer_id, consumer.version, generation)
    if scope is None:
        return None
    sessions = runtime.sessions(ScopeRequest(principal_id, scope=scope))
    service = OutboxDeliveryService(SqlAlchemyDeliveryStore(sessions, clock=_now), _now)
    return await service.run_once(consumer, generation, scope, limit)


async def run_forever(
    runtime: AsyncRuntime,
    principal: Callable[[], Awaitable[Principal]],
    *,
    poll_interval_seconds: float = 1.0,
    limit: int = 100,
) -> None:
    idle = 0
    while True:
        run: DeliveryRun | None = None
        try:
            run = await deliver_next(runtime, (await principal()).id, limit=limit)
        except (WorkerIdentityError, SQLAlchemyError) as exc:
            # A database message can quote a row, so only the error class is logged.
            logger.error("outbox_pass_failed", extra={"error": type(exc).__name__})
        if run is not None and run.delivered:
            idle = 0
            continue
        # Nothing was due, or another worker took it first: wait a growing moment.
        idle = min(idle + 1, 5)
        await asyncio.sleep(poll_interval_seconds * idle / 5 if run else poll_interval_seconds)


async def serve() -> None:
    runtime = AsyncRuntime(
        "brain_worker",
        required(os.environ, "BRAIN_WORKER_DATABASE_URL"),
        required(os.environ, "BRAIN_WORKER_ISSUER_DATABASE_URL"),
    )
    identity = WorkerIdentity.from_environment()

    async def principal() -> Principal:
        async with runtime.identities() as session:
            return await session.run_sync(identity.resolve)

    try:
        await runtime.verify()
        await principal()  # a wrong identity stops the process here, not on every pass
        await run_forever(runtime, principal)
    finally:
        await runtime.dispose()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(serve())


if __name__ == "__main__":
    main()
