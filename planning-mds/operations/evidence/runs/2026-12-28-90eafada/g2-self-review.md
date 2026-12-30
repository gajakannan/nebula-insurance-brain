# G2 Self-Review — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewers: Claude / Backend Developer, AI Engineer, Frontend Developer, Quality Engineer, DevOps; Architect confirmation of the plan
- Date: 2026-12-29
- Result: PASS WITH RECOMMENDATIONS

## Scope Review

The delivered change follows the assembly plan with reconciliations R21–R57. Changes outside the original file list, each with its reason in the plan:
- The restore script and the restore fixture were broken before this feature and are repaired, because 0022 needs a working restore (R41).
- The isolation design was amended after the operator's Phase B approval: Security required SD-20 to SD-26 before 0022, and testing with real logins added R43, R45 and R46. The product owner sees this at G4.

Scope booleans, reconciled against `changed_paths`:
- `runtime_bearing`: true.
- `deployment_config_changed`: true (migrations, Compose, CI, environment, runbooks).
- `frontend_in_scope`: true (`experience/src/generated/contracts/v1`; no UI).
- `security_sensitive_scope`: true.

## Acceptance Criteria Review

All 70 criteria have an observed proof on the final code. The first version of this review claimed that too early; `test-execution-report.md` names the criteria that G3 found unmet and that were then fixed.

Role self-checks:
- **Backend:** one coordinator is the only way to a canonical fact; its decision, effect, audit and event are one transaction. Refusals are durable and disclose nothing.
- **AI Engineer:** the document worker, submission and sweep use a verified service identity and one knowledge base per transaction; behaviour is otherwise unchanged.
- **Frontend:** contract snapshots regenerated; no UI.
- **QE:** every shipped process is started and tested with its own logins; limits of that claim are in `test-execution-report.md`.
- **DevOps:** see `deployability-check.md`.

## Implementation Risks

- **What cannot be accepted yet.** Extracted field names are not predicate keys, so an extracted assertion supports no fact until a released mapping exists (F0024). An assertion with qualifiers supports none either (R47, R54).
- **0022 changes how every process reaches the database.** Reduced by the catalogue comparison, attacks with real logins, start-up checks, the restore drill and the independent Security review of the finished migration (condition of `security-design-re-review.md`).
- **Knowledge-base boundary per request.** A request that spans knowledge bases ends in 404 (API-F18-01).
- **Cost.** A commit takes about 104 statements, because every source, lock and scope is checked again (OPS-F18-02).

## Validation Evidence

- Engine 2820 passed plus 13 host restore tests; neuron 317 passed, 35 skipped.
- Changed-line coverage 95.8%.
- Contracts: 663 cases, 0 mismatches. Browser suite: 28 passed. Dynamic probes: 147 requests, 0 failures.
- Security scans: secrets clean; code scan triaged (constant SQL text and deliberate probe cases); dependencies: engine clean, neuron 4 and frontend 3 advisories that predate this feature.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [medium] OPS-F18-01 a worker scope carries no delegation, so a delegated document job would be denied; no shipped submitter creates one — owner: Architect; follow-up: the first feature that submits delegated jobs; non-blocking
- [medium] DEP-F18-01 raise pypdf to >=7.2.0 (CVE-2026-150312, memory use from a crafted cmap; reachable in the resource-limited converter process) and litellm, transformers, pillow when fixed (not reachable) — owner: AI Engineer; follow-up: dependency change before the next conversion feature; non-blocking
- [low] DEP-F18-02 raise parse5 and semver in `experience/` (development and test tools only; not in the shipped bundle) — owner: Frontend Developer; follow-up: next `experience/` change; non-blocking
- [low] API-F18-01 one request reaches one knowledge base; a mixed review batch ends in 404 — owner: Backend Developer; follow-up: F0022 review screens; non-blocking
- [low] QE-F18-01 CLI-level cases for the package and enqueue-refusal branches of `worker_cli` — owner: Quality Engineer; follow-up: next worker CLI change (continues QE-F14-01); non-blocking
- [low] OPS-F18-02 agree a latency target for commits (p95 about 150 ms and 104 statements on a development host) — owner: Architect; follow-up: F0026 qualification; non-blocking
