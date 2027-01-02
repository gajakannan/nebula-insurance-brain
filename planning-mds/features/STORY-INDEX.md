# User Story Index

Auto-generated index of all user stories across feature folders.

**Total Stories:** 120

---

## F0001 — Repository and engineering foundation

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0001-S0001](./archive/F0001-repository-and-engineering-foundation/F0001-S0001-runtime-roots-and-toolchain-skeleton.md) | Runtime roots and toolchain skeleton | Critical | Infrastructure | Dana the Platform Engineer |
| [F0001-S0002](./archive/F0001-repository-and-engineering-foundation/F0001-S0002-local-runtime-containers-and-dependency-matrix.md) | Local runtime containers and dependency matrix | Critical | Infrastructure | Dana the Platform Engineer |
| [F0001-S0003](./archive/F0001-repository-and-engineering-foundation/F0001-S0003-proof-parse-once-reinterpret-evidence.md) | Proof: parse once, reinterpret twice, evidence resolves | High | Infrastructure | Mateo the Document Intelligence Engineer |
| [F0001-S0004](./archive/F0001-repository-and-engineering-foundation/F0001-S0004-proof-native-review-round-trip.md) | Proof: native review round trip with lineage | High | Infrastructure | Rosa the Business Reviewer |
| [F0001-S0005](./archive/F0001-repository-and-engineering-foundation/F0001-S0005-proof-bitemporal-commit.md) | Proof: bitemporal commit under retroactive and concurrent change | High | Infrastructure | Ingrid the Persistence Engineer |
| [F0001-S0006](./archive/F0001-repository-and-engineering-foundation/F0001-S0006-proof-access-boundaries-extension-build-and-restore.md) | Proof: access boundaries, extension build, and restore | High | Infrastructure | Dana the Platform Engineer |
| [F0001-S0007](./archive/F0001-repository-and-engineering-foundation/F0001-S0007-record-proof-outcomes-and-settle-contracts.md) | Record proof outcomes and settle the pre-build contracts | High | Infrastructure | Dana the Platform Engineer |

---

## F0002 — Tenancy-aware domain kernel + verified stable principal and scope contracts

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0002-S0001](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0001-structural-tenancy-and-entity-identity.md) | Preserve structural tenancy and tenant-scoped entity identity | Critical | MVP | Ingrid the Persistence Engineer |
| [F0002-S0002](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0002-verified-stable-principal-resolution.md) | Resolve verified credentials to stable typed principals | Critical | MVP | Dana the Platform Engineer |
| [F0002-S0003](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0003-current-membership-and-request-scope.md) | Resolve current memberships and intersect requested scope | Critical | MVP | Dana the Platform Engineer |
| [F0002-S0004](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0004-conjunctive-resource-authorization.md) | Enforce parent, classification and source restrictions together | Critical | MVP | Rosa the Business Reviewer |
| [F0002-S0005](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0005-bounded-delegation-and-service-authority.md) | Bound delegated and autonomous service authority | Critical | MVP | Dana the Platform Engineer |
| [F0002-S0006](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0006-audit-and-consumer-contract-proof.md) | Prove audited kernel behavior through existing consumers | Critical | MVP | Dana the Platform Engineer |

---

## F0003 — PostgreSQL persistence

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0003-S0001](./archive/F0003-postgresql-persistence/F0003-S0001-persistence-inventory-and-ownership.md) | Inventory core persistence ownership and phase boundaries | Critical | v0.1A | persistence engineer |
| [F0003-S0002](./archive/F0003-postgresql-persistence/F0003-S0002-persisted-ownership-and-reference-integrity.md) | Enforce persisted ownership and reference integrity | Critical | v0.1A | persistence engineer |
| [F0003-S0003](./archive/F0003-postgresql-persistence/F0003-S0003-temporal-and-transaction-integrity.md) | Preserve temporal and transactional integrity | Critical | v0.1A | persistence engineer |
| [F0003-S0004](./archive/F0003-postgresql-persistence/F0003-S0004-safe-schema-evolution.md) | Evolve the schema without losing accepted state | High | v0.1A | persistence engineer |

---

