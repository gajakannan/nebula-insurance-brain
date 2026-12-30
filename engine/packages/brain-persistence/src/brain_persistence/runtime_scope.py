"""Runtime database scope (F0018, ADR-0086 D6/D7).

A process has two pools: its data role and that role's issuer. The issuer grants a scope
for exactly one data transaction; the data role redeems it. Row security then limits every
statement of that transaction to the one tenant and knowledge base.

The scope travels in the engine's execution options as a `ScopeHandle`, and the engine's
`begin` event redeems it. So one mechanism serves ORM sessions, raw connections, sync and
async code, and no statement of a scoped transaction can run before the scope is bound.
A transaction without a scope sees nothing: every policy raises `brain_scope_missing`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Final
from uuid import UUID

from brain_domain.authx import ResourceKey
from sqlalchemy import Connection, Engine, Uuid, bindparam, create_engine, event, text
from sqlalchemy.engine import URL, ExceptionContext, make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session

OPTION: Final = "brain_scope"
SCHEMA_REVISION: Final = "0022"
"""The migration head this code was written for; startup refuses any other."""

SEARCH_PATH: Final = "pg_catalog, public, pg_temp"
# (lock_timeout, idle_in_transaction_session_timeout, statement_timeout) of each login, as
# 0022 sets them. A role can change its own defaults, so they are also sent at connect.
_TIMEOUTS: Final[Mapping[str, tuple[str, str, str]]] = {
    "brain_app": ("10s", "60s", "60s"),
    "brain_worker": ("30s", "10min", "10min"),
    "brain_operator": ("30s", "60s", "60s"),
    "brain_ontology": ("30s", "5min", "5min"),
}
_ISSUER_TIMEOUTS: Final = ("10s", "60s", "30s")


class RuntimeScopeError(RuntimeError):
    """The runtime identity or schema is not the one this process requires."""


class ScopeRefused(PermissionError):
    """The worker may no longer open the knowledge base of this transaction."""


@dataclass(frozen=True, slots=True)
class ScopeRequest:
    """Who asks, and for which knowledge base: the stored owner of a protected resource, or
    a named scope. The issuer decides whether the principal may have it."""

    principal_id: UUID
    resource: ResourceKey | None = None
    scope: tuple[UUID, UUID] | None = None
    delegation_id: UUID | None = None
    package_id: UUID | None = None
    """A document package. It is no authorization resource: its members are."""


_POSITION = text(
    "SELECT pg_backend_pid() AS pid, pg_current_xact_id()::text AS xid, "
    "transaction_timestamp() AS started"
)
_ISSUE = text(
    "SELECT brain_guard.issue_scope(:principal, :delegation, :type, :resource, :tenant, :kb, "
    ":pid, CAST(CAST(:xid AS text) AS xid8), :started)"
).bindparams(
    *(bindparam(n, type_=Uuid) for n in ("principal", "delegation", "resource", "tenant", "kb"))
)
_BIND = text("SELECT brain_guard.bind_scope(:token)")


class ScopeHandle:
    """The scope of one session or of one worker step.

    `fixed` handles name their scope up front and may serve several connections. The other
    kind belongs to one request session: the authorization step names the scope with
    `open`, and a transaction that follows a rollback asks for the same scope again."""

    def __init__(
        self,
        issuer: Engine,
        request: ScopeRequest | None = None,
        proof: Callable[[], None] | None = None,
    ) -> None:
        self._issuer = issuer
        self._proof = proof
        self._fixed = request is not None
        self._request = request
        self._bound = False

    def on_begin(self, connection: Connection) -> None:
        self._bound = False
        if self._request is not None:
            self._bind(connection, self._request)

    def open(self, session: Session, request: ScopeRequest) -> None:
        """Bind before the first statement. One transaction has one scope, so a second call
        in a bound transaction changes nothing and later checks stay inside that scope."""
        if self._fixed or (self._bound and session.in_transaction()):
            return
        self._request = request
        connection = session.connection()  # begins, and so binds, when none is open
        if not self._bound:
            self._bind(connection, request)

    def _bind(self, connection: Connection, request: ScopeRequest) -> None:
        if self._proof is not None:
            self._proof()
        position = connection.execute(_POSITION).one()
        key, scope = request.resource, request.scope or (None, None)
        kind, resource_id = (key.type.value, key.id) if key else (None, None)
        if request.package_id is not None:
            kind, resource_id = "document_package", request.package_id
        with self._issuer.begin() as issuer:
            token = issuer.scalar(
                _ISSUE,
                {
                    "principal": request.principal_id,
                    "delegation": request.delegation_id,
                    "type": kind,
                    "resource": resource_id,
                    "tenant": scope[0],
                    "kb": scope[1],
                    "pid": position.pid,
                    "xid": position.xid,
                    "started": position.started,
                },
            )
        connection.execute(_BIND, {"token": token})
        self._bound = True


def sqlstate(exc: DBAPIError) -> str | None:
    original = getattr(exc, "orig", None)
    for source in (original, getattr(original, "__cause__", None)):
        for name in ("sqlstate", "pgcode"):
            code = getattr(source, name, None)
            if isinstance(code, str):
                return code
    return None


def scope_handle(session: Session) -> ScopeHandle | None:
    """The handle of a runtime session. None for an offline administrative or test session,
    which has direct table access or none at all."""
    return session.get_bind().get_execution_options().get(OPTION)


# --- engines ----------------------------------------------------------------------------


def _redeem(connection: Connection) -> None:
    handle: ScopeHandle | None = connection.get_execution_options().get(OPTION)
    if handle is not None:
        handle.on_begin(connection)


def _discard(dbapi_connection: Any, _record: Any, state: Any) -> None:
    """Return a connection to its connect-time state: cursors, settings, prepared
    statements, temporary objects and advisory locks. An error drops the connection."""
    if state.terminate_only:
        return
    dbapi_connection.rollback()
    dbapi_connection.autocommit = True
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("DISCARD ALL")
        cursor.close()
    finally:
        dbapi_connection.autocommit = False


def _refusal(context: ExceptionContext) -> None:
    """A worker job reads protected rows at many places. After the principal lost access,
    the policies raise at the first of them; the job must see a denial, not an outage."""
    if getattr(context.original_exception, "sqlstate", None) == "BR001":
        raise ScopeRefused("the knowledge base is not accessible") from None


def _settings(role: str) -> dict[str, str]:
    lock, idle, statement = _TIMEOUTS.get(role, _ISSUER_TIMEOUTS)
    return {
        "search_path": SEARCH_PATH,
        "lock_timeout": lock,
        "idle_in_transaction_session_timeout": idle,
        "statement_timeout": statement,
        "application_name": role,
    }


def _login(url: str | URL, role: str) -> URL:
    """The URL when it names `role`. There is no fallback to another login."""
    parsed = make_url(url)
    if not parsed.drivername.startswith("postgresql") or parsed.username != role:
        raise RuntimeScopeError(f"the {role} connection must log in as {role}")
    return parsed


def _prepare(engine: Engine) -> None:
    event.listen(engine, "begin", _redeem)
    event.listen(engine, "reset", _discard)


def runtime_engine(url: str | URL, role: str) -> Engine:
    """A sync pool of one runtime login. Statements are not prepared across checkouts."""
    settings = _settings(role)
    engine = create_engine(
        _login(url, role).set(drivername="postgresql+psycopg"),
        pool_pre_ping=True,
        pool_reset_on_return=None,
        connect_args={
            "prepare_threshold": None,
            "application_name": settings.pop("application_name"),
            "options": " ".join(
                f"-c {name}={value.replace(' ', '')}" for name, value in settings.items()
            ),
        },
    )
    _prepare(engine)
    return engine


def async_runtime_engine(url: str | URL, role: str) -> AsyncEngine:
    engine = create_async_engine(
        _login(url, role).set(drivername="postgresql+asyncpg"),
        pool_pre_ping=True,
        pool_reset_on_return=None,
        connect_args={
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
            "server_settings": _settings(role),
        },
    )
    _prepare(engine.sync_engine)
    return engine


# --- composition ------------------------------------------------------------------------


class AsyncRuntime:
    """The API, the operator CLI, the ontology CLI and the outbox projector."""

    def __init__(self, role: str, data_url: str | URL, issuer_url: str | URL) -> None:
        self.role = role
        self.data = async_runtime_engine(data_url, role)
        self.issuer = async_runtime_engine(issuer_url, f"{role}_issuer")
        self.identities = async_sessionmaker(self.issuer, expire_on_commit=False)
        """Sessions of the issuer: identity, browser sessions and rejected credentials."""

    def session(self, request: ScopeRequest | None = None) -> AsyncSession:
        """One unit of work. Without a request the authorization step names the scope."""
        handle = ScopeHandle(self.issuer.sync_engine, request)
        return AsyncSession(self.data.execution_options(**{OPTION: handle}), expire_on_commit=False)

    def sessions(self, request: ScopeRequest) -> async_sessionmaker[AsyncSession]:
        """A factory for code that opens its own short transactions in one scope."""
        handle = ScopeHandle(self.issuer.sync_engine, request)
        return async_sessionmaker(
            self.data.execution_options(**{OPTION: handle}), expire_on_commit=False
        )

    async def dispatch(
        self, principal_id: UUID, consumer: str, version: str | None, generation: int | None
    ) -> tuple[UUID, UUID] | None:
        async with self.issuer.begin() as connection:
            return await connection.run_sync(
                _next_scope, principal_id, consumer, version, generation
            )

    async def verify(self) -> None:
        async with self.data.connect() as data, self.issuer.connect() as issuer:
            await data.run_sync(verify_login, self.role)
            await issuer.run_sync(verify_login, f"{self.role}_issuer")
            if await data.scalar(_DATABASE) != await issuer.scalar(_DATABASE):
                raise RuntimeScopeError("the data and issuer connections name two databases")

    async def dispose(self) -> None:
        await self.data.dispose()
        await self.issuer.dispose()


class WorkerRuntime:
    """The document worker and its commands: synchronous, for one verified principal."""

    def __init__(self, data_url: str | URL, issuer_url: str | URL) -> None:
        self.data = runtime_engine(data_url, "brain_worker")
        self.issuer = runtime_engine(issuer_url, "brain_worker_issuer")
        event.listen(self.data, "handle_error", _refusal)

    def scoped(
        self,
        principal_id: UUID,
        scope: tuple[UUID, UUID],
        proof: Callable[[], None] | None = None,
    ) -> Engine:
        """The data engine for one knowledge base. Every transaction it begins, on any
        thread, is bound to that scope, or refused once the principal lost access. `proof`
        runs before each ticket and raises when the process lost its verified identity."""
        handle = ScopeHandle(self.issuer, ScopeRequest(principal_id, scope=scope), proof)
        return self.data.execution_options(**{OPTION: handle})

    def dispatch(self, principal_id: UUID, consumer: str) -> tuple[UUID, UUID] | None:
        """The next knowledge base with work for `consumer`, fairly chosen, or None."""
        with self.issuer.begin() as connection:
            return _next_scope(connection, principal_id, consumer, None, None)

    def verify(self) -> None:
        with self.data.connect() as data, self.issuer.connect() as issuer:
            verify_login(data, "brain_worker")
            verify_login(issuer, "brain_worker_issuer")
            if data.scalar(_DATABASE) != issuer.scalar(_DATABASE):
                raise RuntimeScopeError("the data and issuer connections name two databases")

    def dispose(self) -> None:
        self.data.dispose()
        self.issuer.dispose()


def _next_scope(
    connection: Connection,
    principal_id: UUID,
    consumer: str,
    version: str | None,
    generation: int | None,
) -> tuple[UUID, UUID] | None:
    row = connection.execute(
        text(
            "SELECT tenant_id, knowledge_base_id FROM brain_guard.next_dispatch_scope("
            ":principal, :consumer, :version, CAST(:generation AS integer))"
        ).bindparams(bindparam("principal", type_=Uuid)),
        {
            "principal": principal_id,
            "consumer": consumer,
            "version": version,
            "generation": generation,
        },
    ).one_or_none()
    return (row.tenant_id, row.knowledge_base_id) if row is not None else None


# --- startup ----------------------------------------------------------------------------

_DATABASE = text(
    "SELECT concat_ws('/', (SELECT system_identifier FROM pg_control_system()), current_database())"
)
_CHECKS: Final[Mapping[str, str]] = {
    "login": "SELECT session_user = :role AND current_user = :role",
    "role_flags": (
        "SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls "
        "OR rolinherit) FROM pg_roles WHERE rolname = :role"
    ),
    "role_memberships": (
        "SELECT NOT EXISTS (SELECT 1 FROM pg_auth_members m WHERE m.member = "
        "(SELECT oid FROM pg_roles WHERE rolname = :role))"
    ),
    "guard_memberships": (
        "SELECT NOT EXISTS (SELECT 1 FROM pg_auth_members m WHERE m.roleid IN (SELECT oid "
        "FROM pg_roles WHERE rolname IN ('brain_owner', 'brain_scope_guard', "
        "'brain_bootstrap_guard', 'brain_migrator')) AND NOT "
        "(pg_get_userbyid(m.member) = 'brain_migrator' "
        "AND pg_get_userbyid(m.roleid) <> 'brain_migrator'))"
    ),
    "role_settings": (
        "SELECT NOT EXISTS (SELECT 1 FROM pg_db_role_setting s, unnest(s.setconfig) c "
        "WHERE s.setrole = (SELECT oid FROM pg_roles WHERE rolname = :role) "
        "AND split_part(c, '=', 1) NOT IN ('lock_timeout', 'statement_timeout', "
        "'idle_in_transaction_session_timeout'))"
    ),
    "temporary_privilege": ("SELECT NOT has_database_privilege(current_database(), 'TEMPORARY')"),
    "schema_privilege": "SELECT NOT has_schema_privilege('public', 'CREATE')",
    "migration_head": f"SELECT version_num = '{SCHEMA_REVISION}' FROM public.alembic_version",
    "table_isolation": (
        "SELECT count(*) > 0 AND bool_and(c.relrowsecurity AND c.relforcerowsecurity "
        "AND pg_get_userbyid(c.relowner) = 'brain_owner') FROM pg_class c "
        "WHERE c.relnamespace = 'public'::regnamespace AND c.relkind = 'r' "
        "AND c.relname <> 'alembic_version' AND NOT EXISTS "
        "(SELECT 1 FROM pg_depend d WHERE d.objid = c.oid AND d.deptype = 'e')"
    ),
    "guard_owners": (
        "SELECT count(*) > 0 AND bool_and(p.prosecdef AND pg_get_userbyid(p.proowner) IN "
        "('brain_scope_guard', 'brain_bootstrap_guard')) FROM pg_proc p "
        "WHERE p.pronamespace = 'brain_guard'::regnamespace"
    ),
}


def verify_login(connection: Connection, role: str) -> None:
    """Refuse to run with a wrong login, an owner, an administrator, or a database whose
    isolation is missing. The error names the check only."""
    for check, statement in _CHECKS.items():
        parameters = {"role": role} if ":role" in statement else {}
        if connection.scalar(text(statement), parameters) is not True:
            raise RuntimeScopeError(f"{role}: startup check failed: {check}")


__all__ = [
    "AsyncRuntime",
    "RuntimeScopeError",
    "ScopeHandle",
    "ScopeRequest",
    "WorkerRuntime",
    "scope_handle",
    "verify_login",
]
