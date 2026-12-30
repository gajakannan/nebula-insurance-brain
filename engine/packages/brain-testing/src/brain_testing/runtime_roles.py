"""Real runtime logins for tests (F0018-S0009).

Migration 0022 creates the logins without a password. On a test cluster this module gives
each one a synthetic password, so a test connects as the role itself; `SET ROLE` from an
administrator proves nothing. Database privileges are not copied from a template, so a
cloned database gets them again.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
from brain_domain.principal import Principal
from brain_persistence.runtime_scope import SCHEMA_REVISION, AsyncRuntime, WorkerRuntime
from psycopg import conninfo, sql
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

DATA = ("brain_app", "brain_worker", "brain_operator", "brain_ontology")
LOGINS = (*DATA, *(f"{role}_issuer" for role in DATA), "brain_provisioner", "brain_migrator")
PASSWORD = "synthetic-test-login"
_ready: set[str] = set()


def _plain(url: str) -> str:
    return url.replace("+asyncpg", "").replace("+psycopg", "")


def isolated(url: str) -> bool:
    """Whether the database is at the revision the runtime needs."""
    with psycopg.connect(_plain(url)) as connection:
        ledger = connection.execute("SELECT to_regclass('alembic_version') IS NOT NULL").fetchone()
        if ledger != (True,):
            return False
        row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
        return row == (SCHEMA_REVISION,)


def login(url: str, role: str) -> str:
    """`url` as `role`, for psycopg."""
    parsed = make_url(_plain(url)).set(username=role, password=PASSWORD)
    return parsed.render_as_string(hide_password=False)


def _accepts(url: str) -> bool:
    try:
        psycopg.connect(login(url, LOGINS[-1])).close()
    except psycopg.OperationalError:
        return False
    return True


def enable(url: str) -> None:
    """Passwords on the cluster and database privileges on this clone. `url` is an
    administrator's."""
    url = _plain(url)
    if url in _ready:
        return
    with psycopg.connect(url, autocommit=True) as admin:
        name = str(conninfo.conninfo_to_dict(url)["dbname"])
        database = sql.Identifier(name)
        admin.execute(
            sql.SQL("REVOKE CONNECT, TEMPORARY ON DATABASE {} FROM PUBLIC").format(database)
        )
        admin.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                database, sql.SQL(", ").join(map(sql.Identifier, LOGINS))
            )
        )
        if not _accepts(url):
            # One session at a time: concurrent ALTER ROLE statements fail on each other.
            with psycopg.connect(url.rsplit("/", 1)[0] + "/postgres") as cluster:
                cluster.execute("SELECT pg_advisory_xact_lock(180022)")
                for role in LOGINS:
                    cluster.execute(
                        sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                            sql.Identifier(role), sql.Literal(PASSWORD)
                        )
                    )
    _ready.add(url)


def bind(url: str, login_name: str, principal_id: UUID) -> None:
    """Let `login_name` issue scopes for `principal_id`, as offline provisioning does."""
    enable(url)
    with psycopg.connect(login(url, "brain_provisioner").replace("+psycopg", "")) as connection:
        try:
            connection.execute(
                "SELECT brain_guard.bind_issuer_principal(%s, %s, 'synthetic-operator', "
                "'SYNTHETIC-APPROVAL')",
                (login_name, principal_id),
            )
        except psycopg.DatabaseError as exc:
            if "issuer_already_bound" not in str(exc):
                raise


@contextmanager
def migrated_database(admin_url: str, alembic_ini: Path) -> Iterator[str]:
    """A new database at the current migration head, dropped afterwards. Yields the
    administrator's plain URL."""
    from alembic import command
    from alembic.config import Config

    admin = _plain(admin_url)
    name = f"brain_test_{uuid4().hex[:12]}"
    url = f"{admin.rsplit('/', 1)[0]}/{name}"
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    previous = os.environ.get("BRAIN_MIGRATION_DATABASE_URL")
    os.environ["BRAIN_MIGRATION_DATABASE_URL"] = url.replace("://", "+psycopg://", 1)
    try:
        with psycopg.connect(url, autocommit=True) as connection:
            connection.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
        configuration = Config(str(alembic_ini))
        configuration.set_main_option("script_location", str(alembic_ini.parent))
        command.upgrade(configuration, "head")
        yield url
    finally:
        os.environ.pop("BRAIN_MIGRATION_DATABASE_URL")
        if previous is not None:
            os.environ["BRAIN_MIGRATION_DATABASE_URL"] = previous
        with psycopg.connect(admin, autocommit=True) as connection:
            connection.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name))
            )


class SyntheticIdentity:
    """A worker identity whose token exchange already succeeded. The exchange itself is
    proved in `test_service_credentials.py`."""

    def __init__(self, principal: Principal) -> None:
        self.principal = principal

    def resolve(self, _issuer: Session) -> Principal:
        return self.principal

    def prove(self) -> None:
        return None


def runtime(url: str, role: str) -> AsyncRuntime:
    enable(url)
    return AsyncRuntime(role, login(url, role), login(url, f"{role}_issuer"))


def worker(url: str) -> WorkerRuntime:
    enable(url)
    return WorkerRuntime(login(url, "brain_worker"), login(url, "brain_worker_issuer"))