## F0004 — Content artifact model

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0004-S0001](./archive/F0004-content-artifact-model/F0004-S0001-publish-and-reuse-content-bundle.md) | Publish and reuse an immutable content bundle | Critical | MVP — v0.1A | document intelligence engineer |
| [F0004-S0002](./archive/F0004-content-artifact-model/F0004-S0002-content-structure-and-text-origin.md) | Preserve content structure and text origin | Critical | MVP — v0.1A | document intelligence engineer |
| [F0004-S0003](./archive/F0004-content-artifact-model/F0004-S0003-document-date-provenance.md) | Preserve document-date provenance | Critical | MVP — v0.1A | persistence engineer |
| [F0004-S0004](./archive/F0004-content-artifact-model/F0004-S0004-authorized-consumers-and-compatibility.md) | Protect artifact consumers and compatibility | Critical | MVP — v0.1A | persistence engineer |

---

## F0005 — One-time document ingestion

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0005-S0001](./archive/F0005-one-time-docling-ingestion/F0005-S0001-pin-and-process-source-documents.md) | Pin and process source documents | High | MVP — v0.1A | document intelligence engineer |
| [F0005-S0002](./archive/F0005-one-time-docling-ingestion/F0005-S0002-persist-artifacts-and-recover-jobs.md) | Persist artifacts and recover jobs | High | MVP — v0.1A | platform engineer |
| [F0005-S0003](./archive/F0005-one-time-docling-ingestion/F0005-S0003-reinterpret-saved-json-and-map-evidence.md) | Reinterpret saved JSON and map evidence | High | MVP — v0.1A | document intelligence engineer |
| [F0005-S0004](./archive/F0005-one-time-docling-ingestion/F0005-S0004-evaluate-and-activate-proven-pipeline.md) | Evaluate and activate the proven pipeline | High | MVP — v0.1A | platform owner |
| [F0005-S0005](./archive/F0005-one-time-docling-ingestion/F0005-S0005-qualify-text-origin-and-enable-v2-publication.md) | Qualify text origin and enable v2 publication | High | MVP — v0.1A | document intelligence engineer |

---

## F0006 — Assertion plane + origin + interpretation basis

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0006-S0001](./archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0001-preserve-typed-source-claims.md) | Preserve typed source claims | Critical | MVP | Ingrid the Persistence Engineer |
| [F0006-S0002](./archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0002-retain-open-statements-and-version-contracts.md) | Retain open statements and version contracts | High | MVP | Mateo the Document Intelligence Engineer |
| [F0006-S0003](./archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0003-check-structural-admission-and-evidence.md) | Check structural admission and evidence | Critical | MVP | Mateo the Document Intelligence Engineer |
| [F0006-S0004](./archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0004-guard-mood-and-described-evidence.md) | Guard mood and described evidence | Critical | MVP | Rosa the Business Reviewer |
| [F0006-S0005](./archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0005-preserve-existing-consumer-boundaries.md) | Preserve existing consumer boundaries | Critical | MVP | Ingrid the Persistence Engineer |

---

## F0007 — FactSlot model

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0007-S0001](./archive/F0007-factslot-model/F0007-S0001-resolve-stable-factslot-identity.md) | Resolve stable FactSlot identity | Critical | MVP | Ingrid the Persistence Engineer |
| [F0007-S0002](./archive/F0007-factslot-model/F0007-S0002-distinguish-single-multi-and-relationship-slots.md) | Distinguish single, multi-valued and relationship slots | Critical | MVP | Ingrid the Persistence Engineer |
| [F0007-S0003](./archive/F0007-factslot-model/F0007-S0003-carry-information-state-separately-from-value.md) | Carry information state separately from value | Critical | MVP | Rosa the Business Reviewer |
| [F0007-S0004](./archive/F0007-factslot-model/F0007-S0004-type-money-and-identifiers.md) | Type money and identifiers | Critical | MVP | Priya the GL Underwriter |
| [F0007-S0005](./archive/F0007-factslot-model/F0007-S0005-define-name-factslots.md) | Define name FactSlots | High | MVP | Rosa the Business Reviewer |
| [F0007-S0006](./archive/F0007-factslot-model/F0007-S0006-preserve-pilot-slots-and-ownership.md) | Preserve pilot slots and ownership | Critical | MVP | Ingrid the Persistence Engineer |

---

