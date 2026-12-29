"""F0018-S0009: the database boundary, proved with the real logins.

The first part compares `database-boundaries.md` and the 0022 declarations with the
catalog. The second part attacks the boundary from each login. An administrator connection
only seeds and inspects; it never stands in for a runtime role.
"""

from __future__ import annotations

import importlib.util
import json
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from uuid import uuid4

import psycopg
import pytest
from brain_domain.commits import OperatorAction
from brain_persistence.runtime_scope import (
    _CHECKS,
    AsyncRuntime,
    RuntimeScopeError,
    ScopeRequest,
    WorkerRuntime,
)
from brain_testing import fixtures
from brain_testing.runtime_roles import DATA, bind, enable, login
from engine.tests.fixtures.commits import harness as h
from psycopg import errors, sql
from sqlalchemy import text
from sqlalchemy.orm import Session

from brain_worker.outbox_projector import deliver_next

ROOT = Path(__file__).resolve().parents[3]
FEATURE = "F0018-canonical-commit-service-and-action-authorization"
DOCUMENT = next(ROOT.glob(f"planning-mds/features/**/{FEATURE}/database-boundaries.md"))
MIGRATION = ROOT / "engine/migrations/versions/0022_f0018_runtime_isolation.py"
ROLE = {"A": "brain_app", "W": "brain_worker", "O": "brain_operator", "N": "brain_ontology"}
ROLE |= {f"{k}I": f"{v}_issuer" for k, v in list(ROLE.items())} | {"P": "brain_provisioner"}
GUARDS = {"brain_scope_guard", "brain_bootstrap_guard"}

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits


@pytest.fixture(scope="module")
def spec() -> ModuleType:
    loaded = importlib.util.spec_from_file_location("f0018_0022", MIGRATION)
    assert loaded and loaded.loader
    module = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(module)
    return module


def section(start: str) -> list[list[str]]:
    """The cells of the first table after `start` in the design document."""
    body = DOCUMENT.read_text(encoding="utf-8").split(start, 1)[1]
    table = re.search(r"(?:^\|.*\n)+", body, re.M)
    assert table
    lines = [re.split(r"(?<!\\)\|", line)[1:-1] for line in table[0].splitlines()]
    return [[cell.strip() for cell in cells] for cells in lines[2:]]


# --- low-level access ---------------------------------------------------------------------


@contextmanager
def connect(w, role: str) -> Iterator[psycopg.Connection]:  # type: ignore[no-untyped-def]
    enable(w.url)
    with psycopg.connect(login(w.url, role).replace("+psycopg", "")) as connection:
        yield connection


def position(connection: psycopg.Connection) -> tuple:
    row = connection.execute(
        "SELECT pg_backend_pid(), pg_current_xact_id()::text, transaction_timestamp()"
    ).fetchone()
    assert row
    return row


def issue(w, role, principal, at, *, scope=None, resource=None, delegation=None) -> bytes:  # type: ignore[no-untyped-def]
    """One ticket from the issuer of `role` for the transaction `at`."""
    kind, identifier = resource or (None, None)
    tenant, kb = scope or (None, None)
    with connect(w, f"{role}_issuer") as issuer:
        row = issuer.execute(
            "SELECT brain_guard.issue_scope(%s, %s, %s, %s, %s, %s, %s, %s::text::xid8, %s)",
            (principal, delegation, kind, identifier, tenant, kb, *at),
        ).fetchone()
        assert row
        return row[0]


@contextmanager
def scoped(w, role, principal, **request) -> Iterator[psycopg.Connection]:  # type: ignore[no-untyped-def]
    """A transaction of `role` with a bound scope, rolled back at the end."""
    with connect(w, role) as connection:
        token = issue(w, role, principal, position(connection), **request)
        connection.execute("SELECT brain_guard.bind_scope(%s)", (token,))
        yield connection
        connection.rollback()


def refused(connection, statement: str, *params, code: str | None = None) -> str:  # type: ignore[no-untyped-def]
    """The statement fails; the transaction stays usable. Returns the message."""
    with pytest.raises(psycopg.Error) as failure, connection.transaction():
        connection.execute(statement, params)
    if code:
        assert failure.value.sqlstate == code, failure.value
    return str(failure.value.diag.message_primary)


DENIED = errors.InsufficientPrivilege.sqlstate


# --- the catalog is exactly what the document says ----------------------------------------


async def test_functions_match_the_contract_table(commits, spec):
    documented = {}
    for number, signature, executors, *_ in section("### Function contracts"):
        name, arguments = re.fullmatch(r"`(\w+)\((.*)\)`", signature).groups()  # type: ignore[union-attr]
        owner = "brain_scope_guard" if int(number) <= 5 or number == "52" else GUARD_OWNER
        documented[name] = (arguments, {ROLE[e] for e in executors.split()}, owner)
    found, internal = {}, set()
    for name, arguments, owner, executors in commits.rows(
        "SELECT p.proname, oidvectortypes(p.proargtypes), p.proowner::regrole::text, "
        "ARRAY(SELECT CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE a.grantee::regrole::text END "
        "FROM aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        "WHERE a.privilege_type = 'EXECUTE') "
        "FROM pg_proc p WHERE p.pronamespace = 'brain_guard'::regnamespace"
    ):
        runtime = set(executors) - GUARDS
        if not runtime:
            internal.add(name)
            continue
        arguments = arguments.replace("timestamp with time zone", "timestamptz")
        found[name] = (arguments, runtime, owner)
    assert found == documented
    assert set(spec.EXECUTE) == set(documented)
    assert internal and not internal & set(documented)


GUARD_OWNER = "brain_bootstrap_guard"


def privileges(cell: str) -> str:
    """`S I U(a, b), a comment` -> `S I U:a,b`, the notation of the migration."""
    cell = re.sub(r"U\(([^)]*)\)", lambda m: "U:" + m[1].replace(" ", ""), cell)
    cell = re.sub(r"(\s*,\s+only .*)$", "", cell)
    return "" if cell == "-" else cell


