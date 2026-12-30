"""F0018 governed-commit carriers and the refusal taxonomy (ADR-0086). No I/O.

A caller's `CommitBasis` is an expectation; the server's own rows decide. Nothing
here grants authority.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from brain_domain.fact_answers import AnswerReason
from brain_domain.facts import CommitResult
from brain_domain.temporal import TemporalReason


class SourceFamily(StrEnum):
    AUTHENTICATED_ISSUED_PACKAGE = "AUTHENTICATED_ISSUED_PACKAGE"
    SUBMISSION = "SUBMISSION"
    BROKER_CORRESPONDENCE = "BROKER_CORRESPONDENCE"
    POLICY_ADMINISTRATION_OBSERVATION = "POLICY_ADMINISTRATION_OBSERVATION"
    AUTHORIZED_DECISION_RECORD = "AUTHORIZED_DECISION_RECORD"


class Disposition(StrEnum):
    AUTHORITATIVE = "AUTHORITATIVE"
    ADVISORY = "ADVISORY"
    REQUESTED_TERMS = "REQUESTED_TERMS"


class OperatorAction(StrEnum):
    """The closed capability list. `EXECUTE_CANONICAL_COMMIT` is a commit ceiling,
    not an operator command."""

    RELEASE_SOURCE_POLICY = "release_source_policy"
    ACTIVATE_SOURCE_POLICY = "activate_source_policy"
    ATTEST_SOURCE = "attest_source"
    REVOKE_ATTESTATION = "revoke_attestation"
    BIND_COMMIT_CONTEXT = "bind_commit_context"
    WITHDRAW_SOURCE = "withdraw_source"
    REVOKE_ACCESS = "revoke_access"
    RECORD_DELETION = "record_deletion"
    EXECUTE_CANONICAL_COMMIT = "execute_canonical_commit"


class SemanticEventType(StrEnum):
    CANONICAL_COMMITTED = "CANONICAL_COMMITTED"
    SOURCE_POLICY_RELEASED = "SOURCE_POLICY_RELEASED"
    SOURCE_POLICY_ACTIVATED = "SOURCE_POLICY_ACTIVATED"
    SOURCE_POLICY_DEACTIVATED = "SOURCE_POLICY_DEACTIVATED"
    SOURCE_ATTESTED = "SOURCE_ATTESTED"
    SOURCE_ATTESTATION_REVOKED = "SOURCE_ATTESTATION_REVOKED"
    COMMIT_CONTEXT_BOUND = "COMMIT_CONTEXT_BOUND"
    LIFECYCLE_RECORDED = "LIFECYCLE_RECORDED"


class ReferralEventType(StrEnum):
    OPENED = "OPENED"
    REASON_CHANGED = "REASON_CHANGED"
    ANNOTATED = "ANNOTATED"
    ITEM_REPLACED = "ITEM_REPLACED"
    CLOSED_CORRECTED = "CLOSED_CORRECTED"
    CLOSED_REJECTED = "CLOSED_REJECTED"
    CLOSED_ACCEPTED = "CLOSED_ACCEPTED"


CLOSING_EVENTS = frozenset(
    {
        ReferralEventType.CLOSED_CORRECTED,
        ReferralEventType.CLOSED_REJECTED,
        ReferralEventType.CLOSED_ACCEPTED,
    }
)


class TombstoneKind(StrEnum):
    DOCUMENT_VERSION = "DOCUMENT_VERSION"
    CONTENT_ARTIFACT = "CONTENT_ARTIFACT"
    ASSERTION = "ASSERTION"
    FACT_VERSION = "FACT_VERSION"


# --- refusal taxonomy -----------------------------------------------------------


class CommitReason(StrEnum):
    """Codes F0018 adds. The shipped temporal and answer codes keep their enums."""

    SOURCE_AUTHORITY_REQUIRED = "source_authority_required"
    SOURCE_AUTHORITY_NO_RULE = "source_authority_no_rule"
    SOURCE_ATTESTATION_REQUIRED = "source_attestation_required"
    SOURCE_WITHDRAWN = "source_withdrawn"
    SOURCE_AUTHORITY_CONFLICT = "source_authority_conflict"
    SOURCE_NOT_AUTHORITATIVE = "source_not_authoritative"
    INVALID_REQUEST = "invalid_request"
    INVALID_RANGE = "invalid_range"
    # Shipped uppercase wire form (F0006).
    ASSERTION_INELIGIBLE = "ASSERTION_INELIGIBLE"
    DERIVATION_CLOSURE_REFUSED = "derivation_closure_refused"
    STALE_VERSION = "stale_version"
    CONCURRENT_COMMIT = "concurrent_commit"
    TEMPORAL_CONFLICT = "temporal_conflict"
    SOURCE_BASIS_STALE = "source_basis_stale"
    IDEMPOTENCY_PAYLOAD_MISMATCH = "idempotency_payload_mismatch"
    UNAVAILABLE = "unavailable"
    CONTRACT_INVARIANT_FAILED = "contract_invariant_failed"


class ReasonFamily(StrEnum):
    SOURCE_AUTHORITY = "SOURCE_AUTHORITY"
    TEMPORAL_ADJUDICATION = "TEMPORAL_ADJUDICATION"


@dataclass(frozen=True, slots=True)
class RefusalClass:
    status: int
    family: ReasonFamily | None = None

    @property
    def refers(self) -> bool:
        return self.family is not None


_ADJUDICABLE = frozenset(
    {
        TemporalReason.START_UNATTESTED,
        TemporalReason.ATTESTATION_MISMATCH,
        TemporalReason.SUCCESSION_START_UNANCHORED,
        TemporalReason.STATE_SUPERSESSION_REFUSED,
        TemporalReason.ETERNAL_CONFLICT,
    }
)
_REFERRED = RefusalClass(202, ReasonFamily.SOURCE_AUTHORITY)

REFUSALS: dict[str, RefusalClass] = {
    CommitReason.SOURCE_AUTHORITY_REQUIRED.value: _REFERRED,
    CommitReason.SOURCE_AUTHORITY_NO_RULE.value: _REFERRED,
    CommitReason.SOURCE_ATTESTATION_REQUIRED.value: _REFERRED,
    CommitReason.SOURCE_WITHDRAWN.value: _REFERRED,
    CommitReason.SOURCE_AUTHORITY_CONFLICT.value: _REFERRED,
    CommitReason.SOURCE_NOT_AUTHORITATIVE.value: _REFERRED,
    CommitReason.INVALID_REQUEST.value: RefusalClass(400),
    CommitReason.INVALID_RANGE.value: RefusalClass(400),
    CommitReason.ASSERTION_INELIGIBLE.value: RefusalClass(422),
    CommitReason.DERIVATION_CLOSURE_REFUSED.value: RefusalClass(422),
    CommitReason.STALE_VERSION.value: RefusalClass(409),
    CommitReason.CONCURRENT_COMMIT.value: RefusalClass(409),
    CommitReason.TEMPORAL_CONFLICT.value: RefusalClass(409),
    CommitReason.SOURCE_BASIS_STALE.value: RefusalClass(409),
    CommitReason.IDEMPOTENCY_PAYLOAD_MISMATCH.value: RefusalClass(409),
    CommitReason.UNAVAILABLE.value: RefusalClass(503),
    CommitReason.CONTRACT_INVARIANT_FAILED.value: RefusalClass(500),
    **{
        reason.value: RefusalClass(
            422, ReasonFamily.TEMPORAL_ADJUDICATION if reason in _ADJUDICABLE else None
        )
        for reason in TemporalReason
    },
    **{reason.value.lower(): RefusalClass(422) for reason in AnswerReason},
}
"""Every code reachable after authorized proposal resolution. A code that is absent
is a build error (`test_refusal_taxonomy`), never a silent default."""


class CommitRefused(Exception):
    """A classified refusal. It carries a machine code and nothing else that could
    disclose: no source text, SQL detail or credential."""

    def __init__(
        self,
        code: str,
        *,
        current_basis: CommitBasis | None = None,
        assertion_ids: tuple[UUID, ...] = (),
    ) -> None:
        super().__init__(code)
        self.code = code
        self.classification = REFUSALS[code]
        self.current_basis = current_basis
        # The cited assertions that caused the refusal; they choose a referral's anchor.
        self.assertion_ids = assertion_ids


class OperatorRefused(Exception):
    """A refused operator command: a stable sanitized code, no detail."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


