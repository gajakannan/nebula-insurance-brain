# F0010 G2 — Self-review

- Reviewers: Claude (Sonnet 5.5) as Backend Developer, Quality Engineer and DevOps
- Date: 2026-11-30
- Run: `2026-11-30-119eb5ab`
- Verdict: PASS

Result: PASS

## Scope Review

F0010-S0001 to S0006 only: pure change policy, reviewed retraction and correction binding, ETERNAL reviewed replacement, lifecycle vocabulary, attestation source closure, internal change-history reader, migration 0019, three F0011 contract adoptions. No route, role, grant, table, UI or model call was added. `CommitProposalIn` and the HTTP envelope are unchanged.

## Backend
Steps 1–5 of the assembly plan are built. Defects found and fixed while building: the legacy-slot retraction check had to precede the decision stage; a retraction cites no source so the source check is skipped; reviewer authority needs the review route's audit event, not only a decision row.

## Frontend
Not in scope: no UI. Only generated contract assets under `experience/src/generated/contracts/v1` changed (F0011 toolchain output).

## Quality Engineer
The 22 shared policy fixtures, a PostgreSQL refusal matrix (nothing written on refusal), EX-CHG-002/003, four-coordinate reads, replay, rollback injection, an 8-writer race, source closure (mutation-checked: disabling it leaks the date), history authorization and migration round trips pass.

## Implementation Risks
- None open: ETERNAL reviewed change (PostgreSQL, `test_f0010_eternal.py`) and closure depth/cycle (HTTP) were added after the first G3 and re-verified.
- Story x Role matrix updated in STATUS.md.

## Acceptance Criteria Review

All 42 ACs of S0001–S0006 map to tests in [test-plan.md](test-plan.md). Two gaps found at first review (ETERNAL on PostgreSQL; closure depth/cycle over HTTP) were closed in this run (CR-M1, CR-M2).

## Validation Evidence

[f0010-suites.txt](artifacts/test-results/f0010-suites.txt), [full-engine-summary.txt](artifacts/test-results/full-engine-summary.txt), [engine-coverage.json](artifacts/coverage/engine-coverage.json), [commands.log](commands.log), [security scans](artifacts/security/).

## Story × Role matrix

See `STATUS.md`.
