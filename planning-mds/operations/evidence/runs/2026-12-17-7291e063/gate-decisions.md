# Gate Decisions — F0014 plan 2026-12-17-7291e063 (A+B rework)

Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` (source: `NEBULA_PRODUCT_ROOT` environment). Action plan, PHASE=A+B, FEATURE_MODE=existing, contract 2026-12-05, severity profile none. Reworks plan run `2026-12-17-0595a5ba` (merged as PR #88) after plan review `2026-12-17-dc5ddcff` returned CONDITIONALLY READY with four High findings. Every `run-gate.py` call passes `--feature F0014`.

## Plan-review findings and dispositions

Each finding was re-checked against the raw artifact and, where it cites code, the as-built source before any edit.

| ID | Severity | Finding | Verification | Disposition |
|---|---|---|---|---|
| PM-01 | High | A classification correction can leave a package's latest `COMPLETE` stale | Confirmed: assembly plan Step 4.6 enqueues nothing on correction; Step 5 recompute causes are `declared`, `member_added`, `run_imported`, `recompute` only; S0007 AC6 forbids read-time recompute | D5. S0004 AC5 amended; S0006 AC8 added. Correction transaction recomputes affected packages (cause `classification_corrected`) |
| PM-02 | High | Conflicting declarations / coverage-trigger inputs have no defined outcome | Confirmed: `trigger_source.member_kind: declarations` assumes one member; ADR-0085 D5 reads "the declarations member"; A7 covers unknown, not conflicting, triggers | D6. S0006 AC9 (at most one declarations member, `DECLARATIONS_MEMBER_DUPLICATE`) and AC10 (`COVERAGE_TRIGGER_CONFLICT` → coverage form `UNDETERMINED`) added; A7 amended |
| ARCH-001 | High | Fresh members with unbound profiles cannot be retained | Confirmed: `submission.enqueue_document` only reserves identity and enqueues; `document_delivery._register_artifact` creates `DocumentVersion`/`ContentArtifact` from the worker's published manifest; Step 4.5 rejects `EXTRACTION_PROFILE_UNBOUND` before any job, so coverage forms, schedules and endorsements never reach registration. The supervised conversion path in `content_workflow.load_or_convert_content` needs no extraction template | D7. S0005 AC3 amended; S0005 AC8 added; S0008 AC1–AC2 amended to prove fresh members end to end. Content-only job mode |
| ARCH-002 | High | An empty package has no authorization anchor | Confirmed: `--member` optional in Step 5; `brain_security.execution.decide` returns an empty list for empty keys, so "all allowed" would be vacuously true | D8. S0006 AC11 (`PACKAGE_MEMBERS_REQUIRED`) added; S0007 AC3 amended (empty member set fails closed) |

The Code Reviewer's buildability note (shared interpretation path needs a second reviewer and primary-owner acknowledgment at the implementation PR) is carried into the assembly plan's Risks section. It is not a planning gap.

## G1 operator clarification decisions (2026-12-17)

The operator answered four questions in the current conversation. Each chose the recommended option.

| ID | Finding | Question | Decision | Recommended? |
|---|---|---|---|---|
| D5 | PM-01 | Completeness after a member classification correction | Recompute in the correction's transaction every package that contains the corrected document version: digest-gated, append-only, metadata only. No interpretation job; earlier results and run selections unchanged | Yes |
| D6 | PM-02 | More than one declarations member or conflicting trigger assertions | At most one declarations member; a second is refused `DECLARATIONS_MEMBER_DUPLICATE`. If conflicting current trigger values still arise (after a correction, or contradictory assertions on one version), the coverage-form component is `UNDETERMINED` with reason `COVERAGE_TRIGGER_CONFLICT`. No value is chosen, the conflict never yields `COMPLETE`, and both forms are not required | Yes |
| D7 | ARCH-001 | Intake of members whose profile has no extraction binding | Content-only job: the selection is `SELECTED` with job mode `CONTENT_ONLY`; the worker converts and registers the document version and content artifact, creates no interpretation run and makes zero model calls. `EXTRACTION_PROFILE_UNBOUND` is retired; member processing reads `NOT_INTERPRETED`; schedules stay `UNDETERMINED` until F0016 | Yes |
| D8 | ARCH-002 | Empty packages | At least one member at declaration (`PACKAGE_MEMBERS_REQUIRED`); members are never removed; the read route fails closed on an empty member set, with an explicit empty-key proof | Yes |

## Requirements reconciliation (Phase A)

1. **AC count 52 → 57.** New: S0005 AC8 (D7); S0006 AC8 (D5), AC9 and AC10 (D6), AC11 (D8). Amended: S0004 AC5 (D5), S0005 AC3 (D7 retires `EXTRACTION_PROFILE_UNBOUND`), S0007 AC3 (D8 and revoked membership), S0008 AC1–AC2 (fresh-member, correction, conflict and refusal cases). Edge cases, interaction contracts and checklist rows follow.
2. **D5 vs the reinterpretation scope guard.** The guard (PRD Out of Scope, A5) excludes reinterpreting content. D5 recomputes recorded metadata from recorded classifications and admitted assertions, so it is not reinterpretation. A5 now says so.
3. **D6 vs corrections.** A correction states the truth about one document and is never blocked by package state. A correction that creates a second declarations member is accepted, and the package evaluates under S0006 AC10. Two declarations members with one identical trigger value are not a conflict.
4. **D7 vs F0015/F0016.** Content-only jobs retain content only. They create no run, extraction or assertion. F0015 binds templates later, which applies only to later submissions; F0016 produces schedule runs. Proof seeding of a schedule run stays an isolated-database test fixture (S0008 edge cases), never a runtime entry point.
5. **D7 for loss runs.** Both loss-run profiles are unbound, so loss runs are now retained by content-only jobs instead of being rejected. They still never complete a GL package (A11).
6. **D8 vs ADR-0085 alternatives.** Requiring members keeps the decision "no new resource type or grant". Authority stays on member artifacts.
7. No earlier decision (D1–D4, D3a, D3b) or assumption is reversed. ADR-0039 and ADR-0045 remain Proposed.

## Dependency audit

Pointers re-read on 2026-12-17 from `operations/evidence/features/<feature>/latest-run.json`, unchanged since plan run `2026-12-17-0595a5ba` and all `approved`: F0004 `2026-10-17-8a6cc79f`, F0012 `2026-11-26-54387a08`, F0013 `2026-12-13-bc44f6c0` (direct); F0006 `2026-11-02-5a00b0ff`, F0009 `2026-11-24-08701e37`, F0010 `2026-12-07-f3dec3e8`, F0011 `2026-11-22-885e8734`, F0021 `2026-11-28-47f4da29` (kernel carry-ins). D7 relies on the F0004 parse-once conversion path that is already a direct dependency. Downstream consumers stay audit pending. No repo-wide feature-evidence validation was run.

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G1 | PASS | Product Manager | 2026-12-17T22:27:25-05:00 | Four High findings verified; four operator decisions D5–D8 recorded; five new and six amended ACs are testable with named reasons; no open business-rule question | No | Operator reviews the Phase A delta at G3 |
| G2 | PASS | Product Manager | 2026-12-17T22:27:25-05:00 | validate-stories 8/8 pass; STORY-INDEX regenerated (103 stories, no change); validate-trackers --skip-feature-evidence 0 errors, 0 warnings; dependency audit re-read | No | G3 Phase A re-approval |

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## Pending checkpoint (superseded by the approval below)

G3 required the operator's explicit approval of the reworked Phase A: decisions D5–D8, S0005 AC8 and S0006 AC8–AC11, the amended S0004 AC5, S0005 AC3, S0007 AC3 and S0008 AC1–AC2, and the PRD scope, assumption (A5, A7), data and success-criteria changes (57 ACs). Suggested token: `approve-phase-a`.

## G3 explicit Phase A re-approval

- Stage: G3
- Checkpoint: approve-phase-a
- Approval token: `approve-phase-a` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2026-12-18T03:31:51+00:00
- Scope: reworked F0014 Phase A requirements — decisions D5–D8; new S0005 AC8 and S0006 AC8–AC11; amended S0004 AC5, S0005 AC3, S0007 AC3 and S0008 AC1–AC2; PRD scope, A5, A7, data and success-criteria changes; 57 ACs. Run 2026-12-17-7291e063.
- Decision: APPROVED. Phase A approval-status edits (PRD, STATUS, README, BLUEPRINT §3) were made before attestation. Architecture proceeds in this A+B run; the manifest stays draft until G5 publication.

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G3 | PASS | Operator / Product Manager | 2026-12-18T03:31:51+00:00 | Operator token `approve-phase-a` recorded and attested; approve-plan Phase A operation run through run-gate.py | No | Phase B rework (Architect), G4 ontology sync |

## Phase B reconciliation (Architect)

1. **R7 (D7, ARCH-001).** Selection records `job_mode` (`INTERPRET` / `CONTENT_ONLY`); migration 0020's selection CHECK ties `INTERPRET` to a non-null extraction binding and drops `EXTRACTION_PROFILE_UNBOUND`. `DocumentTask` gains `job_mode` (legacy payloads default to `interpret`). The content-only worker branch authorizes `ingest` only and uses the supervised converter, which needs no extraction template (`content_workflow.load_or_convert_content`, `converter is None` path). Content publishes through `_register_artifact`, then the job finishes without a run or model client. The classification/manifest identity check moves from the importer to `_register_artifact`, the step both modes reach.
2. **R8 (D5, PM-01).** The correction transaction calls `packages.recompute_for_version` (cause `classification_corrected`, `cause_classification_id`). The evaluator reads current classifications, and `inputs_digest` covers each member's current classification ID.
3. **R9 (D6, PM-02).** `DECLARATIONS_MEMBER_DUPLICATE` is enforced by the package service under the package row lock, not by a table constraint, because it depends on current classifications. The trigger is the set of distinct current values over members classified declarations. Empty gives `COVERAGE_TRIGGER_UNKNOWN`, more than one gives `COVERAGE_TRIGGER_CONFLICT`.
4. **R10 (D8, ARCH-002).** `PACKAGE_MEMBERS_REQUIRED` at the CLI/service, plus a deferred constraint trigger `trg_f0014_package_has_member` checked at commit. `brain_documents.authority.require_all` denies an empty key list before `decide`, and the read route returns 404 on an empty member set.
5. **Concurrency.** Recompute now runs in import, correction and command transactions. Every recompute locks the `document_package` row (`SELECT … FOR UPDATE`) before reading the latest sequence; the correction hook locks in package-ID order.
6. **Buildability note carried.** The content-only branch touches the shared document worker (`capability:semantic-interpretation-run`, high KG risk band). The assembly plan Risks section requires a reviewer other than the author and the primary owner's acknowledgment at the implementation PR.
7. **Existing assembly plan vs new architecture.** Reconciled in place, with the dated section "Rework reconciliation" (R7–R10) in `feature-assembly-plan.md`. R1–R6 stand; R2 is narrowed by R7. Nothing was silently overwritten; the earlier text is in plan run `2026-12-17-0595a5ba` and git history. **PRD vs architecture:** no conflict.
8. **ADR-0085** stays Proposed. D4–D6, Consequences, Alternatives (four rejected options) and the Acceptance proofs are amended. ADR-0039 and ADR-0045 remain Proposed.
9. **KG.** The F0014 shard gains `capability:parse-once-content-artifact` and `capability:authorization-enforcement` in `affects`. Story mappings: S0004 + package-completeness/result; S0005 + parse-once/content-artifact; S0006 + classification/authorization; S0007 + authorization. The capability notes for document-profile-selection and package-completeness are updated. Post-edit routing receipt: `artifacts/retrieval/lookup-routing-F0014-post-edit.json` (0 binding gaps; now routes to `capability:parse-once-content-artifact`).
10. Product plan-readiness check `scripts/validation/validate_plan_readiness.py --plan-scope feature --target F0014`: pass, no findings (`artifacts/test-results/plan-readiness.txt`).

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G4 | PASS | Architect | 2026-12-17T22:35:50-05:00 | kg-source shards updated (F0014 feature shard, two capability nodes); compile.py and validate.py --check-drift passed on the first attempt through run-gate.py | No | G5 exit validation and explicit Phase B review |

## G5 pre-approval exit validation — PASS

The gate journal records these operations in order, each exit 0 (`commands.log`): validate-stories, generate-story-index, validate-trackers (skip-feature-evidence), kg-write-coverage, kg-check-drift-exit, kg-check-reproducible, validate-templates.

## Pending checkpoint (superseded by the approval below)

G5 required the operator's explicit approval of the reworked Phase B:

- reconciliation R7–R10: the content-only job mode and worker branch, correction recompute, declarations cardinality and trigger-conflict rule, at-least-one-member rule and fail-closed empty read;
- the package row lock;
- migration 0020 changes: `job_mode`, the `classification_corrected` cause with `cause_classification_id`, and the deferred member trigger;
- the profile-design reason codes;
- the ADR-0085 amendments (stays Proposed);
- the KG binding changes.

Suggested token: `approve-phase-b`.

## G5 explicit Phase B re-approval

- Stage: G5
- Checkpoint: approve-phase-b
- Approval token: `approve-phase-b` (operator's exact reply)
- Actor: user (operator)
- Recorded at: 2026-12-18T03:37:19+00:00
- Decision: APPROVED for the reworked Phase B of F0014, run 2026-12-17-7291e063.
- Scope: reconciliation R7–R10 (content-only job mode and worker branch, correction recompute, declarations cardinality and trigger-conflict rule, at-least-one-member rule and fail-closed empty read), the package row lock, migration 0020 changes, profile-design reason codes, ADR-0085 amendments (stays Proposed) and KG binding changes. Approval-status edits (PRD, README, STATUS, assembly plan, ADR-0085, BLUEPRINT §3/§4.22, F0014 shard) were made before attestation.

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|---|---|---|---|---|---|---|
| G5 | PASS | Operator / Architect | 2026-12-18T03:37:19+00:00 | Exact token approve-phase-b recorded and attested; post-approval KG refresh and approve-plan publication (superseding run 2026-12-17-0595a5ba's planning approval) run through run-gate.py | No | Fresh plan-review before the feature action |
