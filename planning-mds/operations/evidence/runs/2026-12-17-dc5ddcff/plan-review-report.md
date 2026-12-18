# F0014 Plan Review — 2026-12-17-dc5ddcff

## Decision

**CONDITIONALLY READY** — final PR4 verdict, computed with gate_policy.py profile review-family, variant plan: 0 critical, 4 high, 0 medium, 0 low. PR0–PR4 completed; all seven required checks passed. No missing build-critical owner. Scope: feature F0014, full current package, no DIFF_RANGE. NEBULA_PRODUCT_ROOT: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain.

Four High gaps need repair through plan.md / targeted owning-role rework before feature implementation, or explicit operator risk acceptance with owner and target date. This audit grants no implementation or approval authority.

## Findings By Severity

| ID | Severity | Finding | Repair owner |
|---|---|---|---|
| PM-01 | High | Classification correction can leave current package completeness stale | Product Manager + Architect |
| PM-02 | High | Conflicting declaration/coverage-trigger inputs lack a defined outcome | Product Manager + Architect |
| ARCH-001 | High | Fresh package members with unbound profiles lack a specified intake/retention path | Architect + PM + Backend + AI |
| ARCH-002 | High | Empty packages lack an authorization anchor under member-only checks | Architect + Security + PM |

The role-owned sections below contain the exact raw file/section citations, concrete consequences, repair requests and local checklist outcomes. Code Reviewer confirmations are not counted twice. No PM/Architect disagreement remains.

## Product Readiness


Reviewer: PM lane `/root/pm_review`; read-only plan audit, run `2026-12-17-dc5ddcff`, policy 2026-12-05. NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Feature prefix `F/` below means `planning-mds/features/F0014-document-profile-model/`; all other paths are product-relative. This lane inspected the raw PRD, all eight stories/52 ACs, personas, acceptance checklist, README, STATUS, GETTING-STARTED, profile design, existing assembly design, ADR-0085, F0013 expected-forms story and F0014 tracker entries. Prior approval labels are context, not proof of adequacy. Core/product validators and approval-history decision remain the orchestrator's PR2 responsibility.

PM lane result: **CONDITIONALLY READY** (0 critical, 2 high, 0 medium, 0 low). Fix the two unresolved product rules before build, or obtain explicit risk acceptance with owner/date through the governing process. Architectural findings and validator failures can make the aggregate result stricter.

#### Findings

##### PM-01 — High — Classification correction can leave package completeness indefinitely stale

**Evidence:** `F/F0014-S0004-declare-document-classification-at-intake.md:25` (AC4) changes the current declaration by supersession; `F/PRD.md:123` (A8) makes received-component identity depend on that declaration; `F/F0014-S0006-record-expected-versus-received-package-components.md:27` (AC6) requires the matching scoped form and edition. `F/feature-assembly-plan.md:132` implements correction, but `:134` says a correction alone enqueues nothing. `:142`–`:145` and ADR-0085 §D5 (`planning-mds/architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md:44`) list declaration, member addition, import and manual recompute triggers; none connects classification correction to package recompute or invalidation. `F/F0014-S0007-read-profile-selection-and-package-completeness.md:27` (AC6) explicitly prevents read-time recomputation.

**Concrete failure:** A package has a recorded COMPLETE result because a member is declared as its expected coverage form. An authorized correction changes that member's form number or edition so it no longer satisfies the expectation. No job is enqueued, no member is added and no run is imported; the package route continues returning the old COMPLETE indefinitely. This is metadata recomputation, separate from the intentionally excluded automatic reinterpretation of content (`F/PRD.md:48`, A5 at `:120`). The plan does not say completeness pins an earlier classification snapshot or warn consumers that it is stale.

**Repair owner:** Product Manager, with Architect defining the atomic update/invalidation contract. State whether correction recomputes affected packages, invalidates their latest result pending an explicit action, or preserves an explicitly identified historical snapshot. Add an AC proving that a classification change that removes received-component satisfaction cannot continue to be presented as current COMPLETE; retain earlier results and existing run selections. Do not implement a new interpretation job to solve this finding.

##### PM-02 — High — Conflicting declarations do not have a defined completeness outcome

