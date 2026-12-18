# Buildability Challenge

Reviewer: Code Reviewer lane, independent raw-artifact inspection. Scope: F0014 only; NEBULA_PRODUCT_ROOT `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`; run `2026-12-17-dc5ddcff`.

## Judgment and findings

**BRAIN-BUILDABILITY: FAIL pending owning-lane findings.** The handoff supplies substantial implementation and proof direction, but package lifecycle gaps need a planning decision before implementation can faithfully satisfy the intended result. This lane adds no distinct severity-counted finding: the correction/recompute gap is owned by PM-01, and package bootstrap/authorization gaps are owned by the Architect lane. Count each once in the consolidated report.

Independent confirmation of PM-01: `planning-mds/features/F0014-document-profile-model/F0014-S0004-declare-document-classification-at-intake.md:25` permits corrections; S0006's `AC6` at `F0014-S0006-record-expected-versus-received-package-components.md:27` uses the member's declared classification to count received components. `feature-assembly-plan.md:132` records a correction, but its only recompute sources are declaration, member addition, import and manual invocation (`:142`–`:145`, also the closed result `cause` list at `:117`). Reads explicitly do not recompute (`:154`, S0007 AC6 at `F0014-S0007-read-profile-selection-and-package-completeness.md:27`). Correcting an endorsement's identifier or edition can therefore leave the latest recorded COMPLETE result unchanged while it no longer satisfies the expected component. PM/Architect should specify the correction-to-package recompute contract; Backend/AI owners should implement it and QE should prove corrected component matching and preserved historical results. No reinterpretation is needed to recompute metadata.

## Readiness evidence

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

## Risk hotspots for the implementation handoff

Read-only KG risk queries were used as routing aids and checked against raw planned changes. Full command output is retained under this run's `artifacts/diffs/` and `commands.log`.

| Node | Score / band | Signals and implementation follow-up |
|---|---|---|
| `capability:document-profile-selection` | 0 / routine | Planning-only node, no bound implementation files yet; score supplies no assurance about the new implementation. |
| `capability:foundation-ontology-release` | 4 / elevated | Hotspot rank 13, bus-factor flag, 100% primary ownership, coupling to insurance GL/offline contracts/CI. Carry owner acknowledgment into the implementation PR; retain planned release and contract regressions. |
| `capability:semantic-interpretation-run` | 7 / high | Hotspot rank 2, score 0.76, 100% primary ownership, coupling density 1.0. Existing importer and submission are touched by Step 4. Require a reviewer beyond the implementing author and primary-owner acknowledgment at the implementation PR; the plan already requires Code Reviewer, Security and Architect. Include worker pinning, legacy run and assertion-admission regression evidence. |

Risk artifacts: `artifacts/diffs/2026-12-17T22-12-30.271924-05-00-2.txt`, `artifacts/diffs/2026-12-17T22-12-34.670844-05-00-2.txt`, `artifacts/diffs/2026-12-17T22-12-39.037235-05-00-2.txt`. These are advisory pre-build signals. No implementation PR acknowledgment is demanded as an already-existing planning artifact.

## PR3 self-review and explicit exclusions

All eight raw stories, PRD, STATUS, GETTING-STARTED, both designs, assembly plan and relevant existing submitter/queue code were inspected. Citations above were checked against raw sections or numbered lines. The correction observation is cross-referenced to its PM owner rather than double-counted. No missing build-critical detail has been downgraded to Low.

The nine code-review dimensions were applied to the planning handoff: correctness (lifecycle gap cross-reference), architecture boundaries (existing worker composition and planned files), SOLID (pure evaluator/validator plus separated services), testability (52-AC map), errors (refusal/HTTP matrix), performance (import work measured, no invented latency promise), naming (stable explicit schema/profile IDs), AC coverage (map above), and over/under-engineering (bounded seven-step slices; no additional framework demanded). Source quality/lint/PR-size and actual runtime coverage execution are excluded because this action reviews a plan with no runtime diff. Component, visual and screen E2E checks are excluded because no UI is introduced; contract delivery and API tests remain applicable. PR2 validators are root-orchestrator owned. This lane ran no tests, repaired no artifacts and did not treat prior approval tokens as readiness evidence.
