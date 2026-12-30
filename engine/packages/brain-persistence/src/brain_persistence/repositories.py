from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from brain_content.store import ContentArtifactStore
from brain_domain.assertions import SourceAccessProof
from brain_domain.audit import AuditEvent
from brain_domain.authx import Action, AuthorizationDecision, ResourceKey, ResourceType
from brain_domain.commits import SemanticEventType
from brain_domain.facts import ChangeReason, FactVersion, ReviewDecisionFacts
from brain_domain.provenance import LearningCandidateReservation, ReviewSubmissionAttempt
from brain_domain.review import (
    EvidenceLocator,
    ReviewDecision,
    ReviewDecisionAction,
    ReviewDecisionReasonCode,
    ReviewItem,
    ReviewItemStatus,
    ReviewItemType,
)
from brain_domain.temporal import (
    TEMPORAL_CONTRACT_VERSION,
    Bound,
    DatePrecision,
    DocumentDate,
    EndState,
    Granularity,
    StartBasis,
    TemporalKind,
    VersionTemporal,
)
from brain_security.audit import AuditEventRepository
from brain_temporal.commit import AcceptanceProof, AcceptanceRefused
from brain_temporal.ranges import TimeRange
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from brain_persistence import commit_models, guarded
from brain_persistence import content_models as content_tables
from brain_persistence.authx import append_audit_event, audit_timestamp, decision_records
from brain_persistence.lineage_contracts import ATTEMPT as ATTEMPT_CONTRACT
from brain_persistence.lineage_contracts import RESERVATION as RESERVATION_CONTRACT
from brain_persistence.lineage_contracts import validate_lineage
from brain_persistence.models import (
    Assertion,
    AssertionEvidence,
    AuditEventRow,
    CanonicalCommitRow,
    CanonicalFactChangeRow,
    CanonicalFactVersionRow,
    ContentArtifact,
    FactSlotRow,
    OutboxEventRow,
    ReviewBatchRow,
    ReviewDecisionRow,
    ReviewItemRow,
)
from brain_persistence.provenance_models import (
    LearningCandidateReservationRow,
    ReviewSubmissionAttemptRow,
)
from brain_persistence.runtime_scope import scope_handle
from brain_persistence.tenancy import inherit_resource_access


def _review_recorded(session: Session, decision: ReviewDecision) -> bool:
    if scope_handle(session) is not None:
        return guarded.review_decision_recorded(session, decision.id)
    return bool(
        session.scalar(
            select(func.count())
            .select_from(AuditEventRow)
            .where(
                AuditEventRow.event_type == "review_decision_recorded",
                AuditEventRow.actor_principal_id == decision.reviewer_principal_id,
                AuditEventRow.decision.is_(True),
                AuditEventRow.payload["review_decision_id"].as_string() == str(decision.id),
            )
        )
    )


class ReviewDecisionAuditSink:
    """`brain_review.decisions.AuditRecorder` over an `AuditEventRepository`. Audits
    the *outcome* of a review decision (F0001-S0004) and references the durable
    authorization decision that permitted it (F0002-S0006): the authorization's
    policy hash, authority revision and decision ID replace the F0001 placeholder
    "n/a"/0 values, and the reviewer is the authenticated principal."""

    def __init__(
        self,
        repository: AuditEventRepository,
        authorizations: dict[UUID, AuthorizationDecision],
    ) -> None:
        self._repository = repository
        self._authorizations = authorizations

    async def record_decision(self, decision: ReviewDecision) -> None:
        authorization = self._authorizations[decision.review_item_id]
        await self._repository.append(
            AuditEvent(
                id=uuid4(),
                occurred_at=decision.decided_at,
                actor_principal_id=decision.reviewer_principal_id,
                delegate_principal_id=authorization.executor_principal_id,
                resource_type="review_item",
                resource_id=decision.review_item_id,
                action=decision.action.value,
                decision=not decision.stale,
                reason_code=decision.reason_code.value if decision.reason_code else "n/a",
                policy_hash=authorization.policy_hash,
                grant_revision=authorization.grant_revision,
                trace_id=decision.event_sha256,
                decision_id=authorization.decision_id,
                event_type="review_decision_recorded",
                operation_outcome="succeeded",
                payload={
                    "review_decision_id": str(decision.id),
                    "authorization_decision_id": str(authorization.decision_id),
                    "stale": decision.stale,
                },
            )
        )

    async def record_refusal(
        self,
        *,
        attempt_id: UUID,
        review_item_id: UUID,
        reviewer_principal_id: UUID,
        action: str,
        outcome: str,
        occurred_at: datetime,
        trace_id: str,
    ) -> None:
        """F0009 S0002 AC6: one audit event per refused request. The payload carries
        only the attempt identity and outcome, never a value, comment or excerpt."""
        authorization = self._authorizations[review_item_id]
        await self._repository.append(
            AuditEvent(
                id=uuid4(),
                occurred_at=occurred_at,
                actor_principal_id=reviewer_principal_id,
                delegate_principal_id=authorization.executor_principal_id,
                resource_type="review_item",
                resource_id=review_item_id,
                action=action,
                decision=False,
                reason_code=outcome,
                policy_hash=authorization.policy_hash,
                grant_revision=authorization.grant_revision,
                trace_id=trace_id,
                decision_id=authorization.decision_id,
                event_type="review_submission_refused",
                operation_outcome="failed",
                payload={"attempt_id": str(attempt_id), "outcome": outcome},
            )
        )


