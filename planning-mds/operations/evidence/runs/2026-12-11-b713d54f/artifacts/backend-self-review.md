# Backend Developer self-review — F0013

Run: `2026-12-11-b713d54f`. Reviewer: Codex / Backend Developer. Date: 2026-12-12.
Canonical product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`.

Verdict: PASS for the assigned runtime/developer-unit slice; PostgreSQL/API/full-suite/coverage acceptance remains with the QE evidence.

## Delivered behavior

- Authoring accepts closed qualifier declarations on predicate-bearing properties, collects duplicate-name/reference errors deterministically, and rejects declarations on non-predicate terms. Compiler sorts present qualifiers, preserves omission for old terms and carries declarations into manifest predicate entries.
- Installed-release registry derives code membership from `code_value` terms of the selected recorded release within the authorized tenant/KB. It never falls back to the active release. An unknown or empty-class code rejects before slot creation with `QUALIFIER_CODE_UNKNOWN`. Static contracts retain unconstrained-code compatibility when no derived set is declared.
- `StoredSlot.qualifiers` reloads authoritative qualifier rows. `FactAnswerPolicy` compares a present money value's basis against that identity before any version write, preserving `BASIS_REQUIRED` precedence. Slots without a declared basis qualifier and legacy slots retain their prior behavior.
- Only qualified `gl:limit`, `gl:deductible` and `gl:retention` money policies reject negative amounts or excess minor-unit precision with existing `DECIMAL_INVALID`. Exact canonical string checks avoid decimal-context rounding. The offline SIX snapshot distinguishes integer scales from `null` (no declared scale bound); the existing currency alphabetic allowlist is unchanged. JSON resources are included in the domain package.
- Qualified-money projection entries add required basis/currency context, optional location and explicit per-slot money-value vertex metadata without changing global/foundation mapping context.
- New insurance-module terms cannot copy foundation preferred labels or definition content under a new ID. Errors name both terms; canonical `definition_digest(term)` identity semantics are unchanged.

No new migration, grant, route, screen, deployment activation or canonical node was authored by this lane. Architect owns the authored contracts/modules/release, and G7 binds the as-built surfaces.

## Verification

- Fresh runtime health: `artifacts/backend-resume-runtime.txt`; DevOps image/import/PostgreSQL proof: `artifacts/devops-resume-engine-postgres.txt`.
- Focused F0013 developer cases: 27 passed in 0.48s (`artifacts/test-results/backend-focused-unit.txt`).
- Domain, FactSlot and existing ontology unit regression suites plus F0013 qualifier authoring: 283 passed in 3.38s (`artifacts/test-results/backend-unit-regressions.txt`, matching JUnit XML). This run includes the focused cases; counts are not additive.
- Scoped Ruff format: four files formatted, ten unchanged; scoped Ruff check applied two safe import fixes and left zero errors (`artifacts/test-results/backend-format.txt`, `backend-lint.txt`).

All stack-specific verification ran in `brain-f0013-engine:2026-12-11-b713d54f` with the canonical product bind and verified runtime. No host-test fallback was used.

## Remaining integration ownership

QE owns PostgreSQL commit/no-write/audit/concurrency/rollback/API proofs, full engine and changed-line coverage. Architect owns final release recompilation, unchanged foundation checks, content/RDF examples, and source bindings. The new `brain_domain/data/iso4217-minor-units-2026-09-17.json` and domain package-data declaration need G7 binding coverage. No completion or operator approval is asserted here.
