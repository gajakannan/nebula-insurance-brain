# G0 Assembly Plan Validation — F0013 (drift-reconcile)

- Run: `2026-12-13-bc44f6c0` (rerun_of `2026-12-11-b713d54f`)
- Canonical NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
- Reviewer: Claude / Architect
- Review date: 2026-12-13
- Role: Architect
- Verdict: PASS

## Decision

PASS. The existing F0013 assembly plan was reconciled, not overwritten. A new section, "Drift-Reconcile Remediation (feature run `2026-12-13-bc44f6c0`)", maps every one of the 37 findings from feature review `2026-12-13-89b8cdfd` to one of the work items RM-01 to RM-12. Each item names its owner and its proof. Implementation can proceed to G1 runtime preflight.

The plan's seven stories and 46 ACs are unchanged. No new business rule, reason code, route, grant, migration, deployable or ontology release byte is introduced.

The only shared-semantics change is RM-02: the two GL-only guards are generalised to keys the ontology contract already declares. Its effect on the shipped releases is nil. Exactly three predicates (`gl:limit`, `gl:deductible`, `gl:retention`) are money contracts with a `basis` qualifier, which was confirmed by reading `ontology/releases/insurance-gl/1/manifest.json`. The foundation-reuse guard newly covers only modules that do not exist yet. RM-02 supersedes the plan's "G0 supplement — GL-only amount constraints" binding, and ADR-0084 is amended to match (RM-03). blast.py must run before the RM-02 edits.

## Scope split and ownership

| Role | Work in this run |
|---|---|
| Architect | RM-02 semantics and the ADR-0084 amendment, RM-03, RM-09 KG and design-YAML markers, G7 |
| Backend Developer | RM-02 code, RM-04 runtime tests, RM-05 validators, RM-08 probe code |
| Quality Engineer | RM-04 test design and proof map, the durable full suite (FR-QE-03), coverage, and the four security scan classes now that `security_sensitive_scope` is true |
| DevOps | RM-01 (done), RM-06 CI, RM-07 hash-locked image, RM-08 CI wiring, G1 and G2 deployability on the committed head |
| Code Reviewer | Full review of the committed head, including the PR #85 delta (FR-CR-01) |
| Security Reviewer | Full review; SEC-01 severity reclassification and resolution; the scope boolean |
| Product Manager | RM-10 trackers at G8; G4, G5 and G8; supersession of the prior run |

The required signoff roles are unchanged from the prior run: Backend Developer, Quality Engineer, Code Reviewer, Security Reviewer, DevOps, Architect and Frontend Developer. The Frontend Developer role is kept because the generated contracts in `experience/` are re-verified even though no UI change is planned.

## Dependencies and sequence

1. RM-01 is complete; main CI is green.
2. G1: runtime preflight on the current containers.
3. Source work in order: RM-02 (after blast.py), RM-04 tests, RM-05, RM-06, RM-07, RM-08, RM-09 shards and ADR edits. Then commit; that commit is `head_ref`.
4. G2: full engine suite, PostgreSQL proofs, examples, RDF, conformance, coverage and the four scan classes, all run in containers against the committed head. The branch CI run is pushed only with operator consent.
5. G3: parallel Code and Security reviews of the committed head.
6. G4: operator approval, including the ADR-0084 acceptance decision.
7. G5 to G8: signoff, candidate validation, KG reconciliation, and PM closeout with trackers (RM-10), supersession and latest-run.json.

## Risks

- RM-02 could refuse a test-fixture module that copies a foundation label. That would be a fixture problem, not a product one; the engine suite surfaces it at G2.
- RM-07 hash-locking could change the resolved transitive versions. RDF isomorphism and the example `--check` must stay byte-identical.