async def test_grants_match_the_privilege_matrix(commits, spec):
    documented: dict[str, dict[str, str]] = {}
    for tables, *cells in section("## Privilege matrix"):
        for table in re.findall(r"`(\w+)`", tables):
            if table == "alembic_version":
                continue
            grants = {ROLE[k]: privileges(c) for k, c in zip("AWON", cells, strict=False)}
            documented[table] = {role: grant for role, grant in grants.items() if grant}
    assert documented == {t: dict(g) for t, g in spec.MATRIX.items()}

    def expected(relation: str, role: str, grant: str) -> set[tuple[str, str, str, str]]:
        rows = set()
        for privilege, columns in spec._columns(grant).items():
            for column in columns.strip("()").split(",") if columns else [""]:
                rows.add((relation, role, privilege, column))
        return rows

    want = set()
    for table, roles in spec.MATRIX.items():
        for role, grant in roles.items():
            want |= expected(table, role, grant)
    for table, grant in spec.GUARD_MATRIX.items():
        want |= expected(table, GUARD_OWNER, grant)
    for table, grant in spec.CONTROL_MATRIX.items():
        want |= expected(f"brain_guard.{table}", GUARD_OWNER, grant)
    for role in (*spec.DATA_ROLES, *spec.ISSUERS):
        want |= expected("alembic_version", role, "S")
    acl = (
        "SELECT c.oid::regclass::text, CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE "
        "a.grantee::regrole::text END, a.privilege_type, {column} FROM pg_class c {join} "
        "CROSS JOIN LATERAL aclexplode({source}) a WHERE c.relkind IN ('r', 'p', 'v', 'm', 'f') "
        "AND c.relnamespace IN ('public'::regnamespace, 'brain_guard'::regnamespace) "
        "AND a.grantee <> c.relowner AND NOT EXISTS (SELECT 1 FROM pg_depend d "
        "WHERE d.objid = c.oid AND d.deptype = 'e')"
    )
    found = {
        *commits.rows(acl.format(column="''", join="", source="c.relacl")),
        *commits.rows(
            acl.format(
                column="x.attname",
                join="JOIN pg_attribute x ON x.attrelid = c.oid AND x.attacl IS NOT NULL",
                source="x.attacl",
            )
        ),
    }
    assert found == want


async def test_sequences_schemas_and_the_database_grant_nothing_else(commits, spec):
    enable(commits.url)
    sequences = commits.rows(
        "SELECT c.relname, a.grantee::regrole::text, a.privilege_type FROM pg_class c "
        "CROSS JOIN LATERAL aclexplode(c.relacl) a WHERE c.relkind = 'S' "
        "AND c.relnamespace = 'public'::regnamespace AND a.grantee <> c.relowner"
    )
    assert set(sequences) == {(s, r, "USAGE") for s, r in spec.SEQUENCES.items()}
    runtime = [r for r in spec.ROLES if r in spec.LOGINS and r != spec.MIGRATOR]
    for role in runtime:
        assert commits.scalar("SELECT NOT has_schema_privilege(%s, 'public', 'CREATE')", role)
        assert commits.scalar("SELECT NOT has_schema_privilege(%s, 'brain_guard', 'CREATE')", role)
        database = "SELECT has_database_privilege(%s, current_database(), %s)"
        assert commits.scalar(database, role, "CONNECT")
        assert not commits.scalar(database, role, "TEMPORARY")
        assert not commits.scalar(database, role, "CREATE")
    assert not commits.scalar(
        "SELECT count(*) FROM pg_database d CROSS JOIN LATERAL aclexplode(d.datacl) a "
        "WHERE d.datname = current_database() AND a.grantee = 0"
    )


async def test_every_table_is_owned_isolated_and_has_the_declared_policies(commits, spec):
    rows = commits.rows(
        "SELECT c.relname, c.relowner::regrole::text, c.relrowsecurity, c.relforcerowsecurity "
        "FROM pg_class c WHERE c.relkind IN ('r', 'p') AND c.relnamespace = 'public'::regnamespace"
        " AND NOT EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = c.oid AND d.deptype = 'e')"
    )
    assert {r[0] for r in rows} == {*spec.MATRIX, "alembic_version"}
    for name, owner, enabled, forced in rows:
        assert owner == "brain_owner", name
        assert (enabled and forced) == (name != "alembic_version"), name
    declared = set()
    for statement in spec.policies():
        name, table = re.match(r"CREATE POLICY (\w+) ON (\w+)", statement).groups()  # type: ignore[union-attr]
        roles = re.search(r" TO ([\w, ]+?) (?:USING|WITH)", statement)[1]  # type: ignore[index]
        verb = re.search(r"FOR (\w+)", statement)
        declared.add(
            (
                table,
                name,
                "RESTRICTIVE" if "RESTRICTIVE" in statement else "PERMISSIVE",
                verb[1] if verb else "ALL",
                tuple(sorted(roles.split(", "))),
            )
        )
        # A USING clause on a restrictive policy would hide rows from row locks (SD-20).
        assert ("AS RESTRICTIVE" in statement) != (" USING (" in statement), statement
    found = commits.rows(
        "SELECT tablename, policyname, permissive, cmd, roles::text[] FROM pg_policies "
        "WHERE schemaname = 'public'"
    )
    assert {(*r[:4], tuple(sorted(r[4]))) for r in found} == declared


async def test_roles_have_only_the_specified_flags_and_memberships(commits, spec):
    rows = commits.rows(
        "SELECT rolname, rolcanlogin, rolbypassrls, rolsuper OR rolcreatedb OR rolcreaterole "
        "OR rolreplication OR rolinherit, ARRAY(SELECT roleid::regrole::text "
        "FROM pg_auth_members WHERE member = r.oid) FROM pg_roles r "
        "WHERE rolname LIKE 'brain\\_%%' AND %s",
        True,
    )
    found = {name: (can, bypass, excess, set(of)) for name, can, bypass, excess, of in rows}
    for role in spec.ROLES:
        migrator = role == spec.MIGRATOR
        members = {"brain_owner", *GUARDS} if migrator else set()
        assert found[role] == (role in spec.LOGINS, migrator, False, members), role


async def test_functions_are_private_and_have_a_safe_path(commits):
    """Conditions 2, 3, 6 and 17, over every schema."""
    rows = commits.rows(
        "SELECT p.oid::regprocedure::text, n.nspname, p.prosecdef, p.proowner::regrole::text, "
        "p.proconfig, p.prosrc, p.provolatile, p.proparallel, EXISTS (SELECT 1 FROM "
        "aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a WHERE a.grantee = 0) "
        "FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
        "WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND (p.prosecdef OR NOT "
        "EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = p.oid AND d.deptype = 'e'))"
    )
    assert len(rows) > 90
    for name, schema, definer, owner, config, body, volatility, parallel, public in rows:
        assert not public, name
        (path,) = [c for c in config or [] if c.startswith("search_path=")]
        assert path.endswith("pg_temp"), (name, path)
        if definer:
            assert owner in {*GUARDS, "brain_owner"}, name
            if schema == "brain_guard":
                assert owner in GUARDS and path == "search_path=pg_catalog, pg_temp", name
            assert not re.search(r"\bEXECUTE\s+(?:'|format|v_)", body), name
        if ".current_" in name and "policy" not in name:
            assert (volatility, parallel) == ("s", "u"), name


