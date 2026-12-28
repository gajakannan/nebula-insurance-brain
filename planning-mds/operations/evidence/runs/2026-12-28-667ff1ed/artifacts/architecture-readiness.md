## Architecture Readiness

Owner: architect (`/root/architecture_review`). Scope: F0018 current raw planning package; NEBULA_PRODUCT_ROOT=/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain; run 2026-12-28-667ff1ed. Independent read-only review; no plan, source, graph, approval or feature-evidence changes.

**Architecture assessment:** the source-policy, current-authority, referral, lifecycle and row-isolation design is substantive and traceable to the 70 ACs. Two cross-lane findings remain relevant: CR-001 High (immutable F0011 contract identity/version and adoption choice) and CR-002 Medium (inconsistent uncertainty-lookup instruction). Explicit matching retry is already replay-safe under fresh disclosure checks (`commit-design.md:110`); CR-002 is a clarification, not a missing safe-retry capability. The Code Reviewer owns those findings and their severity; this lane does not duplicate their counts. Architecture contributes **0 additional critical, 0 additional high, 0 medium, 0 low** findings. This assessment does not independently grant READY or waive PR2.

### Evidence and judgments

| Area | Assessment and concrete raw evidence |
|---|---|
| Service/layer boundary | Coordinator surrounds the existing temporal placement service; frozen domain carriers and ports keep persistence out of domain/application packages. See `commit-design.md:7` (Application interfaces), `feature-assembly-plan.md:71` (New files) and `architecture/SOLUTION-PATTERNS.md`, patterns 1/4/8. Persistent callers require the coordinator-created acceptance proof (`commit-design.md:108`). |
| Policy, attestation and activation | Exact immutable document-version source attestation is distinct from classification; policy keys/whole intervals and non-authoritative source dispositions are explicit (`commit-design.md:77`). Release, activation, replacement, rollback, deactivation and overlap serialization are specified (`commit-design.md:85`). No migration activates a release or fabricates source authority. |
| Current access and transaction integrity | Primary current authority, complete source/review/input closure, deterministic global lock order, same-UoW prepare/emission checks and response validation precede the single commit (`commit-design.md:99`). Copied predecessor attestation and later-evidence restriction tightening remain mandatory. Replay rechecks current disclosure. The uncertainty-recovery access contract remains CR-002. |
| Failure/referral lifecycle | Rollback-first durable refusal handling and safe sink failure are explicit (`commit-design.md:114`). A closed taxonomy distinguishes 202 source referrals, preserved 422/409 outcomes and denial/malformed paths (`commit-design.md:120`). Proposal fingerprint excludes idempotency key; anchor, complete assertion list, referral generations and closure events are specified (`commit-design.md:140`, `:146`, `:154`). No review annotation grants authority. |
| Obtainable expected basis | Null expectations, in-process read_basis and authorized 409 current_basis establish a current-basis refresh flow without inventing an authority override (`commit-design.md:170`; `canonical-commit-basis-v1.schema.json`; `canonical-commit-basis-problem-v1.schema.json`). This solves basis acquisition, not CR-002's uncertain-result lookup. |
| Bitemporal/change compatibility | STATE/EVENT/ETERNAL placement stays in the shipped service; close-only history, exact reviewed correction/retraction content/time and copied-source READ checks remain (`commit-design.md:99`, `feature-assembly-plan.md:112` Step 2, `:151` All-AC mapping). Accepted ADR-0007/0078/0083 remain controlling. |
| Outbox and exact dependencies | Events, consumer/version/generation delivery identities, fenced leases and local atomic receipt/acknowledgement are explicit (`commit-design.md:206`; `database-boundaries.md:131`). Exact input-version/rule links are bounded at depth 8 / 256 refs and refuse missing/foreign/cyclic closure (`commit-design.md:191`). ASSESSMENT stays unsupported until F0065's producer; no absent producer or AGE/vector delivery is claimed. |
| Lifecycle/current restrictions | Withdrawal changes new acceptance eligibility, with existing reads unchanged; access revocation is principal-specific; deletion denies dependent reads/replays with content-free tombstones. Canonical retraction preserves temporal history (`commit-design.md:191`; `database-boundaries.md:192`). This agrees with accepted ADR-0083 D7; F0026 retains purge/restore qualification. |
| Operator boundary | Seven command variants, per-action target capability, byte-bound command replay and offline grant/revoke/list provisioning are specified (`commit-design.md:216`, `:238`; `operator-command-v1.schema.json`). Attributed operator context is verified; offline provisioning attribution is explicitly asserted, with Security review still pending. |
| Runtime isolation and handoffs | Actual-role/table inventory, scope tickets, protected transaction context, fixed-function bootstrap, worker identity, fair KB dispatch, host-wide queue limit and all connection owners are explicit (`database-boundaries.md:7`, `:17`, `:37`, `:59`, `:131`, `:170`). AI Engineer owns neuron changes; DevOps owns runtime cutover. Catalog mismatches and unsafe downgrade block startup/cutover (`database-boundaries.md:161`). |
| API/schema readiness | Existing commit transport, response schemas and event boundary have explicit proposed contracts: `commit-api-design.yaml`, `canonical-commit-request-design.schema.json`, `contract-inventory.yaml`, nine new shared schemas, and `planning-mds/api/brain-commit-events.yaml`. Contract immutability/adoption is CR-001; non-mutating recovery is CR-002. Neither is treated as a low documentation issue. |
| NFR/testability | Zero unauthorized payloads/effects, atomicity, one result per retry, actual-role negative matrix, deterministic failure/race/restart cases and >=80% changed executable lines are measurable (`PRD.md:20`; `feature-assembly-plan.md:151`, `:168`). Production latency/lag is deliberately measured later with F0026 qualification, not claimed as an approved SLO. |
| KG/raw alignment | Exact F0018 routing has zero binding gaps and a complete index, with bounded route/symbol omissions. The authored `planning-mds/kg-source/features/F0018.yaml:1` current path/status/dependencies and `:61` rework notes agree with the raw current design, including AI handoff and pending Security review. Proposed paths stay outside live bindings. PR2 owns formal KG freshness/drift validation. |

