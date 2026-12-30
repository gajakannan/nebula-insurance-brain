"""Exact derivation dependencies (F0018-S0007).

A link names the input version, never "whatever the slot holds now". F0018 ships no
producer, so no rule is registered and every submitted derivation is refused: a caller
can not name a rule of its own to accept an answer that its sources do not state.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime
from uuid import UUID

from brain_domain.commits import (
    CommitReason,
    CommitRefused,
    DerivationDependencies,
    ResultRef,
)

from brain_commits.ports import AuthorizedMutation, DerivationStore

DELIVERED_RULES: frozenset[tuple[str, str]] = frozenset()
"""(rule, version) of every delivered producer. F0065 adds the first."""
MAX_DEPTH = 8
MAX_REFS = 256


def _refuse() -> CommitRefused:
    return CommitRefused(CommitReason.DERIVATION_CLOSURE_REFUSED.value)


class DerivationRecorder:
    def __init__(
        self,
        store: DerivationStore,
        clock: Callable[[], datetime],
        rules: frozenset[tuple[str, str]] = DELIVERED_RULES,
    ) -> None:
        self._store = store
        self._clock = clock
        self._rules = rules

    async def validate(
        self, context: AuthorizedMutation, dependencies: DerivationDependencies
    ) -> Mapping[UUID, tuple[UUID, ...]]:
        """Check the rule, owner, exact version/slot pairs, the decision record and the
        bounded, acyclic closure. Returns each direct input's evidence refs."""
        if (dependencies.rule_ref, dependencies.rule_version) not in self._rules:
            raise _refuse()
        if (dependencies.tenant_id, dependencies.knowledge_base_id) != context.scope:
            raise _refuse()
        declared = {i.version_id: i.slot_id for i in dependencies.inputs}
        if not declared or len(declared) != len(dependencies.inputs):
            raise _refuse()
        if not await self._store.decision_is_current(
            dependencies.decision_record_id, context.scope
        ):
            raise _refuse()
        graph: dict[UUID, tuple[UUID, ...]] = {}
        direct: dict[UUID, tuple[UUID, ...]] = {}
        frontier = tuple(sorted(declared, key=str))
        references = 0
        for depth in range(MAX_DEPTH + 1):
            if not frontier:
                break
            if depth == MAX_DEPTH:
                raise _refuse()
            edges = await self._store.input_edges(frontier, context.scope)
            if set(edges) != set(frontier):
                raise _refuse()  # missing or foreign
            for version_id, (slot_id, inputs, evidence) in edges.items():
                graph[version_id] = inputs
                references += 1 + len(evidence)
                if depth == 0:
                    if declared[version_id] != slot_id:
                        raise _refuse()
                    direct[version_id] = evidence
            if references > MAX_REFS:
                raise _refuse()
            frontier = tuple(
                sorted({i for v in edges.values() for i in v[1]} - set(graph), key=str)
            )
        _require_acyclic(graph)
        known = {ref for evidence in direct.values() for ref in evidence}
        if not set(dependencies.evidence_refs) <= known:
            raise _refuse()
        return direct

    async def record(
        self,
        context: AuthorizedMutation,
        result: ResultRef,
        dependencies: DerivationDependencies,
    ) -> UUID:
        """Link an already written result of this unit of work to its exact inputs."""
        if result.kind != "FACT_VERSION":
            # ASSESSMENT results have no producer until F0065.
            raise _refuse()
        commit_id = await self._store.resolve_result(result, context.scope)
        if commit_id is None or any(i.version_id == result.id for i in dependencies.inputs):
            raise _refuse()
        evidence = await self.validate(context, dependencies)
        return await self._store.insert_derivation(
            commit_id, result, dependencies, evidence, self._clock()
        )


def _require_acyclic(graph: Mapping[UUID, tuple[UUID, ...]]) -> None:
    done: set[UUID] = set()

    def visit(node: UUID, path: frozenset[UUID]) -> None:
        if node in path:
            raise _refuse()
        if node in done:
            return
        for child in graph.get(node, ()):
            visit(child, path | {node})
        done.add(node)

    for node in graph:
        visit(node, frozenset())