# --- source policy --------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PolicyVersionRef:
    policy_id: UUID
    version: int


@dataclass(frozen=True, slots=True)
class EffectiveInterval:
    """Half-open business-time interval; None is unbounded."""

    start: datetime | None
    end: datetime | None

    def covers(self, start: datetime | None, end: datetime | None) -> bool:
        return (self.start is None or (start is not None and self.start <= start)) and (
            self.end is None or (end is not None and end <= self.end)
        )

    def overlaps(self, other: EffectiveInterval) -> bool:
        return (self.start is None or other.end is None or self.start < other.end) and (
            other.start is None or self.end is None or other.start < self.end
        )


@dataclass(frozen=True, slots=True)
class ApplicabilityKey:
    tenant_id: UUID
    knowledge_base_id: UUID
    domain: str
    predicate_key: str
    context_key: str


@dataclass(frozen=True, slots=True)
class SourcePolicyRule:
    rule_id: str
    source_family: SourceFamily
    disposition: Disposition


@dataclass(frozen=True, slots=True)
class SourcePolicyRelease:
    ref: PolicyVersionRef
    key: ApplicabilityKey
    effective: EffectiveInterval
    rules: tuple[SourcePolicyRule, ...]
    approval_ref: str


@dataclass(frozen=True, slots=True)
class SourceAttestation:
    attestation_id: UUID
    tenant_id: UUID
    knowledge_base_id: UUID
    document_version_id: UUID
    source_family: SourceFamily
    context_key: str
    approval_ref: str