async def test_a_later_function_is_not_public(commits, spec):
    enable(commits.url)
    with connect(commits, spec.MIGRATOR) as connection:
        for role in ("brain_owner", *sorted(GUARDS)):
            with connection.transaction(force_rollback=True):
                connection.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
                schema = "public" if role == "brain_owner" else "brain_guard"
                connection.execute(
                    sql.SQL(
                        "CREATE FUNCTION {}.later() RETURNS int LANGUAGE sql AS 'SELECT 1'"
                    ).format(sql.Identifier(schema))
                )
                found = connection.execute(
                    "SELECT has_function_privilege('brain_app', %s, 'EXECUTE')",
                    (f"{schema}.later()",),
                ).fetchone()
                assert found == (False,), role


# Single-column references a runtime role can write, with the reason each is safe.
REFERENCE_EXCEPTIONS = {
    ("document_classification", "attributed_to"): "a principal belongs to no knowledge base",
    ("document_package", "attributed_to"): "a principal belongs to no knowledge base",
    ("outbox_event", "commit_id"): "the row policy requires a visible commit",
    ("document_job_event", "job_id"): "the row policy requires a visible job",
    ("commit_attempt_event", "audit_event_id"): "the insert policy calls wrote_audit",
    ("content_artifact_state_event", "audit_event_id"): "the insert policy calls wrote_audit",
}


async def test_every_writable_reference_is_owner_bound(commits, spec):
    """Condition 13. A foreign-key check bypasses row security, so a reference must carry
    its owner, be fixed to the bound actor, or be on the reviewed list."""
    rows = commits.rows(
        "SELECT c.conrelid::regclass::text, ARRAY(SELECT a.attname::text FROM unnest(c.conkey) "
        "WITH ORDINALITY k(n, i) JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = k.n "
        "ORDER BY k.i) FROM pg_constraint c WHERE c.contype = 'f' "
        "AND c.connamespace = 'public'::regnamespace"
    )
    writable = {t for t, g in spec.MATRIX.items() if any("I" in x.split() for x in g.values())}
    owned = {(t, c) for t, cols in rows if "knowledge_base_id" in cols for c in cols}
    used = set()
    for table, columns in rows:
        if table not in writable or "knowledge_base_id" in columns:
            continue
        if set(columns) == {"event_id", "commit_id"}:
            assert (table, "commit_id") in owned, table
            continue
        (column,) = columns
        if (table, column) in owned or spec.ACTOR_COLUMNS.get(table) == column:
            continue
        assert (table, column) in REFERENCE_EXCEPTIONS, f"{table}.{column} has no owner key"
        used.add((table, column))
    assert used == set(REFERENCE_EXCEPTIONS)


# --- tickets and context ------------------------------------------------------------------


async def test_a_ticket_opens_one_transaction_of_one_role(commits):
    """Conditions 4 and 5."""
    w = commits
    with connect(w, "brain_app") as data, connect(w, "brain_app") as other:
        at = position(data)
        token = issue(w, "brain_app", w.service.id, at, scope=w.a.scope)
        refused(other, "SELECT brain_guard.bind_scope(%s)", token, code="BR002")
        refused(data, "SELECT brain_guard.bind_scope(%s)", b"guess", code="BR002")
        with data.transaction(force_rollback=True):
            data.execute("SELECT brain_guard.bind_scope(%s)", (token,))
        # The savepoint undid the bind. No second ticket exists for this transaction, and
        # the first one gives the same scope.
        with pytest.raises(errors.UniqueViolation):
            issue(w, "brain_app", w.service_b.id, at, scope=w.b.scope)
        data.execute("SELECT brain_guard.bind_scope(%s)", (token,))
        assert data.execute("SELECT brain_guard.current_knowledge_base()").fetchone() == (
            w.a.knowledge_base_id,
        )
        refused(data, "SELECT brain_guard.bind_scope(%s)", token, code="BR002")
        data.commit()
        # The scope ended with its transaction, and the ticket is not reusable.
        assert refused(data, "SELECT count(*) FROM fact_slot", code="BR001") == (
            "brain_scope_missing"
        )
        refused(data, "SELECT brain_guard.bind_scope(%s)", token, code="BR002")
        # A ticket for another transaction, start time or role does not fit either.
        for change in ((0, 1), (1, "1"), (2, "2020-01-01T00:00:00+00:00")):
            wrong = list(position(data))
            wrong[change[0]] = change[1]
            token = issue(w, "brain_app", w.service.id, tuple(wrong), scope=w.a.scope)
            refused(data, "SELECT brain_guard.bind_scope(%s)", token, code="BR002")
            data.rollback()


async def test_one_issuer_cannot_block_or_serve_another_data_role(commits):
    """Condition 7 and SD-25."""
    w = commits
    bind(w.url, "brain_worker_issuer", w.service.id)
    with connect(w, "brain_app") as data:
        at = position(data)
        foreign = issue(w, "brain_worker", w.service.id, at, scope=w.a.scope)
        own = issue(w, "brain_app", w.service.id, at, scope=w.a.scope)
        refused(data, "SELECT brain_guard.bind_scope(%s)", foreign, code="BR002")
        data.execute("SELECT brain_guard.bind_scope(%s)", (own,))


async def test_bound_issuers_serve_only_their_principals(commits):
    """Conditions 7 and 8."""
    w = commits
    at = (1, "900", "2026-01-01T00:00:00+00:00")
    for role in ("brain_worker", "brain_ontology"):
        with pytest.raises(psycopg.Error, match="brain_principal_not_bound"):
            issue(w, role, w.service.id, at, scope=w.a.scope)
        with connect(w, f"{role}_issuer") as issuer:
            found = "SELECT * FROM brain_guard.find_identity(%s, %s)"
            identity = (w.service.issuer, w.service.subject)
            assert issuer.execute(found, identity).fetchall() == []
            refused(
                issuer,
                "SELECT * FROM brain_guard.resolve_identity('i', 's', 'service', now())",
                code=DENIED,
            )
            refused(issuer, "SELECT * FROM brain_guard.get_session(%s)", uuid4(), code=DENIED)
    with connect(w, "brain_provisioner") as offline:
        call = "SELECT brain_guard.bind_issuer_principal(%s, %s, %s, %s)"
        for arguments, reason in (
            (("brain_app_issuer", w.service.id, "op", "APP-1"), "issuer_login_invalid"),
            (("brain_worker_issuer", w.reader_b.id, "op", "APP-1"), "issuer_principal_invalid"),
            (("brain_worker_issuer", uuid4(), "op", "APP-1"), "issuer_principal_invalid"),
            (("brain_worker_issuer", w.service.id, "", "APP-1"), "issuer_attribution_required"),
        ):
            assert refused(offline, call, *arguments, code="BR003") == reason
        offline.execute(call, ("brain_worker_issuer", w.service.id, "op", "APP-1"))
        assert (
            refused(offline, call, "brain_worker_issuer", w.service.id, "op", "APP-1")
            == "issuer_already_bound"
        )
        offline.execute(
            call.replace("bind_", "unbind_", 1),
            ("brain_worker_issuer", w.service.id, "op", "APP-2"),
        )
        offline.commit()
    with pytest.raises(psycopg.Error, match="brain_principal_not_bound"):
        issue(w, "brain_worker", w.service.id, at, scope=w.a.scope)
    assert w.rows(
        "SELECT event_type FROM audit_event WHERE event_type LIKE 'issuer_%%' AND %s "
        "ORDER BY occurred_at",
        True,
    ) == [("issuer_principal_bound",), ("issuer_principal_unbound",)]


