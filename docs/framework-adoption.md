# Framework adoption

Product instructions and review checks are declared in the repository-root `.nebula-project.yaml`.

- [Agent instructions](agent-instructions.md) describe local working conventions.
- [Plan review checklist](plan-review-checklist.md) names the Brain-specific review criteria and their governing sources.
- [Adoption plan](../planning-mds/framework-adoption-plan.md) records the design and rollout work.
- `scripts/validation/validate_plan_readiness.py` checks planning structure and returns a failing exit code for failed checks. It does not certify architectural adequacy or regulatory compliance.

The framework's `BOUNDARY-POLICY.md` governs the separation of reusable framework content and product content. Insurance requirements and authorization policy remain in this product's blueprint, architecture, and security artifacts.

Instruction discovery requires an explicitly selected product root. Required local checks run at the framework's declared `plan-review` PR2 extension point, before readiness is recorded. Native host hook configuration is optional; it is not the source of product policy.

## Rollout status

Rollout is complete, and the Brain-side deliverables were re-verified and closed out as F0064 (see the [feature registry](../planning-mds/features/REGISTRY.md); plan run `2026-11-10-819c4124`, feature run `2026-11-14-3325803a`). The framework extension change was published as `nebula-agents` PR #91 and squash-merged to its `main` on 2026-09-07 as `c218bf1776f509a30f71967a1ee79879caa9a000`. That revision carries `agents/scripts/project_checks.py` and `agents/scripts/project_context.py`, so the checks declared in `.nebula-project.yaml` run through the shared executor rather than only as standalone scripts.

The pin has since advanced. The current pin is `45c74111d7568f82ec0d806151d12e867f3883dd` (2026-12-27), and both places name it: the `ref:` in `.github/workflows/ci-gates.yml` and the framework binding in `planning-mds/BLUEPRINT.md` section 0. BLUEPRINT section 0 is authoritative for the current value. Advance the two together. CI has an explicit compatibility gate that fails closed at a revision without project-extension support instead of silently skipping required checks.

