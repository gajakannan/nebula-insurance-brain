"""F0014 document profiles, declared classification, selection and package completeness.

ADR-0085 (Proposed); DDL from the F0014 assembly plan Step 3 with the G0
reconciliation (feature run 2026-12-18-bfac554b). Additive only:

- six tenant/KB-owned tables (ADR-0030): released document profiles, declared
  classifications, profile selections, packages, package members and package
  completeness results;
- UPDATE, DELETE and TRUNCATE are refused on every new table (append-only);
- a deferred constraint trigger refuses a package without a member at commit (D8);
- `semantic_interpretation_run.document_profile_selection_id` (nullable; legacy runs
  keep their free-text profile pair and are never backfilled);
- `ck_document_job_event_reason` also admits `profile_selection_changed`, the
  terminal lease refusal when a queued selection no longer matches (G0 R15).

Classification and selection rows are keyed by the minted artifact and document
version IDs, which exist before their content records (like resource_access with
`allow_before_record`), so they carry no foreign key to content tables.

Downgrade: refuses, under ACCESS EXCLUSIVE locks, while any F0014 row, any run
citing a selection, or any `profile_selection_changed` job event exists.

Revision ID: 0020
Revises: 0019
"""

import logging
from collections.abc import Sequence

from alembic import op
from sqlalchemy import text

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

log = logging.getLogger("alembic.runtime.migration")

_SECURE = "LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public"

# Creation order; drops run in reverse.
TABLES = (
    "document_profile",
    "document_classification",
    "document_profile_selection",
    "document_package",
    "document_package_member",
    "package_completeness_result",
)

# The 0009 + 0010 enumeration, frozen here independently of application modules.
PREVIOUS_REASONS = (
    "model_unavailable",
    "model_timeout",
    "model_http_error",
    "model_malformed_output",
    "model_schema_invalid",
    "storage_write_failed",
    "conversion_failed",
    "conversion_timeout",
    "stage_guard_mismatch",
    "unsupported_targeting",
    "unsupported_output",
    "authorization_denied",
    "cancelled",
    "model_budget_exceeded",
    "model_deadline_exceeded",
    "model_contract_fallback",
    "interpretation_failed",
)
ADDED_REASONS = ("profile_selection_changed",)

