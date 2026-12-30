"""PostgreSQL store of the governed commit coordinator (F0018, ADR-0086).

Implements the `brain_commits.ports` protocols structurally. Every method uses the
caller's unit of work. Locks are transaction advisory locks, taken in one order
everywhere: sources by ID, slot context, policy key, attempt identity, referral key.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from brain_assertions.eligibility import AssertionIneligible
from brain_commits.ports import (
    Acceptance,
    AttemptRecord,
    AttemptReservation,
    AuthorizedMutation,
    BoundContext,
    CitedDocument,
    CitedSources,
    ReferralRequest,
    RefusalMetadata,
    SlotFacts,
    SourceAuthority,
    SourceKeys,
    Statement,
)
from brain_domain.authx import ResourceKey, ResourceType, ScopedId
from brain_domain.commits import (
    CLOSING_EVENTS,
    ApplicabilityKey,
    AssertionRevision,
    CommitIdentity,
    CommitReason,
    DerivationDependencies,
    Disposition,
    EffectiveInterval,
    LifecycleRecordRequest,
    OperatorAction,
    PolicyVersionRef,
    ReferralEventType,
    ResultRef,
    SourceAttestation,
    SourceFamily,
    SourcePolicyRelease,
    SourcePolicyRule,
)
from brain_domain.facts import CommitProposal, CommitResult
from brain_domain.review import ReviewDecision, ReviewDecisionAction, ReviewItemStatus
from brain_temporal.commit import is_reviewed_missing
from sqlalchemy import RowMapping, exists, func, insert, or_, select, text, tuple_, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from brain_persistence import commit_models as t
from brain_persistence import guarded
from brain_persistence.assertion_models import AssertionSemantics
from brain_persistence.authx import tombstoned
from brain_persistence.models import (
    Assertion,
    AssertionEvidence,
    CanonicalFactChangeRow,
    CanonicalFactVersionRow,
    ContentArtifact,
    FactSlotRow,
    ResourceAccessRow,
    ReviewBatchRow,
    ReviewDecisionRow,
    ReviewItemRow,
)
from brain_persistence.ontology_releases import OntologyReleaseStore
from brain_persistence.operator_capabilities import lock_capability
from brain_persistence.repositories import (
    SqlAlchemyFactCommitRepository,
    _fact_version_from_row,
)
from brain_persistence.runtime_scope import scope_handle, sqlstate
from brain_persistence.tenancy import provision_resource_access

type Scope = tuple[UUID, UUID]

MAX_LINEAGE = 256
_RETRYABLE = frozenset({"40001", "40P01", "55P03"})
_EXCLUSION = "23P01"


# --- shared helpers --------------------------------------------------------------


async def advisory_lock(session: AsyncSession, *parts: object, shared: bool = False) -> None:
    """One transaction-scoped lock on a composite key. The selection trigger derives the
    `f0018-policy` key the same way, so both take the same lock."""
    function = "pg_advisory_xact_lock_shared" if shared else "pg_advisory_xact_lock"
    await session.execute(
        text(f"SELECT {function}(hashtextextended(:key, 18))"),
        {"key": chr(31).join(str(p) for p in parts)},
    )


async def lock_basis_keys(
    session: AsyncSession,
    documents: Iterable[UUID],
    assertions: Iterable[UUID],
    slots: Iterable[UUID],
    *,
    shared: bool,
) -> None:
    """What a commit rests on, always in this order: documents, assertions, slots."""
    for name, ids in (
        ("f0018-source", documents),
        ("f0018-assertion", assertions),
        ("f0018-context", slots),
    ):
        for record_id in sorted(set(ids), key=str):
            await advisory_lock(session, name, record_id, shared=shared)


async def lock_policy_key(
    session: AsyncSession, key: ApplicabilityKey, *, shared: bool = False
) -> None:
    await advisory_lock(
        session,
        "f0018-policy",
        key.tenant_id,
        key.knowledge_base_id,
        key.domain,
        key.predicate_key,
        key.context_key,
        shared=shared,
    )


def release_from_row(row: RowMapping) -> SourcePolicyRelease:
    return SourcePolicyRelease(
        PolicyVersionRef(row["policy_id"], row["version"]),
        ApplicabilityKey(
            row["tenant_id"],
            row["knowledge_base_id"],
            row["domain"],
            row["predicate_key"],
            row["context_key"],
        ),
        EffectiveInterval(row["effective"].lower, row["effective"].upper),
        tuple(
            SourcePolicyRule(
                r["rule_id"], SourceFamily(r["source_family"]), Disposition(r["disposition"])
            )
            for r in row["rules"]
        ),
        row["approval_ref"],
    )


async def active_release_rows(session: AsyncSession, key: ApplicabilityKey) -> list[RowMapping]:
    """Releases whose latest selection event is ACTIVATED."""
    s = t.source_authority_selection.c
    latest = (
        select(s.release_id, s.action)
        .distinct(s.release_id)
        .where(
            s.tenant_id == key.tenant_id,
            s.knowledge_base_id == key.knowledge_base_id,
            s.domain == key.domain,
            s.predicate_key == key.predicate_key,
            s.context_key == key.context_key,
        )
        .order_by(s.release_id, s.sequence.desc())
        .subquery()
    )
    release = t.source_authority_release
    rows = await session.execute(
        select(release)
        .join(latest, latest.c.release_id == release.c.id)
        .where(latest.c.action == "ACTIVATED")
        .order_by(release.c.id)
    )
    return list(rows.mappings())


def attestation_from_row(row: RowMapping) -> SourceAttestation:
    return SourceAttestation(
        row["id"],
        row["tenant_id"],
        row["knowledge_base_id"],
        row["document_version_id"],
        SourceFamily(row["source_family"]),
        row["context_key"],
        row["approval_ref"],
    )


async def current_attestations(
    session: AsyncSession, document_ids: Sequence[UUID], context_key: str, scope: Scope
) -> dict[UUID, SourceAttestation]:
    """At most one per document version and context: a new one supersedes the last."""
    a, ended = t.source_attestation, t.source_attestation_event
    rows = await session.execute(
        select(a).where(
            a.c.document_version_id.in_(document_ids),
            a.c.context_key == context_key,
            a.c.tenant_id == scope[0],
            a.c.knowledge_base_id == scope[1],
            ~exists().where(ended.c.attestation_id == a.c.id),
        )
    )
    return {row["document_version_id"]: attestation_from_row(row) for row in rows.mappings()}


async def withdrawn_sources(
    session: AsyncSession, document_ids: Sequence[UUID], scope: Scope
) -> frozenset[UUID]:
    record = t.lifecycle_record.c
    rows = await session.execute(
        select(record.document_version_id).where(
            record.document_version_id.in_(document_ids),
            record.tenant_id == scope[0],
            record.knowledge_base_id == scope[1],
        )
    )
    return frozenset(v for v in rows.scalars() if v is not None)


async def insert_lifecycle(
    session: AsyncSession,
    request: LifecycleRecordRequest,
    *,
    commit_id: UUID,
    actor_id: UUID,
    authorization_ref: str,
    stage: str,
    at: datetime,
) -> None:
    owner = {"tenant_id": request.tenant_id, "knowledge_base_id": request.knowledge_base_id}
    document = (
        request.event["document_version_id"]
        if request.event["event_type"] == "SOURCE_WITHDRAWN"
        else None
    )
    await session.execute(
        insert(t.lifecycle_record).values(
            id=request.record_id,
            **owner,
            commit_id=commit_id,
            event_type=request.event["event_type"],
            event=dict(request.event),
            document_version_id=UUID(document) if document else None,
            actor_principal_id=actor_id,
            authorization_ref=authorization_ref,
            reason=request.reason,
            stage=stage,
            recorded_at=at,
        )
    )
    if request.tombstones:
        await session.execute(
            insert(t.source_tombstone),
            [
                {
                    "id": s.tombstone_id,
                    **owner,
                    "lifecycle_record_id": request.record_id,
                    "target_kind": s.target_kind.value,
                    "target_id": s.target_id,
                    "recorded_at": at,
                }
                for s in request.tombstones
            ],
        )


# --- referral events written by the review path ------------------------------------


async def _referral_event(
    session: AsyncSession, scope: Scope, referral_id: UUID, kind: ReferralEventType, **links: object
) -> None:
    await session.execute(
        insert(t.commit_referral_event).values(
            id=uuid4(),
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            referral_id=referral_id,
            event_type=kind.value,
            occurred_at=datetime.now(UTC),
            **links,
        )
    )


async def _closed_as(session: AsyncSession, referral_id: UUID) -> str | None:
    event = t.commit_referral_event.c
    return await session.scalar(
        select(event.event_type).where(
            event.referral_id == referral_id,
            event.event_type.in_([k.value for k in CLOSING_EVENTS]),
        )
    )


async def append_review_event(
    session: AsyncSession, item: ReviewItemRow, decision: ReviewDecision
) -> None:
    """The referral side of one review decision, in the decision's own transaction. An
    ACCEPT is an opinion: it closes nothing and grants nothing."""
    referral_id = await session.scalar(
        select(t.commit_review_referral.c.id)
        .where(t.commit_review_referral.c.review_item_id == item.id)
        .with_for_update()
    )
    if referral_id is None:
        return
    kind = {
        ReviewDecisionAction.CORRECT: ReferralEventType.CLOSED_CORRECTED,
        ReviewDecisionAction.REJECT: ReferralEventType.CLOSED_REJECTED,
    }.get(decision.action, ReferralEventType.ANNOTATED)
    if await _closed_as(session, referral_id) is not None:
        kind = ReferralEventType.ANNOTATED
    await _referral_event(
        session,
        (item.tenant_id, item.knowledge_base_id),
        referral_id,
        kind,
        review_decision_id=decision.id,
    )


async def replace_review_item(session: AsyncSession, old_id: UUID, new_id: UUID) -> None:
    referral = t.commit_review_referral
    row = (
        await session.execute(
            update(referral)
            .where(referral.c.review_item_id == old_id)
            .values(review_item_id=new_id)
            .returning(referral.c.id, referral.c.tenant_id, referral.c.knowledge_base_id)
        )
    ).one_or_none()
    if row is not None:
        await _referral_event(
            session,
            (row.tenant_id, row.knowledge_base_id),
            row.id,
            ReferralEventType.ITEM_REPLACED,
            review_item_id=new_id,
        )


# --- the coordinator store -----------------------------------------------------------


class SqlAlchemyCommitStore(SqlAlchemyFactCommitRepository):
    """`brain_commits.ports.CommitStore` and `DerivationStore`, plus the shipped fact
    repository, over one session."""

    # --- metadata and closure ---

    async def owner(self, slot_id: UUID) -> Scope | None:
        return await self.get_slot(slot_id)

    async def slot(self, slot_id: UUID, scope: Scope) -> SlotFacts | None:
        row = (
            await self._session.execute(
                select(
                    FactSlotRow.predicate_key,
                    FactSlotRow.slot_type,
                    FactSlotRow.predicate_release_ref,
                    FactSlotRow.identity_version,
                ).where(
                    FactSlotRow.id == slot_id,
                    FactSlotRow.tenant_id == scope[0],
                    FactSlotRow.knowledge_base_id == scope[1],
                )
            )
        ).one_or_none()
        if row is None:
            return None
        # A legacy pilot slot has no predicate key; its exact stored type stands in.
        return SlotFacts(
            slot_id,
            row.predicate_key or row.slot_type,
            row.predicate_release_ref,
            row.identity_version,
        )

    async def lock_capability(
        self,
        principal_id: UUID,
        scope: Scope,
        action: OperatorAction,
        target_id: UUID | None,
        at: datetime,
    ) -> tuple[UUID, int, datetime] | None:
        return await lock_capability(self._session, principal_id, scope, action, target_id, at)

    async def source_keys(
        self,
        proposal: CommitProposal,
        ending_refs: Sequence[UUID],
        derivation: DerivationDependencies | None,
        window: tuple[datetime | None, datetime | None] | None,
        scope: Scope,
    ) -> SourceKeys:
        refs = (*proposal.evidence_refs, *ending_refs)
        evidence = await self.commit_source_keys(refs, proposal.review_decision_id)
        other = set(await self.evidence_artifact_keys(refs, scope=scope))
        cited = await self.cited(proposal, ending_refs, derivation, scope)
        if cited is not None:
            other.update(ResourceKey(ResourceType.CONTENT_ARTIFACT, a) for a in cited.artifact_ids)
        if derivation is not None:
            other.update(ResourceKey(ResourceType.FACT_SLOT, i.slot_id) for i in derivation.inputs)
        if window is not None:
            # SEC-F8-NEW-01: documents behind the dates of any current version the
            # proposal could split.
            other.update(
                await self.current_attesting_artifact_keys(
                    proposal.slot_id, scope=scope, valid_from=window[0], valid_to=window[1]
                )
            )
        return SourceKeys(frozenset(evidence), frozenset(other))

    async def attesting_keys(self, refs: Sequence[UUID], scope: Scope) -> tuple[ResourceKey, ...]:
        return await self.evidence_artifact_keys(refs, scope=scope)

    async def cited(
        self,
        proposal: CommitProposal,
        ending_refs: Sequence[UUID],
        derivation: DerivationDependencies | None,
        scope: Scope,
    ) -> CitedSources | None:
        refs = {*proposal.evidence_refs, *ending_refs}
        stated = set(proposal.evidence_refs)
        only: set[UUID] | None = None
        if derivation is not None:
            # Also when the result cites evidence of its own: every source it rests on
            # must still be entitled. What supports an input does not state the result.
            behind = await self._input_evidence([i.version_id for i in derivation.inputs], scope)
            refs |= behind
        elif not refs and is_reviewed_missing(proposal.change_reason, proposal.value):
            anchor = await self._reviewed_assertion(proposal.review_decision_id, scope)
            if anchor is None:
                return None
            only = {anchor}
            refs = await self._lineage_evidence(anchor, scope)
        if not refs:
            return None
        rows = (
            await self._session.execute(
                select(
                    AssertionEvidence.id,
                    AssertionEvidence.artifact_id,
                    ContentArtifact.document_version_id,
                    Assertion.id.label("assertion_id"),
                    Assertion.version,
                    Assertion.slot_type,
                    Assertion.value,
                    AssertionSemantics.record["qualifiers"].label("qualifiers"),
                )
                .join(Assertion, Assertion.id == AssertionEvidence.assertion_id)
                .outerjoin(AssertionSemantics, AssertionSemantics.assertion_id == Assertion.id)
                .join(ContentArtifact, ContentArtifact.id == AssertionEvidence.artifact_id)
                .where(
                    AssertionEvidence.id.in_(refs),
                    *(
                        column == value
                        for model in (AssertionEvidence, Assertion, ContentArtifact)
                        for column, value in (
                            (model.tenant_id, scope[0]),
                            (model.knowledge_base_id, scope[1]),
                        )
                    ),
                )
            )
        ).all()
        if {row.id for row in rows} != refs:
            return None
        documents: dict[UUID, set[UUID]] = {}
        statements: dict[UUID, Statement] = {}
        revisions: dict[UUID, int] = {}
        for row in rows:
            documents.setdefault(row.document_version_id, set()).add(row.assertion_id)
            revisions[row.assertion_id] = row.version
            if row.id in stated:
                statements[row.assertion_id] = Statement(
                    row.assertion_id, row.slot_type, row.value, bool(row.qualifiers)
                )
        if is_reviewed_missing(proposal.change_reason, proposal.value):
            statements = {}  # the review decision, not the source, states the absence
        elif statements and proposal.review_decision_id is not None:
            # A valid correction of a cited assertion says what that source really states.
            anchor = await self._reviewed_assertion(proposal.review_decision_id, scope)
            facts = await self.resolve_review_decision(
                proposal.review_decision_id, slot_id=proposal.slot_id, authorized_scope=scope
            )
            if anchor in statements and facts and facts.corrected_value is not None:
                statements[anchor] = replace(statements[anchor], value=facts.corrected_value)
        if only is not None:
            (anchor,) = only
            revisions = {anchor: await self._revision(anchor)}
        return CitedSources(
            tuple(sorted(AssertionRevision(a, r) for a, r in revisions.items())),
            tuple(
                CitedDocument(document_id, tuple(sorted(assertions, key=str)))
                for document_id, assertions in sorted(
                    documents.items(), key=lambda item: str(item[0])
                )
            ),
            tuple(sorted({row.artifact_id for row in rows}, key=str)),
            tuple(statements[a] for a in sorted(statements, key=str)),
        )

    async def _revision(self, assertion_id: UUID) -> int:
        version = await self._session.scalar(
            select(Assertion.version).where(Assertion.id == assertion_id)
        )
        assert version is not None
        return version

    async def _reviewed_assertion(self, decision_id: UUID | None, scope: Scope) -> UUID | None:
        if decision_id is None:
            return None
        return await self._session.scalar(
            select(ReviewItemRow.assertion_id)
            .join(ReviewDecisionRow, ReviewDecisionRow.review_item_id == ReviewItemRow.id)
            .where(
                ReviewDecisionRow.id == decision_id,
                ReviewDecisionRow.tenant_id == scope[0],
                ReviewDecisionRow.knowledge_base_id == scope[1],
            )
        )

    async def _lineage_evidence(self, assertion_id: UUID, scope: Scope) -> set[UUID]:
        """Evidence of the reviewed assertion and the originals it corrects: a reviewed
        missing answer rests on the source that was reviewed."""
        seen: set[UUID] = set()
        current: UUID | None = assertion_id
        while current is not None and current not in seen and len(seen) < MAX_LINEAGE:
            seen.add(current)
            current = await self._session.scalar(
                select(Assertion.original_assertion_id).where(Assertion.id == current)
            )
        rows = await self._session.execute(
            select(AssertionEvidence.id).where(
                AssertionEvidence.assertion_id.in_(seen),
                AssertionEvidence.tenant_id == scope[0],
                AssertionEvidence.knowledge_base_id == scope[1],
            )
        )
        return set(rows.scalars())

    async def _input_evidence(self, version_ids: Sequence[UUID], scope: Scope) -> set[UUID]:
        refs: set[UUID] = set()
        seen: set[UUID] = set()
        frontier = set(version_ids)
        while frontier and len(seen) < MAX_LINEAGE:
            seen |= frontier
            following: set[UUID] = set()
            for _slot, inputs, evidence in (
                await self.input_edges(sorted(frontier, key=str), scope)
            ).values():
                refs.update(evidence)
                following.update(inputs)
            frontier = following - seen
        return refs

    async def lock_cited(
        self, slot_id: UUID, cited: CitedSources | None, input_slots: Sequence[UUID]
    ) -> None:
        documents = {d.document_version_id for d in cited.documents} if cited else set()
        assertions = {a.assertion_id for a in cited.assertions} if cited else set()
        await lock_basis_keys(
            self._session, documents, assertions, {slot_id, *input_slots}, shared=True
        )

    async def source_authority(
        self,
        slot: SlotFacts,
        document_ids: Sequence[UUID],
        scope: Scope,
        *,
        domain: str,
        lock: bool,
    ) -> SourceAuthority:
        documents = sorted(set(document_ids), key=str)
        binding = (
            await self._session.execute(
                select(t.commit_context.c.id, t.commit_context.c.context_key)
                .where(
                    t.commit_context.c.slot_id == slot.slot_id,
                    t.commit_context.c.tenant_id == scope[0],
                    t.commit_context.c.knowledge_base_id == scope[1],
                )
                .order_by(t.commit_context.c.revision.desc())
                .limit(1)
            )
        ).one_or_none()
        head = await OntologyReleaseStore(self._session).head(scope)
        ontology = head.release_ref if head else slot.predicate_release_ref or "none"
        withdrawn = await withdrawn_sources(self._session, documents, scope)
        if binding is None:
            return SourceAuthority(None, (), {}, withdrawn, ontology)
        key = ApplicabilityKey(*scope, domain, slot.predicate_key, binding.context_key)
        if lock:
            await lock_policy_key(self._session, key, shared=True)
        return SourceAuthority(
            BoundContext(binding.id, binding.context_key),
            tuple(release_from_row(r) for r in await active_release_rows(self._session, key)),
            await current_attestations(self._session, documents, binding.context_key, scope),
            withdrawn,
            ontology,
        )

    # --- attempts ---

    @staticmethod
    def _is(identity: CommitIdentity) -> tuple[Any, ...]:
        attempt = t.commit_attempt.c
        return (
            attempt.tenant_id == identity.tenant_id,
            attempt.knowledge_base_id == identity.knowledge_base_id,
            attempt.principal_id == identity.principal_id,
            attempt.slot_id == identity.slot_id,
            attempt.idempotency_key == identity.idempotency_key,
        )

    async def reserve_attempt(
        self, identity: CommitIdentity, normalized: bytes, at: datetime
    ) -> AttemptReservation:
        await advisory_lock(
            self._session,
            "f0018-attempt",
            identity.tenant_id,
            identity.knowledge_base_id,
            identity.principal_id,
            identity.slot_id,
            identity.idempotency_key,
        )
        await self._session.execute(
            pg_insert(t.commit_attempt)
            .values(
                id=uuid4(),
                tenant_id=identity.tenant_id,
                knowledge_base_id=identity.knowledge_base_id,
                principal_id=identity.principal_id,
                slot_id=identity.slot_id,
                idempotency_key=identity.idempotency_key,
                proposal=normalized,
                proposal_sha256=hashlib.sha256(normalized).hexdigest(),
                reserved_at=at,
            )
            .on_conflict_do_nothing()
        )
        row = (
            await self._session.execute(
                select(t.commit_attempt.c.id, t.commit_attempt.c.proposal).where(
                    *self._is(identity)
                )
            )
        ).one()
        # The digest only speeds up a lookup; equality is on the bytes.
        if bytes(row.proposal) != normalized:
            return AttemptReservation(row.id, False, None)
        return AttemptReservation(row.id, True, await self._accepted(row.id))

    async def accepted_before(self, identity: CommitIdentity, normalized: bytes) -> bool:
        attempt, event = t.commit_attempt.c, t.commit_attempt_event.c
        found = await self._session.scalar(
            select(event.id)
            .join(t.commit_attempt, attempt.id == event.attempt_id)
            .where(*self._is(identity), attempt.proposal == normalized, event.outcome == "ACCEPTED")
        )
        return found is not None

    async def _accepted(self, attempt_id: UUID) -> CommitResult | None:
        event = t.commit_attempt_event.c
        stored = await self._session.scalar(
            select(event.result).where(event.attempt_id == attempt_id, event.outcome == "ACCEPTED")
        )
        return await self._result(stored) if stored is not None else None

    async def _result(self, stored: Mapping[str, Any]) -> CommitResult:
        """The original identifiers. Temporal blocks come from the immutable versions."""
        ids = tuple(UUID(v) for v in stored["fact_version_ids"])
        temporals = ()
        if stored["temporal"]:
            rows = {
                row.id: _fact_version_from_row(row).temporal
                for row in (
                    await self._session.execute(
                        select(CanonicalFactVersionRow).where(CanonicalFactVersionRow.id.in_(ids))
                    )
                ).scalars()
            }
            temporals = tuple((v, rows[v]) for v in ids)  # type: ignore[assignment]
        return CommitResult(
            commit_id=UUID(stored["commit_id"]),
            fact_version_ids=ids,
            canonical_accepted_at=datetime.fromisoformat(stored["canonical_accepted_at"]),
            version_temporals=temporals,
        )

    async def result_keys(self, result: CommitResult, scope: Scope) -> tuple[ResourceKey, ...]:
        disclosing = [
            v
            for v, temporal in result.version_temporals
            if temporal is not None
            and (temporal.attested_from or temporal.attested_through or temporal.attested_to)
        ]
        keys: set[ResourceKey] = set()
        rows = (
            await self._session.execute(
                select(CanonicalFactVersionRow).where(CanonicalFactVersionRow.id.in_(disclosing))
            )
        ).scalars()
        for row in rows.all():
            version = _fact_version_from_row(row)
            keys.update(
                await self.evidence_artifact_keys(
                    (*version.evidence_refs, *version.ending_evidence_refs), scope=scope
                )
            )
            if not version.evidence_refs:
                keys.update(await self.attestation_source_keys(version.id, scope=scope))
        return tuple(sorted(keys))

    async def rests_on_deleted(self, slot_id: UUID) -> bool:
        key = ResourceKey(ResourceType.FACT_SLOT, slot_id)
        return await self._session.run_sync(tombstoned, key)

    async def tighten_slot(
        self,
        slot_id: UUID,
        artifact_ids: Sequence[UUID],
        input_slot_ids: Sequence[UUID],
        scope: Scope,
    ) -> None:
        if await self._session.run_sync(scope_handle) is not None:
            await guarded.tighten_slot(self._session, slot_id, artifact_ids, input_slot_ids)
            return
        await self._session.execute(
            select(
                func.brain_tighten_slot(slot_id, *scope, list(artifact_ids), list(input_slot_ids))
            )
        )

    def _audit_id(self, decision_id: UUID) -> UUID:
        ids: dict[UUID, UUID] = self._session.info.get("f0002_audit_ids", {})
        return ids[decision_id]

    async def _attempt_event(
        self, context: AuthorizedMutation, at: datetime, **values: Any
    ) -> None:
        await self._session.execute(
            insert(t.commit_attempt_event).values(
                id=uuid4(),
                tenant_id=context.scope[0],
                knowledge_base_id=context.scope[1],
                trace_id=context.trace_id,
                audit_event_id=self._audit_id(context.decision_id),
                occurred_at=at,
                **values,
            )
        )

    async def record_acceptance(
        self, context: AuthorizedMutation, acceptance: Acceptance, at: datetime
    ) -> None:
        owner = {"tenant_id": context.scope[0], "knowledge_base_id": context.scope[1]}
        selection, result = acceptance.selection, acceptance.result
        release = t.source_authority_release.c
        release_id = await self._session.scalar(
            select(release.id).where(
                release.tenant_id == context.scope[0],
                release.knowledge_base_id == context.scope[1],
                release.policy_id == selection.policy_id,
                release.version == selection.version,
            )
        )
        await self._session.execute(
            insert(t.commit_source_basis).values(
                id=uuid4(),
                **owner,
                commit_id=result.commit_id,
                attempt_id=acceptance.attempt_id,
                release_id=release_id,
                policy_id=selection.policy_id,
                policy_version=selection.version,
                rule_id=selection.rule_id,
                disposition=selection.disposition,
                context_id=acceptance.context.context_id,
                attestation_ids=[str(a) for a in selection.attestation_ids],
                ontology_release_ref=acceptance.basis.ontology_release_ref,
                contract_bundle_sha256=acceptance.basis.contract_bundle_sha256,
                recorded_at=at,
            )
        )
        await self._attempt_event(
            context,
            at,
            attempt_id=acceptance.attempt_id,
            outcome="ACCEPTED",
            commit_id=result.commit_id,
            policy_id=selection.policy_id,
            policy_version=selection.version,
            result={
                "commit_id": str(result.commit_id),
                "fact_version_ids": [str(v) for v in result.fact_version_ids],
                "canonical_accepted_at": result.canonical_accepted_at.isoformat(),
                "temporal": bool(result.version_temporals),
            },
        )
        referral = t.commit_review_referral.c
        rows = await self._session.execute(
            select(referral.id, referral.review_item_id).where(
                referral.tenant_id == context.scope[0],
                referral.knowledge_base_id == context.scope[1],
                referral.principal_id == context.principal_id,
                referral.slot_id == context.slot_id,
                referral.fingerprint == acceptance.fingerprint,
            )
        )
        for row in rows.all():
            if await _closed_as(self._session, row.id) is not None:
                continue
            await _referral_event(
                self._session,
                context.scope,
                row.id,
                ReferralEventType.CLOSED_ACCEPTED,
                commit_id=result.commit_id,
                attempt_id=acceptance.attempt_id,
            )
            await self._session.execute(
                update(ReviewItemRow)
                .where(
                    ReviewItemRow.id == row.review_item_id,
                    ReviewItemRow.status != ReviewItemStatus.DECIDED.value,
                )
                .values(status=ReviewItemStatus.STALE.value)
            )

    async def record_refusal(
        self, context: AuthorizedMutation, refusal: RefusalMetadata, at: datetime
    ) -> None:
        await self._attempt_event(
            context,
            at,
            attempt_id=refusal.attempt_id,
            outcome=refusal.outcome,
            reason_code=refusal.reason_code,
            referral_id=refusal.referral_id,
            policy_id=refusal.policy.policy_id if refusal.policy else None,
            policy_version=refusal.policy.version if refusal.policy else None,
        )

    async def refer(
        self, context: AuthorizedMutation, request: ReferralRequest, at: datetime
    ) -> tuple[UUID, UUID]:
        digest = hashlib.sha256(request.fingerprint).hexdigest()
        identity = {
            "tenant_id": context.scope[0],
            "knowledge_base_id": context.scope[1],
            "principal_id": context.principal_id,
            "slot_id": context.slot_id,
            "fingerprint_sha256": digest,
            "reason_family": request.family.value,
        }
        await advisory_lock(self._session, "f0018-referral", *identity.values())
        referral = t.commit_review_referral
        latest = (
            await self._session.execute(
                select(referral)
                .where(*(referral.c[k] == v for k, v in identity.items()))
                .order_by(referral.c.generation.desc())
                .limit(1)
            )
        ).one_or_none()
        if latest is not None:
            closed = await _closed_as(self._session, latest.id)
            if closed != ReferralEventType.CLOSED_ACCEPTED.value:
                if closed is None:
                    await self._reason_changed(context, latest.id, request)
                return latest.id, latest.review_item_id
        return await self._open_referral(
            context, request, identity, latest.generation + 1 if latest is not None else 1, at
        )

    async def _reason_changed(
        self, context: AuthorizedMutation, referral_id: UUID, request: ReferralRequest
    ) -> None:
        event = t.commit_referral_event.c
        last = await self._session.scalar(
            select(event.reason_code)
            .where(event.referral_id == referral_id, event.reason_code.is_not(None))
            .order_by(event.sequence.desc())
            .limit(1)
        )
        if last != request.reason_code:
            await _referral_event(
                self._session,
                context.scope,
                referral_id,
                ReferralEventType.REASON_CHANGED,
                attempt_id=request.attempt_id,
                reason_code=request.reason_code,
            )

    async def _open_referral(
        self,
        context: AuthorizedMutation,
        request: ReferralRequest,
        identity: Mapping[str, Any],
        generation: int,
        at: datetime,
    ) -> tuple[UUID, UUID]:
        owner = {"tenant_id": context.scope[0], "knowledge_base_id": context.scope[1]}
        batch_id, item_id, referral_id = uuid4(), uuid4(), uuid4()
        revisions = {a.assertion_id: a.revision for a in request.cited.assertions}
        self._session.add(
            ReviewBatchRow(id=batch_id, assembling_principal_id=context.principal_id, **owner)
        )
        await self._session.flush()
        self._session.add(
            ReviewItemRow(
                id=item_id,
                type="COMMIT_REFERRAL",
                status=ReviewItemStatus.OPEN.value,
                assertion_id=request.anchor,
                assertion_version=revisions.get(request.anchor)
                or await self._revision(request.anchor),
                review_batch_id=batch_id,
                **owner,
            )
        )
        await self._session.flush()
        slot = await self._session.get(
            ResourceAccessRow, (ResourceType.FACT_SLOT.value, context.slot_id)
        )
        assert slot is not None  # the primary decision hydrated it
        dependencies = {ResourceKey(d["type"], UUID(d["id"])) for d in slot.dependency_keys} | {
            ResourceKey(ResourceType.CONTENT_ARTIFACT, a) for a in request.cited.artifact_ids
        }
        # A reviewer who cannot read one cited source cannot read the item: it depends on
        # every source and carries the labels of all of them.
        access = (
            await self._session.scalars(
                select(ResourceAccessRow).where(
                    tuple_(ResourceAccessRow.resource_type, ResourceAccessRow.resource_id).in_(
                        [(d.type.value, d.id) for d in dependencies]
                    )
                )
            )
        ).all()
        labels = {c for row in (slot, *access) for c in row.classifications}
        acls = {a for row in (slot, *access) for a in row.source_acl_ids}
        await self._session.run_sync(
            lambda session: provision_resource_access(
                session,
                ResourceKey(ResourceType.REVIEW_TASK, item_id),
                tenant_id=context.scope[0],
                knowledge_base_id=context.scope[1],
                classifications=labels,
                source_acl_ids=acls,
                parent_chain=[ScopedId(p["kind"], UUID(p["id"])) for p in slot.parent_chain],
                dependency_keys=dependencies,
                actor_id=context.principal_id,
                at=at,
            )
        )
        await self._session.execute(
            insert(t.commit_review_referral).values(
                id=referral_id,
                **identity,
                first_attempt_id=request.attempt_id,
                review_item_id=item_id,
                fingerprint=request.fingerprint,
                generation=generation,
                created_at=at,
            )
        )
        await self._session.execute(
            insert(t.commit_review_referral_assertion),
            [
                {
                    "id": uuid4(),
                    **owner,
                    "referral_id": referral_id,
                    "assertion_id": a.assertion_id,
                    "assertion_revision": a.revision,
                    "recorded_at": at,
                }
                for a in request.cited.assertions
            ],
        )
        await _referral_event(
            self._session,
            context.scope,
            referral_id,
            ReferralEventType.OPENED,
            attempt_id=request.attempt_id,
            reason_code=request.reason_code,
        )
        return referral_id, item_id

    async def attempt(self, attempt_id: UUID) -> AttemptRecord | None:
        a, e, r = t.commit_attempt, t.commit_attempt_event, t.commit_review_referral
        row = (
            await self._session.execute(
                select(
                    a.c.slot_id,
                    a.c.principal_id,
                    e.c.outcome,
                    e.c.reason_code,
                    e.c.result,
                    e.c.referral_id,
                    r.c.review_item_id,
                )
                .join(e, e.c.attempt_id == a.c.id)
                .outerjoin(r, r.c.id == e.c.referral_id)
                .where(a.c.id == attempt_id, e.c.outcome != "KEY_MISMATCH")
                .order_by(e.c.sequence.desc())
                .limit(1)
            )
        ).one_or_none()
        if row is None:
            return None
        return AttemptRecord(
            attempt_id,
            row.slot_id,
            row.principal_id,
            row.outcome,
            row.reason_code,
            await self._result(row.result) if row.result is not None else None,
            row.referral_id,
            row.review_item_id,
        )

    @staticmethod
    def classify(failure: Exception) -> str | None:
        if isinstance(failure, AssertionIneligible):
            return CommitReason.ASSERTION_INELIGIBLE.value
        if isinstance(failure, DBAPIError):
            state = sqlstate(failure)
            if state == _EXCLUSION:
                return CommitReason.TEMPORAL_CONFLICT.value
            # F0008 (G3 security review): any other integrity error is a 409 without detail.
            if state in _RETRYABLE or isinstance(failure, IntegrityError):
                return CommitReason.CONCURRENT_COMMIT.value
        if isinstance(failure, SQLAlchemyError):
            return CommitReason.UNAVAILABLE.value
        return None

    # --- derivations ---

    async def resolve_result(self, result: ResultRef, scope: Scope) -> UUID | None:
        return await self._session.scalar(
            select(CanonicalFactVersionRow.commit_id).where(
                CanonicalFactVersionRow.id == result.id,
                CanonicalFactVersionRow.tenant_id == scope[0],
                CanonicalFactVersionRow.knowledge_base_id == scope[1],
            )
        )

    async def input_edges(
        self, version_ids: Sequence[UUID], scope: Scope
    ) -> Mapping[UUID, tuple[UUID, tuple[UUID, ...], tuple[UUID, ...]]]:
        v = CanonicalFactVersionRow
        rows = (
            await self._session.execute(
                select(v.id, v.slot_id, v.evidence).where(
                    v.id.in_(version_ids), v.tenant_id == scope[0], v.knowledge_base_id == scope[1]
                )
            )
        ).all()
        record, item = t.derivation_record.c, t.derivation_input.c
        links = (
            await self._session.execute(
                select(record.result_version_id, item.input_version_id)
                .join(t.derivation_input, item.derivation_id == record.id)
                .where(record.result_version_id.in_(version_ids))
            )
        ).all()
        return {
            row.id: (
                row.slot_id,
                tuple(x.input_version_id for x in links if x.result_version_id == row.id),
                tuple(
                    UUID(ref)
                    for ref in (*row.evidence.get("refs", []), *row.evidence.get("ending_refs", []))
                ),
            )
            for row in rows
        }

    async def decision_is_current(self, decision_id: UUID, scope: Scope) -> bool:
        """An ACCEPT on a commit referral grants nothing, so it is no decision record."""
        d = ReviewDecisionRow
        found = await self._session.scalar(
            select(d.id)
            .join(ReviewItemRow, ReviewItemRow.id == d.review_item_id)
            .where(
                or_(d.action != "ACCEPT", ReviewItemRow.type != "COMMIT_REFERRAL"),
                d.id == decision_id,
                d.tenant_id == scope[0],
                d.knowledge_base_id == scope[1],
                d.stale.is_(False),
                d.reviewer_principal_id.is_not(None),
                d.action.in_(["ACCEPT", "CORRECT"]),
            )
        )
        return found is not None

    async def insert_derivation(
        self,
        commit_id: UUID,
        result: ResultRef,
        dependencies: DerivationDependencies,
        evidence: Mapping[UUID, tuple[UUID, ...]],
        at: datetime,
    ) -> UUID:
        record_id = uuid4()
        owner = {
            "tenant_id": dependencies.tenant_id,
            "knowledge_base_id": dependencies.knowledge_base_id,
        }
        await self._session.execute(
            insert(t.derivation_record).values(
                id=record_id,
                **owner,
                commit_id=commit_id,
                result_kind=result.kind,
                result_version_id=result.id,
                rule_ref=dependencies.rule_ref,
                rule_version=dependencies.rule_version,
                decision_record_id=dependencies.decision_record_id,
                recorded_at=at,
            )
        )
        await self._session.execute(
            insert(t.derivation_input),
            [
                {
                    "id": uuid4(),
                    **owner,
                    "derivation_id": record_id,
                    "input_version_id": i.version_id,
                    "input_slot_id": i.slot_id,
                    "evidence_refs": [str(ref) for ref in evidence[i.version_id]],
                }
                for i in sorted(dependencies.inputs)
            ],
        )
        return record_id

    # --- retraction hook ---

    async def retraction_links(self, commit_id: UUID, successor_id: UUID) -> tuple[UUID, UUID]:
        change = CanonicalFactChangeRow
        row = (
            await self._session.execute(
                select(change.id, change.from_version_id)
                .join(CanonicalFactVersionRow, CanonicalFactVersionRow.id == change.to_version_id)
                .where(
                    change.to_version_id == successor_id,
                    change.reason == "retracted",
                    CanonicalFactVersionRow.commit_id == commit_id,
                )
            )
        ).one()
        assert row.from_version_id is not None  # a retraction names its predecessor
        return row.id, row.from_version_id

    async def derived_from(self, version_id: UUID, scope: Scope) -> tuple[UUID, ...]:
        record, item = t.derivation_record.c, t.derivation_input.c
        rows = await self._session.execute(
            select(record.result_version_id)
            .join(t.derivation_input, item.derivation_id == record.id)
            .where(
                item.input_version_id == version_id,
                record.tenant_id == scope[0],
                record.knowledge_base_id == scope[1],
            )
            .order_by(record.result_version_id)
        )
        return tuple(rows.scalars())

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
