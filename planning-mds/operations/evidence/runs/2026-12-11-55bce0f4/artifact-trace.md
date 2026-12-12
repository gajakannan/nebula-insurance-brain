# Artifact Trace — F0013-insurance-core-gl-ontology run 2026-12-11-55bce0f4 (Phase B rework)

## Artifacts Read

- Plan-audit findings (operator-supplied review, 2026-12-12)
- `engine/packages/brain-factslots/src/brain_factslots/answers.py` (`FactAnswerPolicy`), `ports.py` (`StoredSlot`, `FactSlotStore`), `engine/packages/brain-domain/src/brain_domain/fact_answers.py` (`AnswerReason`), `engine/migrations/versions/0012_f0007_factslot_identity.py` (`fact_slot_qualifier`), `brain-api.openapi.json` (answer reasons)
- `planning-mds/kg-source/nodes/capabilities/typed-fact-answer.yaml`, `offline-contract-bundle.yaml`
- Run `2026-12-11-f7db6927` manifest and artifacts; F0010 rework manifest `2026-11-29-ca0d0b42` (template precedent)

## Retrieval receipts (query-first)

| Receipt | Captured (UTC) | Fingerprint | Result |
|---|---|---|---|
| `artifacts/retrieval/lookup-routing-F0013-fresh-bounded.json` | 2026-12-12T00:49:57Z | `b3485ff4444135f3c4552afe7f7c5a5a544d74a3d80f3e1a5e04a53559fe6ec3` | Default budget: `complete: false`, status partial; omitted routes 100, symbols 526; continuation offered; binding gaps 0 |
| `artifacts/retrieval/lookup-routing-F0013-fresh-complete.json` | 2026-12-12T00:50:42Z | same | `--max-items 1000 --max-output-bytes 1048576`: complete; 114 routes, 47 source refs; nothing omitted; binding gaps 0 |

Both were captured at product commit `e252b6b` before any rework edit. The original run's recovered receipt (fingerprint `2c291d89…6f5b4`, 46 routes, 22 source refs) is in that run's `artifacts/retrieval/`.

Post-edit observation (2026-12-12T01:00Z, after G4): with `capability:typed-fact-answer` mapped, `lookup.py F0013 --view routing --max-items 2000 --max-output-bytes 1048576` returns all 193 routes and all source refs with zero binding gaps, but `complete: false` because 2,623 code symbols exceed the item cap. Symbol detail should be queried per capability (`--node`); this is a size limit, not a mapping gap.

## Artifacts Created Or Updated

- `planning-mds/architecture/decisions/ADR-0084-…md` — D3 enforcement boundaries, Consequences, Acceptance
- `planning-mds/features/F0013-insurance-core-gl-ontology/feature-assembly-plan.md` — Existing Code rows, Step 1/5 regression tests, risks, R4
- `planning-mds/features/F0013-insurance-core-gl-ontology/F0013-S0004-register-qualified-gl-money-predicates.md` — AC3 (R4)
- `planning-mds/kg-source/features/F0013.yaml`, `nodes/adrs/adrs.yaml`, `nodes/capabilities/insurance-gl-ontology-release.yaml` — capability scope
- Run `2026-12-11-f7db6927`: `evidence-manifest.json`, `artifact-trace.md`, `README.md`, `artifacts/retrieval/lookup-routing-F0013-original.json`, `artifacts/diffs/changed-files.txt` (its `gate-decisions.md` is untouched)
- Status lines in STATUS, assembly plan, README, PRD, ADR, BLUEPRINT §3.3/§4.21 at approval

## Omissions And Waivers

- `token-usage.json` — not captured (see manifest `omissions`).
- No feature evidence package; no role reports; `validate-feature-evidence.py` not run.
