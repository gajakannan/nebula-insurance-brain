"""F0018 runtime isolation: roles, guard functions, row security and exact grants.

ADR-0086 decisions 6 and 7; `database-boundaries.md` is the specification and
`test_f0018_runtime_roles.py` compares it with the catalog.

- Data roles reach tenant rows only under a scope that an issuer login granted for one
  transaction. Control tables are reached only through `brain_guard` functions.
- Roles belong to the cluster, so a second database reuses them. An existing role must
  match exactly; this migration never repairs one. Login roles get no password.
- The first run needs a superuser, because it creates the roles.

Downgrade refuses once F0018 rows or issuer bindings exist. It leaves the roles, which
another database of the cluster may use.

Revision ID: 0022
Revises: 0021
"""

import logging
from collections.abc import Sequence
from pathlib import Path

from alembic import op
from sqlalchemy import text

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: Sequence[str] | str | None = None
depends_on: Sequence[str] | str | None = None

log = logging.getLogger("alembic.runtime.migration")

GUARD_SQL = Path(__file__).with_name("0022_f0018_guard_functions.sql")

A, W, O, N = "brain_app", "brain_worker", "brain_operator", "brain_ontology"
AI, WI, OI, NI = (f"{role}_issuer" for role in (A, W, O, N))
P, MIGRATOR = "brain_provisioner", "brain_migrator"
OWNER, SCOPE, GUARD = "brain_owner", "brain_scope_guard", "brain_bootstrap_guard"
DATA_ROLES, ISSUERS = (A, W, O, N), (AI, WI, OI, NI)


def _timeouts(lock: str, idle: str, statement: str) -> tuple[str, ...]:
    return (
        f"idle_in_transaction_session_timeout={idle}",
        f"lock_timeout={lock}",
        f"statement_timeout={statement}",
    )


# Login role -> its exact settings. They limit accidents, not a hostile session.
LOGINS: dict[str, tuple[str, ...]] = {
    A: _timeouts("10s", "60s", "60s"),
    W: _timeouts("30s", "10min", "10min"),
    O: _timeouts("30s", "60s", "60s"),
    N: _timeouts("30s", "5min", "5min"),
    **dict.fromkeys(ISSUERS, _timeouts("10s", "60s", "30s")),
    P: _timeouts("30s", "60s", "60s"),
    MIGRATOR: (),
}
ROLES = (OWNER, SCOPE, GUARD, *LOGINS)

# --- privilege matrix -------------------------------------------------------------------
# S = SELECT, I = INSERT, L = UPDATE (id) for row locks only, U:columns = UPDATE (columns).

_CONTENT = ("content_block", "content_table", "content_table_cell", "content_table_cell_block")
_JOB = "S I U:state,attempt,generation,available_at,leased_until,result_ref"
_DELIVERY = (
    "S I U:attempts,fence,lease_owner,lease_expires_at,next_attempt_at,last_reason,delivered_at"
)
_ONTOLOGY_ONLY = (
    "ontology_module_version",
    "ontology_release_module",
    "ontology_change_record",
    "ontology_impact_report",
    "ontology_release_review",
)

