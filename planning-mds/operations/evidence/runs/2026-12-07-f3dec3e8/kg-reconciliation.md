# F0010 remediation knowledge-graph reconciliation

Role: Architect. Reviewer: Codex. Date: 2026-12-07.
Result: PASS

## Binding Delta

Authored f0010 bindings add brain-contracts lifecycle validator and relocated tests, new v2 schema, actual provenance history unit tests and new historical-review linkage integration test. Existing commit/repository/history/policy surfaces stay on their canonical nodes. No source path is fabricated from a future plan.

## Canonical Nodes

Existing change-reason-governance, change-history-reader and lifecycle-event-vocabulary are retained. New schema:change-history-result-v2 is related to immutable v1 and the history reader; feature mappings and inventory carry both versions. Stale ADR notes now point at actual original/remediation proofs with explicit operator acceptance of ADR-0083 recorded on 2026-12-07. F0018 receiving obligations are in its README. No new business capability is invented.

## Validator Results

Compile and source/symbol/decision validation pass. Final index has 7316 Python symbols on bound nodes and 38 WHY decisions. Warm regeneration exposed seven cached cross-node caller references after changed files were rebound; cold `symbols.py --force` repaired them with zero unresolved caller/callee targets (artifacts/kg-cold-resolution.json). No generator code change. TypeScript extractor is unavailable in this product environment; baseline index likewise contains no TypeScript symbols, and this change adds JSON assets rather than TypeScript executable code. This limitation does not substitute for missing Python bindings.

Source projections, story index and structural trackers are refreshed. `artifacts/tracker-structure.txt` checks structure with feature-evidence explicitly skipped, as a pre-approval checkpoint; full G6 evidence and tracker validation subsequently passed after operator approval; it is not represented as a full completion validator. Current G6 evidence and tracker validation pass separately. Final coverage freshness/plain graph checks are in lifecycle-gates.log. Story validation passes with existing heuristic warnings (prose edge-case/audit detection), whose actual sections contain the required boundaries; no behavior is rewritten to appease those keyword heuristics.

## Handoff to Closeout

Graph/source state is prepared and verified while the archived path stays stable. Operator G4 approval and separate ADR-0083 acceptance are recorded in operator-approval.md. G7 reconciles the accepted metadata with the as-built graph; G8 must preserve patch-prior-manifest before latest-run publication. The archive path remains stable and no second archive move is needed.
