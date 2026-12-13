# Security Review Report — F0013-insurance-core-gl-ontology run 2026-12-11-b713d54f

Draft working text. Final source verification and refreshed source scans are pending; this is not the canonical G3 verdict artifact.

## Scope

- Feature ID: F0013
- Run ID: 2026-12-11-b713d54f
- Date: 2026-12-12
- Reviewer: Codex / independent Security Reviewer
- Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
- Baseline: `9cf9de4f817e4d1bdc415dae4f341492314fcfc0`; head: `WORKTREE`.
- Environment: local validation containers, the actual ASGI application and isolated PostgreSQL test schemas; no production activation.

## Reviewed Surfaces

Read the raw F0013 PRD, seven stories, primary assembly plan and reconciliations R4–R9, ADR-0084, Blueprint/Solution Patterns and baseline security planning documents. Reviewed changed domain/registry/resolver/answer/persistence/compiler/authoring code; authored schema/API changes and generated delivery; insurance-core/GL modules and release; synthetic example loaders/generator/RDF/query paths; CI and validation-image changes; actual regression code and raw result/coverage/build artifacts.

The feature introduces no principal, role grant, protected HTTP route, migration, deployed service, application secret, model call, production activation or legacy-row backfill. The Docker target packages already declared planning RDF tools in a separate validation image. Default path classes and Blueprint §2.4 do not force `security_sensitive_scope=true` for the delivered paths; the manifest's false value is consistent with the bounded scope. Security Reviewer is independently required by STATUS and the assembly plan. All four scan classes are nevertheless accounted for.

## Threat Boundary

The feature-specific STRIDE analysis is `artifacts/security/feature-threat-model.md`.

| Subject | Resource | Operation and control |
|---|---|---|
| Authorized ServicePrincipal | Tenant/KB installed release and GL slot | Existing install/interpret/commit grants; server-derived scope; recorded-release contract; stored qualifiers; validation before writes |
| OntologySteward | Candidate report, review and selection history | Existing reviewed-digest activation gate; audited append-only activation/rollback; concurrent loser refuses |
| Denied or foreign principal | Protected slot/release | Existing authorization facade refuses before the value reason is disclosed; denied malformed commits remain 404 |
| Offline repository author | Module, local schemas, synthetic fixtures and generated outputs | Schema/semantic validation, locked digests, safe data loaders, source-first generation; role-class declarations grant no authority |
| Third-party tool supplier | Validation image and development dependencies | Actual dependency/secrets/SAST scans; development advisories retain explicit disposition |

## Auth / Authz

No permission keys or grants change. `engine/apps/api/src/brain_api/routes/facts.py:176` retains current `fact_slot:commit` authorization around the canonical service; `engine/packages/brain-ontology/src/brain_ontology/service.py:100` retains `AuthorizationExecution.mutate` for install/review/activate/rollback. The operation verifies the decision's tenant/KB scope before work and audit.

`engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py:379` reads only named releases installed under the authorized tenant and KB. Qualifier code values are grouped by `release_ref` and `code_of`, then applied to that release's predicate rows. `engine/packages/brain-factslots/src/brain_factslots/predicates.py:159` clears the per-unit-of-work registry when scope changes. Missing code sets fail closed. Existing slot commits load the slot's recorded release, never the current active selection.

Caller retrieval was run for `AuthorizationExecution` and its `mutate` method. The method trace includes `facts.commit_fact`; the stale graph omits the ontology service helper even though raw code uses the gate. This is F0013-SEC-02, a traceability/completion obligation with no observed runtime authorization risk.

## Validation