MATRIX: dict[str, dict[str, str]] = {
    "assertion": {A: "S I L", W: "S I", O: "S"},
    "assertion_evidence": {A: "S I L", W: "S I"},
    "assertion_semantics": {A: "S I", W: "S", N: "S"},
    "assertion_document_reference": {A: "S"},
    "assertion_name_claim": {A: "S"},
    "semantic_interpretation_run": {A: "S L", W: "S I"},
    "learning_candidate_reservation": {A: "S I L"},
    "review_submission_attempt": {A: "S I L"},
    "review_batch": {A: "S I"},
    "review_item": {A: "S I U:status", W: "S I"},
    "review_decision": {A: "S I L"},
    "content_artifact": {
        A: "S L",
        W: "S I U:publication_state,artifact_contract_version,recipe_sha256,manifest_sha256",
        O: "S",
    },
    **dict.fromkeys(_CONTENT, {A: "S", W: "S I"}),
    "content_artifact_state_event": {W: "S I"},
    "content_repair_record": {W: "S I"},
    "source_document": {A: "S L", W: "S I", O: "S"},
    "document_version": {A: "S L", W: "S I", O: "S"},
    "document_date_candidate": {A: "S", W: "S"},
    "document_date_selection": {A: "S", W: "S"},
    "document_classification": {A: "S", W: "S I"},
    "document_profile_selection": {A: "S", W: "S I"},
    "document_package_member": {A: "S", W: "S I"},
    "package_completeness_result": {A: "S", W: "S I"},
    "document_package": {A: "S L", W: "S I L"},
    "document_profile": {A: "S", W: "S", N: "S I"},
    "document_job": {W: _JOB},
    "document_artifact_lease": {W: "S I U:job_id,generation,leased_until"},
    "document_job_event": {W: "S I"},
    "document_job_outbox": {W: "S I U:delivered_at"},
    "ontology_release": {A: "S", W: "S", N: "S I"},
    "ontology_release_selection": {A: "S", W: "S", N: "S I"},
    "ontology_term": {A: "S", W: "S", N: "S I"},
    **dict.fromkeys(_ONTOLOGY_ONLY, {N: "S I"}),
    "fact_slot": {A: "S L", O: "S", N: "S"},
    "fact_slot_qualifier": {A: "S"},
    "entity_identity": {A: "S"},
    "entity_knowledge_base": {A: "S"},
    "canonical_commit": {A: "S I", W: "S", O: "S I"},
    "canonical_fact_version": {A: "S I U:recorded", O: "S"},
    "canonical_fact_change": {A: "S I L"},
    "outbox_event": {A: "S I", W: "S", O: "S I"},
    "commit_attempt": {A: "S I"},
    "commit_attempt_event": {A: "S I"},
    "commit_referral_event": {A: "S I"},
    "derivation_record": {A: "S I"},
    "derivation_input": {A: "S I"},
    "commit_source_basis": {A: "S I"},
    "commit_review_referral_assertion": {A: "S I"},
    "commit_review_referral": {A: "S I U:review_item_id"},
    "source_authority_release": {A: "S", O: "S I"},
    "source_authority_selection": {A: "S", O: "S I"},
    "source_attestation": {A: "S", O: "S I"},
    "source_attestation_event": {A: "S", O: "S I"},
    "commit_context": {A: "S", O: "S I"},
    "lifecycle_record": {A: "S I", O: "S I"},
    "source_tombstone": {O: "S I"},
    "operator_command": {O: "S I"},
    "outbox_delivery": {W: _DELIVERY},
    "outbox_delivery_attempt": {W: "S I"},
    "projection_receipt": {W: "S I"},
    "resource_access": {A: "S", W: "S", N: "S"},
    "knowledge_base": {A: "S", W: "S", O: "S", N: "S"},
    "membership": {O: "S"},
    # Function-only control tables: no data role has any privilege.
    **dict.fromkeys(
        (
            "tenant",
            "workspace",
            "operator_capability",
            "operator_capability_event",
            "audit_event",
            "authentication_event",
            "principal",
            "principal_authority",
            "external_identity",
            "delegation",
            "policy_release",
            "policy_release_pointer",
            "browser_login_attempt",
            "browser_session",
            "session_event",
            "credential_rejection_window",
        ),
        {},
    ),
}
LEDGER = "alembic_version"

_SESSION_COLUMNS = (
    "U:ended_at,end_reason,token_ciphertext,key_id,csrf_ciphertext,access_expires_at,"
    "renewal_count,last_activity_at,idle_expires_at,active_tenant_id,active_knowledge_base_id,"
    "end_session_state_digest,end_session_requested_at,end_session_outcome,end_session_outcome_at"
)
# What the guard functions need, and nothing else. D = DELETE.
GUARD_MATRIX: dict[str, str] = {
    **dict.fromkeys(
        (
            "assertion",
            "assertion_evidence",
            "review_item",
            "review_decision",
            "content_artifact",
            "canonical_commit",
            "canonical_fact_version",
            "outbox_event",
            "derivation_record",
            "derivation_input",
            "commit_review_referral",
            "commit_review_referral_assertion",
            "source_tombstone",
            "outbox_delivery",
            "document_job_outbox",
            "document_package",
            "knowledge_base",
            "tenant",
        ),
        "S",
    ),
    "document_job": "S U:state",
    "document_artifact_lease": "S U:leased_until",
    "document_job_event": "I",
    "resource_access": "S I U:dependency_keys,revision",
    "membership": "S U:revoked_at,grant_revision",
    "operator_capability": "S I U:revoked_at,revision",
    "operator_capability_event": "I",
    "audit_event": "S I",
    "authentication_event": "I",
    "principal": "S I L",
    "principal_authority": "S I U:revision",
    "external_identity": "S I",
    "delegation": "S L",
    "policy_release_pointer": "S L",
    "browser_login_attempt": "S I D U:consumed_at",
    "browser_session": f"S I {_SESSION_COLUMNS}",
    "session_event": "I",
    "credential_rejection_window": "S I D U:rejected_count",
}
CONTROL_MATRIX: dict[str, str] = {
    "scope_ticket": "S I D U:consumed_at",
    "runtime_transaction_context": (
        "S I U:xid,started_at,data_role,principal_id,acting_principal_id,delegation_id,tenant_id,"
        "knowledge_base_id,denial_cause,capability_action,capability_target"
    ),
    "dispatch_cursor": "S I U:last_dispatched_at",
    "issuer_principal": "S I U:unbound_at",
    "audit_event_kind": "S",
}
SEQUENCES = {
    "commit_attempt_event_sequence_seq": A,
    "commit_referral_event_sequence_seq": A,
}

