# Gate Decisions — F0018 plan run 2026-12-28-75fa138e

**NEBULA_PRODUCT_ROOT:** `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
**Action / phase / scope:** plan / B / base-run-only

## Gate Decisions

| Gate | Decision | Decider | Date | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1–G3 | NOT APPLICABLE | - | 2026-12-28 | PHASE=B. Phase A approval of run 2026-12-27-ac7e0cbd still covers the unchanged requirements | No | - |
| G4 | PASS | Architect | 2026-12-28 | KG source updated and compiled; drift check passed | No | - |
| G5 | PASS | Operator / Architect | 2026-12-28 | All exit checks passed before the explicit operator token approve-phase-b | No | Attestation, final refresh and publication are recorded in gate-state.json; the manifest is authoritative |

## Finding repairs

| Finding | Severity | Repair | Where |
|---|---|---|---|
| CR-001 | High | New immutable contract `canonical-commit-request-v2`; version 1 unchanged; the operation selects the version; exact migration list | commit-design Request contract version; contract-inventory `request_v2_migration`; assembly plan R19 |
| CR-002 | Medium | Uncertain commit settled by a deliberate resend of the identical request with the same key; attempt identity resolved before staleness checks; dropped-response proof added | commit-design Durability; commit-api-design 503; assembly plan R20, step 3, S0005 proofs |

## Decisions approved by the operator

1. **New version, not an edit:** the changed commit request is version 2. Version 1 stays published and never changes.
2. **The endpoint selects the version:** the existing POST uses version 2 only, with no version marker in the body and no fallback.
3. **Existing callers keep their request format,** but after cutover a request without `basis` goes to review instead of being accepted (already approved behavior, now stated for callers).
4. **Uncertain commits:** the caller resends the same request with the same key; nothing resends automatically. Keys used before cutover have no record, so operators settle uncertain commits before cutover.

## Outside this run

F0014 (`1fd85ee`) updated two existing digests in `scripts/contracts/sources.yaml` in place, one after adding a field to `ontology-release-manifest-v1`. Whether that met the F0011 rule is not assessed here.

## Approval tokens

- **Phase B / G5:** exact operator response **`approve-phase-b`**, received after the exit checks passed and after the four decisions above were presented. Recorded at 2026-12-28T23:19:48.016176+00:00; actor: operator; attesting role: architect. It does not accept ADR-0086, sign off Security, or replace the follow-up plan-review.