## F0008 — Bitemporal canonical facts

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0008-S0001](./archive/F0008-bitemporal-canonical-facts/F0008-S0001-record-valid-time-precision-and-zone.md) | Record valid-time precision and zone | Critical | MVP | Priya the GL Underwriter |
| [F0008-S0002](./archive/F0008-bitemporal-canonical-facts/F0008-S0002-distinguish-open-bounded-and-unknown-ends.md) | Distinguish open, bounded and unknown ends | Critical | MVP | Rosa the Business Reviewer |
| [F0008-S0003](./archive/F0008-bitemporal-canonical-facts/F0008-S0003-split-intervals-and-close-recorded-time.md) | Split intervals and close recorded time | Critical | MVP | Ingrid the Persistence Engineer |
| [F0008-S0004](./archive/F0008-bitemporal-canonical-facts/F0008-S0004-enforce-temporal-integrity-under-concurrency.md) | Enforce temporal integrity under concurrency | Critical | MVP | Ingrid the Persistence Engineer |
| [F0008-S0005](./archive/F0008-bitemporal-canonical-facts/F0008-S0005-guard-succession-by-start-basis-and-state.md) | Guard succession by start basis and state | Critical | MVP | Priya the GL Underwriter |
| [F0008-S0006](./archive/F0008-bitemporal-canonical-facts/F0008-S0006-resolve-facts-at-a-valid-and-recorded-coordinate.md) | Resolve facts at a valid and recorded coordinate | Critical | MVP | Priya the GL Underwriter |
| [F0008-S0007](./archive/F0008-bitemporal-canonical-facts/F0008-S0007-preserve-pilot-versions-through-migration.md) | Preserve pilot versions through migration | High | MVP | Ingrid the Persistence Engineer |

---

## F0009 — Provenance + human-correction lineage

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0009-S0001](./archive/F0009-provenance-and-human-correction-lineage/F0009-S0001-reconstruct-source-provenance.md) | Reconstruct source provenance | Critical | MVP — v0.1A | persistence engineer (Ingrid) |
| [F0009-S0002](./archive/F0009-provenance-and-human-correction-lineage/F0009-S0002-append-auditable-human-corrections.md) | Append auditable human corrections | Critical | MVP — v0.1A | business reviewer (Rosa) |
| [F0009-S0003](./archive/F0009-provenance-and-human-correction-lineage/F0009-S0003-trace-temporal-version-lineage.md) | Trace temporal version lineage | Critical | MVP — v0.1A | persistence engineer (Ingrid) |
| [F0009-S0004](./archive/F0009-provenance-and-human-correction-lineage/F0009-S0004-enforce-current-authority-across-lineage.md) | Enforce current authority across lineage | Critical | MVP — v0.1A | business reviewer (Rosa) |
| [F0009-S0005](./archive/F0009-provenance-and-human-correction-lineage/F0009-S0005-reserve-learning-candidate-reference.md) | Reserve a learning-candidate reference | Critical | MVP — v0.1A | business reviewer (Rosa) |
| [F0009-S0006](./archive/F0009-provenance-and-human-correction-lineage/F0009-S0006-prove-compatible-lineage-delivery.md) | Prove compatible lineage delivery | Critical | MVP — v0.1A | persistence engineer (Ingrid) |

---

## F0010 — Change/retraction semantics

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0010-S0001](./archive/F0010-change-and-retraction-semantics/F0010-S0001-define-governed-change-reasons.md) | Define governed change reasons | Critical | MVP — v0.1A | persistence engineer (Ingrid) |
| [F0010-S0002](./archive/F0010-change-and-retraction-semantics/F0010-S0002-separate-endorsement-supersession-from-correction.md) | Separate endorsement supersession from erroneous-extraction correction | Critical | MVP — v0.1A | GL underwriter (Priya) |
| [F0010-S0003](./archive/F0010-change-and-retraction-semantics/F0010-S0003-retract-wrongly-extracted-values.md) | Retract wrongly extracted values without rewriting history | Critical | MVP — v0.1A | business reviewer (Rosa) |
| [F0010-S0004](./archive/F0010-change-and-retraction-semantics/F0010-S0004-keep-lifecycle-events-distinct.md) | Keep source withdrawal, retraction, revocation and deletion distinct | Critical | MVP — v0.1A | security administrator (Noor) |
| [F0010-S0005](./archive/F0010-change-and-retraction-semantics/F0010-S0005-read-change-history-under-current-authority.md) | Read change history under current authority | Critical | MVP — v0.1A | persistence engineer (Ingrid) |
| [F0010-S0006](./archive/F0010-change-and-retraction-semantics/F0010-S0006-prove-compatible-change-semantics-delivery.md) | Prove compatible change-semantics delivery | Critical | MVP — v0.1A | persistence engineer (Ingrid) |

---