**Evidence:** `F/F0014-S0006-record-expected-versus-received-package-components.md:22` (AC1) accepts a package of member document versions; its edge cases at `:32` reject a loss run and duplicate package but do not bound declaration members. `F/document-profile-design.yaml:108` uses `trigger_source.member_kind: declarations`; `:110` and `:111` map occurrence to CG 00 01 and claims-made to CG 00 02. ADR-0085 §D5 at `:44` reads current asserted-mode `ins:coverageTrigger@v1` from "the declarations member." `F/PRD.md:122` (A7) handles missing/unknown trigger, not contradictory supplied values. `F/feature-assembly-plan.md:142`–`:145` adds neither a one-declarations restriction nor reconciliation policy. The F0013 source story (`planning-mds/features/archive/F0013-insurance-core-gl-ontology/F0013-S0005-declare-gl-completeness-and-expected-forms.md`, AC5 and Edge Cases) also defines unknown, but supplies no conflict rule for F0014.

**Concrete failure:** Two allowed declaration members supply different current triggers for the same declared package. With a CG 00 01 member present and CG 00 02 absent, choosing the first declaration can yield COMPLETE while choosing the second yields INCOMPLETE. Even one declaration version can carry independently asserted conflicting trigger values unless rejected by an explicit rule. "Deterministic recomputation" in S0006 Non-Functional Expectations cannot decide which business interpretation is correct. Latest/first wins, requiring both forms, rejecting the package and returning UNDETERMINED are materially different policies; implementation must not choose one implicitly.

**Repair owner:** Product Manager; Architect and QE implement the accepted policy. Specify permitted declaration cardinality and how incompatible current trigger inputs are rejected or represented. Add negative and boundary ACs for duplicate/conflicting declaration members and contradictory current trigger assertions. Keep no-negative-fact behavior. The Architect reviewer independently confirmed no resolving rule in the inspected design.

#### Product checks and story trace

| Check / story | Outcome and inspected evidence |
|---|---|
| BRAIN-SCOPE | **Gap: PM-01 and PM-02.** Feature value, MVP phase, exclusions and normal-path ACs are explicit (`F/PRD.md` Feature Statement, Business Objective, Scope & Boundaries; all eight stories Acceptance Criteria). Corrected-input freshness and conflicting inputs still need product rules. |
| Personas and priorities | Pass. `F/personas.md` identifies Mateo, Sameer, Rosa, Priya, Noor and Ingrid, their outcome and story ownership. `F/PRD.md` Personas and Dependencies are consistent with the stories; no invented runtime role is claimed. |
| S0001 (7 ACs) | Normalized/digest repeatability, malformed fields, conditional keys, route storage vs release refusal, overlap, package-kind rules and offline no-effect checks are observable. Interaction Contract identifies file-only entry point and exit behavior (`F/F0014-S0001-author-and-validate-document-profiles.md:20`, `:34`). Package/document specialization is detailed in ADR-0085 D1 and profile design. |
| S0002 (6 ACs) | Four modules, sourced vocabulary, specialization/no duplicates, no predicates and stable compile outputs are testable; omitted unsourced terms are explicit, rather than invented (`F/F0014-S0002-author-vocabulary-only-loss-run-modules.md:20`, Edge Cases, Interaction Contract). |
| S0003 (7 ACs) | Release refs/digests, compile refusals, impact diff, install/review/activate separation, scoped active release and rollback are testable, with fresh-read and audit proof (`F/F0014-S0003-release-profiles-with-an-exact-ontology-release.md:20`, `:34`). |
| S0004 (7 ACs) | Declaration fields, missing-required/unknown-term refusals, supersession, no reinterpretation, authority and audit are observable; edge cases include idempotency and concurrency. Cross-effect on completeness is PM-01 (`F/F0014-S0004-declare-document-classification-at-intake.md:20`, `:30`, `:34`). |
| S0005 (7 ACs) | Match/refusal, resolved modules, submission pinning, lease verification, binding equality, retry and isolation have testable outcomes (`F/F0014-S0005-select-one-released-profile-before-extraction.md` Acceptance Criteria). The Interaction Contract still describes the worker while amended AC1 and assembly reconciliation R1 explicitly place selection at submission; implement against the amended AC and record rejected submission through the audit event, as assembly Step 4 specifies. Parent architecture/buildability lanes assess persistence feasibility. |
| S0006 (7 ACs) | Normal COMPLETE/INCOMPLETE/UNDETERMINED, missing scheduled endorsement, edition matching, history and authority are measurable. Corrected-input and conflict cases need PM-01/02 (`F/F0014-S0006-record-expected-versus-received-package-components.md` Acceptance Criteria and Interaction Contract). |
| S0007 (6 ACs) | Versioned schemas, recorded responses, current authority, same not-found for denied/unknown, unauthenticated behavior, GET-only and no recompute are testable (`F/F0014-S0007-read-profile-selection-and-package-completeness.md:20`, `:29`, `:33`). |
| S0008 (5 ACs) | Case command, named PostgreSQL outcomes, byte-identical CI build, examples, regressions/legacy compatibility and ≥80% changed-code coverage are explicit (`F/F0014-S0008-prove-profile-cases-and-reproducible-delivery.md:20`, `:28`, `:32`). Fixtures are synthetic and outside frozen holdout. Runtime results are later implementation deliverables. |
| Mutation readiness | Non-UI entry points, actor, refused states, append-only persistence, fresh-read evidence and audit expectations exist in each story's Interaction Contract. File-only authoring correctly has no runtime audit. Run pinning stays immutable across correction/release change. Remaining lifecycle cross-effects are PM-01/02. |
| UI and screen readiness | **Not applicable with explicit rationale**, `F/PRD.md:68`–`:74` says no screen/zone/edit flow; F0022/F0023 own later display and F0031 editing. Thus Desktop/narrow ASCII layouts and component/E2E UI tests are skipped. API response and service/CLI persistence tests remain applicable. |
| BRAIN-AUTHORIZATION (PM requirements view) | Present at requirements level: S0003 AC5–7, S0004 AC6–7, S0005 AC7, S0006 AC7 and S0007 AC3–4 define principal separation, scope, audit and negative cases. Amendment R6 (`F/feature-assembly-plan.md:186`) strengthens earlier PRD A13 to current artifact read grants and every-member authorization, consistent with `planning-mds/security/authorization-review.md` Policy evaluation and Enforcement points. Architectural feasibility/edge gaps remain the Architect lane's findings; this is not security signoff. |
| Trackers | Manual F0014 entries align: `planning-mds/features/REGISTRY.md:33` Planned; `ROADMAP.md:30` Now/Planned and review before build; `STORY-INDEX.md:176`–`:187` indexes exactly eight stories; `planning-mds/BLUEPRINT.md:300`–`:308` keeps all eight Not Started; `F/STATUS.md:9` Story Checklist agrees. Required Signoff Roles are assigned at `F/STATUS.md:30`. Empty execution provenance is appropriate before implementation. Final validator result belongs to PR2. |

