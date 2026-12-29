"""Ports of the governed commit package. `brain_persistence` implements them; nothing
here imports it. Every method runs in the caller's unit of work and commits nothing
unless its docstring says so."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from brain_domain.assertions import SourceAccessProof
from brain_domain.authx import AuthorizationDecision, ResourceKey
from brain_domain.commits import (
    ApplicabilityKey,
    AssertionRevision,
    CommitBasis,
    CommitIdentity,
    DerivationDependencies,
    LifecycleRecordRequest,
    OperatorAction,
    OperatorReceipt,
    PolicyVersionRef,
    ReasonFamily,
    ResultRef,
    SemanticEventType,
    SourceAttestation,
    SourcePolicyRelease,
    SourcePolicySelection,
    VerifiedOperatorContext,
)
from brain_domain.facts import CommitProposal, CommitResult

type Scope = tuple[UUID, UUID]


@dataclass(frozen=True, slots=True)
class AuthorizedMutation:
    """What an allowed primary commit decision establishes for one unit of work."""

    principal_id: UUID
    scope: Scope
    slot_id: UUID
    decision_id: UUID
    trace_id: str


@dataclass(frozen=True, slots=True)
class SlotFacts:
    slot_id: UUID
    predicate_key: str
    predicate_release_ref: str | None
    identity_version: int | None


@dataclass(frozen=True, slots=True)
class Statement:
    """What one cited assertion says: about which predicate, and which answer."""

    assertion_id: UUID
    predicate: str
    value: Mapping[str, Any]
    qualified: bool = False
    """It states qualifiers. No released mapping compares them with those of a slot."""


@dataclass(frozen=True, slots=True)
class CitedDocument:
    """One cited document version and the evidence it carries for this proposal."""

    document_version_id: UUID
    assertion_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class CitedSources:
    """`statements` holds the assertions cited for the answer itself. Ending evidence,
    uncited evidence behind a derivation input and a reviewed missing answer state none."""

    assertions: tuple[AssertionRevision, ...]
    documents: tuple[CitedDocument, ...]
    artifact_ids: tuple[UUID, ...]
    statements: tuple[Statement, ...] = ()


@dataclass(frozen=True, slots=True)
class BoundContext:
    context_id: UUID
    context_key: str


@dataclass(frozen=True, slots=True)
class SourceAuthority:
    """Server state read under the policy and source locks. `attestations` maps a
    document version to its one current attestation for the bound context."""

    context: BoundContext | None
    releases: tuple[SourcePolicyRelease, ...]
    attestations: Mapping[UUID, SourceAttestation]
    withdrawn: frozenset[UUID]
    ontology_release_ref: str


@dataclass(frozen=True, slots=True)
class SourceKeys:
    """`evidence` is exactly the set the F0006 source proof covers; `other` is
    authorized too but stays out of that proof."""

    evidence: frozenset[ResourceKey]
    other: frozenset[ResourceKey]


@dataclass(frozen=True, slots=True)
class AttemptReservation:
    attempt_id: UUID
    matches: bool
    accepted: CommitResult | None


@dataclass(frozen=True, slots=True)
class Acceptance:
    attempt_id: UUID
    result: CommitResult
    selection: SourcePolicySelection
    context: BoundContext
    basis: CommitBasis
    fingerprint: bytes


@dataclass(frozen=True, slots=True)
class RefusalMetadata:
    attempt_id: UUID
    outcome: str
    reason_code: str
    policy: PolicyVersionRef | None
    referral_id: UUID | None


@dataclass(frozen=True, slots=True)
class ReferralRequest:
    attempt_id: UUID
    family: ReasonFamily
    reason_code: str
    fingerprint: bytes
    anchor: UUID
    cited: CitedSources


@dataclass(frozen=True, slots=True)
class AttemptRecord:
    attempt_id: UUID
    slot_id: UUID
    principal_id: UUID
    outcome: str
    reason_code: str | None
    result: CommitResult | None
    referral_id: UUID | None
    review_item_id: UUID | None


class OperatorAuthority(Protocol):
    async def lock_capability(
        self,
        principal_id: UUID,
        scope: Scope,
        action: OperatorAction,
        target_id: UUID | None,
        at: datetime,
    ) -> tuple[UUID, int, datetime] | None:
        """`(capability_id, revision, expires_at)` of one current matching capability,
        locked until the transaction ends, or None."""
        ...


class CommitStore(OperatorAuthority, Protocol):
    async def owner(self, slot_id: UUID) -> Scope | None:
        """The slot's tenant and knowledge base, metadata only."""
        ...

    async def slot(self, slot_id: UUID, scope: Scope) -> SlotFacts | None: ...

    async def rests_on_deleted(self, slot_id: UUID) -> bool:
        """Whether anything the slot rests on, as written so far, has a tombstone."""
        ...

    async def source_keys(
        self,
        proposal: CommitProposal,
        ending_refs: Sequence[UUID],
        derivation: DerivationDependencies | None,
        window: tuple[datetime | None, datetime | None] | None,
        scope: Scope,
    ) -> SourceKeys:
        """Every resource the caller must be able to READ, from metadata only."""
        ...

    def source_access_proof(
        self, decisions: Sequence[AuthorizationDecision]
    ) -> SourceAccessProof | None: ...

    async def attesting_keys(
        self, refs: Sequence[UUID], scope: Scope
    ) -> tuple[ResourceKey, ...]: ...

    async def cited(
        self,
        proposal: CommitProposal,
        ending_refs: Sequence[UUID],
        derivation: DerivationDependencies | None,
        scope: Scope,
    ) -> CitedSources | None:
        """The exact cited assertions and documents, or None when any reference does not
        resolve in this tenant and knowledge base."""
        ...

    async def lock_cited(
        self, slot_id: UUID, cited: CitedSources | None, input_slots: Sequence[UUID]
    ) -> None:
        """Shared locks on every cited document version and assertion, then on the slot and
        the input slots. Withdrawal, attestation, binding and deletion take them exclusively."""
        ...

    async def source_authority(
        self,
        slot: SlotFacts,
        document_ids: Sequence[UUID],
        scope: Scope,
        *,
        domain: str,
        lock: bool,
    ) -> SourceAuthority: ...

    async def reserve_attempt(
        self, identity: CommitIdentity, normalized: bytes, at: datetime
    ) -> AttemptReservation: ...

    async def accepted_before(self, identity: CommitIdentity, normalized: bytes) -> bool:
        """Whether these exact bytes were already accepted under this key."""
        ...

    async def tighten_slot(
        self,
        slot_id: UUID,
        artifact_ids: Sequence[UUID],
        input_slot_ids: Sequence[UUID],
        scope: Scope,
    ) -> None:
        """Make the slot depend on these documents and, for a derived fact, on the slots
        of its inputs. Restrictions are only added."""
        ...

    async def result_keys(self, result: CommitResult, scope: Scope) -> tuple[ResourceKey, ...]:
        """Documents whose dates the commit response discloses."""
        ...

    async def record_acceptance(
        self, context: AuthorizedMutation, acceptance: Acceptance, at: datetime
    ) -> None:
        """Source basis, ACCEPTED event and closure of referrals for the fingerprint."""
        ...

    async def record_refusal(
        self, context: AuthorizedMutation, refusal: RefusalMetadata, at: datetime
    ) -> None: ...

    async def refer(
        self, context: AuthorizedMutation, request: ReferralRequest, at: datetime
    ) -> tuple[UUID, UUID]:
        """`(referral_id, review_item_id)`: the existing open or closed referral of this
        fingerprint, or a new one with its review item."""
        ...

    async def attempt(self, attempt_id: UUID) -> AttemptRecord | None: ...

    def classify(self, failure: Exception) -> str | None:
        """The refusal code of a storage or source-eligibility failure, if it has one."""
        ...