- `engine/packages/brain-factslots/src/brain_factslots/resolution.py:164` rejects unknown qualifier codes before insertion; existing subject/entity qualifier scope checks run before slot creation.
- `engine/packages/brain-persistence/src/brain_persistence/fact_slots.py:325` loads authoritative stored qualifier rows. `engine/packages/brain-factslots/src/brain_factslots/answers.py:128` compares the present money basis with that stored basis before any version write. Request-supplied basis does not redefine slot identity.
- `answers.py:109` adds negative/excess-scale checks only for declared qualified GL limit/deductible/retention contracts, after existing carrier parsing. The canonical-decimal implementation bounds expansion before allocation and uses exact digit operations. Currency validation retains the shipped alphabetic allowlist; the immutable local minor-unit snapshot is loaded without runtime network calls. Numeric scales refuse excess precision; `N.A.` imposes no invented scale. No rounding/conversion is performed.
- Fresh-root role-parent replacement negatives cover all five roles against Party and Organization. Foundation declarations/digest remain unchanged. Constraints distinguish authoring/example validation from future canonical admission and named F0014/F0065 consumers.
- Same-basis values resolve one SINGLE slot and use the existing authorized temporal successor behavior. The independent dynamic test checks preserved history, one current value and no overlapping coordinates; a blanket second-commit refusal is not required or added.
- Module YAML uses `safe_load`; generator inputs are local data with fixed output paths and explicit source lineage. Generated release/contracts/snapshots are projections of authored inputs. No untrusted text is inserted into the added CI commands.

## Audit / Logging

Existing authorization/commit/release audit persists the actor, scoped resource/release reference, decision and outcome within the mutation transaction. The independent dynamic run proves denied installation leaves zero release rows with denial audit, injected post-install failure rolls back and records failure, valid money fresh-read remains exact, and malformed/denied commits write no versions. Authorized validation errors use stable codes without a `detail` payload; unauthorized requests retain non-disclosing 404 behavior. No new payload logging, PII sink or secret-bearing event is added.

## Secrets / Config

No application secret/config key is introduced. Validation uses the existing private test-env file by path; its values are not printed in review artifacts. The new semantic target inherits the non-root application user, retains pinned tools, and adds no deployed application dependency. Strict security planning audit passes in `artifacts/security/planning-security-audit.txt`. The exact changed-source inventory and redacted Gitleaks SARIF support the secrets assessment.

## Scan Disposition

| Class | Ran | Result / Finding summary | Artifact or waiver reason |
|---|---|---|---|
| dependency | Yes | Python: no known vulnerabilities in 82 installed third-party distributions; 15 local editable brain distributions explicitly skipped, 97 total entries. Frontend: five existing dev-only advisories, preserved as F0013-SEC-01; result is findings, not clean. | `artifacts/security/dependency-python.json`, `dependency-python.txt`, `dependency-frontend.json`, `dependency-triage-source.txt` |
| secrets | Yes | Initial exact 85-file snapshot: zero leaks. Final refresh pending. | `artifacts/security/secrets-gitleaks.txt`, `secrets-gitleaks-20261212-215624.sarif`, `scanned-source-state.json` |
| sast | Yes | Semgrep 1.100.0 / p/python: 151 rules, 15 Python files, zero findings; final refresh pending. Non-Python/generated-file skips are disclosed. Supplemental Bandit has eight preexisting low assertion matches, adjudicated informational. | `artifacts/security/sast-semgrep.txt`, `sast-semgrep-20261212-215812.sarif`, `sast-bandit.json`, `bandit-adjudication.md` |
| dast | Yes | Actual ASGI HTTPX + disposable PostgreSQL dynamic security assessment: 23 passed, zero errors/failures/skips. Covers denied/malformed commits, no partial writes, scoped registry, install audit/rollback, reviewed activation/concurrency, exact readback and recorded-release rollback. | `artifacts/security/independent-gl-dynamic.txt`, `independent-gl-dynamic.xml`, `dynamic-dast-disposition.json` |

No scan waiver is claimed. Initial host Gitleaks/Semgrep wrapper setup failures and the invalid Bandit/Python 3.14 run remain recorded; container runs replace those incomplete attempts. DAST is a targeted assessment of the changed existing application paths, not a public-network ZAP crawl, browser-session assessment or whole-application penetration test. No new HTTP route is delivered.

## OWASP Top 10 Coverage