#### PR3 self-review and exclusions

Both findings cite raw source sections, explain a reproducible product consequence and name repair owners. The 52 existing ACs were inspected directly, not inferred from their checklist or approval labels. No build-critical gap was labeled low. Architect lane cross-checked the absence of conflict/cardinality and correction refresh policies. No plan, KG, tracker, source or approval was changed. This audit does not require an assembly plan as a planning deliverable; its already-present design was read as evidence. Runtime source correctness, completed proof runs, future screen behavior and unrelated features were not reviewed because this is a scoped plan audit; referenced prerequisite artifacts were inspected only as needed for F0014. PR2 validators are intentionally not duplicated by this lane.

## Architecture Readiness


Reviewer: Architect lane, 2026-12-17. Scope: F0014; NEBULA_PRODUCT_ROOT `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`; no DIFF_RANGE. This is an independent raw-artifact plan review, not ADR acceptance or implementation approval.

Recommendation: CONDITIONALLY READY on this lane's findings (0 critical, 2 high). Resolve the following before feature implementation or obtain explicit risk acceptance with owner/date under PR4. All build-critical roles have named owners in `feature-assembly-plan.md:190` and `:220`; no missing-owner override asserted.

#### Findings

##### ARCH-001 — High — No specified intake path for the unbound document kinds required by packages

