# Gate Decisions — F0014 plan 2026-12-17-0595a5ba

Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (source: `NEBULA_PRODUCT_ROOT` environment). Action plan, PHASE=A+B, FEATURE_MODE=new, contract 2026-12-05, severity profile none. Every gate is run with `--feature F0014`.

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1 | PASS | Product Manager | 2026-12-18T01:38:00+00:00 | Six scope questions answered by the operator (D1–D4, D3a, D3b); eight stories / 52 testable ACs; remaining items are PM assumptions A1–A13 or explicit Phase B technical decisions | No | Operator reviews A1–A13 at G3 |
| G2 | PASS | Product Manager | 2026-12-18T01:40:49+00:00 | STORY-INDEX regenerated (103 stories); story validation 8/8 with zero warnings; validate-trackers --skip-feature-evidence 0 errors, 0 warnings; dependency audit recorded in artifact-trace.md (eight dependency manifests approved; downstream audit pending) | No | Architect completes kg-source bindings and compiles at G4 |

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## G1 operator clarification decisions (2026-12-17)

The operator answered six questions in the current conversation (four initial questions and two follow-ups on D3).

| ID | Question | Decision | Recommended? |
|---|---|---|---|
| D1 | Delivery depth | Runtime plus a read route: authored profiles digest-pinned into the composed ontology release's `profiles` slot; database records for profiles, classifications and package completeness; deterministic in-process selection before the direct-baseline pipeline; plus a read-only HTTP route returning a document's selected profile and a package's completeness. No UI | No (operator chose the read route in addition to the recommended runtime depth) |
| D2 | Classification authority | Declared at intake by the submitting principal; stored as a classification assertion (basis DECLARED, actor, recorded time); a later human correction supersedes it through F0009 lineage. No model or heuristic classifier | Yes |
| D3 | v0.1 profile set | GL policy-package profiles (declarations, coverage form, forms schedule, endorsement) on the TEMPLATE route, plus loss-run profiles | No (operator chose GL + loss runs over GL only) |
| D3a | Loss-run ontology modules | F0014 authors minimal loss-run modules as declared vocabulary only (no predicates, constraints or projections) on the F0012 authoring path and installs them in a composed release | Yes |
| D3b | Loss-run lines of business | Property, casualty and workers compensation: one loss-run base, a property extension, a casualty extension and a workers-comp conditional module (master blueprint §§7, 8, 83) | No (operator added the workers-comp conditional module) |
| D4 | Package completeness | A package is a submitter-declared set of document versions for one policy term. Expected = the profile's fixed components plus every form the forms schedule lists. Until schedule entries exist the schedule part is not processed and the package is UNDETERMINED, never COMPLETE. A missing component makes it INCOMPLETE and never creates a negative fact | Yes |

## Requirements reconciliation

1. **D1 read route vs scope guard.** The read route is display-hook scope (BLUEPRINT §4.11 admits review/display hooks). It is read-only and adds no write route or UI; F0022/F0023 own screens.
2. **D3 loss runs vs F0013 ownership.** Insurance-core declares `Claim` and `Loss` as vocabulary that "the claims module owns". D3a makes F0014 author vocabulary-only loss-run modules that specialize, never redeclare, those classes (S0002 AC4). No feature owns loss-run predicates; recorded as a deferred follow-up in STATUS.md.
3. **D3b workers comp.** Master blueprint §83 names the module but no WC vocabulary. A12 limits it to a workers-comp claim class plus sourced terms only; nothing is invented.
4. **D4 vs F0016.** F0016 produces forms-schedule entries. A9 reads them from admitted assertions and seeds them in proofs; A7 keeps a package `UNDETERMINED` until they exist.
5. **Selection specificity.** No source defines a "most specific profile wins" rule. A1 requires exactly one match and refuses overlap at release time, so no business rule is invented.
6. **Hand-typed profile pair.** The worker currently trusts `profile_id`/`profile_version` from the job payload. S0005 AC4 replaces it with the recorded selection; legacy runs stay readable (no backfill).
7. **FEATURE_MODE=new.** Only README.md existed; its dated amendments are preserved and the stories table is filled. Nothing was overwritten.
8. ADR-0039 and ADR-0045 remain Proposed.

## Dependency audit

See artifact-trace.md: F0004, F0012, F0013 (direct) and F0006/F0009/F0010/F0011/F0021 (kernel carry-ins) evidence manifests are `approved`; downstream consumers are audit pending. No repo-wide feature-evidence validation.

## Pending checkpoint (superseded by the approval below)

G3 required the operator's explicit approval of the PRD, personas, eight stories / 52 ACs, G1 decisions D1–D4 (with D3a, D3b) and PM assumptions A1–A13. Suggested token: `approve-phase-a`.

## G3 explicit Phase A approval

