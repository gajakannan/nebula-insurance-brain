# G0 Assembly Plan Validation — F0013

- Run: `2026-12-11-b713d54f`
- Canonical NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
- Reviewer: Codex / Architect
- Review date: 2026-12-11
- Role: Architect
- Verdict: PASS
- Scope: Architect assembly-plan authoring/reconciliation and readiness validation only. No runtime implementation, test, compile, scan, or deployment result is asserted by this report. G1 must establish application runtime readiness before implementation validation proceeds.

## Decision

PASS. The approved seven-story, 46-AC F0013 plan can proceed to ordered G1 runtime preflight. Independent plan-review `2026-12-11-20ef65d0` is READY; its six framework validators and required product readiness check passed. Medium clarification AR-M1 is resolved below as a source-location correction within the already approved answer-boundary behavior. No new business decision, route, screen, grant, migration, deployable, model call or production activation is introduced.

The Phase A decisions D1–D4 and Phase B reconciliations R1–R4 are preserved. ADR-0084 remains Proposed; implementation and its named proof gates do not silently accept it or the other Proposed ADRs.

## Scope split and ownership

| Role | Assigned work and owned evidence |
|---|---|
| Architect | Shared ontology/schema/API semantics; reconcile `feature-assembly-plan.md`, ADR-0084 and the umbrella feature index; author module content; classify contract changes; G0 report and G7 semantic graph reconciliation |
| Backend Developer | End-to-end release qualifier loading, code membership validation, authoritative stored qualifiers and `FactAnswerPolicy` basis equality; unit/integration runtime implementation and Backend progress/evidence |
| Quality Engineer | AC-to-proof map, PostgreSQL proof harnesses, semantic/RDF/conformance and regressions; `test-plan.md`, `test-execution-report.md`, `coverage-report.md`; actual coverage against the active contract floor |
| DevOps | G1 runtime restoration/preflight, CI checks for both release requests, container execution and `g2-deployability-check.md` |
| Code Reviewer | Independent changed-source/AC/architecture review and `code-review-report.md` |
| Security Reviewer | Refusal ordering, current authorization, tenant/KB/recorded-release isolation and no-write-on-rejection review; `security-review-report.md` |
| Product Manager | G4 approval policy, G5 ledger, G8 trackers/final STATUS/archive/supersession/publication/final manifest; no other role finalizes completion |

Frontend and AI implementation are not in scope. Required signoff roles in STATUS are reconfirmed: Backend Developer, Quality Engineer, Code Reviewer, Security Reviewer, DevOps and Architect. Required Security review does not depend on the forced path-class boolean. All story implementation/test/review cells remain not-started; frontend/AI cells are not-in-scope. No story or AC is marked complete from planning evidence.

## Dependencies and executable sequence

1. G1 confirms application runtime containers and PostgreSQL readiness. Runtime failures are classified/restored before code validation.
2. Step 1 adds optional qualifier declarations through authored schemas, normalization, manifest, registry, resolution and stored-slot/answer boundaries. Keep absent qualifiers omitted from normalized foundation terms.
3. Steps 2–3 author insurance-core@1 and general-liability@1 on the exact committed foundation@1 digest. GL basis is required and location optional. Complete-limit and expected-forms constraints retain named later consumers; absence never becomes a universal commit refusal.
4. Step 4 compiles and commits insurance-gl@1 after authoring/runtime support exists. Both foundation and composed release must reproduce byte-for-byte with `--check` in application runtime containers/CI.
5. Step 5 proves atomic/idempotent/denied install, impact review, digest-bound audited activation/concurrency/rollback, release-scoped predicate resolution, distinct basis slots, exact money, no-write refusals and existing authorization before value detail on PostgreSQL.
6. Step 6 re-expresses owned GL teaching cases on production IRIs, retains source lineage and holdout separation, proves RDF isomorphism/entailment, runs F0011 conformance and full engine regressions, records coverage and timings.

Downstream execution remains owned by F0014 (package completeness), F0015 (profiles), F0016 (interpretation/time mentions), F0017/F0018 (identifier resolution/canonical admission), F0034 (AGE projection) and F0065 (assessment). Their future behavior is not implemented speculatively here.

