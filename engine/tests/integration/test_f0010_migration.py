"""F0010 migration 0019 on PostgreSQL (S0006 AC1, ADR-0083 D6 / proof gate 4).

The CHECK guards the seven stored reasons; an unlisted existing row refuses the upgrade
without repair; the downgrade drops the CHECK and leaves every row, including retraction
rows, byte-identical."""

from __future__ import annotations

import hashlib

import psycopg
import pytest
from alembic import command
from brain_domain.facts import ChangeReason
from engine.tests.fixtures.temporal import harness as h
from engine.tests.integration.test_f0010_retraction import retraction, seeded

_clean_fact_tables = h._clean_fact_tables
database = h.database
world = h.world

SEVEN = {"superseded", "corrected", "retracted", "split", "expired", "invalidated", "merged"}


def digest(url: str) -> str:
    with psycopg.connect(url) as connection:
        rows = connection.execute(
            "SELECT row_to_json(t)::text FROM canonical_fact_change t ORDER BY id"
        ).fetchall()
    return hashlib.sha256("\n".join(r[0] for r in rows).encode()).hexdigest()


def constraint(url: str) -> str | None:
    with psycopg.connect(url) as connection:
        row = connection.execute(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conname = 'ck_canonical_fact_change_reason'"
        ).fetchone()
    return row[0] if row else None


def test_enum_agreement_three_ways() -> None:
    """ADR-0083 D1: domain enum, commit-request schema and the migration CHECK agree."""
    import importlib.util
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    wires = []
    for name in ("canonical-commit-request", "canonical-commit-request-v2"):
        schema = json.loads((root / f"planning-mds/schemas/{name}.schema.json").read_text())
        wires.append(set(schema["properties"]["change_reason"]["enum"]) - {None})
    wire = wires[0]
    assert wires[1] == wire
    spec = importlib.util.spec_from_file_location(
        "m0019", root / "engine/migrations/versions/0019_f0010_change_reason_check.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert {r.value for r in ChangeReason} == SEVEN == wire == set(module.REASONS)


async def test_check_round_trip_leaves_rows_intact(world):
    w = world
    slot, evidence, _ = await seeded(w)
    decision = w.seed_decision(evidence, "REJECT")
    await w.commit_at(slot, retraction(w, slot, decision), "2026-03-01T12:00:00Z")
    assert "superseded" in (constraint(w.url) or "")
    before = digest(w.url)
    command.downgrade(h.configuration(), "0018")
    assert constraint(w.url) is None and digest(w.url) == before
    command.upgrade(h.configuration(), "head")
    assert "retracted" in (constraint(w.url) or "") and digest(w.url) == before
    assert w.changes(slot)[-1][0] == "retracted"


async def test_unlisted_reason_refuses_the_upgrade_without_repair(world):
    w = world
    slot, *_ = await seeded(w)
    command.downgrade(h.configuration(), "0018")
    with psycopg.connect(w.url, autocommit=True) as connection:
        connection.execute("SET session_replication_role = replica")
        connection.execute("UPDATE canonical_fact_change SET reason = 'annulled'")
    before = digest(w.url)
    with pytest.raises(RuntimeError) as refused:
        command.upgrade(h.configuration(), "0019")
    assert "0019 upgrade refused: 1 canonical_fact_change rows" in str(refused.value)
    assert constraint(w.url) is None and digest(w.url) == before
