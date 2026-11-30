# Deployability Check — F0010 run 2026-11-30-119eb5ab

Reviewer: Claude (Sonnet 5.5) / DevOps. Date: 2026-11-30. Verdict: PASS.
Product root: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain.

Result: PASS

## Runtime / Deployment Config Changes

- **Migration 0019** adds one CHECK on `canonical_fact_change.reason`. Upgrade takes ACCESS EXCLUSIVE, scans, and refuses (count plus 10 ids, no repair) if any row holds another value; downgrade drops the CHECK only. Round trip leaves a row digest unchanged.
- **Contracts:** three resources added through the F0011 toolchain; generated Pydantic, schema snapshots and OpenAPI snapshot regenerated; `generate.py --check` passes.
- No new environment variable, secret, container or route. The reader is an exported factory.
- **Rollback:** drop the CHECK (downgrade) or redeploy the prior image; no data change to undo.
- **Operator note:** a database with a non-standard historic reason must be repaired before 0019 can run.
