from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from brain_contracts.schema_runtime import ContractRef, validate_contract
from brain_domain.assertions import SourceAccessProof
from brain_domain.fact_answers import FactAnswerRejected
from brain_domain.facts import (
    ChangeReason,
    CommitProposal,
    CommitResult,
    FactVersion,
    ReviewDecisionFacts,
)
from brain_domain.temporal import (
    UNANCHORED_BASES,
    Bound,
    DocumentDate,
    EndState,
    TemporalKind,
    TemporalProposal,
    TemporalReason,
    TemporalRejected,
    VersionTemporal,
)

from brain_temporal.attestation import (
    Attestation,
    Placement,
    check_expected,
    derive_attestation,
    ordered_refs,
    place,
)
from brain_temporal.bounds import (
    eternal_shape_ok,
    parse_commit_temporal,
    parse_expected_attestation,
    period_end,
    zone_info,
)
from brain_temporal.change_policy import Allow, PolicyInput, evaluate
from brain_temporal.ranges import TimeRange, split_remainder


class FactSlotNotFound(Exception):
    pass


DisclosureCheck = Callable[[tuple[FactVersion, ...]], Awaitable[None]]
"""Verifies, before any effect, that the caller may read the attesting documents of
predecessors whose dates the commit response will return (SEC-F8-NEW-01). It raises
to refuse the commit."""


def returns_attestation(temporal: VersionTemporal | None) -> bool:
    return temporal is not None and any(
        (temporal.attested_from, temporal.attested_through, temporal.attested_to)
    )


class AcceptanceRefused(Exception):
    """A persistent commit without a coordinator acceptance. Always an internal fault."""


class StaleVersionError(Exception):
    """`expected_current_version_id` no longer matches the slot's current
    version(s) — the optimistic half of F0001-S0005's concurrency proof."""


class LegacyTemporalUnsupported(Exception):
    """A `fact-temporal/v1` block was sent to a legacy pilot slot, which keeps
    the pilot request shape (ADR-0078 D1). The API maps this to a 400."""


class CommitAnswerPolicy(Protocol):
    """F0007 hook (ADR-0077 D5). Returns the canonical value to store for an
    identity-v1 slot, or `None` for a legacy pilot slot, whose value is used
    unchanged. Raises `brain_domain.fact_answers.FactAnswerRejected` to refuse the
    commit before any effect."""

    async def canonical_value(
        self,
        slot_id: UUID,
        value: Mapping[str, Any],
        *,
        authorized_scope: tuple[UUID, UUID],
    ) -> Mapping[str, Any] | None: ...

    # F0012 (G0-7), optional: `temporal_kind(slot_id, *, authorized_scope)` returns
    # the kind of the slot's pinned predicate contract. Without it, STATE.


@dataclass(frozen=True, slots=True)
class AcceptanceProof:
    """F0018: the coordinator's evidence that this exact attempt was authorized in the
    current transaction. The type is only a misuse guard; the repository verifies the
    linkage against stored rows before any insert."""

    attempt_id: UUID
    authorization_decision_id: UUID
    tenant_id: UUID
    knowledge_base_id: UUID
    slot_id: UUID


class FactCommitRepository(Protocol):
    async def verify_acceptance(self, proof: AcceptanceProof) -> None:
        """Refuse (`AcceptanceRefused`) unless the attempt and its allowed commit
        decision were both recorded in the current transaction for this slot."""
        ...

    async def require_commit_sources(
        self,
        *,
        evidence_refs: tuple[UUID, ...],
        review_decision_id: UUID | None,
        authorized_scope: tuple[UUID, UUID],
        closes_existing: bool,
        source_access: SourceAccessProof | None,
    ) -> None:
        """Refuse ineligible or unauthorized attributable sources before effects."""
        ...

    async def resolve_review_decision(
        self,
        decision_id: UUID,
        *,
        slot_id: UUID,
        authorized_scope: tuple[UUID, UUID],
    ) -> ReviewDecisionFacts | None:
        """F0010 (ADR-0083 D2 steps 1-3): the decision's action and corrected value, or
        None when it does not resolve inside the commit's unit of work, tenant and
        knowledge base, has no recorded reviewer, is stale, or does not target this
        slot through its recorded assertion or version linkage."""
        ...

    async def lock_slot(self, slot_id: UUID) -> tuple[UUID, UUID] | None:
        """`SELECT ... FOR UPDATE` the slot; returns `(tenant_id, knowledge_base_id)`,
        or `None` if the slot does not exist. Serializes concurrent commits on the
        same slot (F0001-S0005 logic flow step 2)."""
        ...

    async def slot_identity_version(self, slot_id: UUID) -> int | None:
        """F0007 `identity_version` of the slot: 1, or None for a legacy pilot slot.
        F0008 binds the temporal contract to it (ADR-0078 D1)."""
        ...

    async def evidence_document_dates(
        self, refs: tuple[UUID, ...], *, authorized_scope: tuple[UUID, UUID]
    ) -> Mapping[UUID, DocumentDate | None]:
        """For each evidence ref, the current F0004 date selection of its document
        version, or None when that document is undated (ADR-0078 D4)."""
        ...

    async def current_versions(self, slot_id: UUID) -> tuple[FactVersion, ...]:
        """Rows with `recorded.end IS NULL` — the currently-visible versions."""
        ...

    async def close_recorded(self, version_id: UUID, at: datetime) -> None: ...

    async def insert_version(
        self,
        *,
        version_id: UUID,
        slot_id: UUID,
        tenant_id: UUID,
        knowledge_base_id: UUID,
        value: dict,
        valid: TimeRange,
        recorded: TimeRange,
        change_reason: ChangeReason | None,
        evidence_refs: tuple[UUID, ...],
        review_decision_id: UUID | None,
        commit_id: UUID,
        source_received_at: datetime,
        artifact_created_at: datetime,
        assertion_created_at: datetime,
        canonical_accepted_at: datetime,
        temporal: VersionTemporal | None = None,
        split_of_version_id: UUID | None = None,
        ending_evidence_refs: tuple[UUID, ...] = (),
    ) -> None: ...

    async def insert_change(
        self,
        *,
        reason: ChangeReason,
        from_version_id: UUID | None,
        to_version_id: UUID,
        tenant_id: UUID,
        knowledge_base_id: UUID,
    ) -> None: ...

    async def register_commit(
        self,
        *,
        commit_id: UUID,
        tenant_id: UUID,
        knowledge_base_id: UUID,
        authorization_decision_id: UUID | None,
        at: datetime,
    ) -> None: ...

    async def write_outbox(self, commit_id: UUID, payload: dict) -> None: ...


