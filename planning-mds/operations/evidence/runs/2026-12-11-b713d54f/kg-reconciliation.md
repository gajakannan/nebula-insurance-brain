# Knowledge-Graph Reconciliation — F0013-insurance-core-gl-ontology run 2026-12-11-b713d54f

## Scope

Feature: F0013. Date: 2026-12-12. Reviewer: Codex / Architect (read agents/architect/SKILL.md at this gate). Verdict: PASS. G4 operator approval, G5 signoff and G6 candidate validation precede this work.

## Binding Delta

The approved assembly plan's G0 Knowledge-Graph Binding Plan is the baseline. Existing runtime/contract/predicate bindings cover all modified source; cohesive implementation and proof paths below bind the new surfaces. No feature-folder paths that relocate at archive are added.

| Capability / node | Stable implementation binding | G0-declared? | Action |
|---|---|---|---|
| capability:insurance-gl-ontology-release | ontology/modules/insurance-core/**; ontology/modules/general-liability/**; ontology/releases/insurance-gl/** | Yes | Added f0013.yaml content globs |
| capability:insurance-gl-ontology-release | F0013 ontology, factslot and PostgreSQL test globs; CI gate workflow | Yes | Added focused test/CI bindings |
| capability:semantic-example-validation | scripts/validation/*insurance_gl*.py; tests/test_f0013_*.py; stable production-IRI fixture trees | Yes, exact helper paths emerged during build | Extended existing commercial-pc-example.yaml node binding |
| capability:durable-authorization-decisions | existing ontology service helper | Security review discovery | Co-bound protected helper to the authorization capability, preserving the existing foundation capability binding |
| foundation release, recorded predicate registry, factslot identity, typed answer, offline contracts | Existing bindings on changed engine, schema, generated and contract tooling paths | Yes | Confirmed existing coverage, no duplicate ownership redefinition |

New paths were made visible to Git's file inventory with intent-to-add so directory globs expand before a delivery commit; no commit or merge was made.

## Canonical Nodes

None introduced; reuses existing semantics. The planned insurance-gl capability is now affirmed against the implemented release and observed proofs. Its notes and the existing teaching-example capability notes capture recorded-release basis ownership, exact money compatibility, role separation, contextual minima/identifier/currency boundaries and archive-safe logical story references. ADR-0084 remains Proposed. Generated projections were produced only by compile.py and the symbol/decision generators, never edited by hand.

## Validator Results

| Check | Command | Result |
|---|---|---|
| Projection compile | python3 scripts/kg/compile.py | PASS, exit 0, ordered G7 |
| Symbol and decision regeneration/check | python3 scripts/kg/validate.py --regenerate-symbols --check-symbols --regenerate-decisions --check-decisions | PASS, exit 0, ordered G7 |
| Drift | python3 scripts/kg/validate.py --check-drift | PASS, exit 0, ordered G7 |
| Actual source reconciliation | reconcile.py with explicit base/head, G0 plan snapshot and F0013 | PASS, exit 0; no unresolved source |
| Authorization caller lookup | lookup.py --callers-only AuthorizationExecution.mutate symbol ID | PASS; ontology-release-service.run now appears |

Raw ordered receipt: artifacts/g7-gate.log. Fresh caller receipt: artifacts/g7-auth-mutator-callers.json. No coverage-report.yaml generation occurred at G7; that path-sensitive work is deferred until the G8 archive move.

## F0010 Changed-Path Inventory

Base: 9cf9de4f817e4d1bdc415dae4f341492314fcfc0. Head: WORKTREE. G0 snapshot: artifacts/pre-build-graph.json, confidence recorded-pre-build. Machine-readable result: artifacts/kg-reconciliation.json. All 23 changed source paths are bound; no exemptions, unresolved source or deletion/rename cleanup is needed. Source roots/suffixes and graph fingerprint are in the receipt.

Planning recall is 1.0 (100%): all 15 existing source files modified were included in the recorded pre-build slice; missed files: none. Eight new source/test surfaces gained verified bindings. Initial unresolved-path diagnostics remain in artifacts/kg-reconciliation-initial.json.

## Handoff To Closeout

The semantic graph is green for PM verification. F0013-SEC-02's missing caller trace is repaired without runtime code changes. PM owns feature status/path/tracker edits and the archive move, followed by compile and path-sensitive coverage generation. No final approval publication has occurred here. The independent code review's risk/hotspot/owner-concentration assessment and additional security review remain applicable; existing development-tool maintenance recommendation F0013-SEC-01 is the owned deferred item.
