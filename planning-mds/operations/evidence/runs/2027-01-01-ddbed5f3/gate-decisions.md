# Gate Decisions — F0015 plan 2027-01-01-ddbed5f3

Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (source: `NEBULA_PRODUCT_ROOT` environment). Action plan, PHASE=A+B, FEATURE_MODE=new, contract 2026-12-05.

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1 | PASS | Product Manager | 2027-01-02T01:55:06+00:00 | Four scope questions answered by the operator (D1–D4); seven stories / 53 testable ACs; remaining items are PM assumptions A1–A15 or explicit Phase B technical questions | No | Operator reviews A1–A15 at G3 |
| G2 | PASS | Product Manager | 2027-01-02T01:55:35+00:00 | STORY-INDEX regenerated (120 stories); story validation 7/7 with zero errors and 8 keyword warnings that do not apply (see note); validate-trackers --skip-feature-evidence 0 errors, 0 warnings | No | Architect completes kg-source bindings at G4 |
| G3 | PASS | Operator / Product Manager | 2027-01-02T02:00:39+00:00 | Operator token `approve-phase-a` recorded below | No | Manifest stays draft until G5 |
| G4 | PASS | Architect | 2027-01-02T02:06:47+00:00 | kg-source shards (F0015 with seven story mappings, adr:0087, three capabilities, one entity) compiled; validate --check-drift passed on the first attempt | No | Ordered G5 validation and explicit Phase B review |
| G5 | PASS | Operator / Architect | 2027-01-02T02:30:22+00:00 | Seven exit validations passed; operator token `approve-phase-b` recorded below; post-approval operations follow attestation | No | Plan-review before the feature action |

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## G1 operator clarification decisions (2027-01-01)

| ID | Question | Decision | Recommended? |
|---|---|---|---|
| D1 | Where F0015 stops and F0016 starts | Compile and prove only: compiler, new release with bindings and mapping function, proven without saving assertions; the release is not activated in any knowledge base until F0016 can store its output | Yes |
| D2 | Reading a bare "$" and numeric dates | Each released GL profile declares USD and month/day/year, versioned and recorded with the result; an explicit other currency on the page wins | Yes |
| D3 | Documents over the 4,096-token context | Split every document type | No (the recommendation was to split forms schedules only and refuse the others) |
| D4 | Accuracy gate | Measure and report only; thresholds stay with F0026 | Yes |

## Requirements reconciliation

1. **D3 needs a conflict rule.** The operator was told splitting needs one. A3 states it (no answer when parts disagree, all candidates kept); A4 and A5 cover failed and oversized parts. These are PM assumptions, not operator decisions.
2. **D1 and the current binding.** `gl-declarations` is already bound to `gl-limits-a@1` in the active-eligible release. F0015 leaves that release unchanged; A13 covers early activation of the new one.
3. **Shared base.** Only declarations and endorsement share fields in the operator's list (policy number, carrier), so only they share a base. The forms schedule compiles from its own base.
4. **DEP-F18-01.** The roadmap says a compiler-only F0015 does not trigger it. S0007 converts new synthetic documents, so it does (A15, S0007 AC9).
5. **F0018 check.** It refuses assertions that state qualifiers. F0015 does not change it; S0004 AC3 proves the mapping against it as built.
6. ADR-0045, ADR-0063 and ADR-0065 remain Proposed.

## Dependency audit

See artifact-trace.md. No repo-wide feature-evidence validation was run.

## G2 story-validator warnings left in place

The remaining warnings are keyword matches: "needs"/"requires"/"schema" in the user-story sentence, and "change" in S0002 and S0004, which write no product data and say so in their interaction contracts. S0002, S0006 and S0007 are also flagged for missing edge cases, because the validator searches only the criteria section for fixed words; each has an Edge Cases & Error Scenarios section and named failure criteria.

## Pending checkpoint (superseded by the approval below)

G3 requires the operator's explicit approval of the PRD, personas, seven stories / 53 ACs, decisions D1–D4 and PM assumptions A1–A15. Suggested token: `approve-phase-a`. No approval has been given.

## G3 explicit Phase A approval

- Stage: G3
- Checkpoint: approve-phase-a
- Approval token: `approve-phase-a` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2027-01-02T02:00:39+00:00
- Scope: F0015 Phase A requirements — PRD, personas, seven stories / 53 ACs, decisions D1–D4 and PM assumptions A1–A15 as written. Run 2027-01-01-ddbed5f3.
- Decision: APPROVED. Approval-status edits were made before attestation. A+B stays pending until G5.

## Phase B reconciliation

1. **Amendments R1–R7** are listed in the assembly plan and marked in the stories. R1 adds a form-number convention and R4 limits decision D3 to the accepted worker limits; both need the operator's confirmation at G5.
2. **Tables.** The current direct-baseline prompt reads text items only, so table cells never reach the model. The plan adds table rows.
3. **F0005 H1.** Legacy results around a failed call stay refused. Compiled partial results are marked partial and never delivered by F0015.
4. **Design check.** A script compared all 22 authored fields and three links with `insurance-documents@1` (predicate, subject class, value type, code list): no errors. Two sample answers parsed with `brain_domain.fact_answers.parse_answer`. No release was trial-compiled, because the shipped compiler does not accept extraction profiles.
5. ADR-0087 is Proposed. ADR-0045 stays Proposed; its compiled-profile share is settled in ADR-0087.

## Pending checkpoint (superseded by the approval below)

G5 requires the operator's explicit approval of the architecture. Suggested token: `approve-phase-b`. No Phase B approval has been given.

## G5 explicit Phase B approval

- Stage: G5
- Checkpoint: approve-phase-b
- Approval token: `approve-phase-b` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2027-01-02T02:30:22+00:00
- Scope: F0015 Phase B — assembly plan, extraction-profile design, ADR-0087 (stays Proposed) and story amendments R1–R7. Run 2027-01-01-ddbed5f3.
- Decision: APPROVED. Approval-status edits were made before attestation.
