# Roadmap review — 2026-12-30

## Verdict and scope

The release sequence is coherent, with unresolved planning blockers before F0065 and F0023 implementation. Keep the operator's current Now/Next membership. Correct the two Later dependency inversions and make cross-feature contract and activation gates explicit.

Lead role: Product Manager. Independent role reviews: Architect, Quality Engineer and AI Engineer, using the corresponding `nebula-agents/agents/*/SKILL.md` instructions. This is a portfolio review, not a feature `plan-review`, lifecycle approval, ADR acceptance or archived-feature requalification.

Reviewed the 69 feature shards and registry/roadmap inventory, blueprint authority and sequencing, pending requirement reservations, archived closeout handoffs, F0065's pending plan, relevant ADRs and representative engine/neuron code. There are 17 archived features and 52 Planned features. F0065 has six pending stories; the other 51 pending features are requirement reservations without PRDs/stories/assembly plans. Their absence is expected until the plan actions run. KG routing was partial for unimplemented features, so scoped raw source inspection supplied the evidence. Operations evidence was not broadly retrieved.

Prioritization uses Now/Next/Later with dependency pressure, preserving the operator's existing release scope. No invented effort estimates or RICE scores are needed. Confidence is high in the declared dependency inventory and code boundaries; later inferred dependencies and proposed contracts remain provisional. Bucket membership does not establish staffing capacity or implementation readiness.

## Findings and required decisions

### R1 — High: F0065's completion requirements still create a cycle

The feature graph is acyclic, but the acceptance contract is not executable in that order. [F0065 S0006](../features/F0065-grounded-gl-guideline-assessment/F0065-S0006-reproducible-worked-examples.md), acceptance criterion at line 25 and Dependencies at line 42, requires implemented F0024/F0025. Both integration features depend on F0065. The [assembly plan](../features/F0065-grounded-gl-guideline-assessment/feature-assembly-plan.md), steps 7–8 and dependency paragraph, simultaneously assigns integration downstream and denies a reverse prerequisite. The previous roadmap gate required all six stories and actual interpretation-to-assessment evidence before those consumers.

This confirms existing H1 rather than resolving it. The separate F0065 plan run must approve achievable evaluator/record/UI acceptance before downstream integration, or define an explicitly governed staged delivery. Preserve real-model end-to-end proof in F0024/F0025 and release qualification in F0026. Do not close S0006 with fixture validation or silently drop its integration criterion.

**Owner:** PM + Architect + QE, in the F0065 rework coordinated with F0020 Phase B. **Disposition:** open; implementation remains blocked. The roadmap gate now states the contradiction explicitly; approved PRD/story criteria were not rewritten.

### R2 — High: assessment trace and initiation contracts remain unresolved

The [assessment contract](../features/F0065-grounded-gl-guideline-assessment/assessment-contract.md), Answer basis section, requires an assessment trace operation. The [shared trace schema](../schemas/semantic-execution-trace.schema.json), line 35, permits only `DOCUMENT_CHAT`, `ENTITY_CHAT`, `SEMANTIC_QUERY` and `LEARNING_RUN`. [S0005](../features/F0065-grounded-gl-guideline-assessment/F0065-S0005-explain-assessment-in-entity-360.md) starts from an already evaluated assessment; it does not assign the initiating interaction. Its rendering criteria alone cannot prove creation and persistence.

**Owner:** Architect + backend + frontend + PM. **Required decision:** version/bind the shared trace shape, and specify entry point, actor/authority, rule/time selection, request, save/reload, idempotency and failure behavior. **Disposition:** existing H2/H3 remain blocking in the separate plan rework.

### R3 — High: F0023 promises role-derived access without an assigned implementation owner

[F0023 README](../features/F0023-minimal-entity-360/README.md), lines 50–57, promises account/policy role-derived visibility and carrier action limits. [ADR-0070](decisions/ADR-0070-account-party-and-role-model.md), line 12 and its proof gates, explicitly requires an F0002-successor access amendment and leaves accepted ADR-0062 unchanged. The [cross-repository plan](account-model-cross-repo-plan.md), lines 92–93, repeats that ownership handoff. No current feature shard assigns the successor implementation.

The [authorization evaluator](../../engine/packages/brain-security/src/brain_security/evaluation.py), lines 1–20, evaluates current scoped grants, action, parent/classification/source restrictions, evidence dependencies and delegation. Vocabulary installation and frontend filtering do not implement business-role-derived reach. This is a planning ownership gap, not a claim of an observed runtime access leak.

