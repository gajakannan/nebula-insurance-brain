# PM Closeout — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Product Manager
- Date: 2026-12-29
- Result: APPROVED

## Final Story Status

All ten stories are Done, each with five required-role signoffs (`signoff-ledger.md`, feature `STATUS.md`).

| Story | Final Status | Evidence | Notes |
|---|---|---|---|
| F0018-S0001 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0002 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0003 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0004 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0005 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0006 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0007 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | Mechanism only: proved with a synthetic rule; no derivation is accepted until F0065 |
| F0018-S0008 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0009 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |
| F0018-S0010 | Done | test-execution-report.md, code-review-report.md, security-review-report.md | - |

70/70 acceptance criteria are proved on the final code. The first G2 claim of 70/70 was wrong: G3 found S0001 AC2, S0002 AC4, S0008 AC5 and S0010 AC2 unmet, and they were fixed. No orphaned story.

## Archive Decision

Archived 2026-12-29. The folder moved from `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/` to `planning-mds/features/archive/F0018-canonical-commit-service-and-action-authorization/` with `git mv`. Links inside the folder, in the planning documents that cite it, and the example source path in `scripts/contracts/case-provenance.json` follow the move. That last change is the only one outside documentation and the knowledge graph since the reviews; it changes no contract case.

Everything, including the move, is uncommitted on `main` (base `e85b165`).

## Deferred Follow-ups

| Item | Severity | Owner | Follow-up |
|---|---|---|---|
| CR-F18-09 correct the 70-criteria claim in STATUS and the G2 reports | low | Quality Engineer | resolved in this run |
| SEC-F18-03 bind artifact ID reservations to their owner | low | Architect | F0026 |
| SEC-F18-04 tie event types to the locked action | low | Architect | before a consumer acts on operator events |
| SEC-F18-06 raise pypdf to 7.2.0 or later | low | AI Engineer | DEP-F18-01 |
| SEC-F18-07 raise the packages that are not reachable | low | AI Engineer and Frontend Developer | DEP-F18-01, DEP-F18-02 |
| SEC-F18-08 bind the local database port to 127.0.0.1 | low | DevOps | next Compose change |
| QE-F18-01 CLI-level cases for the package and enqueue-refusal branches of `worker_cli` | low | Quality Engineer | next worker CLI change (continues QE-F14-01) |
| API-F18-01 one request reaches one knowledge base; a mixed review batch ends in 404 | low | Backend Developer | F0022 review screens |
| OPS-F18-02 agree a latency target for commits (p95 about 150 ms and 104 statements on a development host) | low | Architect | F0026 qualification |
| OPS-F18-01 a worker scope carries no delegation, so a delegated document job would be denied; no shipped submitter creates one | medium | Architect | the first feature that submits delegated jobs |
| DEP-F18-01 raise pypdf to >=7.2.0 (CVE-2026-150312, memory use from a crafted cmap; reachable in the resource-limited converter process) and litellm, transformers, pillow when fixed (not reachable) | medium | AI Engineer | dependency change before the next conversion feature |
| DEP-F18-02 raise parse5 and semver in `experience/` (development and test tools only; not in the shipped bundle) | low | Frontend Developer | next `experience/` change |
| SEC-F18-09 add a member of another knowledge base to the DAST probe | informational | Security Reviewer | F0026 |
| SEC-F18-10 consider revoking large-object functions from `PUBLIC` | informational | Architect | next migration that touches roles |
| SEC-F18-13 mark session events with `database_time` too | informational | Architect | next migration; the reader rule is in GETTING-STARTED |
| Map extracted field names to predicate keys, so that an extracted value can support a fact | n/a (scope) | Product Manager | F0024 |
| Register the first derivation rule, with its own Security review | n/a (scope) | Architect | F0065 |
| Formal acceptance of ADR-0086 | n/a (decision) | Operator | open |
| Apply 0021 and 0022 to a shared database | n/a (decision) | Operator, DevOps | separate decision, under Security's five conditions |
| Human review of the code | n/a (process) | Operator | advisable before merge: all reviewers were agents of one model family |

