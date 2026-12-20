# Feature Code Review Report — F0014 Document Profile model

- Run: `2026-12-18-bfac554b`
- Reviewer: Claude / Code Reviewer
- Date: 2026-12-19
- Scope: the uncommitted worktree on `feature/F0014-document-profile-model` against base `4a00a45` (`artifacts/diffs/changed-files.txt`)
- Result: APPROVED WITH RECOMMENDATIONS

## Summary

- Assessment: APPROVED WITH RECOMMENDATIONS
- Files reviewed: every changed Python source, migration, schema, contract registry entry, CI step and test in the diff
- Issues found: Critical 0, High 0, Medium 1, Low 4

**Reviewer independence (disclosed).** The same AI agent wrote and reviewed this change in one session. The plan review asked for a reviewer other than the author, plus the primary owner's acknowledgment, for the shared worker path (`capability:semantic-interpretation-run`, high KG risk band). This report does not satisfy that condition on its own; it is carried to the G4 operator decision.

## Vertical Slice Completeness

- [x] Backend complete: compiler/profiles, migration 0020, `brain_documents`, importer and publisher seams, two GET routes
- [x] Frontend complete: regenerated contract snapshots only (for example `experience/src/generated/contracts/v1/manifest.json`); no UI by scope
- [x] AI layer complete: submitter, job modes, lease verification, content-only branch (no model or prompt change)
- [x] Tests complete: unit, PostgreSQL integration, neuron end-to-end with real Docling, the S0008 case command
- [x] Can be deployed independently: additive migration; legacy payloads stay processable

## Findings

- Critical: none.
- High: none.
- Medium:
  - **CR-F14-01:** `enqueue_extraction` keeps the pre-F0014 explicit-profile submission path. It is used only by the parse-once regression harness and the F0005 benchmark; no CLI flag reaches it. The worker accepts its payloads as legacy jobs, with no selection to verify. This keeps two-template reinterpretation proofs runnable, but a future caller could reintroduce operator-chosen profiles. *Recommendation:* retire or fence it (for example, refuse outside a test marker) when F0015 binds templates. Owner: AI Engineer; deferred to F0015.
- Low:
  - **CR-F14-02:** `reads.profile_view` resolves `release_ref` and profile per row (N+1). That is fine at v0.1 sizes; batch it when F0022 reads histories at scale. Owner: Backend; F0022.
  - **CR-F14-03:** a forms schedule with a `COMPLETE` run but zero entries evaluates `UNDETERMINED (SCHEDULE_NOT_PROCESSED)`, not as an empty schedule. This is a conservative reading of S0006 AC4 / A7 (never `COMPLETE` without evidence). It needs PM acceptance as an interpretation, not a new rule. Owner: PM.
  - **CR-F14-04:** the profile validator uses five reason codes beyond the Phase B list (`PROFILE_FIELD_UNKNOWN`, `PROFILE_VERSION_INVALID`, `PROFILE_DOCUMENT_KIND_REQUIRED`, `PROFILE_ROUTE_REQUIRED`, `PROFILE_ROUTE_INVALID`, plus `PROFILE_COMPONENT_INVALID`) to meet S0001 AC2's "distinct named reason". Record them as as-built in the design at G7. Owner: Architect; G7.
  - **CR-F14-05:** the run-local Docling layer duplicates system libraries that belong in `neuron-validation` (see DEV-F14-01). Owner: DevOps.

## Pattern Compliance

- [x] Clean architecture respected. Pure rules (`profiles`, `completeness`, `selection.choose`, `authority`) carry no I/O. Services take the caller's session; routes authorize before building payloads.
- [x] SOLID / cohesion: one module per concern in `brain_documents`. The submitter composes them in one transaction (R12).
- [x] Append-only and tenant/KB structural ownership on every new table, with composite FKs; mutation is refused by triggers. Verified by `test_f0014_rows_are_append_only`.
- [x] ProblemDetails reuse: uniform 404/401/405/422 through the existing handlers.
- [x] Test coverage ≥80% for feature logic: changed-line coverage is in `coverage-report.md`.

Things checked specifically:
- Selection/job atomicity: the job and the selection row commit together on the caller's connection.
- Request-key idempotency (R16).
- Lease-time verification is terminal before any authorization, conversion or model call (R15).
- The content-only path decides only `ingest` (R13) and writes no outbox row (R12).
- The importer binding check covers job, scope, mode, pair and schema.
- The package lock precedes every recompute, and lock ordering against the importer has no cycle: corrections never lock jobs or leases, and the importer never writes classifications.
- The empty-member read fails closed before any decision.
- The migration downgrade refuses while rows exist.

## Acceptance Criteria

- [x] All feature ACs (57) mapped to observed proofs (`test-plan.md`, `test-execution-report.md`)
- [x] Edge cases handled: idempotent resubmission, concurrent corrections, duplicate members, cross-scope members, version conflict
- [x] Error scenarios covered: every named refusal has a test

## Recommendation

APPROVE. No critical or high finding. The medium and low items are non-blocking, each with an owner and a follow-up. The reviewer-independence condition is an operator decision at G4.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [medium] CR-F14-01 fence or retire the explicit-profile enqueue_extraction path — owner: AI Engineer; follow-up: F0015 when templates are bound; non-blocking
- [low] CR-F14-02 batch release and profile lookups in profile_view — owner: Backend Developer; follow-up: F0022 Document 360 reads; non-blocking
- [low] CR-F14-03 PM acceptance of the empty-schedule UNDETERMINED reading — owner: Product Manager; follow-up: accepted in pm-closeout.md at G8; non-blocking
- [low] CR-F14-04 record the added profile reason codes as built — owner: Architect; follow-up: G7 of this run; non-blocking
- [low] CR-F14-05 fold Docling system libraries into neuron-validation — owner: DevOps; follow-up: next conversion-touching feature; non-blocking