- Locations: `planning-mds/features/F0014-document-profile-model/document-profile-design.yaml:54` (coverage form), `:62` (forms schedule), `:70` (endorsement), each with `extraction: null`; `feature-assembly-plan.md:129`–`:138` (selection, rejection, job/import); `:182` (only declarations runnable); `:142`–`:145` (packages depend on member artifacts and runs). Story requirements: S0006 AC2/AC3/AC6 and S0008 AC2.
- Evidence: Step 4 rejects an unbound selection without enqueueing. The current `neuron/packages/brain-ingestion/src/brain_ingestion/submission.py`, function `enqueue_document`, only reserves identities/security metadata and enqueues conversion; `engine/apps/worker/src/brain_worker/document_delivery.py:182`–`:226` registers the physical DocumentVersion/ContentArtifact from a delivered manifest. The planned importer continues that path. Hence a newly supplied coverage form, endorsement or schedule cannot reach the normal retained-artifact path under its truthful classification. Package evaluation nevertheless requires those member artifacts, and a schedule is usable only after its latest run is COMPLETE (`document-profile-design.yaml:116`–`:120`).
- Why it matters: The plan explains why actual schedule extraction is deferred to F0016, but does not explain how the F0014 package workflow accepts and retains non-extractable received documents now. Using a declarations profile first, relying on old artifacts, or fabricating a completed schedule run would introduce a new intake rule. Synthetic admitted assertion seeding (S0008 Edge Cases) supplies schedule values for proof; it does not specify the physical intake or processing-state transition.
- Repair owner: Architect with PM, Backend and AI Engineer. Define the accepted classification-only/content-only workflow (or an explicit package-runtime limitation), its authorization, artifact/version persistence, outcome and processing state, and end-to-end proof for fresh coverage-form/endorsement/schedule members. Keep F0015/F0016 boundaries explicit.

##### ARCH-002 — High — Member-only package authorization has no rule for an empty package

- Locations: `feature-assembly-plan.md:142` makes `--member` optional and authorizes ingest on every member; `:152` authorizes package read only via `decide(keys=[...])` on all member artifacts; ADR-0085 D6 repeats member-based authorization. S0006 AC7 requires submission authority and no cross-scope mutation; S0007 AC3 requires nonmember/cross-tenant/cross-KB non-disclosing denial.
- Evidence: No minimum member count or empty-package refusal is declared in the story, package design or storage table (`feature-assembly-plan.md:105`–`:118`). The inherited `brain_security.execution.decide` (`engine/packages/brain-security/src/brain_security/execution.py:236`–`:261`) builds decisions only inside its loop over keys and returns an empty list for empty keys; constructing principal context alone does not evaluate a resource grant. The existing `AuthorizationExecution.read` at `:356` requires a primary ResourceKey before dependent reads; the proposed package route has no primary package resource because the plan explicitly adds no resource type/grant.
- Why it matters: Implementers must invent how to authorize initial declaration, recompute and read of an empty package, including the package's tenant/KB ownership and audit. A vacuous "all members allowed" test is insufficient. This is a missing boundary case in the planned authorization design, not a claim that a current F0014 endpoint leaks data (it does not exist yet); explicit overarching cross-scope denial requirements are present.
- Repair owner: Architect + Security, with PM deciding whether empty packages are allowed. Specify either a fail-closed empty-package refusal/minimum member rule or a concrete current-scope authority anchor for empty-package reads/writes. Require nonmember, revoked, cross-scope and empty-key proofs; retain all-member checks for populated packages.

#### Architecture assessment and local criteria

| Criterion | Outcome | Raw F0014 evidence / reason |
|---|---|---|
| BRAIN-AUTHORITY | Pass for planning | ADR-0085 Status, Plan approval and Acceptance sections explicitly separate Proposed status, approved plan direction, later PostgreSQL proof and operator acceptance. ADR-0039/0045 remain Proposed in PRD Risks; ADR-0084 is Accepted. No acceptance inferred from approval tokens. |
| BRAIN-EVIDENCE | Pass for planning | ADR-0085 D3–D5; S0004 AC4/AC7; S0006 AC3/A10. Classification is attributable DECLARED metadata, selections bind release/profile/classification, completeness uses admitted assertions and never writes canonical or negative facts. Actual lineage/proof remains feature work. |
| BRAIN-PARSE-ONCE | Pass with ARCH-001 integration gap | PRD A2/A5/A6 and out-of-scope automatic reinterpretation; S0004 AC5 and S0005 AC6 preserve existing runs. Existing trusted submission reuses accepted physical identity. No reparse is proposed; new non-extractable member intake still needs a rule. |
| BRAIN-TEMPORAL | Pass for planning scope | ADR-0085 D3/D5; S0004 AC4/AC5 and S0006 AC5. Corrections and completeness append recorded-time history, earlier jobs/runs stay pinned; canonical valid-time mutation is excluded. Package policy term is explicit. PM lane separately owns correction/recomputation freshness finding. |
| BRAIN-AUTHORIZATION | Gap, ARCH-002 | ADR-0085 D6, assembly Steps 4/6, S0007 AC3/R6. Existing resource read decisions include tenant/KB, labels, ACLs and current authority; all-member dependency checking is appropriate for populated packages. Empty membership has no decision anchor. Security remains a required implementation reviewer (`feature-assembly-plan.md:228`). |
| BRAIN-EXAMPLES | Planned with explicit delivery ownership | S0008 AC1–AC4, Edge Cases and Interaction Contract; `document-profile-design.yaml` profile/module examples; `vocabulary-module-design.yaml` term definitions; EX-OWN-002 worked/boundary case and examples README package-completeness row; glossary Package completeness. New profile/classification/selection glossary and worked/boundary entries are explicitly owned by S0008 and do not yet purport to be delivered. Proof fixtures are synthetic, outside frozen holdout, run on PostgreSQL by one command. ARCH-001 must make fresh-member reproduction feasible. |

