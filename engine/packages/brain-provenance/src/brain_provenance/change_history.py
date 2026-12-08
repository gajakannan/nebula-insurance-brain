"""F0010 change-history reader (Proposed ADR-0083 D5, assembly plan Step 4).

An internal, unrouted reader built on the F0009 `prepare_reads` hook. Inside one
authorization unit of work:

1. the fact slot anchor is authorized and locked (non-disclosing denial);
2. `prepare_reads` runs metadata-only discovery and returns the READ requirement of
   every evidence source the history references, including the retracted version's;
3. all of them are authorized before `load`; any denial refuses the whole history
   with the same non-disclosing not found as a missing slot;
4. `load` materializes exactly the planned changes, refusing a changed topology; the
   output is validated against `change-history-result/v2` before the facade commits
   the existing AuthX read audit once.

The read writes no canonical, domain or learning row. HTTP exposure is F0020.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from brain_contracts.schema_runtime import ContractBundle, ContractError, ContractRef
from brain_domain.authx import (
    NO_FILTER,
    Action,
    AuthorizationDecision,
    RequestedScope,
    ResourceKey,
    ResourceType,
)
from brain_domain.principal import Principal
from brain_domain.provenance import LineageUnavailable
from brain_security.execution import AuthorizationExecution

RESULT_CONTRACT = ContractRef("change-history-result-v2", "2")
MAX_CHANGES = 500


@dataclass(frozen=True, slots=True)
class ChangeHistoryPlan:
    slot_id: UUID
    version_id: UUID | None
    tenant_id: UUID
    knowledge_base_id: UUID
    change_ids: tuple[UUID, ...]
    source_keys: tuple[ResourceKey, ...]
    incomplete: tuple[str, ...]


class ChangeHistoryRepository(Protocol):
    async def discover(
        self, slot_id: UUID, version_id: UUID | None, recorded_as_of: datetime | None
    ) -> ChangeHistoryPlan:
        """Identity, ownership and link columns only; never values or payloads. Raises
        `LineageNotFound` for an unknown slot or a version of another slot."""
        ...

    async def materialize(
        self, plan: ChangeHistoryPlan, recorded_as_of: datetime | None
    ) -> list[dict[str, Any]]:
        """Re-runs discovery and refuses (`LineageUnavailable`) a changed topology."""
        ...


class ChangeHistoryReader:
    def __init__(
        self, repository: ChangeHistoryRepository, execution: AuthorizationExecution
    ) -> None:
        self._repository = repository
        self._execution = execution

    async def read(
        self,
        principal: Principal,
        slot_id: UUID,
        *,
        trace_id: str,
        version_id: UUID | None = None,
        recorded_as_of: datetime | None = None,
        requested: RequestedScope = NO_FILTER,
    ) -> Mapping[str, Any]:
        anchor = ResourceKey(ResourceType.FACT_SLOT, slot_id)
        planned: list[ChangeHistoryPlan] = []

        async def prepare() -> list[ResourceKey]:
            plan = await self._repository.discover(slot_id, version_id, recorded_as_of)
            if plan.slot_id != slot_id:
                raise LineageUnavailable()
            planned.append(plan)
            return [key for key in plan.source_keys if key != anchor]

        async def load(_decision: AuthorizationDecision) -> Mapping[str, Any]:
            (plan,) = planned
            changes = await self._repository.materialize(plan, recorded_as_of)
            if tuple(c["change_id"] for c in changes) != tuple(str(i) for i in plan.change_ids):
                raise LineageUnavailable()
            reasons = list(plan.incomplete)
            if any(c["reason"] == "unspecified" for c in changes):
                reasons.append("LEGACY_REASON_UNSPECIFIED")
            reasons = sorted(set(reasons))
            result: dict[str, Any] = {
                "contract": "change-history-result/v2",
                "root": (
                    {"kind": "fact_version", "id": str(version_id)}
                    if version_id is not None
                    else {"kind": "fact_slot", "id": str(slot_id)}
                ),
                "recorded_as_of": recorded_as_of.isoformat() if recorded_as_of else None,
                "completeness": "INCOMPLETE" if reasons else "COMPLETE",
                "changes": changes,
            }
            if reasons:
                result["incomplete_reasons"] = reasons
            try:
                ContractBundle.installed().validate(
                    RESULT_CONTRACT, result, profile="portable-json/v1"
                )
            except ContractError as exc:
                # No partial history leaves: an output invariant failure is unavailable.
                raise LineageUnavailable() from exc
            return result

        return await self._execution.read(
            principal,
            anchor,
            Action.READ,
            trace_id=trace_id,
            load=load,
            requested=requested,
            prepare_reads=prepare,
        )
