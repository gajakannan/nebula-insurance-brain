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
