# F0018 commit, policy and outcome design

**Authority:** approved Phase A PRD/70 ACs; proposed ADR-0086. Phase B design approved by operator `approve-phase-b` on 2026-12-27. All code signatures below are design, not runtime implementation.

**Amendment, plan run `2026-12-28-1668e166`:** repairs plan-review `2026-12-28-6df3cc9a` findings ARCH-001 to ARCH-006 and ARCH-008. Amended design re-approved by operator `approve-phase-b` on 2026-12-28. The 70 Phase A ACs are unchanged.

**Amendment, plan run `2026-12-28-75fa138e`:** repairs plan-review `2026-12-28-667ff1ed` findings CR-001 and CR-002: [request contract version](#request-contract-version) and [durability](#durability). Re-approved by operator `approve-phase-b` on 2026-12-28.

## Application interfaces and carriers

`brain_domain/commits.py` contains frozen carriers with UUID IDs, UTC aware datetimes and tuple collections. No SQL or contracts import enters the domain. JSON Schemas give the complete serialized shapes; these service signatures define ownership.

```python
@dataclass(frozen=True)
class CommitIdentity:
    tenant_id: UUID
    knowledge_base_id: UUID
    principal_id: UUID
    slot_id: UUID
    idempotency_key: str

@dataclass(frozen=True)
class SourcePolicySelection:
    policy_id: UUID
    version: int
    rule_id: str
    attestation_ids: tuple[UUID, ...]
    disposition: Literal['AUTHORITATIVE', 'ADVISORY', 'REQUESTED_TERMS']

@dataclass(frozen=True)
class CommitAttemptResult:
    attempt_id: UUID
    outcome: Literal['ACCEPTED', 'REPLAYED', 'REVIEW_REQUIRED', 'REFUSED']
    reason_code: str | None
    commit_result: CommitResult | None
    referral_id: UUID | None

class CanonicalCommitCoordinator:
    async def submit(self, principal: Principal, proposal: CommitProposal,
                     basis: CommitBasis | None, *, trace_id: str) -> CommitAttemptResult: ...
    async def read_attempt(self, principal: Principal, slot_id: UUID, attempt_id: UUID,
                           *, trace_id: str) -> CommitAttemptResult: ...
    async def read_basis(self, principal: Principal, proposal: CommitProposal,
                         *, trace_id: str) -> CommitBasis: ...

class SourceAuthorityPolicyService:
    async def release(self, operator: VerifiedOperatorContext,
                      candidate: SourcePolicyRelease) -> UUID: ...
    async def activate(self, operator: VerifiedOperatorContext, release: PolicyVersionRef,
                       expected_active: PolicyVersionRef | None) -> UUID: ...
    async def deactivate(self, operator: VerifiedOperatorContext, release: PolicyVersionRef,
                         reason: str) -> UUID: ...
    async def attest(self, operator: VerifiedOperatorContext,
                     source: SourceAttestation) -> UUID: ...
    async def revoke_attestation(self, operator: VerifiedOperatorContext, attestation_id: UUID,
                                 reason: str) -> UUID: ...
    async def bind_context(self, operator: VerifiedOperatorContext, slot_id: UUID,
                           context_key: str, attestation_id: UUID) -> UUID: ...
    async def select(self, scope: AuthorizedMutation, proposal: CommitProposal,
                     basis: CommitBasis) -> SourcePolicySelection: ...

class DerivationRecorder:
    async def record(self, context: AuthorizedMutation, result: ResultRef,
                     dependencies: DerivationDependencies) -> UUID: ...

class LifecycleRecorder:
    async def record(self, operator: VerifiedOperatorContext,
                     request: LifecycleRecordRequest) -> UUID: ...

class CommitStore(Protocol):
    async def reserve_attempt(self, identity: CommitIdentity, normalized: bytes) -> AttemptReservation: ...
    async def lock_basis(self, proposal: CommitProposal, basis: CommitBasis | None) -> PreparedCommit: ...
    async def persist_outcome(self, outcome: CommitAttemptResult, audit_ids: tuple[UUID, ...]) -> None: ...
    async def record_failed_attempt(self, metadata: RefusalMetadata, decisions: tuple[AuthorizationDecision, ...]) -> None: ...
```

`VerifiedOperatorContext` is created only by the configured operator authority adapter: verified principal, explicit provisioned action/tenant/KB ceiling, authority revision and trace. `brain_operator` database EXECUTE privilege is necessary but not sufficient. The provisioned `operator_capability` row supplies one or more actions from the closed list in [Operator commands and capabilities](#operator-commands-and-capabilities), exact target/tenant/KB and expiry; never derive these from a persona, request body or ordinary role. The same operator-provisioned capability registry supplies a separate deny-by-default `execute_canonical_commit` ceiling for the specifically designated commit-service principal. This is conjunctive with existing fact_slot:commit permission and is never provisioned for extraction-worker principals. It confers none of the policy/attestation/lifecycle administration actions. Provision/revoke this table only through the separate offline administration path, `scripts/ops/provision_capability.py` (see [Capability provisioning](#capability-provisioning)). The CLI obtains verified service/user identity through existing verification/resolution and applies the same target checks; no browser permission or endpoint is added.

## Source policy and attestation

The operator publishes immutable releases and append-only activation events. Releasing a policy never activates it. Only an activated release can match; see [Policy activation](#policy-activation). Each rule is exact on tenant/KB, domain, stored major-versioned predicate and opaque `context_key`. The context is server-bound to a slot in `commit_context`; the operator provisions that binding with an attested source, and an existing binding is changed only by an attributed new context event. A caller's basis is an expected value, never the source of truth. Semantic kinds such as issued terms versus requested terms use different context identifiers. A source attestation binds an exact immutable document version, not all versions of a document. Retiring/revoking an attestation appends an event; its earlier content is not rewritten.

Policy effective ranges are half-open business-time intervals and must cover the entire proposed valid range. An ETERNAL proposal needs an unbounded policy interval; an unknown/unattested bound cannot silently select a finite rule. If zero rules apply, return `source_authority_no_rule`; if contradictory matches or competing authoritative assertions remain unresolved, return `source_authority_conflict`. These are referrals, not precedence decisions. A policy correction/new release resolves the conflict; annotations cannot override it. Multiple evidence sources supporting one identical answer are permitted when every source is entitled, bound and allowed under the selected policy. Requested/advisory assertions remain stored and cannot be promoted as issued truth. A cited assertion supports an answer only when it has the slot's exact predicate and states the same canonical answer (R47); any other cited value is a competing assertion. At least one such assertion is required; ending evidence does not count (R54).

Initial GL release is an operator-reviewed candidate constructed with the real installed GL predicate keys and context bindings. It implements the ADR-0038 matrix exactly: issued limits/terms/attached endorsements require AUTHENTICATED_ISSUED_PACKAGE; SUBMISSION/BROKER_CORRESPONDENCE remain REQUESTED_TERMS; issuance observations have no producer in v0.1; underwriter decisions require an authorized decision record. No catch-all predicate, term or tenant is seeded. The design/example policy below is synthetic and not a deployed policy approval. Actual first release approval is an operator action during feature delivery and F0024 carries integrated proof.

### Policy activation

`release-policy` stores an immutable approved version. `activate-policy` and `deactivate-policy` are separate, separately authorized operator commands. Each appends one `source_authority_selection` event (`ACTIVATED` or `DEACTIVATED`) with sequence, release reference, actor, time and approval reference. A release is active when its latest event is `ACTIVATED`.

- **Applicability key:** `(tenant, KB, domain, predicate_key, context_key)`. Evaluation takes a shared transaction advisory lock on this key at the policy position in the lock order. Activation and deactivation take the exclusive lock, so a commit sees the state before or after the change, never a mixture.
- **First activation:** `expected_active` is null. If an active release for the key already covers any part of the interval, refuse with `policy_activation_conflict`.
- **Replacement:** `expected_active` names the active version. The command appends `DEACTIVATED` for it and `ACTIVATED` for the new version in one transaction. If the named version is not the active one, refuse with `policy_activation_stale`.
- **Rollback:** activate the earlier version again, naming the current one as `expected_active`. No release row changes.
- **Deactivation without replacement:** later proposals for the key return `source_authority_no_rule`. Accepted facts are not changed.
- **Overlap:** two releases with non-overlapping intervals may be active for one key. The service checks overlap under the exclusive lock, and an insert trigger repeats the check. A release whose rules name one `source_family` twice is refused at release time.
- **Conflict handling stays:** the evaluator still returns `source_authority_conflict` if more than one release or disposition applies, or if authoritative assertions disagree. It never picks a winner by order.

Every policy activation is an operator decision. No migration, seed or release command activates a policy.

## Commit transaction and lock order

1. Verify identity; require the current explicit execute_canonical_commit service ceiling as well as the existing fact_slot:commit grant (Reviewer and extraction-worker principals have neither implied authority nor this ceiling); obtain a scoped ticket from the trusted adapter and bind it to the data transaction. Resolve root owner as metadata only. Keep the existing non-disclosing authorization evaluation and grant/restriction locks.
2. Canonicalize request shape locally through F0011 before protected payload reads. An absent `basis` is structurally compatible but never authorizes acceptance after cutover. An inaccessible root/source is always a non-disclosing 404 before any business/referral reason.
3. Prepare the idempotency identity and canonical bytes before reservation. Reservation uses a database transaction advisory lock and unique constraint after the policy/context locks in step 4. Normalize the complete original request, slot and expected semantic basis into bounded canonical JSON bytes. Store and compare bytes plus the JCS/SHA-256 lookup digest. These attempt bytes include value/state/scope, time fields, evidence/decision refs, the idempotency key and semantic expectations; they exclude transport trace and server evaluation time. Referrals use the separate proposal fingerprint defined under [Referral identity](#referral-identity). Sort set-valued refs, preserve ordered data, and use the shipped exact decimal representation. Input schema size/length limits apply before canonicalization.
4. Resolve the complete input slot/resource set. First lock all authority/resource revisions; next the policy-selection and source-attestation/context rows; then reserve the attempt identity; finally lock all slot IDs in deterministic order. Do not acquire an earlier-order slot after locking a later one: changed dependency closure yields retryable 409. Preserve the temporal service's slot lock/exclusion backstop.
5. Extend AuthorizationExecution.mutate with optional `prepare_reads` (after primary allow, before mutation, same UoW), `emission_reads(result)` and a typed `refusal_sink` callback. `prepare_reads` loads/locks the prepared basis and returns the complete source/review/input closure. It does not call a nested facade. Existing callers keep defaults and their existing behavior.
6. If the reserved identity already holds an accepted result for the same bytes, go to the replay path in step 10. Otherwise check expected assertion revision, admitted kind/mood/evidence, ontology release, installed contract bundle digest, context, approved policy version and current source attestation. Review CORRECT/REJECT must retain ADR-0083 action/content/temporal binding. Source policy for a reviewed retraction uses the original attested source and exact decision; empty positive evidence never fabricates an explicit negative. A missing basis is a non-applying referral; a stale basis is a 409 `source_basis_stale` with no referral; malformed/ineligible domain data retains shipped 422 codes. Every code is classified under [Refusal taxonomy](#refusal-taxonomy).
7. Re-derive slot restrictions from the complete evidence/dependency closure and validate the accepting actor against the tightened envelope before writing. Preserve every existing restriction; new evidence adds conjunctive requirements. Never create a permissive grant. Remainder and attestation-source checks cover all returned versions, including predecessors' copied dates.
8. For a new admitted proposal, invoke CanonicalCommitService with a prepared, transaction-local acceptance proof. Introduce a required internal `acceptance_proof` argument at this seam; only the coordinator creates it, and the SQL adapter verifies its attempt/authorization linkage before any insert. No public route, worker or import calls the low-level service directly. Package-private typing is a misuse guard, not a replacement for primary authorization/RLS. Update all existing tests/callers to the coordinator or an explicitly unit-only fake proof.
9. Write temporal versions/remainders/change rows with the shipped algorithm; exact review link; canonical_commit ownership row; source-policy/attestation basis; optional derivation inputs; success attempt event/result; authorization/audit and versioned outbox event in one transaction. `emission_reads` verifies the final source closure; any newly inaccessible/changed basis rolls back the entire operation. Recheck expiry immediately before effect and response emission; revocation serialization retains ADR-0062 semantics.
10. Validate response through the F0011 response guard inside the mutation, then commit once through the facade. New accepted commits use 201; matching replay returns 200 and the exact original result identifiers after current disclosure checks. Replays write only current decision audit, never another success commit/outbox. A replay is a historical result read, not reacceptance under a new source policy.

Authority locks precede policy/context locks, then the attempt key and sorted slots in the implementation lock plan. Step 3's attempt reservation is taken only after the complete root authority lock set has been acquired; step 4 may expand metadata discovery, but must release/retry instead of taking an earlier-order authority lock. Keep this global order consistent in policy activation and revocation. An incomplete locked closure causes 409, never an optimistic acceptance.

## Non-applying outcomes and failure durability

Typed `CommitRefused` carries an allowlisted machine code, safe owner/attempt/slot references and referral eligibility; it carries no source text, SQL details or credentials. The facade rolls back business writes first, then invokes `refusal_sink` with the evaluated decisions. In a new scoped transaction it reacquires current authority and source access, writes failed audit plus attempt event and (if still entitled and eligible) one referral atomically. If current access has disappeared, return the generic denial and no evidence-bearing referral. A prior completed attempt is immutable; later reevaluations append attempt events. A key reused with different bytes appends a `KEY_MISMATCH` event to the existing attempt and returns 409 `idempotency_payload_mismatch`.

Referral identity, review item, and closure follow the three sections below; different proposal revisions remain attributable. The referral's review item registers trusted resource_access restrictions for every cited source. An accepting service without review_task:read gets no referral ID or review payload in its response. Resolve/read a referral through existing entitled review flows; F0022 owns display. To retry after an approved policy correction, the caller explicitly submits refreshed expected basis and a new idempotency key; no background job replays the old request. Temporal/business 422 and concurrency 409 keep their HTTP status/code, with safe attempt correlation where possible. Unauthenticated, malformed and denied/missing-resource requests never produce actionable referrals.

### Refusal taxonomy

Every refusal reached after authorized proposal resolution writes an attempt event with its code. Only the codes marked *Yes* create a referral. A code missing from this table is a build error: a unit test compares it with the shipped enums and the outcome schema.

| Codes | Status | Referral | Reason family |
|---|---|---|---|
| Authentication failures; `not_found`; malformed body rejected before resolution | 401 / 404 / 400 | No; no attempt event either, existing audit only | — |
| `invalid_request`, `invalid_range` raised after resolution (a body that fails request validation is the API's shipped 422) | 400 | No | — |
| `source_authority_required`, `source_authority_no_rule`, `source_attestation_required`, `source_withdrawn`, `source_authority_conflict`, `source_not_authoritative` | 202 | **Yes** | `SOURCE_AUTHORITY` |
| `start_unattested`, `attestation_mismatch`, `succession_start_unanchored`, `state_supersession_refused`, `eternal_conflict` | 422 | **Yes** | `TEMPORAL_ADJUDICATION` |
| `temporal_fields_required`, `granularity_invalid`, `time_zone_invalid`, `bound_not_truncated`, `end_state_invalid`, `start_basis_invalid`, `kind_shape_mismatch` | 422 | No: request shape | — |
| `change_reason_reserved`, `change_reason_not_available`, `change_reason_required`, `change_reason_decision_mismatch`, `correction_content_mismatch`, `review_decision_required`, `review_decision_invalid`, `retraction_state_invalid`, `retraction_range_mismatch`, `retraction_predecessor_not_present`, `retraction_legacy_slot` | 422 | No: the existing review path governs these | — |
| All `AnswerReason` codes, `ASSERTION_INELIGIBLE`, `derivation_closure_refused` | 422 | No: invalid content | — |
| `stale_version`, `concurrent_commit`, `temporal_conflict`, `source_basis_stale`, `idempotency_payload_mismatch` | 409 | No: caller refreshes and resubmits | — |
| `unavailable`, `contract_invariant_failed` | 503 / 500 | No | — |

The five temporal codes qualify because a person reading the evidence can settle them: they concern what a document says about a date, or which of two values is right. The 422 response keeps its shipped shape and does not carry the referral ID; an entitled caller gets it from `read_attempt`.

Source-authority codes are returned in this order: basis absent (`source_authority_required`); any supplied expectation differs (`source_basis_stale`); no context binding or no active release covering the interval (`source_authority_no_rule`); no current attestation (`source_attestation_required`); cited source withdrawn (`source_withdrawn`); contradiction (`source_authority_conflict`); no authoritative source (`source_not_authoritative`).

### Referral identity

The **proposal fingerprint** is the RFC 8785 canonical form of slot, value/state/scope, temporal block, change reason, review decision, sorted evidence refs, the server-resolved revision of each cited assertion and the four source timestamps. It excludes the idempotency key, trace, `expected_current_version_id` and all other `basis` members. Store the bytes and their SHA-256; compare the bytes.

One referral exists per `(tenant, KB, principal, slot, fingerprint, reason_family, generation)`, enforced by a unique constraint and a key lock. A repeat of the same refused proposal, under any idempotency key, links its attempt to the existing referral. If only the reason code changes within the family, append a `REASON_CHANGED` event. A changed value or assertion revision is a different fingerprint and gets its own referral.

### Referral review item

Each referral creates one `review_item` of the new additive type `COMMIT_REFERRAL`, status `open`.

- **Anchor:** the item's required assertion is the cited assertion that caused the refusal. If several did, or none in particular did, use the lowest assertion UUID. The anchor is a display entry point and carries no precedence.
- **Several assertions:** `commit_review_referral_assertion` lists every cited assertion and revision. The item's resource access depends on every source document, so a reviewer who cannot read one of them cannot read the item.
- **No cited assertion:** for a reviewed retraction, use the assertion of the named review decision. For a derived result, use the lowest assertion in the evidence closure of its input versions. Any other empty-evidence proposal is already refused as `ASSERTION_INELIGIBLE`, so an anchor always exists.

### Referral closure

`commit_referral_event` is append-only and is the authority on referral state.

| Trigger | Event | Referral | Review item |
|---|---|---|---|
| Referral created | `OPENED` | Open | `open` |
| Reviewer submits ACCEPT | `ANNOTATED` | Stays open. ACCEPT records an opinion and grants nothing (Q2) | `decided` |
| Reviewer submits CORRECT | `CLOSED_CORRECTED` | Closed. The corrected assertion is a new proposal | `decided` |
| Reviewer submits REJECT | `CLOSED_REJECTED` | Closed. The same fingerprint opens no further task | `decided` |
| Reviewer submits BLOCKED | `ANNOTATED` | Stays open | unchanged, as shipped |
| Reviewer decided on an old assertion version | `ITEM_REPLACED` | Stays open and links the new item | new item, as shipped |
| Coordinator accepts a proposal with the same fingerprint | `CLOSED_ACCEPTED` with commit ID, in the commit transaction | Closed | `stale` if not already `decided` |

A refusal after `CLOSED_ACCEPTED` opens a new generation, because circumstances changed after acceptance. Acceptance always needs a fresh evaluation against an active matching policy; no referral event or review decision substitutes for it. A REJECT on a `COMMIT_REFERRAL` item judges the proposal, not the evidence, so `resolve_review_decision` refuses it as a retraction basis with `review_decision_invalid`. A CORRECT keeps its shipped meaning. Review events are written in the same transaction as the decision.

### Obtaining the commit basis

`canonical-commit-basis/v1` allows null for `context_key` and `expected_source_policy`. Null means "I expect none", so a caller can state that no policy or binding exists.

- **In-process callers** use `read_basis`, which runs the same authorization as `submit`, takes no commit locks and writes only the read audit.
- **HTTP callers** submit with their expected values, or with nulls and an empty attestation list. If any differs from the server's current value, the response is 409 `source_basis_stale` with `current_basis` ([schema](../../../schemas/canonical-commit-basis-problem-v1.schema.json)). Resubmit it with a new idempotency key. If nothing exists on the server either, evaluation continues and returns `source_authority_no_rule`. This needs no new endpoint and creates no referral.
- **Disclosure:** `current_basis` holds identifiers and versions only, never rule content or source text. It is returned only after the caller passes every check that `submit` requires, including the `execute_canonical_commit` ceiling and READ on every cited source. All others get the existing 404.

| Field | Server source |
|---|---|
| `context_key` | latest `commit_context` binding for the slot |
| `assertions` | current revision of each assertion behind `evidence_refs` |
| `ontology_release_ref` | the KB's active ontology release selection |
| `contract_bundle_sha256` | installed F0011 bundle digest |
| `source_attestation_ids` | current attestations of the cited document versions for the context |
| `expected_source_policy` | the active release for the applicability key covering the interval |

### Durability

Failure in the post-rollback audit/referral transaction yields sanitized 503 and no claim that a referral was recorded. Failed-write audit is distinct from successful mutation audit.

**Uncertain commit.** After a 503, timeout or dropped connection, the caller may not know whether the commit landed. The caller settles it by deliberately resending the identical request with the same idempotency key under fresh authorization. No lookup endpoint exists or is needed; `read_attempt` stays an internal read for callers that already hold an attempt ID.

| State of the first request | Result of the resend |
|---|---|
| Committed | 200 with the original commit and version IDs after current disclosure checks; no second effect |
| Still running | Waits on the reservation lock, then follows one of the other rows |
| Never recorded | Evaluated as a first submission |
| Recorded without acceptance | Re-evaluated under current authority; the new outcome is appended to the attempt |
| Access since revoked | The existing non-disclosing 404 |

The coordinator resolves the attempt identity before it checks expected revisions or basis. Otherwise a commit that landed would make its own resend look stale. Nothing resends automatically: not the client library, a proxy, a job or a re-authentication flow. The caller uses a new key only after a definite answer that calls for a changed proposal, such as 409 `source_basis_stale`.

## Derivation and lifecycle hooks

`DerivationRecorder.record` validates exact version/slot pairs, same owner, rule/version and authorized decision record, bounded cycle-safe closure (maximum depth 8, 256 references; exceeding either refuses `derivation_closure_refused`). The result must already exist in the same UoW and satisfy the registered ResultRef resolver. FACT_VERSION is supported; future ASSESSMENT resolvers are explicitly unsupported until F0065 supplies its producer. No dependency is created for an absent producer. Record links atomically with the exact accepted result, never infer them from current slot values. A canonical derived result must also pass an applicable source-authority rule for its authorized decision/derivation basis; no inference bypass is created. Only a registered rule and version is accepted, and F0018 registers none (R55). An ACCEPT on a commit referral is not a decision record (R50). The basis of a derived result names the assertions behind its inputs as well as its own.

`LifecycleRecorder` consumes the shipped lifecycle-event/v1 validator above the domain layer. Read and commit effects of each event are fixed in the table below. SOURCE_WITHDRAWN appends eligibility metadata, preserving content and canonical history. ACCESS_REVOKED updates/revokes the specified current grant through the existing authority lock/revision mechanism and records the event; it does not revoke other principals. AUTHORIZED_DELETION records identity-only tombstones and immediately denies affected source/dependency reads; stage records only RESTRICTION_APPLIED, never PURGED. Full physical purge/restore remains F0026. CANONICAL_RETRACTED is generated only from the shipped reviewed canonical-retraction path, with its exact version/change/decision refs. Lifecycle events, restrictions, audit, owning semantic mutation registry row and outbox are atomic. Only grant state/revision and delivery/lease state are mutable; lifecycle intent, tombstones and historical facts remain immutable.

| Event | Reads of existing facts and evidence | New commits |
|---|---|---|
| `SOURCE_WITHDRAWN` | **Unchanged** until a reviewed retraction, as accepted ADR-0083 D7 requires. Replaying an earlier accepted commit also still works | A proposal citing the withdrawn document version is referred with `source_withdrawn`. A reviewed retraction of a fact that rests on it is allowed |
| `ACCESS_REVOKED` | Denied for the named principal's grant only | Denied for that principal |
| `AUTHORIZED_DELETION` | Denied for every principal, for the target and any result that depends on it | Refused as non-disclosing 404 |
| `CANONICAL_RETRACTED` | Original at earlier recorded time; retracted state afterwards | Unchanged shipped rules |

Withdrawal is therefore never an input to read hydration or to the access evaluator; only the coordinator's source evaluation reads it. The vocabulary has no event that undoes a withdrawal: a corrected source arrives as a new document version with its own attestation. Tombstone `target_kind` is the closed list `DOCUMENT_VERSION`, `CONTENT_ARTIFACT`, `ASSERTION`, `FACT_VERSION`.

## Outbox delivery

`OutboxDeliveryService.run_once(consumer, generation, scope, limit=100)` selects pending deliveries with SKIP LOCKED and a fenced lease. Each immutable event has a unique `(event_id, consumer_id, consumer_version, generation)` delivery identity and an AGE source-commit UUID reserved at production. The built-in `canonical-identifiers/v1` receiver writes `projection_receipt` containing event/commit/generation/digest only. The caller obtains each `scope` from the dispatch function described in [database-boundaries.md](database-boundaries.md#worker-identity-and-cross-tenant-dispatch). In one scoped transaction, insert receipt with unique key, append delivery attempt, then acknowledge; failure rolls back both. A crash after effect but before local acknowledgement is replay-safe through the unique receipt. Cross-transaction external receivers must implement a durable inbox with the same key; none is enabled by F0018. Existing processed_at remains only the legacy consumer diagnostic; it cannot suppress a new consumer's pending event. Payload mismatches for the same receipt identity are refused, not overwritten. No canonical write occurs in a receiver. Rebuild creates a new explicit generation and replays immutable events; read-your-write always uses canonical reads. Metrics report oldest pending age/attempts/failures; no unapproved production lag budget is claimed.

## HTTP and operator boundaries

The proposed API changes are in [commit-api-design.yaml](commit-api-design.yaml) and the new request contract is [canonical-commit-request-v2](../../../schemas/canonical-commit-request-v2.schema.json); the installed contracts stay unchanged until the feature action. Only the existing `POST /facts/{factSlotId}/commits` changes; no new public endpoint. Requests add optional `basis`. Responses: 201 accepted (existing response), 200 entitled matching replay (same response), 202 authorized source-policy referral (`canonical-commit-outcome/v1`), existing 400/401/404/409/422 ProblemDetails (409 adds `source_basis_stale` and `idempotency_payload_mismatch`; 422 adds `derivation_closure_refused`), 503 durable-audit/storage unavailable. Denied resources remain 404; 403 is not a new disclosure path. Existing GET fact responses and review submission shapes stay compatible. Native legacy records keep IDs/read shape; legacy write bodies without an attested current basis get a non-applying referral after cutover. No silent legacy bypass or backfill.

Trusted operator CLI at proposed `brain_commits.operator_cli` has the seven subcommands listed below, each requiring a local schema-validated request file, an operator OIDC token file, trace and idempotency key. It verifies the token and resolves the principal through the issuer adapter, as the shipped ontology release CLI does. JSON output contains record IDs/status only; errors use stable sanitized codes. Actor, approval attribution and owner are server-derived from VerifiedOperatorContext; file-supplied audit fields cannot impersonate the operator. Synthetic persisted-record schemas include those server-owned fields for interchange/conformance; command inputs omit them and the serializer rejects supplied attribution. Exact request envelope is `{operation, idempotency_key, payload}` (operator-command/v1; receipt uses its `$defs/receipt`) with operator-owned audit members removed from payload according to contract-inventory.yaml. No administration UI, automatic policy activation or new end-user grant.

### Request contract version

F0011 does not allow a released identity to accept different payloads: "changed acceptance needs a new identity and explicit version selector". The changed request is therefore a new contract.

| | Version 1 | Version 2 |
|---|---|---|
| Identity | `canonical-commit-request.schema.json` | `canonical-commit-request-v2.schema.json` |
| Status | Published; bytes, `$id` and digest never change | New in F0018 |
| `basis` | Refused as an unknown property | Optional |
| `evidence_refs` | At least one | May be empty; the service still enforces evidence by reason |

- **Selector:** the operation selects the version. `commitFact` in brain-api 0.9.0 validates against version 2 only. There is no marker in the body, no inspection of the payload to choose a version and no fallback to version 1. Version 1 is reachable only through an explicit `ContractRef`, for conformance tests.
- **Existing callers:** version 2 accepts every valid version 1 body, so no caller changes its request format. Behavior does change at cutover: a body without `basis` is authorized and then referred to review instead of being accepted.
- **Keys used before cutover:** no attempt record exists for them and none is backfilled. A resend after cutover is evaluated as a new proposal, so operators settle uncertain commits before cutover.
- **Bundle digest:** installing version 2 changes `contract_bundle_sha256`. A basis built against the old digest gets 409 `source_basis_stale` with the current value.
- **Later changes:** a request that is not a superset of version 2 needs another identity and a selector visible to the caller.

The exact files to change are in [contract-inventory.yaml](contract-inventory.yaml) under `request_v2_migration`.

## Operator commands and capabilities

Every command needs exactly one capability on its exact tenant/KB. A capability may be narrowed further to one target ID. For `record-lifecycle` with `AUTHORIZED_DELETION` the target is what the command deletes: a narrowed capability covers a command with exactly one tombstone for that ID, and any other deletion needs a capability for the whole knowledge base. The caller-chosen `deletion_record_id` never matches a target.

| Command | Required capability | Record written | Event type |
|---|---|---|---|
| `release-policy` | `release_source_policy` | `source_authority_release` | `SOURCE_POLICY_RELEASED` |
| `activate-policy` | `activate_source_policy` | `source_authority_selection` | `SOURCE_POLICY_ACTIVATED` |
| `deactivate-policy` | `activate_source_policy` | `source_authority_selection` | `SOURCE_POLICY_DEACTIVATED` |
| `attest-source` | `attest_source` | `source_attestation` | `SOURCE_ATTESTED` |
| `revoke-attestation` | `revoke_attestation` | `source_attestation_event` | `SOURCE_ATTESTATION_REVOKED` |
| `bind-context` | `bind_commit_context` | `commit_context` | `COMMIT_CONTEXT_BOUND` |
| `record-lifecycle`, `SOURCE_WITHDRAWN` | `withdraw_source` | `lifecycle_record` | `LIFECYCLE_RECORDED` |
| `record-lifecycle`, `ACCESS_REVOKED` | `revoke_access` | `lifecycle_record` | `LIFECYCLE_RECORDED` |
| `record-lifecycle`, `AUTHORIZED_DELETION` | `record_deletion` | `lifecycle_record`, `source_tombstone` | `LIFECYCLE_RECORDED` |

`record-lifecycle` refuses `CANONICAL_RETRACTED`, which only the reviewed commit path produces. `execute_canonical_commit` is a commit ceiling, not an operator command. A replacing activation writes two selection rows and one `SOURCE_POLICY_ACTIVATED` event that references both.

**Command order:** verify the token; check and lock the capability; reserve the command key; write the record, audit, outbox event and receipt data in one transaction. A denied command writes only the failed authorization decision and never reserves a key.

**Command idempotency:** `operator_command` is unique on `(tenant, KB, actor, operation, idempotency_key)` and stores the canonical payload bytes and digest with the resulting `record_id` and `event_id`. The same key and bytes return the original receipt as `REPLAYED` after a fresh capability check. The same key with different bytes is refused with `idempotency_payload_mismatch` and changes nothing.

## Capability provisioning

`scripts/ops/provision_capability.py` has `grant`, `revoke` and `list`. It follows the shipped `scripts/dev/provision_delegation.py` pattern: OS access plus a dedicated credential is the trusted control, and there is no web endpoint, implied role or automatic renewal.

- **Credential:** `BRAIN_PROVISIONER_DATABASE_URL` for the login role `brain_provisioner`. That role can only execute the three capability functions and the two that bind a worker or ontology principal to its issuer login; it has no table privileges. The credential is never present in API, worker or operator CLI configuration.
- **Grant inputs:** principal, tenant, KB, action, optional target ID, expiry, provisioning operator and approval reference. Expiry is mandatory, must be in the future and may be at most 90 days away. The function refuses a second active grant for the same principal, scope, action and target, so revoking one grant leaves nothing behind. It also refuses an unknown or inactive principal, a KB outside the tenant, an unknown action, and `execute_canonical_commit` for a principal provisioned for extraction.
- **Audit:** each change bumps the capability revision and appends an `operator_capability_event` in the same transaction. The provisioning operator is recorded as asserted by the credential holder, not as a verified identity. Beside that claim the event stores what the database knows: login role, client address and its own time.
- **Revocation:** takes effect at the next capability check. Commits and commands lock the capability row until they finish, so none can succeed after the revocation commits.
- **First use:** after 0022, DevOps grants `execute_canonical_commit` to the designated commit service principal and the operator actions to the named operator, each with Security's approval reference. Until then every commit is denied, which is the intended default.
- **Owners:** Backend builds the functions and tool, DevOps runs it, Security approves each grant.