CAUSES = ("resource_unknown", "not_a_member", "membership_expired", "no_capability")


async def test_a_refused_scope_is_silent_to_the_process_and_named_in_the_audit(commits):
    """Conditions 9 and 11."""
    w = commits
    stranger = w.person()
    member = w.person("TenantMember")
    w.execute(
        "UPDATE membership SET revoked_at = now(), grant_revision = grant_revision + 1 "
        "WHERE principal_id = %s",
        member.id,
    )
    foreign = ("content_artifact", w.b.artifact_id)
    cases = (
        ("brain_app", w.service.id, {"resource": ("content_artifact", uuid4())}, CAUSES[0]),
        ("brain_app", w.service.id, {"resource": foreign}, CAUSES[1]),
        ("brain_app", stranger.id, {"scope": w.a.scope}, CAUSES[1]),
        ("brain_app", member.id, {"scope": w.a.scope}, CAUSES[2]),
        ("brain_operator", w.service.id, {"scope": w.a.scope}, CAUSES[3]),
    )
    for role, principal, request, cause in cases:
        name = "append_event" if role == "brain_operator" else "append_decision"
        kind = "%s, " if role == "brain_operator" else ""
        call = (
            f"SELECT brain_guard.{name}(%s, now(), {kind}'content_artifact', %s, 'read', false, "
            "'missing_attributes', 'hash', 0, 't', NULL, 'denied', %s)"
        )
        with connect(w, role) as data:
            token = issue(w, role, principal, position(data), **request)
            data.execute("SELECT brain_guard.bind_scope(%s)", (token,))
            message = refused(data, "SELECT count(*) FROM knowledge_base", code="BR001")
            assert message == "brain_scope_missing"
            event_id = uuid4()
            forged = json.dumps({"operation_outcome": "denied", "denial_cause": "forged"})
            arguments = [event_id, *(["operator_command"] if kind else []), w.b.artifact_id, forged]
            data.execute(call, arguments)
            if role == "brain_app":
                refused(data, "SELECT * FROM brain_guard.transaction_decisions()", code="BR001")
            data.commit()
        payload, actor = w.rows(
            "SELECT payload, actor_principal_id FROM audit_event WHERE id = %s", event_id
        )[0]
        assert (payload["denial_cause"], actor) == (cause, principal)


async def test_revocation_between_ticket_and_bind_is_seen(commits):
    w = commits
    person = w.person("TenantMember")
    with connect(w, "brain_app") as data:
        token = issue(w, "brain_app", person.id, position(data), scope=w.a.scope)
        w.execute("UPDATE membership SET revoked_at = now() WHERE principal_id = %s", person.id)
        data.execute("SELECT brain_guard.bind_scope(%s)", (token,))
        refused(data, "SELECT count(*) FROM fact_slot", code="BR001")


async def test_finished_tickets_are_deleted(commits):
    """Condition 21."""
    w = commits
    for _ in range(3):
        with scoped(w, "brain_app", w.service.id, scope=w.a.scope):
            pass
    # A ticket goes once no transaction of the cluster is older, so another test may delay it.
    for _ in range(50):
        w.execute("UPDATE brain_guard.scope_ticket SET bind_deadline = now() - interval '1 minute'")
        with scoped(w, "brain_app", w.service.id, scope=w.a.scope):
            left = w.scalar("SELECT count(*) FROM brain_guard.scope_ticket")
        if left == 1:
            break
        time.sleep(0.2)
    assert left == 1
    unlogged = "SELECT relpersistence::text FROM pg_class WHERE oid = %s::regclass"
    for table in ("scope_ticket", "runtime_transaction_context"):
        assert w.scalar(unlogged, f"brain_guard.{table}") == "u"


# --- rows ---------------------------------------------------------------------------------


async def test_each_role_sees_only_the_bound_knowledge_base(commits, spec):
    """RLS-*: every readable table, for every data role, in both knowledge bases."""
    w = commits
    both = w.person("ServicePrincipal", kind=w.service.kind)
    with Session(w.sync_engine) as session, session.begin():
        fixtures.seed_grant(session, both.id, *w.b.scope, "ServicePrincipal")
    for scope in (w.a.scope, w.b.scope):
        await w.governance.grant(both.id, scope, OperatorAction("release_source_policy"))
    await w.accepted(await w.slot())
    for login_name in ("brain_worker_issuer", "brain_ontology_issuer"):
        bind(w.url, login_name, both.id)
    owned = {
        r[0]
        for r in w.rows(
            "SELECT table_name FROM information_schema.columns WHERE table_schema = 'public' "
            "AND column_name = 'knowledge_base_id'"
        )
    }
    seen = 0
    for role in DATA:
        tables = [t for t, g in spec.MATRIX.items() if "S" in g.get(role, "").split()]
        for owner, foreign in ((w.a, w.b), (w.b, w.a)):
            with scoped(w, role, both.id, scope=owner.scope) as data:
                for table in tables:
                    name = sql.Identifier(table)
                    count = sql.SQL("SELECT count(*) FROM {}").format(name)
                    visible = data.execute(count).fetchone()[0]  # type: ignore[index]
                    if table not in owned:
                        continue
                    expected = w.scalar(
                        f"SELECT count(*) FROM {table} WHERE knowledge_base_id = %s",
                        owner.knowledge_base_id,
                    )
                    assert visible == expected, (role, table)
                    where = sql.SQL(" WHERE knowledge_base_id = %s")
                    hidden = data.execute(count + where, (foreign.knowledge_base_id,)).fetchone()
                    assert hidden == (0,), (role, table)
                    seen += expected
    assert seen > 40  # the comparison is not between empty tables


