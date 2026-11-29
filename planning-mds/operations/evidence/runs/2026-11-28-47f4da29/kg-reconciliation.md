# Knowledge-Graph Reconciliation — F0021 run 2026-11-28-47f4da29

Reviewer: Claude (Sonnet 5.5) / Architect
Date: 2026-11-28

Result: PASS

## G0 prediction vs as-built

The plan predicted bindings for the planned capabilities `browser-session-bff`, `credential-rejection-throttle` and `shell-route-seam`, a new migration node for revision 0018, and the existing `credential-verification-and-principal-resolution` and `evidence-review-round-trip` nodes keeping their shared files. That held. No new canonical semantic emerged beyond the migration node; the three schema nodes (`browser-session-v1`, `active-knowledge-base-update-v1`, `logout-result-v1`) were already in the planning graph and are now backed by the installed contract bundle.

## Binding Delta

| Node | Shard | Paths bound (code and config only, stable across the archive move) |
|---|---|---|
| `capability:browser-session-bff` | `kg-source/bindings/f0021.yaml` (new) | `brain_security/bff/*`, `browser_session_models.py`, `browser_sessions.py`, `brain_api/{bff,bff_pages,renewal,experience}.py`, `routes/{auth,session}.py`, `config/experience-*.yaml`, the dev blueprint, shell `api/` and `session/` modules and session components/pages, the e2e composition and seed, backend and shell tests, Playwright specs |
| `capability:credential-rejection-throttle` | `bindings/f0021.yaml` | `credential_throttle.py`, `test_credential_throttle_store.py` |
| `capability:shell-route-seam` | `bindings/f0021.yaml` | `main.tsx`, `shell/App.tsx`, `router.tsx`, `routes/*`, `Frame.tsx`, `ReviewPanelRoute.tsx`, the budget script, `playwright.config.ts`, `frame.test.tsx`, `a11y.spec.ts` |
| `migration:f0021-browser-sessions` (new node `nodes/migrations/f0021-browser-sessions.yaml`) | `bindings/f0021.yaml` | `0018_f0021_browser_sessions.py`, `test_browser_session_migration.py` |
| `capability:evidence-review-round-trip` | `bindings/f0001.yaml` | binding path moved to `experience/src/features/review-panel/**` (the panel was rehosted) |

Shared files keep their existing bindings: `deps.py`, `config.py`, `errors.py`, `app.py`, `security_headers.py` (API), `brain_domain/authx.py`, `brain_security/verification.py`, `brain_persistence/{models,authx}.py`.

## Canonical Nodes

Updated through `kg-source/**` only; no generated file was edited by hand. The three capability notes changed from "Proposed" to implemented in this run (ADR-0051 and ADR-0082 remain Proposed); the throttle note records that `csrf_rejected` and `ambiguous_credentials` count. `capability:browser-session-bff` relates to the new migration node. The feature shard `kg-source/features/F0021.yaml` (status, notes) is updated by the PM at G8.

## Validator Results

| Command | Result | Artifact |
|---|---|---|
| `scripts/kg/compile.py` | wrote canonical-nodes, feature-mappings, code-index, solution-ontology and the tracker regions | [g7-compile.txt](artifacts/kg/g7-compile.txt) |
| `validate.py --regenerate-symbols --check-symbols --regenerate-decisions --check-decisions` | PASS | [g7-validate-symbols.txt](artifacts/kg/g7-validate-symbols.txt) |
| `validate.py --check-drift` | PASS | [g7-drift.txt](artifacts/kg/g7-drift.txt) |

New files were staged (`git add`, not committed) before validation because KG patterns resolve through the git index.

## Handoff to Closeout

The PM verifies this graph at the `archive-move` checkpoint, updates the F0021 feature shard and trackers, and runs `--write-coverage-report` only after the move.