# --- function contracts -----------------------------------------------------------------

_ALL_DATA, _READERS = DATA_ROLES, (A, W, N)
EXECUTE: dict[str, tuple[str, ...]] = {
    "current_tenant": _ALL_DATA,
    "current_knowledge_base": _ALL_DATA,
    "current_actor": _ALL_DATA,
    "current_executor": _ALL_DATA,
    "current_action": _ALL_DATA,
    "target_allows": (A, O),
    "wrote_audit": (A, W),
    "issue_scope": ISSUERS,
    "bind_scope": _ALL_DATA,
    "find_identity": ISSUERS,
    "resolve_identity": (AI,),
    "append_authentication_event": (AI,),
    "next_dispatch_scope": (WI,),
    "current_policy_release": _READERS,
    "lock_authority": _READERS,
    "bound_delegation": _READERS,
    "scope_slices": _READERS,
    "lock_resource_access": _READERS,
    "register_resource_access": (A, W),
    "tighten_slot": (A,),
    "is_tombstoned": _READERS,
    "lock_capability": (A, O),
    "append_decision": _READERS,
    "append_event": _ALL_DATA,
    "transaction_decisions": _READERS,
    "scoped_decision": (A,),
    "review_decision_recorded": (A,),
    "active_job_count": (W,),
    "close_inaccessible_job": (W,),
    "revoke_membership": (O,),
    **dict.fromkeys(
        (
            "grant_capability",
            "revoke_capability",
            "list_capabilities",
            "bind_issuer_principal",
            "unbind_issuer_principal",
        ),
        (P,),
    ),
    **dict.fromkeys(
        (
            "start_login_attempt",
            "consume_login_attempt",
            "create_session",
            "find_session",
            "get_session",
            "lock_session",
            "touch_session",
            "renew_session",
            "end_session",
            "append_session_event",
            "principal_memberships",
            "set_active_knowledge_base",
            "begin_end_session",
            "fail_end_session",
            "complete_end_session",
            "sweep_end_sessions",
            "rejection_count",
            "count_rejection",
        ),
        (AI,),
    ),
}
# Owned by the scope guard: they read the transaction context and nothing else.
SCOPE_FUNCTIONS = (
    "bound_context",
    "scoped_context",
    "current_tenant",
    "current_knowledge_base",
    "current_actor",
    "current_executor",
    "current_action",
    "target_allows",
)

AUDIT_KINDS: dict[str, tuple[str, ...]] = {
    A: ("review_decision_recorded", "review_submission_refused"),
    W: (
        "document_profile_selection",
        "document_classification_declared",
        "document_classification_corrected",
        "document_package_declared",
        "document_package_member_added",
        "content_artifact_published",
        "content_artifact_quarantined",
        "content_artifact_repaired",
        "content_artifact_verified",
        "content_repair_recorded",
    ),
    O: ("operator_command",),
    N: (
        "ontology_release_install",
        "ontology_release_install_extension",
        "ontology_release_report",
        "ontology_release_review",
        "ontology_release_activate",
        "ontology_release_rollback",
    ),
}

# --- policies ---------------------------------------------------------------------------

TENANT = "(SELECT brain_guard.current_tenant())"
KB = "(SELECT brain_guard.current_knowledge_base())"
ACTOR = "(SELECT brain_guard.current_actor())"
ACTION = "(SELECT brain_guard.current_action())"
COMMITS = f"{ACTION} = 'execute_canonical_commit'"

OWNED = f"tenant_id = {TENANT} AND knowledge_base_id = {KB}"
SCOPE_CONDITION = {
    "knowledge_base": f"tenant_id = {TENANT} AND id = {KB}",
    "entity_identity": (
        f"tenant_id = {TENANT} AND EXISTS (SELECT 1 FROM public.entity_knowledge_base k "
        f"WHERE k.entity_id = entity_identity.id AND k.tenant_id = {TENANT} "
        f"AND k.knowledge_base_id = {KB})"
    ),
    "document_job_event": (
        "EXISTS (SELECT 1 FROM public.document_job j WHERE j.id = document_job_event.job_id "
        f"AND j.tenant_id = {TENANT} AND j.knowledge_base_id = {KB})"
    ),
    "outbox_event": (
        "EXISTS (SELECT 1 FROM public.canonical_commit c WHERE c.id = outbox_event.commit_id "
        f"AND c.tenant_id = {TENANT} AND c.knowledge_base_id = {KB})"
    ),
}