async def test_a_row_for_another_knowledge_base_is_refused(commits):
    w = commits
    with scoped(w, "brain_app", w.service.id, scope=w.a.scope) as data:
        insert = (
            "INSERT INTO review_batch (id, tenant_id, knowledge_base_id, assembling_principal_id, "
            "assembled_at) VALUES (%s, %s, %s, %s, now())"
        )
        message = refused(data, insert, uuid4(), *w.b.scope, w.service.id, code=DENIED)
        assert "row-level security" in message
        message = refused(data, insert, uuid4(), *w.a.scope, w.reader_b.id, code=DENIED)
        assert "row-level security" in message  # an actor cannot be named
        data.execute(insert, (uuid4(), *w.a.scope, w.service.id))


async def test_no_role_reaches_a_control_table_or_a_forbidden_verb(commits, spec):
    w = commits
    everything = [*spec.MATRIX, *(f"brain_guard.{t}" for t in spec.CONTROL_MATRIX)]
    for role in spec.LOGINS:
        if role == spec.MIGRATOR:
            continue
        with connect(w, role) as connection:
            for table in everything:
                grant = spec.MATRIX.get(table, {}).get(role, "").split()
                name = sql.Identifier(*table.split("."))
                statements = [("D", "DELETE FROM {}"), ("T", "TRUNCATE {}")]
                if "S" not in grant:
                    statements.append(("S", "SELECT * FROM {}"))
                for _, statement in statements:
                    refused(connection, sql.SQL(statement).format(name).as_string(), code=DENIED)
            refused(connection, "CREATE TEMPORARY TABLE shadow (id int)", code=DENIED)
            refused(connection, "CREATE TABLE public.shadow (id int)", code=DENIED)
            refused(connection, "SET ROLE brain_owner", code=DENIED)
            refused(connection, "SET row_security = off; SELECT * FROM public.fact_slot")


async def test_a_lock_grant_locks_and_changes_nothing(commits, spec):
    """Condition 22: every table with L, on a real row where one exists."""
    w = commits
    await w.accepted(await w.slot())
    bind(w.url, "brain_worker_issuer", w.service.id)
    tried = 0
    for table, roles in spec.MATRIX.items():
        for role, grant in roles.items():
            if "L" not in grant.split():
                continue
            assert w.scalar(
                "SELECT count(*) FROM pg_trigger WHERE tgrelid = %s::regclass AND tgname = %s",
                table,
                f"trg_f0018_{table}_lock_only",
            )
            name = sql.Identifier(table)
            with scoped(w, role, w.service.id, scope=w.a.scope) as data:
                lock = sql.SQL("SELECT id FROM {} FOR UPDATE").format(name)
                rows = data.execute(lock).fetchall()
                if rows:
                    change = sql.SQL("UPDATE {} SET id = %s WHERE id = %s").format(name)
                    refused(data, change.as_string(), uuid4(), rows[0][0])
                    tried += 1
    assert tried >= 5


# --- what a compromised process still cannot do -------------------------------------------


async def test_worker_inserts_are_a_positive_list(commits):
    """Conditions 12 and 14."""
    w = commits
    bind(w.url, "brain_worker_issuer", w.service.id)
    run, assertion = uuid4(), uuid4()
    columns = {
        "id": None, "origin": "MACHINE_EXTRACTION", "version": 1, "subject_type": "Policy",
        "slot_type": "limit", "value": "{}", "interpretation_basis": "EXPLICIT", "run_id": run,
        "original_assertion_id": None, "semantic_contract_version": 1,
        "tenant_id": w.a.tenant_id, "knowledge_base_id": w.a.knowledge_base_id,
    }  # fmt: skip
    task = {
        "id": None, "type": "EXTRACTION_CORRECTION", "status": "open", "assertion_id": assertion,
        "assertion_version": 1, "review_batch_id": None, "evidence": "{}",
        "tenant_id": w.a.tenant_id, "knowledge_base_id": w.a.knowledge_base_id,
    }  # fmt: skip

    def insert(data, table: str, row: dict, **changes):  # type: ignore[no-untyped-def]
        values = row | {"id": uuid4()} | changes
        statement = (
            f"INSERT INTO {table} ({', '.join(values)}) VALUES ({', '.join(['%s'] * len(values))})"
        )
        return statement, tuple(values.values())

    with scoped(w, "brain_worker", w.service.id, scope=w.a.scope) as data:
        data.execute(
            "INSERT INTO semantic_interpretation_run (id, artifact_id, profile_id, "
            "profile_version, status, counters, run_configuration, created_at, tenant_id, "
            "knowledge_base_id) VALUES (%s, %s, 'p', '1', 'complete', '{}', '{}', now(), %s, %s)",
            (run, w.a.artifact_id, *w.a.scope),
        )
        data.execute(*insert(data, "assertion", columns, id=assertion))
        data.execute(*insert(data, "review_item", task))
        for table, row, changes in (
            ("assertion", columns, {"origin": "HUMAN_REVIEW"}),
            ("assertion", columns, {"version": 2}),
            ("assertion", columns, {"run_id": None}),
            ("assertion", columns, {"original_assertion_id": assertion}),
            ("review_item", task, {"type": "COMMIT_REFERRAL"}),
            ("review_item", task, {"status": "resolved"}),
            ("review_item", task, {"review_batch_id": uuid4()}),
        ):
            statement, values = insert(data, table, row, **changes)
            message = refused(data, statement, *values)
            assert "row-level security" in message, (table, changes, message)
        job = {
            "id": None, "artifact_id": w.a.artifact_id, "request_key": "k", "state": "queued",
            "payload": json.dumps({"actor_id": str(w.service.id)}), "attempt": 0,
            "max_attempts": 3, "generation": 0, "available_at": 0, "leased_until": 0,
            "tenant_id": w.a.tenant_id, "knowledge_base_id": w.a.knowledge_base_id,
        }  # fmt: skip
        data.execute(*insert(data, "document_job", job))
        other = json.dumps({"actor_id": str(w.reader_b.id)})
        statement, values = insert(data, "document_job", job, payload=other, request_key="k2")
        assert "row-level security" in refused(data, statement, *values)
        refused(data, "UPDATE document_job SET payload = '{}'", code=DENIED)