## F0011 — JSON Schema contract system

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0011-S0001](./archive/F0011-json-schema-contract-system/F0011-S0001-resolve-versioned-offline-contracts.md) | Resolve versioned offline contracts | High | MVP | Dana the Platform Engineer |
| [F0011-S0002](./archive/F0011-json-schema-contract-system/F0011-S0002-validate-information-state-and-scoped-absence.md) | Validate information state and scoped absence | High | MVP | Ingrid the Persistence Engineer |
| [F0011-S0003](./archive/F0011-json-schema-contract-system/F0011-S0003-validate-qualified-money-and-scoped-identifiers.md) | Validate qualified money and scoped identifiers | High | MVP | Ingrid the Persistence Engineer |
| [F0011-S0004](./archive/F0011-json-schema-contract-system/F0011-S0004-prove-cross-language-contract-conformance.md) | Prove cross-language contract conformance | High | MVP | Dana the Platform Engineer |
| [F0011-S0005](./archive/F0011-json-schema-contract-system/F0011-S0005-preserve-existing-consumer-contracts.md) | Preserve existing consumer contracts | High | MVP | Ingrid the Persistence Engineer |
| [F0011-S0006](./archive/F0011-json-schema-contract-system/F0011-S0006-verify-reproducible-contract-delivery.md) | Verify reproducible contract delivery | High | MVP | Dana the Platform Engineer |

---

## F0012 — Foundation ontology

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0012-S0001](./archive/F0012-foundation-ontology/F0012-S0001-validate-foundation-module-authoring.md) | Validate foundation module authoring | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0012-S0002](./archive/F0012-foundation-ontology/F0012-S0002-assign-stable-term-identities.md) | Assign stable term identities | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0012-S0003](./archive/F0012-foundation-ontology/F0012-S0003-model-parties-accounts-and-scoped-roles.md) | Model parties, accounts and scoped roles | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0012-S0004](./archive/F0012-foundation-ontology/F0012-S0004-compile-and-install-immutable-releases.md) | Compile and install immutable releases | Critical | MVP — v0.1A | persistence engineer (Ingrid) |
| [F0012-S0005](./archive/F0012-foundation-ontology/F0012-S0005-register-predicates-and-activate-temporal-kinds.md) | Register predicates and activate temporal kinds | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0012-S0006](./archive/F0012-foundation-ontology/F0012-S0006-gate-activation-with-impact-report.md) | Gate activation with an impact report | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0012-S0007](./archive/F0012-foundation-ontology/F0012-S0007-prove-reproducible-release-delivery.md) | Prove reproducible release delivery | High | MVP — v0.1A | persistence engineer (Ingrid) |

---

## F0013 — Insurance Core GL ontology

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0013-S0001](./archive/F0013-insurance-core-gl-ontology/F0013-S0001-author-insurance-core-vocabulary.md) | Author the insurance-core vocabulary | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0013-S0002](./archive/F0013-insurance-core-gl-ontology/F0013-S0002-model-policies-terms-and-product-composition.md) | Model policies, terms and product composition | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0013-S0003](./archive/F0013-insurance-core-gl-ontology/F0013-S0003-author-gl-coverage-forms-triggers-and-bases.md) | Author GL coverage, forms, triggers and limit bases | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0013-S0004](./archive/F0013-insurance-core-gl-ontology/F0013-S0004-register-qualified-gl-money-predicates.md) | Register qualified GL money predicates | Critical | MVP — v0.1A | persistence engineer (Ingrid) |
| [F0013-S0005](./archive/F0013-insurance-core-gl-ontology/F0013-S0005-declare-gl-completeness-and-expected-forms.md) | Declare GL completeness and expected forms | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0013-S0006](./archive/F0013-insurance-core-gl-ontology/F0013-S0006-compile-install-and-activate-gl-release.md) | Compile, install and activate the GL release | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0013-S0007](./archive/F0013-insurance-core-gl-ontology/F0013-S0007-prove-gl-cases-and-reproducible-delivery.md) | Prove GL cases and reproducible delivery | High | MVP — v0.1A | persistence engineer (Ingrid) |

---

