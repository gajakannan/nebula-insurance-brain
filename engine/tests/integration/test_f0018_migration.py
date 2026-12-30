"""F0018 migrations 0021 and 0022 (S0010 AC5): additive, history-preserving, guarded."""

from __future__ import annotations

import hashlib

import psycopg
import pytest
from alembic import command
from brain_persistence.commit_models import TABLES
from brain_testing import runtime_roles
from engine.tests.fixtures.commits import harness as h
from engine.tests.fixtures.commits.harness import START
from engine.tests.fixtures.factslots.harness import configuration
from engine.tests.fixtures.temporal.harness import bound, money

migrated, governed_database, commits = h.migrated, h.governed_database, h.commits
_clean_fact_tables = h._clean_fact_tables
NEW = {t.name for t in TABLES}


def snapshot(url: str) -> dict[str, tuple[int, str]]:
    """Row count and digest of every table that existed before F0018."""
    with psycopg.connect(url) as connection:
        tables = [
            r[0]
            for r in connection.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
            )
            if r[0] not in NEW | {"alembic_version"}
        ]
        found = {}
        for table in tables:
            rows = sorted(
                r[0] for r in connection.execute(f"SELECT row_to_json(t)::text FROM {table} t")
            )
            found[table] = (len(rows), hashlib.sha256("\n".join(rows).encode()).hexdigest())
    return found


def tables(url: str) -> set[str]:
    with psycopg.connect(url) as connection:
        return {
            r[0]
            for r in connection.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
        }


async def test_s0010_ac5_upgrade_keeps_legacy_history_and_invents_nothing(commits):
    w = commits
    command.downgrade(configuration(), "0020")
    assert not tables(w.url) & NEW
    slot, evidence = await w.slot(), w.evidence()
    legacy = await w.post(slot, w.body(money("1"), start=bound(START), evidence=[evidence]))
    assert legacy.status_code == 201, legacy.text
    before = snapshot(w.url)
    command.upgrade(configuration(), "head")
    assert snapshot(w.url) == before
    assert set(w.count(*NEW).values()) == {0}  # no attestation, policy or capability is guessed
    assert (await w.read(slot)).json()["value"] == money("1")
    # The legacy fact keeps its value; new support for it needs explicit authority.
    body = w.body(money("2"), start=bound("2026-06-01T05:00:00Z"), evidence=[evidence])
    assert (await w.post(slot, {**body, "basis": None})).status_code == 404
    await w.governance.grant(w.service.id, w.a.scope)
    refused = await w.post(slot, {**body, "basis": None, "idempotency_key": "no-authority"})
    assert refused.status_code == 202, refused.text
    assert (await w.read(slot)).json()["value"] == money("1")
    assert w.scalar("SELECT count(*) FROM canonical_fact_version") == 1


@pytest.mark.parametrize("revision", ["0021", "0022"])
async def test_downgrade_is_refused_once_a_governance_row_exists(commits, revision):
    w = commits
    if revision == "0022":
        await w.accepted(await w.slot())
    else:
        command.downgrade(configuration(), revision)
        w.execute(
            "SELECT brain_capability_grant(%s, %s, %s, 'attest_source', NULL, "
            "now() + interval '1 hour', 'synthetic-operator', 'APPROVAL-1')",
            w.person("Reviewer").id,
            *w.a.scope,
        )
    before, governed = snapshot(w.url), w.count(*NEW)
    with pytest.raises(RuntimeError, match=f"{revision} downgrade refused"):
        command.downgrade(configuration(), "0020")
    assert snapshot(w.url) == before and w.count(*NEW) == governed
    with psycopg.connect(w.url) as connection:
        assert connection.execute("SELECT version_num FROM alembic_version").fetchone() == (
            revision,
        )


def test_offline_downgrade_is_refused(commits):
    with pytest.raises(RuntimeError, match="online"):
        command.downgrade(configuration(), "0021:0020", sql=True)