ACTOR_COLUMNS = {
    "assertion_semantics": "created_by",
    "commit_attempt": "principal_id",
    "commit_context": "actor_principal_id",
    "commit_review_referral": "principal_id",
    "content_artifact_state_event": "actor_principal_id",
    "content_block": "created_by",
    "content_repair_record": "recorded_by",
    "content_table": "created_by",
    "content_table_cell": "created_by",
    "content_table_cell_block": "created_by",
    "document_classification": "declared_by",
    "document_package": "declared_by",
    "document_package_member": "added_by",
    "learning_candidate_reservation": "reviewer_principal_id",
    "lifecycle_record": "actor_principal_id",
    "ontology_impact_report": "generated_by",
    "ontology_module_version": "created_by",
    "ontology_release": "installed_by",
    "ontology_release_review": "reviewer_principal_id",
    "ontology_release_selection": "actor_principal_id",
    "operator_command": "actor_principal_id",
    "review_batch": "assembling_principal_id",
    "review_decision": "reviewer_principal_id",
    "review_submission_attempt": "reviewer_principal_id",
    "source_attestation": "actor_principal_id",
    "source_attestation_event": "actor_principal_id",
    "source_authority_release": "approved_by",
    "source_authority_selection": "actor_principal_id",
}


def _operator(action: str, target: str) -> str:
    return f"{ACTION} = '{action}' AND brain_guard.target_allows({target})"


# (table, suffix, role, command, condition): RESTRICTIVE, checked on the new row only. A
# USING clause would silently hide rows from row locks.
CONDITIONS: tuple[tuple[str, str, str, str, str], ...] = (
    *((t, "commit_action", A, "INSERT", COMMITS) for t in (
        "canonical_commit", "canonical_fact_change", "commit_source_basis", "derivation_record",
        "derivation_input", "outbox_event",
    )),
    *(("canonical_fact_version", f"commit_{verb.lower()}", A, verb,
       f"{COMMITS} AND brain_guard.target_allows(slot_id)") for verb in ("INSERT", "UPDATE")),
    *((t, "operator_action", O, "INSERT", f"{ACTION} IS NOT NULL") for t in (
        "canonical_commit", "outbox_event", "operator_command",
    )),
    ("lifecycle_record", "retraction", A, "INSERT",
     f"{COMMITS} AND event_type = 'CANONICAL_RETRACTED'"),
    # A deletion's targets are its tombstones, which the deferred trigger requires.
    ("lifecycle_record", "operator_action", O, "INSERT",
     "CASE event_type "
     f"WHEN 'SOURCE_WITHDRAWN' THEN {_operator('withdraw_source', 'document_version_id')} "
     f"WHEN 'ACCESS_REVOKED' THEN {_operator('revoke_access', "(event->>'grant_id')::uuid")} "
     f"WHEN 'AUTHORIZED_DELETION' THEN {ACTION} = 'record_deletion' ELSE false END"),
    ("source_tombstone", "operator_action", O, "INSERT",
     _operator("record_deletion", "target_id")),
    ("source_authority_release", "operator_action", O, "INSERT",
     _operator("release_source_policy", "policy_id")),
    ("source_authority_selection", "operator_action", O, "INSERT",
     _operator("activate_source_policy",
               "(SELECT r.policy_id FROM public.source_authority_release r "
               "WHERE r.id = release_id)")),
    ("source_attestation", "operator_action", O, "INSERT",
     _operator("attest_source", "document_version_id")),
    ("source_attestation_event", "operator_action", O, "INSERT",
     f"({_operator('revoke_attestation', 'attestation_id')}) OR ("
     + _operator("attest_source", "(SELECT a.document_version_id FROM public.source_attestation a "
                                  "WHERE a.id = attestation_id)") + ")"),
    ("commit_context", "operator_action", O, "INSERT",
     _operator("bind_commit_context", "slot_id")),
    ("document_job", "executor", W, "INSERT",
     "payload->>'actor_id' = (SELECT brain_guard.current_executor())::text"),
    ("assertion", "machine_extraction", W, "INSERT",
     "origin = 'MACHINE_EXTRACTION' AND version = 1 AND run_id IS NOT NULL "
     "AND original_assertion_id IS NULL"),
    ("review_item", "import_task", W, "INSERT",
     "type IN ('PROVENANCE_CORRECTION', 'EXTRACTION_CORRECTION') AND status = 'open' "
     "AND review_batch_id IS NULL"),
    ("commit_attempt_event", "own_audit", A, "INSERT",
     "brain_guard.wrote_audit(audit_event_id)"),
    ("content_artifact_state_event", "own_audit", W, "INSERT",
     "brain_guard.wrote_audit(audit_event_id)"),
)  # fmt: skip