def _range(version: FactVersion) -> TimeRange:
    return TimeRange(version.valid_start, version.valid_end)


def _state(value: Mapping[str, Any]) -> str | None:
    state = value.get("state")
    return state if isinstance(state, str) else None


def is_reviewed_missing(reason: ChangeReason | None, value: Mapping[str, Any]) -> bool:
    """A reviewed change to a missing answer: it asserts nothing positive, cites no
    evidence and names its review decision (ADR-0083 D3)."""
    return reason is ChangeReason.RETRACTED or (
        reason is ChangeReason.CORRECTED and _state(value) in ("NOT_STATED", "NOT_FOUND")
    )


def _same_answer(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    return dict(a) == dict(b)


def _one_period(placement: Placement) -> bool:
    """An EVENT spans exactly one granularity period of its start (ADR-0078 D10)."""
    start, end = placement.start, placement.end
    return (
        placement.end_state is EndState.BOUNDED
        and end is not None
        and end.granularity == start.granularity
        and end.instant == period_end(start.instant, start.granularity, start.zone)
    )


@dataclass(frozen=True, slots=True)
class _Write:
    """One planned remainder row."""

    valid: TimeRange
    temporal: VersionTemporal | None


class CanonicalCommitService:
    """Master blueprint section 109.2, one transaction (F0001-S0005, F0008).

    F0002: authorization is not performed here. The caller runs `commit` as the
    operation of `AuthorizationExecution.mutate`, which has already locked current
    authority and the slot's security metadata inside the same unit of work. The
    fact rows, `canonical_fact_change`, the commit ownership row, `outbox_event`
    and the durable authorization decision then commit or roll back together.
    This service never commits the transaction itself. It still re-checks that
    the slot it locks belongs to the scope that was authorized (defense in depth).

    F0008: an identity-v1 slot takes the `fact-temporal/v1` path (ADR-0078). A
    legacy pilot slot keeps the pilot path, with the remainder fix that S0003 AC3
    requires."""

    def __init__(
        self,
        repository: FactCommitRepository,
        *,
        clock: Callable[[], datetime] | None = None,
        answer_policy: CommitAnswerPolicy | None = None,
    ) -> None:
        self._repository = repository
        self._clock = clock or (lambda: datetime.now(UTC))
        self._answer_policy = answer_policy

    async def commit(
        self,
        proposal: CommitProposal,
        *,
        authorized_scope: tuple[UUID, UUID],
        authorization_decision_id: UUID | None,
        acceptance_proof: AcceptanceProof,
        source_access: SourceAccessProof | None = None,
        disclosure_check: DisclosureCheck | None = None,
    ) -> CommitResult:
        locked = await self._repository.lock_slot(proposal.slot_id)
        if locked is None or locked != authorized_scope:
            raise FactSlotNotFound(str(proposal.slot_id))
        if (
            acceptance_proof.slot_id != proposal.slot_id
            or acceptance_proof.authorization_decision_id != authorization_decision_id
            or (acceptance_proof.tenant_id, acceptance_proof.knowledge_base_id) != locked
        ):
            raise AcceptanceRefused("acceptance does not match the commit")
        await self._repository.verify_acceptance(acceptance_proof)
        identity = await self._repository.slot_identity_version(proposal.slot_id)
        if identity is None:
            return await self._commit_legacy(
                proposal,
                scope=locked,
                authorization_decision_id=authorization_decision_id,
                source_access=source_access,
            )
        return await self._commit_v1(
            proposal,
            scope=locked,
            authorization_decision_id=authorization_decision_id,
            source_access=source_access,
            disclosure_check=disclosure_check,
        )

    async def preflight(
        self,
        proposal: CommitProposal,
        *,
        authorized_scope: tuple[UUID, UUID],
        source_access: SourceAccessProof | None = None,
        check_sources: bool = True,
    ) -> TimeRange | None:
        """F0018: the valid time a source policy must cover, before any effect.

        Raises the shipped refusal for a malformed shape or answer and for an
        ineligible source, so invalid content never becomes a review task. Returns
        None when only a person can place it (`start_unattested`,
        `attestation_mismatch`); `commit` then raises that refusal itself. An end that
        is OPEN or UNKNOWN is unbounded: a finite policy must not cover it."""
        identity = await self._repository.slot_identity_version(proposal.slot_id)
        if identity is None:
            if proposal.temporal is not None:
                raise LegacyTemporalUnsupported(str(proposal.slot_id))
            if proposal.valid_from is None:
                raise TemporalRejected(TemporalReason.TEMPORAL_FIELDS_REQUIRED)
            valid = TimeRange(proposal.valid_from, proposal.valid_to)
            await self._canonical_value(proposal, authorized_scope)
            if check_sources:
                await self._eligible(proposal, (), authorized_scope, source_access)
            return valid
        raw = proposal.temporal
        if raw is None or proposal.valid_from is not None:
            raise TemporalRejected(TemporalReason.TEMPORAL_FIELDS_REQUIRED)
        value = await self._canonical_value(proposal, authorized_scope)
        kind = await self._kind(proposal, authorized_scope)
        if kind is TemporalKind.ETERNAL:
            if not eternal_shape_ok(raw):
                raise TemporalRejected(TemporalReason.KIND_SHAPE_MISMATCH)
            if check_sources:
                await self._eligible(proposal, (), authorized_scope, source_access)
            return TimeRange(None, None)
        declared = parse_commit_temporal(raw)
        if check_sources:
            await self._eligible(
                proposal, declared.ending_evidence_refs, authorized_scope, source_access
            )
        if is_reviewed_missing(proposal.change_reason, value):
            start, end = declared.valid_from, declared.valid_to
            return TimeRange(start.instant, end.instant if end else None) if start else None
        dates = await self._repository.evidence_document_dates(
            ordered_refs(proposal.evidence_refs, declared.ending_evidence_refs),
            authorized_scope=authorized_scope,
        )
        attestation = derive_attestation(
            (dates.get(r) for r in proposal.evidence_refs),
            (dates.get(r) for r in declared.ending_evidence_refs),
        )
        try:
            check_expected(declared, attestation)
            placement = place(declared, attestation)
        except TemporalRejected as refused:
            if refused.code in (
                TemporalReason.START_UNATTESTED,
                TemporalReason.ATTESTATION_MISMATCH,
            ):
                return None
            raise
        if kind is TemporalKind.EVENT and not _one_period(placement):
            raise TemporalRejected(TemporalReason.KIND_SHAPE_MISMATCH)
        bounded = placement.end if placement.end_state is EndState.BOUNDED else None
        return TimeRange(placement.start.instant, bounded.instant if bounded else None)

    async def _eligible(
        self,
        proposal: CommitProposal,
        ending: Sequence[UUID],
        scope: tuple[UUID, UUID],
        source_access: SourceAccessProof | None,
    ) -> None:
        refs = ordered_refs(proposal.evidence_refs, ending)
        if refs:
            await self._repository.require_commit_sources(
                evidence_refs=refs,
                review_decision_id=proposal.review_decision_id,
                authorized_scope=scope,
                # `commit` repeats the check with the exact overlap.
                closes_existing=False,
                source_access=source_access,
            )

    # --- shared helpers --------------------------------------------------

    async def _canonical_value(
        self, proposal: CommitProposal, scope: tuple[UUID, UUID]
    ) -> Mapping[str, Any]:
        # F0007: identity-v1 slots store the canonical fact-answer/v1 envelope. The
        # policy runs after the lock and before any source check or effect.
        if self._answer_policy is None:
            return proposal.value
        canonical = await self._answer_policy.canonical_value(
            proposal.slot_id, proposal.value, authorized_scope=scope
        )
        return canonical if canonical is not None else proposal.value

    async def answers(
        self,
        proposal: CommitProposal,
        statements: Sequence[Mapping[str, Any]],
        *,
        authorized_scope: tuple[UUID, UUID],
    ) -> tuple[Mapping[str, Any], tuple[Mapping[str, Any] | None, ...]]:
        """The proposed answer and each cited statement in the slot's canonical form. A
        statement that is no answer for this slot gives None (F0018-S0002 AC4)."""
        proposed = await self._canonical_value(proposal, authorized_scope)
        stated: list[Mapping[str, Any] | None] = []
        for value in statements:
            try:
                stated.append(
                    await self._canonical_value(replace(proposal, value=value), authorized_scope)
                )
            except FactAnswerRejected:
                stated.append(None)
        return proposed, tuple(stated)

    async def _current(self, proposal: CommitProposal) -> tuple[FactVersion, ...]:
        current = await self._repository.current_versions(proposal.slot_id)
        expected = proposal.expected_current_version_id
        if expected is not None and expected not in {v.id for v in current}:
            raise StaleVersionError(str(expected))
        return current

    async def _remainder(
        self,
        *,
        predecessor: FactVersion,
        piece: _Write,
        proposal: CommitProposal,
        scope: tuple[UUID, UUID],
        commit_id: UUID,
        now: datetime,
        lineage: bool,
    ) -> UUID:
        """S0003 AC3: a remainder keeps its predecessor's value, evidence, review
        linkage and three source timestamps (`source_received_at`,
        `artifact_created_at`, `assertion_created_at`). Its valid cut and its
        `canonical_accepted_at`, where its recorded interval starts, are new.
        Pilot rows written before F0008 have no stored timestamps on the domain
        object, so the proposal's values are the fallback for those alone."""
        remainder_id = uuid4()
        if piece.temporal is not None:
            # Only newly constructed temporal carriers are guarded. A historical
            # legacy remainder keeps its unwrapped value and absent metadata.
            validate_contract(
                ContractRef("fact-temporal-v1", "1", "/$defs/version_temporal"),
                piece.temporal.to_json(),
                profile="native-compat/v1",
            )
        await self._repository.insert_version(
            version_id=remainder_id,
            slot_id=proposal.slot_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            value=dict(predecessor.value),
            valid=piece.valid,
            recorded=TimeRange(now, None),
            change_reason=ChangeReason.SPLIT,
            evidence_refs=predecessor.evidence_refs,
            review_decision_id=predecessor.review_decision_id,
            commit_id=commit_id,
            source_received_at=predecessor.source_received_at or proposal.source_received_at,
            artifact_created_at=predecessor.artifact_created_at or proposal.artifact_created_at,
            assertion_created_at=predecessor.assertion_created_at or proposal.assertion_created_at,
            canonical_accepted_at=now,
            temporal=piece.temporal,
            split_of_version_id=predecessor.id if lineage else None,
            ending_evidence_refs=predecessor.ending_evidence_refs,
        )
        return remainder_id

    async def _finish(
        self,
        *,
        proposal: CommitProposal,
        scope: tuple[UUID, UUID],
        commit_id: UUID,
        new_version_id: UUID,
        superseded: list[UUID],
        version_ids: list[UUID],
        now: datetime,
        temporals: dict[UUID, VersionTemporal | None] | None = None,
    ) -> CommitResult:
        reason = proposal.change_reason or ChangeReason.SUPERSEDED
        sources: list[UUID | None] = list(superseded) or [None]
        for from_id in sources:
            await self._repository.insert_change(
                reason=reason,
                from_version_id=from_id,
                to_version_id=new_version_id,
                tenant_id=scope[0],
                knowledge_base_id=scope[1],
            )
        await self._repository.write_outbox(
            commit_id,
            {
                "commit_id": str(commit_id),
                "slot_id": str(proposal.slot_id),
                "fact_version_ids": [str(v) for v in version_ids],
            },
        )
        return CommitResult(
            commit_id=commit_id,
            fact_version_ids=tuple(version_ids),
            canonical_accepted_at=now,
            version_temporals=(
                tuple((v, temporals.get(v)) for v in version_ids) if temporals is not None else ()
            ),
        )

    # --- F0010 change policy (ADR-0083) ------------------------------------

    async def _decision_inputs(
        self,
        proposal: CommitProposal,
        value: Mapping[str, Any],
        scope: tuple[UUID, UUID],
    ) -> tuple[str | None, bool, bool | None]:
        """ADR-0083 D2: `(decision_action, decision_valid, reviewed_answer_matches)`.
        The caller never supplies the reviewed value; the server derives it."""
        if proposal.review_decision_id is None:
            return None, True, None
        facts = await self._repository.resolve_review_decision(
            proposal.review_decision_id, slot_id=proposal.slot_id, authorized_scope=scope
        )
        if facts is None:
            return None, False, None
        matches: bool | None = None
        if proposal.change_reason is ChangeReason.CORRECTED:
            matches = False
            if facts.action == "CORRECT":
                reviewed = await self._reviewed_answer(proposal, facts, scope)
                if reviewed is None:
                    return facts.action, False, None
                matches = _same_answer(value, reviewed)
        return facts.action, True, matches

    async def _reviewed_answer(
        self, proposal: CommitProposal, facts: ReviewDecisionFacts, scope: tuple[UUID, UUID]
    ) -> Mapping[str, Any] | None:
        """The corrected assertion's immutable value, normalized by the same answer
        policy that canonicalizes the proposal. None: unresolvable or valueless."""
        if facts.corrected_value is None:
            return None
        if self._answer_policy is None:
            return facts.corrected_value
        try:
            return (
                await self._answer_policy.canonical_value(
                    proposal.slot_id, facts.corrected_value, authorized_scope=scope
                )
                or facts.corrected_value
            )
        except FactAnswerRejected:
            return None

    def _check_policy(
        self,
        proposal: CommitProposal,
        *,
        kind: TemporalKind,
        identity_v1: bool,
        predecessor_state: str | None,
        successor_state: str | None,
        same_range: bool,
        end_revision: bool,
        answer_changed: bool,
        decision: tuple[str | None, bool, bool | None],
    ) -> None:
        action, valid, matches = decision
        verdict = evaluate(
            PolicyInput(
                reason=proposal.change_reason,
                caller_supplied=proposal.change_reason is not None,
                temporal_kind=kind,
                identity_v1=identity_v1,
                predecessor_state=predecessor_state,
                successor_state=successor_state,
                same_range=same_range,
                end_revision=end_revision,
                answer_changed=answer_changed,
                decision_action=action,
                decision_valid=valid,
                reviewed_answer_matches=matches,
            )
        )
        if not isinstance(verdict, Allow):
            raise TemporalRejected(TemporalReason(verdict.code.value))

    # --- legacy pilot path ------------------------------------------------

    async def _commit_legacy(
        self,
        proposal: CommitProposal,
        *,
        scope: tuple[UUID, UUID],
        authorization_decision_id: UUID | None,
        source_access: SourceAccessProof | None,
    ) -> CommitResult:
        if proposal.temporal is not None:
            raise LegacyTemporalUnsupported(str(proposal.slot_id))
        if proposal.valid_from is None:
            raise TemporalRejected(TemporalReason.TEMPORAL_FIELDS_REQUIRED)
        # TimeRange.__post_init__ rejects an empty/inverted range (F0001-S0005 AC).
        new_valid = TimeRange(proposal.valid_from, proposal.valid_to)
        value = await self._canonical_value(proposal, scope)
        current = await self._current(proposal)
        # F0010: reason availability and the retraction refusal apply to legacy
        # pilot slots too; they keep the pilot shape otherwise (ADR-0083 D3).
        self._check_policy(
            proposal,
            kind=TemporalKind.STATE,
            identity_v1=False,
            predecessor_state=None,
            successor_state=_state(value),
            same_range=False,
            end_revision=False,
            answer_changed=True,
            decision=(None, True, None),
        )
        await self._repository.require_commit_sources(
            evidence_refs=proposal.evidence_refs,
            review_decision_id=proposal.review_decision_id,
            authorized_scope=scope,
            closes_existing=any(_range(v).overlaps(new_valid) for v in current),
            source_access=source_access,
        )

        now = self._clock()
        commit_id = uuid4()
        await self._repository.register_commit(
            commit_id=commit_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            authorization_decision_id=authorization_decision_id,
            at=now,
        )
        version_ids: list[UUID] = []
        superseded: list[UUID] = []
        for existing in current:
            existing_valid = _range(existing)
            if not existing_valid.overlaps(new_valid):
                continue
            await self._repository.close_recorded(existing.id, now)
            superseded.append(existing.id)
            for piece in split_remainder(existing_valid, new_valid):
                version_ids.append(
                    await self._remainder(
                        predecessor=existing,
                        piece=_Write(piece, None),
                        proposal=proposal,
                        scope=scope,
                        commit_id=commit_id,
                        now=now,
                        lineage=False,
                    )
                )

        new_version_id = uuid4()
        await self._repository.insert_version(
            version_id=new_version_id,
            slot_id=proposal.slot_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            value=dict(value),
            valid=new_valid,
            recorded=TimeRange(now, None),
            change_reason=proposal.change_reason,
            evidence_refs=proposal.evidence_refs,
            review_decision_id=proposal.review_decision_id,
            commit_id=commit_id,
            source_received_at=proposal.source_received_at,
            artifact_created_at=proposal.artifact_created_at,
            assertion_created_at=proposal.assertion_created_at,
            canonical_accepted_at=now,
        )
        version_ids.append(new_version_id)
        return await self._finish(
            proposal=proposal,
            scope=scope,
            commit_id=commit_id,
            new_version_id=new_version_id,
            superseded=superseded,
            version_ids=version_ids,
            now=now,
        )

    # --- fact-temporal/v1 path (ADR-0078) -------------------------------------

    async def _commit_v1(
        self,
        proposal: CommitProposal,
        *,
        scope: tuple[UUID, UUID],
        authorization_decision_id: UUID | None,
        source_access: SourceAccessProof | None,
        disclosure_check: DisclosureCheck | None = None,
    ) -> CommitResult:
        # Step 2: contract checks. A pilot-shaped request is refused (S0007 AC3).
        if proposal.temporal is None or proposal.valid_from is not None:
            raise TemporalRejected(TemporalReason.TEMPORAL_FIELDS_REQUIRED)
        value = await self._canonical_value(proposal, scope)
        # F0012 (ADR-0081 D7): the predicate contract decides the kind.
        kind = await self._kind(proposal, scope)
        if kind is TemporalKind.ETERNAL:
            return await self._commit_eternal(
                proposal,
                value,
                scope=scope,
                authorization_decision_id=authorization_decision_id,
                source_access=source_access,
                disclosure_check=disclosure_check,
            )
        # WHY: ADR-0083 D3 Rule R applies equally to a reviewed correction to a
        # missing answer: it changes recorded time and copies the whole temporal block.
        if is_reviewed_missing(proposal.change_reason, value):
            return await self._commit_retraction(
                proposal,
                value,
                kind,
                scope=scope,
                authorization_decision_id=authorization_decision_id,
                source_access=source_access,
                disclosure_check=disclosure_check,
            )
        # Step 3: parse and validate bounds (S0001, S0002 AC1, S0005 AC1).
        temporal = parse_commit_temporal(proposal.temporal)

        # Steps 5-7 are computed before the source check so that `closes_existing`
        # is exact, but a refusal is raised only after it: an ineligible source is
        # reported before any temporal reason.
        refs = ordered_refs(proposal.evidence_refs, temporal.ending_evidence_refs)
        dates = await self._repository.evidence_document_dates(refs, authorized_scope=scope)
        attestation = derive_attestation(
            (dates.get(r) for r in proposal.evidence_refs),
            (dates.get(r) for r in temporal.ending_evidence_refs),
        )
        placement: Placement | None
        pending: TemporalRejected | None = None
        try:
            check_expected(temporal, attestation)
            placement = place(temporal, attestation)
        except TemporalRejected as refused:
            placement, pending = None, refused
        if placement is not None and kind is TemporalKind.EVENT and not _one_period(placement):
            # An EVENT is one bounded granularity period (ADR-0078 D10).
            pending = TemporalRejected(TemporalReason.KIND_SHAPE_MISMATCH)

        # Step 8: current versions and the optimistic check.
        current = await self._current(proposal)
        new_valid = (
            TimeRange(placement.start.instant, placement.end.instant if placement.end else None)
            if placement is not None
            else None
        )
        overlapping = [v for v in current if new_valid is None or _range(v).overlaps(new_valid)]
        # Step 4: the existing same-UoW source READ and eligibility check.
        await self._repository.require_commit_sources(
            evidence_refs=refs,
            review_decision_id=proposal.review_decision_id,
            authorized_scope=scope,
            closes_existing=bool(overlapping),
            source_access=source_access,
        )
        if pending is not None and pending.code is TemporalReason.KIND_SHAPE_MISMATCH:
            raise pending
        # F0010 (ADR-0083 D3a): reason, review decision, then state and range, before
        # the remaining placement derivation errors and guards.
        end_revision = (
            placement is not None
            and len(overlapping) == 1
            and self._is_end_revision(value, placement, attestation, overlapping[0])
        )
        await self._policy_gate(
            proposal,
            value,
            kind,
            scope,
            overlapping,
            new_valid=new_valid,
            end_revision=end_revision,
        )
        if pending is not None:
            raise pending
        assert placement is not None and new_valid is not None

        # Step 9: guards (D8). A refusal writes no row.
        self._guard(value, placement, attestation, overlapping)

        # SEC-F8-NEW-01: a remainder repeats its predecessor's attestation dates, and
        # the response returns them. The caller must be able to read the documents
        # behind those dates; the check runs before any effect.
        if disclosure_check is not None and not end_revision:
            disclosed = tuple(
                existing
                for existing in overlapping
                if returns_attestation(existing.temporal)
                and self._remainders(existing, new_valid, placement)
            )
            if disclosed:
                await disclosure_check(disclosed)

        new_temporal = VersionTemporal(
            kind=kind,
            valid_from=placement.start,
            valid_from_basis=placement.basis,
            valid_to_state=placement.end_state,
            valid_to=placement.end,
            attested_from=attestation.attested_from,
            attested_through=attestation.attested_through,
            attested_to=attestation.attested_to
            if placement.end_state is not EndState.BOUNDED
            else None,
            validity_unknown_from=placement.validity_unknown_from,
            split_of_version_id=None,
        )
        validate_contract(
            ContractRef("fact-temporal-v1", "1", "/$defs/version_temporal"),
            new_temporal.to_json(),
            profile="native-compat/v1",
        )

        # Step 10: write.
        now = self._clock()
        commit_id = uuid4()
        await self._repository.register_commit(
            commit_id=commit_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            authorization_decision_id=authorization_decision_id,
            at=now,
        )
        version_ids: list[UUID] = []
        superseded: list[UUID] = []
        remainder_links: list[tuple[UUID, UUID]] = []
        temporals: dict[UUID, VersionTemporal | None] = {}
        for existing in overlapping:
            await self._repository.close_recorded(existing.id, now)
            superseded.append(existing.id)
            # An end revision replaces its version whole: the same fact with a new
            # end leaves nothing of the old one behind (EX-PC-014).
            pieces = [] if end_revision else self._remainders(existing, new_valid, placement)
            for piece in pieces:
                remainder_id = await self._remainder(
                    predecessor=existing,
                    piece=piece,
                    proposal=proposal,
                    scope=scope,
                    commit_id=commit_id,
                    now=now,
                    lineage=True,
                )
                version_ids.append(remainder_id)
                temporals[remainder_id] = piece.temporal
                remainder_links.append((existing.id, remainder_id))

        new_version_id = uuid4()
        await self._repository.insert_version(
            version_id=new_version_id,
            slot_id=proposal.slot_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            value=dict(value),
            valid=new_valid,
            recorded=TimeRange(now, None),
            change_reason=proposal.change_reason,
            evidence_refs=proposal.evidence_refs,
            review_decision_id=proposal.review_decision_id,
            commit_id=commit_id,
            source_received_at=proposal.source_received_at,
            artifact_created_at=proposal.artifact_created_at,
            assertion_created_at=proposal.assertion_created_at,
            canonical_accepted_at=now,
            temporal=new_temporal,
            ending_evidence_refs=temporal.ending_evidence_refs,
        )
        version_ids.append(new_version_id)
        temporals[new_version_id] = new_temporal
        for from_id, to_id in remainder_links:
            await self._repository.insert_change(
                reason=ChangeReason.SPLIT,
                from_version_id=from_id,
                to_version_id=to_id,
                tenant_id=scope[0],
                knowledge_base_id=scope[1],
            )
        return await self._finish(
            proposal=proposal,
            scope=scope,
            commit_id=commit_id,
            new_version_id=new_version_id,
            superseded=superseded,
            version_ids=version_ids,
            now=now,
            temporals=temporals,
        )

    async def _policy_gate(
        self,
        proposal: CommitProposal,
        value: Mapping[str, Any],
        kind: TemporalKind,
        scope: tuple[UUID, UUID],
        overlapping: Sequence[FactVersion],
        *,
        new_valid: TimeRange | None,
        end_revision: bool,
    ) -> None:
        """Run `change_policy.evaluate` once per overlapping predecessor, or once with no
        predecessor. Refuses before any effect (ADR-0083 D3a)."""
        if proposal.change_reason in (ChangeReason.CORRECTED, ChangeReason.RETRACTED):
            decision = await self._decision_inputs(proposal, value, scope)
        else:
            decision = (None, True, None)
        changed = any(not _same_answer(value, v.value) for v in overlapping)
        for predecessor in overlapping or (None,):
            self._check_policy(
                proposal,
                kind=kind,
                identity_v1=True,
                predecessor_state=_state(predecessor.value) if predecessor else None,
                successor_state=_state(value),
                same_range=(
                    predecessor is not None
                    and new_valid is not None
                    and _range(predecessor) == new_valid
                ),
                end_revision=end_revision,
                answer_changed=changed,
                decision=decision,
            )

    async def _commit_retraction(
        self,
        proposal: CommitProposal,
        value: Mapping[str, Any],
        kind: TemporalKind,
        *,
        scope: tuple[UUID, UUID],
        authorization_decision_id: UUID | None,
        source_access: SourceAccessProof | None,
        disclosure_check: DisclosureCheck | None,
    ) -> CommitResult:
        """ADR-0083 D3: a reviewed missing answer closes exactly the named current version in
        recorded time and inserts a same-range successor holding a missing state. The
        server copies the predecessor's valid bounds, start basis and attestation; the
        caller supplies the state and searched scope. No positive evidence is written,
        so no placement or attestation derivation applies."""
        assert proposal.temporal is not None
        declared = parse_commit_temporal(proposal.temporal)
        current = await self._current(proposal)
        start = declared.valid_from
        end = declared.valid_to
        proposed = (
            TimeRange(start.instant, end.instant if end is not None else None)
            if start is not None
            else None
        )
        overlapping = [v for v in current if proposed is None or _range(v).overlaps(proposed)]
        predecessor = next(
            (v for v in overlapping if v.temporal is not None and v.temporal.valid_from == start),
            overlapping[0] if overlapping else None,
        )
        before = predecessor.temporal if predecessor is not None else None
        if proposal.change_reason is ChangeReason.CORRECTED:
            # Corrections retain the ordinary reviewed-source check; retractions
            # assert no replacement and use the predecessor disclosure check below.
            await self._repository.require_commit_sources(
                evidence_refs=ordered_refs(proposal.evidence_refs, declared.ending_evidence_refs),
                review_decision_id=proposal.review_decision_id,
                authorized_scope=scope,
                closes_existing=bool(overlapping),
                source_access=source_access,
            )
        same_range = (
            before is not None
            and before.valid_from == start
            and before.valid_to_state is declared.valid_to_state
            and (before.valid_to_state is EndState.UNKNOWN or before.valid_to == end)
            and (
                proposal.expected_current_version_id is None
                or proposal.expected_current_version_id == (predecessor.id if predecessor else None)
            )
        )
        decision = await self._decision_inputs(proposal, value, scope)
        self._check_policy(
            proposal,
            kind=kind,
            identity_v1=True,
            predecessor_state=_state(predecessor.value) if predecessor else None,
            successor_state=_state(value),
            same_range=same_range,
            end_revision=False,
            answer_changed=predecessor is not None and not _same_answer(value, predecessor.value),
            decision=decision,
        )
        assert predecessor is not None
        if proposal.evidence_refs or declared.ending_evidence_refs:
            # A retraction asserts nothing positive: it carries no evidence (D3, D4).
            raise TemporalRejected(TemporalReason.RETRACTION_STATE_INVALID)
        if disclosure_check is not None and returns_attestation(predecessor.temporal):
            await disclosure_check((predecessor,))
        return await self._write_retraction(
            proposal,
            value,
            scope=scope,
            authorization_decision_id=authorization_decision_id,
            predecessor=predecessor,
        )

    async def _write_retraction(
        self,
        proposal: CommitProposal,
        value: Mapping[str, Any],
        *,
        scope: tuple[UUID, UUID],
        authorization_decision_id: UUID | None,
        predecessor: FactVersion,
    ) -> CommitResult:
        before = predecessor.temporal
        if before is None:  # pragma: no cover - the range check refuses a legacy predecessor
            raise TemporalRejected(TemporalReason.RETRACTION_RANGE_MISMATCH)
        new_temporal = VersionTemporal(
            kind=before.kind,
            valid_from=before.valid_from,
            valid_from_basis=before.valid_from_basis,
            valid_to_state=before.valid_to_state,
            valid_to=before.valid_to,
            attested_from=before.attested_from,
            attested_through=before.attested_through,
            attested_to=before.attested_to,
            validity_unknown_from=before.validity_unknown_from,
            split_of_version_id=None,
        )
        validate_contract(
            ContractRef("fact-temporal-v1", "1", "/$defs/version_temporal"),
            new_temporal.to_json(),
            profile="native-compat/v1",
        )
        now = self._clock()
        commit_id = uuid4()
        await self._repository.register_commit(
            commit_id=commit_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            authorization_decision_id=authorization_decision_id,
            at=now,
        )
        await self._repository.close_recorded(predecessor.id, now)
        new_version_id = uuid4()
        await self._repository.insert_version(
            version_id=new_version_id,
            slot_id=proposal.slot_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            value=dict(value),
            valid=_range(predecessor),
            recorded=TimeRange(now, None),
            change_reason=proposal.change_reason,
            evidence_refs=(),
            review_decision_id=proposal.review_decision_id,
            commit_id=commit_id,
            source_received_at=proposal.source_received_at,
            artifact_created_at=proposal.artifact_created_at,
            assertion_created_at=proposal.assertion_created_at,
            canonical_accepted_at=now,
            temporal=new_temporal,
        )
        return await self._finish(
            proposal=proposal,
            scope=scope,
            commit_id=commit_id,
            new_version_id=new_version_id,
            superseded=[predecessor.id],
            version_ids=[new_version_id],
            now=now,
            temporals={new_version_id: new_temporal},
        )

    async def _kind(self, proposal: CommitProposal, scope: tuple[UUID, UUID]) -> TemporalKind:
        resolver = getattr(self._answer_policy, "temporal_kind", None)
        if resolver is None:
            return TemporalKind.STATE
        kind: TemporalKind = await resolver(proposal.slot_id, authorized_scope=scope)
        return kind

    async def _commit_eternal(
        self,
        proposal: CommitProposal,
        value: Mapping[str, Any],
        *,
        scope: tuple[UUID, UUID],
        authorization_decision_id: UUID | None,
        source_access: SourceAccessProof | None,
        disclosure_check: DisclosureCheck | None = None,
    ) -> CommitResult:
        """F0012 (ADR-0081 D7): valid time `(,)` with NULL bound columns. A changed answer
        without a reviewed `corrected`/`retracted` reason is refused (`eternal_conflict`);
        a reviewed one passes `change_policy` and replaces the current version whole
        in recorded time (ADR-0083 D3a). The same value replaces the current version
        whole, like an end revision, with no remainder."""
        raw = proposal.temporal
        assert raw is not None
        pending: TemporalRejected | None = None
        expected = None
        if not eternal_shape_ok(raw):
            pending = TemporalRejected(TemporalReason.KIND_SHAPE_MISMATCH)
        else:
            try:
                if raw.get("attestation_zone") is not None:
                    zone_info(raw["attestation_zone"])
                expected = parse_expected_attestation(raw.get("expected_attestation"))
            except TemporalRejected as refused:
                pending = refused
        retracting = proposal.change_reason is ChangeReason.RETRACTED
        missing_answer = retracting or (
            proposal.change_reason is ChangeReason.CORRECTED
            and _state(value) in ("NOT_STATED", "NOT_FOUND")
        )
        refs = ordered_refs(proposal.evidence_refs)
        dates = await self._repository.evidence_document_dates(refs, authorized_scope=scope)
        attestation = derive_attestation((dates.get(r) for r in proposal.evidence_refs), ())
        if pending is None and expected is not None and not missing_answer:
            try:
                check_expected(
                    TemporalProposal(None, None, EndState.OPEN, None, None, (), expected),
                    attestation,
                )
            except TemporalRejected as refused:
                pending = refused
        current = await self._current(proposal)
        # A retraction asserts nothing positive and cites no source (ADR-0083 D3a).
        if not (retracting and not refs):
            await self._repository.require_commit_sources(
                evidence_refs=refs,
                review_decision_id=proposal.review_decision_id,
                authorized_scope=scope,
                closes_existing=bool(current),
                source_access=source_access,
            )
        if pending is not None and pending.code is TemporalReason.KIND_SHAPE_MISMATCH:
            raise pending
        await self._policy_gate(
            proposal,
            value,
            TemporalKind.ETERNAL,
            scope,
            current,
            new_valid=TimeRange(None, None),
            end_revision=False,
        )
        if pending is not None:
            raise pending
        if missing_answer:
            if len(current) != 1 or current[0].temporal is None or refs:
                raise TemporalRejected(TemporalReason.RETRACTION_RANGE_MISMATCH)
            if disclosure_check is not None and returns_attestation(current[0].temporal):
                await disclosure_check((current[0],))
            return await self._write_retraction(
                proposal,
                value,
                scope=scope,
                authorization_decision_id=authorization_decision_id,
                predecessor=current[0],
            )
        new_temporal = VersionTemporal(
            kind=TemporalKind.ETERNAL,
            valid_from=None,
            valid_from_basis=None,
            valid_to_state=EndState.OPEN,
            valid_to=None,
            attested_from=attestation.attested_from,
            attested_through=attestation.attested_through,
            attested_to=None,
            validity_unknown_from=None,
            split_of_version_id=None,
        )
        validate_contract(
            ContractRef("fact-temporal-v1", "1", "/$defs/version_temporal"),
            new_temporal.to_json(),
            profile="native-compat/v1",
        )
        now = self._clock()
        commit_id = uuid4()
        await self._repository.register_commit(
            commit_id=commit_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            authorization_decision_id=authorization_decision_id,
            at=now,
        )
        superseded: list[UUID] = []
        for existing in current:
            await self._repository.close_recorded(existing.id, now)
            superseded.append(existing.id)
        new_version_id = uuid4()
        await self._repository.insert_version(
            version_id=new_version_id,
            slot_id=proposal.slot_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            value=dict(value),
            valid=TimeRange(None, None),
            recorded=TimeRange(now, None),
            change_reason=proposal.change_reason,
            evidence_refs=proposal.evidence_refs,
            review_decision_id=proposal.review_decision_id,
            commit_id=commit_id,
            source_received_at=proposal.source_received_at,
            artifact_created_at=proposal.artifact_created_at,
            assertion_created_at=proposal.assertion_created_at,
            canonical_accepted_at=now,
            temporal=new_temporal,
        )
        return await self._finish(
            proposal=proposal,
            scope=scope,
            commit_id=commit_id,
            new_version_id=new_version_id,
            superseded=superseded,
            version_ids=[new_version_id],
            now=now,
            temporals={new_version_id: new_temporal},
        )

    @staticmethod
    def _is_end_revision(
        value: Mapping[str, Any],
        placement: Placement,
        attestation: Attestation,
        predecessor: FactVersion,
    ) -> bool:
        """ADR-0078 D8: same answer, start bound, basis and `attested_from`; only
        the end differs. A legacy predecessor has no stored start bound, so a
        proposal against it is always a succession."""
        before = predecessor.temporal
        return (
            before is not None
            and _same_answer(value, predecessor.value)
            and before.valid_from == placement.start
            and before.valid_from_basis == placement.basis
            and before.attested_from == attestation.attested_from
        )

    def _guard(
        self,
        value: Mapping[str, Any],
        placement: Placement,
        attestation: Attestation,
        overlapping: list[FactVersion],
    ) -> bool:
        """Apply the remaining D8 placement guard and return whether the proposal is an
        end revision. The information-state guard moved to `change_policy` (ADR-0083)."""
        if not overlapping:
            return False
        end_revision = len(overlapping) == 1 and self._is_end_revision(
            value, placement, attestation, overlapping[0]
        )
        if not end_revision and placement.basis in UNANCHORED_BASES:
            raise TemporalRejected(TemporalReason.SUCCESSION_START_UNANCHORED)
        return end_revision

    @staticmethod
    def _remainders(
        predecessor: FactVersion, new_valid: TimeRange, placement: Placement
    ) -> list[_Write]:
        """ADR-0078 D5 remainders. A legacy predecessor keeps legacy remainders
        (plain ranges). A temporal-v1 predecessor's remainders copy its kind,
        basis and attestation; each cut bound comes from the successor.

        Only a BOUNDED successor leaves a remainder after it. The finite upper
        bound of an UNKNOWN successor is an integrity bound, not a stated end, so
        the predecessor does not resume after it."""
        old = _range(predecessor)
        before = predecessor.temporal
        pieces = [
            piece
            for piece in split_remainder(old, new_valid)
            if piece.start == old.start or placement.end_state is EndState.BOUNDED
        ]
        if before is None:
            return [_Write(piece, None) for piece in pieces]
        writes: list[_Write] = []
        for piece in pieces:
            if piece.start == old.start:
                # Left remainder: it ends where the successor starts.
                temporal = VersionTemporal(
                    kind=before.kind,
                    valid_from=before.valid_from,
                    valid_from_basis=before.valid_from_basis,
                    valid_to_state=EndState.BOUNDED,
                    valid_to=placement.start,
                    attested_from=before.attested_from,
                    attested_through=before.attested_through,
                    attested_to=None,
                    validity_unknown_from=None,
                    split_of_version_id=predecessor.id,
                )
            else:
                # Right remainder: it starts where a BOUNDED successor ends and
                # keeps the predecessor's end state and attestation.
                assert placement.end is not None
                start: Bound = placement.end
                unknown_from = before.validity_unknown_from
                if unknown_from is not None:
                    unknown_from = max(unknown_from, start.instant)
                temporal = VersionTemporal(
                    kind=before.kind,
                    valid_from=start,
                    valid_from_basis=before.valid_from_basis,
                    valid_to_state=before.valid_to_state,
                    valid_to=before.valid_to,
                    attested_from=before.attested_from,
                    attested_through=before.attested_through,
                    attested_to=before.attested_to,
                    validity_unknown_from=unknown_from,
                    split_of_version_id=predecessor.id,
                )
            writes.append(_Write(piece, temporal))
        return writes