class DerivationStore(Protocol):
    async def resolve_result(self, result: ResultRef, scope: Scope) -> UUID | None:
        """The commit that owns an existing result, or None."""
        ...

    async def input_edges(
        self, version_ids: Sequence[UUID], scope: Scope
    ) -> Mapping[UUID, tuple[UUID, tuple[UUID, ...], tuple[UUID, ...]]]:
        """version -> (slot, its own derivation inputs, its evidence refs)."""
        ...

    async def decision_is_current(self, decision_id: UUID, scope: Scope) -> bool: ...

    async def insert_derivation(
        self,
        commit_id: UUID,
        result: ResultRef,
        dependencies: DerivationDependencies,
        evidence: Mapping[UUID, tuple[UUID, ...]],
        at: datetime,
    ) -> UUID: ...


class SourcePolicyStore(Protocol):
    async def lock_key(self, key: ApplicabilityKey) -> None: ...

    async def release(self, ref: PolicyVersionRef, scope: Scope) -> SourcePolicyRelease | None: ...

    async def active_releases(self, key: ApplicabilityKey) -> tuple[SourcePolicyRelease, ...]: ...

    async def insert_release(
        self, release: SourcePolicyRelease, operator: VerifiedOperatorContext, at: datetime
    ) -> UUID: ...

    async def select_release(
        self,
        release: SourcePolicyRelease,
        operator: VerifiedOperatorContext,
        *,
        activate: bool,
        reason: str | None,
        approval_ref: str,
        at: datetime,
    ) -> UUID: ...

    async def lock_source(self, document_version_id: UUID, scope: Scope) -> bool:
        """Exclusive source lock; False when the document version is not in scope."""
        ...

    async def current_attestation(
        self, document_version_id: UUID, context_key: str, scope: Scope
    ) -> SourceAttestation | None: ...

    async def attestation(self, attestation_id: UUID, scope: Scope) -> SourceAttestation | None: ...

    async def attestation_ended(self, attestation_id: UUID) -> bool: ...

    async def insert_attestation(
        self, attestation: SourceAttestation, operator: VerifiedOperatorContext, at: datetime
    ) -> None: ...

    async def end_attestation(
        self,
        attestation: SourceAttestation,
        operator: VerifiedOperatorContext,
        *,
        event_type: str,
        reason: str,
        approval_ref: str,
        at: datetime,
    ) -> UUID: ...

    async def bind_context(
        self,
        slot_id: UUID,
        attestation: SourceAttestation,
        operator: VerifiedOperatorContext,
        *,
        approval_ref: str,
        at: datetime,
    ) -> UUID | None:
        """The new binding, or None when the slot is not in scope."""
        ...


