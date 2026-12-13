# PR #85 CI Follow-up

Scope: narrow publication follow-up to approved F0013; no business rule, API schema, release artifact or database migration changes. Original gate/review history remains intact.

## CI Failures And Corrections

- Engine mypy: the qualifier name reused a previously typed local variable; it now has a distinct name. SQLAlchemy's variadic row expansion obscured PredicateRow's optional last argument; explicit named fields preserve the same seven selected values and the derived qualifier code map. Full mypy now passes for all 150 engine source files.
- Image pin check: the existing validator treated `FROM engine-validation` as an unpinned external image. It now distinguishes previously defined build-stage aliases while continuing to reject unpinned external bases and aliases from another Dockerfile. Three meaningful regressions cover those boundaries. All nine pin tests pass, and the complete product validation suite passes 115 cases.
- Framework validators: the shallow product checkout omitted the run's recorded 9cf9de4 Git baseline. The product checkout now uses fetch-depth 0. The preserved planning ancestry makes that baseline reachable; remote CI verifies the checkout correction on the next push.

## Local Verification

- Exact engine mypy command: PASS, 150 source files (`artifacts/pr-ci-typecheck.txt`).
- Exact engine lint and formatting: PASS, 299 formatted files (`artifacts/pr-ci-engine-style.txt`).
- Focused qualifier/module/PostgreSQL/pin proof: 71 passed (`artifacts/pr-ci-focused-tests.txt`).
- Full product validation selection: 115 passed (`artifacts/pr-ci-product-tests.txt`).
- Expanded ontology/PostgreSQL/pin coverage selection: 154 passed (`artifacts/pr-ci-affected-coverage.txt`).
- Current pin-module coverage: nine passed, measured under its actual import name (`artifacts/pr-ci-pin-coverage.txt`). The first combined coverage command's unmatched module name warning remains documented in raw evidence.
- Refreshed changed statements: authored 395/411 (96.11%); combined 770/786 (97.96%); no unmeasured source. Current maps replace the two changed files' old line measurements; unchanged files retain the prior executed maps. Raw/calculation artifacts are under artifacts/pr-ci-*coverage*.

## Graph And Traceability

Architect bound the existing pin checker and regression file to the existing local-dependency-stack capability. No canonical node or shared semantic is introduced. compile.py and symbol/decision regeneration pass, with 7,586 bound symbols and 39 decision markers. The latest canonical changed-path receipt is refreshed for the actual CI follow-up source delta; the original G7 receipt is retained separately.

The refreshed inventory covers 25 touched source paths. Planning recall is 0.882400; missed existing files: ["scripts/dev/check_pins.py", "scripts/validation/tests/test_check_pins.py"]. The original G7 1.0 recall described the pre-CI-fix snapshot; the two existing pin-validator files were discovered by CI after closeout and are now explicitly bound rather than misreported as planned.

Post-change coverage freshness, final feature-evidence and plain KG validation are recorded before the follow-up commit. Existing release and application behavior remain covered by the original full engine/conformance/frontend evidence plus the focused current checks above.