| Category | Status | Notes |
|---|---|---|
| A01 Broken Access Control | OK | Current server authority, tenant/KB, recorded-release and entity qualifier controls retained; dynamic denied writes refuse. |
| A02 Cryptographic Failures | OK | No crypto/key behavior changes; existing digest locks and exact release pins reproduce. |
| A03 Injection | OK | Bound SQLAlchemy queries, safe data loaders, local fixed generator outputs and static CI commands; Semgrep clean. |
| A04 Insecure Design | OK | Stored basis is authoritative; release/code provenance, stages and named consumer ownership remain explicit. |
| A05 Security Misconfiguration | OK | Non-root validation target; no service/auth/cookie/CORS environment change. |
| A06 Vulnerable / Outdated Components | Issue | Five preexisting frontend dev-tool advisories; F0013-SEC-01. Semantic Python audit clean. |
| A07 Identification & Authentication | N/A | No identity/token/session change; existing principal verification retained. |
| A08 Software & Data Integrity | OK | Locked foundation, deterministic candidate, source-first generated contracts/examples and reviewed digests. |
| A09 Security Logging & Monitoring | OK | Existing atomic authorization/release/commit audit; no new sensitive logging. Caller trace reconciliation tracked separately. |
| A10 Server-Side Request Forgery | N/A | No new user-directed network request or runtime currency fetch. |

## Findings

Open severity counts: critical 0; high 0; medium 1; low 1.

### F0013-SEC-01 — Existing frontend development dependency advisories

Severity: medium for this feature's bounded exposure. Location: `experience/pnpm-lock.yaml:1467` (`cross-spawn`), `:3947` (`minimatch`), `:4313` (`ws`); actual advisory inventory is `artifacts/security/dependency-frontend.json`.

The scan reports cross-spawn 7.0.6 advisories GHSA-ghv9-86vm-4v8m (critical), GHSA-m6qr-m48x-3xhh (high) and GHSA-w3gc-668g-rf8f (high); ws 8.21.3 GHSA-37g9-w4hg-h9qr (high); minimatch 11.0.9 GHSA-3924-r96c-gp9w (low). All returned paths are development dependencies through ESLint/typescript-eslint or jsdom/Vitest. The raw scanner severity has not been changed.

Exploit prerequisites are Windows batch/argument spawning with attacker-controlled inputs for cross-spawn, a reachable affected automatic-pong WebSocket path for ws, or adversarial matcher-cache inputs for minimatch. The feature changes generated frontend contract data only, changes no dependency/lockfile, runs Linux validation, adds no WebSocket listener, and introduces no new tool-input trust boundary. No realistic new F0013 runtime exploit path was found, so these preexisting development-tool findings do not block this bounded feature. They remain real maintenance risk for the development environment.

Remediation: Frontend Developer + DevOps update affected direct/transitive toolchain dependencies, rerun lint/build/tests and full audit, and separately qualify Windows tooling if supported. Target: 2026-12-19. Follow-up: F0013-SEC-01.

### F0013-SEC-02 — Stale ontology authorization caller trace

Severity: low. Location: `engine/packages/brain-ontology/src/brain_ontology/service.py:100`; evidence: `artifacts/security/auth-mutator-callers.txt`, `role-service-gate-read.txt`, and stale routing receipt `kg-routing.txt`.

The graph's caller list for `AuthorizationExecution.mutate` omits the existing ontology service helper. Raw source directly confirms the authorization wrapper and scope check, and the actual denied-install/activation tests pass. This is a security review traceability gap, not an observed runtime authorization defect. A later reviewer relying only on the graph could omit this protected operation.

Remediation: Architect reconcile the actual service helper caller through authored bindings/current source graph generation at F0013 G7, regenerate and rerun the caller query. This is a mandatory F0013 completion obligation before PM closeout, not a deferral to another feature. Target: 2026-12-12 / G7. Follow-up: F0013-G7-caller-reconciliation.

## Recommendation Disposition

- [medium] Refresh the existing frontend development toolchain advisories F0013-SEC-01 and re-audit by 2026-12-19; no new F0013 runtime exploit path was found — owner: Frontend Developer + DevOps; follow-up: F0013-SEC-01
- [low] Reconcile the ontology service authorization caller trace at mandatory F0013 G7 before PM closeout — owner: Architect; follow-up: F0013-G7-caller-reconciliation

The medium item is deferred for owned maintenance; no operator acceptance is implied by this review. The low item remains a required in-feature G7 delivery item. No high/critical recommendation or scan waiver requires mitigation acceptance.

## Result

Review in progress. Final source correction proof and refreshed exact-source scans are pending.
