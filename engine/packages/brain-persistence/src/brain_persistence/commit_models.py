"""F0018 governance tables (Core metadata); migration 0021 owns the database guards.

Core rather than ORM: the rows are append-only, so there is nothing for an identity
map to track.
"""

from __future__ import annotations

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Integer,
    LargeBinary,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, TSTZRANGE

from brain_persistence.base import Base

_TS = DateTime(timezone=True)


def _uuid(name: str, *, nullable: bool = False) -> Column:
    return Column(name, Uuid, nullable=nullable)


def _text(name: str, *, nullable: bool = False) -> Column:
    return Column(name, Text, nullable=nullable)


def _int(name: str) -> Column:
    return Column(name, Integer, nullable=False)


def _at(name: str, *, nullable: bool = False) -> Column:
    return Column(name, _TS, nullable=nullable)


def _principal(name: str) -> Column:
    return Column(name, Uuid, ForeignKey("principal.id"), nullable=False)


def _sha(name: str) -> Column:
    return Column(name, CHAR(64), nullable=False)


def _event_of_commit() -> ForeignKeyConstraint:
    """The event belongs to the row's own commit, and so to its owner."""
    return ForeignKeyConstraint(
        ["event_id", "commit_id"], ["outbox_event.id", "outbox_event.commit_id"]
    )


def _owned(
    name: str, key: str, *items: Column | CheckConstraint | ForeignKeyConstraint, **links: str
) -> Table:
    """One owner-scoped table. `links` maps a column to the table it references through
    the composite `(id, tenant_id, knowledge_base_id)` owner key."""
    return Table(
        name,
        Base.metadata,
        Column("id", Uuid, primary_key=True),
        _uuid("tenant_id"),
        _uuid("knowledge_base_id"),
        *items,
        UniqueConstraint("id", "tenant_id", "knowledge_base_id", name=f"uq_f0018_{key}_owner"),
        ForeignKeyConstraint(
            ["knowledge_base_id", "tenant_id"],
            ["knowledge_base.id", "knowledge_base.tenant_id"],
            name=f"fk_f0018_{key}_kb",
        ),
        *(
            ForeignKeyConstraint(
                [column, "tenant_id", "knowledge_base_id"],
                [f"{target}.id", f"{target}.tenant_id", f"{target}.knowledge_base_id"],
            )
            for column, target in links.items()
        ),
        info={"postgresql_only": True},
    )


