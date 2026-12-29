# G4 Approval Request — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Presented by: Claude / Product Manager
- Date: 2026-12-29
- Result: APPROVED

## Presented

| Item | Value |
|---|---|
| Code Reviewer | APPROVED WITH RECOMMENDATIONS (critical 0, high 0, medium 0, low 1: report wording, since corrected) |
| Security | PASS WITH RECOMMENDATIONS (critical 0, high 0, medium 0, low 5, informational 3) |
| Vertical slice | Backend, worker, contract snapshots and tests complete; no screen; deployable through migrations 0021 and 0022 |
| Acceptance criteria | 70/70 with observed proof on the final code; S0007 with a synthetic rule only |
| Coverage | 95.8% changed executable lines |
| Allowed outcome | ACCEPTABLE, options approve / fix issues / reject (`artifacts/g4-allowed-outcome.json`) |

## To accept knowingly

1. The isolation design changed after the operator's `approve-phase-b` (SD-20 to SD-26, R43, R45, R46, R53, R57).
2. An assertion extracted from a document supports no fact until its field name is mapped to a predicate key (F0024). One with qualifiers supports none either.
3. No derived result is accepted until F0065 registers a rule; that rule needs its own Security review.
4. Findings stay as owned follow-ups: SEC-F18-03, -04, -06, -07, -08, and DEP-F18-01/02, OPS-F18-01/02, API-F18-01, QE-F18-01.
5. Many commands were logged after the fact in abbreviated form; `artifact-trace.md` says so.
6. Applying 0022 to a shared database is a separate decision, under the five conditions of the security review.

Correction after the decision: item 4 first said "low findings". DEP-F18-01 and OPS-F18-01 are rated medium in the DevOps report; the others are low. The allowed outcome is the same, because it depends on critical and high findings only.

## Operator decision (2026-12-29)

`approve`. The operator was asked to approve with items 1 to 5 above accepted, and was told that item 6 (applying 0022 to a shared database) is not part of this approval. No commit or push was requested or authorized.