async def test_the_models_match_the_migration(commits):
    """Every mapped column exists with the same nullability, and no column is unmapped."""
    w = commits
    for table in TABLES:
        found = {
            name: nullable == "YES"
            for name, nullable in w.rows(
                "SELECT column_name, is_nullable FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = %s",
                table.name,
            )
        }
        assert found == {c.name: bool(c.nullable) for c in table.columns}, table.name


async def test_governance_functions_have_a_fixed_path(commits):
    w = commits
    rows = w.rows(
        "SELECT p.proname, p.proconfig FROM pg_proc p "
        "JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'public' "
        "AND (p.proname LIKE 'brain_f0018_%%' OR p.proname LIKE 'brain_capability_%%' "
        "OR p.proname IN ('brain_tombstoned', 'brain_tighten_slot')) AND %s",
        True,
    )
    assert len(rows) >= 10
    for name, config in rows:
        assert config and any(c.startswith("search_path=") for c in config), name


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("CREATE TABLE left_behind (id int)", "unclassified relations \\['left_behind'\\]"),
        ("GRANT SELECT ON fact_slot TO PUBLIC", "PUBLIC holds privileges on \\['fact_slot'\\]"),
    ],
)
async def test_0022_refuses_a_database_it_was_not_reviewed_for(commits, change, reason):
    w = commits
    command.downgrade(configuration(), "0021")
    w.execute(change)
    with pytest.raises(RuntimeError, match=reason):
        command.upgrade(configuration(), "head")
    assert w.scalar("SELECT version_num FROM alembic_version") == "0021"
    assert w.scalar("SELECT to_regnamespace('brain_guard')") is None


async def test_0022_goes_down_and_up_without_a_trace(commits):
    """Before first use only; afterwards the downgrade is refused (above)."""
    w = commits
    state = (
        "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity, c.relowner::regrole::text, "
        "ARRAY(SELECT x::text FROM "
        "unnest(coalesce(c.relacl, acldefault('r', c.relowner))) x ORDER BY 1), "
        "ARRAY(SELECT p.polname::text FROM pg_policy p WHERE p.polrelid = c.oid ORDER BY 1) "
        "FROM pg_class c WHERE c.relkind = 'r' "
        "AND c.relnamespace = 'public'::regnamespace ORDER BY 1"
    )
    before = w.rows(state)
    command.downgrade(configuration(), "0021")
    assert not any(row[1] or row[2] or row[5] for row in w.rows(state))
    assert w.scalar("SELECT to_regnamespace('brain_guard')") is None
    assert not runtime_roles.isolated(w.url)
    command.upgrade(configuration(), "head")
    assert w.rows(state) == before


async def test_later_migrations_need_no_superuser(commits, monkeypatch):
    """`brain_migrator` owns nothing itself, reads every row and acts for the owners."""
    w = commits
    await w.accepted(await w.slot())
    runtime_roles.enable(w.url)
    url = runtime_roles.login(w.url, "brain_migrator")
    monkeypatch.setenv("BRAIN_MIGRATION_DATABASE_URL", url.replace("://", "+psycopg://", 1))
    command.upgrade(configuration(), "head")
    with psycopg.connect(url) as migrator:
        migrator.execute("SET LOCAL row_security = off")
        assert migrator.execute("SELECT count(*) FROM canonical_fact_version").fetchone() == (1,)
        migrator.execute("ALTER TABLE fact_slot ADD COLUMN later int")
        migrator.execute("UPDATE brain_guard.audit_event_kind SET event_type = event_type")
        migrator.rollback()


def test_a_migration_has_no_default_database(commits, monkeypatch):
    config = configuration()
    monkeypatch.delenv("BRAIN_MIGRATION_DATABASE_URL")
    monkeypatch.setenv("BRAIN_DATABASE_URL", "postgresql+psycopg://brain_app:x@localhost/none")
    with pytest.raises(RuntimeError, match="BRAIN_MIGRATION_DATABASE_URL is required"):
        command.current(config)