## AR-M1 source-first contract reconciliation

Observed raw route: `engine/apps/api/src/brain_api/routes/facts.py:304` catches `FactAnswerRejected` and raises `FactAnswerRejectedApiError(exc.code)`. `engine/apps/api/src/brain_api/errors.py:68` emits the lowercase reason as `ProblemDetails.code`, with no detail text. The authored API describes the existing 422 under `POST /facts/{factSlotId}/commit`; `planning-mds/schemas/problem-details.schema.json` already admits lowercase string codes. No answer-rejection enum exists in `fact-answer-v1`. The current bundled `BASIS_REQUIRED` enumeration belongs to the slot-resolution result.

Resolution: `AnswerReason.BASIS_QUALIFIER_MISMATCH` remains an answer-canonicalization invariant after `BASIS_REQUIRED`, before any version write and after current authorization. Public `basis_qualifier_mismatch` is documented at `planning-mds/api/brain-api.yaml`, then generated into root/package OpenAPI. Preserve the shared `ProblemDetails` shape. Do not add the answer-only reason to `SlotReason` or the slot-resolution schema, create an unnecessary answer carrier, or hand-edit generated files. Schema-derived models regenerate only from their authored source schemas.

The assembly plan Existing Code table, Step 1 contract reconciliation and Risks section, plus ADR-0084 D3/Consequences now encode this source path. This is a correction of the destination for the approved reason, not a new business rule or R4 change. The prior review report remains immutable history.

## ADR-0079 compatibility classification

| Surface | Classification | Required proof |
|---|---|---|
| `ontology-module-authoring-v1` optional qualifiers | Additive declaration widening | Positive/negative closed-shape cases; unique names, valid code class/entity range; no qualifiers on nonpredicates; no empty normalized field added to foundation |
| `ontology-release-manifest-v1` qualifier item shape | Constraints apply to newly introduced nonempty declarations; historical empty-array outputs remain valid | Every retained manifest validates; newly compiled declared qualifiers agree with normalized terms; deterministic schema/source regeneration |
| `fact-slot-resolution-result-v1` reason | Additive `QUALIFIER_CODE_UNKNOWN` for newly introduced release code qualifiers | Installed source-gated Python/generated model/AJV conformance; reason preserved on refusal before slot creation |
| Existing commit API response description | Additive documented lowercase answer refusal through existing open code string | Existing API mapping returns 422 `basis_qualifier_mismatch`, no detail and no version row; no changes to static/foundation/legacy answers |

Use `scripts/contracts/sources.yaml` for source hash publication and `scripts/contracts/generate.py` for root/package schemas, OpenAPI, digest manifests and generated model output. All stack-specific generation/conformance runs wait for G1 and run inside the application runtime/CI definitions. No artifact in this report claims those future proofs already pass.

## Integration checkpoints

- After qualifier support: foundation `compile --check` unchanged, F0007/F0008/F0012 suites green; missing basis remains `BASIS_REQUIRED`; unknown qualifier code rejects against the recorded release; matching basis commits and mismatched basis writes no version.
- After module/release publication: every section-23 class mapped or explicitly reused, all ten basis values distinct, both trigger values declared, every property has temporal kind and projection disposition, and composed bytes reproduce.
- After PostgreSQL proof: correct resource grants and current tenant/KB scope precede reasons; allowed/denied audit, atomic installation, digest-bound reviews, activation concurrency and rollback all observed.
- Before G2/G3 acceptance: 46/46 AC evidence, semantic/RDF/conformance/full-engine results, changed executable-code coverage, measured compile/install times, Security and Code Reviewer independent reports.

## Knowledge graph and retrieval receipt

`feature-assembly-plan.md` now contains the **Knowledge-Graph Binding Plan** predicting new globs for insurance-core/general-liability modules, insurance-gl releases and F0013 tests, and reaffirming existing compiler/registry/answer/offline-contract/example bindings. The existing `capability:insurance-gl-ontology-release` node transitions from planning-only only after observed proof; no additional canonical concept is predicted. New cohesive globs are intended for `kg-source/bindings/f0013.yaml` at G7. Logical feature-document references stay `F0013/`; runtime code paths do not move at archive closeout.