OWNER_KEYS = (
    "ALTER TABLE content_repair_record ADD CONSTRAINT uq_f0018_repair_owner "
    "UNIQUE (id, tenant_id, knowledge_base_id)",
    "ALTER TABLE semantic_interpretation_run ADD CONSTRAINT fk_f0018_run_selection_owner "
    "FOREIGN KEY (document_profile_selection_id, tenant_id, knowledge_base_id) "
    "REFERENCES document_profile_selection (id, tenant_id, knowledge_base_id)",
    "ALTER TABLE content_artifact_state_event ADD CONSTRAINT fk_f0018_state_repair_owner "
    "FOREIGN KEY (repair_record_id, tenant_id, knowledge_base_id) "
    "REFERENCES content_repair_record (id, tenant_id, knowledge_base_id)",
    "ALTER TABLE content_repair_record ADD CONSTRAINT fk_f0018_repair_resolves_owner "
    "FOREIGN KEY (resolves_id, tenant_id, knowledge_base_id) "
    "REFERENCES content_repair_record (id, tenant_id, knowledge_base_id)",
)
DROP_OWNER_KEYS = (
    "ALTER TABLE content_repair_record DROP CONSTRAINT fk_f0018_repair_resolves_owner",
    "ALTER TABLE content_artifact_state_event DROP CONSTRAINT fk_f0018_state_repair_owner",
    "ALTER TABLE semantic_interpretation_run DROP CONSTRAINT fk_f0018_run_selection_owner",
    "ALTER TABLE content_repair_record DROP CONSTRAINT uq_f0018_repair_owner",
)

# The 0016 trigger reads `audit_event`, which no data role may read. It takes no argument and
# compares the new row only, so it alone runs with the rights of the guard owner.
ATTEMPT_GUARD = "brain_f0009_attempt_guard()"
_TRIGGER = "LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, public, pg_temp"
TRIGGER_FUNCTIONS = (
    f"""
CREATE FUNCTION brain_f0018_lock_only() RETURNS trigger {_TRIGGER} AS $$
BEGIN
    IF NEW.id IS DISTINCT FROM OLD.id THEN
        RAISE EXCEPTION 'the id of a row is immutable' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END
$$""",
    f"""
CREATE FUNCTION brain_f0018_deletion_targets() RETURNS trigger {_TRIGGER} AS $$
BEGIN
    IF NEW.event_type = 'AUTHORIZED_DELETION' AND NOT EXISTS (
        SELECT 1 FROM public.source_tombstone t WHERE t.lifecycle_record_id = NEW.id) THEN
        RAISE EXCEPTION 'a deletion record names its targets' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END
$$""",
)

# Tables and functions an extension owns are control metadata, not application objects.
_NOT_EXTENSION = "NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = o.oid AND d.deptype = 'e')"
_TABLES = (
    "SELECT o.relname FROM pg_class o WHERE o.relnamespace = 'public'::regnamespace "
    f"AND o.relkind IN ('r', 'p', 'v', 'm', 'f') AND {_NOT_EXTENSION} ORDER BY 1"
)
_FUNCTIONS = (
    "SELECT o.oid::regprocedure::text AS signature, o.proname AS name FROM pg_proc o "
    f"WHERE o.pronamespace = CAST(:schema AS regnamespace) AND {_NOT_EXTENSION} ORDER BY 1"
)


class PreflightError(RuntimeError):
    """The database is not in the state this migration was reviewed for."""


def _columns(grant: str) -> dict[str, str]:
    """`S I U:a,b` -> privilege -> its column list, empty for the whole table."""
    names = {"S": "SELECT", "I": "INSERT", "D": "DELETE"}
    result: dict[str, str] = {}
    for item in grant.split():
        if item == "L":
            result["UPDATE"] = "(id)"
        elif item.startswith("U:"):
            result["UPDATE"] = f"({item[2:]})"
        else:
            result[names[item]] = ""
    return result


def _grant(table: str, role: str, grant: str) -> str:
    rights = ", ".join(f"{name} {cols}".strip() for name, cols in _columns(grant).items())
    return f"GRANT {rights} ON {table} TO {role}"