async def test_a_capability_for_one_target_writes_no_other(commits):
    """Condition 10, for each operator action with a target."""
    w = commits
    slot, other_slot = await w.slot(), await w.slot()
    source, other = await w.source(), await w.source()
    document, other_document = await w.document(source), await w.document(other)
    operator = w.person()
    for action, right, wrong in (
        ("attest_source", document, other_document),
        ("bind_commit_context", slot, other_slot),
        ("withdraw_source", document, other_document),
        ("record_deletion", document, other_document),
    ):
        await w.governance.grant(operator.id, w.a.scope, OperatorAction(action), target_id=right)
        with scoped(w, "brain_operator", operator.id, scope=w.a.scope) as data:
            lock = "SELECT * FROM brain_guard.lock_capability(%s, %s, now())"
            allowed = "SELECT brain_guard.target_allows(%s)"
            assert data.execute(lock, (action, wrong)).fetchall() == []
            assert data.execute("SELECT brain_guard.current_action()").fetchone() == (None,)
            assert len(data.execute(lock, (action, right)).fetchall()) == 1
            assert data.execute(allowed, (right,)).fetchone() == (True,)
            assert data.execute(allowed, (wrong,)).fetchone() == (False,)
            assert data.execute(lock, ("execute_canonical_commit", None)).fetchall() == []
    # Direct inserts: the tombstone is the record with the most dangerous target.
    with scoped(w, "brain_operator", operator.id, scope=w.a.scope) as data:
        data.execute(
            "SELECT * FROM brain_guard.lock_capability('record_deletion', %s, now())", (document,)
        )
        names = [
            r[0]
            for r in w.rows(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' "
                "AND table_name = 'source_tombstone' AND is_nullable = 'NO'"
            )
        ]
        known = {
            "id": uuid4(), "tenant_id": w.a.tenant_id, "knowledge_base_id": w.a.knowledge_base_id,
            "lifecycle_record_id": uuid4(), "target_kind": "document_version",
            "target_id": other_document, "recorded_at": "2026-12-28T00:00:00Z",
        }  # fmt: skip
        row = {n: known[n] for n in names if n in known}
        assert set(names) <= set(known), names
        message = refused(
            data,
            f"INSERT INTO source_tombstone ({', '.join(row)}) "
            f"VALUES ({', '.join(['%s'] * len(row))})",
            *row.values(),
        )
        assert "row-level security" in message


async def test_every_operator_action_inserts_for_its_own_target_only(commits, spec):
    """Condition 10, by direct insert. The policy is checked before any constraint, so a
    bare row for the right target gets past it and fails on what it leaves out."""
    w = commits
    (slot, other_slot), sources = (await w.slot(), await w.slot()), []
    for _ in range(2):
        source = await w.source()
        sources.append((await w.document(source), await w.attest(source)))
    (document, attestation), (other_document, other_attestation) = sources
    for predicate in ("test:first@v1", "test:second@v1"):
        await w.governance.activate(w.a.scope, predicate)
    (policy, release), (other_policy, other_release) = w.rows(
        "SELECT policy_id, id FROM source_authority_release ORDER BY predicate_key"
    )

    def withdrawal(target):  # type: ignore[no-untyped-def]
        return {"event_type": "SOURCE_WITHDRAWN", "document_version_id": target}

    def revocation(target):  # type: ignore[no-untyped-def]
        return {"event_type": "ACCESS_REVOKED", "event": json.dumps({"grant_id": str(target)})}

    def column(name):  # type: ignore[no-untyped-def]
        return lambda target: {name: target}

    grant, other_grant = uuid4(), uuid4()
    operator = w.person()
    for action, target, right, wrong, table, row in (
        ("release_source_policy", policy, policy, other_policy,
         "source_authority_release", column("policy_id")),
        ("activate_source_policy", policy, release, other_release,
         "source_authority_selection", column("release_id")),
        ("attest_source", document, document, other_document,
         "source_attestation", column("document_version_id")),
        ("revoke_attestation", attestation, attestation, other_attestation,
         "source_attestation_event", column("attestation_id")),
        ("bind_commit_context", slot, slot, other_slot, "commit_context", column("slot_id")),
        ("withdraw_source", document, document, other_document,
         "lifecycle_record", withdrawal),
        ("revoke_access", grant, grant, other_grant, "lifecycle_record", revocation),
        ("record_deletion", document, document, other_document,
         "source_tombstone", column("target_id")),
    ):  # fmt: skip
        await w.governance.grant(operator.id, w.a.scope, OperatorAction(action), target_id=target)
        for named, passes in ((wrong, False), (right, True)):
            with scoped(w, "brain_operator", operator.id, scope=w.a.scope) as data:
                data.execute(
                    "SELECT * FROM brain_guard.lock_capability(%s, %s, now())", (action, target)
                )
                values = {
                    "tenant_id": w.a.tenant_id,
                    "knowledge_base_id": w.a.knowledge_base_id,
                    **row(named),
                    **(
                        {spec.ACTOR_COLUMNS[table]: operator.id}
                        if table in spec.ACTOR_COLUMNS
                        else {}
                    ),
                }
                message = refused(
                    data,
                    f"INSERT INTO {table} ({', '.join(values)}) "
                    f"VALUES ({', '.join(['%s'] * len(values))})",
                    *values.values(),
                )
                assert ("row-level security" not in message) is passes, (action, named, message)


async def test_an_audit_row_carries_the_bound_scope_and_the_real_time(commits):
    """SEC-F18-02."""
    w = commits
    write = (
        "SELECT brain_guard.append_decision(%s, {at}, 'content_artifact', %s, 'read', true, "
        "'allowed', 'hash', 0, 't', NULL, 'succeeded', %s)"
    )
    event = uuid4()
    with scoped(w, "brain_app", w.service.id, scope=w.a.scope) as data:
        refused(data, write.format(at="NULL"), uuid4(), uuid4(), "{}", code="BR003")
        other = json.dumps([{"scope": {"knowledge_base_id": str(w.b.knowledge_base_id)}}])
        for payload in (other, "1", '"text"', "null"):
            refused(data, write.format(at="now()"), uuid4(), uuid4(), payload, code="BR003")
        data.execute(write.format(at="now()"), (event, uuid4(), '{"note": 1}'))
        # SEC-F18-12: a late record is kept and shows when the database wrote it.
        late = uuid4()
        claimed = '{"database_time": "2020-01-01"}'
        data.execute(write.format(at="'2020-01-01Z'::timestamptz"), (late, uuid4(), claimed))
        data.commit()
    stamped = "SELECT (payload->>'database_time')::timestamptz > now() - interval '1 minute' "
    assert w.scalar(stamped + "FROM audit_event WHERE id = %s", late) is True
    assert w.scalar("SELECT payload FROM audit_event WHERE id = %s", event) == {
        "note": 1,
        "scope": {
            "tenant_id": str(w.a.tenant_id),
            "knowledge_base_id": str(w.a.knowledge_base_id),
        },
    }


