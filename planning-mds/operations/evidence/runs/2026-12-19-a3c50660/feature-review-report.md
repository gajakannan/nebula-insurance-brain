# Feature review — F0014 / PR #90

## Decision

**CONDITIONALLY DONE — remediation or explicit mitigation acceptance required before merge.**

Reviewed PR head `b8cf066c836b0f895ea2fa3532759781e731df3c` against `origin/main` (`fb9ae354a15e79222af55abfadb36305b7a528ee`). Mode: candidate-audit because PR #90 is OPEN. Selected canonical feature run: `2026-12-18-bfac554b`, already at G8/Archived. Review run: `2026-12-19-a3c50660`.

Required evidence validation PASS; critical 0, high 2, medium 3, low 1. `gate_policy.py --profile review-family --variant feature` computes CONDITIONALLY DONE (`artifacts/fr4-policy.txt`). This is not merge approval. Each high has a remediation owner, proposed mitigation and reviewer-requested target **2026-12-21, before merge**; owner/operator acceptance is **pending**, and no justification or risk acceptance is inferred. Route fixes to the original lifecycle owners and rerun the affected tests/reviews/evidence gates. The audit performed no repairs.

## Findings By Severity

| ID | Severity | Owner | Finding / exact raw location | Required follow-up |
|---|---|---|---|---|
| SEC-FR14-01 | High | Security lane; remediation Backend Developer | `engine/apps/api/src/brain_api/routes/packages.py:44` captures old member keys, while line 54 reads a newer completeness result. A concurrently added restricted member can appear in the response without authorization. | Bind authority and returned result to one consistent package snapshot or safe locking; add PostgreSQL concurrent-member regression. Proposed date 2026-12-21; acceptance pending. |
| ARC-F14-01 | High | Architect; implementation Backend Developer | `engine/packages/brain-ontology/src/brain_ontology/compiler.py:639` excludes the existing release output lock from version history, allowing changed profile content at the same version on ordinary recompilation. | Retain relevant prior lock, preserve unchanged recompilation, and add same-release version-conflict regression. Proposed date 2026-12-21; acceptance pending. |
| ARC-F14-02 | Medium | Architect | `engine/apps/api/src/brain_api/errors.py:346` maps malformed `/packages/` UUIDs to 422, contradicting authored API's 400. | Align error contract and verify malformed-ID response. |
| FR-DEV-01 | Medium | DevOps | `.github/workflows/ci-gates.yml:215` runs new neuron PostgreSQL suites without their required environment; DB-enabled steps omit them. | Select new suites with migration-admin URL and require PostgreSQL; retain zero-skip CI proof. |
| PM-FR14-01 | Medium | Product Manager | `planning-mds/features/archive/F0014-document-profile-model/acceptance-criteria-checklist.md:3` says no observed proof and all 57 rows remain Not started despite Done closeout. | Reconcile AC dispositions to raw proof and new findings. |
| ARC-F14-03 | Low | Architect | Newly authored endpoint and profile-authoring schema nodes have no incoming references/bindings (`artifacts/architect-orphans.txt`). | Add retrieval relationships or justified exemption. |

Evidence drift: prior universal authorization and 57/57 completion assertions are contradicted by the new behavioral witnesses. Existing medium/low accepted maintenance items remain historical follow-ups, not new duplicated findings. The original single-agent review exception was acknowledged by the operator; this audit supplies independent reviewers.

## Completion Checks

Six role lanes completed, with paired lanes sharing agent slots and independent report ownership. Detailed unchanged role sections follow below. S0003 AC3 and S0007 AC3 are challenged by concrete reproductions. Remaining story surfaces have feature-scoped test mappings and runtime receipts; test presence is not equated with universal correctness. UI checks are inapplicable: generated contracts only. No live deployment, new full-suite run, or live PostgreSQL race reproduction is claimed. Security uses a deterministic execution of the unchanged route with modeled collaborators; the compiler witness runs the actual compiler in a disposable copy.

Coverage independently recomputed: **1466/1580 = 92.8%**, above the 80% floor. Scoped raw execution receipts show **250 engine + 27 neuron passing tests**, zero skips. Full-suite runtime failures, host compensating proofs, opt-in live skips and converter stand-in limitations are preserved in the QE lane. Current composed release independently recompiles byte-identically. The old manifest head is qualified by postclose receipts covering the current release digest, not treated as proof that tests are missing.

## Validation Evidence

Every required check exited 0. The FR2 driver uses the operator-required candidate G6 substitution, with explicit product root on trackers; `/tmp/fr90_gates.py` adapts the driver in memory and is copied to `artifacts/candidate-gate-adapter.py` for reproducibility. Framework/spec source remains unchanged.