API/schema readiness: Two routes, identity/authentication, ProblemDetails status matrix, response content and contract-bundle publication are specified in assembly Step 6 and S0007; authoring fields/match rules/reason codes are in `document-profile-design.yaml:7`–`:43`. New JSON Schemas and OpenAPI edits are explicitly proposed deliverables, so their absence at those future paths is not counted as a missing raw planning artifact. Existing manifest profile slot is reused; compiler normalization, overlap rejection, module resolution, version immutability and backward-byte compatibility have named checks (assembly Steps 1–3). No additional API/schema finding asserted.

Data/workflow/NFR: Migration outline, composite ownership constraints, append history, classification concurrency and selected-job identity are explicit in Steps 3–5. Package recompute and semantic conflicts are PM-lane findings rather than duplicate Architect findings. Determinism, zero model calls, byte-identical release checks, import timing measurement and >=80% changed-code coverage are explicit; no invented latency SLA required. Existing diagrams and module/package handoffs are usable design context.

KG alignment: Read `planning-mds/kg-source/features/F0014.yaml` directly; dependencies F0004/F0012/F0013, Proposed ADR-0085, capabilities/entities and eight story mappings agree with the raw package. Future code/endpoint/schema bindings at G7 are labelled as predictions and not counted as as-built coverage. No additional KG drift finding from this manual review; root owns validator evidence.

#### PR3 self-review

Verified each finding against exact raw sections and line anchors. Two High issues describe concrete missing integration/authorization rules; no missing build-critical detail is reduced to Low. No claim of an observed endpoint exploit or failed runtime test is made. Reviewed only F0014 and its referenced shared sources. No plan, source, KG, tracker or approval changes made. No assembly-plan requirement imposed: the existing plan is inspected because it contains the current design. Runtime proof results, model execution, UI layouts and later workbench/360 screens are deliberately not required at this planning audit; their deferral is explicit in PRD Scope and S0008. Canonical bitemporal writes, non-GL coverage semantics and OPEN-route activation are excluded by the approved feature scope. Root will combine this lane with PM/Code Reviewer and PR2 validators before PR4.

## Buildability Challenge


Reviewer: Code Reviewer lane, independent raw-artifact inspection. Scope: F0014 only; NEBULA_PRODUCT_ROOT `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`; run `2026-12-17-dc5ddcff`.

#### Judgment and findings

**BRAIN-BUILDABILITY: FAIL pending owning-lane findings.** The handoff supplies substantial implementation and proof direction, but package lifecycle gaps need a planning decision before implementation can faithfully satisfy the intended result. This lane adds no distinct severity-counted finding: the correction/recompute gap is owned by PM-01, and package bootstrap/authorization gaps are owned by the Architect lane. Count each once in the consolidated report.