## F0014 — Document Profile model

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0014-S0001](./archive/F0014-document-profile-model/F0014-S0001-author-and-validate-document-profiles.md) | Author and validate document profiles | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0014-S0002](./archive/F0014-document-profile-model/F0014-S0002-author-vocabulary-only-loss-run-modules.md) | Author vocabulary-only loss-run modules | High | MVP — v0.1A | domain steward (Sameer) |
| [F0014-S0003](./archive/F0014-document-profile-model/F0014-S0003-release-profiles-with-an-exact-ontology-release.md) | Release profiles with an exact ontology release | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0014-S0004](./archive/F0014-document-profile-model/F0014-S0004-declare-document-classification-at-intake.md) | Declare document classification at intake | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0014-S0005](./archive/F0014-document-profile-model/F0014-S0005-select-one-released-profile-before-extraction.md) | Select one released profile before extraction | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0014-S0006](./archive/F0014-document-profile-model/F0014-S0006-record-expected-versus-received-package-components.md) | Record expected versus received package components | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0014-S0007](./archive/F0014-document-profile-model/F0014-S0007-read-profile-selection-and-package-completeness.md) | Read profile selection and package completeness | High | MVP — v0.1A | business reviewer (Rosa) |
| [F0014-S0008](./archive/F0014-document-profile-model/F0014-S0008-prove-profile-cases-and-reproducible-delivery.md) | Prove profile cases and reproducible delivery | High | MVP — v0.1A | persistence engineer (Ingrid) |

---

## F0015 — Extraction Profile compiler

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0015-S0001](./F0015-extraction-profile-compiler/F0015-S0001-author-and-validate-extraction-profiles.md) | Author and validate extraction profiles | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0015-S0002](./F0015-extraction-profile-compiler/F0015-S0002-compile-profiles-into-reproducible-artifacts.md) | Compile profiles into reproducible artifacts | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0015-S0003](./F0015-extraction-profile-compiler/F0015-S0003-release-gl-extraction-profiles.md) | Release the GL extraction profiles | Critical | MVP — v0.1A | domain steward (Sameer) |
| [F0015-S0004](./F0015-extraction-profile-compiler/F0015-S0004-map-extracted-values-to-typed-answers.md) | Map extracted values to typed answers | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0015-S0005](./F0015-extraction-profile-compiler/F0015-S0005-budget-and-split-long-documents.md) | Budget and split long documents | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0015-S0006](./F0015-extraction-profile-compiler/F0015-S0006-run-compiled-profiles-through-one-port.md) | Run compiled profiles through one extraction port | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |
| [F0015-S0007](./F0015-extraction-profile-compiler/F0015-S0007-measure-profiles-and-hand-off-to-f0016.md) | Measure the profiles and hand off to F0016 | Critical | MVP — v0.1A | document intelligence engineer (Mateo) |

---

## F0018 — Canonical commit service + action authorization and policy-version audit

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0018-S0001](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0001-release-and-apply-source-authority-policy.md) | Release and apply source-authority policy | Critical | MVP | Sameer the Domain Steward |
| [F0018-S0002](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0002-enforce-current-authority-at-canonical-commit.md) | Enforce current authority at canonical commit | Critical | MVP | Priya the GL Underwriter |
| [F0018-S0003](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0003-revalidate-reviewed-proposals-before-acceptance.md) | Revalidate reviewed proposals before acceptance | Critical | MVP | Rosa the Business Reviewer |
| [F0018-S0004](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0004-persist-refusal-reasons-and-review-referrals.md) | Persist refusal reasons and review referrals | Critical | MVP | Dana the Platform Engineer |
| [F0018-S0005](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0005-commit-atomically-under-retry-and-concurrency.md) | Commit atomically under retry and concurrency | Critical | MVP | Ingrid the Persistence Engineer |
| [F0018-S0006](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0006-deliver-rebuildable-projections-from-outbox.md) | Deliver rebuildable projections from the outbox | Critical | MVP | Dana the Platform Engineer |
| [F0018-S0007](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0007-retain-exact-derivation-dependencies.md) | Retain exact derivation dependencies | Critical | MVP | Priya the GL Underwriter |
| [F0018-S0008](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0008-record-distinct-lifecycle-events-and-tombstones.md) | Record distinct lifecycle events and tombstones | Critical | MVP | Noor the Security Administrator |
| [F0018-S0009](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0009-enforce-database-isolation-with-runtime-roles.md) | Enforce database isolation with runtime roles | Critical | MVP | Ingrid the Persistence Engineer |
| [F0018-S0010](./archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0010-prove-compatible-canonical-commit-delivery.md) | Prove compatible canonical commit delivery | Critical | MVP | Dana the Platform Engineer |

---