- Stage: G3
- Checkpoint: approve-phase-a
- Approval token: `approve-phase-a` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2026-12-18T01:50:31+00:00
- Scope: F0014 Phase A requirements — PRD, personas, eight stories / 52 ACs, G1 decisions D1–D4 (with D3a, D3b) and PM assumptions A1–A13 as written. Run 2026-12-17-0595a5ba.
- Decision: APPROVED. Phase A approval-status edits (PRD, STATUS, README, BLUEPRINT §3) were made before attestation. Architecture proceeds in this A+B run; the manifest stays draft until G5 publication.

## Architecture gates and reconciliation

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G3 | PASS | Operator / Product Manager | 2026-12-18T01:51:00+00:00 | Operator token `approve-phase-a` recorded and attested; approve-plan Phase A operation passed in the A+B run | No | Manifest stays draft until G5 |
| G4 | PASS | Architect | 2026-12-18T01:58:00+00:00 | kg-source shards (F0014 feature shard with eight story mappings; adr:0085; three capabilities; five entities) compiled; validate --check-drift passed on the first attempt through run-gate.py | No | Ordered G5 exit validation and explicit Phase B review |

## Phase B reconciliation

1. **Selection point (R1–R3).** As built, the trusted submitter (`brain_ingestion.submission.enqueue_document`) fixes profile identity into the job payload and request key, and the neuron worker loads the template at lease. ADR-0085 D4 selects at submission, verifies at lease and binds the run to the selection; `EXTRACTION_PROFILE_UNBOUND` covers profiles without a hand-written template until F0015. S0005 AC1, AC3 and AC4 amended (R1, R2, R3).
2. **Flag collision.** The submitter's `--classification` already means F0002 security labels; document classification uses `--document-kind`/`--line-of-business`.
3. **Pre-record keys.** Document-version rows are written at import, so classification is keyed by the minted artifact/version IDs (the `allow_before_record` pattern) and verified by the importer.
4. **Form identity (R4, R5).** Coverage forms and endorsements must declare a form identifier (S0004 AC2, R4); the trigger-matched coverage form states no edition, so edition is compared only when stated (S0006 AC6, R5).
5. **Read authorization (R6).** Reads reuse the per-artifact `content_artifact read` decision; a package needs every member readable (S0007 AC3, R6). Stricter than A13 and consistent with it.
6. **Release layout.** One active release per KB, so all profiles live in `insurance-documents@1` (predecessor `insurance-gl@1`). Plan-time trial compile of the five vocabulary modules with the shipped compiler: pass, `--check` byte-identical (`artifacts/test-results/phase-b-trial-compile.json`; profiles not in the trial because the compiler gains them in Step 1).
7. **Contracts.** API paths and three schemas are specified in the assembly plan and authored in the feature action through `scripts/contracts/generate.py` (as F0013), so no generated contract changes at plan.
8. **Existing assembly plan:** none existed; nothing overwritten. PRD vs architecture: no conflict; A1–A13 hold; AC count stays 52. ADR-0085 Proposed; ADR-0039/0045 remain Proposed.
9. Product plan-readiness check `validate_plan_readiness.py --plan-scope feature --target F0014`: pass, no findings.

## G5 pre-approval exit validation — PASS

The gate journal records these operations in order, each exit 0 (`commands.log`): validate-stories, generate-story-index, validate-trackers (skip-feature-evidence), kg-write-coverage, kg-check-drift-exit, kg-check-reproducible, validate-templates.

## Pending checkpoint (superseded by the approval below)

G5 required the operator's explicit approval of the Phase B architecture: ADR-0085 (Proposed), the seven-step assembly plan, migration 0020 design, the document-profile and vocabulary module designs, the read routes, the KG bindings and story amendments R1–R6. Suggested token: `approve-phase-b`. After the response: record the exact token here, make approval-status edits, attest `approve-phase-b` as architect, and rerun G5 with `--feature F0014`.

## G5 explicit Phase B approval

- Stage: G5
- Checkpoint: approve-phase-b
- Approval token: `approve-phase-b` (operator's exact reply)
- Actor: user (operator); attested by the Architect
- Recorded at: 2026-12-18T02:03:34+00:00
- Scope: F0014 Phase B architecture — ADR-0085 (Proposed), the seven-step assembly plan with migration 0020 design, document-profile and vocabulary module designs, read routes, KG bindings and story amendments R1–R6 as written. Run 2026-12-17-0595a5ba.
- Decision: APPROVED. Approval-status edits (PRD, STATUS, README, assembly plan, ADR-0085 plan-approval line, BLUEPRINT §§3/4.22, F0014 feature shard) were made before attestation; G5 is rerun so its post-approval operations recompile the KG, rewrite the coverage report and finish with the plain validate.py. ADR-0085 stays Proposed until its acceptance proofs are recorded. No implementation is authorized; plan-review precedes the feature action.
