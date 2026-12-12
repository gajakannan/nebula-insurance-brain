# Gate Decisions — F0013 plan 2026-12-11-f7db6927

Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (source: `NEBULA_PRODUCT_ROOT` environment). Action plan, PHASE=A+B, FEATURE_MODE=new, contract 2026-12-05, severity profile none.

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1 | PASS | Product Manager | 2026-12-12T00:10:00+00:00 | Four scope questions answered by the operator (D1–D4); seven stories/46 testable ACs; remaining items are PM assumptions A1–A10 or explicit Phase B technical decisions | No | Operator reviews A1–A10 at G3 |
| G2 | PASS | Product Manager | 2026-12-12T00:15:00+00:00 | STORY-INDEX regenerated (95 stories); story validation 7/7 with zero warnings; validate-trackers --skip-feature-evidence 0 errors, 0 warnings; dependency audit recorded in artifact-trace.md | No | Architect completes KG source bindings at G4 |

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## G1 operator clarification decisions (2026-12-12)

The operator answered four questions in the current conversation.

| ID | Question | Decision | Recommended? |
|---|---|---|---|
| D1 | Delivery depth | Author insurance-core and GL modules pinned to foundation@1, compile/commit the release, install via the F0012 path, register GL predicates (money with basis), prove FactSlot commits on PostgreSQL and the Cedar Bridge/EX-GL-001 GL cases on production IRIs. No HTTP route or UI | Yes |
| D2 | Insurance-core breadth | All master blueprint §23 classes declared as vocabulary; FactSlot predicates only for the GL slice | No (operator chose the broader option over the GL-slice set) |
| D3 | Triggers and limit bases | `Occurrence` and `ClaimsMade`, and all ten §24 limit bases including PerPerson/PerAccident | No (operator chose all ten over the CGL subset) |
| D4 | Expected GL forms | Schedule-driven: declarations, the trigger-matched coverage form (CG 00 01 / CG 00 02) and every scheduled form or endorsement; named-consumer constraint executed by F0014 | Yes |

## Requirements reconciliation

1. **§23 role-like classes vs ADR-0070 (D2).** §23 lists Insured, Broker, Carrier, MGA and Underwriter as classes; ADR-0070 and F0012 model them as role assignments. PM assumption A2 declares them as subclasses of `foundation.role`, never party subclasses (S0001 AC4). Account is reused from foundation, not redeclared (S0001 AC3). The operator confirms or amends at G3.
2. **§23 classes outside the GL slice (D2).** A3 limits Quote, Binder, Renewal, Claim, Loss, Premium, Rate, Exposure, Risk and UnderwritingDecision to declarations without predicates, constraints or projections (S0001 AC6), preserving the v0.1 scope guard.
3. **Non-GL limit bases (D3).** PerPerson and PerAccident are typical of auto. A4 keeps all ten as valid values with no admission restriction by coverage; a mismatch is F0065's consumer-level `NOT_APPLICABLE` (S0003 AC6). No business rule is invented.
4. **§82 `min_cardinality` example.** Declared as an `assessment-preconditions` constraint for F0065 only; no `canonical-admission` constraint exists for an absent limit (S0005 AC1). Consistent with ADR-0039, EX-ONT-002 and the F0065 contract.
5. **Claims-made retroactive date.** §107.2 reserves explicit claims-made types; A5 declares a retroactive date and defers extended reporting periods.
6. **Cedar Bridge ownership.** F0012 PRD A4 moved EX-PC-016/018/019/020 to F0013; S0002 and S0007 prove them with EX-PC-002/003/004/005/008 and EX-ONT-002/005.
7. **FEATURE_MODE.** The operator prompt selected `new`. Only README.md existed; its dated amendments are preserved and the stories table is now filled.
8. ADR-0039, ADR-0045, ADR-0070 and ADR-0081 remain Proposed.

## Dependency audit

See artifact-trace.md: F0012 and F0007 (direct) and F0002/F0008/F0011 (kernel carry-ins) evidence pointers read; downstream consumer integration evidence is audit pending. No repo-wide feature-evidence validation.

## Pending checkpoint (superseded by the approval below)

G3 required the operator's explicit approval of the PRD, personas, seven stories/46 ACs, G1 decisions D1–D4 and PM assumptions A1–A10. Suggested token: `approve-phase-a`.

## G3 explicit Phase A approval

