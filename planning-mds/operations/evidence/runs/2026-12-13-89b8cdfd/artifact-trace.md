# Artifact Trace — F0013-insurance-core-gl-ontology feature-review run 2026-12-13-89b8cdfd

## Artifacts Read

- `planning-mds/operations/evidence/features/F0013-insurance-core-gl-ontology/latest-run.json`
- `planning-mds/operations/evidence/runs/2026-12-11-b713d54f/evidence-manifest.json` and the role reports it cites: `pm-closeout.md`, `signoff-ledger.md`, `gate-decisions.md`, `README.md`, `kg-reconciliation.md`, `test-plan.md`, `test-execution-report.md`, `coverage-report.md`, `code-review-report.md`, `security-review-report.md`, `deployability-check.md`, `g0-…`, `g1-…`, `g2-…`
- Specific raw artifacts in that run's `artifacts/`, opened only to verify a claim. They are named in each role section, for example `diffs/changed-files.txt`, `kg-reconciliation{,-g7}.json`, `security/*.sarif`, `security/dependency-*.json`, `test-results/*.xml`, `coverage/*.json`
- `planning-mds/operations/evidence/maintenance/2026-12-12-frontend-dev-dependencies/{README.md,ci-followup.md,commands.log}` and cited artifacts
- `planning-mds/features/archive/F0013-insurance-core-gl-ontology/**`, `planning-mds/BLUEPRINT.md`, `planning-mds/features/{REGISTRY,ROADMAP,STORY-INDEX,TRACKER-GOVERNANCE}.md`, ADR-0084 and the relevant architecture docs
- Source, tests, CI and Docker files in DIFF_RANGE `9cf9de4f817e..85d19c2`
- nebula-agents: `agents/actions/feature-review.md`, the generated operator prompt, and the role SKILLs

## Artifacts Created Or Updated

All of these are inside this run folder only:

- `README.md`, `action-context.md`, `artifact-trace.md`, `gate-decisions.md`, `commands.log`, `lifecycle-gates.log`, `gate-state.json`
- `feature-review-report.md`
- `artifacts/fr2-validate-feature-evidence.txt`, `artifacts/fr2-validate-trackers.txt`, `artifacts/fr2-validate-templates.txt`, `artifacts/fr2-kg-check-symbols.txt`, `artifacts/fr2-kg-check-drift.txt`, `artifacts/fr2-story-index-currency.txt`
- `artifacts/fr4-gate-policy.json`
- `artifacts/ci-main-49119349473-framework-validators.log`

## Generated Evidence

- Validator outputs and the gate-policy result, listed above.
- The story-index currency check ran against a scratch copy of `planning-mds/features`. The committed `STORY-INDEX.md` was not touched.

## External Or Global Evidence References

- GitHub Actions `main` run 49119349473 (CI Gates, head `85d19c2`, failure) and the earlier green `main` runs, all read through `gh` and listed in `commands.log`.
- The PR #85 checks, all green, were inspected by lanes through `gh pr view 85`.

## Omissions And Waivers

- No waivers.
- Not re-run, each justified in its role section:
  - Semgrep, because its ruleset needs a network fetch.
  - The PostgreSQL integration suites and the containerized RDF/example suites, because they need Docker or rdflib on the host.
  - The full engine suite; the QE lane ran 58 focused unit tests instead, which exited 0 and left the worktree unchanged.
- Some lane-local recomputation scripts ran from reviewer scratch space and were not kept. Their inputs are cited, and their results reproduce from those cited raw artifacts.
