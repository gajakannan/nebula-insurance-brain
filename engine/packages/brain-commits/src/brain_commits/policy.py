"""Source policy: the exact evaluator and the operator's policy service (F0018-S0001).

The evaluator is pure. It never ranks releases, rules or documents: more than one
answer is a conflict for a person, not a precedence decision.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from brain_domain.commits import (
    CommitReason,
    CommitRefused,
    Disposition,
    EffectiveInterval,
    OperatorRefused,
    PolicyVersionRef,
    SourceAttestation,
    SourcePolicyRelease,
    SourcePolicySelection,
    VerifiedOperatorContext,
)

from brain_commits.ports import CitedDocument, SourceAuthority, SourcePolicyStore, Statement


def applicable_release(
    releases: Sequence[SourcePolicyRelease], interval: EffectiveInterval | None
) -> SourcePolicyRelease | None:
    """The active release that covers the whole interval. Without an interval (only a
    person can place the proposal) a single active release applies provisionally; the
    commit itself then refuses."""
    covering = [
        r for r in releases if interval is None or r.effective.covers(interval.start, interval.end)
    ]
    if len(covering) > 1:
        raise CommitRefused(CommitReason.SOURCE_AUTHORITY_CONFLICT.value)
    return covering[0] if covering else None


def select_source(
    authority: SourceAuthority,
    release: SourcePolicyRelease | None,
    documents: Sequence[CitedDocument],
    *,
    allow_withdrawn: bool = False,
) -> SourcePolicySelection:
    """Refusals in the order of the refusal taxonomy. `allow_withdrawn` is only for a
    reviewed retraction, which must be able to leave a withdrawn source behind."""
    if authority.context is None or release is None or not documents:
        raise CommitRefused(CommitReason.SOURCE_AUTHORITY_NO_RULE.value)
    rules = {rule.source_family: rule for rule in release.rules}
    attested = {
        d.document_version_id: authority.attestations.get(d.document_version_id) for d in documents
    }

    def citing(selected: Sequence[UUID]) -> tuple[UUID, ...]:
        return tuple(
            sorted(
                {
                    a
                    for d in documents
                    if d.document_version_id in selected
                    for a in d.assertion_ids
                },
                key=str,
            )
        )

    unruled = [d for d, a in attested.items() if a is not None and a.source_family not in rules]
    if unruled:
        raise CommitRefused(
            CommitReason.SOURCE_AUTHORITY_NO_RULE.value, assertion_ids=citing(unruled)
        )
    missing = [d for d, a in attested.items() if a is None]
    if missing:
        raise CommitRefused(
            CommitReason.SOURCE_ATTESTATION_REQUIRED.value, assertion_ids=citing(missing)
        )
    withdrawn = [d for d in attested if d in authority.withdrawn]
    if withdrawn and not allow_withdrawn:
        raise CommitRefused(CommitReason.SOURCE_WITHDRAWN.value, assertion_ids=citing(withdrawn))

    applied = {d: rules[a.source_family] for d, a in attested.items() if a is not None}
    if len({rule.disposition for rule in applied.values()}) > 1:
        raise CommitRefused(CommitReason.SOURCE_AUTHORITY_CONFLICT.value)
    if any(rule.disposition is not Disposition.AUTHORITATIVE for rule in applied.values()):
        raise CommitRefused(CommitReason.SOURCE_NOT_AUTHORITATIVE.value)
    return SourcePolicySelection(
        policy_id=release.ref.policy_id,
        version=release.ref.version,
        # Several families may support one identical answer; the attestations name each.
        rule_id=min(rule.rule_id for rule in applied.values()),
        attestation_ids=tuple(
            sorted((a.attestation_id for a in attested.values() if a is not None), key=str)
        ),
        disposition="AUTHORITATIVE",
    )


def require_support(
    predicate: str,
    proposed: Mapping[str, Any],
    stated: Sequence[tuple[Statement, Mapping[str, Any] | None]],
    *,
    required: bool = True,
) -> None:
    """An answer needs a cited assertion that states it, and no cited assertion may state
    anything else. `stated` pairs each one with its answer in the slot's canonical form,
    None when it has no such form. Names and qualifiers are never mapped and values never
    guessed: a person or a released mapping has to do that. `required` is False only for a
    reviewed missing answer and for a result of a registered derivation rule."""
    if required and not stated:
        raise CommitRefused(CommitReason.ASSERTION_INELIGIBLE.value)
    unrelated = [s.assertion_id for s, _ in stated if s.predicate != predicate or s.qualified]
    if unrelated:
        raise CommitRefused(CommitReason.ASSERTION_INELIGIBLE.value, assertion_ids=tuple(unrelated))
    # Only NOT_FOUND and NOT_STATED rest on a search scope, so a source that says nothing
    # at all agrees with them. Text that nobody could read as an answer does not, and an
    # explicit "no" or any other state must be stated like a value.
    absent = proposed.get("state") in ("NOT_FOUND", "NOT_STATED")
    contradicting = [
        s.assertion_id
        for s, answer in stated
        if (answer != proposed if answer is not None else not absent or bool(s.value))
    ]
    if contradicting:
        raise CommitRefused(
            CommitReason.SOURCE_AUTHORITY_CONFLICT.value, assertion_ids=tuple(contradicting)
        )


class SourceAuthorityPolicyService:
    """Operator commands on releases, activation, attestations and bindings. Each runs
    inside the command transaction; the caller already locked the capability."""

    def __init__(self, store: SourcePolicyStore, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock

    @staticmethod
    def _scope(operator: VerifiedOperatorContext) -> tuple[UUID, UUID]:
        return (operator.tenant_id, operator.knowledge_base_id)

    async def _release(
        self, operator: VerifiedOperatorContext, ref: PolicyVersionRef
    ) -> SourcePolicyRelease:
        found = await self._store.release(ref, self._scope(operator))
        if found is None:
            raise OperatorRefused("not_found")
        return found

    async def release(
        self, operator: VerifiedOperatorContext, release: SourcePolicyRelease
    ) -> UUID:
        """Store an immutable approved version. Releasing never activates."""
        if (release.key.tenant_id, release.key.knowledge_base_id) != self._scope(operator):
            raise OperatorRefused("not_found")
        families = [rule.source_family for rule in release.rules]
        if len(set(families)) != len(families) or len({r.rule_id for r in release.rules}) != len(
            release.rules
        ):
            raise OperatorRefused("policy_rules_invalid")
        effective = release.effective
        if (
            effective.start is not None
            and effective.end is not None
            and effective.start >= effective.end
        ):
            raise OperatorRefused("policy_interval_invalid")
        if await self._store.release(release.ref, self._scope(operator)) is not None:
            raise OperatorRefused("policy_version_exists")
        return await self._store.insert_release(release, operator, self._clock())

    async def activate(
        self,
        operator: VerifiedOperatorContext,
        release: PolicyVersionRef,
        *,
        expected_active: PolicyVersionRef | None,
        approval_ref: str,
    ) -> tuple[UUID, ...]:
        """Append the activation, and first the deactivation of the version it replaces.
        Returns the new selection rows, the activation last."""
        target = await self._release(operator, release)
        await self._store.lock_key(target.key)
        active = await self._store.active_releases(target.key)
        now = self._clock()
        rows: list[UUID] = []
        replaced = next((r for r in active if r.ref == expected_active), None)
        if (expected_active is not None and replaced is None) or any(
            r.ref == target.ref for r in active
        ):
            raise OperatorRefused("policy_activation_stale")
        remaining = [r for r in active if r is not replaced]
        if any(r.effective.overlaps(target.effective) for r in remaining):
            raise OperatorRefused("policy_activation_conflict")
        if replaced is not None:
            rows.append(
                await self._store.select_release(
                    replaced,
                    operator,
                    activate=False,
                    reason="replaced",
                    approval_ref=approval_ref,
                    at=now,
                )
            )
        rows.append(
            await self._store.select_release(
                target, operator, activate=True, reason=None, approval_ref=approval_ref, at=now
            )
        )
        return tuple(rows)

    async def deactivate(
        self,
        operator: VerifiedOperatorContext,
        release: PolicyVersionRef,
        *,
        reason: str,
        approval_ref: str,
    ) -> UUID:
        target = await self._release(operator, release)
        await self._store.lock_key(target.key)
        if all(r.ref != target.ref for r in await self._store.active_releases(target.key)):
            raise OperatorRefused("policy_activation_stale")
        return await self._store.select_release(
            target,
            operator,
            activate=False,
            reason=reason,
            approval_ref=approval_ref,
            at=self._clock(),
        )

    async def attest(self, operator: VerifiedOperatorContext, source: SourceAttestation) -> UUID:
        """Attest one exact document version. A current attestation of the same version
        and context is superseded, never rewritten."""
        scope = self._scope(operator)
        if (source.tenant_id, source.knowledge_base_id) != scope or not (
            await self._store.lock_source(source.document_version_id, scope)
        ):
            raise OperatorRefused("not_found")
        if await self._store.attestation(source.attestation_id, scope) is not None:
            raise OperatorRefused("attestation_exists")
        now = self._clock()
        previous = await self._store.current_attestation(
            source.document_version_id, source.context_key, scope
        )
        await self._store.insert_attestation(source, operator, now)
        if previous is not None:
            await self._store.end_attestation(
                previous,
                operator,
                event_type="SUPERSEDED",
                reason="superseded by a new attestation",
                approval_ref=source.approval_ref,
                at=now,
            )
        return source.attestation_id

    async def _current(
        self, operator: VerifiedOperatorContext, attestation_id: UUID
    ) -> SourceAttestation:
        scope = self._scope(operator)
        found = await self._store.attestation(attestation_id, scope)
        if found is None or not await self._store.lock_source(found.document_version_id, scope):
            raise OperatorRefused("not_found")
        # Read after the lock: a concurrent revocation is visible now.
        if await self._store.attestation_ended(attestation_id):
            raise OperatorRefused("attestation_not_current")
        return found

    async def revoke_attestation(
        self,
        operator: VerifiedOperatorContext,
        attestation_id: UUID,
        *,
        reason: str,
        approval_ref: str,
    ) -> UUID:
        return await self._store.end_attestation(
            await self._current(operator, attestation_id),
            operator,
            event_type="REVOKED",
            reason=reason,
            approval_ref=approval_ref,
            at=self._clock(),
        )

    async def bind_context(
        self,
        operator: VerifiedOperatorContext,
        slot_id: UUID,
        context_key: str,
        attestation_id: UUID,
        *,
        approval_ref: str,
    ) -> UUID:
        attestation = await self._current(operator, attestation_id)
        if attestation.context_key != context_key:
            raise OperatorRefused("context_mismatch")
        bound = await self._store.bind_context(
            slot_id, attestation, operator, approval_ref=approval_ref, at=self._clock()
        )
        if bound is None:
            raise OperatorRefused("not_found")
        return bound