Raw source/API mapping was verified after hint lookups. Shared semantic blast analysis was captured before plan/ADR reconciliation for offline-contract-bundle, typed-fact-answer and insurance-gl-ontology-release. Receipts: `artifacts/retrieval/g0-api-hint.json`, `g0-error-hint.json`, `g0-contract-blast.json`, `g0-typed-answer-blast.json`, `g0-insurance-gl-blast.json`. G0's ordered driver captures the routing/pre-build graph receipts before implementation; G7 measures recall and resolves all touched source paths from that snapshot.

## Validation boundary and remaining work

The lightweight assembly checklist passes: scope split matches the raw seven stories; dependency order is explicit; integration checkpoints are testable; report/artifact ownership is assigned without conflict; signoff requirements and advisory story matrix are current. The orchestrator executes `run-gate.py --stage G0`, including the required stage validator, after this report exists. This report does not assert that the not-yet-run gate command or runtime preflight passed.

No blocking architectural finding remains. AR-M1 is resolved in the canonical plan/ADR; runtime implementation, G1–G8 evidence and operator approval remain pending.

## G0 supplemental reconciliation — 2026-12-12

The initial G0 and ordered G1 subsequently passed. Runtime implementation inspection exposed two missing bindings for already approved ACs; the Architect reconciled the canonical assembly plan and ADR-0084 without changing the accepted requirements:

- **GL nonnegative/scale requirement (S0004 AC3 and edge):** generic `canonical_money` intentionally permits negative and arbitrary precision and remains unchanged. The new present GL limit/deductible/retention contracts with a declared basis qualifier validate the exact canonical amount after the existing parser and before basis-equality checking. Negative amounts and excess fractional precision against a numeric ISO 4217 minor-unit declaration use existing `DECIMAL_INVALID` / public `decimal_invalid`, without rounding, conversion or version writes. Numeric minor units come from a local source-digested SIX List One snapshot; `N.A.` is null, so no numeric bound is invented. Original alphabetic currency admission remains pinned. Source XML is retained as `artifacts/iso4217-list-one.xml`; source metadata and derivation summary are `artifacts/iso4217-source-summary.txt`; runtime data is `engine/packages/brain-domain/src/brain_domain/data/iso4217-minor-units-2026-09-17.json`. Generic/static/foundation/legacy behavior and existing rejection precedence remain mandatory regression checks.
- **Foundation reuse (S0001 AC3):** a new insurance term duplicating a foundation preferred en-US label or definition content must be refused with a stable reason naming both terms. Existing canonical `definition_digest(term)` includes identity and is not changed. The narrow new insurance-vs-foundation comparison normalizes whitespace and case in label/definition content and uses existing `LABEL_PREFERRED_DUPLICATE` / `IDENTITY_REUSE_REJECTED` reasons. It does not introduce a repository-wide label uniqueness rule.
- **Projection context (S0006 AC3, ADR-0084 D6):** qualified GL money mapping entries declare required context `basis,currency`, optional context `location`, and `value_vertex: {source: fact_slot, value_type: money}` for the later F0034 writer. The authored datatype remains `xsd:string`; no ontology class is invented, and foundation/global mapping bytes remain unchanged.

These supplements are implementation details for the previously approved negative, precision, foundation-reuse and projection ACs. Actual unit/PostgreSQL/regression results remain G2 evidence. No new failure reason, wire carrier, grant, route or migration is authorized.

Foundation-reuse proof exposed a preferred-label collision between new class `insurance.underwriter` and the shipped `foundation.role-kind.underwriter` code. Runtime class label `Underwriter role` disambiguates them without changing IRI/definition/parents; exact composed dependency pins are recomputed (R5). Impact proof also confirmed that `impact._constraints` correctly lists the newly added authoring-only disjoint rule as `constraint_tightening` on `foundation.role`. S0006 AC5 and Step 5 now explicitly require unchanged foundation term declarations/module digest plus that truthful compatibility delta in the steward's report (R6). Neither the analyzer nor the constraint subject is weakened. These decisions are recorded under `workstate.py decision --topic plan-story-reconcile` in `artifacts/workstate.yaml`.