source_authority_release = _owned(
    "source_authority_release",
    "release",
    _uuid("policy_id"),
    _int("version"),
    _text("domain"),
    _text("predicate_key"),
    _text("context_key"),
    Column("effective", TSTZRANGE, nullable=False),
    Column("rules", JSONB, nullable=False),
    _text("approval_ref"),
    _principal("approved_by"),
    _at("approved_at"),
)
source_authority_selection = _owned(
    "source_authority_selection",
    "selection",
    _uuid("release_id"),
    _text("domain"),
    _text("predicate_key"),
    _text("context_key"),
    Column("sequence", BigInteger, nullable=False),
    _text("action"),
    _text("reason", nullable=True),
    _text("approval_ref"),
    _principal("actor_principal_id"),
    _at("selected_at"),
    release_id="source_authority_release",
)
source_attestation = _owned(
    "source_attestation",
    "attestation",
    _uuid("document_version_id"),
    _text("source_family"),
    _text("context_key"),
    _text("approval_ref"),
    _principal("actor_principal_id"),
    _at("attested_at"),
    document_version_id="document_version",
)
source_attestation_event = _owned(
    "source_attestation_event",
    "attestation_event",
    _uuid("attestation_id"),
    _text("event_type"),
    _text("reason"),
    _text("approval_ref"),
    _principal("actor_principal_id"),
    _at("occurred_at"),
    attestation_id="source_attestation",
)
commit_context = _owned(
    "commit_context",
    "context",
    _uuid("slot_id"),
    _text("context_key"),
    _int("revision"),
    _uuid("attestation_id"),
    _text("approval_ref"),
    _principal("actor_principal_id"),
    _at("bound_at"),
    slot_id="fact_slot",
    attestation_id="source_attestation",
)
commit_attempt = _owned(
    "commit_attempt",
    "attempt",
    _principal("principal_id"),
    _uuid("slot_id"),
    _text("idempotency_key"),
    Column("proposal", LargeBinary, nullable=False),
    _sha("proposal_sha256"),
    _at("reserved_at"),
    slot_id="fact_slot",
)
commit_source_basis = _owned(
    "commit_source_basis",
    "basis",
    _uuid("commit_id"),
    _uuid("attempt_id"),
    _uuid("release_id"),
    _uuid("policy_id"),
    _int("policy_version"),
    _text("rule_id"),
    _text("disposition"),
    _uuid("context_id"),
    Column("attestation_ids", JSONB, nullable=False),
    _text("ontology_release_ref"),
    _sha("contract_bundle_sha256"),
    _at("recorded_at"),
    commit_id="canonical_commit",
    attempt_id="commit_attempt",
    release_id="source_authority_release",
    context_id="commit_context",
)
commit_review_referral = _owned(
    "commit_review_referral",
    "referral",
    _uuid("first_attempt_id"),
    _principal("principal_id"),
    _uuid("slot_id"),
    _uuid("review_item_id"),
    _text("reason_family"),
    Column("fingerprint", LargeBinary, nullable=False),
    _sha("fingerprint_sha256"),
    _int("generation"),
    _at("created_at"),
    first_attempt_id="commit_attempt",
    slot_id="fact_slot",
    review_item_id="review_item",
)
commit_review_referral_assertion = _owned(
    "commit_review_referral_assertion",
    "referral_assertion",
    _uuid("referral_id"),
    _uuid("assertion_id"),
    _int("assertion_revision"),
    _at("recorded_at"),
    referral_id="commit_review_referral",
    assertion_id="assertion",
)
commit_attempt_event = _owned(
    "commit_attempt_event",
    "attempt_event",
    _uuid("attempt_id"),
    Column("sequence", BigInteger, Identity(always=True), nullable=False),
    _text("outcome"),
    _text("reason_code", nullable=True),
    _uuid("commit_id", nullable=True),
    Column("result", JSONB(none_as_null=True), nullable=True),
    _uuid("referral_id", nullable=True),
    _uuid("policy_id", nullable=True),
    Column("policy_version", Integer, nullable=True),
    _text("trace_id"),
    Column("audit_event_id", Uuid, ForeignKey("audit_event.id"), nullable=False),
    _at("occurred_at"),
    attempt_id="commit_attempt",
    commit_id="canonical_commit",
    referral_id="commit_review_referral",
)
commit_referral_event = _owned(
    "commit_referral_event",
    "referral_event",
    _uuid("referral_id"),
    Column("sequence", BigInteger, Identity(always=True), nullable=False),
    _text("event_type"),
    _text("reason_code", nullable=True),
    _uuid("attempt_id", nullable=True),
    _uuid("review_decision_id", nullable=True),
    _uuid("commit_id", nullable=True),
    _uuid("review_item_id", nullable=True),
    _at("occurred_at"),
    referral_id="commit_review_referral",
    attempt_id="commit_attempt",
    review_decision_id="review_decision",
    commit_id="canonical_commit",
    review_item_id="review_item",
)
operator_capability = _owned(
    "operator_capability",
    "capability",
    _principal("principal_id"),
    _text("action"),
    _uuid("target_id", nullable=True),
    _int("revision"),
    _at("granted_at"),
    _at("expires_at"),
    _at("revoked_at", nullable=True),
)
operator_capability_event = _owned(
    "operator_capability_event",
    "capability_event",
    _uuid("capability_id"),
    _int("revision"),
    _text("event_type"),
    _text("asserted_operator"),
    _text("approval_ref"),
    _text("session_login"),
    Column("client_address", INET, nullable=True),
    _at("occurred_at"),
    capability_id="operator_capability",
)
operator_command = _owned(
    "operator_command",
    "command",
    _principal("actor_principal_id"),
    _text("operation"),
    _text("idempotency_key"),
    Column("payload", LargeBinary, nullable=False),
    _sha("payload_sha256"),
    _uuid("capability_id"),
    _uuid("record_id"),
    _uuid("commit_id"),
    _uuid("event_id"),
    _event_of_commit(),
    _at("recorded_at"),
    commit_id="canonical_commit",
    capability_id="operator_capability",
)
derivation_record = _owned(
    "derivation_record",
    "derivation",
    _uuid("commit_id"),
    _text("result_kind"),
    _uuid("result_version_id"),
    _text("rule_ref"),
    _text("rule_version"),
    _uuid("decision_record_id"),
    _at("recorded_at"),
    commit_id="canonical_commit",
    result_version_id="canonical_fact_version",
    decision_record_id="review_decision",
)
derivation_input = _owned(
    "derivation_input",
    "derivation_input",
    _uuid("derivation_id"),
    _uuid("input_version_id"),
    _uuid("input_slot_id"),
    Column("evidence_refs", JSONB, nullable=False),
    derivation_id="derivation_record",
    input_version_id="canonical_fact_version",
    input_slot_id="fact_slot",
)
lifecycle_record = _owned(
    "lifecycle_record",
    "lifecycle",
    _uuid("commit_id"),
    _text("event_type"),
    Column("event", JSONB, nullable=False),
    _uuid("document_version_id", nullable=True),
    _principal("actor_principal_id"),
    _text("authorization_ref"),
    _text("reason"),
    _text("stage"),
    _at("recorded_at"),
    commit_id="canonical_commit",
    document_version_id="document_version",
)
source_tombstone = _owned(
    "source_tombstone",
    "tombstone",
    _uuid("lifecycle_record_id"),
    _text("target_kind"),
    _uuid("target_id"),
    _at("recorded_at"),
    lifecycle_record_id="lifecycle_record",
)
outbox_delivery = _owned(
    "outbox_delivery",
    "delivery",
    _uuid("event_id"),
    _uuid("commit_id"),
    _event_of_commit(),
    _text("consumer_id"),
    _text("consumer_version"),
    _int("generation"),
    Column("attempts", Integer, nullable=False, server_default="0"),
    Column("fence", BigInteger, nullable=False, server_default="0"),
    _uuid("lease_owner", nullable=True),
    _at("lease_expires_at", nullable=True),
    _at("next_attempt_at"),
    _text("last_reason", nullable=True),
    _at("delivered_at", nullable=True),
    _at("created_at"),
    commit_id="canonical_commit",
)
outbox_delivery_attempt = _owned(
    "outbox_delivery_attempt",
    "delivery_attempt",
    _uuid("delivery_id"),
    Column("fence", BigInteger, nullable=False),
    _text("outcome"),
    _text("reason", nullable=True),
    _at("occurred_at"),
    delivery_id="outbox_delivery",
)
projection_receipt = _owned(
    "projection_receipt",
    "receipt",
    _uuid("event_id"),
    _uuid("commit_id"),
    _event_of_commit(),
    _text("consumer_id"),
    _text("consumer_version"),
    _int("generation"),
    _uuid("age_source_commit_id"),
    _sha("payload_sha256"),
    _at("received_at"),
    commit_id="canonical_commit",
)

TABLES = (
    source_authority_release,
    source_authority_selection,
    source_attestation,
    source_attestation_event,
    commit_context,
    commit_attempt,
    commit_source_basis,
    commit_review_referral,
    commit_review_referral_assertion,
    commit_attempt_event,
    commit_referral_event,
    operator_capability,
    operator_capability_event,
    operator_command,
    derivation_record,
    derivation_input,
    lifecycle_record,
    source_tombstone,
    outbox_delivery,
    outbox_delivery_attempt,
    projection_receipt,
)
