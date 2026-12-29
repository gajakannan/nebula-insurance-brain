"""F0018 commit governance: source policy, attempts, referrals, delivery, lifecycle.

ADR-0086 (Proposed); tables from `database-boundaries.md` "New tables (0021)". Additive
only: no existing row, table or column changes, and no migration activates a policy.

- Immutable records refuse UPDATE, DELETE and TRUNCATE.
- Three tables have one narrow mutable part, each held by its own trigger: the lease
  and acknowledgement of `outbox_delivery`, the current item of
  `commit_review_referral`, and the revision/revocation of `operator_capability`.
- `source_authority_selection` refuses overlapping active releases under the
  applicability-key advisory lock; the service takes the same lock first.
- The capability functions are the only writers of `operator_capability`. They are
  SECURITY INVOKER here; 0022 gives them their guard owner and grants.

Downgrade refuses while any F0018 row exists.

Revision ID: 0021
Revises: 0020
"""

import logging
from collections.abc import Sequence

from alembic import op
from sqlalchemy import text

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

log = logging.getLogger("alembic.runtime.migration")

# WHY: PostgreSQL searches a temporary schema first unless the path lists it, so naming
# it last keeps a temporary table from standing in for a real one.
_SECURE = "LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public, pg_temp"

# A row that names an event names that event's own commit, whose owner the row shares. A
# foreign key on the event alone would let it point into another tenant.
_EVENT = "FOREIGN KEY (event_id, commit_id) REFERENCES outbox_event (id, commit_id)"
EVENT_KEY = (
    "ALTER TABLE outbox_event ADD CONSTRAINT uq_f0018_outbox_event_commit UNIQUE (id, commit_id)"
)
# The commit ceiling looks up the jobs of a principal on every commit.
JOB_ACTOR_INDEX = "CREATE INDEX ix_f0018_job_actor ON document_job ((payload->>'actor_id'))"

# Creation order; drops run in reverse.
TABLES = (
    "source_authority_release",
    "source_authority_selection",
    "source_attestation",
    "source_attestation_event",
    "commit_context",
    "commit_attempt",
    "commit_source_basis",
    "commit_review_referral",
    "commit_review_referral_assertion",
    "commit_attempt_event",
    "commit_referral_event",
    "operator_capability",
    "operator_capability_event",
    "operator_command",
    "derivation_record",
    "derivation_input",
    "lifecycle_record",
    "source_tombstone",
    "outbox_delivery",
    "outbox_delivery_attempt",
    "projection_receipt",
)
GUARDED_UPDATE = {"commit_review_referral", "operator_capability", "outbox_delivery"}

FAMILIES = (
    "'AUTHENTICATED_ISSUED_PACKAGE','SUBMISSION','BROKER_CORRESPONDENCE',"
    "'POLICY_ADMINISTRATION_OBSERVATION','AUTHORIZED_DECISION_RECORD'"
)
ACTIONS = (
    "'release_source_policy','activate_source_policy','attest_source','revoke_attestation',"
    "'bind_commit_context','withdraw_source','revoke_access','record_deletion',"
    "'execute_canonical_commit'"
)
KEY = "text NOT NULL CHECK (length({0}) BETWEEN 1 AND 256)"
SHA = "char(64) NOT NULL CHECK ({0} ~ '^[0-9a-f]{{64}}$')"


def _owned(table: str) -> str:
    """Owner columns, owner key and the KB owner FK every F0018 table carries."""
    return f"""
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    CONSTRAINT uq_f0018_{table}_owner UNIQUE (id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0018_{table}_kb FOREIGN KEY (knowledge_base_id, tenant_id)
        REFERENCES knowledge_base(id, tenant_id)"""


def _fk(name: str, column: str, target: str) -> str:
    return (
        f"CONSTRAINT fk_f0018_{name} FOREIGN KEY ({column}, tenant_id, knowledge_base_id) "
        f"REFERENCES {target}(id, tenant_id, knowledge_base_id)"
    )