**Owner:** PM + Architect + Security + backend. **Required decision:** assign and approve the access amendment before promising those semantics, or explicitly approve a narrower first-release scope using existing grants. F0017/F0023 must also settle the shared identity/name display contract: [F0023 README](../features/F0023-minimal-entity-360/README.md), line 24, and [ADR-0077](decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md), consequences, leave that contract to those features. A contract gate is justified; an automatic full F0017 completion dependency is not established.

**Disposition:** open; the F0023 source gate now requires these decisions before implementation.

### R4 — Medium: new F0018 runtime boundaries need explicit consumer planning

[F0018 STATUS](../features/archive/F0018-canonical-commit-service-and-action-authorization/STATUS.md), lines 141 and 171–172, assigns extracted-field mapping to F0024 and the first derivation rule plus Security review to F0065. The [extraction adapter](../../neuron/packages/brain-extraction/src/brain_extraction/openai_compatible_adapter.py) emits field-name `slot_type`s; [commit persistence](../../engine/packages/brain-persistence/src/brain_persistence/commits.py), around line 490, supplies them as assertion predicates; [support policy](../../engine/packages/brain-commits/src/brain_commits/policy.py), line 118, refuses predicate mismatches and qualified assertions. Archived canonical commits therefore do not yet establish extracted GL fact support.

[DerivationRecorder](../../engine/packages/brain-commits/src/brain_commits/derivations.py) has an empty `DELIVERED_RULES` at lines 23–24, refuses unregistered rules at lines 49–50 and refuses `ASSESSMENT` results at lines 97–99. The old F0065 assembly plan does not bind these newly shipped boundaries. Its assessment contract explicitly keeps assessments separate from canonical facts.

**Owner:** Architect + backend + AI Engineer + Security; PM owns the scope handoff. **Required plan work:** F0024 binds field/predicate mappings, typed answers and qualifiers with real extraction→review→acceptance proof. F0065 binds its separate AssessmentRecord store to ownership, audit, exact dependency lineage, delivered rule registration and ADR-0086 runtime isolation, with positive and unauthorized/unregistered/foreign-input negatives. Do not weaken existing guards or turn assessment records into canonical facts to make integration pass.

**Disposition:** open technical design; F0020/F0065 and F0024 roadmap sources now carry the handoff.

### R5 — Medium: Later had two declared dependency inversions

F0029 was ordered at 24 before its F0041 predecessor at 28. F0055 was ordered at 38 before F0056 at 39. Both predecessor edges are already present, with inferred provenance and confidence 0.7, and are repeated in the feature READMEs.

**Disposition:** corrected in the source shards: F0041 is now 23.5, before F0029; F0056 is now 37.5, before F0055. No phase, bucket, scope, dependency provenance or feature/story status changed. Phase B still confirms the inferred edges. **Owner:** PM, with Architect/AI Engineer concurrence.

### R6 — Medium: alignment/evolution ordering needs producer and activation gates

[F0066 README](../features/F0066-open-statement-extraction-and-signature-alignment/README.md), lines 24–27, requires human-approved implication rules and `SIGNATURE_ALIGNMENT`/`IMPLICATION_RULE` items delivered to F0043. Its row precedes F0043 and its dependency list omits that consumer. [F0032 README](../features/F0032-knowledge-evolution-engine/README.md), line 39, requires signature/rule recomputation on the alignment route, but its dependencies list only F0016/F0030 plus the foundation. Master blueprint section 29 requires the same route-specific behavior.

Existing [LearningCandidateReservation](../../engine/packages/brain-domain/src/brain_domain/provenance.py) is explicitly a future-learning identity without approval or evidence-count authority; it supplies neither a Learning Plane nor alignment queue handlers. Scoped code inspection found no current alignment/implication queue consumer.

**Owner:** Architect + AI Engineer + PM + review-workflow implementers. **Disposition:** conditional gates added, without inventing a new hard dependency: F0066 Phase B settles queue contracts and delivery order, activation waits for F0043's human governance path, and F0032 alignment completion requires F0066 producers. Producer work can be planned earlier; a complete governed workflow cannot be claimed before its consumer exists. F0031 remains a sequencing preference until Phase B establishes a hard runtime dependency.

## Preserved release and operational gates

