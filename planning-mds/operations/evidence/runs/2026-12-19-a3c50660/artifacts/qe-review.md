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
