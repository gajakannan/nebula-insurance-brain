# F0010 G1 — Runtime preflight

- Role: DevOps
- Reviewer: Claude (Sonnet 5.5) / DevOps
- Date: 2026-11-30
- Run: `2026-11-30-119eb5ab`
- Verdict: PASS

Result: PASS

The existing `brain-postgres` container (PostgreSQL 18, healthy) hosts the owned per-test databases through `BRAIN_MIGRATION_ADMIN_URL=postgresql://brain:brain@localhost:5432/postgres`; each test migrates to head. Baseline before any F0010 change: `test_bitemporal_commit.py`, `test_temporal_v1_commit.py` and `test_f0009_temporal_lineage.py` gave 59 passed. Without the variable the suites skip, so the variable is part of the runbook.

Known environmental failure outside F0010: `tests/security/*` (BFF and AuthX) fail with `credential_throttle_unavailable` because the shared development database sits at migration 0015. They fail identically on an unmodified tree (verified by stashing).
