"""Composition of the governed commit coordinator over one session (F0018)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache

from brain_commits.coordinator import COMMIT_DOMAIN, CanonicalCommitCoordinator
from brain_commits.derivations import DELIVERED_RULES, DerivationRecorder
from brain_commits.lifecycle import RetractionRecorder
from brain_contracts.schema_runtime import ContractBundle
from brain_factslots.answers import FactAnswerPolicy
from brain_factslots.ports import PredicateContractRegistry
from brain_security.execution import AuthorizationExecution
from brain_temporal.commit import CanonicalCommitService
from sqlalchemy.ext.asyncio import AsyncSession

from brain_persistence.commits import SqlAlchemyCommitStore
from brain_persistence.fact_slots import SqlAlchemyFactSlotStore


@lru_cache(maxsize=1)
def installed_bundle_digest() -> str:
    return ContractBundle.installed().digest


def commit_coordinator(
    session: AsyncSession,
    execution: AuthorizationExecution,
    registry: PredicateContractRegistry,
    *,
    domain: str = COMMIT_DOMAIN,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    store: SqlAlchemyCommitStore | None = None,
    derivation_rules: frozenset[tuple[str, str]] = DELIVERED_RULES,
) -> CanonicalCommitCoordinator:
    """`execution` must use the same session: the decision and the effect are one unit
    of work."""
    store = store or SqlAlchemyCommitStore(session)
    answers = FactAnswerPolicy(registry, SqlAlchemyFactSlotStore(session))
    return CanonicalCommitCoordinator(
        execution,
        store,
        CanonicalCommitService(store, clock=clock, answer_policy=answers),
        derivations=DerivationRecorder(store, clock, derivation_rules),
        retractions=RetractionRecorder(store, clock),
        contract_bundle_sha256=installed_bundle_digest(),
        answer_keys=answers.source_keys,
        domain=domain,
        clock=clock,
    )
