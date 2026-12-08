# F0010 remediation — independent code and security source review

- Reviewer: Codex / delegated Code Reviewer and Security role
- Date: 2026-12-07
- Baseline: `270c521d81f8da689719520ec4af2e2db7bd5261`; candidate: remediation working tree
- Scope: independent C2 Rule R fix, CR-L2 query replacement and CR-L3 package boundary; security controls around the consolidated changes.
- Result: APPROVED for the inspected source changes. No new critical/high code or security finding.
- Independence: this reviewer implemented C1 history attribution. Its independent acceptance belongs to the Architect lane; this report does not self-approve C1.

## C2 — Rule R

Compared ADR-0083 D3 Rule R with `brain_temporal/change_policy.py`, `brain_temporal/commit.py` and the changed temporal unit/integration tests directly.

- Reviewed `CORRECT` to `NOT_STATED`/`NOT_FOUND` now enters the predecessor-copy path for STATE and EVENT, and the equivalent missing-answer path for ETERNAL. Rule R's PRESENT predecessor and same-range requirements are enforced.
- `_commit_retraction` compares complete bound objects, retaining instant, granularity and zone equality. It copies the predecessor's start basis and attestation instead of deriving new dates from absent positive evidence.
- `_write_retraction` persists the proposal's actual reason. A correction remains `corrected`; a retraction remains `retracted`.
- The verified CORRECT decision, reviewed-content match, expected-current-version check, slot serialization and existing transaction/outbox path remain in place. Corrected changes still call `require_commit_sources` with the real `source_access`; predecessor attestation disclosure checks remain before the write.
- `test_corrected_missing_answer_copies_predecessor_temporal` covers every TemporalKind and both missing states; the changed-bound negatives check complete zone metadata. PostgreSQL tests inspect stored temporal metadata, reason/change linkage and before/after recorded-time reads, and refuse changed bound precision/zone without a fact write.

No correctness or authorization regression found in the C2 source change. Final container/PostgreSQL execution remains a separate QE evidence gate.

## CR-L2 — review linkage query

Inspected `SqlAlchemyFactCommitRepository.resolve_review_decision` directly. The replacement uses correlated EXISTS predicates over the complete slot history and a one-row result rather than loading all versions/evidence into Python. Evidence linkage and both review-item/corrected-assertion linkage remain expressible; tenant and knowledge-base predicates tighten the outer lookup. The review audit proof and reviewed-value resolution remain unchanged. The change does not silently truncate eligible history.

## CR-L3 — lifecycle validator boundary

Compared the moved `brain_contracts.lifecycle.validate_event` with the original domain implementation and its relocated contract-package tests. The event vocabulary/rejection types remain in brain-domain; contracts imports domain. Substitution checks, stable rejection codes, closed schema validation and exception sanitization are retained. The domain package no longer imports brain-contracts. No new recording workflow, deletion or persistence behavior is introduced.

## Security assessment and limits

Reviewed server-side authorization, input/output contract validation, current evidence-source checks, decision/audit linkage, transaction failure safety and lifecycle separation. No new route, role, grant, credential, outbound call or model behavior was introduced by these fixes. Parameterized SQLAlchemy clauses use stored UUIDs and static operators; no user-controlled SQL interpolation was added.

C1 uses durable canonical-commit/AuthX attribution rather than the current history reader's identity. Unknown historical attribution is explicit null metadata under the new v2 contract with INCOMPLETE/METADATA_UNAVAILABLE. The released v1 source and its existing conformance cases are retained. Independent C1 design/code review is recorded by the Architect lane.

The audit lane previously read the prior run's dependency, secrets, SAST and DAST raw artifacts and confirmed the earlier review-decision-without-audit fix in source/tests. Those historical outputs are not claimed as fresh remediation scans. This source-review report neither substitutes for final container test/coverage/portable conformance results nor approves a skipped security scan; QE/Security aggregate closeout must cite the remediation's actual scan outputs or complete waivers.

## Evidence inspected

- `planning-mds/architecture/decisions/ADR-0083-reason-aware-change-semantics-and-lifecycle-events.md`, D2–D4a.
- `engine/packages/brain-temporal/src/brain_temporal/{change_policy.py,commit.py}` and changed temporal unit tests.
- `engine/tests/integration/test_f0010_retraction.py`, Rule R positive/negative tests.
- `engine/packages/brain-persistence/src/brain_persistence/repositories.py`, `resolve_review_decision`.
- `engine/packages/brain-contracts/src/brain_contracts/lifecycle.py` and `tests/test_lifecycle.py`.
- `engine/packages/brain-domain/src/brain_domain/lifecycle.py`.
- C1 schema/reader/inventory changes and immutable-v1 compatibility assertions; independently accepted in the Architect lane.

No production edits were made during this independent C2/CR-L2/CR-L3 review.
