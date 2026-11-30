## Product Readiness

Owner: product-manager. Scope: `feature F0010`; `NEBULA_PRODUCT_ROOT=/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`; no `DIFF_RANGE`, so this reviews the complete current plan. Lane result: **CONDITIONALLY READY**, subject to the combined validator and readiness gates. Findings: **0 critical, 2 high, 1 medium, 0 low**. No plan artifact was repaired.

### H-PM1 — The approved payload-contract requirement and delivery inventory disagree

- **Severity:** High.
- **Requirement:** `planning-mds/features/F0010-change-and-retraction-semantics/F0010-S0006-prove-compatible-change-semantics-delivery.md:23`, AC2, explicitly requires every new or changed payload, including **reason eligibility and refusal codes**, to be an F0011 schema with positive/negative fixtures and a consumer inventory.
- **Conflicting handoff:** `contract-inventory.yaml:5` lists only the lifecycle-event and history-result additions plus the unchanged commit-request resource (`:42`). Its `:56` expressly says new refusal codes are problem codes rather than schema changes. `feature-assembly-plan.md:47` instead specifies an internal `evaluate(...) -> Allow | Refuse(code)` function and `:77` calls for adoption of only two schemas. Neither the inventory nor its integration notes identifies an existing schema/fixture consumer satisfying the reason-eligibility and refusal-code portions of AC2.
- **Why it matters:** The implementer cannot establish AC2 completion from the agreed delivery inventory. The eligibility function may properly remain internal, but the explicit acceptance promise still requires either a concrete contract mapping or an owning-role requirements reconciliation. Silently treating it as exempt changes the acceptance requirement.
- **Repair owner:** Product Manager to reconcile AC2 with the intended boundary; Architect to supply the corresponding resource/consumer/fixture mapping. Keep the existing reason enum unchanged unless separately authorized. Re-run the affected plan approval/validation workflow; this review does not amend approvals.

### H-PM2 — The plan does not select between corrected and retracted for the same reviewed missing-state result

- **Severity:** High.
- **Requirement:** `F0010-S0001-define-governed-change-reasons.md:22`, AC1, requires mutually exclusive definitions and a rule selecting the reason for every ordered pair.
- **Gap:** `planning-mds/architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md`, **Decision D1**, defines `corrected` as an erroneous value with a reviewed replacement and `retracted` as an erroneous value with no replacement. **D3** permits both reasons for `PRESENT` to `NOT_STATED`/`NOT_FOUND` under the same Rule R. **D2** accepts either `CORRECT` or `REJECT` for both and supplies no selection rule based on decision action or reviewed outcome. The glossary repeats the replacement/no-replacement distinction at `planning-mds/domain/glossary.md:504`; EX-CHG-002 and EX-CHG-003 demonstrate ordinary examples but not this overlap (`worked-examples.md:13`, `:19`). The assembly policy table describes refusals rather than a selecting rule (`feature-assembly-plan.md:45`).
- **Why it matters:** A caller can label the same reviewed missing-state outcome either `corrected` or `retracted`, although unambiguous stored reasons are the feature's purpose. The policy matrix and explanations would require an invented semantic distinction. This is not a recommendation to prohibit `corrected` to missing: `BLUEPRINT.md:448` and PRD A1 intentionally allow that transition. The missing detail is what it means and when to select it rather than `retracted`.
- **Repair owner:** Product Manager defines the selecting rule and boundary example; Architect reflects it in ADR-0083 and the reason/state/review-decision matrix. Preserve the operator's option-A requirement unless the operator explicitly changes it.

### M-PM1 — The feature status retains an obsolete G4 follow-up

- **Severity:** Medium.
- **Location:** `STATUS.md:44` leaves removal of KG `coverage_excluded` and G4 source binding unchecked. The exact planning run's `gate-decisions.md`, **G4 row**, records PASS and completed binding; the current `planning-mds/kg-source/features/F0010.yaml` has concrete capability/schema/story mappings and no `coverage_excluded` flag.
- **Impact:** This advisory checklist sends a future session back to completed work. It does not contradict the correctly recorded Planned feature state or current Phase B approval, so it is not treated as a stale feature-lifecycle state or a missing G4 execution.
- **Repair owner:** Product Manager/Architect during targeted plan upkeep, preserving the approval history.

### Requirements, stories, mutation readiness and UI assessment

The feature has a concrete user outcome and explicit future-owner exclusions (`PRD.md:10`, `:26`, `:37`). Personas are reused rather than treated as runtime roles (`personas.md:3`); priorities and MVP phase are consistent across the six stories. All **39 ACs** were inspected directly, not inferred from the acceptance checklist: S0001 6, S0002 7, S0003 8, S0004 6, S0005 6, S0006 6. The checklist and assembly proof map enumerate the same AC population (`acceptance-criteria-checklist.md:3`, `feature-assembly-plan.md:79`). The two high findings above identify the acceptance details that still need reconciliation.

