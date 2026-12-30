"""Lifecycle recording over the shipped `lifecycle-event/v1` vocabulary (F0018-S0008).

A record states what was intended and which restriction is in force. It never says that
content was purged; that is F0026.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from brain_contracts.lifecycle import validate_event
from brain_domain.commits import (
    LifecycleRecordRequest,
    OperatorAction,
    OperatorRefused,
    VerifiedOperatorContext,
)
from brain_domain.lifecycle import LifecycleEventRejected, LifecycleEventType

from brain_commits.ports import AuthorizedMutation, LifecycleStore, RetractionStore, Scope

REQUIRED_ACTION = {
    LifecycleEventType.SOURCE_WITHDRAWN: OperatorAction.WITHDRAW_SOURCE,
    LifecycleEventType.ACCESS_REVOKED: OperatorAction.REVOKE_ACCESS,
    LifecycleEventType.AUTHORIZED_DELETION: OperatorAction.RECORD_DELETION,
}


def lifecycle_kind(event: Mapping[str, Any]) -> LifecycleEventType:
    """The operator-recordable type of an event, validated against the vocabulary."""
    try:
        kind = validate_event(event)
    except LifecycleEventRejected as rejected:
        raise OperatorRefused(rejected.code) from None
    if kind not in REQUIRED_ACTION:
        # Only the reviewed commit path produces CANONICAL_RETRACTED.
        raise OperatorRefused("lifecycle_event_reserved")
    return kind


class LifecycleRecorder:
    def __init__(self, store: LifecycleStore, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock

    async def record(
        self,
        operator: VerifiedOperatorContext,
        request: LifecycleRecordRequest,
        *,
        commit_id: UUID,
    ) -> UUID:
        kind = lifecycle_kind(request.event)
        scope = (operator.tenant_id, operator.knowledge_base_id)
        if (
            (request.tenant_id, request.knowledge_base_id) != scope
            or request.event["tenant_id"] != str(scope[0])
            or request.event["knowledge_base_id"] != str(scope[1])
            or operator.action is not REQUIRED_ACTION[kind]
        ):
            raise OperatorRefused("not_found")
        now = self._clock()
        if (kind is LifecycleEventType.AUTHORIZED_DELETION) != bool(request.tombstones):
            raise OperatorRefused("lifecycle_event_invalid")
        stage = "RESTRICTION_APPLIED"
        match kind:
            case LifecycleEventType.SOURCE_WITHDRAWN:
                source = UUID(request.event["document_version_id"])
                if not await self._store.lock_source(source, scope):
                    raise OperatorRefused("not_found")
                if await self._store.is_withdrawn(source, scope):
                    raise OperatorRefused("already_recorded")
                # Reads stay unchanged (ADR-0083 D7), so no restriction is claimed.
                stage = "RECORDED"
            case LifecycleEventType.ACCESS_REVOKED:
                if not await self._store.revoke_grant(
                    UUID(request.event["principal_id"]),
                    UUID(request.event["grant_id"]),
                    scope,
                    operator_id=operator.principal_id,
                    approval_ref=f"capability:{operator.capability_id}",
                    at=now,
                ):
                    raise OperatorRefused("not_found")
            case LifecycleEventType.AUTHORIZED_DELETION:
                listed = {str(t.tombstone_id) for t in request.tombstones}
                if listed != set(request.event["tombstone_ids"]) or len(listed) != len(
                    request.tombstones
                ):
                    raise OperatorRefused("lifecycle_event_invalid")
                targets = sorted((t.target_kind.value, t.target_id) for t in request.tombstones)
                await self._store.lock_targets(targets, scope)
                for kind_value, target_id in targets:
                    if not await self._store.tombstone_target_exists(kind_value, target_id, scope):
                        raise OperatorRefused("not_found")
        await self._store.insert_lifecycle(
            request,
            commit_id=commit_id,
            actor_id=operator.principal_id,
            authorization_ref=f"capability:{operator.capability_id}#{operator.capability_revision}",
            stage=stage,
            at=now,
        )
        return request.record_id

    async def export(self, scope: Scope) -> tuple[Mapping[str, Any], ...]:
        """Content-free `lifecycle-record/v1` documents in recorded order. F0026 reapplies
        restrictions from them after a restore."""
        return await self._store.lifecycle_records(scope)


class RetractionRecorder:
    """The reviewed-retraction hook of the coordinator; no operator can reach it."""

    def __init__(self, store: RetractionStore, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock

    async def record(
        self,
        context: AuthorizedMutation,
        *,
        commit_id: UUID,
        successor_id: UUID,
        review_decision_id: UUID,
    ) -> UUID:
        """Record the exact version, change and decision references."""
        now = self._clock()
        change_id, retracted_id = await self._store.retraction_links(commit_id, successor_id)
        event = {
            "contract": "lifecycle-event/v1",
            "event_type": LifecycleEventType.CANONICAL_RETRACTED.value,
            "tenant_id": str(context.scope[0]),
            "knowledge_base_id": str(context.scope[1]),
            "occurred_at": now.isoformat(),
            "initiator_kind": "REVIEWER_DECISION",
            "effects": {
                "evidence_content": "KEPT",
                "canonical_versions": "NAMED_VERSION_CLOSED_RECORDED_TIME_ONLY",
                "derived_results": "IDENTIFIED_NOT_INVALIDATED",
            },
            "retracted_version_id": str(retracted_id),
            "successor_version_id": str(successor_id),
            "change_id": str(change_id),
            "review_decision_id": str(review_decision_id),
            "affected_derived_ids": [
                str(v) for v in await self._store.derived_from(retracted_id, context.scope)
            ],
        }
        validate_event(event)
        request = LifecycleRecordRequest(
            uuid4(), *context.scope, "reviewed canonical retraction", event, ()
        )
        await self._store.insert_lifecycle(
            request,
            commit_id=commit_id,
            actor_id=context.principal_id,
            authorization_ref=f"decision:{context.decision_id}",
            stage="RECORDED",
            at=now,
        )
        return request.record_id