## F0021 — Native React semantic shell + OIDC/session contract and safe re-auth behavior

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0021-S0001](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0001-sign-in-through-the-bff-with-an-opaque-session.md) | Sign in through the BFF with an opaque session | Critical | MVP — v0.1B | business reviewer (Rosa) |
| [F0021-S0002](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0002-protect-cookie-authenticated-calls-with-csrf-and-origin-checks.md) | Protect cookie-authenticated calls with CSRF and origin checks | Critical | MVP — v0.1B | security administrator (Noor) |
| [F0021-S0003](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0003-renew-once-and-bound-session-lifetime.md) | Renew once and bound session lifetime | Critical | MVP — v0.1B | business reviewer (Rosa) |
| [F0021-S0004](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0004-re-authenticate-without-losing-work-or-replaying-mutations.md) | Re-authenticate without losing work or replaying mutations | Critical | MVP — v0.1B | business reviewer (Rosa) |
| [F0021-S0005](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0005-log-out-with-upstream-revocation-and-cache-hygiene.md) | Log out with upstream revocation and cache hygiene | Critical | MVP — v0.1B | security administrator (Noor) |
| [F0021-S0006](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0006-show-identity-and-knowledge-base-context-in-the-shell.md) | Show identity and knowledge-base context in the shell | High | MVP — v0.1B | GL underwriter (Priya) |
| [F0021-S0007](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0007-provide-the-route-seam-and-rehost-the-review-panel.md) | Provide the route seam and rehost the review panel | High | MVP — v0.1B | platform engineer (Dana) |
| [F0021-S0008](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0008-throttle-rejected-credentials.md) | Throttle rejected credentials | High | MVP — v0.1B | security administrator (Noor) |
| [F0021-S0009](./archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0009-prove-session-transport-and-mutation-continuity.md) | Prove session transport and mutation continuity | Critical | MVP — v0.1B | security administrator (Noor) |

---

## F0064 — Repository instructions and planning-check adoption

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0064-S0001](./archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0001-declare-product-manifest.md) | Declare the product manifest | Medium | Infrastructure | Dana the Platform Engineer |
| [F0064-S0002](./archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0002-provide-agent-instructions-and-review-checklist.md) | Provide agent instructions and the review checklist | Medium | Infrastructure | Dana the Platform Engineer |
| [F0064-S0003](./archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0003-validate-plan-readiness-structure.md) | Validate plan-readiness structure | Medium | Infrastructure | Dana the Platform Engineer |
| [F0064-S0004](./archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0004-enforce-checks-in-ci-and-document-setup.md) | Enforce checks in CI and document setup | Medium | Infrastructure | Dana the Platform Engineer |

---

## F0065 — Grounded GL guideline assessment

| Story ID | Title | Priority | Phase | Persona |
|----------|-------|----------|-------|---------|
| [F0065-S0001](./F0065-grounded-gl-guideline-assessment/F0065-S0001-versioned-guideline-rule.md) | Versioned guideline rule | High | v0.1B | domain steward responsible for GL guidelines |
| [F0065-S0002](./F0065-grounded-gl-guideline-assessment/F0065-S0002-evaluate-accepted-facts.md) | Evaluate accepted facts | High | v0.1B | GL underwriter inspecting a coverage limit |
| [F0065-S0003](./F0065-grounded-gl-guideline-assessment/F0065-S0003-preserve-assessment-lineage.md) | Preserve assessment lineage | High | v0.1B | reviewer auditing a guideline assessment |
| [F0065-S0004](./F0065-grounded-gl-guideline-assessment/F0065-S0004-temporal-reassessment.md) | Temporal reassessment | High | v0.1B | GL underwriter reviewing a late endorsement |
| [F0065-S0005](./F0065-grounded-gl-guideline-assessment/F0065-S0005-explain-assessment-in-entity-360.md) | Explain assessment in Entity 360 | High | v0.1B | GL underwriter using Entity 360 |
| [F0065-S0006](./F0065-grounded-gl-guideline-assessment/F0065-S0006-reproducible-worked-examples.md) | Reproducible worked examples | High | v0.1B | new contributor reviewing the semantic architecture |

---

## Summary by Phase

| Phase | Count |
|-------|-------|
| Infrastructure | 11 |
| MVP | 40 |
| MVP — v0.1A | 50 |
| MVP — v0.1B | 9 |
| v0.1A | 4 |
| v0.1B | 6 |

---

## Summary by Priority

| Priority | Count |
|----------|-------|
| Critical | 82 |
| High | 34 |
| Medium | 4 |

---

*Generated by generate-story-index.py*