Pin advance 2026-12-17: `a86b389` → `d9bb977` (nebula-agents PRs #106–#108), made in Brain PR #88. #108 makes the repo-wide feature-evidence audit check a sealed run's KG reconciliation receipt (archived feature, approved manifest) for integrity rather than re-deriving it against the current graph. Without it, archived F0013's closeout receipt failed `framework-validators` on the first later PR that changed the graph. #107 (code-reviewer scan arguments) and #106 (docs) are not used by Brain CI. No `scripts/kg` change, so the KG tooling adoption record and divergences below are unchanged. Every `framework-validators` step passed locally at the new pin on the F0014 branch.

Pin advance 2026-12-26: `d9bb977` → `a6eff51` (nebula-agents PRs #109–#111). #109 and #110 are F0011 planning documents. #111 adds governed exploration; its `scripts/kg` changes were adopted in Brain PR #92 and are recorded under "Governed exploration adoption" below. The validators and project-check scripts Brain CI runs from the framework are unchanged between the two pins.

Pin advance 2026-12-27: `a6eff51` → `0fb6a97` (nebula-agents PR #112), which fixes three defects in governed exploration. See "Review fixes" below. The validators and project-check scripts Brain CI runs from the framework are unchanged between the two pins.

The Brain adoption candidate was published as PR #1 from `codex/brain-project-adoption-20260907` and merged on 2026-09-07. Local validation continues to work independently of the framework checkout.

Native host adapters and the native cockpit are an explicit non-goal (F0064 G1 decision 2, 2026-11-10); the cockpit does not propagate a separate product selection. Use the shared CLI with explicit root arguments. Structural check results do not replace a PR0–PR4 review or amend the approved F0001 runtime scope.

Git itself reports the local changes. For a source-control UI, select this repository as the project root, or open `nebula.code-workspace` in an editor that supports VS Code multi-root workspaces. The parent `nebula/` is not a Git repository. This clone's `.githooks` and `merge.ours` driver are configured; each new clone needs the setup commands in CONTRIBUTING.

### Publication record — 2026-09-07

The framework changes were prepared on `codex/project-extensions-20260907` (local commit `9a68f7a9c6ba9a0b13d2b5814e06b7fed055e836`). Git transport was unavailable in the authoring session, so publication was deferred rather than abandoned; it was subsequently completed from an environment with working transport. `nebula-agents` PR #91 merged that branch to `main` as `c218bf1776f509a30f71967a1ee79879caa9a000`, and Brain PR #1 merged `codex/brain-project-adoption-20260907` to this repository's `main`. The unreferenced API object created during the failed attempt (`3a6f7f21b513f834ef4b7c1418d51cb8f849956a`) is not a release pin and is not referenced by anything.

Local hygiene is complete (verified 2026-11-14): both sibling clones track `origin/main`, and the pre-squash publication branches named above no longer exist in either clone.

## KG tooling adoption (2026-12-08)

`scripts/kg/` follows the nebula-agents `CONSUMER-CONTRACT.md` §2, "Seeded tooling ownership". The framework seeded this tooling, and this repository's copy is now Brain's source of truth. Newer framework tooling arrives only by a three-way merge in a Brain-owned change. Brain's patches are marked inline with a `nebula-insurance-brain:` comment and listed below. A difference from the framework copy that is listed here is not drift. A difference that is not listed here is drift.

This adoption took the nebula-agents F0010 package (reliable extraction and bounded routing) by following `agents/templates/kg-adoption-template.md`. `scripts/kg/` was three-way merged from base `ab1a285` to `a86b389`, the same base nebula-insurance-crm used.

### Adoption record

| Field | Value |
|---|---|
| Previous / new framework revision | `840e724b` (2026-11-19) → `a86b389470a811bc99526183e447e8c230e8f3af` (2026-12-06) |
| Product root | repository root, passed explicitly as `NEBULA_PRODUCT_ROOT` / `--product-root` |
| Authored shard snapshot (`git ls-files -s planning-mds/kg-source`, sha256, first 16) | `1070da202da1c96f` |
| Extraction implementation hash | the `implementation` field of `planning-mds/knowledge-graph/extraction-manifest.json` |
| `kg-routing-v1.schema.json` sha256 (first 16) | `d3495e36a53bcfd5`, identical to the framework copy |
| Dependencies | Python 3.12 in CI, 3.14 locally, with PyYAML and jsonschema. Node v24.16.0 and pnpm 11.17.0 for `scripts/kg/ts-symbols` (`pnpm install --frozen-lockfile`) |
| Extraction | 7,430 symbols. Python is unchanged at 7,316. TypeScript (46 files, 114 symbols) is indexed for the first time. The sidecar has 460 entries: 452 Python and 8 TypeScript |
| Validators | `validate.py` with no flags, `--check-symbols`, `--check-reproducible` and `--check-drift` all pass. They also pass in a clean clone on Python 3.12, together with the `framework-validators` CI job run at the pin |
| Tests | `scripts/kg/tests`: 234 passed on Python 3.14 and 3.12 |
| Routing smoke | `lookup.py F#### --view routing` returns 11–12 KB, against 26–49 KB for the legacy view. F0013 is `complete`. F0009, F0010, F0011 and F0021 are `partial`: the output is truncated to its budget and the index is complete. There are no binding gaps. Output is byte-identical when launched from the product, framework and workspace directories |
| Benchmark | Offline fixture accuracy: pass. Economics: inconclusive, because there are no attributable controlled model trials |
| Default view | Stays legacy. Bounded routing is opt-in (`--view routing`), and promoting it is a PM decision |
| Rollback | Revert the adoption commits. Tested: the tree is byte-identical to pre-adoption `main` |

### Brain-owned divergences from the framework copy at `a86b389`

| File | Divergence | Why |
|---|---|---|
| `kg_common.py` | Wildcard bindings resolve only to git-visible files, never to directories or ignored files (`_visible_files`, `expand_declared_pattern`) | Brain's existing rule. At `a86b389`, the framework's unfiltered expansion returns 73 directories and 166 git-ignored files from Brain's 25 wildcard patterns. Three of those are `build/lib` `.py` copies, which would be extracted as symbols |
| `kg_common.py` | `STABLE_ROOT_PREFIXES` adds `neuron/`, `ontology/`, `profiles/` and `schemas/` | Brain's runtime and authored asset roots (BLUEPRINT section 2.3) |
| `symbols.py` | Python `compilation_roots = ["engine", "neuron"]` | Python is Brain's first-class language. The framework default is `[]` |
| `symbols.py` | Import-resolved Python sidecar: `_py_module`, `_module_match`, `_resolved_bound_calls`, `PythonExtractor.collect_sidecar`, called by the orchestrator over the full bound record set | At `a86b389`, the framework's collector resolves modules by file stem and finds 0 callers through Brain's `engine/packages/*/src/<pkg>` layout. Brain's collector finds 452 entries from 40 files. Collecting over cached and parsed records makes the output independent of cache state |
| `tracker_gen.py` | `max(..., default=0)` for Next Available Feature Number | Avoids a `ValueError` on an empty feature set at fresh init |
| `validate.py` | `ROLE_SLUG_TO_CSV` holds Brain's roles | The framework copy carries CRM's roles |
| `validate_plan_compliance.py` | Brain-only file | F0064 plan-readiness validation |
| `tests/test_extraction_contract.py`, `tests/test_symbols_sidecar.py` | Sidecar tests call `collect_sidecar` and unpack the 4-tuple | They follow Brain's sidecar API |
| `tests/test_lookup_tier.py` | Assertions use Brain's archived F0001 nodes | Product test data |
| `tests/test_mcp_server.py` | The minified-JSON check compares a re-serialization instead of rejecting every `", "` | Brain's node notes contain `", "` in prose |

### Open follow-ups

- Brain CI does not run `scripts/kg/tests`.
- Under §2 of the contract, two of these patches may be reported upstream as framework defects, each reproduced on a generic fixture: the `tracker_gen.py` empty-set crash, and wildcard bindings that resolve to ignored files and directories. The src-layout sidecar is a framework decision: it could be fixed there, or the framework could document that products with src-layout Python keep their own collector.
- The framework's `validate.py` carries CRM's role table, which is product behaviour in the framework copy.

## Governed exploration adoption (F0011, 2026-12-25)

This adds nebula-agents F0011: `kg_explore`, which returns the decisions governing a feature or story and one verified source range in a single bounded response. It is off by default. Each checkout opts in with a local setting that is never committed. No authored graph data was migrated or changed.

| Field | Value |
|---|---|
| Previous framework revision | `a86b389470a811bc99526183e447e8c230e8f3af` for the tooling (the CI pin has since moved to `d9bb977`, with no `scripts/kg` change) |
| New framework revision | `a6eff518e438e0f369116a0e389e9b8da092ebd8` (nebula-agents PR #111, merged 2026-12-26). The tooling was prepared from the PR head `1e02351`, whose tree is identical to the merge commit |
| Merge | Three-way merge of `scripts/kg/` and the graph schemas. Customized files merged: `kg_common.py`, `symbols.py`, `validate.py` and `tests/test_mcp_server.py`. Every divergence listed above is kept, and none was added |
| Authored shard snapshot (`git ls-files -s planning-mds/kg-source`, sha256, first 16) | `a212b77edfeb3cba` |
| `kg-explore-v1.schema.json` sha256 (first 16) | `2ea1ea92c3cbcf9d`, identical to the framework copy |
| Extraction implementation hash | the `implementation` field of `planning-mds/knowledge-graph/extraction-manifest.json` |
| Dependencies | No new ones |
| Tests | `scripts/kg/tests`: 550 passed, 4 skipped |
| Validators | `validate.py` with no flags, `--check-symbols`, `--check-reproducible`, `--check-drift` and `--check-extraction-inputs` pass |
| CI | `kg-reproducibility` also runs `--check-extraction-inputs`, which needs no Node or .NET |
| Smoke | F0013: references `complete`, 11 decisions, 80 routes. The response is `partial` because the 16 KiB budget cut the route list. A symbol request took 2.2 s with a current index |
| Opt-in rehearsal | Enable, list and call over MCP, CLI requests, disable: the tool appears only while enabled, and no tracked file changes |
| Economics | Inconclusive: model trials were declined, so no saving is claimed |
| Rollback | One checkout: `explore.py --disable`. The repository: revert the adoption commit |

To use it in a checkout:

```bash
python3 scripts/kg/explore.py --enable    # then restart the MCP server
python3 scripts/kg/explore.py --scope F0013
python3 scripts/kg/explore.py --disable
```

The first symbol request after a code edit rebuilds a private index under `.kg-state/`, which needs the usual extractor dependencies.

### Review fixes (2026-12-27)

The framework's review of F0011 found three defects in the copy adopted above. nebula-agents PR #112 fixes them. Do not enable `kg_explore` in a checkout that lacks this update.

- **F0011-R01 (High):** a link inside the private cache could redirect an index refresh outside the checkout and delete folders there.
- **F0011-R02 (Medium):** the evaluation scorer accepted text where numbers are required, and extra fields.
- **F0011-R03 (Medium):** replacing the staging folder during extraction could redirect the extractor's output files.

| Field | Value |
|---|---|
| Framework revision | `a6eff51` → `0fb6a974351d7df82aa455c88032768d314d2653` (nebula-agents PR #112). Both the pin and the tooling move |
| Merge | Three-way merge. Customized files merged without conflict: `symbols.py` and `tests/test_extraction_contract.py`. Every divergence listed above is kept, and none was added. The other five files were unmodified framework copies and were replaced |
| Tests | `scripts/kg/tests`: 561 passed, 4 skipped |
| Validators | `validate.py` with no flags, `--check-symbols`, `--check-reproducible`, `--check-drift` and `--check-extraction-inputs` pass |
| Setting | Still off by default; nothing was enabled |
| Rollback | Revert the commit, and keep `kg_explore` disabled |

### Harness-neutral MCP launch (2026-12-27)

The graph MCP server now starts with one command in any MCP-capable harness:

```bash
python3 /absolute/path/to/this/repo/scripts/kg/mcp_server.py
```

Register that command in the harness's own MCP settings. The server serves this repository whatever folder or shell starts it, and ignores a `NEBULA_PRODUCT_ROOT` that names another product. `--product-root` selects another one explicitly. The committed `.mcp.json`, which used one harness's format, is removed.

| Field | Value |
|---|---|
| Framework revision | `0fb6a97` → `45c74111d7568f82ec0d806151d12e867f3883dd` (nebula-agents PRs #113–#116). #115 carries the tooling change; #114 exempts recorded story deferrals from the tracker signoff check; #113 and #116 change no tooling |
| Merge | Three-way merge. The customized `tests/test_mcp_server.py` merged without conflict and keeps its divergence. `mcp_server.py` and `tests/test_explore.py` were unmodified framework copies and were replaced |
| Tests | `scripts/kg/tests`: 567 passed, 4 skipped |
| Validators | `validate.py` with no flags, `--check-symbols`, `--check-reproducible`, `--check-drift` and `--check-extraction-inputs` pass |
| Setting | `kg_explore` is still off by default |
| Rollback | Revert the commit |
