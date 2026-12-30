# ADR-0086: Authorized canonical orchestration and runtime isolation

## Status

- [ ] Proposed
- [x] Accepted (2026-12-29)
- [ ] Superseded
- [ ] Rejected

**Date:** 2026-12-27
**Owner:** Architect; Security Reviewer co-reviews the runtime boundary during feature delivery.
**Planning run:** 2026-12-27-ac7e0cbd. Phase A approved with `approve-phase-a`; Phase B design approved with `approve-phase-b` on 2026-12-27. The runtime proofs and independent reviews passed in feature run `2026-12-28-90eafada` (2026-12-29). The operator accepted the ADR on 2026-12-29. Acceptance does not apply 0021 or 0022 to a shared database.

**Amendment:** plan run 2026-12-28-1668e166 adds decisions 9–12 after plan-review 2026-12-28-6df3cc9a; Phase B design re-approved by operator `approve-phase-b` on 2026-12-28. The ADR itself remains Proposed.

**Security amendment, feature run 2026-12-28-90eafada:** decisions 6 and 7 changed after the independent design review (SD-01). They postdate the operator approval above.

## Context

F0018 completes ADR-0038/0042/0043 commit obligations without replacing accepted ADR-0041/0062/0077/0078/0083. The shipped temporal service does not durably bind proposal idempotency to its payload. Its current projector only updates one processed_at watermark. The API and workers also retain administrative connection defaults. These are implementation gaps to address in the later feature action, not runtime work performed by this plan.

## Decision

1. Add `brain-commits` as the application coordinator; keep temporal placement in `brain_temporal.CanonicalCommitService`. Every public/in-process acceptance enters the coordinator and the existing AuthorizationExecution mutation facade. Temporal code never commits the unit of work.
2. Apply the exact approved source-authority release and separately attributed operator source/document-version attestation. Match tenant/KB, domain, predicate, context and full proposed business interval. Unknown or conflicting authority produces an authorized referral; ordinary review has no override. Source-family attestation is a human assertion of authenticity, not automated authenticity scoring.
3. Bind `(tenant, KB, accepting principal, slot, idempotency_key)` to canonical normalized proposal bytes and their SHA-256/JCS lookup digest. Compare bytes as well as digest. Preserve accepted result IDs; each replay performs current disclosure checks. Store reached failure reason and eligible referral in the facade's post-rollback audit transaction, never in a failed canonical transaction.
4. Separate immutable outbox producer events from consumer-specific delivery rows and idempotent receiver receipts. F0018 delivers a local identifier-receipt consumer; AGE/vector business projections remain later. A receipt and delivery acknowledgement share the receiver transaction; any later external receiver must honor the same event/generation key before its adapter is enabled.
5. Persist exact derivation input-version links and four-event lifecycle records/content-free tombstones. No speculative assessment, scheduled learning, physical purge or backup-restore completion is claimed.
6. Separate data roles (`brain_app`, `brain_worker`, `brain_operator`, `brain_ontology`), one issuer login per data role, offline provisioning (`brain_provisioner`) and schema owner/migrator. None of the runtime/issuer/operator roles is superuser, BYPASSRLS or table owner. NOLOGIN guard owners expose only fixed, parameterized functions with a fixed search_path and revoked PUBLIC execution. No application identity can SET ROLE to an owner. brain_worker cannot write canonical tables, and extraction principals have no operator-provisioned execute_canonical_commit ceiling. The designated accepting principal needs that explicit ceiling in addition to its existing scoped commit grant; no new end-user role is created.
7. RLS uses an opaque, short-lived, single-use scope ticket issued only by the trusted authority adapter after credential verification/current-scope resolution. `bind_scope(ticket)` consumes it on the intended backend/transaction/role and holds the authority revision lock until commit. Policies call a protected transaction-context function, not client-settable GUCs. App/worker cannot mint tickets or write context rows. Connection-pool reuse has no valid context after transaction end. The database cannot check an identity token, so an issuer login can act as every principal it is allowed to name. The **API** issuer may name any principal and stays fully trusted. The worker and ontology issuers may name only principals bound to them offline, and the operator issuer obtains a scope only for a principal with a current operator capability in that KB. The data role follows from the issuer login and is never an argument.
8. Existing global identity/session/throttle/audit/control tables are function-only bootstrap surfaces, never unrestricted runtime tables. Tenant-owned data uses ENABLE + FORCE RLS with both USING and WITH CHECK; parent-owned tables use exact owner joins. The exhaustive inventory and cutover are in F0018/database-boundaries.md.

9. Releasing and activating a source policy are separate operator decisions with separate capabilities. Activation is an append-only event under an exclusive lock on the applicability key; replacement and rollback name the version they replace.
10. Operator capabilities are granted only by an offline tool using the narrow `brain_provisioner` role. Every operator command maps to exactly one capability and has durable payload-bound idempotency.
11. A closed table classifies every refusal code as referral or not. A referral creates one `COMMIT_REFERRAL` review item, is identified by proposal content rather than idempotency key, and closes through append-only events. No review decision on it grants source authority. Source withdrawal blocks new acceptance but never changes reads (ADR-0083 D7).
12. Workers prove identity with a verified service credential. Cross-tenant work is found by a guard function that returns only the next KB for that principal, in fair rotation; all row access then happens inside that KB's ticket. The document worker under `neuron/` is part of the cutover.

```text
verified identity -> narrow authority adapter -> scoped transaction ticket
                                                   |
proposal -> authorization facade -> commit coordinator -> temporal algorithm
                                  | policy/attestation | exact dependencies
                                  + versions + audit + attempt/result + outbox
                                                       |
                                        consumer receipt + acknowledgement
```

## Alternatives and consequences

- Replacing temporal placement would discard proven close-only/remainder/retraction behavior; extend around it.
- A raw SET LOCAL tenant identifier cannot authenticate transaction scope; use the protected ticket/context bridge.
- One global outbox watermark cannot represent independent consumers; preserve legacy processed_at as a compatibility diagnostic only.
- Auto-promoting reviews or silently trusting declared document kind contradicts the operator's Q1/Q2 decisions.
- Letting the worker keep one cross-tenant connection for claiming would preserve an RLS bypass in the process that handles untrusted documents; dispatch-then-ticket costs one extra short transaction per claim.
- The authority-adapter connection is a distinct narrowly privileged credential in the existing process, not a new service. Its secrets are supplied only at runtime and never printed or committed. The startup check refuses accidental owner/issuer credentials on ordinary data pools.
- Source-policy publication and trusted operator administration use explicit provisioned operator capabilities; no new browser route, business role or Casbin end-user grant is introduced.

## Acceptance proofs

Met on 2026-12-29 in feature run `2026-12-28-90eafada`. The condition was: remain Proposed until all F0018 ACs, actual-role PostgreSQL proofs, rollback/replay/race and delivery crash proofs, F0011 conformance and independent signoffs pass and the operator separately accepts this ADR. ADR-0038 still needs F0024's integrated requested-versus-issued proof; ADR-0042/0043 retain F0026 isolation/delete/restore gates. Planning approval does not accept any of these ADRs.

## References

[Assembly plan](../../features/archive/F0018-canonical-commit-service-and-action-authorization/feature-assembly-plan.md), [database boundaries](../../features/archive/F0018-canonical-commit-service-and-action-authorization/database-boundaries.md), [commit design](../../features/archive/F0018-canonical-commit-service-and-action-authorization/commit-design.md).