async def test_the_app_writes_facts_only_with_the_commit_capability(commits):
    w = commits
    slot = await w.slot()
    await w.accepted(slot)
    committer = w.person("ServicePrincipal", "TenantMember", kind=w.service.kind)
    with scoped(w, "brain_app", committer.id, scope=w.a.scope) as data:
        copy = (
            "INSERT INTO canonical_commit SELECT (jsonb_populate_record(c, "
            "jsonb_build_object('id', gen_random_uuid()))).* FROM canonical_commit c LIMIT 1"
        )
        assert "row-level security" in refused(data, copy)
        refused(data, "UPDATE canonical_fact_version SET recorded = recorded")
        other = "SELECT * FROM brain_guard.lock_capability('record_deletion', NULL, now())"
        assert data.execute(other).fetchall() == []
        found = data.execute(
            "SELECT * FROM brain_guard.lock_capability('execute_canonical_commit', %s, now())",
            (slot,),
        ).fetchall()
        assert found == []


async def test_functions_take_no_foreign_principal_scope_or_job(commits):
    """Conditions 9 and 23."""
    w = commits
    bind(w.url, "brain_worker_issuer", w.service.id)
    async with w.client(w.service_b) as client:
        assert (await client.get(f"/content/{w.b.artifact_id}")).status_code in (200, 404, 409, 503)
    decided = w.scalar(
        "SELECT id FROM audit_event WHERE event_type = 'authorization_decision' "
        "AND actor_principal_id = %s",
        w.service_b.id,
    )
    assert decided is not None
    register = (
        "SELECT brain_guard.register_resource_access(%s, %s, %s, ARRAY['internal'], "
        "ARRAY[]::text[], '[]', now())"
    )
    with scoped(w, "brain_app", w.service.id, scope=w.a.scope) as data:
        assert (
            data.execute("SELECT * FROM brain_guard.scoped_decision(%s)", (decided,)).fetchall()
            == []
        )
        refused(data, register, "content_artifact", w.a.artifact_id, "[]", code="23505")
        refused(data, register, "content_artifact", w.b.artifact_id, "[]", code="BR003")
        forged = json.dumps({"scope": {"knowledge_base_id": str(w.b.knowledge_base_id),
                                       "tenant_id": str(w.b.tenant_id)}})  # fmt: skip
        refused(
            data,
            "SELECT brain_guard.append_decision(%s, now(), 'content_artifact', %s, 'read', true, "
            "'allowed', 'hash', 0, 't', NULL, 'succeeded', %s)",
            uuid4(),
            w.b.artifact_id,
            forged,
            code="BR003",
        )
        refused(
            data,
            "SELECT brain_guard.append_event(%s, now(), 'operator_command', 'x', %s, 'x', true, "
            "'x', 'hash', 0, 't', NULL, 'succeeded', '{}')",
            uuid4(),
            uuid4(),
            code="BR003",
        )
    with scoped(w, "brain_worker", w.service.id, scope=w.a.scope) as data:
        close = "SELECT brain_guard.close_inaccessible_job(%s, %s, 1, %s)"
        refused(data, close, uuid4(), uuid4(), "conversion_failed", code="BR003")
        refused(data, close, uuid4(), uuid4(), "authorization_denied", code="BR003")


async def test_operator_command_rows_keep_the_event_with_its_commit(commits):
    """SD-12: the row of one command cannot cite the event of another commit."""
    w = commits
    evidence = w.evidence()
    await w.attest(evidence)
    await w.attest(w.evidence())
    first, second = w.rows("SELECT event_id, commit_id FROM operator_command LIMIT 2")
    assert first[1] != second[1]
    with psycopg.connect(w.url) as admin:
        admin.execute("SET session_replication_role = origin")
        with pytest.raises(
            (errors.ForeignKeyViolation, errors.CheckViolation, errors.RaiseException)
        ):
            admin.execute(
                "INSERT INTO operator_command SELECT (jsonb_populate_record(c, jsonb_build_object("
                "'id', gen_random_uuid(), 'idempotency_key', 'mixed-event', 'event_id', %s::text))"
                ").* FROM operator_command c WHERE commit_id = %s",
                (first[0], second[1]),
            )


async def test_owner_and_migrator_never_count_filtered_rows(commits, spec):
    """Condition 18."""
    w = commits
    await w.accepted(await w.slot())
    with connect(w, spec.MIGRATOR) as connection:
        connection.execute("SET row_security = off")
        assert connection.execute("SELECT count(*) FROM canonical_fact_version").fetchone() == (1,)
        connection.execute("SET ROLE brain_owner")
        # The owner is subject to FORCE row security: an error, not a zero.
        refused(connection, "SELECT count(*) FROM canonical_fact_version", code=DENIED)


# --- connections --------------------------------------------------------------------------


async def test_startup_refuses_every_wrong_login(commits):
    """Condition 19."""
    w = commits
    enable(w.url)
    good, issuer = login(w.url, "brain_app"), login(w.url, "brain_app_issuer")
    for data_url, issuer_url in (
        (issuer, good),
        (login(w.url, "brain_worker"), issuer),
        (login(w.url, "brain_migrator"), issuer),
        (w.url, issuer),
        (good, w.url),
        (good, login(w.url, "brain_operator_issuer")),
    ):
        with pytest.raises(RuntimeScopeError):
            AsyncRuntime("brain_app", data_url, issuer_url)
    with pytest.raises(RuntimeScopeError):
        WorkerRuntime(good, issuer)
    elsewhere = issuer.rsplit("/", 1)[0] + "/postgres"
    pools = AsyncRuntime("brain_app", good, elsewhere)
    try:
        with pytest.raises(Exception):  # noqa: B017 - refused by CONNECT or by the check
            await pools.verify()
    finally:
        await pools.dispose()


async def test_preflight_refuses_a_role_that_differs(commits, spec, monkeypatch):
    """The role change is rolled back with its transaction, so no other test sees it."""
    w = commits
    with w.sync_engine.connect() as bind_:
        monkeypatch.setattr(spec.op, "execute", lambda s: bind_.execute(text(s)))
        spec._create_roles(bind_)
        for change in (
            "ALTER ROLE brain_ontology CREATEDB",
            "ALTER ROLE brain_app SET search_path = 'evil'",
            "GRANT brain_owner TO brain_worker",
            "ALTER ROLE brain_app BYPASSRLS",
        ):
            with bind_.begin_nested() as savepoint:
                bind_.execute(text(change))
                with pytest.raises(spec.PreflightError, match="differ"):
                    spec._create_roles(bind_)
                savepoint.rollback()
        # SEC-F18-01: nobody else may hold an owner, guard or migrator role.
        held = text(_CHECKS["guard_memberships"])
        assert bind_.scalar(held) is True
        for role in ("brain_owner", "brain_scope_guard", "brain_bootstrap_guard", "brain_migrator"):
            with bind_.begin_nested() as savepoint:
                bind_.execute(text("CREATE ROLE brain_test_outsider NOLOGIN"))
                bind_.execute(text(f"GRANT {role} TO brain_test_outsider"))
                with pytest.raises(spec.PreflightError, match="unexpected role members"):
                    spec._create_roles(bind_)
                assert bind_.scalar(held) is False
                savepoint.rollback()
        bind_.rollback()