DDL = f"""
CREATE TABLE source_authority_release (
    id uuid PRIMARY KEY,{_owned("release")},
    policy_id uuid NOT NULL,
    version integer NOT NULL CHECK (version >= 1),
    domain {KEY.format("domain")},
    predicate_key {KEY.format("predicate_key")},
    context_key {KEY.format("context_key")},
    effective tstzrange NOT NULL,
    rules jsonb NOT NULL CHECK (jsonb_typeof(rules) = 'array' AND jsonb_array_length(rules) >= 1),
    approval_ref {KEY.format("approval_ref")},
    approved_by uuid NOT NULL REFERENCES principal(id),
    approved_at timestamptz NOT NULL,
    CONSTRAINT ck_f0018_release_interval CHECK (
        NOT isempty(effective)
        AND (lower_inf(effective) OR lower_inc(effective)) AND NOT upper_inc(effective)),
    CONSTRAINT uq_f0018_release_version UNIQUE (tenant_id, knowledge_base_id, policy_id, version),
    CONSTRAINT uq_f0018_release_key UNIQUE
        (id, tenant_id, knowledge_base_id, domain, predicate_key, context_key)
);

CREATE TABLE source_authority_selection (
    id uuid PRIMARY KEY,{_owned("selection")},
    release_id uuid NOT NULL,
    domain text NOT NULL,
    predicate_key text NOT NULL,
    context_key text NOT NULL,
    sequence bigint NOT NULL CHECK (sequence >= 1),
    action text NOT NULL CHECK (action IN ('ACTIVATED', 'DEACTIVATED')),
    reason text,
    approval_ref {KEY.format("approval_ref")},
    actor_principal_id uuid NOT NULL REFERENCES principal(id),
    selected_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_selection_sequence UNIQUE
        (tenant_id, knowledge_base_id, domain, predicate_key, context_key, sequence),
    CONSTRAINT fk_f0018_selection_release FOREIGN KEY
        (release_id, tenant_id, knowledge_base_id, domain, predicate_key, context_key)
        REFERENCES source_authority_release
        (id, tenant_id, knowledge_base_id, domain, predicate_key, context_key)
);

CREATE TABLE source_attestation (
    id uuid PRIMARY KEY,{_owned("attestation")},
    document_version_id uuid NOT NULL,
    source_family text NOT NULL CHECK (source_family IN ({FAMILIES})),
    context_key {KEY.format("context_key")},
    approval_ref {KEY.format("approval_ref")},
    actor_principal_id uuid NOT NULL REFERENCES principal(id),
    attested_at timestamptz NOT NULL,
    {_fk("attestation_version", "document_version_id", "document_version")}
);
CREATE INDEX ix_f0018_attestation_source
    ON source_attestation (tenant_id, knowledge_base_id, document_version_id, context_key);

CREATE TABLE source_attestation_event (
    id uuid PRIMARY KEY,{_owned("attestation_event")},
    attestation_id uuid NOT NULL,
    event_type text NOT NULL CHECK (event_type IN ('REVOKED', 'SUPERSEDED')),
    reason {KEY.format("reason")},
    approval_ref {KEY.format("approval_ref")},
    actor_principal_id uuid NOT NULL REFERENCES principal(id),
    occurred_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_attestation_ended UNIQUE (attestation_id),
    {_fk("attestation_event_parent", "attestation_id", "source_attestation")}
);

CREATE TABLE commit_context (
    id uuid PRIMARY KEY,{_owned("context")},
    slot_id uuid NOT NULL,
    context_key {KEY.format("context_key")},
    revision integer NOT NULL CHECK (revision >= 1),
    attestation_id uuid NOT NULL,
    approval_ref {KEY.format("approval_ref")},
    actor_principal_id uuid NOT NULL REFERENCES principal(id),
    bound_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_context_revision UNIQUE (slot_id, revision),
    {_fk("context_slot", "slot_id", "fact_slot")},
    {_fk("context_attestation", "attestation_id", "source_attestation")}
);

CREATE TABLE commit_attempt (
    id uuid PRIMARY KEY,{_owned("attempt")},
    principal_id uuid NOT NULL REFERENCES principal(id),
    slot_id uuid NOT NULL,
    idempotency_key text NOT NULL CHECK (length(idempotency_key) BETWEEN 1 AND 256),
    proposal bytea NOT NULL,
    proposal_sha256 {SHA.format("proposal_sha256")},
    reserved_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_attempt_identity UNIQUE
        (tenant_id, knowledge_base_id, principal_id, slot_id, idempotency_key),
    {_fk("attempt_slot", "slot_id", "fact_slot")}
);

CREATE TABLE commit_source_basis (
    id uuid PRIMARY KEY,{_owned("basis")},
    commit_id uuid NOT NULL,
    attempt_id uuid NOT NULL,
    release_id uuid NOT NULL,
    policy_id uuid NOT NULL,
    policy_version integer NOT NULL,
    rule_id text NOT NULL,
    disposition text NOT NULL CHECK (disposition = 'AUTHORITATIVE'),
    context_id uuid NOT NULL,
    attestation_ids jsonb NOT NULL CHECK (
        jsonb_typeof(attestation_ids) = 'array' AND jsonb_array_length(attestation_ids) >= 1),
    ontology_release_ref text NOT NULL,
    contract_bundle_sha256 {SHA.format("contract_bundle_sha256")},
    recorded_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_basis_commit UNIQUE (commit_id),
    {_fk("basis_commit", "commit_id", "canonical_commit")},
    {_fk("basis_attempt", "attempt_id", "commit_attempt")},
    {_fk("basis_release", "release_id", "source_authority_release")},
    {_fk("basis_context", "context_id", "commit_context")}
);

CREATE TABLE commit_review_referral (
    id uuid PRIMARY KEY,{_owned("referral")},
    first_attempt_id uuid NOT NULL,
    principal_id uuid NOT NULL REFERENCES principal(id),
    slot_id uuid NOT NULL,
    review_item_id uuid NOT NULL,
    reason_family text NOT NULL CHECK (reason_family IN ('SOURCE_AUTHORITY','TEMPORAL_ADJUDICATION')),
    fingerprint bytea NOT NULL,
    fingerprint_sha256 {SHA.format("fingerprint_sha256")},
    generation integer NOT NULL CHECK (generation >= 1),
    created_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_referral_identity UNIQUE (tenant_id, knowledge_base_id, principal_id,
        slot_id, fingerprint_sha256, reason_family, generation),
    CONSTRAINT uq_f0018_referral_item UNIQUE (review_item_id),
    {_fk("referral_attempt", "first_attempt_id", "commit_attempt")},
    {_fk("referral_slot", "slot_id", "fact_slot")},
    {_fk("referral_item", "review_item_id", "review_item")}
);

CREATE TABLE commit_review_referral_assertion (
    id uuid PRIMARY KEY,{_owned("referral_assertion")},
    referral_id uuid NOT NULL,
    assertion_id uuid NOT NULL,
    assertion_revision integer NOT NULL CHECK (assertion_revision >= 1),
    recorded_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_referral_assertion UNIQUE (referral_id, assertion_id),
    {_fk("referral_assertion_parent", "referral_id", "commit_review_referral")},
    {_fk("referral_assertion_source", "assertion_id", "assertion")}
);

CREATE TABLE commit_attempt_event (
    id uuid PRIMARY KEY,{_owned("attempt_event")},
    attempt_id uuid NOT NULL,
    sequence bigint GENERATED ALWAYS AS IDENTITY,
    outcome text NOT NULL CHECK (outcome IN
        ('ACCEPTED', 'REVIEW_REQUIRED', 'REFUSED', 'KEY_MISMATCH')),
    reason_code text,
    commit_id uuid,
    result jsonb,
    referral_id uuid,
    policy_id uuid,
    policy_version integer,
    trace_id text NOT NULL,
    audit_event_id uuid NOT NULL REFERENCES audit_event(id),
    occurred_at timestamptz NOT NULL,
    CONSTRAINT ck_f0018_attempt_event_shape CHECK (
        (outcome = 'ACCEPTED') = (commit_id IS NOT NULL AND result IS NOT NULL)
        AND (outcome = 'ACCEPTED') = (reason_code IS NULL)
        AND (referral_id IS NULL OR outcome IN ('REVIEW_REQUIRED', 'REFUSED'))
        AND (outcome <> 'REVIEW_REQUIRED' OR referral_id IS NOT NULL)
        AND (policy_id IS NULL) = (policy_version IS NULL)),
    {_fk("attempt_event_parent", "attempt_id", "commit_attempt")},
    {_fk("attempt_event_commit", "commit_id", "canonical_commit")},
    {_fk("attempt_event_referral", "referral_id", "commit_review_referral")}
);
CREATE UNIQUE INDEX uq_f0018_attempt_accepted
    ON commit_attempt_event (attempt_id) WHERE outcome = 'ACCEPTED';
CREATE INDEX ix_f0018_attempt_event ON commit_attempt_event (attempt_id, sequence);

CREATE TABLE commit_referral_event (
    id uuid PRIMARY KEY,{_owned("referral_event")},
    referral_id uuid NOT NULL,
    sequence bigint GENERATED ALWAYS AS IDENTITY,
    event_type text NOT NULL CHECK (event_type IN ('OPENED','REASON_CHANGED','ANNOTATED',
        'ITEM_REPLACED','CLOSED_CORRECTED','CLOSED_REJECTED','CLOSED_ACCEPTED')),
    reason_code text,
    attempt_id uuid,
    review_decision_id uuid,
    commit_id uuid,
    review_item_id uuid,
    occurred_at timestamptz NOT NULL,
    CONSTRAINT ck_f0018_referral_event_refs CHECK (
        (event_type NOT IN ('OPENED','REASON_CHANGED')
            OR (attempt_id IS NOT NULL AND reason_code IS NOT NULL))
        AND (event_type NOT IN ('ANNOTATED','CLOSED_CORRECTED','CLOSED_REJECTED')
            OR review_decision_id IS NOT NULL)
        AND (event_type <> 'ITEM_REPLACED' OR review_item_id IS NOT NULL)
        AND (event_type = 'CLOSED_ACCEPTED') = (commit_id IS NOT NULL)),
    {_fk("referral_event_parent", "referral_id", "commit_review_referral")},
    {_fk("referral_event_attempt", "attempt_id", "commit_attempt")},
    {_fk("referral_event_decision", "review_decision_id", "review_decision")},
    {_fk("referral_event_commit", "commit_id", "canonical_commit")},
    {_fk("referral_event_item", "review_item_id", "review_item")}
);
CREATE UNIQUE INDEX uq_f0018_referral_closed ON commit_referral_event (referral_id)
    WHERE event_type IN ('CLOSED_CORRECTED','CLOSED_REJECTED','CLOSED_ACCEPTED');
CREATE INDEX ix_f0018_referral_event ON commit_referral_event (referral_id, sequence);

CREATE TABLE operator_capability (
    id uuid PRIMARY KEY,{_owned("capability")},
    principal_id uuid NOT NULL REFERENCES principal(id),
    action text NOT NULL CHECK (action IN ({ACTIONS})),
    target_id uuid,
    revision integer NOT NULL CHECK (revision >= 1),
    granted_at timestamptz NOT NULL,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    CONSTRAINT ck_f0018_capability_window CHECK (expires_at > granted_at)
);
CREATE INDEX ix_f0018_capability_principal ON operator_capability
    (principal_id, tenant_id, knowledge_base_id, action) WHERE revoked_at IS NULL;

CREATE TABLE operator_capability_event (
    id uuid PRIMARY KEY,{_owned("capability_event")},
    capability_id uuid NOT NULL,
    revision integer NOT NULL CHECK (revision >= 1),
    event_type text NOT NULL CHECK (event_type IN ('GRANTED', 'REVOKED')),
    asserted_operator text NOT NULL CHECK (length(asserted_operator) BETWEEN 1 AND 256),
    approval_ref {KEY.format("approval_ref")},
    -- What the database knows itself; `asserted_operator` is only a claim.
    session_login text NOT NULL,
    client_address inet,
    occurred_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_capability_event UNIQUE (capability_id, revision),
    {_fk("capability_event_parent", "capability_id", "operator_capability")}
);

CREATE TABLE operator_command (
    id uuid PRIMARY KEY,{_owned("command")},
    actor_principal_id uuid NOT NULL REFERENCES principal(id),
    operation text NOT NULL CHECK (operation IN ('release-policy','activate-policy',
        'deactivate-policy','attest-source','revoke-attestation','bind-context',
        'record-lifecycle')),
    idempotency_key text NOT NULL CHECK (length(idempotency_key) BETWEEN 8 AND 128),
    payload bytea NOT NULL,
    payload_sha256 {SHA.format("payload_sha256")},
    capability_id uuid NOT NULL,
    record_id uuid NOT NULL,
    commit_id uuid NOT NULL,
    event_id uuid NOT NULL,
    recorded_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_command_identity UNIQUE
        (tenant_id, knowledge_base_id, actor_principal_id, operation, idempotency_key),
    {_EVENT},
    {_fk("command_commit", "commit_id", "canonical_commit")},
    {_fk("command_capability", "capability_id", "operator_capability")}
);

CREATE TABLE derivation_record (
    id uuid PRIMARY KEY,{_owned("derivation")},
    commit_id uuid NOT NULL,
    result_kind text NOT NULL CHECK (result_kind = 'FACT_VERSION'),
    result_version_id uuid NOT NULL,
    rule_ref {KEY.format("rule_ref")},
    rule_version {KEY.format("rule_version")},
    decision_record_id uuid NOT NULL,
    recorded_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_derivation_result UNIQUE (result_version_id),
    {_fk("derivation_commit", "commit_id", "canonical_commit")},
    {_fk("derivation_result", "result_version_id", "canonical_fact_version")},
    {_fk("derivation_decision", "decision_record_id", "review_decision")}
);

CREATE TABLE derivation_input (
    id uuid PRIMARY KEY,{_owned("derivation_input")},
    derivation_id uuid NOT NULL,
    input_version_id uuid NOT NULL,
    input_slot_id uuid NOT NULL,
    evidence_refs jsonb NOT NULL CHECK (jsonb_typeof(evidence_refs) = 'array'),
    CONSTRAINT uq_f0018_derivation_input UNIQUE (derivation_id, input_version_id),
    {_fk("derivation_input_parent", "derivation_id", "derivation_record")},
    {_fk("derivation_input_version", "input_version_id", "canonical_fact_version")},
    {_fk("derivation_input_slot", "input_slot_id", "fact_slot")}
);

CREATE TABLE lifecycle_record (
    id uuid PRIMARY KEY,{_owned("lifecycle")},
    commit_id uuid NOT NULL,
    event_type text NOT NULL CHECK (event_type IN ('SOURCE_WITHDRAWN','CANONICAL_RETRACTED',
        'ACCESS_REVOKED','AUTHORIZED_DELETION')),
    event jsonb NOT NULL CHECK (event->>'event_type' = event_type),
    document_version_id uuid,
    actor_principal_id uuid NOT NULL REFERENCES principal(id),
    authorization_ref {KEY.format("authorization_ref")},
    reason {KEY.format("reason")},
    stage text NOT NULL CHECK (stage IN ('RECORDED', 'RESTRICTION_APPLIED')),
    recorded_at timestamptz NOT NULL,
    CONSTRAINT ck_f0018_lifecycle_source CHECK
        ((event_type = 'SOURCE_WITHDRAWN') = (document_version_id IS NOT NULL)),
    {_fk("lifecycle_commit", "commit_id", "canonical_commit")},
    {_fk("lifecycle_source", "document_version_id", "document_version")}
);
CREATE INDEX ix_f0018_lifecycle_withdrawn ON lifecycle_record
    (tenant_id, knowledge_base_id, document_version_id) WHERE document_version_id IS NOT NULL;

CREATE TABLE source_tombstone (
    id uuid PRIMARY KEY,{_owned("tombstone")},
    lifecycle_record_id uuid NOT NULL,
    target_kind text NOT NULL CHECK (target_kind IN
        ('DOCUMENT_VERSION', 'CONTENT_ARTIFACT', 'ASSERTION', 'FACT_VERSION')),
    target_id uuid NOT NULL,
    recorded_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_tombstone_target UNIQUE
        (tenant_id, knowledge_base_id, target_kind, target_id),
    {_fk("tombstone_record", "lifecycle_record_id", "lifecycle_record")}
);

CREATE TABLE outbox_delivery (
    id uuid PRIMARY KEY,{_owned("delivery")},
    event_id uuid NOT NULL,
    commit_id uuid NOT NULL,
    consumer_id text NOT NULL CHECK (consumer_id ~ '^[a-z][a-z0-9-]{{0,63}}$'),
    consumer_version text NOT NULL CHECK (consumer_version ~ '^v[0-9]{{1,6}}$'),
    generation integer NOT NULL CHECK (generation >= 1),
    attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    fence bigint NOT NULL DEFAULT 0 CHECK (fence >= 0),
    lease_owner uuid,
    lease_expires_at timestamptz,
    next_attempt_at timestamptz NOT NULL,
    last_reason text,
    delivered_at timestamptz,
    created_at timestamptz NOT NULL,
    CONSTRAINT ck_f0018_delivery_lease CHECK (
        (lease_owner IS NULL) = (lease_expires_at IS NULL)
        AND (delivered_at IS NULL OR lease_owner IS NULL)),
    CONSTRAINT uq_f0018_delivery_identity UNIQUE
        (event_id, consumer_id, consumer_version, generation),
    {_EVENT},
    {_fk("delivery_commit", "commit_id", "canonical_commit")}
);
CREATE INDEX ix_f0018_delivery_pending ON outbox_delivery
    (tenant_id, knowledge_base_id, consumer_id, next_attempt_at) WHERE delivered_at IS NULL;

CREATE TABLE outbox_delivery_attempt (
    id uuid PRIMARY KEY,{_owned("delivery_attempt")},
    delivery_id uuid NOT NULL,
    fence bigint NOT NULL,
    outcome text NOT NULL CHECK (outcome IN ('DELIVERED', 'FAILED')),
    reason text,
    occurred_at timestamptz NOT NULL,
    CONSTRAINT ck_f0018_delivery_attempt_reason CHECK ((outcome = 'FAILED') = (reason IS NOT NULL)),
    CONSTRAINT uq_f0018_delivery_attempt_fence UNIQUE (delivery_id, fence),
    {_fk("delivery_attempt_parent", "delivery_id", "outbox_delivery")}
);

CREATE TABLE projection_receipt (
    id uuid PRIMARY KEY,{_owned("receipt")},
    event_id uuid NOT NULL,
    commit_id uuid NOT NULL,
    consumer_id text NOT NULL,
    consumer_version text NOT NULL,
    generation integer NOT NULL CHECK (generation >= 1),
    age_source_commit_id uuid NOT NULL,
    payload_sha256 {SHA.format("payload_sha256")},
    received_at timestamptz NOT NULL,
    CONSTRAINT uq_f0018_receipt_identity UNIQUE
        (event_id, consumer_id, consumer_version, generation),
    {_EVENT},
    {_fk("receipt_commit", "commit_id", "canonical_commit")}
);
"""