The production-IRI teaching layout is equivalent to the approved case scope: parallel `planning-mds/examples/commercial-pc-account/insurance-gl/` and `planning-mds/examples/neurosymbolic-gl/insurance-gl/` fixtures preserve the original illustrative source/evidence history and carry the same worked/boundary outcomes. The canonical plan names those delivered paths; the new bundle remains synthetic development material outside the holdout.

G2 scope discovery also observes F0011-generated changes under `experience/src/generated/contracts/**`. The operator's literal frontend path rule therefore forces `frontend_in_scope=true`; the orchestrator adds Frontend Developer evidence/signoff for generated cross-language contract delivery. The earlier G0 no-UI statement remains correct: no screen or interaction is added, but generated frontend contract artifacts are in scope. Manifest and STATUS reconciliation belong to the orchestrator and later PM closeout.

## Final declaration reconciliation — R7/R8

The exact fresh-root probe in `artifacts/test-results/role-parent-replacement-probe.py` demonstrated that replacing the only parent of `insurance.insured` by `foundation.party` compiled successfully under the original disjoint declaration. `role-parent-replacement-before.txt` retains that observed failure of the required invariant; prior GL history and dependency errors were excluded from the probe.

R7 repairs only the authored declaration, using the existing generic disjoint compiler: subject `foundation.party`, disjoint with `foundation.role` and the five known insurance role-class IDs. This refuses each role under party/organization even after its role parent is removed. Positive production ancestry is retained. The final truthful compatibility tightening is consequently on `foundation.party`; earlier report references to `foundation.role` describe the pre-repair candidate and are superseded by this as-built declaration. The subject change repairs a demonstrated escape and does not suppress compatibility reporting. No compiler/schema construct is added.

R8 makes approved presence requirements explicit, because `SINGLE` alone is only a maximum: `policy-has-term`, `term-has-policy`, `program-has-account`, `form-has-identifier` and `form-has-edition` are five `minCardinality: 1` example-validation declarations. Policy-to-terms is a derived `RELATIONSHIP` inverse without a stored predicate and uses the inferred ruleset data basis; the other four constraints use asserted data. Contextual teaching snapshots prove complete/missing links and form issuer/number/edition cases; no new canonical enforcement or F0017 identity producer is implemented. Runtime insurance-core has 13 constraints and GL has five, for 18 total, with 40 predicates unchanged.

The settled compiled release is `ontrel:sha256-ca676e33bcae4e6654dd53c2a19ad09d748e8e6a710c61e83f631a1386cfe4bd` (`artifacts/test-results/architect-settled-compile.txt`). Foundation module bytes/digest remain unchanged. Canonical plan, ADR-0084 and S0006 AC5 describe the final constraint orientation and truthful impact expectation. These are corrections needed to satisfy existing S0001/S0002/S0003 requirements, not new feature scope.

R9 clarifies ADR-0084's shorthand "same-basis conflict": competing same-basis amounts resolve the same SINGLE slot and follow the shipped F0008/F0010 authorized temporal succession rules. Valid successors preserve history, one current value per valid/known coordinate and no overlap. F0013 introduces no blanket second-valid-commit refusal and no F0018 proposal/conflict producer. This preserves the explicit compatibility AC; only canonical plan/ADR wording and the corresponding test expectation change, with no runtime/schema/module edit or release regeneration.

## G2 scope discovery supplement — generated frontend delivery

The F0011 generation pipeline changes `experience/src/generated/contracts/**`; the contract path-class rule therefore forces frontend_in_scope=true and required Frontend Developer evidence. This is generated schema/API delivery with no UI behavior, screen or route change. G2 captures feature-local lint/build/test/AJV proof. Earlier statements excluding frontend refer to rendering work; this supplement records the required delivery/signoff lane. The pre-build receipt is preserved unchanged.
