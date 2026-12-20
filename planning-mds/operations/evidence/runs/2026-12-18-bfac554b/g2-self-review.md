# G2 Self-Review — F0014 Document Profile model

- Run: `2026-12-18-bfac554b`
- Reviewers: Claude / Backend Developer, AI Engineer, Frontend Developer, Quality Engineer, DevOps; Architect confirmation of the Step 0 plan
- Date: 2026-12-19
- Result: PASS WITH RECOMMENDATIONS

## Scope Review

The delivered change matches the assembly plan Build Order steps 1–7 with G0 reconciliation R11–R16. No scope was added beyond the plan.

Corrections made during the build:
- `scripts/ops/verify_content.py` now reads only revision-stable run columns. This is a compatibility fix the new column required.
- The neuron `filelock` floor was raised under SEC-01.
- The neuron dev group gained `alembic` for migrated-database proofs.

As-built reasoning to carry into G7 (CR-F14-04): five additional profile reason codes make S0001 AC2's five reasons distinct.

Scope booleans, reconciled against `changed_paths`:
- `runtime_bearing`: true.
- `deployment_config_changed`: true (migration 0020, CI workflow, uv locks).
- `frontend_in_scope`: true (`experience/src/generated/contracts/v1`).
- `security_sensitive_scope`: true (new authorization paths; Security Reviewer required in STATUS).

## Acceptance Criteria Review

All 57 ACs are met with observed proof (`test-plan.md`, `test-execution-report.md`):
- S0001: validation and digests.
- S0002: vocabulary-only modules.
- S0003: release, compile refusals, install/activation/rollback eligibility.
- S0004: declaration, correction, recompute, idempotency, concurrency.
- S0005: selection outcomes and module sets, INTERPRET binding, lease verification, content-only retention with zero model calls.
- S0006: all completeness states and refusals, the lock and the deferred trigger.
- S0007: reads, uniform 404 including the empty member set, 401/405, contracts.
- S0008: the case command, CI recompile, examples, suites, coverage.

Role self-checks:
- **Backend:** endpoints per contract; migration applies base→head and refuses an unsafe downgrade; patterns followed (append-only, tenant/KB ownership, ProblemDetails, decision-linked audit).
- **AI Engineer:** job modes validated; lease verification terminal; content-only never creates a client; legacy payloads unchanged in byte shape.
- **Frontend:** contract snapshots regenerated and AJV-conformant; no UI.
- **QE:** proofs and coverage complete.
- **DevOps:** see `deployability-check.md`.

## Implementation Risks

- **Shared worker path (high KG risk band).** Regressions were proved by the full neuron and engine suites, the legacy-payload tests and the worker reason tests. The independent-reviewer condition is carried to G4 (code-review-report.md).
- **`enqueue_extraction` retains an explicit-profile path for harnesses** (CR-F14-01, deferred to F0015).
- **Activation of `insurance-documents@1` changes a KB's active release.** The impact report lists seven added profiles; GL predicates are unchanged (the release is a superset).

## Validation Evidence

- Engine full suite: 2525 passed; 3 docker-calling tests are runtime-blocked in container and pass on the host (13 passed).
- Neuron full suite: 302 passed, 36 skipped (opt-in live proofs).
- S0008 case receipt: pass.
- Contracts: conformance 604 cases, 0 mismatches.
- Scripts suites: pass. Lint and types: pass.
- Changed-line coverage: 92.8%.
- Security scans: four classes recorded (see `security-review-report.md`).
- Every attempt is logged in `commands.log`; every artifact is under `artifacts/`.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [medium] CR-F14-01 fence or retire the explicit-profile enqueue_extraction path — owner: AI Engineer; follow-up: F0015 when templates are bound; non-blocking
- [low] QE-F14-01 CLI-level cases for the package commands in worker_cli main — owner: Quality Engineer; follow-up: next F0014-touching change or F0026; non-blocking
- [low] DEV-F14-01 add Docling system libraries to the committed neuron-validation stage — owner: DevOps; follow-up: next conversion-touching feature; non-blocking