## Recommendation Acceptances

Every recommendation is non-blocking. Two are medium, the rest low; none is high or critical, so no mitigation text is required.

- Accepted: CR-F18-09 correct the 70-criteria claim in STATUS and the G2 reports — low, non-blocking; owner Quality Engineer; follow-up resolved in this run; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: SEC-F18-03 bind artifact ID reservations to their owner — low, non-blocking; owner Architect; follow-up F0026; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: SEC-F18-04 tie event types to the locked action — low, non-blocking; owner Architect; follow-up before a consumer acts on operator events; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: SEC-F18-06 raise pypdf to 7.2.0 or later — low, non-blocking; owner AI Engineer; follow-up DEP-F18-01; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: SEC-F18-07 raise the packages that are not reachable — low, non-blocking; owner AI Engineer and Frontend Developer; follow-up DEP-F18-01, DEP-F18-02; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: SEC-F18-08 bind the local database port to 127.0.0.1 — low, non-blocking; owner DevOps; follow-up next Compose change; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: QE-F18-01 CLI-level cases for the package and enqueue-refusal branches of `worker_cli` — low, non-blocking; owner Quality Engineer; follow-up next worker CLI change (continues QE-F14-01); accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: API-F18-01 one request reaches one knowledge base; a mixed review batch ends in 404 — low, non-blocking; owner Backend Developer; follow-up F0022 review screens; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: OPS-F18-02 agree a latency target for commits (p95 about 150 ms and 104 statements on a development host) — low, non-blocking; owner Architect; follow-up F0026 qualification; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: OPS-F18-01 a worker scope carries no delegation, so a delegated document job would be denied; no shipped submitter creates one — medium, non-blocking; owner Architect; follow-up the first feature that submits delegated jobs; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: DEP-F18-01 raise pypdf to >=7.2.0 (CVE-2026-150312, memory use from a crafted cmap; reachable in the resource-limited converter process) and litellm, transformers, pillow when fixed (not reachable) — medium, non-blocking; owner AI Engineer; follow-up dependency change before the next conversion feature; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: DEP-F18-02 raise parse5 and semver in `experience/` (development and test tools only; not in the shipped bundle) — low, non-blocking; owner Frontend Developer; follow-up next `experience/` change; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.

Per-story signoff acceptances:

- Accepted: F0018-S0001 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0002 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0003 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0004 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0005 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0006 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0007 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0008 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0009 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.
- Accepted: F0018-S0010 role signoffs WITH RECOMMENDATIONS — the underlying recommendations are the non-blocking items accepted above; accepted by Claude / Product Manager on 2026-12-29 under the operator's G4 approval.

## Tracker Updates

- Feature shard `planning-mds/kg-source/features/F0018.yaml`, compiled into `REGISTRY.md` (Archived), `ROADMAP.md` (Completed) and `feature-mappings.yaml`.
- `ROADMAP.md` review history; `BLUEPRINT.md` feature entry, story list and section 4.23; the F0018 paragraph of `architecture/feature-assembly-plan.md`.
- Feature `STATUS.md`, `README.md`, story files and `GETTING-STARTED.md`; `STORY-INDEX.md` regenerated.
- ADR-0086 stays Proposed.

## Validator Results

| Command | Exit | Evidence |
|---|---:|---|
| `generate-story-index.py`, `validate-stories.py` | 0 | `artifacts/g8-story-checks.txt` |
| Contract checks and the document-reading isolation tests after the move | 0 | `artifacts/g8-post-move-checks.txt` |
| G8 operations: `compile.py`, `patch-prior-manifest.py`, `latest-run.json`, `validate.py --write-coverage-report`, `--check-drift`, `capture-run-telemetry.py`, `validate-feature-evidence.py --stage closeout`, `validate-trackers.py`, `validate.py` | see `lifecycle-gates.log` | run through `run-gate.py --stage G8` |