TABLES_DDL = r"""
CREATE TABLE document_profile (
    id uuid PRIMARY KEY,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    release_id uuid NOT NULL,
    profile_id text NOT NULL CHECK (profile_id ~ '^[a-z][a-z0-9-]{0,47}$'),
    version integer NOT NULL CHECK (version >= 1),
    kind text NOT NULL CHECK (kind IN ('document', 'package')),
    digest char(64) NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
    normalized jsonb NOT NULL,
    created_at timestamptz NOT NULL,
    CONSTRAINT uq_f0014_profile_release UNIQUE (tenant_id, knowledge_base_id, release_id, profile_id),
    CONSTRAINT uq_f0014_profile_owner UNIQUE (id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_profile_kb FOREIGN KEY (knowledge_base_id, tenant_id)
        REFERENCES knowledge_base(id, tenant_id),
    CONSTRAINT fk_f0014_profile_release FOREIGN KEY (release_id, tenant_id, knowledge_base_id)
        REFERENCES ontology_release(id, tenant_id, knowledge_base_id)
);

CREATE TABLE document_classification (
    id uuid PRIMARY KEY,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    artifact_id uuid NOT NULL,
    document_version_id uuid NOT NULL,
    document_kind text NOT NULL,
    line_of_business text,
    form_identifier jsonb,
    form_edition text,
    basis text NOT NULL CHECK (basis = 'DECLARED'),
    release_id uuid NOT NULL,
    declared_by uuid NOT NULL REFERENCES principal(id),
    attributed_to uuid REFERENCES principal(id),
    supersedes uuid,
    change_reason text,
    rationale text,
    recorded_at timestamptz NOT NULL,
    CONSTRAINT ck_f0014_classification_correction CHECK (
        (supersedes IS NULL AND change_reason IS NULL AND rationale IS NULL)
        OR (supersedes IS NOT NULL AND change_reason = 'corrected' AND length(rationale) > 0)),
    CONSTRAINT uq_f0014_classification_owner UNIQUE (id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_classification_kb FOREIGN KEY (knowledge_base_id, tenant_id)
        REFERENCES knowledge_base(id, tenant_id),
    CONSTRAINT fk_f0014_classification_release FOREIGN KEY (release_id, tenant_id, knowledge_base_id)
        REFERENCES ontology_release(id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_classification_supersedes FOREIGN KEY (supersedes, tenant_id, knowledge_base_id)
        REFERENCES document_classification(id, tenant_id, knowledge_base_id)
);
CREATE UNIQUE INDEX uq_f0014_classification_successor
    ON document_classification (supersedes) WHERE supersedes IS NOT NULL;
CREATE UNIQUE INDEX uq_f0014_classification_first
    ON document_classification (tenant_id, knowledge_base_id, document_version_id)
    WHERE supersedes IS NULL;
CREATE INDEX ix_f0014_classification_artifact
    ON document_classification (tenant_id, knowledge_base_id, artifact_id);

CREATE TABLE document_profile_selection (
    id uuid PRIMARY KEY,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    artifact_id uuid NOT NULL,
    document_version_id uuid NOT NULL,
    classification_id uuid NOT NULL,
    release_id uuid,
    outcome text NOT NULL CHECK (outcome IN ('SELECTED', 'REJECTED')),
    reason text,
    profile_row_id uuid,
    job_mode text CHECK (job_mode IN ('INTERPRET', 'CONTENT_ONLY')),
    resolved_modules jsonb NOT NULL,
    extraction_ref text,
    extraction_schema_sha256 char(64),
    job_id uuid,
    recorded_at timestamptz NOT NULL,
    CONSTRAINT ck_f0014_selection_outcome CHECK (
        (outcome = 'SELECTED' AND reason IS NULL AND profile_row_id IS NOT NULL
            AND release_id IS NOT NULL AND job_mode IS NOT NULL AND job_id IS NOT NULL
            AND ((job_mode = 'INTERPRET') = (extraction_ref IS NOT NULL))
            AND ((extraction_ref IS NULL) = (extraction_schema_sha256 IS NULL)))
        OR (outcome = 'REJECTED'
            AND reason IN ('NO_ACTIVE_RELEASE', 'NO_PROFILE', 'AMBIGUOUS_PROFILE')
            AND profile_row_id IS NULL AND job_mode IS NULL AND job_id IS NULL
            AND extraction_ref IS NULL AND extraction_schema_sha256 IS NULL)),
    CONSTRAINT uq_f0014_selection_owner UNIQUE (id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_selection_kb FOREIGN KEY (knowledge_base_id, tenant_id)
        REFERENCES knowledge_base(id, tenant_id),
    CONSTRAINT fk_f0014_selection_classification
        FOREIGN KEY (classification_id, tenant_id, knowledge_base_id)
        REFERENCES document_classification(id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_selection_profile FOREIGN KEY (profile_row_id, tenant_id, knowledge_base_id)
        REFERENCES document_profile(id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_selection_release FOREIGN KEY (release_id, tenant_id, knowledge_base_id)
        REFERENCES ontology_release(id, tenant_id, knowledge_base_id)
);
CREATE INDEX ix_f0014_selection_artifact
    ON document_profile_selection (tenant_id, knowledge_base_id, artifact_id);

CREATE TABLE document_package (
    id uuid PRIMARY KEY,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    package_profile_row_id uuid NOT NULL,
    policy_identifier jsonb NOT NULL,
    policy_identifier_key text NOT NULL,
    term_start date NOT NULL,
    term_end date NOT NULL,
    declared_by uuid NOT NULL REFERENCES principal(id),
    attributed_to uuid REFERENCES principal(id),
    created_at timestamptz NOT NULL,
    CONSTRAINT ck_f0014_package_term CHECK (term_end > term_start),
    CONSTRAINT uq_f0014_package_policy_term
        UNIQUE (tenant_id, knowledge_base_id, policy_identifier_key, term_start, term_end),
    CONSTRAINT uq_f0014_package_owner UNIQUE (id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_package_kb FOREIGN KEY (knowledge_base_id, tenant_id)
        REFERENCES knowledge_base(id, tenant_id),
    CONSTRAINT fk_f0014_package_profile
        FOREIGN KEY (package_profile_row_id, tenant_id, knowledge_base_id)
        REFERENCES document_profile(id, tenant_id, knowledge_base_id)
);

CREATE TABLE document_package_member (
    package_id uuid NOT NULL,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    artifact_id uuid NOT NULL,
    document_version_id uuid NOT NULL,
    added_by uuid NOT NULL REFERENCES principal(id),
    added_at timestamptz NOT NULL,
    PRIMARY KEY (package_id, document_version_id),
    CONSTRAINT fk_f0014_member_package FOREIGN KEY (package_id, tenant_id, knowledge_base_id)
        REFERENCES document_package(id, tenant_id, knowledge_base_id)
);
CREATE INDEX ix_f0014_member_version
    ON document_package_member (tenant_id, knowledge_base_id, document_version_id);

CREATE TABLE package_completeness_result (
    id uuid PRIMARY KEY,
    package_id uuid NOT NULL,
    tenant_id uuid NOT NULL,
    knowledge_base_id uuid NOT NULL,
    sequence bigint NOT NULL CHECK (sequence >= 1),
    state text NOT NULL CHECK (state IN ('COMPLETE', 'INCOMPLETE', 'UNDETERMINED')),
    components jsonb NOT NULL,
    processing jsonb NOT NULL,
    source_freshness timestamptz,
    inputs_digest char(64) NOT NULL CHECK (inputs_digest ~ '^[0-9a-f]{64}$'),
    cause text NOT NULL CHECK (cause IN
        ('declared', 'member_added', 'run_imported', 'classification_corrected', 'recompute')),
    cause_classification_id uuid,
    recorded_at timestamptz NOT NULL,
    CONSTRAINT ck_f0014_result_cause CHECK
        ((cause = 'classification_corrected') = (cause_classification_id IS NOT NULL)),
    CONSTRAINT uq_f0014_result_sequence UNIQUE (package_id, sequence),
    CONSTRAINT fk_f0014_result_package FOREIGN KEY (package_id, tenant_id, knowledge_base_id)
        REFERENCES document_package(id, tenant_id, knowledge_base_id),
    CONSTRAINT fk_f0014_result_classification
        FOREIGN KEY (cause_classification_id, tenant_id, knowledge_base_id)
        REFERENCES document_classification(id, tenant_id, knowledge_base_id)
);

ALTER TABLE semantic_interpretation_run ADD COLUMN document_profile_selection_id uuid
    CONSTRAINT fk_f0014_run_selection REFERENCES document_profile_selection(id);
"""


