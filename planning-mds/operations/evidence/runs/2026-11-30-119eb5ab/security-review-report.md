# Security Review Report — F0010-change-and-retraction-semantics run 2026-11-30-119eb5ab

- Reviewer: Claude (Sonnet 5.5) / Security Reviewer
- Date: 2026-11-30

## Scope

Review-decision authority for `corrected`/`retracted`, the copied-attestation source closure, non-disclosure of the history reader, lifecycle separation, and the absence of new routes, roles or grants.

## Reviewed Surfaces

`brain_persistence/repositories.py` (`resolve_review_decision`, `attestation_source_keys`, `current_attesting_artifact_keys`), `routes/facts.py` (GET and commit), `brain_provenance/change_history.py`, `brain_persistence/change_history.py`, `brain_domain/lifecycle.py`, migration 0019.

## Findings

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| SEC-M1 | Medium (fixed in run) | A decision row alone does not prove the reviewer acted under authority. | Fixed: the decision must have its durable `review_decision_recorded` audit event from the reviewer, otherwise `review_decision_invalid` (test `test_decision_without_its_review_audit_is_invalid`). |
| SEC-L1 | Low (closed) | The depth/cycle refusal had no HTTP test. | Closed with CR-M2. |
| SEC-L2 | Low | Policy refusal codes are visible only after slot COMMIT authorization and source READ checks, so they disclose nothing about unreadable sources. | Accepted. |

## Checks performed

- A retraction successor holds no evidence yet returns the predecessor's attestation dates. With the original source in an ACL the caller cannot read and the slot grant retained, GET and a dependent commit return the non-disclosing 404 and the body contains neither the evidence id nor the date. Disabling the closure makes the test fail with a 200 that leaks the date (mutation-checked).
- History reader: one inaccessible referenced source, a cross-tenant principal and an unknown slot are indistinguishable; the read performs zero canonical, domain and learning writes and commits one AuthX audit; an audit-write failure refuses the read without disclosing values.
- A cross-tenant or unlinked decision, a stale decision and a decision without audit are all `review_decision_invalid`.
- Lifecycle substitution (deletion typed as retraction, retraction removing content) is refused by schema and validator.
- No route, role, grant, table or secret was added; no model call.

## Verdict

PASS. No critical or high findings; SEC-M1 is fixed and re-tested.

DAST: ZAP API scan of the candidate API ran clean (0 fail, 0 warn, 119 pass; [api-scan.json](artifacts/security/dast/api-scan.json)).