All abbreviated feature-local paths above are under `planning-mds/features/F0018-canonical-commit-service-and-action-authorization/`.

### Product checklist outcomes

| Rule | Outcome | Feature-specific planning evidence |
|---|---|---|
| BRAIN-SCOPE | PM-owned; inspected and no additional architecture scope objection | `PRD.md:26`, `:40`, `:54`; all ten story AC sections. |
| BRAIN-AUTHORITY | PASS as a planning boundary | Proposed ADR-0086 Status and Acceptance proofs (`planning-mds/architecture/decisions/ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md:3`, `:56`); `PRD.md:117`. Planning approval does not accept ADR-0038/0042/0043/0086. |
| BRAIN-EVIDENCE | PASS in the design | `commit-design.md:99` complete source closure; `:191` exact derivation inputs; `F0018-S0002` AC2/AC7 and `F0018-S0007` AC1–AC4. Governing ADR-0010 inspected. |
| BRAIN-PARSE-ONCE | PASS for explicit exclusion and preserved worker behavior | `PRD.md:43` excludes reparse/model/extraction activation; `feature-assembly-plan.md:168` worker scope-only handoff and neuron regressions. No new ingestion/reinterpretation algorithm is in scope. Governing ADR-0003 inspected. |
| BRAIN-TEMPORAL | PASS in the design | `commit-design.md:99`; S0003 AC3–AC4; S0005 AC4–AC7; accepted ADR-0007 and ADR-0078 close-only contract, with ADR-0083 correction/retraction amendment. |
| BRAIN-AUTHORIZATION | Planned controls present; independent Security acceptance PENDING at required stage | `database-boundaries.md:7`, `:17`, `:37`; `planning-mds/security/authorization-review.md:44` explicitly requires independent Security PASS before any 0022 code. Security questions and residual assumptions are not misreported as accepted. Owner: Security Reviewer; enforcement point: step 5c (`feature-assembly-plan.md:124`). |
| BRAIN-BUILDABILITY | Code-reviewer owns; CR-001 High; CR-002 Medium | `feature-assembly-plan.md:201` unresolved identity/pin choice; `commit-design.md:39` read_attempt needs attempt_id, `:189` prescribes identity query, `:212` transport does not expose it. See Buildability Challenge. |
| BRAIN-EXAMPLES | PASS at planning/structural level | `worked-examples.md` Definitions + EX-COMMIT-001–007; `planning-mds/domain/glossary.md:522`; `planning-mds/examples/README.md:110`, `:126`; contract-inventory and all 34 contract-examples cases. Synthetic provenance/holdout separation and S0010 later runtime reproduction are explicit. |

### Supplementary validation

Read-only JSON Schema 2020-12 validation, with local-only reference registry and format checks, matches expected validity for **34/34** supplied structural cases. Raw command/result: `artifacts/review-sessions/135548462995-architect-example-validation.log` (exit 0). This demonstrates structural conformance only; no runtime authorization, SQL isolation, source authenticity or deployment proof is claimed.

### Skips and retained gates

- No frontend screen/wireframe/accessibility review: `PRD.md:73` explicitly says No UI; existing UI is outside this scope.
- No compile/runtime/security attack execution, migrations or PostgreSQL role probes: this is a planning audit; the feature action owns the specified proofs and independent Security signoff.
- No AGE/vector/assessment/physical purge/restore implementation review: explicit future owners in `PRD.md:40` and `commit-design.md:191`/`:206`.
- No approval history repair or acceptance from historical tokens: parent PR2 runs the dedicated approval validator; raw current artifact gaps take precedence.
- Existing assembly plan was inspected because it exists; its existence was not imposed as a plan prerequisite.

### PR3 architect self-review

Completed: current raw planning evidence was read directly; citations above resolve to exact paths/section headings; CR-001 retains High severity and CR-002 is Medium because explicit safe matching retry is already defined and stay owned by Code Reviewer; skipped items have scope reasons; pending Security design review remains explicit and cannot be satisfied by this architect assessment. No additional architect-owned findings or unresolved owner disagreement established.