class SqlAlchemyAuditEventRepository:
    """`brain_security.audit.AuditEventRepository` over SQLAlchemy (F0001-S0006)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(self, event: AuditEvent) -> None:
        await self._session.run_sync(append_audit_event, event)


def _evidence_from_json(data: dict | None) -> EvidenceLocator | None:
    if data is None:
        return None
    return EvidenceLocator(
        source=data["source"],
        precision=data["precision"],
        part=data.get("part"),
        unresolved_reason=data.get("unresolved_reason"),
        selector=tuple(data.get("selector", ())),
    )


def _evidence_to_json(evidence: EvidenceLocator | None) -> dict | None:
    if evidence is None:
        return None
    return {
        "source": evidence.source,
        "precision": evidence.precision,
        "part": evidence.part,
        "unresolved_reason": evidence.unresolved_reason,
        "selector": list(evidence.selector),
    }


def _aware_utc(value: datetime) -> datetime:
    """A naive value is the stored F0001 UTC instant; make it timezone-aware."""
    return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)


def _review_item_from_row(row: ReviewItemRow) -> ReviewItem:
    return ReviewItem(
        id=row.id,
        type=ReviewItemType(row.type),
        status=ReviewItemStatus(row.status),
        assertion_id=row.assertion_id,
        assertion_version=row.assertion_version,
        tenant_id=row.tenant_id,
        knowledge_base_id=row.knowledge_base_id,
        created_at=row.created_at,
        review_batch_id=row.review_batch_id,
        evidence=_evidence_from_json(row.evidence),
    )


def _decision_from_row(row: ReviewDecisionRow) -> ReviewDecision:
    return ReviewDecision(
        id=row.id,
        review_item_id=row.review_item_id,
        review_batch_id=row.review_batch_id,
        action=ReviewDecisionAction(row.action),
        reviewer_principal_id=row.reviewer_principal_id,
        decided_at=row.decided_at,
        assertion_version=row.assertion_version,
        stale=row.stale,
        event_sha256=row.event_sha256,
        reason_code=ReviewDecisionReasonCode(row.reason_code) if row.reason_code else None,
        corrected_value=row.corrected_value,
        corrected_assertion_id=row.corrected_assertion_id,
        evidence=_evidence_from_json(row.evidence),
        reviewer_comment=row.reviewer_comment,
    )


class SqlAlchemyReviewItemRepository:
    """`brain_review.decisions.ReviewItemRepository` over SQLAlchemy (F0001-S0004).
    `actor_id` attributes derived security metadata to the authenticated reviewer."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        actor_id: UUID | None = None,
        content_store: ContentArtifactStore | None = None,
    ) -> None:
        self._session = session
        self._actor_id = actor_id
        self._content_store = content_store
        self._current_items: dict[UUID, ReviewItemRow] = {}

    async def source_keys(self, review_item_ids: list[UUID]) -> tuple[ResourceKey, ...]:
        from brain_persistence.assertions import discover_sources

        sources: set[ResourceKey] = set()
        for item_id in sorted(set(review_item_ids), key=str):
            assertion_id = await self._session.scalar(
                select(ReviewItemRow.assertion_id).where(ReviewItemRow.id == item_id)
            )
            if assertion_id is not None:
                # F0009 Step 3.1: a replay or refusal can expose prior decisions'
                # corrected children, so their sources join the authorized set.
                children = (
                    await self._session.execute(
                        select(ReviewDecisionRow.corrected_assertion_id).where(
                            ReviewDecisionRow.review_item_id == item_id,
                            ReviewDecisionRow.corrected_assertion_id.is_not(None),
                        )
                    )
                ).scalars()
                discovery = await discover_sources(
                    self._session,
                    (),
                    None,
                    assertion_ids=(assertion_id, *(c for c in children if c is not None)),
                )
                # Unregistered legacy (v1-only) sources stay the explicit F0006
                # compatibility boundary: never fabricated into a source key.
                if discovery.has_v2:
                    sources.update(discovery.keys)
        return tuple(sorted(sources))

    async def lock_batch_items(self, review_item_ids: Sequence[UUID]) -> None:
        """F0009 Step 3.2: FOR UPDATE every submitted item in ascending UUID order
        before any decision state is read, so concurrent batches serialize."""
        for item_id in sorted(set(review_item_ids), key=str):
            await self._session.execute(
                select(ReviewItemRow.id).where(ReviewItemRow.id == item_id).with_for_update()
            )

    async def reserve_learning_reference(self, decision: ReviewDecision) -> UUID:
        """F0009 S0005 AC1: one server UUID per new effective correction, linked to
        the exact decision, original/child, reviewer and decision time. The item and
        ownership come from trusted stored rows; the database guard rechecks them."""
        if decision.corrected_assertion_id is None or decision.stale:
            raise ValueError("only an effective correction is reserved")
        item = await self._session.get(ReviewItemRow, decision.review_item_id)
        if item is None:
            raise ValueError(f"review item {decision.review_item_id} not found")
        reservation = LearningCandidateReservation(
            id=uuid4(),
            tenant_id=item.tenant_id,
            knowledge_base_id=item.knowledge_base_id,
            review_decision_id=decision.id,
            original_assertion_id=item.assertion_id,
            corrected_assertion_id=decision.corrected_assertion_id,
            reviewer_principal_id=decision.reviewer_principal_id,
            reserved_at=_aware_utc(decision.decided_at),
        )
        validate_lineage(RESERVATION_CONTRACT, reservation.to_json())
        self._session.add(
            LearningCandidateReservationRow(
                id=reservation.id,
                tenant_id=reservation.tenant_id,
                knowledge_base_id=reservation.knowledge_base_id,
                review_decision_id=reservation.review_decision_id,
                original_assertion_id=reservation.original_assertion_id,
                corrected_assertion_id=reservation.corrected_assertion_id,
                reviewer_principal_id=reservation.reviewer_principal_id,
                reserved_at=reservation.reserved_at,
            )
        )
        await self._session.flush()
        return reservation.id

    async def record_refused_submission(
        self,
        *,
        item: ReviewItem,
        request_action: str,
        reviewer_principal_id: UUID,
        assertion_version: int,
        reason_code: str | None,
        corrected_value: dict | None,
        evidence: EvidenceLocator | None,
        reviewer_comment: str | None,
        event_sha256: str,
        outcome: str,
        authorization: AuthorizationDecision,
        submitted_at: datetime,
    ) -> UUID:
        """F0009 S0002 AC6: get-or-create on (item, event, outcome) under the item
        locks the caller holds. A matching row is reused unchanged (append-only);
        a changed outcome appends a new row."""
        existing = await self._session.scalar(
            select(ReviewSubmissionAttemptRow.id).where(
                ReviewSubmissionAttemptRow.review_item_id == item.id,
                ReviewSubmissionAttemptRow.event_sha256 == event_sha256,
                ReviewSubmissionAttemptRow.outcome == outcome,
            )
        )
        if existing is not None:
            return existing
        if item.review_batch_id is None:
            raise ValueError(f"review item {item.id} has not been assembled into a batch")
        attempt = ReviewSubmissionAttempt(
            id=uuid4(),
            tenant_id=item.tenant_id,
            knowledge_base_id=item.knowledge_base_id,
            review_item_id=item.id,
            review_batch_id=item.review_batch_id,
            original_assertion_id=item.assertion_id,
            reviewer_principal_id=reviewer_principal_id,
            submitted_at=_aware_utc(submitted_at),
            event_sha256=event_sha256,
            assertion_version=assertion_version,
            action=request_action,
            reason_code=reason_code,
            corrected_value=corrected_value,
            evidence=_evidence_to_json(evidence),
            reviewer_comment=reviewer_comment,
            outcome=outcome,
            authorization_decision_id=authorization.decision_id,
        )
        validate_lineage(ATTEMPT_CONTRACT, attempt.to_json())
        self._session.add(
            ReviewSubmissionAttemptRow(
                id=attempt.id,
                tenant_id=attempt.tenant_id,
                knowledge_base_id=attempt.knowledge_base_id,
                review_item_id=attempt.review_item_id,
                review_batch_id=attempt.review_batch_id,
                original_assertion_id=attempt.original_assertion_id,
                reviewer_principal_id=attempt.reviewer_principal_id,
                submitted_at=attempt.submitted_at,
                event_sha256=attempt.event_sha256,
                assertion_version=attempt.assertion_version,
                action=attempt.action,
                reason_code=attempt.reason_code,
                corrected_value=attempt.corrected_value,
                evidence=attempt.evidence,
                reviewer_comment=attempt.reviewer_comment,
                outcome=attempt.outcome,
                authorization_decision_id=attempt.authorization_decision_id,
            )
        )
        await self._session.flush()
        return attempt.id

    async def get(self, review_item_id: UUID) -> ReviewItem | None:
        row = await self._session.get(ReviewItemRow, review_item_id)
        if row is not None:
            self._current_items[row.assertion_id] = row
        return _review_item_from_row(row) if row is not None else None

    async def get_decision_by_event_sha256(
        self, review_item_id: UUID, event_sha256: str
    ) -> ReviewDecision | None:
        row = (
            await self._session.execute(
                select(ReviewDecisionRow).where(
                    ReviewDecisionRow.review_item_id == review_item_id,
                    ReviewDecisionRow.event_sha256 == event_sha256,
                )
            )
        ).scalar_one_or_none()
        return _decision_from_row(row) if row is not None else None

    async def has_any_decision(self, review_item_id: UUID) -> bool:
        row = (
            await self._session.execute(
                select(ReviewDecisionRow.id).where(
                    ReviewDecisionRow.review_item_id == review_item_id
                )
            )
        ).first()
        return row is not None

    async def get_latest_decision(self, review_item_id: UUID) -> ReviewDecision | None:
        row = (
            await self._session.execute(
                select(ReviewDecisionRow)
                .where(ReviewDecisionRow.review_item_id == review_item_id)
                .order_by(ReviewDecisionRow.decided_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        return _decision_from_row(row) if row is not None else None

    async def current_assertion_version(self, assertion_id: UUID) -> int:
        row = await self._session.get(Assertion, assertion_id)
        return row.version if row is not None else 1

    async def save_decision(self, decision: ReviewDecision) -> None:
        item = await self._session.get(ReviewItemRow, decision.review_item_id)
        if item is None:
            raise ValueError(f"review item {decision.review_item_id} not found")
        self._session.add(
            ReviewDecisionRow(
                id=decision.id,
                review_item_id=decision.review_item_id,
                review_batch_id=decision.review_batch_id,
                action=decision.action.value,
                reason_code=decision.reason_code.value if decision.reason_code else None,
                corrected_value=decision.corrected_value,
                corrected_assertion_id=decision.corrected_assertion_id,
                evidence=_evidence_to_json(decision.evidence),
                reviewer_principal_id=decision.reviewer_principal_id,
                reviewer_comment=decision.reviewer_comment,
                assertion_version=decision.assertion_version,
                stale=decision.stale,
                event_sha256=decision.event_sha256,
                tenant_id=item.tenant_id,
                knowledge_base_id=item.knowledge_base_id,
                # F0009 PR-M1: persist the decision's own instant (naive UTC, the
                # F0001 column convention), never the server default.
                decided_at=audit_timestamp(decision.decided_at),
            )
        )
        await self._session.flush()
        if item.type == ReviewItemType.COMMIT_REFERRAL.value and not decision.stale:
            from brain_persistence.commits import append_review_event

            await append_review_event(self._session, item, decision)

    async def create_corrected_assertion(
        self, *, original_assertion_id: UUID, value: dict, evidence: EvidenceLocator | None
    ) -> UUID:
        original = await self._session.get(Assertion, original_assertion_id)
        if original is None:
            raise ValueError(f"original assertion {original_assertion_id} not found")
        if original.semantic_contract_version == 2:
            from brain_persistence.assertions import correct_assertion_v2

            return await correct_assertion_v2(
                self._session,
                original,
                value=value,
                evidence=evidence,
                actor_id=self._actor_id,
                item=self._current_items.get(original.id),
                content_store=self._content_store,
            )

        corrected = Assertion(
            id=uuid4(),
            run_id=None,
            origin="HUMAN_REVIEW",
            original_assertion_id=original.id,
            subject_type=original.subject_type,
            slot_type=original.slot_type,
            value=value,
            model_confidence=None,
            interpretation_basis="EXPLICIT",
            # A correction inherits its original's ownership (assembly plan Step 1).
            tenant_id=original.tenant_id,
            knowledge_base_id=original.knowledge_base_id,
        )
        self._session.add(corrected)
        await self._session.flush()
        return corrected.id

    async def mark_item_status(self, review_item_id: UUID, status: ReviewItemStatus) -> None:
        row = await self._session.get(ReviewItemRow, review_item_id)
        if row is not None:
            row.status = status.value
            await self._session.flush()

    async def open_new_review_item_for_new_version(
        self, original_item: ReviewItem, new_version: int
    ) -> None:
        new_item_id = uuid4()
        batch_id: UUID | None = None
        if original_item.type is ReviewItemType.COMMIT_REFERRAL:
            # A referral is its own batch, as when it was opened. No reviewer could decide
            # an item without one.
            batch_id = uuid4()
            self._session.add(
                ReviewBatchRow(
                    id=batch_id,
                    assembling_principal_id=self._actor_id,
                    tenant_id=original_item.tenant_id,
                    knowledge_base_id=original_item.knowledge_base_id,
                )
            )
            await self._session.flush()
        self._session.add(
            ReviewItemRow(
                id=new_item_id,
                type=original_item.type.value,
                status=ReviewItemStatus.OPEN.value,
                assertion_id=original_item.assertion_id,
                assertion_version=new_version,
                tenant_id=original_item.tenant_id,
                knowledge_base_id=original_item.knowledge_base_id,
                evidence=_evidence_to_json(original_item.evidence),
                review_batch_id=batch_id,
            )
        )
        await self._session.flush()
        # The re-opened task carries its original's security metadata (F0002-S0004).
        actor_id = self._actor_id
        if actor_id is None:
            raise ValueError("re-opening a review task requires the authenticated actor")
        await self._session.run_sync(
            lambda session: inherit_resource_access(
                session,
                ResourceKey(ResourceType.REVIEW_TASK, original_item.id),
                ResourceKey(ResourceType.REVIEW_TASK, new_item_id),
                actor_id=actor_id,
                at=datetime.now(UTC),
            )
        )
        if original_item.type is ReviewItemType.COMMIT_REFERRAL:
            from brain_persistence.commits import replace_review_item

            await replace_review_item(self._session, original_item.id, new_item_id)


def _to_pg_range(span: TimeRange) -> Range:
    return Range(span.start, span.end, bounds="[)")


def _from_pg_range(value: Range) -> TimeRange:
    # Only an ETERNAL version's valid range is unbounded below (F0012 G0-6).
    return TimeRange(start=value.lower, end=value.upper)


def _document_date(value: str | None, precision: str | None) -> DocumentDate | None:
    if value is None or precision is None:
        return None
    return DocumentDate(value, DatePrecision(precision))


def _bound(instant: datetime | None, granularity: str | None, zone: str | None) -> Bound | None:
    if instant is None or granularity is None or zone is None:
        return None
    return Bound(instant, Granularity(granularity), zone)


def _temporal_from_row(row: CanonicalFactVersionRow, valid: TimeRange) -> VersionTemporal | None:
    if row.temporal_contract is None:
        return None
    assert row.temporal_kind is not None and row.valid_to_state is not None
    return VersionTemporal(
        kind=TemporalKind(row.temporal_kind),
        valid_from=_bound(valid.start, row.valid_from_granularity, row.valid_from_zone),
        valid_from_basis=StartBasis(row.valid_from_basis) if row.valid_from_basis else None,
        valid_to_state=EndState(row.valid_to_state),
        valid_to=_bound(valid.end, row.valid_to_granularity, row.valid_to_zone),
        attested_from=_document_date(row.attested_from_value, row.attested_from_precision),
        attested_through=_document_date(row.attested_through_value, row.attested_through_precision),
        attested_to=_document_date(row.attested_to_value, row.attested_to_precision),
        validity_unknown_from=row.validity_unknown_from,
        split_of_version_id=row.split_of_version_id,
    )


def _temporal_columns(temporal: VersionTemporal | None) -> dict[str, object]:
    if temporal is None:
        return {}

    def date_columns(prefix: str, value: DocumentDate | None) -> dict[str, object]:
        return {
            f"{prefix}_value": value.value if value else None,
            f"{prefix}_precision": value.precision.value if value else None,
        }

    return {
        "temporal_contract": TEMPORAL_CONTRACT_VERSION,
        "temporal_kind": temporal.kind.value,
        "valid_from_granularity": temporal.valid_from.granularity.value
        if temporal.valid_from
        else None,
        "valid_from_zone": temporal.valid_from.zone if temporal.valid_from else None,
        "valid_from_basis": temporal.valid_from_basis.value if temporal.valid_from_basis else None,
        "valid_to_state": temporal.valid_to_state.value,
        "valid_to_granularity": temporal.valid_to.granularity.value if temporal.valid_to else None,
        "valid_to_zone": temporal.valid_to.zone if temporal.valid_to else None,
        **date_columns("attested_from", temporal.attested_from),
        **date_columns("attested_through", temporal.attested_through),
        **date_columns("attested_to", temporal.attested_to),
        "validity_unknown_from": temporal.validity_unknown_from,
        "split_of_version_id": temporal.split_of_version_id,
    }


def _fact_version_from_row(row: CanonicalFactVersionRow) -> FactVersion:
    valid = _from_pg_range(row.valid)
    recorded = _from_pg_range(row.recorded)
    assert recorded.start is not None  # recorded time always has a start
    return FactVersion(
        id=row.id,
        fact_slot_id=row.slot_id,
        value=row.value,
        valid_start=valid.start,
        valid_end=valid.end,
        recorded_start=recorded.start,
        recorded_end=recorded.end,
        change_reason=ChangeReason(row.change_reason) if row.change_reason else None,
        evidence_refs=tuple(UUID(e) for e in row.evidence.get("refs", [])),
        commit_id=row.commit_id,
        canonical_accepted_at=row.canonical_accepted_at,
        review_decision_id=row.review_decision_id,
        source_received_at=row.source_received_at,
        artifact_created_at=row.artifact_created_at,
        assertion_created_at=row.assertion_created_at,
        temporal=_temporal_from_row(row, valid),
        ending_evidence_refs=tuple(UUID(e) for e in row.evidence.get("ending_refs", [])),
    )


class AttestationClosureRefused(Exception):
    """The D4a attestation-source closure exceeded depth 8 or revisited a version. The
    API turns it into the non-disclosing not found; it carries no detail."""


def semantic_event_row(
    commit: CanonicalCommitRow,
    event_type: SemanticEventType,
    *,
    version_ids: Sequence[str] = (),
    ref_ids: Sequence[str] = (),
    event_id: UUID | None = None,
) -> OutboxEventRow:
    """One outbox row whose payload is its own envelope. The AGE source-commit ID is
    reserved here, so a later graph projection never invents one (F0034)."""
    event_id = event_id or uuid4()
    return OutboxEventRow(
        id=event_id,
        commit_id=commit.id,
        payload={
            "contract": "semantic-commit-event/v1",
            "event_id": str(event_id),
            "tenant_id": str(commit.tenant_id),
            "knowledge_base_id": str(commit.knowledge_base_id),
            "commit_id": str(commit.id),
            "event_type": event_type.value,
            "version_ids": list(version_ids),
            "ref_ids": list(ref_ids),
            "projection_ids": {"age_source_commit": str(uuid4())},
            "occurred_at": commit.created_at.astimezone(UTC).isoformat(),
        },
    )


class SqlAlchemyFactCommitRepository:
    """`brain_temporal.commit.FactCommitRepository` over SQLAlchemy/Postgres
    (F0001-S0005). The `EEXCLUDE USING gist` constraint on `canonical_fact_version`
    is the database-level backstop; `lock_slot`'s `SELECT ... FOR UPDATE` is what
    actually serializes concurrent commits on the same slot so the algorithm never
    relies on the constraint to arbitrate a race — the constraint only fires if the
    algorithm itself has a bug."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def commit_source_keys(
        self, evidence_refs: Sequence[UUID], review_decision_id: UUID | None
    ) -> tuple[ResourceKey, ...]:
        from brain_persistence.assertions import discover_sources

        discovery = await discover_sources(self._session, evidence_refs, review_decision_id)
        return discovery.keys if discovery.has_v2 else ()

    def source_access_proof(
        self, decisions: Sequence[AuthorizationDecision]
    ) -> SourceAccessProof | None:
        from brain_persistence.assertions import issue_source_access

        return issue_source_access(self._session, decisions)

    async def require_commit_sources(
        self,
        *,
        evidence_refs: Sequence[UUID],
        review_decision_id: UUID | None,
        authorized_scope: tuple[UUID, UUID],
        closes_existing: bool,
        source_access: SourceAccessProof | None,
    ) -> None:
        from brain_persistence.assertions import require_commit_sources

        await require_commit_sources(
            self._session,
            evidence_refs=evidence_refs,
            review_decision_id=review_decision_id,
            authorized_scope=authorized_scope,
            closes_existing=closes_existing,
            source_access=source_access,
        )

    async def resolve_review_decision(
        self,
        decision_id: UUID,
        *,
        slot_id: UUID,
        authorized_scope: tuple[UUID, UUID],
    ) -> ReviewDecisionFacts | None:
        """ADR-0083 D2 steps 1-3 inside the commit's unit of work. The decision must
        sit in the authorized tenant and knowledge base, record a reviewer, not be a
        stale submission, and target this slot: its review item's assertion must be
        cited by one of the slot's versions (through a version's evidence refs or its
        own review decision's item or corrected assertion). The corrected value is the
        immutable value of the decision's corrected assertion."""
        row = (
            await self._session.execute(
                select(ReviewDecisionRow, ReviewItemRow.assertion_id, ReviewItemRow.type)
                .join(ReviewItemRow, ReviewItemRow.id == ReviewDecisionRow.review_item_id)
                .where(
                    ReviewDecisionRow.id == decision_id,
                    ReviewDecisionRow.tenant_id == authorized_scope[0],
                    ReviewDecisionRow.knowledge_base_id == authorized_scope[1],
                )
            )
        ).first()
        if row is None:
            return None
        decision, item_assertion, item_type = row
        if decision.stale or decision.reviewer_principal_id is None:
            return None
        if (
            item_type == ReviewItemType.COMMIT_REFERRAL.value
            and decision.action == ReviewDecisionAction.REJECT.value
        ):
            # F0018: it judges a refused proposal, not the evidence behind the fact.
            return None
        # D2 step 1: the reviewer's authority was decided when the review route recorded
        # the decision; that route's durable audit event is the proof it ran under it.
        if not await self._session.run_sync(_review_recorded, decision):
            return None
        # WHY: decision binding is existential. Keep the complete history eligible,
        # but let PostgreSQL find one match instead of loading every version and
        # building unbounded evidence/decision IN lists in application memory.
        evidence_link = (
            select(AssertionEvidence.id)
            .where(
                AssertionEvidence.assertion_id == item_assertion,
                CanonicalFactVersionRow.evidence["refs"].op("@>")(
                    func.jsonb_build_array(cast(AssertionEvidence.id, String))
                ),
            )
            .correlate(CanonicalFactVersionRow)
            .exists()
        )
        review_link = (
            select(ReviewDecisionRow.id)
            .join(ReviewItemRow, ReviewItemRow.id == ReviewDecisionRow.review_item_id)
            .where(
                ReviewDecisionRow.id == CanonicalFactVersionRow.review_decision_id,
                or_(
                    ReviewItemRow.assertion_id == item_assertion,
                    ReviewDecisionRow.corrected_assertion_id == item_assertion,
                ),
            )
            .correlate(CanonicalFactVersionRow)
            .exists()
        )
        linked = await self._session.scalar(
            select(CanonicalFactVersionRow.id)
            .where(
                CanonicalFactVersionRow.slot_id == slot_id,
                CanonicalFactVersionRow.tenant_id == authorized_scope[0],
                CanonicalFactVersionRow.knowledge_base_id == authorized_scope[1],
                or_(evidence_link, review_link),
            )
            .limit(1)
        )
        if linked is None:
            return None
        return ReviewDecisionFacts(
            action=decision.action,
            corrected_value=decision.corrected_value
            if decision.corrected_assertion_id is not None
            else None,
        )

    async def attestation_source_keys(
        self, version_id: UUID, *, scope: tuple[UUID, UUID], max_depth: int = 8
    ) -> tuple[ResourceKey, ...]:
        """ADR-0083 D4a. For a version that discloses copied attestation while holding no
        evidence of its own, the content artifacts behind the evidence and ending
        evidence of every version reached through `split_of_version_id` and through
        a `retracted`/`corrected` change link (the from-version), repeating up to
        `max_depth` and cycle-safe. Exceeding the depth or revisiting a version
        raises `AttestationClosureRefused`, which refuses the whole read
        non-disclosingly."""
        seen: set[UUID] = set()
        frontier = [version_id]
        refs: list[UUID] = []
        for _ in range(max_depth + 1):
            if not frontier:
                break
            rows = (
                (
                    await self._session.execute(
                        select(CanonicalFactVersionRow).where(
                            CanonicalFactVersionRow.id.in_(frontier)
                        )
                    )
                )
                .scalars()
                .all()
            )
            nxt: list[UUID] = []
            expandable: list[UUID] = []
            for row in rows:
                if row.id in seen:
                    raise AttestationClosureRefused("cycle")
                seen.add(row.id)
                if row.id != version_id:
                    refs.extend(UUID(e) for e in row.evidence.get("refs", []))
                    refs.extend(UUID(e) for e in row.evidence.get("ending_refs", []))
                # A version holding its own evidence attests by it; only an evidence-less
                # (copied-attestation) version continues the walk.
                if row.id == version_id or not row.evidence.get("refs"):
                    expandable.append(row.id)
                    if row.split_of_version_id is not None:
                        nxt.append(row.split_of_version_id)
            links = (
                (
                    await self._session.execute(
                        select(CanonicalFactChangeRow.from_version_id).where(
                            CanonicalFactChangeRow.to_version_id.in_(expandable),
                            CanonicalFactChangeRow.reason.in_(("retracted", "corrected")),
                            CanonicalFactChangeRow.from_version_id.is_not(None),
                        )
                    )
                )
                .scalars()
                .all()
            )
            nxt.extend(v for v in links if v is not None)
            frontier = sorted(set(nxt), key=str)
        else:
            if frontier:
                raise AttestationClosureRefused("depth")
        return await self.evidence_artifact_keys(tuple(dict.fromkeys(refs)), scope=scope)

    async def lock_slot(self, slot_id: UUID) -> tuple[UUID, UUID] | None:
        row = (
            await self._session.execute(
                select(FactSlotRow.tenant_id, FactSlotRow.knowledge_base_id)
                .where(FactSlotRow.id == slot_id)
                .with_for_update()
            )
        ).first()
        return (row.tenant_id, row.knowledge_base_id) if row is not None else None

    async def get_slot(self, slot_id: UUID) -> tuple[UUID, UUID] | None:
        """Same lookup as `lock_slot` without the row lock — used by the read-only
        `GET /facts/{factSlotId}` route, which never contends with a commit."""
        row = (
            await self._session.execute(
                select(FactSlotRow.tenant_id, FactSlotRow.knowledge_base_id).where(
                    FactSlotRow.id == slot_id
                )
            )
        ).first()
        return (row.tenant_id, row.knowledge_base_id) if row is not None else None

    async def slot_identity_version(self, slot_id: UUID) -> int | None:
        """F0007 identity version: 1, or None for a legacy pilot slot (ADR-0078 D1)."""
        return await self._session.scalar(
            select(FactSlotRow.identity_version).where(FactSlotRow.id == slot_id)
        )

    async def evidence_document_dates(
        self, refs: Sequence[UUID], *, authorized_scope: tuple[UUID, UUID]
    ) -> dict[UUID, DocumentDate | None]:
        """ADR-0078 D4: evidence -> content artifact -> document version -> the
        current F0004 date selection (highest sequence). A current selection that
        clears the date (no candidate) leaves the document undated, as the F0004
        read does. Refs outside the authorized scope, or not registered as
        assertion evidence, are undated. No clock is consulted."""
        if not refs:
            return {}
        tenant_id, knowledge_base_id = authorized_scope
        evidence = (
            await self._session.execute(
                select(AssertionEvidence.id, ContentArtifact.document_version_id)
                .join(ContentArtifact, ContentArtifact.id == AssertionEvidence.artifact_id)
                .where(
                    AssertionEvidence.id.in_(refs),
                    AssertionEvidence.tenant_id == tenant_id,
                    AssertionEvidence.knowledge_base_id == knowledge_base_id,
                    ContentArtifact.tenant_id == tenant_id,
                    ContentArtifact.knowledge_base_id == knowledge_base_id,
                )
            )
        ).all()
        versions = {row.document_version_id for row in evidence}
        selections = content_tables.document_date_selection
        candidates = content_tables.document_date_candidate
        latest = (
            select(
                selections.c.document_version_id,
                selections.c.candidate_id,
                func.row_number()
                .over(
                    partition_by=selections.c.document_version_id,
                    order_by=selections.c.sequence.desc(),
                )
                .label("rank"),
            )
            .where(
                selections.c.document_version_id.in_(versions),
                selections.c.tenant_id == tenant_id,
                selections.c.knowledge_base_id == knowledge_base_id,
            )
            .subquery()
        )
        dated = (
            (
                await self._session.execute(
                    select(
                        latest.c.document_version_id,
                        candidates.c.date_value,
                        candidates.c.date_precision,
                    )
                    .join(candidates, candidates.c.id == latest.c.candidate_id)
                    .where(latest.c.rank == 1)
                )
            ).all()
            if versions
            else []
        )
        by_version = {
            row.document_version_id: DocumentDate(row.date_value, DatePrecision(row.date_precision))
            for row in dated
        }
        found = {row.id: by_version.get(row.document_version_id) for row in evidence}
        return {ref: found.get(ref) for ref in refs}

    async def evidence_artifact_keys(
        self, refs: Sequence[UUID], *, scope: tuple[UUID, UUID]
    ) -> tuple[ResourceKey, ...]:
        """Content artifacts behind evidence refs, for the GET's attestation READ
        checks (ADR-0078 D4, the F0007 SEC-F7-02 pattern)."""
        if not refs:
            return ()
        rows = (
            await self._session.execute(
                select(AssertionEvidence.artifact_id).where(
                    AssertionEvidence.id.in_(refs),
                    AssertionEvidence.tenant_id == scope[0],
                    AssertionEvidence.knowledge_base_id == scope[1],
                )
            )
        ).scalars()
        return tuple(
            ResourceKey(ResourceType.CONTENT_ARTIFACT, artifact_id)
            for artifact_id in sorted(set(rows), key=str)
        )

    async def current_attesting_artifact_keys(
        self,
        slot_id: UUID,
        *,
        scope: tuple[UUID, UUID],
        valid_from: datetime | None,
        valid_to: datetime | None,
    ) -> tuple[ResourceKey, ...]:
        """SEC-F8-NEW-01: the documents behind the attestation dates of current
        temporal-v1 versions whose valid range meets the window `[valid_from,
        valid_to)` (None is unbounded). A commit whose response could repeat those
        dates in remainders must READ-check them in its own unit of work."""
        query = select(CanonicalFactVersionRow).where(
            CanonicalFactVersionRow.slot_id == slot_id,
            func.upper_inf(CanonicalFactVersionRow.recorded),
            CanonicalFactVersionRow.temporal_contract.is_not(None),
        )
        rows = (await self._session.execute(query)).scalars().all()
        refs: list[UUID] = []
        closure: list[ResourceKey] = []
        for row in rows:
            version = _fact_version_from_row(row)
            temporal = version.temporal
            if temporal is None or not any(
                (temporal.attested_from, temporal.attested_through, temporal.attested_to)
            ):
                continue
            if (
                valid_to is not None
                and version.valid_start is not None
                and version.valid_start >= valid_to
            ):
                continue
            end = version.valid_end
            if valid_from is not None and end is not None and end <= valid_from:
                continue
            refs.extend((*version.evidence_refs, *version.ending_evidence_refs))
            if not version.evidence_refs:
                # ADR-0083 D4a: copied attestation of an evidence-less version (a
                # retraction successor or its remainder) needs its source closure.
                closure.extend(await self.attestation_source_keys(version.id, scope=scope))
        direct = await self.evidence_artifact_keys(tuple(dict.fromkeys(refs)), scope=scope)
        return tuple(sorted({*direct, *closure}, key=lambda k: (k.type.value, str(k.id))))

    async def next_version_after(
        self, slot_id: UUID, *, valid_after: datetime, known_as_of: datetime
    ) -> FactVersion | None:
        """ADR-0078 D9 step 2: the version visible at `known_as_of` with the
        smallest lower valid bound strictly after `valid_after`."""
        row = (
            await self._session.execute(
                select(CanonicalFactVersionRow)
                .where(
                    CanonicalFactVersionRow.slot_id == slot_id,
                    CanonicalFactVersionRow.recorded.op("@>")(known_as_of),
                    func.lower(CanonicalFactVersionRow.valid) > valid_after,
                )
                .order_by(func.lower(CanonicalFactVersionRow.valid))
                .limit(1)
            )
        ).scalar_one_or_none()
        return _fact_version_from_row(row) if row is not None else None

    async def current_versions(self, slot_id: UUID) -> tuple[FactVersion, ...]:
        rows = (
            (
                await self._session.execute(
                    select(CanonicalFactVersionRow).where(
                        CanonicalFactVersionRow.slot_id == slot_id,
                        func.upper_inf(CanonicalFactVersionRow.recorded),
                    )
                )
            )
            .scalars()
            .all()
        )
        return tuple(_fact_version_from_row(row) for row in rows)

    async def close_recorded(self, version_id: UUID, at: datetime) -> None:
        row = await self._session.get(CanonicalFactVersionRow, version_id)
        if row is not None:
            row.recorded = _to_pg_range(TimeRange(row.recorded.lower, at))
            await self._session.flush()

    async def resolve_at(
        self, slot_id: UUID, *, valid_as_of: datetime, known_as_of: datetime
    ) -> FactVersion | None:
        """Read-side lookup for `GET /facts/{factSlotId}` (master blueprint section
        109.2: `valid @> validAsOf AND recorded @> knownAsOf`). Not part of
        `FactCommitRepository` — the commit algorithm never needs point lookups."""
        row = (
            await self._session.execute(
                select(CanonicalFactVersionRow).where(
                    CanonicalFactVersionRow.slot_id == slot_id,
                    CanonicalFactVersionRow.valid.op("@>")(valid_as_of),
                    CanonicalFactVersionRow.recorded.op("@>")(known_as_of),
                )
            )
        ).scalar_one_or_none()
        return _fact_version_from_row(row) if row is not None else None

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
    ) -> None:
        evidence: dict[str, list[str]] = {"refs": [str(e) for e in evidence_refs]}
        if ending_evidence_refs:
            evidence["ending_refs"] = [str(e) for e in ending_evidence_refs]
        columns = _temporal_columns(temporal)
        if split_of_version_id is not None:
            columns["split_of_version_id"] = split_of_version_id
        self._session.add(
            CanonicalFactVersionRow(
                id=version_id,
                slot_id=slot_id,
                tenant_id=tenant_id,
                knowledge_base_id=knowledge_base_id,
                value=value,
                valid=_to_pg_range(valid),
                recorded=_to_pg_range(recorded),
                change_reason=change_reason.value if change_reason else None,
                evidence=evidence,
                review_decision_id=review_decision_id,
                commit_id=commit_id,
                source_received_at=source_received_at,
                artifact_created_at=artifact_created_at,
                assertion_created_at=assertion_created_at,
                canonical_accepted_at=canonical_accepted_at,
                **columns,
            )
        )
        await self._session.flush()

    async def insert_change(
        self,
        *,
        reason: ChangeReason,
        from_version_id: UUID | None,
        to_version_id: UUID,
        tenant_id: UUID,
        knowledge_base_id: UUID,
    ) -> None:
        self._session.add(
            CanonicalFactChangeRow(
                id=uuid4(),
                reason=reason.value,
                from_version_id=from_version_id,
                to_version_id=to_version_id,
                tenant_id=tenant_id,
                knowledge_base_id=knowledge_base_id,
            )
        )
        await self._session.flush()

    async def register_commit(
        self,
        *,
        commit_id: UUID,
        tenant_id: UUID,
        knowledge_base_id: UUID,
        authorization_decision_id: UUID | None,
        at: datetime,
    ) -> None:
        """Commit ownership registry row; the outbox references it (F0002-S0001)."""
        self._session.add(
            CanonicalCommitRow(
                id=commit_id,
                tenant_id=tenant_id,
                knowledge_base_id=knowledge_base_id,
                authorization_decision_id=authorization_decision_id,
                created_at=at,
            )
        )
        await self._session.flush()

    async def write_outbox(self, commit_id: UUID, payload: dict) -> None:
        """The versioned `semantic-commit-event/v1` envelope (F0018-S0006 AC1/AC5)."""
        commit = await self._session.get(CanonicalCommitRow, commit_id)
        assert commit is not None  # registered in this unit of work
        event = semantic_event_row(
            commit,
            SemanticEventType.CANONICAL_COMMITTED,
            version_ids=payload["fact_version_ids"],
            ref_ids=[payload["slot_id"]],
        )
        self._session.add(event)
        await self._session.flush()

    async def verify_acceptance(self, proof: AcceptanceProof) -> None:
        """F0018: the attempt belongs to this slot and owner, and its allowed commit
        decision is staged as succeeded for the same slot."""
        attempts = commit_models.commit_attempt.c
        principal_id = await self._session.scalar(
            select(attempts.principal_id).where(
                attempts.id == proof.attempt_id,
                attempts.slot_id == proof.slot_id,
                attempts.tenant_id == proof.tenant_id,
                attempts.knowledge_base_id == proof.knowledge_base_id,
                # Single use: a decision that already accepted a commit accepts no other.
                ~select(CanonicalCommitRow.id)
                .where(
                    CanonicalCommitRow.authorization_decision_id == proof.authorization_decision_id
                )
                .exists(),
            )
        )
        decisions = await self._session.run_sync(decision_records, proof.authorization_decision_id)
        if principal_id is None or not any(
            d.actor_principal_id == principal_id
            and d.resource_type == ResourceType.FACT_SLOT.value
            and d.resource_id == proof.slot_id
            and d.action == Action.COMMIT.value
            and d.decision
            and d.operation_outcome == "succeeded"
            for d in decisions
        ):
            raise AcceptanceRefused("no recorded acceptance")
