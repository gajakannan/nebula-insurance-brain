# Feature Security Review Report — F0014 Document Profile model

- Run: `2026-12-18-bfac554b`
- Reviewer: Claude / Security Reviewer
- Date: 2026-12-19
- Result: PASS WITH RECOMMENDATIONS

## Summary

- Assessment: PASS WITH RECOMMENDATIONS
- Findings: Critical 0, High 0, Medium 0, Low 4, Informational 2

The scope is security-sensitive. It adds two read routes, multi-artifact authorization for packages, fail-closed handling of empty member sets, `ingest`-only content jobs, and new append-only tables. No role, resource type or grant is added.

## Scan verdicts (`security_scans{}`, raw output under `artifacts/security/`)

| Class | Tool | Result | Verdict |
|---|---|---|---|
| Dependency | pip-audit (engine and neuron venvs), pnpm audit | Engine: none. Neuron: filelock 4.2.1 had 30 advisories; the floor was raised to `>=4.3.0` and relocked to 4.7.0, and a re-audit is recorded. Frontend: 2 moderate `semver` ReDoS advisories; no frontend dependency changed | Pass; the frontend advisory is pre-existing (SEC-F14-04) |
| Secrets | gitleaks v8.24.3 (change scope, filesystem) | No leaks | Pass |
| SAST | semgrep 1.100.0 `p/python`; bandit 1.8.6 (Python 3.13) | semgrep: 3 findings, all `avoid-sqlalchemy-text`, one in migration 0020 over constant tables and two pre-existing benchmark lines. bandit: 2 medium B608 in migration 0020 (constant table/reason tuples); low B101/B404/B603 | False positives or pre-existing; no exploitable path |
| DAST | Dynamic route probes against the live ASGI app, real authorization, owned PostgreSQL | 7/7: uniform 404 (cross-scope, restricted member, revoked membership, unknown ID, empty member set without a decision), 401 unauthenticated, observed responses match their schemas | Pass |

The first bandit attempt ran on Python 3.14 and could not parse any file; it is retained as `sast-bandit-py314-unparsed.*` and was not counted. The final bandit run is on 3.13 with zero parse errors.

## Findings

- Critical: none. High: none. Medium: none.
- Low:
  - **SEC-F14-01 (pre-existing, F0002):** for a brand-new artifact, the submitter provisions `resource_access` (`allow_before_record`) before the `ingest` decision, because the decision needs the declared labels. A principal without authority is refused generically, and no classification, selection, job or source object is written (`test_refusals_record_selection_or_nothing`). The security-metadata row and the deny audit remain. Owner: Security/Backend; re-evaluate when F0026 hardens AuthX negative tests.
  - **SEC-F14-02:** `GET /packages/{id}` looks up the package's members by ID before deciding authority. The response is uniform, but response timing could differ between an unknown ID and a denied one. Accepted for v0.1; the same pattern as the F0009 metadata-first reads. Owner: Security; F0026.
  - **SEC-F14-03:** the operator's free-text correction `rationale` is returned to anyone who can read the artifact. Guidance belongs in operator docs: no sensitive content in rationales. Owner: PM; GETTING-STARTED follow-up.
  - **SEC-F14-04 (pre-existing):** a moderate `semver` ReDoS in the experience toolchain. No frontend code or dependency changed in F0014. Owner: Frontend; next dependency refresh.
- Informational:
  - B608/semgrep in migration 0020: the SQL interpolates only module constants (table names, the frozen reason enumeration), never input.
  - The worker reloads the selection from the database before authorization. That read is scoped by selection ID, and a mismatch is terminal before any protected step.

## Control Checks

- [x] **Authorization coverage complete.** Mutations decide `ingest` per artifact. `require_all` denies an empty key list before deciding. Reads reuse the content-artifact `read` decision on every member. Content-only jobs never decide `interpret`; the absence of interpret decisions is asserted in tests.
- [x] **Input validation enforced.** Profiles are validated by schema and Python rules. Classification codes resolve against the active release. Scoped identifiers are canonicalized. CLI inputs are parsed before any write.
- [x] **No secrets in code.** gitleaks is clean, and no new configuration or environment variable is added.
- [x] **Auditability met.** Declarations, corrections, selections (including `NO_ACTIVE_RELEASE`) and package declarations and members each write an audit event linked to the deciding `ingest` decision. Completeness results carry their cause.

## Recommendation

APPROVE. No critical or high finding. The low items carry owners and follow-ups.

## Recommendations

Non-blocking; each is deferred with an owner and follow-up and needs the PM Acceptance Line in `pm-closeout.md`.

- [low] SEC-F14-01 provisioning precedes the ingest decision for new artifacts (pre-existing F0002) — owner: Security Reviewer; follow-up: F0026 AuthX negative tests; non-blocking
- [low] SEC-F14-02 package read timing between unknown and denied IDs — owner: Security Reviewer; follow-up: F0026; non-blocking
- [low] SEC-F14-03 operator guidance that correction rationales carry no sensitive content — owner: Product Manager; follow-up: GETTING-STARTED update at G8; non-blocking
- [low] SEC-F14-04 pre-existing moderate semver ReDoS in the experience toolchain — owner: Frontend Developer; follow-up: next frontend dependency refresh; non-blocking
