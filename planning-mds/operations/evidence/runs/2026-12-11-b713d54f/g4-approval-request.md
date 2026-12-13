# F0013 Approval Request

Prepared by: Codex / Product Manager. Date: 2026-12-12.
Run: 2026-12-11-b713d54f. Decision: PENDING operator response.

## Delivered Scope

Seven stories and all 46 acceptance criteria have observed evidence. The implementation delivers insurance-core and general-liability modules (89 new terms), a deterministic composed release, release-scoped qualified GL money predicates, authoritative stored-basis validation, exact currency/precision refusals, production-IRI examples, and reproducible CI/validation-image checks. Foundation declarations/digest, legacy rows, recorded-release meaning and existing temporal succession are preserved. ADR-0084 remains Proposed pending its separate acceptance process.

## Validation

G0, G1, G2 and G3 have passed through the ordered runner. G2 was forced to rerun after the first independent review exposed missing example-validator boundaries. Those boundaries were repaired and independently rechecked; the original finding is resolved rather than waived.

- 46 observed AC bindings: test-plan.md and test-execution-report.md.
- Engine regression: 2,432 cases observed passing after the exact three unchanged restore cases passed under the restored runtime; initial failed attempts remain visible.
- Settled focused proofs: 31 module tests, 23 PostgreSQL tests, 95 example tests and strict RDF checks, with zero skips in those selections.
- Shared conformance: 604 cases across three consumers, 1,812 passing results and zero mismatches. Frontend lint/build, 60 regressions and 19 contract-runtime tests pass.
- Changed executable coverage: authored 388/404 (96.04%); generated 375/375 (100%); combined 763/779 (97.95%); zero unmeasured source paths.
- Corrected cold image: both release compiles, fixture freshness, semantic/RDF checks and the three review regressions pass offline without a source mount. See deployability-check.md.
- Independent Code Reviewer: APPROVED, zero open findings; 107 focused tests and 13 additional boundary assertions pass.
- Independent Security Reviewer: PASS WITH RECOMMENDATIONS; zero critical, zero high, one medium and one low. All four scan classes have actual durable evidence; the dependency class retains its findings.

## Recommendation Disposition For Approval

1. F0013-SEC-01 (medium): five advisories in unchanged frontend development dependencies. The reviewer found no new F0013 runtime exploit path; raw scanner critical/high labels remain in the audit evidence. Frontend Developer + DevOps own a toolchain update and re-audit by 2026-12-19. This is proposed as an owned, non-blocking maintenance follow-up; operator acceptance has not yet been recorded.
2. F0013-SEC-02 (low): the existing ontology authorization helper is missing from the stale caller graph. Raw code and denied-operation tests confirm its authorization gate. Architect must reconcile this trace at F0013 G7 and provide a fresh caller receipt before PM closeout. This obligation remains within this run.

## Severity Policy And Requested Decision

artifacts/g4-allowed-outcome.json computes standard-profile ACCEPTABLE from reviewed code/security critical=0 and high=0; approval is enabled without high-severity mitigation justification. The invoked feature action requires an explicit operator response at Step 4 before G4 validation and signoff. Available policy options: approve or fix issues. No G4 approval, signoff, archive move or latest-run publication has occurred.

Please approve the delivered scope and the recommendation disposition above, or identify issues to fix. On approval, record the decision, run G4 validation, then complete G5 signoff, G6 candidate validation, G7 semantic graph/caller reconciliation and G8 PM closeout in order.

## Ownership Note

The graph flags primary-owner concentration for the affected central capabilities. Independent code and security review supply the additional-reviewer lane. The primary-owner acknowledgement requirement is retained for any later merge/PR handoff; this run has not requested a merge or publication.
