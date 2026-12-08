# Independent Architect / Code Review — F0010 remediation

- Reviewer: Codex / Architect and Code Reviewer lane (`architecture_audit`)
- Date: 2026-12-07
- Run: `2026-12-07-f3dec3e8`
- Independent scope: C1 actor attribution and versioned history contract, CR-L2 review-decision lookup, CR-L3 lifecycle validator relocation.
- Independence limit: this lane implemented C2 Rule R and does not independently approve its own implementation. The separate Code/Security lane owns that review.

Result: APPROVED

No Critical, High, Medium or Low findings remain in the independently reviewed source scope. This is a code/design verdict; final PostgreSQL, coverage and lifecycle completion remain the owning validation lanes' gates.

## C1 — actor attribution and immutable contracts

`engine/packages/brain-persistence/src/brain_persistence/change_history.py:68–101` resolves attribution through the version's canonical commit and that commit's `authorization_decision_id`, filtering an allowed, successful COMMIT authorization audit. It never derives the original actor from the current reader or review decision. Missing, ambiguous or invalid historical attribution becomes null rather than an invented identity. Discovery adds `METADATA_UNAVAILABLE`; source READ authorization still precedes materialization and disclosure. The added lookup selects commit/principal identifiers and scalar actor-kind metadata, not the full audit payload or user content.

`engine/packages/brain-provenance/src/brain_provenance/change_history.py:39` selects `change-history-result/v2`. The new `planning-mds/schemas/change-history-result-v2.schema.json:72–77` requires `actor_kind` on every change; lines 115–122 permit only user/service/agent/null; lines 172–205 force an explicit INCOMPLETE + METADATA_UNAVAILABLE result for null attribution. Existing result-byte/depth limits and whole-result output validation remain in place.

The released v1 schema is retained: `git diff` is empty for the authored, root snapshot, installed Python-bundle and generated experience v1 schema paths. `scripts/contracts/sources.yaml:731–769` retains v1 for compatibility and registers the active v2 reader. `engine/packages/brain-contracts/tests/test_schema_runtime.py:320` explicitly demonstrates that actor-less historical v1 remains valid while v2 requires attribution. Provenance unit cases cover all three actor kinds, explicit unknown metadata, invalid kinds and omitted attribution; PostgreSQL history tests distinguish an original service actor from a current user reader and retain denied-source refusal assertions.

## CR-L2 — bounded review-decision lookup

`engine/packages/brain-persistence/src/brain_persistence/repositories.py:734–769` replaces loading every complete version with a single-column, at-most-one-row existence result. The evidence subquery correlates to each outer version and uses JSONB array containment with the evidence UUID converted to its persisted string representation. The review subquery correlates on that version's stored review-decision id and retains both the original-item assertion and corrected-assertion linkage alternatives. The outer query restricts slot, tenant and knowledge base.

There is no current-version or arbitrary history-depth restriction, so the optimization preserves old valid links. Application memory and transferred results are bounded; PostgreSQL may still examine historical rows while finding a match. `engine/tests/integration/test_f0010_review_linkage.py` adds a historical-evidence case after 32 supersessions, plus unrelated-slot and wrong-tenant negatives. Runtime execution of that new query remains part of the pending PostgreSQL gate.

## CR-L3 — lifecycle package boundary

The validator and substitution checks moved intact to `engine/packages/brain-contracts/src/brain_contracts/lifecycle.py`. Domain retains the pure enum and stable rejection type. Contracts already depends on domain, so the direction follows SOLUTION-PATTERNS and removes the former domain-to-contracts runtime import. The original lifecycle conformance and substitution fixtures moved to the contracts test package; no event recording, route or new persistence behavior was added.

## Validation observed and limits

- Inspected raw `artifacts/contracts-conformance.txt`: PASS, 576 cases, 1,728 language results, zero mismatches.
- Inspected raw `artifacts/mypy.txt`: no issues in 150 source files.
- C2 implementation lane ran the existing container's `/tmp/f0021-engine-venv/bin/python -m pytest packages/brain-temporal/tests -q --no-cov`: 178 passed; Ruff passed for those five edited temporal files. This is implementation evidence, not independent C2 approval.
- At this review checkpoint, `artifacts/final-engine-suite.txt` records an initial collection failure (42 errors, including missing `brain_provenance` in the selected interpreter). Final runtime verification is pending; this report does not claim the engine suite, PostgreSQL or coverage gate passed. The root/QE lane must retain that failure and record the corrected-environment rerun before closeout.
- Formal ADR-0083 acceptance remains an explicit operator decision. This code review neither accepts the ADR nor declares the feature closeout complete.

## Remediation ownership

No additional source rework is requested in the independent scope. Root/QE own final runtime verification and evidence closeout; Code/Security owns independent C2 review; the operator owns ADR acceptance.
