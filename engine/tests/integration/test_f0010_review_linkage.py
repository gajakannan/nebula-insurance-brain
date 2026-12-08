"""Review-to-slot binding retains historical links without fetching the history."""

from datetime import UTC, datetime, timedelta

from brain_domain.review import ReviewDecisionAction
from brain_persistence.repositories import SqlAlchemyFactCommitRepository
from engine.tests.fixtures.temporal import harness as h
from engine.tests.fixtures.temporal.harness import money
from engine.tests.integration.test_f0010_retraction import START, seeded
from sqlalchemy.ext.asyncio import AsyncSession

_clean_fact_tables = h._clean_fact_tables
database = h.database
world = h.world


async def test_review_binding_finds_oldest_evidence_after_many_supersessions(world):
    """A server-side existence check must retain old links, not cap eligible history."""
    w = world
    slot, original_evidence, _ = await seeded(w)
    decision = w.seed_decision(original_evidence, "REJECT")
    for index in range(32):
        evidence = w.evidence(("2026-01-01", "DAY"))
        accepted = datetime(2026, 3, 1, tzinfo=UTC) + timedelta(days=index)
        await w.commit_at(
            slot,
            w.body(
                money(str(3000000 + index)),
                start=START,
                evidence=[evidence],
                change_reason="superseded",
            ),
            accepted.isoformat(),
        )
    unrelated_slot = await w.slot()
    async with AsyncSession(w.engine) as session:
        repo = SqlAlchemyFactCommitRepository(session)
        facts = await repo.resolve_review_decision(
            decision,
            slot_id=slot,
            authorized_scope=(w.a.tenant_id, w.a.knowledge_base_id),
        )
        assert facts is not None and facts.action == ReviewDecisionAction.REJECT
        assert (
            await repo.resolve_review_decision(
                decision,
                slot_id=unrelated_slot,
                authorized_scope=(w.a.tenant_id, w.a.knowledge_base_id),
            )
            is None
        )
        assert (
            await repo.resolve_review_decision(
                decision,
                slot_id=slot,
                authorized_scope=(w.b.tenant_id, w.b.knowledge_base_id),
            )
            is None
        )
