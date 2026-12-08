"""F0010 change-history repository: metadata-first discovery, exact materialization
(ADR-0083 D5). Neither method writes or commits."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from brain_domain.authx import ResourceKey, ResourceType
from brain_domain.principal import PrincipalKind
from brain_domain.provenance import LineageNotFound, LineageUnavailable
from brain_provenance.change_history import MAX_CHANGES, ChangeHistoryPlan
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from brain_persistence.models import (
    AssertionEvidence,
    AuditEventRow,
    CanonicalCommitRow,
    CanonicalFactChangeRow,
    CanonicalFactVersionRow,
    FactSlotRow,
)

_REASONS = {"superseded", "corrected", "retracted", "expired", "invalidated", "merged", "split"}


def _utc(value: datetime) -> str:
    aware = value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    return aware.isoformat()


def _refs(row: CanonicalFactVersionRow | None) -> list[str]:
    return list(row.evidence.get("refs", [])) if row is not None else []


class SqlAlchemyChangeHistoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _rows(
        self, slot_id: UUID, version_id: UUID | None, recorded_as_of: datetime | None
    ) -> list[Any]:
        to_version = aliased(CanonicalFactVersionRow)
        from_version = aliased(CanonicalFactVersionRow)
        recorded = func.lower(to_version.recorded)
        query = (
            select(CanonicalFactChangeRow, to_version, from_version, recorded.label("at"))
            .join(to_version, to_version.id == CanonicalFactChangeRow.to_version_id)
            .outerjoin(from_version, from_version.id == CanonicalFactChangeRow.from_version_id)
            .where(to_version.slot_id == slot_id)
            .order_by(recorded, CanonicalFactChangeRow.id)
            .limit(MAX_CHANGES + 1)
        )
        if version_id is not None:
            query = query.where(
                or_(
                    CanonicalFactChangeRow.to_version_id == version_id,
                    CanonicalFactChangeRow.from_version_id == version_id,
                )
            )
        if recorded_as_of is not None:
            query = query.where(recorded <= recorded_as_of)
        return list((await self._session.execute(query)).all())

    async def _actor_kinds(self, rows: list[Any]) -> dict[UUID, str | None]:
        """Use the commit's durable AuthX attribution, never the history reader's actor."""
        commit_ids = {to_v.commit_id for _change, to_v, _from_v, _at in rows}
        if not commit_ids:
            return {}
        actors: dict[UUID, set[tuple[UUID, str | None]]] = {}
        for commit_id, actor_id, kind in (
            await self._session.execute(
                select(
                    CanonicalCommitRow.id,
                    AuditEventRow.actor_principal_id,
                    AuditEventRow.payload["actor_kind"].as_string(),
                )
                .join(
                    AuditEventRow,
                    AuditEventRow.decision_id == CanonicalCommitRow.authorization_decision_id,
                )
                .where(
                    CanonicalCommitRow.id.in_(commit_ids),
                    AuditEventRow.event_type == "authorization_decision",
                    AuditEventRow.decision.is_(True),
                    AuditEventRow.action == "commit",
                    AuditEventRow.operation_outcome == "succeeded",
                )
            )
        ).all():
            actors.setdefault(commit_id, set()).add((actor_id, kind))
        result: dict[UUID, str | None] = {}
        for commit_id in commit_ids:
            candidates = actors.get(commit_id, set())
            kind = next(iter(candidates))[1] if len(candidates) == 1 else None
            # WHY: old commits may have no AuthX link or payload. Explicitly unknown
            # attribution matches provenance metadata gaps; a current principal is no proof.
            result[commit_id] = kind if kind in {k.value for k in PrincipalKind} else None
        return result

    async def discover(
        self, slot_id: UUID, version_id: UUID | None, recorded_as_of: datetime | None
    ) -> ChangeHistoryPlan:
        slot = (
            await self._session.execute(
                select(FactSlotRow.tenant_id, FactSlotRow.knowledge_base_id).where(
                    FactSlotRow.id == slot_id
                )
            )
        ).first()
        if slot is None:
            raise LineageNotFound()
        if version_id is not None:
            owner = await self._session.scalar(
                select(CanonicalFactVersionRow.slot_id).where(
                    CanonicalFactVersionRow.id == version_id
                )
            )
            if owner != slot_id:
                raise LineageNotFound()
        rows = await self._rows(slot_id, version_id, recorded_as_of)
        incomplete: list[str] = []
        if len(rows) > MAX_CHANGES:
            rows = rows[:MAX_CHANGES]
            incomplete.append("TRAVERSAL_LIMIT")
        if any(kind is None for kind in (await self._actor_kinds(rows)).values()):
            incomplete.append("METADATA_UNAVAILABLE")
        refs: set[UUID] = set()
        for change, to_v, from_v, _at in rows:
            refs.update(UUID(r) for r in _refs(to_v))
            if change.reason in ("retracted", "corrected"):
                refs.update(UUID(r) for r in _refs(from_v))
        artifacts = (
            (
                await self._session.execute(
                    select(AssertionEvidence.artifact_id).where(
                        AssertionEvidence.id.in_(refs),
                        AssertionEvidence.tenant_id == slot.tenant_id,
                        AssertionEvidence.knowledge_base_id == slot.knowledge_base_id,
                    )
                )
            )
            .scalars()
            .all()
            if refs
            else []
        )
        known = (
            set(
                (
                    await self._session.execute(
                        select(AssertionEvidence.id).where(AssertionEvidence.id.in_(refs))
                    )
                ).scalars()
            )
            if refs
            else set()
        )
        if refs - known:
            incomplete.append("MISSING_REFERENCE")
        keys = tuple(
            sorted(
                {ResourceKey(ResourceType.CONTENT_ARTIFACT, a) for a in artifacts},
                key=lambda k: str(k.id),
            )
        )
        return ChangeHistoryPlan(
            slot_id=slot_id,
            version_id=version_id,
            tenant_id=slot.tenant_id,
            knowledge_base_id=slot.knowledge_base_id,
            change_ids=tuple(change.id for change, *_ in rows),
            source_keys=keys,
            incomplete=tuple(sorted(set(incomplete))),
        )

    async def materialize(
        self, plan: ChangeHistoryPlan, recorded_as_of: datetime | None
    ) -> list[dict[str, Any]]:
        rows = (await self._rows(plan.slot_id, plan.version_id, recorded_as_of))[:MAX_CHANGES]
        if tuple(change.id for change, *_ in rows) != plan.change_ids:
            raise LineageUnavailable()
        actors = await self._actor_kinds(rows)
        changes: list[dict[str, Any]] = []
        for change, to_v, from_v, at in rows:
            reason = change.reason if change.reason in _REASONS else "unspecified"
            item: dict[str, Any] = {
                "change_id": str(change.id),
                "reason": reason,
                "from_version_id": str(change.from_version_id) if change.from_version_id else None,
                "to_version_id": str(change.to_version_id),
                "recorded_at": _utc(at),
                "actor_kind": actors[to_v.commit_id],
                "review_decision_id": str(to_v.review_decision_id)
                if to_v.review_decision_id
                else None,
                "evidence_refs": _refs(to_v),
            }
            if reason in ("retracted", "corrected"):
                item["retracted_evidence_refs"] = _refs(from_v)
            changes.append(item)
        return changes