async def test_a_returned_connection_keeps_nothing(commits):
    """Condition 16: the next checkout of the same backend starts clean."""
    w = commits
    pools = w.runtime("brain_app")
    async with pools.session(ScopeRequest(w.service.id, scope=w.a.scope)) as session:
        pid = await session.scalar(text("SELECT pg_backend_pid()"))
        await session.execute(text("SET search_path = pg_temp"))
        await session.execute(text("SET lock_timeout = 0"))
        await session.execute(text("SELECT pg_advisory_lock(4711)"))
        await session.execute(text("DECLARE held CURSOR WITH HOLD FOR SELECT 1"))
        await session.execute(text("PREPARE kept AS SELECT 1"))
        await session.commit()
    async with pools.session(ScopeRequest(w.service.id, scope=w.a.scope)) as session:
        assert await session.scalar(text("SELECT pg_backend_pid()")) == pid
        path = await session.scalar(text("SHOW search_path"))
        assert [p.strip() for p in str(path).split(",")] == ["pg_catalog", "public", "pg_temp"]
        assert await session.scalar(text("SHOW lock_timeout")) == "10s"
        for view in (
            "pg_cursors WHERE name = 'held'",
            "pg_prepared_statements WHERE name = 'kept'",
        ):
            assert await session.scalar(text(f"SELECT count(*) FROM {view}")) == 0
        held = (
            "SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid()"
        )
        assert await session.scalar(text(held)) == 0


async def test_a_rolled_back_request_gets_the_same_scope_again(commits):
    w = commits
    async with w.unit_of_work() as session:
        with pytest.raises(Exception, match="brain_scope_missing"):
            await session.execute(text("SELECT count(*) FROM fact_slot"))
        await session.rollback()
    pools = w.runtime("brain_app")
    async with pools.session(ScopeRequest(w.service.id, scope=w.a.scope)) as session:
        for _ in range(2):
            found = await session.scalar(text("SELECT brain_guard.current_knowledge_base()"))
            assert found == w.a.knowledge_base_id
            await session.rollback()


async def test_no_secret_is_written_down(commits):
    """Condition 24."""
    source = (
        MIGRATION.read_text() + MIGRATION.with_name("0022_f0018_guard_functions.sql").read_text()
    )
    assert not re.search(r"\bPASSWORD\s+'", source, re.I)
    w = commits
    with scoped(w, "brain_app", w.service.id, scope=w.a.scope) as data:
        at = position(data)
        token = issue(w, "brain_operator", w.service.id, at, scope=w.a.scope)
        message = refused(data, "SELECT brain_guard.bind_scope(%s)", token, code="BR002")
        assert token.hex() not in message
    assert not w.scalar(
        "SELECT count(*) FROM brain_guard.scope_ticket WHERE token_sha256 = %s", token
    )


# --- the outbox process ---------------------------------------------------------------------


async def test_the_projector_runs_as_the_worker_and_serves_each_tenant(commits):
    """Conditions 20 and 26."""
    w = commits
    worker = w.person("ServicePrincipal", kind=w.service.kind)
    with Session(w.sync_engine) as session, session.begin():
        fixtures.seed_grant(session, worker.id, *w.b.scope, "ServicePrincipal")
    bind(w.url, "brain_worker_issuer", worker.id)
    pools = w.runtime("brain_worker")
    assert await deliver_next(pools, worker.id) is None
    for owner in (w.a, w.b):
        for _ in range(2):
            document = w.scalar(
                "SELECT document_version_id FROM content_artifact WHERE id = %s",
                w.artifact(owner),
            )
            await w.governance.attest(owner.scope, document)
    scopes = [await pools.dispatch(worker.id, "canonical-identifiers", "1", 1) for _ in range(2)]
    assert set(scopes) == {w.a.scope, w.b.scope}  # fairness: neither waits for the other
    runs = [await deliver_next(pools, worker.id) for _ in range(2)]
    assert [r.delivered for r in runs if r] == [2, 2]
    assert await deliver_next(pools, worker.id) is None
    assert w.scalar("SELECT count(*) FROM projection_receipt") == 4
    w.execute("UPDATE membership SET revoked_at = now() WHERE principal_id = %s", worker.id)
    await w.governance.attest(
        w.a.scope,
        w.scalar("SELECT document_version_id FROM content_artifact WHERE id = %s", w.artifact(w.a)),
    )
    assert await deliver_next(pools, worker.id) is None


# (trigger function, table it reads, role that writes the triggering table) -> why it is safe.
TRIGGER_READS = {
    ("brain_f0012_selection_guard", "review_decision", "brain_ontology"): "a variable's name",
    ("brain_f0018_deletion_targets", "source_tombstone", "brain_app"): "deletions only; O writes",
    ("f0004_guard_content_artifact", "content_artifact_state_event", "brain_app"): "app only locks",
    ("brain_assertion_v2_integrity", "assertion_document_reference", "brain_worker"): "v2 only",
}


async def test_no_trigger_reads_what_its_writer_may_not_read(commits):
    """A trigger with the caller's rights that reads a forbidden table breaks that write."""
    found = commits.rows(
        "SELECT DISTINCT p.proname, r.relname, role.name FROM pg_trigger t "
        "JOIN pg_proc p ON p.oid = t.tgfoid AND NOT p.prosecdef "
        "CROSS JOIN unnest(%s::text[]) role(name) "
        "JOIN pg_class r ON r.relnamespace = 'public'::regnamespace AND r.relkind = 'r' "
        "WHERE NOT t.tgisinternal "
        "AND (has_table_privilege(role.name, t.tgrelid, 'INSERT') "
        "  OR has_any_column_privilege(role.name, t.tgrelid, 'UPDATE')) "
        "AND NOT has_table_privilege(role.name, r.oid, 'SELECT') "
        "AND p.prosrc ~* ('\\m(from|join|into)\\s+(public\\.)?' || r.relname || '\\M')",
        ["brain_app", "brain_worker", "brain_operator", "brain_ontology"],
    )
    assert {tuple(row) for row in found} == set(TRIGGER_READS)