def _raise(message: str, code: str = "check_violation") -> str:
    return f"RAISE EXCEPTION '{message}' USING ERRCODE = '{code}';"


FUNCTIONS = {
    "brain_f0018_append_only()": f"""
CREATE FUNCTION brain_f0018_append_only() RETURNS trigger {_SECURE} AS $$
BEGIN
    {_raise("F0018 governance rows are append-only")}
END
$$""",
    # Only the named columns may differ between OLD and NEW.
    "brain_f0018_update_only()": f"""
CREATE FUNCTION brain_f0018_update_only() RETURNS trigger {_SECURE} AS $$
BEGIN
    IF (to_jsonb(NEW) - TG_ARGV) IS DISTINCT FROM (to_jsonb(OLD) - TG_ARGV) THEN
        {_raise("F0018 identity columns are immutable")}
    END IF;
    RETURN NEW;
END
$$""",
    "brain_f0018_delivery_guard()": f"""
CREATE FUNCTION brain_f0018_delivery_guard() RETURNS trigger {_SECURE} AS $$
BEGIN
    IF OLD.delivered_at IS NOT NULL OR NEW.fence < OLD.fence OR NEW.attempts < OLD.attempts THEN
        {_raise("outbox delivery state cannot move backwards")}
    END IF;
    IF NEW.delivered_at IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM public.outbox_delivery_attempt a
        WHERE a.delivery_id = NEW.id AND a.fence = NEW.fence AND a.outcome = 'DELIVERED') THEN
        {_raise("outbox delivery needs its own delivered attempt")}
    END IF;
    RETURN NEW;
END
$$""",
    "brain_f0018_release_guard()": f"""
CREATE FUNCTION brain_f0018_release_guard() RETURNS trigger {_SECURE} AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM jsonb_array_elements(NEW.rules) r
        WHERE coalesce(r->>'rule_id', '') = ''
           OR coalesce(r->>'source_family', '') NOT IN ({FAMILIES})
           OR coalesce(r->>'disposition', '') NOT IN ('AUTHORITATIVE','ADVISORY','REQUESTED_TERMS'))
    OR (SELECT count(DISTINCT r->>'source_family') <> count(*)
            OR count(DISTINCT r->>'rule_id') <> count(*)
        FROM jsonb_array_elements(NEW.rules) r) THEN
        {_raise("policy_rules_invalid")}
    END IF;
    RETURN NEW;
END
$$""",
    "brain_f0018_selection_guard()": f"""
CREATE FUNCTION brain_f0018_selection_guard() RETURNS trigger {_SECURE} AS $$
DECLARE
    previous bigint;
    active boolean;
BEGIN
    -- WHY: the lock is re-entrant, so the service holds it already; a direct insert
    -- takes it here and still cannot race the overlap check.
    PERFORM pg_advisory_xact_lock(hashtextextended(concat_ws(chr(31), 'f0018-policy',
        NEW.tenant_id, NEW.knowledge_base_id, NEW.domain, NEW.predicate_key, NEW.context_key), 18));
    SELECT coalesce(max(s.sequence), 0) INTO previous FROM public.source_authority_selection s
     WHERE (s.tenant_id, s.knowledge_base_id, s.domain, s.predicate_key, s.context_key)
         = (NEW.tenant_id, NEW.knowledge_base_id, NEW.domain, NEW.predicate_key, NEW.context_key);
    IF NEW.sequence <> previous + 1 THEN
        {_raise("policy_activation_stale")}
    END IF;
    SELECT s.action = 'ACTIVATED' INTO active FROM public.source_authority_selection s
     WHERE s.release_id = NEW.release_id ORDER BY s.sequence DESC LIMIT 1;
    IF (NEW.action = 'ACTIVATED') = coalesce(active, false) THEN
        {_raise("policy_activation_stale")}
    END IF;
    IF NEW.action = 'ACTIVATED' AND EXISTS (
        SELECT 1 FROM (
            SELECT DISTINCT ON (s.release_id) s.release_id, s.action
              FROM public.source_authority_selection s
             WHERE (s.tenant_id, s.knowledge_base_id, s.domain, s.predicate_key, s.context_key)
                 = (NEW.tenant_id, NEW.knowledge_base_id, NEW.domain, NEW.predicate_key,
                    NEW.context_key)
             ORDER BY s.release_id, s.sequence DESC) latest
          JOIN public.source_authority_release r ON r.id = latest.release_id
          JOIN public.source_authority_release n ON n.id = NEW.release_id
         WHERE latest.action = 'ACTIVATED' AND r.id <> n.id AND r.effective && n.effective) THEN
        {_raise("policy_activation_conflict")}
    END IF;
    RETURN NEW;
END
$$""",
    # An input is the exact version/slot pair, never "whatever the slot holds now".
    "brain_f0018_derivation_guard()": f"""
CREATE FUNCTION brain_f0018_derivation_guard() RETURNS trigger {_SECURE} AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.canonical_fact_version v
                    WHERE v.id = NEW.input_version_id AND v.slot_id = NEW.input_slot_id)
       OR EXISTS (SELECT 1 FROM public.derivation_record d
                   WHERE d.id = NEW.derivation_id AND d.result_version_id = NEW.input_version_id)
    THEN
        {_raise("derivation_closure_refused")}
    END IF;
    RETURN NEW;
END
$$""",
    # A principal provisioned for extraction: it has acted on a document job, or a
    # current delegation lets it interpret (assembly plan R25).
    "brain_capability_is_extraction(uuid)": f"""
CREATE FUNCTION brain_capability_is_extraction(p_principal uuid) RETURNS boolean {_SECURE}
STABLE AS $$
BEGIN
    RETURN EXISTS (SELECT 1 FROM public.document_job j
                    WHERE j.payload->>'actor_id' = p_principal::text)
        OR EXISTS (SELECT 1 FROM public.delegation d
                     CROSS JOIN LATERAL jsonb_array_elements(d.ceilings) c
                    WHERE d.executor_principal_id = p_principal AND d.revoked_at IS NULL
                      AND c->'actions' ? 'interpret');
END
$$""",
    "brain_capability_grant(uuid, uuid, uuid, text, uuid, timestamptz, text, text)": f"""
CREATE FUNCTION brain_capability_grant(p_principal uuid, p_tenant uuid, p_kb uuid, p_action text,
    p_target uuid, p_expires timestamptz, p_operator text, p_approval text)
RETURNS TABLE (capability_id uuid, revision integer) {_SECURE} AS $$
DECLARE
    v_id uuid := gen_random_uuid();
    v_now timestamptz := clock_timestamp();
BEGIN
    IF p_expires IS NULL OR p_expires <= v_now OR p_expires > v_now + interval '90 days' THEN
        {_raise("capability_expiry_invalid")}
    END IF;
    IF p_action IS NULL OR p_action NOT IN ({ACTIONS}) THEN
        {_raise("capability_action_unknown")}
    END IF;
    IF coalesce(p_operator, '') = '' OR coalesce(p_approval, '') = '' THEN
        {_raise("capability_attribution_required")}
    END IF;
    PERFORM 1 FROM public.principal p WHERE p.id = p_principal AND p.status = 'active' FOR SHARE;
    IF NOT FOUND THEN
        {_raise("capability_principal_invalid")}
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.knowledge_base k
                    WHERE k.id = p_kb AND k.tenant_id = p_tenant) THEN
        {_raise("capability_scope_invalid")}
    END IF;
    IF p_action = 'execute_canonical_commit'
       AND public.brain_capability_is_extraction(p_principal) THEN
        {_raise("capability_extraction_principal")}
    END IF;
    -- One active row per grant, so that revoking it leaves nothing behind.
    PERFORM pg_advisory_xact_lock(hashtextextended(concat_ws(chr(31), 'f0018-capability',
        p_principal, p_tenant, p_kb, p_action, coalesce(p_target::text, '*')), 18));
    IF EXISTS (SELECT 1 FROM public.operator_capability c
                WHERE c.principal_id = p_principal AND c.tenant_id = p_tenant
                  AND c.knowledge_base_id = p_kb AND c.action = p_action
                  AND c.target_id IS NOT DISTINCT FROM p_target
                  AND c.revoked_at IS NULL AND c.expires_at > v_now) THEN
        {_raise("capability_already_active")}
    END IF;
    INSERT INTO public.operator_capability
        (id, tenant_id, knowledge_base_id, principal_id, action, target_id, revision,
         granted_at, expires_at)
    VALUES (v_id, p_tenant, p_kb, p_principal, p_action, p_target, 1, v_now, p_expires);
    INSERT INTO public.operator_capability_event
        (id, tenant_id, knowledge_base_id, capability_id, revision, event_type,
         asserted_operator, approval_ref, session_login, client_address, occurred_at)
    VALUES (gen_random_uuid(), p_tenant, p_kb, v_id, 1, 'GRANTED', p_operator, p_approval,
            session_user, inet_client_addr(), v_now);
    RETURN QUERY SELECT v_id, 1;
END
$$""",
    "brain_capability_revoke(uuid, text, text)": f"""
CREATE FUNCTION brain_capability_revoke(p_capability uuid, p_operator text, p_approval text)
RETURNS TABLE (capability_id uuid, revision integer) {_SECURE} AS $$
DECLARE
    v_row public.operator_capability%ROWTYPE;
    v_now timestamptz := clock_timestamp();
BEGIN
    IF coalesce(p_operator, '') = '' OR coalesce(p_approval, '') = '' THEN
        {_raise("capability_attribution_required")}
    END IF;
    -- FOR UPDATE waits for every commit or command that holds the row FOR SHARE.
    SELECT * INTO v_row FROM public.operator_capability c WHERE c.id = p_capability FOR UPDATE;
    IF NOT FOUND OR v_row.revoked_at IS NOT NULL THEN
        {_raise("capability_not_active")}
    END IF;
    UPDATE public.operator_capability c SET revoked_at = v_now, revision = v_row.revision + 1
     WHERE c.id = p_capability;
    INSERT INTO public.operator_capability_event
        (id, tenant_id, knowledge_base_id, capability_id, revision, event_type,
         asserted_operator, approval_ref, session_login, client_address, occurred_at)
    VALUES (gen_random_uuid(), v_row.tenant_id, v_row.knowledge_base_id, v_row.id,
            v_row.revision + 1, 'REVOKED', p_operator, p_approval,
            session_user, inet_client_addr(), v_now);
    RETURN QUERY SELECT v_row.id, v_row.revision + 1;
END
$$""",
    "brain_capability_list(uuid, uuid)": f"""
CREATE FUNCTION brain_capability_list(p_tenant uuid, p_kb uuid)
RETURNS TABLE (capability_id uuid, principal_id uuid, action text, target_id uuid,
    revision integer, granted_at timestamptz, expires_at timestamptz, revoked_at timestamptz)
{_SECURE} STABLE AS $$
BEGIN
    RETURN QUERY SELECT c.id, c.principal_id, c.action, c.target_id, c.revision, c.granted_at,
        c.expires_at, c.revoked_at
      FROM public.operator_capability c
     WHERE c.tenant_id = p_tenant AND c.knowledge_base_id = p_kb
     ORDER BY c.granted_at, c.id;
END
$$""",
    # The runtime check: locks one matching current row until the caller's transaction
    # ends, so a revocation cannot commit between the check and the effect.
    "brain_capability_lock(uuid, uuid, uuid, text, uuid, timestamptz)": f"""
CREATE FUNCTION brain_capability_lock(p_principal uuid, p_tenant uuid, p_kb uuid, p_action text,
    p_target uuid, p_at timestamptz)
RETURNS TABLE (capability_id uuid, revision integer, expires_at timestamptz) {_SECURE} AS $$
BEGIN
    IF p_action = 'execute_canonical_commit'
       AND public.brain_capability_is_extraction(p_principal) THEN
        RETURN;
    END IF;
    RETURN QUERY SELECT c.id, c.revision, c.expires_at
      FROM public.operator_capability c
      JOIN public.principal p ON p.id = c.principal_id AND p.status = 'active'
     WHERE c.principal_id = p_principal AND c.tenant_id = p_tenant AND c.knowledge_base_id = p_kb
       AND c.action = p_action AND (c.target_id IS NULL OR c.target_id = p_target)
       AND c.revoked_at IS NULL AND c.expires_at > p_at AND c.expires_at > clock_timestamp()
     ORDER BY c.expires_at DESC, c.id LIMIT 1
       FOR SHARE OF c;
END
$$""",
    # AUTHORIZED_DELETION: true when the protected record, or anything it rests on, has a
    # tombstone. A slot rests on every version it ever held and on their exact inputs.
    "brain_tombstoned(text, uuid)": f"""
CREATE FUNCTION brain_tombstoned(p_type text, p_id uuid) RETURNS boolean {_SECURE} STABLE AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.source_tombstone) THEN
        RETURN false;
    END IF;
    RETURN EXISTS (
        WITH RECURSIVE versions(id, evidence, review_decision_id) AS (
            SELECT v.id, v.evidence, v.review_decision_id FROM public.canonical_fact_version v
             WHERE p_type = 'fact_slot' AND v.slot_id = p_id
            UNION
            SELECT v.id, v.evidence, v.review_decision_id FROM versions r
              JOIN public.derivation_record d ON d.result_version_id = r.id
              JOIN public.derivation_input i ON i.derivation_id = d.id
              JOIN public.canonical_fact_version v ON v.id = i.input_version_id
        ), refs(id) AS (
            SELECT e.value::uuid FROM versions v CROSS JOIN LATERAL jsonb_array_elements_text(
                coalesce(v.evidence->'refs', '[]') || coalesce(v.evidence->'ending_refs', '[]')) e
        ), assertions(id) AS (
            SELECT i.assertion_id FROM public.review_item i
             WHERE p_type = 'review_task' AND i.id = p_id
            UNION SELECT a.assertion_id FROM public.commit_review_referral r
              JOIN public.commit_review_referral_assertion a ON a.referral_id = r.id
             WHERE p_type = 'review_task' AND r.review_item_id = p_id
            UNION SELECT e.assertion_id FROM refs r
              JOIN public.assertion_evidence e ON e.id = r.id
            UNION SELECT i.assertion_id FROM versions v
              JOIN public.review_decision d ON d.id = v.review_decision_id
              JOIN public.review_item i ON i.id = d.review_item_id
        ), lineage(id) AS (
            SELECT id FROM assertions
            UNION SELECT a.original_assertion_id FROM lineage l
              JOIN public.assertion a ON a.id = l.id WHERE a.original_assertion_id IS NOT NULL
        ), artifacts(id) AS (
            SELECT p_id WHERE p_type = 'content_artifact'
            UNION SELECT e.artifact_id FROM lineage l
              JOIN public.assertion_evidence e ON e.assertion_id = l.id
        ), targets(kind, id) AS (
            SELECT 'FACT_VERSION', id FROM versions
            UNION ALL SELECT 'ASSERTION', id FROM lineage
            UNION ALL SELECT 'CONTENT_ARTIFACT', id FROM artifacts
            UNION ALL SELECT 'DOCUMENT_VERSION', c.document_version_id FROM artifacts a
              JOIN public.content_artifact c ON c.id = a.id)
        SELECT 1 FROM targets x JOIN public.source_tombstone t
            ON t.target_kind = x.kind AND t.target_id = x.id);
END
$$""",
    # Add-only: a slot can gain evidence dependencies, never lose a restriction.
    # A derived fact also depends on the slots of its inputs, so it is never less
    # restricted than they are now.
    "brain_tighten_slot(uuid, uuid, uuid, uuid[], uuid[])": f"""
CREATE FUNCTION brain_tighten_slot(p_slot uuid, p_tenant uuid, p_kb uuid, p_artifacts uuid[],
    p_inputs uuid[])
RETURNS integer {_SECURE} AS $$
DECLARE
    v_revision integer;
BEGIN
    UPDATE public.resource_access r
       SET dependency_keys = merged.keys, revision = r.revision + 1
      FROM (SELECT jsonb_agg(k.item ORDER BY k.item->>'type', k.item->>'id') AS keys FROM (
                SELECT e.value AS item FROM public.resource_access a
                  CROSS JOIN LATERAL jsonb_array_elements(a.dependency_keys) e
                 WHERE a.resource_type = 'fact_slot' AND a.resource_id = p_slot
                UNION
                SELECT jsonb_build_object('type', 'content_artifact', 'id', x::text)
                  FROM unnest(p_artifacts) x
                UNION
                SELECT jsonb_build_object('type', 'fact_slot', 'id', x::text)
                  FROM unnest(p_inputs) x WHERE x <> p_slot) k) merged
     WHERE r.resource_type = 'fact_slot' AND r.resource_id = p_slot
       AND r.tenant_id = p_tenant AND r.knowledge_base_id = p_kb
       AND merged.keys IS NOT NULL AND NOT (r.dependency_keys @> merged.keys)
    RETURNING r.revision INTO v_revision;
    RETURN v_revision;
END
$$""",
}