@dataclass(frozen=True, slots=True)
class SourcePolicySelection:
    policy_id: UUID
    version: int
    rule_id: str
    attestation_ids: tuple[UUID, ...]
    disposition: Literal["AUTHORITATIVE", "ADVISORY", "REQUESTED_TERMS"]


# --- commit basis and attempts --------------------------------------------------


@dataclass(frozen=True, slots=True, order=True)
class AssertionRevision:
    assertion_id: UUID
    revision: int


@dataclass(frozen=True, slots=True, order=True)
class DerivationInput:
    slot_id: UUID
    version_id: UUID


@dataclass(frozen=True, slots=True)
class DerivationDependencies:
    tenant_id: UUID
    knowledge_base_id: UUID
    rule_ref: str
    rule_version: str
    decision_record_id: UUID
    inputs: tuple[DerivationInput, ...]
    evidence_refs: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class CommitBasis:
    """`context_key` and `expected_source_policy` are None when none is expected."""

    context_key: str | None
    assertions: tuple[AssertionRevision, ...]
    ontology_release_ref: str
    contract_bundle_sha256: str
    source_attestation_ids: tuple[UUID, ...]
    expected_source_policy: PolicyVersionRef | None
    derivation: DerivationDependencies | None = None

    def matches(self, current: CommitBasis) -> bool:
        """Set-valued members compare without order; `derivation` is caller input
        with no server counterpart."""
        return (
            self.context_key == current.context_key
            and set(self.assertions) == set(current.assertions)
            and self.ontology_release_ref == current.ontology_release_ref
            and self.contract_bundle_sha256 == current.contract_bundle_sha256
            and set(self.source_attestation_ids) == set(current.source_attestation_ids)
            and self.expected_source_policy == current.expected_source_policy
        )


@dataclass(frozen=True, slots=True)
class CommitIdentity:
    tenant_id: UUID
    knowledge_base_id: UUID
    principal_id: UUID
    slot_id: UUID
    idempotency_key: str


type AttemptOutcome = Literal["ACCEPTED", "REPLAYED", "REVIEW_REQUIRED", "REFUSED"]


@dataclass(frozen=True, slots=True)
class CommitAttemptResult:
    attempt_id: UUID
    outcome: AttemptOutcome
    reason_code: str | None
    commit_result: CommitResult | None
    referral_id: UUID | None


@dataclass(frozen=True, slots=True)
class ResultRef:
    kind: Literal["FACT_VERSION", "ASSESSMENT"]
    id: UUID


# --- operators and lifecycle ----------------------------------------------------


@dataclass(frozen=True, slots=True)
class VerifiedOperatorContext:
    """Built only by the operator authority adapter, after it verified the principal
    and locked the capability row. Never built from a request body or role."""

    principal_id: UUID
    tenant_id: UUID
    knowledge_base_id: UUID
    action: OperatorAction
    capability_id: UUID
    capability_revision: int
    trace_id: str
    idempotency_key: str


@dataclass(frozen=True, slots=True)
class Tombstone:
    tombstone_id: UUID
    target_kind: TombstoneKind
    target_id: UUID


@dataclass(frozen=True, slots=True)
class LifecycleRecordRequest:
    record_id: UUID
    tenant_id: UUID
    knowledge_base_id: UUID
    reason: str
    event: Mapping[str, Any]
    tombstones: tuple[Tombstone, ...]


@dataclass(frozen=True, slots=True)
class OperatorReceipt:
    record_id: UUID
    event_id: UUID
    status: Literal["RECORDED", "REPLAYED"]
