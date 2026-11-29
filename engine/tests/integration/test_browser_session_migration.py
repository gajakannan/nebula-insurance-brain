"""F0021 migration 0018: expand-only, CHECK-enforced limits, round trip with no data loss."""

from __future__ import annotations

import psycopg
import pytest
from alembic import command
from engine.tests.fixtures.assertions.harness import _clean_fact_tables, configuration, database

__all__ = ["_clean_fact_tables", "database"]

NEW = {"browser_login_attempt", "browser_session", "session_event", "credential_rejection_window"}


def tables(url: str) -> set[str]:
    with psycopg.connect(url) as c:
        return {
            r[0] for r in c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
        }


def has_display_name(url: str, table: str) -> bool:
    with psycopg.connect(url) as c:
        return bool(
            c.execute(
                "SELECT 1 FROM information_schema.columns WHERE table_name=%s AND column_name='display_name'",
                (table,),
            ).fetchone()
        )


def test_round_trip_adds_and_removes_only_the_new_objects(database) -> None:  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "0017")
    before = tables(database)
    assert not NEW & before
    command.upgrade(configuration(), "0018")
    assert tables(database) >= NEW
    assert has_display_name(database, "tenant") and has_display_name(database, "knowledge_base")
    command.downgrade(configuration(), "0017")
    assert tables(database) == before
    assert not has_display_name(database, "tenant") and not has_display_name(
        database, "knowledge_base"
    )
    command.upgrade(configuration(), "head")


def _principal(c: psycopg.Connection) -> str:
    c.execute(
        "INSERT INTO principal (id, kind, issuer, subject, status) VALUES (gen_random_uuid(),'user','i','s','ACTIVE')"
    )
    return str(c.execute("SELECT id FROM principal").fetchone()[0])


SESSION = """
INSERT INTO browser_session (id, cookie_digest, principal_id, issuer, subject, created_at, last_activity_at,
  idle_expires_at, absolute_expires_at, csrf_digest, token_ciphertext, key_id, csrf_ciphertext {extra_cols})
VALUES (gen_random_uuid(), %(d)s, %(p)s, 'i', 's', %(c)s::timestamptz, %(c)s::timestamptz,
  %(c)s::timestamptz + %(idle)s::interval, %(c)s::timestamptz + %(abs)s::interval, %(d)s, %(tok)s, 'k1', %(tok)s {extra_vals})
"""


@pytest.mark.parametrize(
    ("idle", "absolute", "tok", "ok"),
    [
        ("30 minutes", "8 hours", b"x", True),
        (
            "29 minutes",
            "8 hours",
            b"x",
            False,
        ),  # idle must be exactly 30 min (or the absolute limit)
        ("30 minutes", "9 hours", b"x", False),  # absolute must be exactly 8 h
        ("9 hours", "8 hours", b"x", False),  # idle past absolute
        ("30 minutes", "8 hours", None, False),  # a live session always holds tokens
    ],
)
def test_lifetime_and_token_checks(database, idle, absolute, tok, ok) -> None:  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "head")
    with psycopg.connect(database) as c:
        principal = _principal(c)
        params = {
            "d": b"0" * 32,
            "p": principal,
            "c": "2026-11-28T12:00:00+00",
            "idle": idle,
            "abs": absolute,
            "tok": tok,
        }
        statement = SESSION.format(extra_cols="", extra_vals="")
        if ok:
            c.execute(statement, params)
        else:
            with pytest.raises(psycopg.errors.CheckViolation):
                c.execute(statement, params)


def test_display_name_bounds(database) -> None:  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "head")
    with psycopg.connect(database) as c:
        c.execute(
            "INSERT INTO tenant (id, created_at, created_by, display_name) VALUES (gen_random_uuid(), now(), gen_random_uuid(), 'Acme')"
        )
        with pytest.raises(psycopg.errors.CheckViolation):
            c.execute(
                "INSERT INTO tenant (id, created_at, created_by, display_name) VALUES (gen_random_uuid(), now(), gen_random_uuid(), '')"
            )
