# Code Review Report — F0010-change-and-retraction-semantics run 2026-11-30-119eb5ab

- Reviewer: Claude (Sonnet 5.5) / Code Reviewer
- Date: 2026-11-30
- Base: `main` `7e8df17` (plan branch head `42fe8ae`); head: working tree of `feature/F0010-change-and-retraction-semantics`

## Summary

- Assessment: APPROVED WITH RECOMMENDATIONS
- Files reviewed: every changed or new file in [changed-files.txt](artifacts/diffs/changed-files.txt); `commit.py`, `change_policy.py`, `repositories.py` (decision resolution, closure), `routes/facts.py` and migration 0019 line by line.
- Issues found: 0 critical, 0 high, 2 medium (both closed in this run), 3 low.

## Findings

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| CR-M1 | Medium (closed) | ETERNAL reviewed `corrected`/`retracted` was proven only at service level. | Closed: `tests/integration/test_f0010_eternal.py` proves C15, C16, C17 and C22 through the real route on PostgreSQL (unbounded valid range kept, earlier recorded time still reads the original). |
| CR-M2 | Medium (closed) | Source-closure depth and cycle refusal had no HTTP test. | Closed: `test_source_closure_depth_and_cycle_refuse_non_disclosingly` (7 ancestors read; 10 ancestors and a cycle give the non-disclosing 404). |
| CR-L1 | Low | `_commit_retraction` receives `source_access` but does not use it (a retraction cites no source). | Recommendation; remove the parameter when F0018 wires orchestration. |
| CR-L2 | Low | `resolve_review_decision` loads all versions of the slot to derive linkage; fine at current volumes, unbounded in principle. | Recommendation. |
| CR-L3 | Low | `lifecycle.py` imports `brain_contracts` inside `validate_event` to avoid a package cycle (recorded at G0). | Recommendation: move the validator to a package above both when F0018 consumes it. |

## Positive checks

- The policy is pure and fixture-driven; the three D3a precedence stages are tested with the shared cases and PostgreSQL refusals that assert zero rows written.
- Refusals precede every write; the retraction is one unit of work (version, change, commit, outbox) and a rollback-injection test proves atomicity.
- The F0008 guard is amended only where ADR-0083 says; the four amended assertions are listed at G0.
- Migration 0019 never repairs rows and its downgrade never touches them.

## Verdict

APPROVED WITH RECOMMENDATIONS. No finding blocks closeout. CR-M1 and CR-M2 are closed; the three lows remain recommendations and need named PM acceptance in the signoff ledger.

## Deferred recommendations (non-blocking)

| ID | Severity | Owner | Follow-up | PM acceptance |
|---|---|---|---|---|
| CR-L1 | Low | Backend | Remove unused `source_access` from `_commit_retraction` when F0018 wires orchestration | Accepted by the operator, 2026-11-30 |
| CR-L2 | Low | Backend | Bound the slot-version scan in `resolve_review_decision` if slots grow large | Accepted by the operator, 2026-11-30 |
| CR-L3 | Low | Architect | Move `validate_event` above both packages when F0018 consumes it | Accepted by the operator, 2026-11-30 |

## Recommendations

- [low] CR-L1 remove unused `source_access` from `_commit_retraction` — owner: Backend; follow-up: remove when F0018 wires review-to-commit orchestration
- [low] CR-L2 bound the slot-version scan in `resolve_review_decision` — owner: Backend; follow-up: add a bound if slots grow large
- [low] CR-L3 move `validate_event` above `brain-domain` and `brain-contracts` when F0018 consumes it — owner: Architect; follow-up: relocate the validator in F0018
