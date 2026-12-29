"""PostgreSQL store of the verified operator commands (F0018-S0001, S0008).

Implements `brain_commits.ports.OperatorStore`. One command is one transaction: record,
registry row, outbox event, audit and receipt commit together or not at all.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from brain_commits.ports import Scope
from brain_domain.audit import AuditEvent
from brain_domain.commits import (
    ApplicabilityKey,
    LifecycleRecordRequest,
    OperatorAction,
    OperatorReceipt,
    PolicyVersionRef,
    SemanticEventType,
    SourceAttestation,
    SourcePolicyRelease,
    TombstoneKind,
    VerifiedOperatorContext,
)
from sqlalchemy import exists, func, insert, select
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from brain_persistence import commit_models as t
from brain_persistence import guarded
from brain_persistence.authx import append_audit_event
from brain_persistence.commits import (
    active_release_rows,
    advisory_lock,
    attestation_from_row,
    current_attestations,
    insert_lifecycle,
    lock_basis_keys,
    lock_policy_key,
    release_from_row,
    withdrawn_sources,
)
from brain_persistence.grants import revoke_membership
from brain_persistence.models import (
    Assertion,
    CanonicalCommitRow,
    CanonicalFactVersionRow,
    ContentArtifact,
    DocumentVersion,
    FactSlotRow,
    MembershipRow,
)
from brain_persistence.operator_capabilities import lock_capability
from brain_persistence.repositories import semantic_event_row
from brain_persistence.runtime_scope import ScopeRequest, scope_handle
from brain_persistence.tenancy import NOT_AN_AUTHORIZATION

_TARGETS: Mapping[str, Any] = {
    TombstoneKind.DOCUMENT_VERSION.value: DocumentVersion,
    TombstoneKind.CONTENT_ARTIFACT.value: ContentArtifact,
    TombstoneKind.ASSERTION.value: Assertion,
    TombstoneKind.FACT_VERSION.value: CanonicalFactVersionRow,
}


def _owned(operator: VerifiedOperatorContext) -> dict[str, UUID]:
    return {"tenant_id": operator.tenant_id, "knowledge_base_id": operator.knowledge_base_id}


def _open(session: Session, request: ScopeRequest) -> None:
    handle = scope_handle(session)
    if handle is not None:
        handle.open(session, request)


class SqlAlchemyOperatorStore:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()

    async def lock_capability(
        self,
        principal_id: UUID,
        scope: Scope,
        action: OperatorAction,
        target_id: UUID | None,
        at: datetime,
    ) -> tuple[UUID, int, datetime] | None:
        await self._session.run_sync(_open, ScopeRequest(principal_id, scope=scope))
        return await lock_capability(self._session, principal_id, scope, action, target_id, at)

    # --- releases and activation ---

    async def lock_key(self, key: ApplicabilityKey) -> None:
        await lock_policy_key(self._session, key)

    async def release(self, ref: PolicyVersionRef, scope: Scope) -> SourcePolicyRelease | None:
        r = t.source_authority_release
        row = (
            (
                await self._session.execute(
                    select(r).where(
                        r.c.policy_id == ref.policy_id,
                        r.c.version == ref.version,
                        r.c.tenant_id == scope[0],
                        r.c.knowledge_base_id == scope[1],
                    )
                )
            )
            .mappings()
            .one_or_none()
        )
        return release_from_row(row) if row is not None else None

    async def active_releases(self, key: ApplicabilityKey) -> tuple[SourcePolicyRelease, ...]:
        return tuple(release_from_row(r) for r in await active_release_rows(self._session, key))

    async def insert_release(
        self, release: SourcePolicyRelease, operator: VerifiedOperatorContext, at: datetime
    ) -> UUID:
        release_id = uuid4()
        await self._session.execute(
            insert(t.source_authority_release).values(
                id=release_id,
                **_owned(operator),
                policy_id=release.ref.policy_id,
                version=release.ref.version,
                domain=release.key.domain,
                predicate_key=release.key.predicate_key,
                context_key=release.key.context_key,
                effective=Range(release.effective.start, release.effective.end, bounds="[)"),
                rules=[
                    {
                        "rule_id": r.rule_id,
                        "source_family": r.source_family.value,
                        "disposition": r.disposition.value,
                    }
                    for r in release.rules
                ],
                approval_ref=release.approval_ref,
                approved_by=operator.principal_id,
                approved_at=at,
            )
        )
        return release_id

    async def select_release(
        self,
        release: SourcePolicyRelease,
        operator: VerifiedOperatorContext,
        *,
        activate: bool,
        reason: str | None,
        approval_ref: str,
        at: datetime,
    ) -> UUID:
        r, s = t.source_authority_release.c, t.source_authority_selection.c
        release_id = await self._session.scalar(
            select(r.id).where(
                r.policy_id == release.ref.policy_id,
                r.version == release.ref.version,
                r.tenant_id == operator.tenant_id,
                r.knowledge_base_id == operator.knowledge_base_id,
            )
        )
        key = {
            **_owned(operator),
            "domain": release.key.domain,
            "predicate_key": release.key.predicate_key,
            "context_key": release.key.context_key,
        }
        sequence = await self._session.scalar(
            select(func.coalesce(func.max(s.sequence), 0) + 1).where(
                *(s[name] == value for name, value in key.items())
            )
        )
        selection_id = uuid4()
        await self._session.execute(
            insert(t.source_authority_selection).values(
                id=selection_id,
                **key,
                release_id=release_id,
                sequence=sequence,
                action="ACTIVATED" if activate else "DEACTIVATED",
                reason=reason,
                approval_ref=approval_ref,
                actor_principal_id=operator.principal_id,
                selected_at=at,
            )
        )
        return selection_id

    # --- sources and contexts ---

    async def lock_source(self, document_version_id: UUID, scope: Scope) -> bool:
        await advisory_lock(self._session, "f0018-source", document_version_id)
        return await self._in_scope(DocumentVersion, document_version_id, scope)

    async def _in_scope(self, model: Any, record_id: UUID, scope: Scope) -> bool:
        found = await self._session.scalar(
            select(model.id).where(
                model.id == record_id,
                model.tenant_id == scope[0],
                model.knowledge_base_id == scope[1],
            )
        )
        return found is not None

    async def current_attestation(
        self, document_version_id: UUID, context_key: str, scope: Scope
    ) -> SourceAttestation | None:
        found = await current_attestations(self._session, [document_version_id], context_key, scope)
        return found.get(document_version_id)

    async def attestation(self, attestation_id: UUID, scope: Scope) -> SourceAttestation | None:
        a = t.source_attestation
        row = (
            (
                await self._session.execute(
                    select(a).where(
                        a.c.id == attestation_id,
                        a.c.tenant_id == scope[0],
                        a.c.knowledge_base_id == scope[1],
                    )
                )
            )
            .mappings()
            .one_or_none()
        )
        return attestation_from_row(row) if row is not None else None

    async def attestation_ended(self, attestation_id: UUID) -> bool:
        return bool(
            await self._session.scalar(
                select(
                    exists().where(t.source_attestation_event.c.attestation_id == attestation_id)
                )
            )
        )

    async def insert_attestation(
        self, attestation: SourceAttestation, operator: VerifiedOperatorContext, at: datetime
    ) -> None:
        await self._session.execute(
            insert(t.source_attestation).values(
                id=attestation.attestation_id,
                **_owned(operator),
                document_version_id=attestation.document_version_id,
                source_family=attestation.source_family.value,
                context_key=attestation.context_key,
                approval_ref=attestation.approval_ref,
                actor_principal_id=operator.principal_id,
                attested_at=at,
            )
        )

    async def end_attestation(
        self,
        attestation: SourceAttestation,
        operator: VerifiedOperatorContext,
        *,
        event_type: str,
        reason: str,
        approval_ref: str,
        at: datetime,
    ) -> UUID:
        event_id = uuid4()
        await self._session.execute(
            insert(t.source_attestation_event).values(
                id=event_id,
                **_owned(operator),
                attestation_id=attestation.attestation_id,
                event_type=event_type,
                reason=reason,
                approval_ref=approval_ref,
                actor_principal_id=operator.principal_id,
                occurred_at=at,
            )
        )
        return event_id

    async def bind_context(
        self,
        slot_id: UUID,
        attestation: SourceAttestation,
        operator: VerifiedOperatorContext,
        *,
        approval_ref: str,
        at: datetime,
    ) -> UUID | None:
        scope = (operator.tenant_id, operator.knowledge_base_id)
        await advisory_lock(self._session, "f0018-context", slot_id)
        if not await self._in_scope(FactSlotRow, slot_id, scope):
            return None
        c = t.commit_context.c
        revision = await self._session.scalar(
            select(func.coalesce(func.max(c.revision), 0) + 1).where(c.slot_id == slot_id)
        )
        context_id = uuid4()
        await self._session.execute(
            insert(t.commit_context).values(
                id=context_id,
                **_owned(operator),
                slot_id=slot_id,
                context_key=attestation.context_key,
                revision=revision,
                attestation_id=attestation.attestation_id,
                approval_ref=approval_ref,
                actor_principal_id=operator.principal_id,
                bound_at=at,
            )
        )
        return context_id

    # --- lifecycle ---

    async def is_withdrawn(self, document_version_id: UUID, scope: Scope) -> bool:
        return bool(await withdrawn_sources(self._session, [document_version_id], scope))

    async def revoke_grant(
        self,
        principal_id: UUID,
        grant_id: UUID,
        scope: Scope,
        *,
        operator_id: UUID,
        approval_ref: str,
        at: datetime,
    ) -> bool:
        m = MembershipRow
        current = await self._session.scalar(
            select(m.id).where(
                m.id == grant_id,
                m.principal_id == principal_id,
                m.tenant_id == scope[0],
                m.knowledge_base_id == scope[1],
                m.revoked_at.is_(None),
            )
        )
        if current is None:
            return False
        if await self._session.run_sync(scope_handle) is not None:
            return (
                await self._session.run_sync(
                    guarded.revoke_membership, grant_id, principal_id, approval_ref, at
                )
                is not None
            )
        await self._session.run_sync(
            lambda session: revoke_membership(
                session, grant_id, operator_id=operator_id, approval_ref=approval_ref, at=at
            )
        )
        return True

    async def lock_targets(self, targets: Sequence[tuple[str, UUID]], scope: Scope) -> None:
        ids = {kind: {i for k, i in targets if k == kind.value} for kind in TombstoneKind}
        documents = set(ids[TombstoneKind.DOCUMENT_VERSION])
        slots: set[UUID] = set()
        for found, column, model, wanted in (
            (
                documents,
                ContentArtifact.document_version_id,
                ContentArtifact,
                ids[TombstoneKind.CONTENT_ARTIFACT],
            ),
            (
                slots,
                CanonicalFactVersionRow.slot_id,
                CanonicalFactVersionRow,
                ids[TombstoneKind.FACT_VERSION],
            ),
        ):
            if wanted:
                found.update(
                    await self._session.scalars(
                        select(column).where(
                            model.id.in_(wanted),
                            model.tenant_id == scope[0],
                            model.knowledge_base_id == scope[1],
                        )
                    )
                )
        await lock_basis_keys(
            self._session, documents, ids[TombstoneKind.ASSERTION], slots, shared=False
        )

    async def tombstone_target_exists(self, kind: str, target_id: UUID, scope: Scope) -> bool:
        """An existing target in scope that has no tombstone yet."""
        s = t.source_tombstone.c
        await advisory_lock(self._session, "f0018-tombstone", kind, target_id)
        if not await self._in_scope(_TARGETS[kind], target_id, scope):
            return False
        return not await self._session.scalar(
            select(exists().where(s.target_kind == kind, s.target_id == target_id))
        )

    async def insert_lifecycle(
        self,
        request: LifecycleRecordRequest,
        *,
        commit_id: UUID,
        actor_id: UUID,
        authorization_ref: str,
        stage: str,
        at: datetime,
    ) -> None:
        await insert_lifecycle(
            self._session,
            request,
            commit_id=commit_id,
            actor_id=actor_id,
            authorization_ref=authorization_ref,
            stage=stage,
            at=at,
        )

    async def lifecycle_records(self, scope: Scope) -> tuple[Mapping[str, Any], ...]:
        record, tomb = t.lifecycle_record, t.source_tombstone
        stones: dict[UUID, list[dict[str, str]]] = {}
        for row in (
            await self._session.execute(
                select(tomb)
                .where(tomb.c.tenant_id == scope[0], tomb.c.knowledge_base_id == scope[1])
                .order_by(tomb.c.id)
            )
        ).mappings():
            stones.setdefault(row["lifecycle_record_id"], []).append(
                {
                    "tombstone_id": str(row["id"]),
                    "target_kind": row["target_kind"],
                    "target_id": str(row["target_id"]),
                }
            )
        rows = (
            await self._session.execute(
                select(record)
                .where(record.c.tenant_id == scope[0], record.c.knowledge_base_id == scope[1])
                .order_by(record.c.recorded_at, record.c.id)
            )
        ).mappings()
        return tuple(
            {
                "contract": "lifecycle-record/v1",
                "record_id": str(row["id"]),
                "tenant_id": str(row["tenant_id"]),
                "knowledge_base_id": str(row["knowledge_base_id"]),
                "actor_principal_id": str(row["actor_principal_id"]),
                "authorization_ref": row["authorization_ref"],
                "reason": row["reason"],
                "recorded_at": row["recorded_at"].astimezone(UTC).isoformat(),
                "stage": row["stage"],
                "event": row["event"],
                "tombstones": stones.get(row["id"], []),
            }
            for row in rows
        )

    # --- the command itself ---

    async def reserved_command(
        self, operator: VerifiedOperatorContext, operation: str
    ) -> tuple[bytes, OperatorReceipt] | None:
        c = t.operator_command.c
        identity = {
            **_owned(operator),
            "actor_principal_id": operator.principal_id,
            "operation": operation,
            "idempotency_key": operator.idempotency_key,
        }
        await advisory_lock(self._session, "f0018-command", *identity.values())
        row = (
            await self._session.execute(
                select(c.payload, c.record_id, c.event_id).where(
                    *(c[name] == value for name, value in identity.items())
                )
            )
        ).one_or_none()
        if row is None:
            return None
        return bytes(row.payload), OperatorReceipt(row.record_id, row.event_id, "RECORDED")

    async def register_command(
        self, operator: VerifiedOperatorContext, event_type: SemanticEventType, at: datetime
    ) -> tuple[UUID, UUID]:
        commit_id = uuid4()
        self._session.add(
            CanonicalCommitRow(
                id=commit_id, **_owned(operator), authorization_decision_id=None, created_at=at
            )
        )
        await self._session.flush()
        return commit_id, uuid4()

    async def finish_command(
        self,
        operator: VerifiedOperatorContext,
        operation: str,
        payload: bytes,
        *,
        commit_id: UUID,
        event_id: UUID,
        record_id: UUID,
        ref_ids: Sequence[UUID],
        event_type: SemanticEventType,
        approval_ref: str,
        at: datetime,
    ) -> None:
        registered = await self._session.get(CanonicalCommitRow, commit_id)
        assert registered is not None
        self._session.add(
            semantic_event_row(
                registered, event_type, ref_ids=[str(r) for r in ref_ids], event_id=event_id
            )
        )
        await self._session.flush()
        digest = hashlib.sha256(payload).hexdigest()
        await self._session.execute(
            insert(t.operator_command).values(
                id=uuid4(),
                **_owned(operator),
                actor_principal_id=operator.principal_id,
                operation=operation,
                idempotency_key=operator.idempotency_key,
                payload=payload,
                payload_sha256=digest,
                capability_id=operator.capability_id,
                record_id=record_id,
                commit_id=commit_id,
                event_id=event_id,
                recorded_at=at,
            )
        )
        await self._audit(
            operator.principal_id,
            operation,
            record_id,
            applied=True,
            reason="applied",
            revision=operator.capability_revision,
            trace_id=operator.trace_id,
            at=at,
            payload={
                "action": operator.action.value,
                "capability_id": str(operator.capability_id),
                "approval_ref": approval_ref,
                "event_id": str(event_id),
                "input_digest": digest,
                "tenant_id": str(operator.tenant_id),
                "knowledge_base_id": str(operator.knowledge_base_id),
            },
        )

    async def audit_denial(
        self,
        principal_id: UUID,
        scope: Scope,
        action: OperatorAction,
        operation: str,
        trace_id: str,
        at: datetime,
    ) -> None:
        await self._audit(
            principal_id,
            operation,
            scope[1],
            applied=False,
            reason="policy_denied",
            revision=1,
            trace_id=trace_id,
            at=at,
            payload={"action": action.value},
        )

    async def _audit(
        self,
        principal_id: UUID,
        operation: str,
        resource_id: UUID,
        *,
        applied: bool,
        reason: str,
        revision: int,
        trace_id: str,
        at: datetime,
        payload: dict[str, Any],
    ) -> None:
        event = AuditEvent(
            id=uuid4(),
            occurred_at=at,
            actor_principal_id=principal_id,
            delegate_principal_id=None,
            resource_type="operator_command",
            resource_id=resource_id,
            action=operation,
            decision=applied,
            reason_code=reason,
            policy_hash=NOT_AN_AUTHORIZATION,
            grant_revision=revision,
            trace_id=trace_id,
            event_type="operator_command",
            operation_outcome="succeeded" if applied else "denied",
            payload=payload,
        )
        await self._session.run_sync(lambda session: append_audit_event(session, event))