def _refuse(message: str) -> str:
    return f"RAISE EXCEPTION '{message}' USING ERRCODE = 'check_violation';"


FUNCTIONS = {
    "brain_f0014_append_only": f"""
CREATE FUNCTION brain_f0014_append_only() RETURNS trigger {_SECURE} AS $$
BEGIN
    {_refuse("F0014 document profile rows are append-only")}
END
$$""",
    # D8: a package keeps at least one member; members are append-only, so a check at
    # the declaring transaction's commit is enough.
    "brain_f0014_package_has_member": f"""
CREATE FUNCTION brain_f0014_package_has_member() RETURNS trigger {_SECURE} AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.document_package_member m WHERE m.package_id = NEW.id) THEN
        {_refuse("PACKAGE_MEMBERS_REQUIRED: a document package needs at least one member")}
    END IF;
    RETURN NULL;
END
$$""",
}


def _triggers() -> list[str]:
    statements = []
    for table in TABLES:
        statements.append(
            f"CREATE TRIGGER trg_f0014_{table}_append_only BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION brain_f0014_append_only()"
        )
        statements.append(
            f"CREATE TRIGGER trg_f0014_{table}_no_truncate BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION brain_f0014_append_only()"
        )
    statements.append(
        "CREATE CONSTRAINT TRIGGER trg_f0014_package_has_member AFTER INSERT ON document_package "
        "DEFERRABLE INITIALLY DEFERRED FOR EACH ROW "
        "EXECUTE FUNCTION brain_f0014_package_has_member()"
    )
    return statements


def _reasons(reasons: Sequence[str]) -> None:
    op.drop_constraint(
        "ck_document_job_event_reason", "document_job_event", type_="check", schema="public"
    )
    allowed = ", ".join(f"'{reason}'" for reason in reasons)
    op.create_check_constraint(
        "ck_document_job_event_reason",
        "document_job_event",
        f"reason IS NULL OR reason IN ({allowed})",
        schema="public",
    )


def upgrade() -> None:
    op.execute("SET LOCAL search_path TO public, pg_catalog")
    for definition in FUNCTIONS.values():
        op.execute(definition)
    op.execute(TABLES_DDL)
    for statement in _triggers():
        op.execute(statement)
    _reasons(PREVIOUS_REASONS + ADDED_REASONS)
    log.info("0020 F0014 document profile tables installed; no existing row touched")


def downgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("F0014 downgrade requires an online retained-history check")
    op.execute("SET LOCAL search_path TO public, pg_catalog")
    bind = op.get_bind()
    # WHY: ACCESS EXCLUSIVE in a fixed order makes the emptiness check and the
    # drops one race-free step.
    for table in sorted((*TABLES, "semantic_interpretation_run", "document_job_event")):
        bind.execute(text(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE"))
    counts = {t: bind.execute(text(f"SELECT count(*) FROM {t}")).scalar_one() for t in TABLES}
    counts["semantic_interpretation_run(selection)"] = bind.execute(
        text(
            "SELECT count(*) FROM semantic_interpretation_run "
            "WHERE document_profile_selection_id IS NOT NULL"
        )
    ).scalar_one()
    counts["document_job_event(profile_selection_changed)"] = bind.execute(
        text("SELECT count(*) FROM document_job_event WHERE reason = 'profile_selection_changed'")
    ).scalar_one()
    if any(counts.values()):
        populated = ", ".join(f"{t}={n}" for t, n in counts.items() if n)
        raise RuntimeError(
            f"0020 downgrade refused: F0014 rows exist ({populated}). "
            "No rows modified; roll forward instead."
        )
    _reasons(PREVIOUS_REASONS)
    op.execute("ALTER TABLE semantic_interpretation_run DROP COLUMN document_profile_selection_id")
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE {table}")
    for name in reversed(list(FUNCTIONS)):
        op.execute(f"DROP FUNCTION {name}()")