- F0015, F0020, F0019 and F0017 have archived declared prerequisites. F0016 waits for F0015; approved upstream contracts can support planning before implementation completes.
- Foundations → base 360 views → F0065 → F0024/F0025 → F0069 → F0026 matches master blueprint sections 115.3/124. The F0065 acceptance cycle must be removed through its plan rework to execute that sequence.
- Keep F0019's kernel supersession proof distinct from the actual extracted endorsement path in F0025.
- F0033/F0034 → F0035 → F0036 and later conversation/learning consumers remain coherent. F0067 consumes recorded traces read-only; rendering does not gate emission. F0068 stays conditional after a measured baseline and a separate scope/cost decision.
- Carry F0018 DEP-F18-01 into whichever next feature actually executes conversion; it is not an unconditional compiler-only F0015 blocker. Existing converter isolation/requalification controls still apply before first non-synthetic intake. These are repository handoffs, not a fresh external dependency-advisory verification.
- F0026 retains independent expected results, frozen-holdout separation, named reviewers, agreed quality/latency/cost targets, restore/deletion, current-authority and temporal tests. Plan those inputs ahead of qualification rather than waiting to author them during its execution.
- F0018 migrations 0021/0022 were proved on isolated databases. Shared-database application remains a separate operator/DevOps decision under the recorded security conditions; this review applies no migrations.

## Changes and verification

Changed authored roadmap prose, the relevant feature-shard rationale/order/gates and the BLUEPRINT next-step cross-reference. Regenerated tracker projections through `scripts/kg/compile.py`. Feature membership, statuses, story acceptance and previous approvals remain unchanged.

Verification for this review:

- All 69 feature-shard dependency nodes checked: no missing feature targets or dependency cycles. After reorder, declared predecessors appear before consumers in the priority tables. Conditional alignment queue/route requirements remain explicitly documented rather than inferred as completed.
- Final `python3 scripts/kg/validate.py --check-reproducible`: passed; committed projections and generated tracker regions match the source shards.
- Final `python3 scripts/kg/validate.py`: passed; 22 mapped/47 excluded/0 uncovered features and 113 mapped stories. Two advisory warnings remain for unused declared edge types (`validated_by`, `supersedes`).
- Framework `validate-trackers.py` with this product root: passed with zero errors/warnings. Project `validate_plan_readiness.py --plan-scope project --target project`: passed. These are structural checks, not architectural approval.
- Story index regenerated: 113 stories, unchanged content. Local links in this report and ROADMAP resolve; `git diff --check` passed.
- QE ran the policy/coordinator unit tests: **32 passed**. These exercise existing fail-closed derivation boundaries, including unregistered rules and unsupported assessment results. The local engine environment required explicit package/app source paths; no dependencies were installed.

No full PostgreSQL, browser, model-extraction, security-scan or historical-evidence requalification was performed. A planning validator or targeted test pass does not resolve the open design/approval findings above.