def policies() -> list[str]:
    statements = []
    for table, roles in MATRIX.items():
        if roles:
            condition = SCOPE_CONDITION.get(table, OWNED)
            statements.append(
                f"CREATE POLICY {table}_scope ON {table} TO {', '.join(roles)} "
                f"USING ({condition}) WITH CHECK ({condition})"
            )
        if table in GUARD_MATRIX:
            statements.append(
                f"CREATE POLICY {table}_guard ON {table} TO {GUARD} USING (true) WITH CHECK (true)"
            )
    for table, column in ACTOR_COLUMNS.items():
        writers = [role for role, grant in MATRIX[table].items() if "I" in grant.split()]
        statements.append(
            f"CREATE POLICY {table}_actor ON {table} AS RESTRICTIVE FOR INSERT "
            f"TO {', '.join(writers)} WITH CHECK ({column} = {ACTOR})"
        )
    for table, suffix, role, verb, condition in CONDITIONS:
        statements.append(
            f"CREATE POLICY {table}_{role.removeprefix('brain_')}_{suffix} ON {table} "
            f"AS RESTRICTIVE FOR {verb} TO {role} WITH CHECK ({condition})"
        )
    return statements


def _lock_only_tables() -> list[str]:
    return [t for t, roles in MATRIX.items() if any("L" in g.split() for g in roles.values())]


def _create_roles(bind) -> None:  # noqa: ANN001
    """Create what is missing; refuse a role that is not exactly as specified."""
    for role in ROLES:
        login = "LOGIN" if role in LOGINS else "NOLOGIN"
        bypass = "BYPASSRLS" if role == MIGRATOR else "NOBYPASSRLS"
        # WHY the handler: another database of the cluster may create the role meanwhile.
        settings = "".join(
            f"ALTER ROLE {role} SET {s.replace('=', ' = ', 1).replace('= ', "= '", 1)}'; "
            for s in LOGINS.get(role, ())
        )
        op.execute(
            f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN "
            f"CREATE ROLE {role} {login} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION "
            f"NOINHERIT {bypass}; {settings}END IF; "
            "EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL; END $$"
        )
    for role in (OWNER, SCOPE, GUARD):
        op.execute(
            f"DO $$ BEGIN IF NOT pg_has_role('{MIGRATOR}', '{role}', 'MEMBER') THEN "
            f"GRANT {role} TO {MIGRATOR} WITH INHERIT TRUE, SET TRUE; END IF; "
            "EXCEPTION WHEN unique_violation THEN NULL; END $$"
        )
    wrong = []
    rows = bind.execute(
        text(
            "SELECT r.rolname, r.rolcanlogin, r.rolbypassrls, r.rolsuper OR r.rolcreatedb OR "
            "r.rolcreaterole OR r.rolreplication OR r.rolinherit AS excess, "
            "(SELECT array_agg(m.roleid::regrole::text ORDER BY 1) FROM pg_auth_members m "
            "WHERE m.member = r.oid) AS member_of, "
            "(SELECT array_agg(c ORDER BY c) FROM pg_db_role_setting s, unnest(s.setconfig) c "
            "WHERE s.setrole = r.oid) AS settings "
            "FROM pg_roles r WHERE r.rolname = ANY(:roles)"
        ),
        {"roles": list(ROLES)},
    ).mappings()
    for row in rows:
        role = row["rolname"]
        members = sorted((OWNER, SCOPE, GUARD)) if role == MIGRATOR else None
        if (
            row["rolcanlogin"] != (role in LOGINS)
            or row["rolbypassrls"] != (role == MIGRATOR)
            or row["excess"]
            or (sorted(row["member_of"]) if row["member_of"] else None) != members
            or tuple(row["settings"] or ()) != LOGINS.get(role, ())
        ):
            wrong.append(role)
    if wrong:
        raise PreflightError(
            f"0022 refused: existing roles differ from the specification: {sorted(wrong)}"
        )
    foreign = (
        bind.execute(
            text(
                "SELECT m.member::regrole::text || ' in ' || m.roleid::regrole::text "
                "FROM pg_auth_members m WHERE m.roleid IN (SELECT oid FROM pg_roles "
                "WHERE rolname = ANY(:held)) AND NOT (m.member = to_regrole(:migrator) "
                "AND m.roleid <> to_regrole(:migrator)) ORDER BY 1"
            ),
            {"held": [OWNER, SCOPE, GUARD, MIGRATOR], "migrator": MIGRATOR},
        )
        .scalars()
        .all()
    )
    if foreign:
        raise PreflightError(f"0022 refused: unexpected role members: {list(foreign)}")


