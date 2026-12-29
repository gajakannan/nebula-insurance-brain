"""PostgreSQL delivery store (F0018-S0006). Every method is one short transaction."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from brain_commits.delivery import FenceLost, ReceiptMismatch
from brain_commits.ports import DeliveryBacklog, LeasedDelivery, Scope
from sqlalchemy import and_, exists, func, insert, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from brain_persistence import commit_models as t
from brain_persistence.models import CanonicalCommitRow, OutboxEventRow

LEASE = timedelta(seconds=60)


class SqlAlchemyDeliveryStore:
    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        *,
        worker_id: UUID | None = None,
        lease: timedelta = LEASE,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._sessions = sessions
        self._worker_id = worker_id or uuid4()
        self._lease = lease
        self._clock = clock

    async def lease(
        self, consumer_id: str, version: str, generation: int, scope: Scope, *, limit: int
    ) -> tuple[LeasedDelivery, ...]:
        """Create the missing delivery rows of this consumer, then lease what is due. A new
        consumer or generation therefore starts from the whole immutable event history."""
        d = t.outbox_delivery
        now = self._clock()
        mine = and_(
            d.c.consumer_id == consumer_id,
            d.c.consumer_version == version,
            d.c.generation == generation,
        )
        async with self._sessions() as session, session.begin():
            new = await session.execute(
                select(OutboxEventRow.id, OutboxEventRow.commit_id)
                .join(CanonicalCommitRow, CanonicalCommitRow.id == OutboxEventRow.commit_id)
                .where(
                    CanonicalCommitRow.tenant_id == scope[0],
                    CanonicalCommitRow.knowledge_base_id == scope[1],
                    ~exists().where(d.c.event_id == OutboxEventRow.id, mine),
                )
                .order_by(CanonicalCommitRow.created_at, OutboxEventRow.id)
                .limit(limit)
            )
            rows = [
                {
                    "id": uuid4(),
                    "tenant_id": scope[0],
                    "knowledge_base_id": scope[1],
                    "event_id": event_id,
                    "commit_id": commit_id,
                    "consumer_id": consumer_id,
                    "consumer_version": version,
                    "generation": generation,
                    "next_attempt_at": now,
                    "created_at": now,
                }
                for event_id, commit_id in new.all()
            ]
            if rows:
                await session.execute(pg_insert(d).on_conflict_do_nothing(), rows)
            due = (
                await session.execute(
                    select(
                        d.c.id,
                        d.c.event_id,
                        d.c.commit_id,
                        d.c.created_at,
                        OutboxEventRow.payload,
                    )
                    .join(OutboxEventRow, OutboxEventRow.id == d.c.event_id)
                    .where(
                        mine,
                        d.c.tenant_id == scope[0],
                        d.c.knowledge_base_id == scope[1],
                        d.c.delivered_at.is_(None),
                        d.c.next_attempt_at <= now,
                        or_(d.c.lease_expires_at.is_(None), d.c.lease_expires_at <= now),
                    )
                    .order_by(d.c.next_attempt_at, d.c.created_at, d.c.id)
                    .limit(limit)
                    .with_for_update(of=d, skip_locked=True)
                )
            ).all()
            leased = []
            for row in due:
                state = (
                    await session.execute(
                        update(d)
                        .where(d.c.id == row.id)
                        .values(
                            fence=d.c.fence + 1,
                            attempts=d.c.attempts + 1,
                            lease_owner=self._worker_id,
                            lease_expires_at=now + self._lease,
                        )
                        .returning(d.c.fence, d.c.attempts)
                    )
                ).one()
                leased.append(
                    LeasedDelivery(
                        row.id,
                        row.event_id,
                        row.commit_id,
                        state.fence,
                        state.attempts,
                        row.payload,
                        row.created_at,
                    )
                )
        return tuple(leased)

    async def _hold(self, session: AsyncSession, delivery: LeasedDelivery) -> None:
        d = t.outbox_delivery.c
        held = await session.scalar(
            select(d.id)
            .where(
                d.id == delivery.delivery_id,
                d.fence == delivery.fence,
                d.lease_owner == self._worker_id,
                d.delivered_at.is_(None),
            )
            .with_for_update()
        )
        if held is None:
            raise FenceLost(str(delivery.delivery_id))

    async def _attempt(
        self,
        session: AsyncSession,
        delivery: LeasedDelivery,
        scope: Scope,
        outcome: str,
        reason: str | None,
    ) -> None:
        await session.execute(
            insert(t.outbox_delivery_attempt).values(
                id=uuid4(),
                tenant_id=scope[0],
                knowledge_base_id=scope[1],
                delivery_id=delivery.delivery_id,
                fence=delivery.fence,
                outcome=outcome,
                reason=reason,
                occurred_at=self._clock(),
            )
        )

    async def deliver(
        self,
        delivery: LeasedDelivery,
        consumer_id: str,
        version: str,
        generation: int,
        scope: Scope,
        *,
        age_source_commit_id: UUID,
        payload_sha256: str,
    ) -> None:
        r = t.projection_receipt
        async with self._sessions() as session, session.begin():
            await self._hold(session, delivery)
            await session.execute(
                pg_insert(r)
                .values(
                    id=uuid4(),
                    tenant_id=scope[0],
                    knowledge_base_id=scope[1],
                    event_id=delivery.event_id,
                    commit_id=delivery.commit_id,
                    consumer_id=consumer_id,
                    consumer_version=version,
                    generation=generation,
                    age_source_commit_id=age_source_commit_id,
                    payload_sha256=payload_sha256,
                    received_at=self._clock(),
                )
                .on_conflict_do_nothing()
            )
            stored = (
                await session.execute(
                    select(r.c.payload_sha256, r.c.age_source_commit_id).where(
                        r.c.event_id == delivery.event_id,
                        r.c.consumer_id == consumer_id,
                        r.c.consumer_version == version,
                        r.c.generation == generation,
                    )
                )
            ).one()
            if tuple(stored) != (payload_sha256, age_source_commit_id):
                raise ReceiptMismatch(str(delivery.event_id))
            await self._attempt(session, delivery, scope, "DELIVERED", None)
            await session.execute(
                update(t.outbox_delivery)
                .where(t.outbox_delivery.c.id == delivery.delivery_id)
                .values(
                    delivered_at=self._clock(),
                    lease_owner=None,
                    lease_expires_at=None,
                    last_reason=None,
                )
            )

    async def fail(
        self, delivery: LeasedDelivery, scope: Scope, *, reason: str, retry_at: datetime
    ) -> None:
        async with self._sessions() as session, session.begin():
            await self._hold(session, delivery)
            await self._attempt(session, delivery, scope, "FAILED", reason)
            await session.execute(
                update(t.outbox_delivery)
                .where(t.outbox_delivery.c.id == delivery.delivery_id)
                .values(
                    lease_owner=None,
                    lease_expires_at=None,
                    next_attempt_at=retry_at,
                    last_reason=reason,
                )
            )

    async def backlog(
        self, consumer_id: str, version: str, generation: int, scope: Scope
    ) -> DeliveryBacklog:
        d, a = t.outbox_delivery.c, t.outbox_delivery_attempt.c
        mine = (
            d.consumer_id == consumer_id,
            d.consumer_version == version,
            d.generation == generation,
            d.tenant_id == scope[0],
            d.knowledge_base_id == scope[1],
        )
        async with self._sessions() as session:
            pending, oldest = (
                await session.execute(
                    select(func.count(), func.min(d.created_at)).where(
                        *mine, d.delivered_at.is_(None)
                    )
                )
            ).one()
            failed = await session.scalar(
                select(func.count())
                .select_from(t.outbox_delivery_attempt)
                .join(t.outbox_delivery, d.id == a.delivery_id)
                .where(*mine, a.outcome == "FAILED")
            )
        return DeliveryBacklog(pending, failed or 0, oldest)
