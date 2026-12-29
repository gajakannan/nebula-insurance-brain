#!/usr/bin/env python3
"""Give the F0018 login roles of a LOCAL database their passwords.

Migration 0022 creates the roles without a password, so nobody can use them yet. This
script is for the Compose and end-to-end databases only. It refuses any other host; a
deployed database gets its passwords from the secret store (see the runtime-roles runbook).

- `BRAIN_MIGRATION_ADMIN_URL`: a superuser of the local cluster.
- `BRAIN_LOCAL_LOGIN_PASSWORD`: one password for every local login.

It also takes CONNECT on the other databases of the cluster away from PUBLIC, so that no
Brain login can reach the identity provider's data (SD-16). Repeating it changes nothing.
"""

from __future__ import annotations

import os

import psycopg
from psycopg import conninfo, sql

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres"}
DATA = ("brain_app", "brain_worker", "brain_operator", "brain_ontology")
LOGINS = (*DATA, *(f"{role}_issuer" for role in DATA), "brain_provisioner", "brain_migrator")


def main() -> None:
    admin = os.environ.get("BRAIN_MIGRATION_ADMIN_URL", "").replace("+psycopg", "")
    password = os.environ.get("BRAIN_LOCAL_LOGIN_PASSWORD")
    if not admin or not password:
        raise SystemExit("BRAIN_MIGRATION_ADMIN_URL and BRAIN_LOCAL_LOGIN_PASSWORD are required")
    host = conninfo.conninfo_to_dict(admin).get("host")
    if host not in LOCAL_HOSTS:
        raise SystemExit("this script is for a local database only")
    with psycopg.connect(admin) as connection:
        for role in LOGINS:
            # Hashed here, so the server never sees or logs the password itself.
            hashed = connection.pgconn.encrypt_password(
                password.encode(), role.encode(), b"scram-sha-256"
            )
            connection.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier(role), sql.Literal(hashed.decode())
                )
            )
        others = connection.execute(
            "SELECT datname FROM pg_database WHERE datname <> current_database() "
            "AND datname <> 'template0'"
        ).fetchall()
        for (name,) in others:
            connection.execute(
                sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(sql.Identifier(name))
            )
    print(f"{len(LOGINS)} local logins enabled; {len(others)} other databases closed to PUBLIC")


if __name__ == "__main__":
    main()
