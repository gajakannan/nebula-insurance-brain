# F0013 Plan Review

Run: `2026-12-11-20ef65d0`. PLAN_SCOPE: feature. TARGET: F0013.
NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`.

## Decision

**READY.** Independent PM, Architect and Code Reviewer lanes complete. All six ordered PR2 framework operations and required product plan-readiness check passed. gate_policy.py review-family/plan computes READY (critical=0, high=0). This permits feature G0; it does not approve implementation completion or ADR acceptance.

## Findings By Severity

- Critical: 0; High: 0; Medium: 1; Low: 0.
- AR-M1 [medium], nonblocking: Architect must reconcile the authored answer-rejection API/schema source at feature G0. The named generated enum is slot resolution; do not add the answer reason there or hand-edit generated outputs. See Architecture Readiness for exact references. Owner: Architect; target: feature G0. No risk acceptance is needed to invent or change business semantics.

## Product Readiness

Reviewer: Codex / Product Manager. Review date: 2026-12-11.

Verdict: PASS (subject to independent architecture/buildability lanes and PR2).

- BRAIN-SCOPE: PASS. PRD `Feature Statement`, `Scope & Boundaries`, `Risks & Assumptions` and `Rollout & Enablement` define the insurance-core/GL vocabulary, registered money predicates and reproducible release delivery. Seven local stories contain 46 specific ACs (7+7+6+7+6+7+6). Downstream F0014/F0015/F0016/F0017/F0018/F0065 execution remains excluded.
- Persona/value trace: PASS. PRD `Personas`, feature `personas.md`, and each story's `User Story` tie the work to Sameer, Mateo, Priya and Ingrid. No end-user UI is promised.
- Mutation contracts: PASS. S0001–S0003/S0005 describe offline file validation with no runtime mutation. S0004 `Interaction Contract` and AC2–AC6 require existing authenticated resolution/commit, refusals before writes, audit and fresh-read proof. S0006 AC4–AC7 and `Interaction Contract` require scoped install/review/activation/rollback, atomicity, audited denial, concurrency refusal and immutable history. S0007 is test/reproduction only. No read-only view substitutes for a promised mutation.
- UI: Not applicable, with explicit justification in PRD `UX / Screens` and `Screen Layouts (ASCII)`; no route or screen is added.
- Requirements/assumptions: PASS. Operator decisions D1–D4 and assumptions A1–A10 distinguish module breadth, all ten bases, schedule-driven completeness, consumer boundaries and absent production rollout. R1–R4 in the approved assembly plan reconcile story amendments without changing AC count.
- Tracker alignment: PASS by inspection for F0013. STATUS `Story Checklist` and `Implementation` show Draft/0 of 46 proof; REGISTRY row is Planned; ROADMAP Now row requires plan-review before feature; STORY-INDEX lists the seven local stories; BLUEPRINT §3.3 and §4.21 record planning approval and pending implementation. Older dated baseline notes are historical. Formal validation remains PR2.
- Authority/approval history: the read-only check-plan-approvals command passes and selects current base-run-only planning approval `2026-12-11-55bce0f4`; original `2026-12-11-f7db6927` is superseded. This is planning approval only; no completion approval exists.

No Product Readiness finding requires a new business rule or operator decision. Runtime proofs are future feature deliverables; this review does not claim they passed.


## Architecture Readiness

Reviewer: Codex / Architect (independent readiness lane)
Review date: 2026-12-11
Canonical NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
Scope: F0013 only; read-only audit of the seven stories, PRD, assembly plan, both module designs, ADR-0084, current feature KG shard, existing ontology/fact-answer runtime, and governing source-generation contract. No product, planning, schema, tracker, or graph artifact was modified by this lane.

Verdict: READY, with one medium implementation clarification assigned to feature G0. Critical: 0; high: 0; medium: 1; low: 0. This is architectural readiness judgment, not a claim that the planned runtime ACs already pass. Formal PR2 validator results remain the orchestrator's responsibility.

### Findings

**AR-M1 [medium] — Resolve the answer-rejection contract at its authored source during G0.** The assembly plan's Existing Code table (`planning-mds/features/F0013-insurance-core-gl-ontology/feature-assembly-plan.md:39`) identifies the generated bundled `brain-api.openapi.json` and `contracts_v1.py` as the place to add `BASIS_QUALIFIER_MISMATCH`. Current `scripts/contracts/generate.py:112` reads authored `planning-mds/api/brain-api.yaml`; generated models are built from authored schemas at `scripts/contracts/generate.py:174`. The current bundled `BASIS_REQUIRED` enum at `engine/packages/brain-contracts/src/brain_contracts/resources/v1/brain-api.openapi.json:4750` belongs to **ContractFactSlotResolutionResultV1**, not an answer-rejection contract. The authored `planning-mds/schemas/fact-answer-v1.schema.json` contains the state/value carrier and no answer-rejection enum. Directly editing the named generated files would be lost on regeneration, and placing the new answer reason into the slot-resolution enum would mix distinct enforcement boundaries. At G0, identify the existing API rejection mapping and choose the appropriate authored API/schema description; regenerate all derived resources through the F0011 pipeline and prove reproducibility. Owner: Architect; follow-up: feature G0 contract classification/reconciliation. Nonblocking because ADR-0084 D3 (`planning-mds/architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md:51`) and assembly-plan Risks (`feature-assembly-plan.md:156`) explicitly reserve ADR-0079 contract handling to feature G0, and the answer-boundary behavior and reason are already approved. No new business decision or scope expansion is required.

### Product checklist outcomes

| Rule | Outcome | Feature-specific evidence and reasoning |
|---|---|---|
| BRAIN-AUTHORITY | PASS | ADR-0084 Status is Proposed, its Plan approval explicitly distinguishes plan approval from ADR acceptance (`ADR-0084:3`, `:13`), and its Acceptance section lists runtime proofs (`:100`). The PRD Risks & Assumptions keeps ADR-0039/0045/0070/0081 Proposed and distinguishes shipped ADR-0077/0078 contracts from future feature ownership. Both YAML design headers identify future runtime copies. |
| BRAIN-EVIDENCE | PASS | S0004 AC5 (`F0013-S0004-register-qualified-gl-money-predicates.md:26`) requires the existing audited canonical commit and fresh-read proof. S0006 AC4/AC6 requires atomic installation, allowed/denied audit, and digest-bound reviewed activation. ADR-0084 D6 (`:72`) retains source lineage and defers the actual projection writer to F0034. The feature adds no new canonical writer or independent source-authority rule. |
| BRAIN-PARSE-ONCE | N/A — explicit exclusion | PRD Scope & Boundaries excludes reparse, model calls, extraction producers and production rollout. S0007 Interaction Contract (`F0013-S0007-prove-gl-cases-and-reproducible-delivery.md:35`) limits proof to files/test PostgreSQL. Existing content artifacts and ingestion behavior are unaffected. |
| BRAIN-TEMPORAL | PASS | Every property in the two design files declares `temporal_kind`; ADR-0084 D5 selects ETERNAL dates and STATE relations without time-mention resolution. S0004 AC6 (`:27`) requires F0007/F0008/F0012 regression preservation. S0006 AC7 (`F0013-S0006-compile-install-and-activate-gl-release.md:28`) requires rollback to append a selection and preserve recorded-release slots/versions; no migration or historical rewrite is planned. |
| BRAIN-AUTHORIZATION | PASS — architectural review | PRD Role-Based Access names ServicePrincipal install, OntologySteward review/activation/rollback, existing scoped reads, and no new grants. S0004 AC3 (`:24`) and Role-Based Visibility (`:44`) put denials before slot resolution. S0006 Interaction Contract (`:36`) specifies verified CLI/service entry points, refused states, fresh-read proof and allowed/denied audit. Domain role classes expressly confer no access. Required Security Reviewer signoff remains in STATUS and assembly plan. This lane makes no security-test execution claim. |
| BRAIN-EXAMPLES | PASS for planning | S0001 AC2 requires definitions, examples, regression references and the section-23 mapping. Both module designs provide definitions and references. S0005 supplies missing-limit, aggregate-only, malformed amount, missing endorsement and complete-package boundaries; S0007 AC1/AC4/AC5/AC6 names production IRIs, RDF isomorphism/entailment, continuing EX-GL-001 outcomes, example/glossary index maintenance, conformance and recorded proof. `planning-mds/examples/README.md:11` keeps teaching/development cases outside the frozen holdout and separates illustrative output from observed runtime evidence. Current example namespace conversion and runtime results are explicitly future feature deliverables. |

### Architectural adequacy and implementation cautions

- The release and module design settles the relevant identifiers, ten basis codes, both triggers, product/coverage boundary, scoped form/policy identifiers, constraint consumers and projection decisions. The raw stories and design supply enough detail for G0 without inventing insurance rules.
- Slot resolution validates declared qualifier membership in the **recorded release**; answer canonicalization separately enforces value basis equality after the established missing-basis guard. The rework places the latter in `FactAnswerPolicy.canonical_value`, matching the shipped policy boundary (`engine/packages/brain-factslots/src/brain_factslots/answers.py:72`). It is feasible to load authoritative qualifier rows without DDL and retain unchanged static/foundation behavior.
- The compiler already executes authoring-stage disjoint constraints (`engine/packages/brain-ontology/src/brain_ontology/compiler.py:269`), so the proposed role/party constraint uses a real execution mechanism. Expected-forms and complete-limit semantics are declared for named later consumers; they do not become universal canonical commit rules.
- Preserve foundation normalization byte-for-byte when qualifiers are absent. Emit the explicitly required basis/location/currency context for GL projection declarations without changing the existing foundation release. These are implementation acceptance checks, not missing planning decisions.
- F0011 generation/conformance, PostgreSQL installation/activation/concurrency/rollback, unknown-code refusal, mismatched-basis refusal before writes, full-engine regressions and feature coverage are all named proof obligations. Those proofs remain necessary before feature completion.

### Self-review and artifact trace

All findings above cite inspected raw files. No missing future runtime file or unexecuted feature AC was counted as a readiness failure. Existing assembly-plan detail was used where present but was not imposed as a prerequisite deliverable. The current F0013 KG feature shard matches the raw seven-story scope, typed-fact-answer/offline-contract carry-in, no-UI/no-model boundary and proposed ADR status. Read commands are appended to this review run's `commands.log` through `append-command-log.py`.


# F0013 Buildability Challenge

Reviewer: Codex / Code Reviewer (independent delegated review lane)
Review date: 2026-12-11
Run: `2026-12-11-20ef65d0`
Canonical product root: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
Scope: read-only plan readiness for F0013; no implementation, planning, tracker, contract, or KG edits.

## Decision

**READY from the Buildability Challenge lane.** No critical, high, medium, or low findings are raised. The overall readiness decision remains subject to the other role lanes and required PR2 validators.

This is a judgment about whether implementation can begin without inventing requirements or architecture. It does not claim that the unimplemented feature passes runtime tests or that ADR-0084 has been formally accepted.

## BRAIN-BUILDABILITY

**PASS.** The seven stories specify 46 observable ACs and distinguish offline module/example checks from installed-release and canonical-commit operations. `feature-assembly-plan.md:23` establishes a six-step dependency order; its existing/new file tables (`:32`, `:51`) identify the authoring schema, compiler, release store, registry, slot resolver, answer policy, contract delivery, example generators and tests. The handoff matrix (`:133`) assigns Backend, QA, DevOps and Security work and excludes Frontend/AI. The required role matrix (`:164`) includes the Architect for shared semantics and G0 reconciliation. Downstream consumer responsibilities are stated at `:143`, rather than silently being added to F0013.

The design files are implementation inputs, not expected existing production modules. Missing `ontology/modules/insurance-core`, `ontology/modules/general-liability`, their release outputs and F0013 test modules are therefore future deliverables, not missing prerequisites. The approved plan's explicit G0 contract-compatibility classification (`feature-assembly-plan.md:156`; ADR-0084 D3, `:51`) is a named architect task, not an ownerless decision.

## Review dimensions

| Dimension | Readiness assessment and direct evidence |
|---|---|
| Correctness and logic | The slot-resolution code-membership check and answer-value basis comparison have separate boundaries and stable reasons. `feature-assembly-plan.md:64`–`:75` specifies ordering, no-write rejection, unchanged contracts without basis qualifiers, and API error propagation. ADR-0084 D3 (`:45`–`:51`) states the same rules. |
| Clean architecture | The file table keeps invariants/enums in `brain_domain`, policy and ports in `brain_factslots`, database reads in `brain_persistence`, and authoring/compile work in `brain_ontology`. This conforms to `SOLUTION-PATTERNS.md:124`. No new composition root or deployable is required (`feature-assembly-plan.md:160`). |
| SOLID and interfaces | The plan extends the shipped registry and `StoredSlot` port instead of introducing a parallel money or commit subsystem (`feature-assembly-plan.md:42`–`:46`). Existing `FactAnswerPolicy.canonical_value` already prepares the slot's recorded release and canonicalizes before returning the stored envelope (`engine/packages/brain-factslots/src/brain_factslots/answers.py:80`–`:118`). |
| Test quality and coverage | Each story has a Definition of Done and observable refusal or positive cases. The plan maps every story's AC range to implementation/proof (`:110`–`:120`), requires PostgreSQL atomicity, audit, concurrency and rollback proof (`:96`–`:104`), and requires coverage plus full-engine/contract/RDF checks (`:106`–`:108`). Runtime evidence is required from the later feature run; no absence of such evidence is treated as a planning failure. |
| Error handling | `QUALIFIER_CODE_UNKNOWN` is assigned to resolution before slot creation; `BASIS_QUALIFIER_MISMATCH` is assigned to `FactAnswerPolicy` before version insertion. Existing `BASIS_REQUIRED` ordering and API mapping are explicitly retained (`:66`–`:75`). S0004 AC3 also requires denial before slot resolution and zero written rows on invalid values. |
| Performance | Exact module digests, recorded-release registry loading, and measured compile/install timings have defined proof points (`:94`, `:98`, `:108`, `:155`). This feature creates no new list endpoint or unbounded user query. SQL shape and any N+1 introduced by qualifier loading remain implementation-review concerns; no unsupported performance budget is invented. |
| Readability and naming | ADR-0084 D1 (`:29`–`:32`) defines term IDs, namespaces and release layout. D3 defines qualifier names and error names. The module files use those production IDs; basis code IDs remain within the existing declared code grammar. |
| Acceptance criteria mapping | S0001/2 map to core content/constraints, S0003/5 to GL vocabulary and declared completeness, S0004 to registry/resolution/commit, S0006 to reproducible release operations and S0007 to examples/interchange/regression delivery. The proof map covers all seven story AC ranges (`feature-assembly-plan.md:112`–`:120`). There is no UI or model behavior requiring an omitted implementation lane. |
| Engineering scope | The plan reuses F0012 compile/install/impact/review/activation, F0007 qualifier identity, F0008 commit machinery and F0011 contracts (`feature-assembly-plan.md:12`). The content-only placeholder classes and future F0014/F0017/F0018/F0034/F0065 consumers remain expressly bounded. |

## Focused build challenges resolved by the plan

1. **Basis mismatch is checked at the actual write boundary.** The shipped policy obtains the contract from `slot.predicate_release_ref`, parses the answer, checks value details, then validates the canonical envelope (`answers.py:86`–`:118`). The reworked design adds the basis check there, rather than claiming a slot-resolution check can validate a later answer. The persistence change to load authoritative qualifiers is explicitly named (`feature-assembly-plan.md:45`–`:46`).
2. **Foundation digest stability has a concrete gate.** Normalization must omit absent qualifier fields; the unchanged foundation `compile --check` is required immediately after Step 1 (`feature-assembly-plan.md:73`–`:75`, `:147`, `:154`). The proposed GL module intentionally lacks the future qualifier field until the schema is widened (`general-liability-module-design.yaml:1`–`:4`); this is explained rather than hidden drift.
3. **Code validation uses the recorded release.** Both the persistence query for allowed `code_of` values (`feature-assembly-plan.md:43`) and the prohibition on falling back to the active release (`:155`) are explicit. Rollback must preserve resolution of previously committed GL slots (S0006 AC7).
4. **Constraints do not silently widen commit enforcement.** ADR-0084 D4 names stage/consumer for authoring, example validation, canonical-admission and future completeness/assessment. S0005 makes absent input distinct from malformed supplied values. No requirement is inferred to reject all commits lacking a GL limit.
5. **Reproducibility has an owner and execution boundary.** DevOps owns CI `compile --check` for both releases (`feature-assembly-plan.md:139`); S0006 AC1 names byte-identical outputs. No production tenant activation is part of deployment (`:162`).

## Implementation review checkpoints

These repeat explicit planned work and are not readiness findings or waivers:

- Exercise negative role-parent fixtures with the intended mutations. The shipped generic disjoint constraint detects classes under both disjoint parents (`engine/packages/brain-ontology/src/brain_ontology/compiler.py:321`–`:331`); a fixture that replaces the only role parent has different semantics from one adding a party parent. The S0001 AC4/Step 2 required role-parent invariant remains the acceptance criterion.
- Preserve no-basis `sys`/`fnd` behavior and legacy bypass while loading slot qualifiers. Use the specified PostgreSQL no-version-written and API-reason tests, rather than unit tests alone.
- Complete the architect-owned G0 compatibility classification before widening the three schemas and answer-rejection enumeration, then regenerate the F0011 bundle/models and run the shared conformance proof.

## Validation boundary

This lane executed no product tests, compilation, lint, dependency scan, or runtime command. It inspected raw planning artifacts and routed runtime source only. PR2 structural validators and product checks are owned and recorded by the primary orchestrator; implementation runtime proofs belong to the later feature evidence run.

## Artifact trace

- Framework: `agents/code-reviewer/SKILL.md`, `agents/actions/plan-review.md`, `agents/scripts/append-command-log.py --help`.
- Product guard and criteria: `.agentignore`, `docs/plan-review-checklist.md`, relevant sections of `planning-mds/architecture/SOLUTION-PATTERNS.md` and ADR-0079.
- Raw F0013 inputs: all seven story files; `PRD.md`; the assembly plan; insurance-core term/constraint inventory; GL module design; ADR-0084.
- Routed runtime: `hint.py` for `brain_factslots/answers.py` and `brain_ontology/authoring.py`, followed by `brain_factslots/answers.py`, scoped authoring/compiler references, and the compiler's authoring-constraint logic.
- Shell inspection commands are appended to this run's `commands.log` through the framework command-log helper.

## Validation Evidence

PR0/PR1 journal entries pass. PR2 executed check-plan-approvals, validate-stories, validate-trackers, plain KG validation, KG drift validation, validate_templates, and required product plan-readiness; all exit 0. See lifecycle-gates.log and artifacts/pr2-validator-pass.log. Product check records are under artifacts/project-checks/. Current planning approval is 2026-12-11-55bce0f4; no active planning rework or ambiguous supersession remains.

Self-review: all lanes inspected raw artifacts, cite concrete paths/sections, distinguish planned runtime deliverables from missing design decisions, and explicitly justify absent UI/model/reparse scope. No plan repair was performed during this read-only review. PR3/PR4 execution is recorded in the gate journal and gate-decisions.md.

## Artifact Trace

Raw F0013 PRD, seven stories, STATUS, personas, checklist, approved assembly plan, two module designs, ADR-0084; routed as-built F0012/F0007/F0011 dependencies; BLUEPRINT, REGISTRY, ROADMAP, STORY-INDEX and product checklist. Per-lane trace is included above. action-context.md binds the root/scope. commands.log records shell inspection and validation. Only this base-run evidence package was written.