| Check | Exit / result | Raw artifact |
|---|---|---|
| Feature evidence, F0014 run 2026-12-18-bfac554b, stage G6 | 0 / PASS | `artifacts/fr2-candidate-raw.txt` |
| Trackers, explicit bound product root | 0 / PASS, errors 0 warnings 0 | `artifacts/fr2-trackers-raw.txt` |
| KG `--check-symbols` | 0 / PASS; two unused-edge-type warnings | `artifacts/fr2-symbols-raw.txt` |
| KG `--check-drift` | 0 / PASS; same non-blocking warnings | `artifacts/fr2-drift-raw.txt` |
| Framework templates | 0 / PASS | `artifacts/fr2-templates-raw.txt` |
| Story-index currency | 0 / byte-identical | `artifacts/fr2-story-currency.txt`, empty `artifacts/story-index-currency.diff` |

The real story generator ran with its canonical argument; a write interceptor captured only STORY-INDEX.md into this review run, leaving the canonical tracker untouched (`artifacts/story-currency-adapter.py`). The driver did not preserve validator stdout, so checks were repeated solely to retain raw output artifacts; both attempts passed. Lifecycle log includes exit codes, summaries and artifact paths. FR0–FR4 are recorded in gate-decisions.md; command telemetry is in commands.log.

## Artifact Trace

Scope: `action-context.md`, `artifacts/changed-files.txt`, `artifacts/locked-refs.txt`. Canonical selected manifest is read at `planning-mds/operations/evidence/runs/2026-12-18-bfac554b/evidence-manifest.json`; feature index `latest-run.json` points to that run. Concrete raw artifacts underlying every lane are cited below and in `artifact-trace.md`.

- Security witness: `artifacts/package-read-interleaving.py`, `artifacts/cs-package-read-interleaving.txt`.
- Compiler/error-contract witness: `artifacts/architect-functional-witness.py`, `artifacts/architect-functional-witness.txt`.
- Coverage: `artifacts/coverage-recomputed.json`; current release check: `artifacts/qe-current-release-check.txt`.
- Role reports: `artifacts/pm-review.md`, `architect-review.md`, `qe-review.md`, `code-review.md`, `security-review.md`, `devops-review.md` (all under artifacts).


---

# Product Manager — F0014 completion audit

