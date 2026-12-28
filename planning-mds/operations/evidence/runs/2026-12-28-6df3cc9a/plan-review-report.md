# F0018 Plan Review — 2026-12-28-6df3cc9a

## Decision

**NOT READY.** Do not start `feature.md` for F0018 until the missing owner in CR-001 is assigned and the High findings are repaired or explicitly accepted.

- **Severity policy result:** CONDITIONALLY READY (`gate_policy.py`, profile `review-family`, variant `plan`): 0 Critical, 4 High.
- **Override:** the action contract states "missing build-critical owner -> NOT READY". CR-001 shows that `neuron/` code must change for S0009, while the plan marks its only permitted implementer, the AI Engineer, as N/A.
- **What changes the verdict:** adding the `neuron/` scope and its owner to the plan removes the override. The remaining High findings would then leave the plan CONDITIONALLY READY until repaired or accepted by the operator with an owner and target date.

Scope: feature F0018, full current working-tree package, no DIFF_RANGE. Plan under review: run `2026-12-27-ac7e0cbd` (Phase A+B approved). NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`.

This verdict does not withdraw or supersede the operator's Phase A/B approvals. It records gaps in the current artifacts, which take precedence over prior approval under the action's conflict rules. The three role lanes were performed one after another by a single reviewer session, not by independent agents. Security has no lane in this action; nothing here is a Security signoff.

Path prefixes: `F/` is `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/`; `S/` is `planning-mds/schemas/`. Other paths are product-relative.

## Findings By Severity

| ID | Severity | Finding | Repair owner |
|---|---|---|---|
| CR-001 | High, **missing owner** | The `neuron/` worker must change for the role/RLS cutover, but the plan omits it and assigns no AI Engineer; cross-tenant job claiming has no design | Architect + PM (assign AI Engineer) |
| ARCH-001 | High | A source-authority policy can be released but no operation activates it, so no rule can ever match | Architect |
| ARCH-002 | High | Operator capabilities have no provisioning path, two commands have no matching capability, and operator idempotency has no storage | Architect + Security + DevOps |
| ARCH-003 | High | The referral contract is undefined: which refusals qualify, what review item is created, and how it closes | Architect + PM |
| ARCH-004 | Medium | Callers have no way to obtain the commit basis, and the basis schema cannot express "no policy exists" | Architect |
| ARCH-005 | Medium | Referral deduplication bytes include the idempotency key, so a repeat under a new key creates a second task | Architect |
| ARCH-006 | Medium | Source-withdrawal read behavior conflicts with, or is ambiguous against, accepted ADR-0083 D7 | Architect + PM |
| ARCH-007 | Medium | The security authorization review says it is completed in F0018 Phase B; it was not updated | Security + Architect |
| ARCH-008 | Medium | The commit API contract has a duplicate `503` key and names no code for an idempotency mismatch | Architect |
| PM-001 | Low | Status text is stale in three places and the signoff-role table is split by a blank line | Product Manager |

Totals: 0 Critical, 4 High, 5 Medium, 1 Low.

## Product Readiness

Lane owner: Product Manager. Lane result: requirements are ready apart from the shared decisions noted in ARCH-003 and ARCH-006. All ten stories (70 ACs), the PRD, personas, checklist, README, STATUS, GETTING-STARTED and worked examples were read.

### PM-001 — Low — Stale status text and a split signoff table

**Evidence:** `planning-mds/BLUEPRINT.md:316` still opens "Phase A draft" and ends "Canonical/ontology shard updates remain Phase B" although Phase B is approved. `F/README.md:45` still describes the assembly plan as future work, authored "only after explicit Phase A approval". `F/worked-examples.md:62` says the assembly plan "will identify" commands it already contains. In `F/STATUS.md`, section Required Signoff Roles, a blank line after the Code Reviewer row ends the Markdown table, so the Security Reviewer, DevOps and Architect rows render as plain text.

**Consequence:** A reader or table parser can miss three required signoff roles. **Repair:** Refresh the text and remove the blank line.

### Checks

| Check | Outcome |
|---|---|
| BRAIN-SCOPE | Pass. Value, exclusions and per-owner boundaries are explicit (`F/PRD.md` Business Objective, Scope & Boundaries). All 70 ACs state observable outcomes including refusals. |
| Mutation contracts | Pass at requirement level. Each story names entry point, saved result, reload evidence and role limits (Interaction Contract in each story). Rendering alone is ruled out. |
| Vague terms | "Eligible for human adjudication" (S0004 AC3) is delegated to the Architect (`F/PRD.md:119`, S0004 Questions & Assumptions) and was not resolved. See ARCH-003. |
| UI readiness | Not applicable. The "No UI" justification is written (`F/PRD.md` UX / Screens, Screen Layouts); F0022/F0023 own display. |
| Personas | Pass. Six existing personas reused; no persona implies a grant (`F/personas.md`). |
| Operator decisions | Pass. Q1 (separate attestation) and Q2 (no reviewer override) appear consistently in the PRD, S0001 AC4/AC6, S0003 AC6 and the design. |
| Trackers | F0018 is in Now, and REGISTRY, ROADMAP and STORY-INDEX agree. Validator results are under Validation Evidence. |

## Architecture Readiness

Lane owner: Architect. Lane result: three High, five Medium. The core commit design is sound: it keeps the shipped temporal algorithm, uses one unit of work and adds no reviewer override. The gaps are in the operator path, the referral path and shared contracts.

### ARCH-001 — High — Released policies cannot be activated

**Evidence:** `F/commit-design.md:67` says the operator publishes immutable releases plus "append-only approval/activation events" and "only a selected approved release can match". `F/database-boundaries.md:116` stores those events in `source_authority_selection`, and `:137` says "No implicit first policy activation". No operation writes that table. `SourceAuthorityPolicyService` has only `release`, `attest` and `select`, where `select` evaluates a proposal (`F/commit-design.md:40-46`). The CLI has five commands, none of which activates or revokes a policy (`F/commit-design.md:110`; `S/operator-command-v1.schema.json:17,157,231,285,344`).

**Consequence:** Built as written, every proposal ends in `source_authority_no_rule` and nothing can be accepted, including the $2M case in S0001 AC2. The builder would have to decide whether release means activation, which contradicts the explicit "no implicit activation" rule, or invent a command.

**Repair:** Add activate and revoke operations with schema, capability, event type and audit, or state that release activates and remove the separate concept. Cover replacing an active version and rolling back.

### ARCH-002 — High — The operator authority path is incomplete

**Evidence:**
- **No provisioning path.** `operator_capability` is written "only through the separate offline administration path" (`F/commit-design.md:63`). No file, command, owner or test for that path appears in `F/feature-assembly-plan.md`, sections Existing code and New files. The same table holds `execute_canonical_commit`, which every accepting principal needs.
- **Unmapped commands.** The capability actions are `release_source_policy`, `attest_source`, `withdraw_source`, `revoke_access` and `record_deletion` (`F/commit-design.md:63`). `bind-context` and `revoke-attestation` have no stated action.
- **No idempotency storage.** Every command requires an idempotency key and the receipt can say `REPLAYED`, but no table in `F/database-boundaries.md:113-131` stores an operator command key. `commit_attempt` cannot hold it, because its key requires a slot. S0008 AC4 requires idempotency per logical request.
- **No event type.** The receipt requires `event_id` for all commands, while the event schema has no type for attestation revocation or context binding (`S/semantic-commit-event-v1.schema.json:28-36`).

**Consequence:** After cutover, no commit can be accepted in any environment until someone invents a way to grant the capability. The builder would also be choosing who may bind a slot's business context, which is an authority decision.

**Repair:** Specify the provisioning tool, its owner and its audit; map every command to one action; add command-key storage with payload comparison; complete the event types. `scripts/dev/provision_delegation.py` is a shipped precedent.

### ARCH-003 — High — The review referral contract is undefined

**Evidence:**
- **Eligibility.** S0004 AC3 requires referrals for temporal refusals "eligible for human adjudication". `F/PRD.md:119` assigns the "exact refusal/referral taxonomy" to the Architect. The design only says `CommitRefused` carries "referral eligibility" and uses an undefined `reason_family` (`F/commit-design.md:90-92`). None of the shipped temporal reason codes (`engine/packages/brain-domain/src/brain_domain/temporal.py:62-91`) or the answer-rejection codes is classified.
- **Review item.** The referral "links a normal existing review_item" (`F/commit-design.md:92`). A fresh authority refusal may have no review item. Creating one requires exactly one assertion and version (`ReviewItemRow`, `engine/packages/brain-persistence/src/brain_persistence/models.py:287-301`) and one of five types, none of which covers source authority (`engine/packages/brain-domain/src/brain_domain/review.py:18`). A proposal can cite several assertions, or none for a reviewed retraction. The plan lists the review package as "regression only unless" needed (`F/feature-assembly-plan.md:47`).
- **Closure.** Nothing says what happens to an open referral after a corrected policy leads to acceptance, or what an ACCEPT or REJECT annotation on it means under Q2.

**Consequence:** The builder must decide which refusals become human work and how reviewers see them. Those are product and workflow rules, and S0004 AC2–AC4 cannot be tested without them.

**Repair:** Add a table of every refusal code with status, referral yes/no and reason family. Define the item type, assertion selection, multi- and zero-assertion cases, and closure.

### ARCH-004 — Medium — The commit basis is hard to obtain and cannot say "no policy"

**Evidence:** `S/canonical-commit-basis-v1.schema.json:58-87` requires `expected_source_policy` with an ID and version, plus context key, attestation IDs, ontology release and bundle digest. The plan describes no authorized read that gives a caller those values; only operator receipts return IDs, and no new endpoint is added (`F/commit-design.md:108`). A caller told `source_basis_stale` must send a "refreshed expected basis" (`:92`) but is not told where to get it. If no policy exists, a valid basis cannot be formed, and an omitted basis is described as missing authority, so it is unclear when `source_authority_no_rule` is returned.

**Repair:** Name the authorized source for each basis field, and make the expected policy optional or nullable with defined precedence between the "required" and "no rule" codes.

### ARCH-005 — Medium — Referral deduplication uses bytes that include the idempotency key

**Evidence:** `F/commit-design.md:77` builds the normalized bytes from "the complete original request" and excludes only transport trace and server time. `idempotency_key` is a required request field (`S/canonical-commit-request.schema.json`). `F/commit-design.md:92` deduplicates referrals on those bytes.

**Consequence:** The same refused proposal sent with a new key creates a second actionable task, contrary to S0004 AC4. **Repair:** Exclude the key from the proposal fingerprint; it is already part of the attempt identity.

### ARCH-006 — Medium — Withdrawal semantics are ambiguous against ADR-0083

**Evidence:** Accepted ADR-0083 D7 says reads after `SOURCE_WITHDRAWN` are "Unchanged until a reviewed retraction". The plan has the evaluator honor a "tombstone/source-eligibility restriction" (`F/feature-assembly-plan.md:41`) while withdrawal "appends eligibility metadata" (`F/commit-design.md:100`), and "revoked-source decisions" take part in read hydration, where one restricted dependency refuses the whole result (`F/database-boundaries.md:146`). The plan also does not say whether a withdrawn source can support a new commit. `target_kind` on tombstones is free text (`S/lifecycle-record-v1.schema.json:62`).

**Consequence:** An implementation could block reads that ADR-0083 keeps available. **Repair:** State the read and commit effect of each event, confirm withdrawal does not deny reads, and make `target_kind` a closed list.

### ARCH-007 — Medium — The Phase B security review was not updated

**Evidence:** `planning-mds/security/authorization-review.md:5` names the Security role as owner and says the review "completes during Phase B of F0002 and F0018". No file under `planning-mds/security/` changed in this plan. The plan adds new trust boundaries: a scope-ticket issuer, SECURITY DEFINER bootstrap functions and an operator capability registry. ADR-0086 defers Security co-review to feature delivery.

**Repair:** Have Security review the issuer, bootstrap and operator design and update the authorization review before migration code starts, or have the operator record a deferral with an owner and date.

### ARCH-008 — Medium — Commit API contract defects

**Evidence:** `planning-mds/api/brain-api.yaml:407` adds a second `'503'` response to `commitFact`; the original is at `:451`. YAML mapping keys must be unique. Common parsers keep the last one, so the new response text is silently lost, and strict parsers reject the file. The shared `Conflict` response (`:747`) describes stale versions and temporal conflicts but no code for a reused key with a different payload, which S0005 AC2 requires. `derivation_closure_refused` (`F/commit-design.md:98`) is also not listed in the API contract.

`BadRequest` is duplicated in the same file at `:723` and `:767`. That defect predates this plan and is recorded for the owner only.

**Repair:** Merge the 503 entries and list the new 409 and 422 codes.

### Checks

| Check | Outcome |
|---|---|
| BRAIN-AUTHORITY | Pass. ADR-0086 stays Proposed; accepted ADR-0041/0062/0077/0078/0083 are named as controlling (`F/feature-assembly-plan.md:5`). One conflict: ARCH-006. |
| BRAIN-EVIDENCE | Pass. Exact assertions, attestations and source basis are retained per commit (`F/commit-design.md:80-83`); no inferred links (`:98`). |
| BRAIN-PARSE-ONCE | Not applicable. Parsing and interpretation are excluded (`F/PRD.md` Out of Scope). Attestation binds an immutable document version. |
| BRAIN-TEMPORAL | Pass. Shipped placement is preserved, and STATE, EVENT, ETERNAL, remainder and reviewed-retraction cases are in S0005 AC5 and the proof map (`F/feature-assembly-plan.md:137`). |
| BRAIN-AUTHORIZATION | Gap: ARCH-002, ARCH-007. Conjunctive checks, non-disclosing 404 and negative cases are specified (S0002; `F/commit-design.md:75-84`). Architect assessment only, not a Security signoff. |
| BRAIN-EXAMPLES | Pass for coverage. EX-COMMIT-001–007 have definitions, boundaries and owners and are labeled synthetic; reproduction is planned in S0010. ARCH-003 leaves the referral concept incomplete. |
| Table inventory | Pass. The 65-row inventory was compared with all migrations: 63 tables matched by literal name, and the remaining two are created in migration 0016. Proposed revisions 0021/0022 follow the actual head, 0020. |
| Operator audit in shared outbox | Accepted as designed: `outbox_event.commit_id` is required, and operator mutations use an owning registry row (`F/commit-design.md:100`). |
| NFRs | Pass. 80% changed-line coverage and zero-leak negatives are measurable; latency is measured without an invented budget. |
| KG alignment | The shard's dependencies, ADRs, schemas and planning-only bindings match the raw artifacts. Routing was partial with a stale index and was used for navigation only. |

## Buildability Challenge

Lane owner: Code Reviewer. Lane result: one High that also triggers the missing-owner rule.

### CR-001 — High, missing build-critical owner — The document worker is absent from the cutover

**Evidence:**
- **The code is affected.** Migration 0022 forces row security on `document_job`, `content_artifact`, `resource_access` and the other tables the worker uses, and missing scope raises a failure (`F/database-boundaries.md:17,41-107`). `neuron/packages/brain-ingestion/src/brain_ingestion/worker_cli.py:232-235` builds the worker's database engine. `submission.py` in the same package opens raw sessions and connections at lines 73, 176, 302, 325, 452, 459, 486, 491, 770, 817 and 854. `integrity_sweep.py:95` queries artifacts and access rows directly. None of them binds a scope ticket.
- **The plan omits it.** The file table in `F/feature-assembly-plan.md` covers `engine/` worker files but has no `neuron/` path, although Step 5 claims "all runtime configuration paths" (`:21`). It also omits `engine/packages/brain-ontology/src/brain_ontology/runtime.py:60`, which has an administrative fallback DSN, as well as `docker-compose.e2e.yml` and `.env.example`. `F/database-boundaries.md:138` names job and ontology callers only in general terms.
- **No owner.** `F/feature-assembly-plan.md:146` says no AI implementation is assigned, and `F/STATUS.md:27` marks AI N/A. The framework gives `neuron/**` implementation writes only to the AI Engineer and says layers may not cross (`agents/agent-map.yaml:107-118,476`); any change under `neuron/` puts that role in scope (`agents/actions/feature.md:161-165`).
- **Job claiming is undesigned.** `DocumentJobQueue.claim` selects ready jobs across all tenants before a tenant is known (`engine/packages/brain-jobs/src/brain_jobs/queue.py:361-377`). The plan offers one phrase, a "tenant-scoped queue function" (`F/feature-assembly-plan.md:42`), and it is missing from the bootstrap function list (`F/database-boundaries.md:13`). `OutboxDeliveryService.run_once` likewise takes a `scope` with no stated way to enumerate scopes (`F/commit-design.md:104`).
- **Worker identity.** The worker takes its actor from the `BRAIN_WORKER_PRINCIPAL_ID` variable, while tickets require credential verification (ADR-0086 decision 7). The plan does not connect the two.

**Consequence:** Applying 0022 as planned stops document ingestion, repair and package operations, or leads someone to keep a privileged worker connection, which S0009 AC1 forbids.

**Repair:** Add the `neuron/` files and the other connection owners to the plan, assign the AI Engineer in STATUS and the assembly plan, define cross-tenant dispatch (function, returned columns, fairness, exhausted-job handling), and define how a worker principal is verified for a ticket.

### Checks

| Check | Outcome |
|---|---|
| BRAIN-BUILDABILITY | **Gap: CR-001**, plus the invented decisions in ARCH-001 to ARCH-003. |
| Slice size | Large but ordered: ten stories in six steps with checkpoints. Step 5 touches every runtime database consumer and is the highest-risk step. Observation, not a finding: consider a stop-and-review checkpoint between Steps 4 and 5. |
| Role handoffs | Backend, QE, Security, DevOps and Architect are clear (`F/feature-assembly-plan.md:146`). AI is wrongly excluded; Frontend N/A is correct. |
| Acceptance criteria to tests | Pass. Every AC maps to a named proof file and case (`F/feature-assembly-plan.md:127-142`). S0004's mapping depends on ARCH-003, and S0009's lacks worker CLI cases. |
| File direction | Good for `engine/`. The claimed seams were confirmed: the facts route is the only production caller of `CanonicalCommitService`, and `mutate` already has a same-transaction read hook to extend. |
| Dependencies | Pass. F0002 and F0007–F0011 are archived; F0065 and F0026 boundaries are explicit. |
| High-impact areas needing extra review | `brain_security/execution.py`, `brain_persistence/authx.py`, `brain_jobs/queue.py`, migration 0022. |

No feature-assembly-plan.md requirement was imposed; the existing file was reviewed as evidence.

## Validation Evidence

All PR2 commands ran through `run-gate.py`, exited 0 and changed no plan file. The gate runner keeps exit codes but not standard output for the core validators; the raw output of the product check is in `artifacts/project-checks/`.

| Command | Exit | Result |
|---|---|---|
| `check-plan-approvals.py --plan-scope feature --target F0018` | 0 | One current approval: run `2026-12-27-ac7e0cbd` |
| `validate-stories.py` (F0018 folder) | 0 | Pass |
| `validate-trackers.py` | 0 | Pass |
| `scripts/kg/validate.py` | 0 | Pass |
| `scripts/kg/validate.py --check-drift` | 0 | Pass |
| `validate_templates.py` | 0 | Pass |
| Product check `plan-readiness` | 0 | Pass, no findings |

These checks validate structure. None of them detects the findings above; for example, the duplicate API key in ARCH-008 passes all seven. No validator was skipped. No runtime test was run, because this is a planning audit.

## Artifact Trace

Raw artifacts read, omissions and the run environment are listed in [artifact-trace.md](artifact-trace.md). Gate results are in [gate-decisions.md](gate-decisions.md) and [lifecycle-gates.log](lifecycle-gates.log).