ROW_GUARDS = (
    (
        "commit_review_referral",
        "BEFORE UPDATE",
        "brain_f0018_update_only('review_item_id')",
    ),
    (
        "operator_capability",
        "BEFORE UPDATE",
        "brain_f0018_update_only('revision', 'revoked_at')",
    ),
    (
        "outbox_delivery",
        "BEFORE UPDATE",
        "brain_f0018_update_only('attempts', 'fence', 'lease_owner', 'lease_expires_at', "
        "'next_attempt_at', 'last_reason', 'delivered_at')",
    ),
    ("outbox_delivery", "BEFORE UPDATE", "brain_f0018_delivery_guard()"),
    ("source_authority_release", "BEFORE INSERT", "brain_f0018_release_guard()"),
    ("source_authority_selection", "BEFORE INSERT", "brain_f0018_selection_guard()"),
    ("derivation_input", "BEFORE INSERT", "brain_f0018_derivation_guard()"),
)


def _triggers() -> list[str]:
    statements = []
    for table in TABLES:
        events = "DELETE" if table in GUARDED_UPDATE else "UPDATE OR DELETE"
        statements.append(
            f"CREATE TRIGGER trg_f0018_{table}_append_only BEFORE {events} ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION brain_f0018_append_only()"
        )
        statements.append(
            f"CREATE TRIGGER trg_f0018_{table}_no_truncate BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION brain_f0018_append_only()"
        )
    for number, (table, event, function) in enumerate(ROW_GUARDS):
        statements.append(
            f"CREATE TRIGGER trg_f0018_{table}_guard_{number} {event} ON {table} "
            f"FOR EACH ROW EXECUTE FUNCTION {function}"
        )
    return statements


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO public, pg_catalog")
    op.execute(EVENT_KEY)
    op.execute(JOB_ACTOR_INDEX)
    op.execute(DDL)
    for definition in FUNCTIONS.values():
        op.execute(definition)
    for statement in _triggers():
        op.execute(statement)
    log.info("0021 F0018 governance tables installed; no existing row touched")


def downgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("F0018 downgrade requires an online retained-history check")
    op.execute("SET LOCAL search_path TO public, pg_catalog")
    bind = op.get_bind()
    # WHY: ACCESS EXCLUSIVE in a fixed order makes the emptiness check and the drops
    # one race-free step.
    for table in sorted(TABLES):
        bind.execute(text(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE"))
    counts = {t: bind.execute(text(f"SELECT count(*) FROM {t}")).scalar_one() for t in TABLES}
    if any(counts.values()):
        populated = ", ".join(f"{t}={n}" for t, n in counts.items() if n)
        raise RuntimeError(
            f"0021 downgrade refused: F0018 rows exist ({populated}). "
            "No rows modified; roll forward instead."
        )
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE {table}")
    for signature in reversed(list(FUNCTIONS)):
        op.execute(f"DROP FUNCTION {signature}")
    op.execute("DROP INDEX ix_f0018_job_actor")
    op.execute("ALTER TABLE outbox_event DROP CONSTRAINT uq_f0018_outbox_event_commit")
