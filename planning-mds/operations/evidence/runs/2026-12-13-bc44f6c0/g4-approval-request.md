# F0013 Approval Request — drift-reconcile run 2026-12-13-bc44f6c0

Prepared by: Claude / Product Manager. Date: 2026-12-14.
Run: 2026-12-13-bc44f6c0 (rerun_of 2026-12-11-b713d54f). Head: `1de6d09` on branch `fix/F0013-review-remediation`. Decision: APPROVED by the operator on 2026-12-14 (`Approve`), with ADR-0084 acceptance (`Accept ADR-0084`), SEC-R8 handling (`Redact + track`) and push consent (`Push both + PRs`).

## Delivered Scope

All 37 findings of feature review `2026-12-13-89b8cdfd` are addressed through RM-01..RM-12 (assembly plan, section "Drift-Reconcile Remediation"):

- **High (FR-OPS-01):** the baseline tag was pushed and main CI is green.
- **Generalised guards (FR-ARCH-01/FR-CR-04):** shipped behaviour is unchanged and both releases are byte-identical. ADR-0084 is amended.
- **New and strengthened AC tests:** S0006 AC2, S0001 AC1, S0004 AC3/AC5, S0006 AC6, and per-AC RDF nodes.
- **Validator robustness and lines over 120 characters.**
- **CI hardening:** least-privilege permissions, SHA pins, no persisted credentials, `BRAIN_REQUIRE_POSTGRES`, and the Python 3.13 recompile.
- **Images:** a hash-locked RDF image and digest-pinned base images.
- **Probe:** the installed-wheel probe now loads the packaged minor units.
- **KG:** bindings and notes repaired; the superseded design YAMLs are marked.
- **Framework:** the `check-code-quality.py` fix sits on nebula-agents branch `fix/check-code-quality-file-paths`, not pushed.
- **Fresh evidence:** this whole run is new evidence over a committed head, so the approved run is no longer edited in place.

The tracker repairs (FR-PM-04/05/07/08) are made at the G8 archive checkpoint.

## Validation

- G0–G3 passed through the ordered runner.
- Engine: 2454/2454 (2451 on the cold image, plus 3 restore cases passing on the unchanged host retry).
- AC proof: 46/46 ACs mapped to passing JUnit nodes (`artifacts/test-results/ac-proof-map.json`).
- Changed-line coverage: 51/51 (100%), with no unmeasured source.
- Conformance: 604 cases and 1812 results, all passing. The offline wheel and sdist probes pass.
- Scans: all four classes ran on the final head with no in-scope findings.
- Independent reviews:
  - Code: PASS WITH RECOMMENDATIONS, 1 open low (CR-R6, below).
  - Security: PASS WITH RECOMMENDATIONS, 0 critical/high. Open: R8 (medium, outside F0013), R7 and the R9 host-install half (low, outside F0013).

## Recommendation Disposition For Approval

1. **CR-R6 / ADR-0084:** RM-02 treats every money value that declares a `basis` qualifier as a coverage amount: nonnegative, and bounded by ISO 4217 minor units. Approving accepts that rule. ADR-0084's acceptance conditions are all recorded. Formal acceptance (status Proposed → Accepted) is a separate operator decision; it is requested here, not assumed.
2. **F0013-SEC-R8 (medium, outside F0013, predates it):** two committed F0001 gitleaks reports contain real-looking local Authentik credentials, in a public repository. It does not block F0013. It needs operator action: rotation, redaction and possibly history rewriting. Proposed owner: DevOps + Security.
3. **F0013-SEC-R7 and SEC-R9 host half (low, outside F0013):** the KG caller extraction gap and the host `pip install -e` without hashes. Proposed as tracked follow-ups. Owners: Architect (R7) and DevOps (R9).
4. **SEC-01 reclassification (FR-PM-06):** the original advisories were 1 critical, 3 high and 1 low at raw severity. All are resolved at head (re-audit shows 0), so no mitigation token is needed.

## Severity Policy And Requested Decision

The standard profile computes **ACCEPTABLE**: code 0 critical / 0 high, security 0 critical / 0 high (`artifacts/g4-allowed-outcome.json`). Options: `approve` or `fix issues`.

## Ownership Note

G5–G8 (signoffs, candidate validation, KG reconciliation, PM closeout with tracker repairs and supersession of run `2026-12-11-b713d54f`) do not start until the operator approves.
