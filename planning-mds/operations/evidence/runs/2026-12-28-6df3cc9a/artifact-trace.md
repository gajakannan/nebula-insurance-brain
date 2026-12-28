# Artifact Trace — F0018 plan-review 2026-12-28-6df3cc9a

## Artifacts Read

- Framework: ROUTER.md, PROJECT-EXTENSIONS.md and plan-review.md in full; AGENT-USE.md (first 150 lines) and agent-map.yaml (first 200 lines plus the boundary rules); targeted sections of plan.md, feature.md, AGENT-OPS.md and the code-reviewer SKILL; section headings only of the product-manager and architect SKILLs. No role reference files were loaded.
- Product instructions: BLUEPRINT.md (opening, F0018 entries and searches, not every section), docs/agent-instructions.md, docs/plan-review-checklist.md, .nebula-project.yaml.
- F0018 folder: every file. contract-examples.json was read in part (about the first half); the product check validates it as a whole.
- Contracts: the nine new or changed schemas, lifecycle-event-v1, canonical-commit-response, brain-commit-events.yaml and the commitFact section of brain-api.yaml.
- ADRs: 0086 in full; decision sections of 0038, 0041, 0042 and 0043; targeted sections of 0078 and 0083.
- Security: authorization-review.md (first 40 lines) and F0018 references in the other files.
- Trackers and KG: REGISTRY, ROADMAP and STORY-INDEX entries for F0018, its feature shard and bindings.
- Shipped code, only to test plan claims: authorization execution, facts route, commit service, outbox and projector, job queue, repositories, models, review domain, ontology runtime, neuron worker CLI, integrity sweep, submission connections, and migration table definitions.
- Plan run 2026-12-27-ac7e0cbd: gate decisions, action context, and a search of its artifact trace. Plan-review run 2026-12-17-dc5ddcff was used as a format example only.

## Artifacts Created Or Updated

- This run folder only: README, action-context, artifact-trace, gate-decisions, plan-review-report, commands.log, lifecycle-gates.log, gate-state.json and artifacts/project-checks/.

## Generated Evidence

- artifacts/project-checks/: raw output of the plan-readiness check.

## Omissions And Waivers

- No validator skipped and no waiver granted.
- The lanes were not run in parallel by separate agents.
- commands.log lists setup, validation and policy commands. Setup entries were added after the fact, so their timestamps are capture times. Ad hoc file reads and searches (cat, sed, grep, git grep) were not logged individually, which is a gap against the telemetry rule.

## Run Environment

- Absolute cwd: /home/gajap/uSandbox/repos/nebula/nebula-agents — framework checkout, separate from the product.
- Absolute cwd: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain — bound product root.
