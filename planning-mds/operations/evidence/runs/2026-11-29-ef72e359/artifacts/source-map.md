# Second-review source map

Canonical product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Framework: `/home/gajap/uSandbox/repos/nebula/nebula-agents`. Scope: full current F0010 planning package and necessary dependency interfaces. No DIFF_RANGE supplied.

| Source | Review use |
|---|---|
| `planning-mds/features/F0010-change-and-retraction-semantics/**` | All 16 current files, including six raw stories/42 ACs, PRD, STATUS, README, GETTING-STARTED, personas, worked examples, acceptance checklist, existing assembly plan, inventory and new contract-examples.json. Requirements and handoff evidence; assembly plan not required as a plan deliverable. |
| `planning-mds/architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md` | Updated reason selection and corrected-decision checks (D1/D2), reason guard (D3), temporal kinds (D3a), source closure (D4a), audit requirements (D5), policy contract (D8) and future proof gates. |
| `planning-mds/schemas/change-reason-policy-v1.schema.json` | New seven-row eligibility/refusal-code/evaluation-case shape; constrained inputs for ETERNAL equal/changed outcomes. |
| `planning-mds/schemas/{lifecycle-event-v1,change-history-result-v1}.schema.json` | Existing new-feature design payloads and completeness/lifecycle effects. |
| ADR-0078, ADR-0081, ADR-0080; related change/review/provenance ADRs and schemas | Accepted temporal/source authority, shipped ETERNAL semantics and explicit F0010 correction handoff; proposed versus accepted status. Dependency/interface inspection only. |
| `engine/packages/brain-temporal/src/brain_temporal/commit.py` | Actual `_same_answer`, `_canonical_value`, `_commit_eternal`, branch ordering and safe unchanged-answer behavior. Existing code supplies dependency evidence, not an F0010 implementation verdict. |
| `engine/packages/brain-persistence/src/brain_persistence/assertions.py` | Actual reviewed assertion/evidence eligibility and scope checks; absence of successor payload input in source-admission method relevant to H-AR3. |
| `engine/packages/brain-domain/src/brain_domain/review.py` and related assertion/review contracts | Corrected assertion and decision carriers; current decision-to-successor content binding requirements. |
| Ordinary `routes/facts.py`, provenance service and security execution facade | Source-authorized attestation, source-closure hook integration, mandatory durable AuthX audit. |
| `planning-mds/BLUEPRINT.md`, `.nebula-project.yaml`, `.agentignore`, `docs/agent-instructions.md`, `docs/plan-review-checklist.md` | Required product context/authority, role ownership, security baselines and check declaration. Loader output preserved at `artifacts/product-context.txt`; declared document contents unchanged from first review (`artifacts/context-change.diff`). |
| `planning-mds/features/{REGISTRY,ROADMAP,STORY-INDEX,TRACKER-GOVERNANCE}.md` | Exact target path/status, current six-story inventory and sequencing/signoff governance. |
| `planning-mds/domain/glossary.md`, `planning-mds/examples/README.md`, F0010 worked examples | Definition, worked/boundary cases, ownership links and synthetic design labels; no runtime-observation claims. |
| `planning-mds/kg-source/features/F0010.yaml`, exact lookup | Exact path, planned state and new policy-schema routing. Raw artifacts override KG mappings. |
| `planning-mds/operations/evidence/runs/2026-11-29-af9f9bb4/plan-review-report.md` | Prior five High/one Medium findings as reassessment list; never authority for current readiness. Old review preserved unchanged. |
| `planning-mds/operations/evidence/runs/2026-11-29-e0dafb48/{evidence-manifest.json,gate-state.json,gate-decisions.md}` | Current linked rework approval/supersession and raw current-versus-attested evidence hash inspection. Exact targeted archive reads authorized by this review. |
| Framework `agents/scripts/{approve-plan.py,check-plan-approvals.py}` | Current G5 hash verification versus the narrower cardinality/rework/supersession history validator. Approval publisher was read, not executed. |
| Framework ROUTER, agent map, AGENT-USE, PROJECT-EXTENSIONS, plan-review/plan/feature action docs and role SKILLs | Retained action/ownership contract; explicit current project context loaded before action work. Three independent lanes, read-only boundaries and required PR0–PR4 sequence. |

Role-owned outputs and counts appear in `artifacts/product-readiness.md`, `artifacts/architecture-readiness.md`, and `artifacts/buildability-challenge.md`. Each contains current raw citations, closure evidence for its prior findings, justified exclusions and PR3 self-review. H-PM3's actual approval comparison is preserved at `artifacts/pm/approval-integrity.json`; Code Reviewer risk output remains under its own artifacts directory.

`artifacts/review-input-hashes.json` captures 37 existing review inputs. `artifacts/prior-input-comparison.json` identifies selected-source changes since the first review without inventing a Git diff range. Runtime test/coverage/migration and installed contract generation remain future feature-action proof. No UI/model behavior or public endpoint is introduced by this scope. Reviewers did not require completed runtime proof, edit a plan/source/KG/tracker/approval, create feature evidence, or alter earlier evidence runs.

The new review uses a base run only, with no evidence-manifest.json or feature latest-run pointer. Every shell command is logged; five bootstrap records transparently identify delayed capture in `artifacts/bootstrap-telemetry.md`. Required gate evidence and final policy output are recorded in this run.