Reproduce the targeted QE check from `engine/` with the existing virtual environment:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python - <<'PY'
from pathlib import Path
import os, subprocess
paths = [str(p.resolve()) for p in Path('packages').glob('*/src')]
paths += [str(p.resolve()) for p in Path('apps').glob('*/src')]
os.environ['PYTHONPATH'] = os.pathsep.join(paths + [str(Path('..').resolve())])
raise SystemExit(subprocess.call([
    '.venv/bin/python', '-m', 'pytest', '-p', 'no:cacheprovider',
    'packages/brain-commits/tests/test_policy.py',
    'packages/brain-commits/tests/test_coordinator.py', '-q'
]))
PY
```

## Second review — 2026-12-30

Independent check of the review above, led by the Product Manager role with Architect, AI Engineer, Security and Quality Engineer lenses. One agent applied all the lenses in a single session, so this is not a set of independent signoffs. It approves no plan, scope change or ADR.

### Check of R1–R6

| Finding | Result | Note |
|---|---|---|
| R1 F0065 completion cycle | Confirmed | See D2: the disputed criterion already has downstream owners |
| R2 trace and initiation contracts | Confirmed, understated | Adding an `ASSESSMENT` operation is not enough; see D3 |
| R3 F0023 role-derived access | Confirmed, wider | The same amendment adds account hierarchy scope; see D4 |
| R4 F0018 consumer boundaries | Confirmed, but the timing problem was missed | See R7 |
| R5 Later inversions | Confirmed | Dependency graph recomputed: no missing targets, cycles, order inversions or phase inversions |
| R6 alignment queues | Confirmed, now fixed by order | F0043 depends only on F0001 and F0022, so it moved before F0066 |

### R7 — High: the extraction mapping is scheduled after the features that need it

F0018 accepts an answer only when the cited assertion carries the slot's exact predicate key (`require_support`, [policy.py](../../engine/packages/brain-commits/src/brain_commits/policy.py)). The extraction adapter writes the template field name, such as `each_occurrence_limit`. A human correction copies that name from the original (`create_corrected_assertion`, [repositories.py](../../engine/packages/brain-persistence/src/brain_persistence/repositories.py)). So neither an extracted value nor a reviewer's correction of one can become a fact.

A direct call to `require_support` confirmed the rule: the field name, the profile YAML's `EachOccurrenceLimit`, and the right key with qualifiers were each refused as `ASSERTION_INELIGIBLE`. The right key without qualifiers was accepted. This tested the rule only, not the full database path.

F0018 assigned the mapping to F0024, but F0022 (the human correction loop), F0023 and F0065 all come first. They could be completed only on seeded assertions, and F0024 would become a build feature as well as an integration proof. F0018 reconciliation R47 already allows "a released mapping" as the solution, and F0015 defines the compiled, released profile. **Recommendation:** F0015 owns the mapping from field to predicate key, limit basis and typed money. F0016 emits it, and F0024 keeps the end-to-end proof.

**Owner:** operator decision; then PM, Architect and AI Engineer at F0015 Phase A.

### R8 — High: no feature owns the step from reviewed assertion to commit

Master blueprint section 86 runs review → entity resolution → canonical commit. The slot resolver (`AuthorizedFactSlots`), the entity functions and `POST /facts/{factSlotId}/commits` all exist. Outside tests, nothing constructs the resolver, calls the entity functions or submits to that route. F0022 does not declare F0017, and no feature README claims the step.

**Recommendation:** F0022 owns the step and F0017 supplies the identity decision. Confirm at Phase A whether F0022 then depends on F0017; both would still finish before F0065. **Owner:** PM and Architect.

### R9 — Medium: the v0.1 extraction field set is not scoped

Only `gl-declarations` has an extraction binding, and `gl-limits-a` has two fields. Section 86 lists eleven items to extract. F0019 and F0025 rely on a typed effective-date field from the endorsement template, but `gl-endorsement` has `extraction: null`. **Recommendation:** F0015 Phase A fixes the v0.1 field list and includes the endorsement profile. **Owner:** PM and AI Engineer.

### Recommended decisions

| ID | Decision | Recommendation |
|---|---|---|
| D1 | Who delivers the extraction mapping? | F0015, with the proof kept in F0024 (R7) |
| D2 | How does F0065 close (H1)? | Move the real-model reproduction criterion out of S0006 and the matching PRD bullet to F0024/F0025. Their READMEs already require it, so no acceptance is lost. This needs the F0065 plan rework |
| D3 | How is the assessment trace bound (H2)? | Store the answer-basis record in the assessment and defer the full trace to F0036/F0038. The draft trace schema also requires a graph projection, which does not exist in v0.1, and BLUEPRINT section 4.7 binds it at F0036/F0038 |
| D4 | What does the first F0023 release include? | Entity 360 with facts, history, evidence and existing grants for internal users. Give the ADR-0070 section 5 access amendment its own feature ID, as the ADR requires. Move the account hierarchy and ownership views to F0044: no v0.1 extraction produces those facts |

H3 (who starts an assessment, and from where) needed a product answer; it was decided later the same day (see below).

### Suggested working order

1. Decide D1 and D4 (done, see below).
2. Plan F0015 and F0020 first; they head the two chains into F0065. Run the F0065 rework with F0020 Phase B.
3. Plan F0017 before F0022 Phase A, so R8 has an identity contract. F0019 can run at any time before F0065.

### Changes and checks

Edited the F0015, F0022, F0024, F0043 and F0066 shards, the roadmap prose, one BLUEPRINT sentence and this section. Not run: PostgreSQL, browser, model-extraction and security-scan suites.

### Operator decisions — 2026-12-30

The operator accepted the recommendations for D1 and D4. These supersede the open wording in R3, R4 and R7 above and in the archived F0018 handoff, which stays as history.

- **D1:** F0015 owns the extraction mapping, F0016 emits it, and F0024 keeps the integrated proof.
- **D4:** the first F0023 release shows facts, history and evidence to internal users under existing grants. [F0070](../features/F0070-role-derived-access/README.md) is reserved for role-derived access. Account hierarchy and ownership views move to F0044.

F0070's v0.2A placement is provisional and was chosen by the reviewer. No plan or ADR is approved.

The operator then accepted the remaining recommendations. Details are in the linked READMEs.

- **R1, R2, D2, D3 and H3:** [F0065](../features/F0065-grounded-gl-guideline-assessment/README.md) closes on facts committed through F0018 from test data, stores its answer basis in the assessment, and is started by a GL underwriter in Entity 360. The real-model proof moves to F0024/F0025. F0065 stays blocked until its plan rework is approved.
- **R8:** [F0022](../features/F0022-document-360-and-native-evidence-review/README.md) owns the review-to-commit step and depends on F0017. A service principal commits, never the reviewer action.
- **R9:** [F0015](../features/F0015-extraction-profile-compiler/README.md) carries the v0.1 field list. How named insured and carrier map is left to its Phase B.