def _preflight(bind) -> None:  # noqa: ANN001
    found = set(bind.execute(text(_TABLES)).scalars())
    expected = {*MATRIX, LEDGER}
    if found != expected:
        raise PreflightError(
            f"0022 refused: unclassified relations {sorted(found - expected)}, "
            f"missing relations {sorted(expected - found)}"
        )
    granted = bind.execute(
        text(
            "SELECT DISTINCT table_name FROM information_schema.role_table_grants "
            "WHERE table_schema = 'public' AND table_name = ANY(:tables) AND grantee = 'PUBLIC'"
        ),
        {"tables": sorted(expected)},
    ).scalars()
    if public := sorted(granted):
        raise PreflightError(f"0022 refused: PUBLIC holds privileges on {public}")


def _functions(bind, schema: str) -> list[tuple[str, str]]:  # noqa: ANN001
    return [tuple(r) for r in bind.execute(text(_FUNCTIONS), {"schema": schema})]


def upgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("0022 inspects the catalog and cannot run offline")
    bind = op.get_bind()
    op.execute("SET LOCAL search_path TO public, pg_catalog")
    op.execute("SET LOCAL row_security = off")
    _preflight(bind)
    _create_roles(bind)

    for statement in OWNER_KEYS:
        op.execute(statement)
    for definition in TRIGGER_FUNCTIONS:
        op.execute(definition)
    for table in _lock_only_tables():
        op.execute(
            f"CREATE TRIGGER trg_f0018_{table}_lock_only BEFORE UPDATE OF id ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION brain_f0018_lock_only()"
        )
    op.execute(
        "CREATE CONSTRAINT TRIGGER trg_f0018_lifecycle_targets AFTER INSERT ON lifecycle_record "
        "DEFERRABLE INITIALLY DEFERRED FOR EACH ROW "
        "EXECUTE FUNCTION brain_f0018_deletion_targets()"
    )
    for statement in GUARD_SQL.read_text().split("--;;\n"):
        bind.exec_driver_sql(statement.replace("%", "%%"))  # the driver reads % as a parameter
    for role, kinds in AUDIT_KINDS.items():
        for kind in kinds:
            op.execute(f"INSERT INTO brain_guard.audit_event_kind VALUES ('{role}', '{kind}')")

    # Functions: nothing public, a safe path everywhere, then the exact executors.
    for schema in ("public", "brain_guard"):
        for signature, _ in _functions(bind, schema):
            op.execute(f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC")
    for signature, name in _functions(bind, "public"):
        op.execute(f"ALTER FUNCTION {signature} SET search_path = pg_catalog, public, pg_temp")
        op.execute(f"ALTER FUNCTION {signature} OWNER TO {OWNER}")
        if name.startswith("brain_capability_") or name in (
            "brain_tombstoned",
            "brain_tighten_slot",
        ):
            op.execute(f"GRANT EXECUTE ON FUNCTION {signature} TO {GUARD}")
    op.execute(
        f"ALTER FUNCTION {ATTEMPT_GUARD} SECURITY DEFINER SET search_path = pg_catalog, pg_temp"
    )
    op.execute(f"ALTER FUNCTION {ATTEMPT_GUARD} OWNER TO {GUARD}")
    for signature, name in _functions(bind, "brain_guard"):
        op.execute(
            f"ALTER FUNCTION {signature} OWNER TO {SCOPE if name in SCOPE_FUNCTIONS else GUARD}"
        )
        # The functions call each other as their owners.
        grantees = [GUARD, *EXECUTE.get(name, ())]
        if name in SCOPE_FUNCTIONS:
            grantees.append(SCOPE)
        op.execute(f"GRANT EXECUTE ON FUNCTION {signature} TO {', '.join(grantees)}")

    # Relations.
    for statement in policies():
        op.execute(statement)
    for table, roles in MATRIX.items():
        op.execute(f"ALTER TABLE {table} OWNER TO {OWNER}")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        for role, grant in roles.items():
            op.execute(_grant(table, role, grant))
    for table, grant in GUARD_MATRIX.items():
        op.execute(_grant(table, GUARD, grant))
    for table, grant in CONTROL_MATRIX.items():
        op.execute(f"ALTER TABLE brain_guard.{table} OWNER TO {SCOPE}")
        op.execute(_grant(f"brain_guard.{table}", GUARD, grant))
    op.execute(f"ALTER TABLE {LEDGER} OWNER TO {OWNER}")
    op.execute(f"GRANT SELECT ON {LEDGER} TO {', '.join((*DATA_ROLES, *ISSUERS))}")
    for sequence, role in SEQUENCES.items():
        op.execute(f"GRANT USAGE ON SEQUENCE {sequence} TO {role}")

    # Schemas, the database and later functions.
    op.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    op.execute(f"ALTER SCHEMA brain_guard OWNER TO {SCOPE}")
    op.execute(f"GRANT USAGE, CREATE ON SCHEMA public TO {OWNER}")
    op.execute(f"GRANT CREATE, USAGE ON SCHEMA brain_guard TO {GUARD}")
    op.execute(f"GRANT USAGE ON SCHEMA public TO {', '.join((GUARD, *DATA_ROLES, *ISSUERS, P))}")
    op.execute(f"GRANT USAGE ON SCHEMA brain_guard TO {', '.join((*DATA_ROLES, *ISSUERS, P))}")
    for role in (OWNER, SCOPE, GUARD, MIGRATOR):
        op.execute(
            f"ALTER DEFAULT PRIVILEGES FOR ROLE {role} REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC"
        )
    database = bind.execute(text("SELECT quote_ident(current_database())")).scalar_one()
    op.execute(f"REVOKE CONNECT, TEMPORARY ON DATABASE {database} FROM PUBLIC")
    op.execute(f"GRANT CONNECT ON DATABASE {database} TO {', '.join(LOGINS)}")
    log.info("0022 F0018 runtime isolation installed; no existing row touched")


def downgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("F0018 downgrade requires an online retained-history check")
    bind = op.get_bind()
    op.execute("SET LOCAL search_path TO public, pg_catalog")
    # A filtered count would read as "empty"; with this setting it is an error instead.
    op.execute("SET LOCAL row_security = off")
    retained = {
        table: bind.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()
        for table in (
            "brain_guard.issuer_principal",
            "brain_guard.dispatch_cursor",
            "operator_capability",
            "operator_command",
            "commit_attempt",
            "lifecycle_record",
            "outbox_delivery",
        )
    }
    if any(retained.values()):
        populated = ", ".join(f"{t}={n}" for t, n in retained.items() if n)
        raise RuntimeError(
            f"0022 downgrade refused: isolation is in use ({populated}). "
            "No rows modified; roll forward instead."
        )
    restored = bind.execute(text("SELECT quote_ident(current_user)")).scalar_one()
    for table in MATRIX:
        for policy in bind.execute(
            text(
                "SELECT policyname FROM pg_policies "
                "WHERE schemaname = 'public' AND tablename = :table"
            ),
            {"table": table},
        ).scalars():
            op.execute(f"DROP POLICY {policy} ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    everyone = ", ".join((GUARD, *DATA_ROLES, *ISSUERS, P))
    op.execute("DROP TRIGGER trg_f0018_lifecycle_targets ON lifecycle_record")
    for table in _lock_only_tables():
        op.execute(f"DROP TRIGGER trg_f0018_{table}_lock_only ON {table}")
    for name in ("brain_f0018_lock_only()", "brain_f0018_deletion_targets()"):
        op.execute(f"DROP FUNCTION {name}")
    op.execute(
        f"ALTER FUNCTION {ATTEMPT_GUARD} SECURITY INVOKER "
        "SET search_path = pg_catalog, public, pg_temp"
    )
    op.execute("DROP SCHEMA brain_guard CASCADE")
    op.execute(f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {everyone}")
    op.execute(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {everyone}")
    for signature, _ in _functions(bind, "public"):
        op.execute(f"REVOKE ALL ON FUNCTION {signature} FROM {everyone}")
        op.execute(f"ALTER FUNCTION {signature} OWNER TO {restored}")
        op.execute(f"GRANT EXECUTE ON FUNCTION {signature} TO PUBLIC")
    for table in (*MATRIX, LEDGER):
        op.execute(f"ALTER TABLE {table} OWNER TO {restored}")
    op.execute(f"REVOKE ALL ON SCHEMA public FROM {everyone}, {OWNER}")
    for role in (OWNER, SCOPE, GUARD, MIGRATOR):
        op.execute(f"ALTER DEFAULT PRIVILEGES FOR ROLE {role} GRANT EXECUTE ON FUNCTIONS TO PUBLIC")
    for statement in DROP_OWNER_KEYS:
        op.execute(statement)
    database = bind.execute(text("SELECT quote_ident(current_database())")).scalar_one()
    op.execute(f"REVOKE CONNECT ON DATABASE {database} FROM {', '.join(LOGINS)}")
    op.execute(f"GRANT CONNECT, TEMPORARY ON DATABASE {database} TO PUBLIC")