class LifecycleWriter(Protocol):
    async def insert_lifecycle(
        self,
        request: LifecycleRecordRequest,
        *,
        commit_id: UUID,
        actor_id: UUID,
        authorization_ref: str,
        stage: str,
        at: datetime,
    ) -> None: ...


class RetractionStore(LifecycleWriter, Protocol):
    async def retraction_links(self, commit_id: UUID, successor_id: UUID) -> tuple[UUID, UUID]:
        """`(change_id, retracted_version_id)` of a reviewed retraction commit."""
        ...

    async def derived_from(self, version_id: UUID, scope: Scope) -> tuple[UUID, ...]: ...


class LifecycleStore(LifecycleWriter, Protocol):
    async def lock_source(self, document_version_id: UUID, scope: Scope) -> bool: ...

    async def is_withdrawn(self, document_version_id: UUID, scope: Scope) -> bool: ...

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
        """False when no such current grant exists for that principal in scope."""
        ...

    async def lock_targets(self, targets: Sequence[tuple[str, UUID]], scope: Scope) -> None:
        """Exclusive locks on `(kind, id)` deletion targets, in the order commits use, so
        that a commit that cites one lands before the deletion or sees it."""
        ...

    async def tombstone_target_exists(self, kind: str, target_id: UUID, scope: Scope) -> bool: ...

    async def lifecycle_records(self, scope: Scope) -> tuple[Mapping[str, Any], ...]: ...


class OperatorStore(SourcePolicyStore, LifecycleStore, OperatorAuthority, Protocol):
    async def reserved_command(
        self, operator: VerifiedOperatorContext, operation: str
    ) -> tuple[bytes, OperatorReceipt] | None:
        """Take the command-key lock and return the stored payload and receipt."""
        ...

    async def register_command(
        self, operator: VerifiedOperatorContext, event_type: SemanticEventType, at: datetime
    ) -> tuple[UUID, UUID]:
        """Reserve `(commit_id, event_id)`: the owning registry row of the command."""
        ...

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
        """Outbox event, operational audit and the receipt row."""
        ...

    async def audit_denial(
        self,
        principal_id: UUID,
        scope: Scope,
        action: OperatorAction,
        operation: str,
        trace_id: str,
        at: datetime,
    ) -> None: ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


@dataclass(frozen=True, slots=True)
class LeasedDelivery:
    delivery_id: UUID
    event_id: UUID
    commit_id: UUID
    fence: int
    attempts: int
    payload: Mapping[str, Any]
    created_at: datetime


@dataclass(frozen=True, slots=True)
class DeliveryBacklog:
    pending: int
    failed_attempts: int
    oldest_pending_at: datetime | None


class DeliveryStore(Protocol):
    """Each method is one short transaction that the adapter commits itself."""

    async def lease(
        self, consumer_id: str, version: str, generation: int, scope: Scope, *, limit: int
    ) -> tuple[LeasedDelivery, ...]: ...

    async def deliver(
        self,
        delivery: LeasedDelivery,
        consumer_id: str,
        version: str,
        generation: int,
        scope: Scope,
        *,
        age_source_commit_id: UUID,
        payload_sha256: str,
    ) -> None:
        """Receipt, attempt and acknowledgement together. Raises `FenceLost` when the
        lease moved on and `ReceiptMismatch` when the identity holds other bytes."""
        ...

    async def fail(
        self, delivery: LeasedDelivery, scope: Scope, *, reason: str, retry_at: datetime
    ) -> None: ...

    async def backlog(
        self, consumer_id: str, version: str, generation: int, scope: Scope
    ) -> DeliveryBacklog: ...
