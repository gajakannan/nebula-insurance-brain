"""Live-Postgres proof for F0001-S0005: outbox replay after a simulated worker
kill processes each event exactly once. The commit transaction itself (fact
version + `canonical_fact_change` + `audit_event` + `outbox_event`) is proven
elsewhere; this proves the read side against the real `outbox_event` table. Since
F0018 a consumer's own receipt marks an event as done; `processed_at` stays as it was.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from brain_commits.delivery import CANONICAL_IDENTIFIERS, OutboxDeliveryService
from brain_domain.facts import CommitProposal
from brain_persistence.commit_delivery import SqlAlchemyDeliveryStore
from brain_persistence.models import OutboxEventRow
from brain_temporal.commit import CanonicalCommitService
from brain_testing.commits import UnverifiedCommitRepository, acceptance
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


def dt(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


async def test_replay_after_a_simulated_worker_kill_processes_each_event_once(
    pg_session_factory: async_sessionmaker[AsyncSession],
    owner: tuple[UUID, UUID],
    slot_id: UUID,
) -> None:
    async with pg_session_factory() as session:
        repository = UnverifiedCommitRepository(session)
        service = CanonicalCommitService(repository)
        result = await service.commit(
            CommitProposal(
                slot_id=slot_id,
                value={"amount": "1000000.00"},
                valid_from=dt("2026-01-01"),
                valid_to=None,
                change_reason=None,
                evidence_refs=(uuid4(),),
                review_decision_id=None,
                source_received_at=dt("2026-01-10"),
                artifact_created_at=dt("2026-01-10"),
                assertion_created_at=dt("2026-01-10"),
                expected_current_version_id=None,
                idempotency_key=f"commit-{uuid4()}",
            ),
            **acceptance(slot_id, owner),
        )
        # Commits the fact version, the change record, the audit event, and the
        # outbox event together — simulating the worker being killed right after
        # this point, before any projector ever ran.
        await session.commit()

    def now() -> datetime:
        return datetime.now(UTC)

    # First run: delivers the one outbox event the commit above produced.
    first = OutboxDeliveryService(SqlAlchemyDeliveryStore(pg_session_factory, clock=now), now)
    assert (await first.run_once(CANONICAL_IDENTIFIERS, 1, owner)).delivered == 1

    # Replay (the worker restarts and polls again): the event is acknowledged for this
    # consumer, so it is not delivered again.
    second = OutboxDeliveryService(SqlAlchemyDeliveryStore(pg_session_factory, clock=now), now)
    assert (await second.run_once(CANONICAL_IDENTIFIERS, 1, owner)).delivered == 0
    assert (await second.backlog(CANONICAL_IDENTIFIERS, 1, owner)).pending == 0

    async with pg_session_factory() as session:
        assert await session.scalar(select(OutboxEventRow.processed_at)) is None

    assert result.fact_version_ids  # sanity: the commit that produced the event