Independent confirmation of PM-01: `planning-mds/features/F0014-document-profile-model/F0014-S0004-declare-document-classification-at-intake.md:25` permits corrections; S0006's `AC6` at `F0014-S0006-record-expected-versus-received-package-components.md:27` uses the member's declared classification to count received components. `feature-assembly-plan.md:132` records a correction, but its only recompute sources are declaration, member addition, import and manual invocation (`:142`–`:145`, also the closed result `cause` list at `:117`). Reads explicitly do not recompute (`:154`, S0007 AC6 at `F0014-S0007-read-profile-selection-and-package-completeness.md:27`). Correcting an endorsement's identifier or edition can therefore leave the latest recorded COMPLETE result unchanged while it no longer satisfies the expected component. PM/Architect should specify the correction-to-package recompute contract; Backend/AI owners should implement it and QE should prove corrected component matching and preserved historical results. No reinterpretation is needed to recompute metadata.

#### Readiness evidence

Paths in this section are relative to `planning-mds/features/F0014-document-profile-model/` unless stated otherwise.

| Concern | Inspected evidence | Assessment |
|---|---|---|
| Deliverable boundary and ordering | `feature-assembly-plan.md:19` Build Order (seven steps); PRD Scope & Boundaries; all eight story files | One bounded feature with ordered slices: offline authoring/release, persisted declarations/selection, package calculation, reads, proof. Runtime and UI exclusions remain explicit. No arbitrary duration estimate is asserted. |
| Role ownership and handoffs | `feature-assembly-plan.md:190` Scope Breakdown; `:220` Required Role Matrix; `STATUS.md` Required Signoff Roles | Backend, AI, QE, DevOps, Frontend contract delivery, Security and Architect responsibilities are named. No missing build-critical role owner was found. F0015/F0016 consumers are named rather than silently pulled into this implementation. |
| Concrete entry points | `feature-assembly-plan.md:32` Existing Code; `:48` New Files; `:125` Step 4; `:147` Step 6 | Direction includes exact compiler, worker, importer, schema, API and migration paths. Raw existing `neuron/packages/brain-ingestion/src/brain_ingestion/submission.py` confirms the hand-typed extraction pair and source advisory-lock baseline being replaced. |
| Cross-feature prerequisites | PRD Dependencies; each story Dependencies; `GETTING-STARTED.md` Prerequisites | F0004/F0012/F0013 and kernel carry-ins are concrete. Forms-schedule production is explicitly deferred to F0016, with synthetic admitted assertions planned for F0014 proof. Architect findings challenge whether document availability itself has a complete path. |
| Acceptance criteria mapping | All eight stories; `feature-assembly-plan.md:166` Acceptance Criteria to Implementation / Proof Map | S0001 7 ACs → pure profile validation/negative fixtures; S0002 6 → vocabulary/module refusal and byte checks; S0003 7 → release PostgreSQL tests; S0004 7 → declaration/correction/idempotence/concurrency/scope; S0005 7 → selection/lease/importer mismatch; S0006 7 → pure plus PostgreSQL completeness/no-fact proof; S0007 6 → HTTP scope/errors/schema validation; S0008 5 → reproducible case harness, examples, regression and coverage. Total 52 ACs. Mapping is a proposed test plan, not proof of implemented behavior. |
| Test layers and coverage | `feature-assembly-plan.md:61`, `:170`–`:177`, `:202` Integration Checkpoints; S0008 AC5 at `F0014-S0008-prove-profile-cases-and-reproducible-delivery.md:26` | Pure unit, PostgreSQL integration, worker/importer and HTTP contract/security checks are planned; regression tests preserve old runs. At least 80% changed executable-code coverage is explicit. Actual runtime reports will be required in the later feature action. |
| Error handling and security testing | S0004 AC2/3/6/7; S0005 AC3/4/7; S0007 AC3/4; `feature-assembly-plan.md:149` route matrix | Named failure reasons, no-publication mismatch handling and denial/unknown equivalence are testable. Architecture lane challenges empty-package authority. |
| Deployment and reproducibility | `feature-assembly-plan.md:204`, `:207`, `:216` DI Registration; S0008 Interaction Contract | One uv workspace package; existing containers; migration and release `--check` in CI; isolated synthetic PostgreSQL case command. No new model endpoint required. |

#### Risk hotspots for the implementation handoff

Read-only KG risk queries were used as routing aids and checked against raw planned changes. Full command output is retained under this run's `artifacts/diffs/` and `commands.log`.

