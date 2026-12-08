# F0010 remediation security review

## Scope

Feature F0010. Run 2026-12-07-f3dec3e8. Date 2026-12-07. Reviewer: Codex / Security Reviewer, consolidated with independent source lanes.
Result: PASS

## Reviewed Surfaces

History attribution and output guard, current-authority evidence closure, reviewed correction source/decision checks, bounded review-to-slot linkage, lifecycle schema dependency, generated contracts and the unchanged HTTP surface. Independent source reasoning is in artifacts/review/code-security-review.md and architect-code-review.md. Final tests and scans are fresh for the candidate.

## Threat Boundary

History reader → slot and every referenced source → authorized metadata result. Canonical commit → verified review decision/audit linkage → immutable successor and atomic commit/audit/outbox. The original commit actor is derived from its durable successful COMMIT authorization audit, never the requesting history reader. Missing/ambiguous attribution is explicit incomplete metadata rather than a guessed principal. No new route, permission or public exposure.

## Auth / Authz

Existing current slot/source grants remain enforced before returned history; revoked/cross-tenant negatives and audit-write failure refusal pass. Corrected missing answers retain reviewed-source checks and content binding before copying predecessor temporal metadata. EXISTS lookup retains complete historical eligibility with tenant/KB restrictions and at most one returned id. No user-controlled SQL interpolation was introduced. The previously accepted elevated local DB role remains an explicit F0018 RLS/application-role boundary, not newly expanded authority.

## Validation

New result v2 requires actor kind and incomplete metadata semantics; immutable v1 and old fixtures remain byte-identical. Full-bound equality includes granularity/zone/end state and copies basis/attestation. Source schema validation surrounds the generated model. Lifecycle substitution rules moved intact above the domain. Cross-language conformance passes all 576 cases (1728 results), including new missing/unknown actor branch witnesses.

## Audit / Logging

No audit bypass or success-on-refusal path added. Original commit actor attribution is derived from stored audit data. Source authorization and zero-domain-write/read-audit assertions pass. Commands capture only explicit local non-secret test DSNs; no ambient credentials are recorded. All scanner Python source hashes still match the final candidate.

## Secrets / Config

No dependency, secret, grant or environment contract changed. Temporary DAST API used the isolated test database and was stopped. Local DB backup remains outside source control; no content dump is added.

## Scan Disposition

| Class | Ran | Result | Artifact |
|---|---|---|---|
| dependency | Yes | No known vulnerabilities in frozen engine export; final audit executed in application container | artifacts/security/dependency/pip-audit-container.json |
| secrets | Yes | Gitleaks: 0 findings on changed-file scope | artifacts/security/secrets/gitleaks.json |
| sast | Yes | Semgrep p/python: 0 findings, 0 errors on changed engine scope | artifacts/security/sast/semgrep.json |
| dast | Yes | ZAP API scan: 0 fail, 0 warn, 119 pass; two raw informational types triaged below | artifacts/security/dast/api-scan.json |

Scanner arguments, outputs and source hashes are in artifacts/security/scan-commands.json, scope.json and commands.log. The first dependency scan used the host scanner against a container-exported lock inventory; the final container pip-audit rerun is the canonical evidence. No scanner waiver was taken.

Raw ZAP information is retained: plugin 100000 observes expected 404 on unsupported/probe paths; plugin 10049 observes cacheable public `/openapi.json`, containing static schema rather than personal/user data. These are not suppressed hidden vulnerability findings. API script summary reports zero warnings/failures; raw JSON retains both informational types. DAST is an unauthenticated API-surface scan; authorization/business invariants rely on actual HTTP/PostgreSQL tests and manual review, not this scan alone.

## OWASP Top 10 Coverage

A01: current grants/tenant checks and denied-source tests pass. A02/A07: existing crypto/identity boundaries unchanged, security regressions pass. A03: parameterized clauses and SAST/DAST clean. A04: Rule R and original-actor semantics repaired. A05: local runtime/migration/config checked; no deployment change beyond CI selection. A06: fresh locked inventory audit clean. A08: immutable version preservation, generator guards and shared conformance pass. A09: durable audit/source/refusal tests pass. A10: no new outbound URL or fetch behavior; DAST probes refused.

## Findings

No unresolved critical/high security finding established in this candidate. Original SEC-M1 durable-review-audit proof remains enforced and tested. Original SEC-L2 refusal precedence remains accepted as designed. Scanner information is triaged above; no new deferred recommendation or waiver.

## Recommendation Disposition

C1/C2 controls and CR-L1/L2/L3 are implemented and independently reviewed. F0018 future source-authority/RLS/orchestration and F0026 recovery scope remain explicit. This report approves inspected security behavior; formal ADR acceptance and final feature approval remain operator decisions.

## Result

PASS