Reviewer: Codex / product-manager, 2026-12-19. Product root `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Review run `2026-12-19-a3c50660`; canonical run `2026-12-18-bfac554b`; reviewed head `b8cf066`. No feature repairs.

## Requirements Satisfaction

The eight Done stories contain 57 acceptance criteria (S0001 7, S0002 6, S0003 7, S0004 7, S0005 8, S0006 11, S0007 6, S0008 5). Requirements and approved reconciliation in `planning-mds/features/archive/F0014-document-profile-model/feature-assembly-plan.md` govern this audit. The QE lane maps every AC to raw test functions and exact runtime artifacts; those mappings establish test coverage, not universal correctness.

| Story | Audit disposition | Concrete evidence and qualification |
|---|---|---|
| S0001 | Delivered, with immutable-version qualification | `engine/packages/brain-ontology/tests/test_f0014_profiles.py:76`; ARC-F14-01 challenges same-release version-conflict enforcement |
| S0002 | PASS | Vocabulary-only release/module tests in that file at line 424; no loss-run extraction or claims semantics promised |
| S0003 | FAIL AC3 for same-release profile changes | Existing compile checks pass, but independent compiler witness accepts another digest for the same ref; ARC-F14-01 |
| S0004 | PASS | `engine/tests/integration/test_f0014_documents.py:145`, correction/recompute at line 202; new classification rather than historical mutation |
| S0005 | PASS with existing explicit-profile-path follow-up | `neuron/tests/integration/test_f0014_submission.py:65`; worker no-model/content-only proofs; original CR-F14-01 remains owned by AI Engineer for F0015 |
| S0006 | PASS | `engine/tests/integration/test_f0014_documents.py:397`, concurrency at line 493; truthful correction may produce two declarations members per story Edge Cases line 36 and AC10, so this is not misreported as a cardinality defect |
| S0007 | FAIL AC3 for concurrent membership addition | Source story line 24 requires denial on any unreadable package member; route at `engine/apps/api/src/brain_api/routes/packages.py:44` freezes keys before loading a later result. SEC-FR14-01. Malformed-ID contract drift is separately ARC-F14-02 |
| S0008 | Evidence PASS with regression wiring follow-up | Current-release compile independently passes; scoped postclose raw artifacts show 250 engine + 27 neuron tests. Coverage 92.8%. FR-DEV-01 identifies missing ongoing neuron PostgreSQL CI selection |

No UI is required (PRD D1); generated frontend contracts are the frontend slice. Forms-schedule assertion seeding is explicitly synthetic and accepted in A9. Loss-run semantic extraction, OPEN route activation, and profile workbenches remain outside F0014. No invented insurance rule is used.

## Findings By Severity

### PM-FR14-01 — medium — Archived acceptance checklist contradicts completion state

Owner: product-manager. `planning-mds/features/archive/F0014-document-profile-model/acceptance-criteria-checklist.md:3` says none of the 57 ACs has observed proof, and lines 7–63 all say Not started. `STATUS.md:3` and `STATUS.md:153` declare Done/Archived and 57/57 proved; raw tests and runtime receipts establish that evidence exists. This is evidence/documentation drift, not proof that all implementation is absent. Closeout leaves an explicitly named acceptance tracker stale and cannot be used as an internally consistent AC disposition. Route to PM closeout rework: reconcile every AC with concrete proof or a finding rather than blanket completion. No audit repair made.

## Signoff and Closeout

`STATUS.md:43` defines eight required roles. Its Story Signoff Provenance has 64 rows (eight stories × eight roles), dated 2026-12-19 with identity, verdict and canonical evidence paths; `signoff-ledger.md` mirrors those rows. Scope cells mark frontend only for S0007, while the feature-wide ledger includes all required roles. Raw files exist. Prior approval is not substituted for independent review.

Canonical `gate-decisions.md:9` records proceeding without a fresh plan-review; line 12 records the operator's acknowledgment of author/reviewer independence limitations. These recorded decisions prevent misclassifying the known exception as unacknowledged. This audit provides fresh role reviews. `pm-closeout.md` lists owners and follow-ups and acceptance lines for the original medium/low recommendations; none of those accepts the newly found high issues.

## Tracker Sync

Registry line 93, roadmap Completed line 126 and review history line 133, blueprint lines 300–308, story index lines 176–187, and `kg-source/features/F0014.yaml:3` agree on the archive path and completion state. ROADMAP's Last Reviewed remains dated 2026-12-15 and explicitly historical; its 2026-12-19 completion history makes the transition clear. Story index regeneration is byte-identical. The new behavioral findings mean the earlier completion judgment needs owning-role rework; this review does not rewrite it.

## FR3 self-review / limitations

Raw criterion, route, test and machine-readable witness paths were checked. Signoffs are verified as recorded evidence, not treated as proof that the new issues do not exist. Exact new findings are owned by their respective lanes, with no duplicate PM high. The manifest's old `scm.head_ref=a6e1746` is qualified by the canonical README Post-closeout CI fix section and current-digest postclose compile/test receipts; it is not used to allege missing postclose tests. No fresh deployment or full test suite is claimed. Counts: critical 0, high 0, medium 1, low 0 new PM findings.

---

# Architect — FR1 completion review and FR3 self-review

Reviewer: Codex architect lane. Date: 2026-12-19. Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Scope: F0014, PR90, head b8cf066; selected feature evidence run 2026-12-18-bfac554b. Verdict: architectural rework required (one High, one Medium, one Low).

## Findings

### ARC-F14-01 — High — same-release compilation bypasses profile version immutability

Owner: Architect (versioning contract); route implementation and regression to Backend Developer via targeted feature rework. Raw source: `engine/packages/brain-ontology/src/brain_ontology/compiler.py:639` passes `exclude=output_dir` to the committed profile history lookup. Consequently, when recompiling the ordinary `ontology/releases/insurance-documents/1/release.yaml` request, the sole existing lock containing the profiles is excluded. A changed profile retains `@1` while compilation accepts a new digest. This contradicts `planning-mds/features/archive/F0014-document-profile-model/F0014-S0003-release-profiles-with-an-exact-ontology-release.md:24` (AC3) and ADR-0085 D1's conflict against any committed release lock.

Concrete reproduction: `artifacts/architect-functional-witness.py`, executed with `engine/.venv/bin/python`, creates an isolated temporary copy of ontology, profiles and planning documents, changes only the label of `gl-coverage-form@1`, and compiles its existing request in place. `artifacts/architect-functional-witness.txt` records ACCEPTED with existing lock digest `b017270dd8949a27d13c36d3bb2e16248d76df334e0a2b5cfb22328355d8f866` and new digest `73b4c325a5b69a468fee773a2ea0bf5dd4cfdae03c2ef0720cccad97f8b92fbf`. No product source or canonical evidence was changed. The separate full-history call returns PROFILE_VERSION_CONFLICT for the same mutation. This is a functional compiler proof, not a claim based solely on post-signoff source changes.

Impact: changing an already locked profile through its original release request bypasses the promised mandatory version bump. Profile refs can denote different contents across rebuilt release artifacts; installation-time digest enforcement is not a substitute for compile-time AC3. Existing test `engine/packages/brain-ontology/tests/test_f0014_profiles.py:339` places changed requests in a different output directory, so it does not exercise this common same-directory rebuild path.

Requested mitigation: preserve the current output lock in profile version history, explicitly handle unchanged recompilation, and add a regression for a changed profile compiled through its existing release request. Owner Architect; target 2026-12-21 (reviewer-requested date, pending owner/operator acceptance). No acceptance is asserted.

### ARC-F14-02 — Medium — malformed package ID returns an undocumented response

Owner: Architect (API alignment); implementation route Backend Developer. `planning-mds/api/brain-api.yaml:171` specifies 400 for malformed identifiers. `engine/apps/api/src/brain_api/routes/packages.py:39` uses a UUID path parameter, but `engine/apps/api/src/brain_api/errors.py:346` applies the sanitized 400 branch only to `/content/`; packages fall through to 422 with `validation_error` and detailed validation text at line355. The installed handler witness in `artifacts/architect-functional-witness.txt` returns 422 for `/packages/not-a-uuid` and 400 for `/content/not-a-uuid/profile`. Consumers following the authored/package-delivered contract receive an unsupported response. Align the new route's invalid-ID mapping and add a route-level malformed-ID contract regression. Witness invokes the installed handler directly; it is not represented as a live HTTP/authorization test.

### ARC-F14-03 — Low — three new graph nodes are orphaned

Owner: Architect. `artifacts/architect-orphans.txt` reports no incoming refs/code bindings for `endpoint:content-artifact-profile-get`, `endpoint:package-completeness-get`, and `schema:document-profile-authoring-v1`; validator exits0 with warnings. Their authored nodes exist at `planning-mds/kg-source/nodes/endpoints/endpoints.yaml:87`, line101 and `planning-mds/kg-source/nodes/schemas/schemas.yaml:356`, but the F0014 feature/story mapping does not connect them. New capability bindings exist in `planning-mds/kg-source/bindings/f0014.yaml`; these do not make the endpoint/schema nodes reachable through their own incoming relationships. Add appropriate feature/story and binding references, or document a justified exemption. This is a retrieval follow-up, not a failed required validator.

## Completion checks and evidence

- Assembly R11–R16 and rework R7–R10 inspected against raw classification/selection/package/store/completeness/read-route/migration code. Selection is chosen at submission; content-only is distinct; correction recomputation locks packages; append-only tables and empty-package deferred constraint exist. Reads return recorded metadata, not canonical facts.
- The initial apparent second-declarations invariant gap was discarded: S0006 AC10 and its explicit Edge Cases accept truthful corrections producing a second declarations member; the evaluator handles conflicting trigger values. No finding is retained for the accepted correction path.
- ADR-0085 is Accepted, with recorded G4 acceptance provenance. Vocabulary/module/profile scope and the distinct extraction binding match the assembly intent. No UI surface is required; frontend scope is generated contracts.
- Feature-run `g0-assembly-plan-validation.md` and `kg-reconciliation.md` were checked against exact cited raw artifacts `artifacts/g7-kg-symbols-delta.txt` and `artifacts/g7-kg-drift-delta.txt`, both PASS. Current read-only recompilation/check of foundation, insurance-gl and insurance-documents is byte-identical (`artifacts/architect-release-check.txt`, exit0). Green current recompilation does not detect ARC-F14-01.
- Post-signoff archive-path changes include profile `sources[]`, so several digests changed. Coordinator/QE checked postclose worktree proof; this lane does not claim the current artifacts lack test evidence solely from a stale manifest head.
- `risk.py F0014 --view routing` reports the shared semantic-interpretation-run node score9, with ownership concentration and shared-path coupling (`artifacts/architect-risk.txt`). This is a heuristic maintenance signal, not a critical finding. Retain independent worker review, owner acknowledgement and regression coverage. Required validation outcomes are owned by FR2 and are not reinterpreted by this lane.
- No deployment/migration was performed: operational execution belongs to the separate DevOps/QE lanes. No product generator or repair was run. Dynamic schema/runtime and coverage adjudication belong to QE; security execution belongs to Security. The malformed-ID witness tests the actual handler in isolation, and the compiler witness uses the actual compiler on disposable copies.

## FR3 self-review

All retained findings cite raw source or executable evidence, with exact paths/lines and practical impact. No finding relies on prior role PASS summaries. The temporary reproduction failure due to omitted planning-file dependencies was corrected in the disposable harness and logged; the final witness exits0. Prior test results are not represented as fresh full-suite runs. Severity counts: critical0, high1, medium1, low1. High owner/mitigation/date are proposed and remain pending acceptance; no reviewer repair or acceptance occurred.

---

# Quality Engineer — F0014 completion audit

Reviewer: Codex / quality-engineer, 2026-12-19. Product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Review run `2026-12-19-a3c50660`; selected run `2026-12-18-bfac554b`; head `b8cf066`. Read-only; no feature repairs.

## Decision

Test evidence and coverage PASS WITH RECOMMENDATIONS. No new critical/high QE findings. The new CI omission is owned by DevOps as FR-DEV-01; it does not erase the observed feature-scoped execution evidence.

## Completion checks

All 57 ACs have concrete tests or scoped artifact proof. S0001 (7): `engine/packages/brain-ontology/tests/test_f0014_profiles.py:76` through `:238` exercise digest, five refusal reasons, conditionals, OPEN rejection, overlap, kind, offline CLI. S0002 (6): same file `:424` through `:520` exercises exact dependencies, required terms, WC source, core specialization, vocabulary-only and deterministic identity. S0003 (7): same file `:284` through `:375`, plus `engine/tests/integration/test_f0014_documents.py:40`, `:86`, `:116` cover compile/install/activation. S0004 (7): integration file `:145` through `:291` covers durable/audited declaration, refusal, correction and concurrency. S0005 (8): integration file `:321`, `:362`, `:378`; `neuron/packages/brain-ingestion/tests/test_f0014_worker.py:178`, `:219`, `:239`; `neuron/tests/integration/test_f0014_submission.py:65`, `:204`; `engine/tests/integration/test_f0014_delivery.py:32` cover selections/modules, lease mismatch, no-model content-only and importer equality. S0006 (11): `engine/packages/brain-documents/tests/test_f0014_completeness.py:92` through `:242`, integration file `:397`, `:434`, `:468`, `:493`, `:723` cover package states/edition/digest/correction/trigger conflicts/cardinality/concurrency. S0007 (6): integration file `:545` through `:686` and `test_f0014_contracts.py:25`, `:37` cover reads, uniform denial, revoked membership, empty set, method/auth/input and observed schema. S0008 (5): `neuron/tests/integration/test_f0014_cases.py:104`, `:230` implement the selection/package scenarios; `:272` explicitly labels seeded schedule assertions synthetic; `:358` checks unchanged fact counts. CI release checks are `.github/workflows/ci-gates.yml:50` and `:158`; raw semantic example/contract evidence was read from manifest-cited role reports and raw case/compile receipts.

Raw execution checked under selected run `planning-mds/operations/evidence/runs/2026-12-18-bfac554b/`:

- `artifacts/postclose-engine-f0014.txt:1`: 250 passed, no skipped tests; `artifacts/postclose-neuron-f0014.txt:1`: 27 passed, no skipped tests. `commands.log:130` and `:131` bind those results to PostgreSQL container invocations after closeout.
- `artifacts/g2-engine-full-suite-final2.txt` ends with 2525 passed / 3 failed; failures name Docker-calling restores. `artifacts/g2-engine-restore-host.txt:1` shows 13 passing host restore proofs. This was not silently converted into a passing container full suite.
- `artifacts/g2-neuron-full-suite-final.txt:1` shows 302 passed / 36 skipped; report explicitly scopes skips to opt-in live vLLM/F0005 qualification. F0014's scoped rerun has zero skips.
- `artifacts/g2-f0014-cases-final.txt:1` and `artifacts/test-results/f0014-cases-receipt-final.json:1` record both scenario sets passing. `artifacts/g2-compile-check.txt:1` records three byte-identical releases and seven valid profiles.

The G2 compile receipt describes the pre-archive `3678955c...` release. The final commit `b8cf066` repoints sources to archived feature docs and changes module/profile digests. The selected run README's Post-closeout CI fix explicitly records this delta; `artifacts/postclose-compile-check.txt:1` names current `ontrel:sha256-a9c4dbba7f80338d2023eebce0b36d24bcd1daa113eefc6884686551f14a81f1`. Scoped postclose suites were recorded at 17:55:37 before the fix commit at 17:55:54, consistent with a worktree run. Independently reran `engine/.venv/bin/python -m brain_ontology.cli --root . compile --check ontology/releases/insurance-documents/1/release.yaml` during this audit: PASS with that current digest (`artifacts/qe-current-release-check.txt` in the review run). Thus the pre-closeout G2 compile receipt alone is not used as current-release proof. Manifest `scm.head_ref` still names `a6e1746`; metadata drift is routed to PM/Architect rather than duplicated as a QE finding.

## Coverage

Re-ran the cited `artifacts/coverage/compute-changed-coverage.py` at reviewed HEAD using exact cited raw JSON inputs, writing only `artifacts/coverage-recomputed.json` in this review run. Result matches canonical raw `artifacts/coverage/changed-lines.json:2`: 1466 / 1580 changed executable statements = 92.8%, above the 80% floor. No unmeasured row was emitted. Brain documents 638/684, ontology 319/327, seams 212/219, neuron 297/350 match the role report. Method explicitly excludes tests, migrations, generated code, fixtures and benchmarks (`compute-changed-coverage.py:32`); scripts run as separate processes and are not counted. The low worker CLI coverage is already accepted as QE-F14-01 (`pm-closeout.md:66`).

## Skips and limitations

No fresh full-suite execution was needed for this evidence audit: checked raw artifacts and independently recomputed coverage. UI/component/a11y/visual layers are inapplicable because frontend changes deliver generated contracts only. Live model behavior is explicitly outside F0014. Process isolation is not demonstrated by these case fixtures: `neuron/tests/integration/f0014_support.py:97` is an in-process supervisor stand-in, accepted as QE-F14-02 in `pm-closeout.md:67`; this report makes no fresh isolation claim. No load/performance claim is made. A CI regression wiring gap is recorded in the independently owned DevOps lane, not duplicated here.

## FR3 self-review

Verified that test/coverage conclusions cite raw tests, machine-readable coverage and execution artifacts, not prior role verdicts. Source test entry points and scenario assertions were inspected; scoped runtime failures/retries were distinguished from code failures. Prior recommendations are described as existing acceptances, not adopted as proof of behavior. Every skipped layer has a reason above. Counts: critical 0, high 0, medium 0, low 0 new QE findings.

---

# Code quality and merge readiness — F0014

Reviewer: Codex Code Reviewer lane, independent of feature author Claude; 2026-12-19.
Product: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
PR90 head b8cf066; diff origin/main..feature/F0014-document-profile-model; selected run 2026-12-18-bfac554b.

## Decision

No additional Code Reviewer-owned Critical/High findings. Merge readiness remains conditional on Security finding SEC-FR14-01, owned and counted once by Security. Earlier CR-F14-01 explicit-profile compatibility path remains a documented Medium maintenance follow-up; no duplicate finding is raised.

## Completion Checks

| Dimension | Raw evidence and disposition |
|---|---|
| Correctness and ACs | Directly inspected profile validation/matching/release checks (`brain_ontology/profiles.py`), classification recording/corrections (`brain_documents/classification.py`), package declare/add/recompute (`packages.py`), evaluator (`completeness.py`), read model and route, submission/job atomicity and worker/import changes. Concrete exception: Security's member-set race violates S0007 AC3; raw probe contradicts earlier universal passing assertion. |
| Architecture boundaries | Pure evaluator and selection rule have no persistence or external calls; SQLAlchemy storage/services remain separate from read routes. No new runtime service required. |
| SOLID/cohesion | Modules separate validation, authority, recording, selection, reads and persistence. Small pure helpers carry deterministic decisions. |
| Tests | `engine/packages/brain-documents/tests/test_f0014_completeness.py` directly exercises complete/incomplete/undetermined, triggers, editions, correction, ordering and empty-key refusal. Existing dynamic seven-test artifact confirms ordinary denied reads, not membership-add races. Full 57-AC/runtime/coverage accounting remains owned by PM/QE; this lane does not substitute report summaries for it. |
| Error handling | Named DocumentRefused reasons; integrity conflicts translated; profile mismatch terminal before work; content-only supervisor refusal terminal unsupported_targeting; routes retain uniform not-found. |
| Performance | Per-member/history lookups remain N+1, already accepted as CR-F14-02; no new immediate correctness failure from this at current scope. |
| Readability/naming | Clear feature/story/ADR rationale in module docs and WHY comments on non-obvious job and transaction decisions. No TODO/FIXME/debug matches in targeted changed runtime sources (`cs-debug-final.txt`, rg exit1 means no matches). |
| Acceptance mapping | S0001 validation, S0003 release bindings, S0004 classification, S0005 worker selection/content-only, S0006 completeness and S0007 read behavior correspond to reviewed seams; PM/QE own exhaustive story/AC disposition. Security exception must be corrected and re-proved. |
| Over/under-engineering | Straightforward per-concern modules; compatibility enqueue_extraction is deliberately retained for old regression/benchmark callers and already deferred to F0015. |

Source seams inspected: migration 0020 append-only/empty-member/downgrade behavior; `neuron/.../submission.py` caller-owned connection plus idempotent key; `document_worker.py:_verify_selection` selection/mode/pair checks; `engine/apps/worker/.../document_delivery.py:_selection_binding` importer checks; `content_publication.py` verifies classification/version before publication. Correction creating a second declarations kind is explicitly covered by S0006 AC10 and tests as conflict-to-UNDETERMINED; not reported as an unimplemented uniqueness guarantee.

## Existing reviews and risk

Prior `code-review-report.md` discloses author/reviewer identity and cannot itself establish independent review. This audit supplies a new independent changed-source review. Raw `gate-decisions.md:11` records primary-owner acknowledgment at G4; PM closeout lines 57–61 accept CR-F14-01..05 follow-ups. `artifacts/cs-worker-risk.txt` records high risk 7, hotspot rank2, primary owner gajapathi.kannan@live.com with bus-factor flag. Existing owner acknowledgment and this separate review address that process requirement; scope includes worker/importer regressions delegated to QE. Risk's file-count test-gap heuristic is not a substitute for changed-line coverage.

`artifacts/cs-diff-impact.txt` records 14 affected nodes including document-profile release/selection, package completeness, parse-once, assertion eligibility, assertion semantics, authorization decisions, contracts, runtime toolchain, backup/restore, ontology release and migration nodes. It reports a partial bounded view, not a complete graph audit; Architect owns KG alignment. No interface/base-class override changed in these seams; no implementer query needed. Tracker and generated symbol/drift validation remain the PM/Architect FR2 lanes.

## Findings and FR3 self-review

Code-owned new counts: Critical0 High0 Medium0 Low0. Security counts its one High separately. Existing accepted maintenance findings retained; no source or evidence repair.

All statements above point to raw implementation/tests or exact feature-run artifacts. Commands retained under review artifacts `cs-profile-rules`, `cs-document-mutations`, `cs-completeness`, `cs-completeness-tests`, `cs-submission`, `cs-worker-diff`, `cs-migration`, `cs-package-line-evidence`, `cs-debug-final`, `cs-worker-risk`, `cs-diff-impact`. Skips justified: no whole-repo lint/test rerun (required validation and runtime/coverage evidence owned by PM/QE; review made no code edits), no UI visual check (generated contracts only, no screen in scope). Full-repository code-reading and risk enumeration were not claimed; changed-source seams and high-risk shared worker were prioritized, with exhaustive raw package checks distributed across role lanes.

---

# Security completion review — F0014

Reviewer: Codex Security lane (independent of feature author Claude); 2026-12-19.
Product: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain
PR90 head b8cf066; feature run 2026-12-18-bfac554b; candidate-audit.

## Decision

One High finding, zero Critical. Required S0007 authority is incomplete during a concurrent package-member addition. Route to Backend Developer with Security Reviewer for targeted rework; approval of the earlier feature action does not cover this newly observed issue.

## Findings By Severity

### High — SEC-FR14-01: authorize the member set that produced the returned result

Location: `engine/apps/api/src/brain_api/routes/packages.py:44` (key capture), `:49`, `:53`, `:56`, `:59` (body loaded after authorization using captured keys).

The route reads and retains the member keys before acquiring any authorization/resource lock. A writer may then append restricted member B and commit its new completeness result before `execution.read` begins, while reader R can read old member A but cannot read B. The route authorizes A, `others()` still returns only the original keys, and `package_view` returns the newly committed result containing B's artifact UUID in `processing`, and potentially form/component identifiers. R receives 200 instead of S0007 AC3's uniform 404. This is a real unprotected interleaving even if the authorization layer locks A during body loading: the writer can commit before that lock is acquired.

Raw corroboration:

- `engine/packages/brain-documents/src/brain_documents/reads.py:88` discovers current member keys; `:104`, `:116`, `:117` fetch and expose the latest result separately.
- `engine/packages/brain-documents/src/brain_documents/packages.py:322` inserts a new member and `:334` recomputes completeness in the writer transaction. `completeness.py` writes all member artifact IDs into processing.
- `engine/packages/brain-security/src/brain_security/execution.py:387` authorizes `prepare_reads`; `:400` rechecks that same captured set. It does not rediscover package members.
- `engine/packages/brain-persistence/src/brain_persistence/session.py:15` uses the normal engine configuration without repeatable-read snapshot protection; `engine/apps/api/src/brain_api/deps.py:133` opens the route session with no package lock.
- `planning-mds/features/archive/F0014-document-profile-model/F0014-S0007-read-profile-selection-and-package-completeness.md`, AC3 requires denial when any member is denied; the route's own lines 3–6 make the same promise.
- Review-local `artifacts/package-read-interleaving.py` executes the unchanged production route function's AST with deterministic collaborator scheduling. `artifacts/cs-package-read-interleaving.txt` exits 0: A alone is authorized, yet the response includes restricted B. This is a route-level reproduction with modeled collaborators, not a live PostgreSQL concurrency test.

Owner: Backend Developer; Security Reviewer verifies. Proposed mitigation: bind member discovery, required authority and the exact returned completeness result to one consistent package snapshot, or serialize discovery/loading against member changes with a safe lock order. Add a PostgreSQL race regression that commits a denied member between initial discovery and authorization and expects 404. Reviewer-requested target: 2026-12-21, before merge. Owner/operator acceptance and mitigation acceptance: PENDING; no approval is inferred.

The earlier `security-review-report.md` claim of complete authorization is contradicted by current raw code and the reproduction. Record this evidence drift explicitly.

## Completion Checks

Input parsing and offline profile constraints are explicit in `classification.validate_declared`, `parse_scoped`, `profiles.validate_profile`, `check_against_release`. Mutation callers use ingest decisions and audit records; `authority.require_all` refuses empty/short/denied responses. Content-only jobs omit model binding and invoke ingest only (`document_worker.py:_content_only`); selected jobs verify persisted lease identity before work. SQL migration interpolation uses fixed table/reason constants, with append-only triggers and tenant/KB composite FKs. Read responses set private/no-store and nosniff. No new secret or dangerous configuration was observed. No source repair was made.

Manifest-cited raw scans were inspected using review-local `security-raw-summary.py`: engine 91 and neuron 194 dependencies have zero advisories in their final artifacts; frontend has two moderate advisories retained as existing maintenance. Semgrep has three constant-SQL/benchmark findings; gitleaks SARIF has zero results. Bandit parses all files (zero errors), has 461 results including assertion-heavy tests; eight Medium, two in migration constant interpolation, others in tests. The report's short scan summary is not used as proof of no race. `artifacts/security/dast-routes-dynamic.txt` in the feature run shows seven successful probes, none tests package membership changing during a read.

Package IDs returned by the profile route were considered separately: S0007 explicitly mentions package references in the edge cases, so this lane does not raise a second finding merely for exposing an opaque package reference from an authorized document. The confirmed issue above reveals completeness payloads including restricted member identifiers.

## Validation Evidence and FR3 self-review

Commands and exact source extracts: `cs-package-line-evidence.txt`, `cs-reads-line-evidence.txt`, `cs-writer-line-evidence.txt`, `cs-execution-read.txt`, `cs-db-isolation.txt`, `cs-raw-scan-summary.txt`, `cs-dast.txt`. Findings cite raw paths, not summaries; the coordinator also inspected the reproduction. Skips: no new whole-repository scanner or live DAST run, because this lane audits the manifest-cited raw scans and verifies changed source directly; no live PostgreSQL race run, explicitly limited to deterministic route proof. No claim of full runtime exploit reproduction. Review outputs only; existing feature package remains untouched.

---

# DevOps — F0014 completion audit

Reviewer: Codex / devops, 2026-12-19. Product root `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`; review run `2026-12-19-a3c50660`; selected run `2026-12-18-bfac554b`; HEAD `b8cf066`. RUN_DEVOPS=yes. No repairs performed.

## Decision

Deployability PASS WITH RECOMMENDATIONS: one new medium CI regression gap; zero critical/high DevOps findings.

## Findings by severity

### FR-DEV-01 — medium — New PostgreSQL submission/package cases are never selected with a database in CI

Owner: devops. Evidence: `.github/workflows/ci-gates.yml:215` invokes the generic neuron suite without `BRAIN_MIGRATION_ADMIN_URL`. The new harness `neuron/tests/integration/f0014_support.py:69` reads only that variable and skips at `:73` unless present (or fails only when the independently unset `BRAIN_REQUIRE_POSTGRES=1`). The PostgreSQL runtime-stack neuron steps at `.github/workflows/ci-gates.yml:393` and `:406` explicitly select only `test_document_process_recovery.py`, `test_content_worker_v2.py` and `test_worker_cli_enqueue.py`, using the older `BRAIN_TEST_POSTGRES_URL`. Neither `test_f0014_submission.py` nor `test_f0014_cases.py` is selected there. Thus fresh selection, content-only conversion and package scenario proofs can regress while this workflow stays green.

Impact: missing continuous regression protection for the newly shipped submission/worker/package composition. The locally recorded container proof is real (250 engine and 27 neuron scoped passes), so this is medium rather than an unproved required AC or a release blocker. Rework route: DevOps targeted CI change in the feature lifecycle; select both new neuron integration files in a PostgreSQL-enabled step with `BRAIN_MIGRATION_ADMIN_URL` and `BRAIN_REQUIRE_POSTGRES=1`, then retain a zero-skip result. No target date or operator acceptance is invented by this audit.

## Completion checks / raw evidence

Runtime preflight precedes G2 testing: selected-run `artifacts/g1-postgres-readiness.txt:1` shows healthy PostgreSQL and Authentik containers, PostgreSQL 18.6 and extensions, `SELECT 1`, Alembic 0019. `artifacts/g1-engine-postgres.txt:1` and `artifacts/g1-neuron-postgres.txt:1` show container connectivity. Subsequent F0014 owned databases migrate to head via `neuron/tests/integration/f0014_support.py:83` and the engine test harness; scoped result artifacts show 250 and 27 passes. Full engine's three Docker restore failures have 13 passing host proofs in `artifacts/g2-engine-restore-host.txt:1`.

Migration is additive and retained-history aware: `engine/migrations/versions/0020_f0014_document_profiles.py:234` adds the nullable legacy-compatible run column; `:255` enforces a nonempty package at commit; `:272` installs append-only truncation guards; `:307` checks retained history before downgrade and `:328` refuses populated rollback. Runbook `planning-mds/features/archive/F0014-document-profile-model/GETTING-STARTED.md:9` requires migration before use, and explains changed CLI flags/content-only limitations.

CI new release reproducibility and profile validation are concretely wired at `.github/workflows/ci-gates.yml:50`; host minimum Python check at `:158`; `brain_documents` mypy at `:155` and PostgreSQL coverage gate at `:320` enforce 80%. No new service/port/env/secret is introduced by F0014's CI diff or runbook. Changes add the workspace package and locked dependencies. Prior feature evidence records images built and rerun after locks changed; this audit does not claim to rebuild/deploy images itself.

Docling validation image limitation is explicit: selected-run `artifacts/runtime/Dockerfile:1` adds libgl1/libglib2.0-0/libgomp1/libxcb1 over the validation image. This run-local image supplied the passing conversion evidence. The committed validation stage still needs those libraries for self-contained conversion. Existing DEV-F14-01 / CR-F14-05 acceptances in `pm-closeout.md:61` and `:68` retain DevOps ownership and next-conversion-feature follow-up; no additional duplicate finding is counted. Migration ordering is likewise accepted DEV-F14-02 (`pm-closeout.md:69`).

## Skips and FR3 self-review

No live deployment, dependency reinstall, image rebuild, service restart or database write was performed: audit uses exact manifest/report-cited raw artifacts and the current CI/migration/runbook source. New secrets/services are inapplicable. Original deployment limitations are preserved, not silently repaired. FR-DEV-01 has concrete selecting/skipping code and exact line citations; it is a deterministic wiring gap without needing CI access. Counts: critical 0, high 0, medium 1, low 0 new findings.