| Node | Score / band | Signals and implementation follow-up |
|---|---|---|
| `capability:document-profile-selection` | 0 / routine | Planning-only node, no bound implementation files yet; score supplies no assurance about the new implementation. |
| `capability:foundation-ontology-release` | 4 / elevated | Hotspot rank 13, bus-factor flag, 100% primary ownership, coupling to insurance GL/offline contracts/CI. Carry owner acknowledgment into the implementation PR; retain planned release and contract regressions. |
| `capability:semantic-interpretation-run` | 7 / high | Hotspot rank 2, score 0.76, 100% primary ownership, coupling density 1.0. Existing importer and submission are touched by Step 4. Require a reviewer beyond the implementing author and primary-owner acknowledgment at the implementation PR; the plan already requires Code Reviewer, Security and Architect. Include worker pinning, legacy run and assertion-admission regression evidence. |

Risk artifacts: `artifacts/diffs/2026-12-17T22-12-30.271924-05-00-2.txt`, `artifacts/diffs/2026-12-17T22-12-34.670844-05-00-2.txt`, `artifacts/diffs/2026-12-17T22-12-39.037235-05-00-2.txt`. These are advisory pre-build signals. No implementation PR acknowledgment is demanded as an already-existing planning artifact.

#### PR3 self-review and explicit exclusions

All eight raw stories, PRD, STATUS, GETTING-STARTED, both designs, assembly plan and relevant existing submitter/queue code were inspected. Citations above were checked against raw sections or numbered lines. The correction observation is cross-referenced to its PM owner rather than double-counted. No missing build-critical detail has been downgraded to Low.

The nine code-review dimensions were applied to the planning handoff: correctness (lifecycle gap cross-reference), architecture boundaries (existing worker composition and planned files), SOLID (pure evaluator/validator plus separated services), testability (52-AC map), errors (refusal/HTTP matrix), performance (import work measured, no invented latency promise), naming (stable explicit schema/profile IDs), AC coverage (map above), and over/under-engineering (bounded seven-step slices; no additional framework demanded). Source quality/lint/PR-size and actual runtime coverage execution are excluded because this action reviews a plan with no runtime diff. Component, visual and screen E2E checks are excluded because no UI is introduced; contract delivery and API tests remain applicable. PR2 validators are root-orchestrator owned. This lane ran no tests, repaired no artifacts and did not treat prior approval tokens as readiness evidence.

## Validation Evidence

| Check | Exit | Summary | Evidence |
|---|---|---|---|
| Planning approvals | 0 | One current base-run-only F0014 planning approval; no active rework or invalid explicit supersession. | [artifacts/test-results/pr2-01.md](artifacts/test-results/pr2-01.md) |
| Stories | 0 | F0014 story validation completed successfully. | [artifacts/test-results/pr2-02.md](artifacts/test-results/pr2-02.md) |
| Trackers | 0 | Required tracker validation completed successfully against the bound product. | [artifacts/test-results/pr2-03.md](artifacts/test-results/pr2-03.md) |
| KG integrity | 0 | Read-only KG integrity validation completed successfully. | [artifacts/test-results/pr2-04.md](artifacts/test-results/pr2-04.md) |
| KG drift | 0 | Read-only KG drift check completed successfully. | [artifacts/test-results/pr2-05.md](artifacts/test-results/pr2-05.md) |
| Templates | 0 | Framework template validation completed successfully. | [artifacts/test-results/pr2-06.md](artifacts/test-results/pr2-06.md) |
| Product plan-readiness | 0 | Declared structural plan-readiness check passed with no findings. | [artifacts/test-results/pr2-07.md](artifacts/test-results/pr2-07.md) |

All six framework operations ran in order through run-gate.py PR2, followed by the required product check. No checks skipped. Structural passes do not resolve the four semantic/design findings. Planning approval history is valid; approval tokens were not used as evidence of design adequacy.

PR3: all three reviewers verified exact citations and exclusions in their role artifacts. PR4 policy output: [severity result](artifacts/diffs/2026-12-17T22-15-10.755674-05-00-2.txt). Driver PR4 completion: [gate-state.json](gate-state.json). Procedural gate completion does not mean unconditional plan approval. No risk acceptance was requested or recorded in this audit.

## Artifact Trace

See [artifact-trace.md](artifact-trace.md), [action-context.md](action-context.md), [commands.log](commands.log), [lifecycle-gates.log](lifecycle-gates.log) and the role artifacts under artifacts/. All role text above is incorporated verbatim apart from heading depth. Current raw plan artifacts override KG mappings and prior approval labels.
