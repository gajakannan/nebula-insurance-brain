# Review source map

All paths below are relative to the canonical product root `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain` unless marked framework. Raw artifacts govern findings; KG output supplies routing context only.

| Source | Inspection and use |
|---|---|
| `planning-mds/features/F0010-change-and-retraction-semantics/**` | All 15 files, including six stories and 39 ACs, PRD, personas, worked examples, inventory, status, README, getting started, acceptance checklist and existing assembly plan. Each reviewer independently inspected the raw package. |
| `planning-mds/BLUEPRINT.md` | Product instructions, authority/process, package ownership, security obligations, F0010 option-A retraction requirement and dependency sequencing. |
| `docs/agent-instructions.md`, `docs/plan-review-checklist.md`, `.nebula-project.yaml`, `.agentignore` | Required product context/checks and retrieval boundaries; complete loader output in `artifacts/product-context.txt`. |
| `planning-mds/features/{REGISTRY,ROADMAP,STORY-INDEX,TRACKER-GOVERNANCE}.md` | Target routing, Planned status, six-story population, dependency sequencing, governance and signoff requirements. |
| `planning-mds/architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md` | Reason vocabulary, review validation, same-range guard, copied attestation, history read, CHECK migration, lifecycle effects, proof gates. |
| `planning-mds/architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md` | Accepted temporal invariants, D4 source-authorized attestation, D8 guard and D9 reads; new ADR remains Proposed. |
| `planning-mds/architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md`, D7 | Existing F0012 ETERNAL semantics and explicit correction handoff to F0010. |
| ADR-0009, ADR-0043, ADR-0044, ADR-0053, ADR-0077, ADR-0079, ADR-0080 | Related change/lifecycle/review/authority/contract/provenance constraints, inspected as needed within the target's interface boundary. |
| `planning-mds/architecture/SOLUTION-PATTERNS.md`, `planning-mds/security/authorization-review.md` | Protected-read audit and current-resource authority requirements. |
| `planning-mds/schemas/{lifecycle-event-v1,change-history-result-v1,canonical-commit-request,fact-temporal-v1,fact-version-read-v1}.schema.json` and target inventory | Design payload shape, unchanged commit wire contract, future F0011 adoption, and typed temporal/history output. |
| `planning-mds/domain/glossary.md`, `planning-mds/examples/README.md`, target worked examples | Reason definitions, concept/example ownership, synthetic design labels, missing-state selection boundary. |
| `planning-mds/kg-source/features/F0010.yaml`, `artifacts/lookup-F0010.txt` | Exact routing to feature:F0010 and mapped nodes/dependencies; no KG mapping overrides raw planning/code evidence. |
| `engine/packages/brain-temporal/src/brain_temporal/commit.py` | Existing identity-v1 ETERNAL dispatch, unchanged conflict refusal and explicit F0010 correction handoff. |
| `engine/packages/brain-provenance/src/brain_provenance/service.py`, `engine/packages/brain-security/src/brain_security/execution.py` | Existing protected-read facade and durable authorization audit writes. |
| `engine/apps/api/src/brain_api/routes/facts.py` | Existing ordinary fact-read source dependency discovery for source-derived attestation; OPEN predecessor scenario in H-AR2. |
| `planning-mds/operations/evidence/runs/2026-11-29-010bdb00/{evidence-manifest.json,gate-decisions.md,artifact-trace.md}` | Exact linked prior planning package only: Phase A/B approval distinction and explicit reconciliations/dependency evidence. Prior approval never stands in for raw adequacy. |
| Framework `agents/{ROUTER.md,agent-map.yaml,docs/AGENT-USE.md,docs/PROJECT-EXTENSIONS.md,actions/plan-review.md,actions/plan.md,actions/feature.md}` and role SKILLs | Action order, strict role ownership, read-only scope, required checks and subsequent repair lifecycle. |

Role ownership and independent outputs:

- Product Manager: `artifacts/product-readiness.md` (H-PM1, H-PM2, M-PM1).
- Architect: `artifacts/architecture-readiness.md` (H-AR1, H-AR2).
- Code Reviewer: `artifacts/buildability-challenge.md` (BC-01); risk evidence under `artifacts/code-reviewer/`.

Every finding includes exact file/line or section citations and a repair owner in its owning section. Cross-lane references are not additional findings. Each reviewer supplies PR3 citation and exclusion verification. UI, model execution, completed implementation tests/coverage, and PR-specific diff analysis are excluded with reasons in the role reports. Related features were inspected only for F0010 dependencies and impact; their plans were not separately audited or edited.

`artifacts/review-input-hashes.json` records selected existing source hashes for this review state. Command telemetry is append-only in `commands.log`; the small bootstrap batch transparently records delayed capture in `artifacts/bootstrap-telemetry.md`. This run creates no evidence manifest or feature pointer. All writes stay in this base run; no plan, source, KG, tracker, approval history or feature evidence was repaired.