- Stage: G3
- Checkpoint: approve-phase-a
- Approval token: `approve phase a` (operator's exact reply; accepted as the `approve-phase-a` token)
- Actor: user (operator)
- Recorded at: 2026-12-12T00:14:53+00:00
- Scope: F0013 Phase A requirements — PRD, personas, seven stories / 46 ACs, G1 decisions D1–D4 and PM assumptions A1–A10 as written (A2: §23 role-like classes are `foundation.role` subclasses; A4: all ten limit bases valid, no coverage restriction). Run 2026-12-11-f7db6927.
- Decision: APPROVED. Phase A approval-status edits (PRD, STATUS, README, BLUEPRINT §3.3) were made before attestation. Architecture proceeds in this A+B run; the manifest stays draft until G5 publication.

## Journal binding correction (2026-12-12)

G1 and G2 were run without `--feature F0013`, so the gate journal (`gate-state.json`) bound `project_context.scope.target` to `""`. The first G3 resume then invoked `approve-plan.py --feature None` (exit 1, in `commands.log`), and a retry with `--feature F0013` was refused with `project_context_changed`. With the operator's explicit choice ("Correct journal binding"), the single field `project_context.scope.target` was changed from `""` to `"F0013"`; no other journal field, attestation or hash changed. G1 and G2 have no operations, so nothing ran under the empty scope. G3 was then rerun with `--feature F0013` and passed. All later gates pass `--feature F0013`.

## Architecture gates and reconciliation

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G3 | PASS | Operator / Product Manager | 2026-12-12T00:16:15+00:00 | Operator reply `approve phase a` recorded and attested (`approve-phase-a`); approve-plan Phase A operation passed in the A+B run | No | Manifest stays draft until G5 |
| G4 | PASS | Architect | 2026-12-12T00:50:00+00:00 | kg-source shards (F0013 feature shard with seven story mappings, adr:0084, capability:insurance-gl-ontology-release) compiled; validate --check-drift passed on the first attempt through run-gate.py | No | Ordered G5 exit validation and explicit Phase B review |

## Phase B reconciliation

1. **Qualified money (ADR-0084 D3).** As built, a money value's basis is a free code and release-backed contracts carry no qualifiers. GL limits therefore use one SINGLE `gl:limit@v1` (and deductible/retention) qualified by `basis` (required) and `location` (optional), with two new resolution reasons. No DDL: qualifiers live in `ontology_term.normalized`.
2. **PRD/story amendments (not silent).** R1 S0003 AC2 (`hasLimit` has no inverse; `hasForm`'s inverse is the derived one); R2 S0006 edge case (foundation@1 is a locked member reused by digest); R3 S0007 AC3 (name kinds are `name_kind` code values; product names are code-value labels). AC count unchanged at 46. Each amended story line cites its R number. The operator confirms with Phase B approval.
3. **Plan-time trial compile.** Shipped compiler, scratch output outside `ontology/releases/`: pass; `--check` byte-identical; 89 new terms, 40 predicates, 13 constraints, release `ontrel:sha256-3dcc8b3a…4eb6` (not committed; changes when qualifiers are added). Log: `artifacts/test-results/phase-b-trial-compile.json`. First attempt failed only on non-`xsd:*` datatype ranges; fixed by using `xsd:string` for structured carriers (ADR-0084 D5).
4. **Existing assembly plan.** None existed; nothing overwritten. FEATURE_MODE=new is consistent.
5. **Authorization.** No new role, resource type or grant; ADR-0081 D5 governs install/review/activation.

## G5 pre-approval exit validation — PASS

The gate journal records these operations in order, each exit 0 (`commands.log`): validate-stories, generate-story-index, validate-trackers (skip-feature-evidence), kg-write-coverage, kg-check-drift-exit, kg-check-reproducible, validate-templates.

## Pending checkpoint (superseded by the approval below)

G5 required the operator's explicit approval of the Phase B architecture: ADR-0084 (Proposed), the six-step assembly plan, the two module designs, the qualifier extension and two new resolution reasons, the KG bindings and the story amendments R1–R3. Suggested token: `approve-phase-b`. After the response: record the exact token here, make approval-status edits, attest `approve-phase-b` as architect, and rerun G5 with `--feature F0013`.

## G5 explicit Phase B architecture approval

- Stage: G5
- Checkpoint: approve-phase-b
- Approval token: `approve-phase-b`
- Actor: user (operator)
- Recorded at: 2026-12-12T00:27:00+00:00
- Decision: APPROVED for the Phase B architecture of F0013, run 2026-12-11-f7db6927.
- Scope: ADR-0084 (Proposed) including the qualifier extension and the `BASIS_QUALIFIER_MISMATCH`/`QUALIFIER_CODE_UNKNOWN` reasons; six-step assembly plan; insurance-core and general-liability module designs; KG bindings; story amendments R1–R3; all 46 approved ACs. Approval-status edits (PRD, STATUS, README, assembly plan, GETTING-STARTED, ADR-0084, BLUEPRINT §3.3/§4.21, F0013 shard, adr:0084 node) were made before attestation.

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G5 | PASS | Operator / Architect | 2026-12-12T00:27:00+00:00 | Exact token approve-phase-b recorded and attested; post-approval KG refresh and approve-plan publication run through run-gate.py | No | Independent plan-review before the feature action |
