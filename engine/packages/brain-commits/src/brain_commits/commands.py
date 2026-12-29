"""Verified operator commands (F0018-S0001, S0008): one capability, one transaction, one
receipt. Actor, authority and time come from the server, never from the request file."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from brain_contracts.schema_runtime import ContractError, ContractRef, validate_contract
from brain_domain.commits import (
    ApplicabilityKey,
    Disposition,
    EffectiveInterval,
    LifecycleRecordRequest,
    OperatorAction,
    OperatorReceipt,
    OperatorRefused,
    PolicyVersionRef,
    SemanticEventType,
    SourceAttestation,
    SourceFamily,
    SourcePolicyRelease,
    SourcePolicyRule,
    Tombstone,
    TombstoneKind,
    VerifiedOperatorContext,
)
from brain_domain.fact_values import jcs
from brain_domain.principal import Principal

from brain_commits.lifecycle import REQUIRED_ACTION, LifecycleRecorder, lifecycle_kind
from brain_commits.policy import SourceAuthorityPolicyService
from brain_commits.ports import OperatorStore


@dataclass(frozen=True, slots=True)
class _Command:
    action: OperatorAction
    event_type: SemanticEventType


COMMANDS: Mapping[str, _Command | None] = {
    "release-policy": _Command(
        OperatorAction.RELEASE_SOURCE_POLICY, SemanticEventType.SOURCE_POLICY_RELEASED
    ),
    "activate-policy": _Command(
        OperatorAction.ACTIVATE_SOURCE_POLICY, SemanticEventType.SOURCE_POLICY_ACTIVATED
    ),
    "deactivate-policy": _Command(
        OperatorAction.ACTIVATE_SOURCE_POLICY, SemanticEventType.SOURCE_POLICY_DEACTIVATED
    ),
    "attest-source": _Command(OperatorAction.ATTEST_SOURCE, SemanticEventType.SOURCE_ATTESTED),
    "revoke-attestation": _Command(
        OperatorAction.REVOKE_ATTESTATION, SemanticEventType.SOURCE_ATTESTATION_REVOKED
    ),
    "bind-context": _Command(
        OperatorAction.BIND_COMMIT_CONTEXT, SemanticEventType.COMMIT_CONTEXT_BOUND
    ),
    # The event inside the payload selects the capability.
    "record-lifecycle": None,
}


def _command(operation: str, payload: Mapping[str, Any]) -> _Command:
    fixed = COMMANDS[operation]
    if fixed is not None:
        return fixed
    return _Command(
        REQUIRED_ACTION[lifecycle_kind(payload["event"])], SemanticEventType.LIFECYCLE_RECORDED
    )


def _target(operation: str, payload: Mapping[str, Any]) -> UUID | None:
    """The one target a narrowed capability may name. None needs a capability for the
    whole knowledge base."""
    match operation:
        case "release-policy":
            return UUID(payload["policy_id"])
        case "activate-policy" | "deactivate-policy":
            policy_id = payload["release"]["policy_id"]
            replaced = payload.get("expected_active")
            # Activation also deactivates what it replaces. A grant for one policy does not
            # cover the release of another.
            if replaced and replaced["policy_id"] != policy_id:
                return None
            return UUID(policy_id)
        case "attest-source":
            return UUID(payload["document_version_id"])
        case "revoke-attestation":
            return UUID(payload["attestation_id"])
        case "bind-context":
            return UUID(payload["slot_id"])
    event = payload["event"]
    if "deletion_record_id" in event:
        # The caller chooses the record ID; what the command denies is the tombstones.
        targets = [UUID(t["target_id"]) for t in payload["tombstones"]]
        return targets[0] if len(targets) == 1 else None
    for field in ("document_version_id", "grant_id"):
        if field in event:
            return UUID(event[field])
    raise OperatorRefused("invalid_request")  # pragma: no cover - the vocabulary is closed


def _instant(raw: str | None) -> datetime | None:
    return datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw is not None else None


def _ref(raw: Mapping[str, Any]) -> PolicyVersionRef:
    return PolicyVersionRef(UUID(raw["policy_id"]), raw["version"])


class OperatorCommandRunner:
    def __init__(self, store: OperatorStore, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock
        self._policy = SourceAuthorityPolicyService(store, clock)
        self._lifecycle = LifecycleRecorder(store, clock)

    async def run(
        self, principal: Principal, request: Mapping[str, Any], *, trace_id: str
    ) -> OperatorReceipt:
        """Validate, authorize, reserve the command key, then write everything once.
        Any refusal leaves no effect and no reserved key."""
        try:
            validate_contract(
                ContractRef("operator-command-v1", "1"), dict(request), profile="portable-json/v1"
            )
        except ContractError:
            raise OperatorRefused("invalid_request") from None
        operation, payload = request["operation"], request["payload"]
        command = _command(operation, payload)
        scope = (UUID(payload["tenant_id"]), UUID(payload["knowledge_base_id"]))
        try:
            held = await self._store.lock_capability(
                principal.id, scope, command.action, _target(operation, payload), self._clock()
            )
            if held is None:
                await self._store.rollback()
                await self._store.audit_denial(
                    principal.id, scope, command.action, operation, trace_id, self._clock()
                )
                await self._store.commit()
                raise OperatorRefused("denied")
            operator = VerifiedOperatorContext(
                principal.id,
                *scope,
                command.action,
                held[0],
                held[1],
                trace_id,
                request["idempotency_key"],
            )
            receipt = await self._once(operator, operation, payload, command.event_type)
            if held[2] <= self._clock():
                raise OperatorRefused("denied")
            await self._store.commit()
            return receipt
        except BaseException:
            await self._store.rollback()
            raise

    async def _once(
        self,
        operator: VerifiedOperatorContext,
        operation: str,
        payload: Mapping[str, Any],
        event_type: SemanticEventType,
    ) -> OperatorReceipt:
        stored = jcs(dict(payload))
        known = await self._store.reserved_command(operator, operation)
        if known is not None:
            if known[0] != stored:
                raise OperatorRefused("idempotency_payload_mismatch")
            return OperatorReceipt(known[1].record_id, known[1].event_id, "REPLAYED")
        now = self._clock()
        commit_id, event_id = await self._store.register_command(operator, event_type, now)
        records = await self._apply(operator, operation, payload, commit_id)
        await self._store.finish_command(
            operator,
            operation,
            stored,
            commit_id=commit_id,
            event_id=event_id,
            record_id=records[-1],
            ref_ids=records,
            event_type=event_type,
            approval_ref=payload.get("approval_ref") or f"capability:{operator.capability_id}",
            at=now,
        )
        return OperatorReceipt(records[-1], event_id, "RECORDED")

    async def _apply(
        self,
        operator: VerifiedOperatorContext,
        operation: str,
        payload: Mapping[str, Any],
        commit_id: UUID,
    ) -> tuple[UUID, ...]:
        scope = (operator.tenant_id, operator.knowledge_base_id)
        match operation:
            case "release-policy":
                release = SourcePolicyRelease(
                    PolicyVersionRef(UUID(payload["policy_id"]), payload["version"]),
                    ApplicabilityKey(
                        *scope, payload["domain"], payload["predicate_key"], payload["context_key"]
                    ),
                    EffectiveInterval(
                        _instant(payload["effective"]["from"]), _instant(payload["effective"]["to"])
                    ),
                    tuple(
                        SourcePolicyRule(
                            r["rule_id"],
                            SourceFamily(r["source_family"]),
                            Disposition(r["disposition"]),
                        )
                        for r in payload["rules"]
                    ),
                    payload["approval_ref"],
                )
                return (await self._policy.release(operator, release),)
            case "activate-policy":
                expected = payload["expected_active"]
                return await self._policy.activate(
                    operator,
                    _ref(payload["release"]),
                    expected_active=_ref(expected) if expected else None,
                    approval_ref=payload["approval_ref"],
                )
            case "deactivate-policy":
                return (
                    await self._policy.deactivate(
                        operator,
                        _ref(payload["release"]),
                        reason=payload["reason"],
                        approval_ref=payload["approval_ref"],
                    ),
                )
            case "attest-source":
                attestation = SourceAttestation(
                    UUID(payload["attestation_id"]),
                    *scope,
                    UUID(payload["document_version_id"]),
                    SourceFamily(payload["source_family"]),
                    payload["context_key"],
                    payload["approval_ref"],
                )
                return (await self._policy.attest(operator, attestation),)
            case "revoke-attestation":
                return (
                    await self._policy.revoke_attestation(
                        operator,
                        UUID(payload["attestation_id"]),
                        reason=payload["reason"],
                        approval_ref=payload["approval_ref"],
                    ),
                )
            case "bind-context":
                return (
                    await self._policy.bind_context(
                        operator,
                        UUID(payload["slot_id"]),
                        payload["context_key"],
                        UUID(payload["attestation_id"]),
                        approval_ref=payload["approval_ref"],
                    ),
                )
        request = LifecycleRecordRequest(
            UUID(payload["record_id"]),
            *scope,
            payload["reason"],
            payload["event"],
            tuple(
                Tombstone(
                    UUID(t["tombstone_id"]), TombstoneKind(t["target_kind"]), UUID(t["target_id"])
                )
                for t in payload["tombstones"]
            ),
        )
        return (await self._lifecycle.record(operator, request, commit_id=commit_id),)