The mutation handoff names the existing canonical-commit entry point, editable current `PRESENT` state, terminal/closed states, fresh-session persistence evidence, refusal behavior and durable commit/outbox expectations (`F0010-S0003-retract-wrongly-extracted-values.md:35`). Its role section delegates commit authority to the existing scoped service grant and review authority to a verified decision (`:45`, `PRD.md:76`). Supersession/correction ACs distinguish temporal history and require races and refusal evidence (`F0010-S0002-separate-endorsement-supersession-from-correction.md:20`, `:30`). The vocabulary, definition-only lifecycle, read-only history and delivery stories do not introduce editable screens; their explicit N/A interaction sections are appropriate for their boundaries. Authority enforcement adequacy remains the Architect/Security concern in the combined review.

**No UI is justified**, not skipped implicitly: `PRD.md:59` and `:63` exclude new or materially changed screens and name F0022/F0023 as UI owners. Desktop/narrow ASCII layouts and frontend mutation controls are therefore not applicable. F0018 orchestration and later UI are future consumers, not unfinished F0010 implementation prerequisites (`PRD.md:39`, `:101`). No runtime proof is claimed by the plan; runtime coverage, migration, rollback, race and regression evidence are expressly later feature-action deliverables (`PRD.md:87`, S0006 ACs).

### Trackers and planning evidence

The registry path/status (`planning-mds/features/REGISTRY.md:33`), roadmap position and prerequisite gate (`ROADMAP.md:30`), six-story index (`STORY-INDEX.md:122`), blueprint feature/story links (`planning-mds/BLUEPRINT.md:285`) and feature story checklist (`STATUS.md:9`) agree on the current Planned/Draft package. The required role matrix includes QE, Code Reviewer, Security, DevOps and Architect with risk rationale (`STATUS.md:20`); empty runtime provenance is expected before implementation. The isolated obsolete G4 checkbox is M-PM1.

The exact planning run `2026-11-29-010bdb00` was read only after the feature's explicit links identified it. Its raw `gate-decisions.md`, `artifact-trace.md` and `evidence-manifest.json` distinguish Phase A/B planning approval from runtime completion, list dependencies and record planning reconciliations. These records establish process context only: they did not override the current raw acceptance gaps. The orchestrator owns `check-plan-approvals.py` and the rest of PR2; this lane does not claim those checks passed.

### Product checklist outcomes and explicit boundaries

| Rule | Product lane outcome | Feature-specific evidence / boundary |
|---|---|---|
| BRAIN-SCOPE | **Gap: H-PM1/H-PM2** | PRD Scope & Boundaries and the two cited story ACs; otherwise explicit exclusions and measurable 39-AC target. |
| BRAIN-AUTHORITY | Reviewed for product boundary; Architect owns adequacy | PRD A1–A5; ADR-0083 Status distinguishes approved plan from Proposed ADR. No formal ADR acceptance is inferred. |
| BRAIN-EVIDENCE | Architect owns detailed assessment | S0003 AC5 and PRD Data Requirements explicitly retain withdrawn-evidence/review lineage; no new positive source statement is invented by the product requirement. |
| BRAIN-PARSE-ONCE | Explicitly out of this feature's mutation scope | S0005 AC6 zero parses; S0006 AC6 no extraction producer/model behavior. No new parser/reinterpretation flow requires a screen or product decision. |
| BRAIN-TEMPORAL | Architect owns detailed assessment | S0002 AC1/AC6/AC7 and S0003 AC1/AC2/AC8 specify valid/recorded coordinates, end-revision separation, remainder retention and atomic replay behavior. |
| BRAIN-AUTHORIZATION | Architect/Security own detailed assessment | PRD Role-Based Access; S0003/S0005 role sections and whole-read non-disclosure ACs. Product requirements name the current-authority rule rather than promising access from historical coordinates. |
| BRAIN-BUILDABILITY | Product contribution has H-PM1/H-PM2; Code Reviewer owns overall rule | Six-story proof map, STATUS role matrix and future-owner table exist; semantic/acceptance reconciliation is required before the builder invents the missing rules. |
| BRAIN-EXAMPLES | Architect owns full concept/schema coverage | `worked-examples.md:3` labels EX-CHG-001–004 synthetic design expectations; examples register links them at `planning-mds/examples/README.md:87`. Product lane did not equate those examples with runtime proof or independently approve full schema conformance. |

### PR3 self-review

All 15 files in the F0010 folder were read, including all six raw stories, inventory, proof checklist and existing assembly plan. Every finding cites exact source files and sections/lines and describes an owning-role repair without performing it. H-PM2 was checked against BLUEPRINT option A and does not reinterpret that operator decision as forbidding correction to missing. H-PM1 acknowledges the distinction between an internal pure function and a wire payload while preserving the explicit AC wording. No missing build-critical semantic or acceptance detail was downgraded to a documentation note. M-PM1 is limited to an advisory checklist because current lifecycle/approval/tracker state is otherwise coherent. UI layouts, runtime results and PR2 validator execution were excluded for the specific reasons above. This lane neither requires an assembly plan as a planning deliverable nor uses prior approval tokens as evidence of artifact adequacy.
