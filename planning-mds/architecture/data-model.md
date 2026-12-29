# Data Model — Nebula Insurance Brain

**Status:** Baseline (extracted from the master blueprint on 2026-09-05); refined per feature in Phase B.

PostgreSQL is the authoritative runtime store (ADR-0002). Graph and vector stores are projections (ADR-0022, ADR-0023). Semantics of the tables below are defined in the master blueprint: canonical world model (section 12), FactSlot (section 13), bitemporal facts (sections 14 to 16), provenance (section 17), content versus evidence identity (section 18), and flexible schema representation (section 20). Every authoritative row carries `tenant_id` and `knowledge_base_id` (ADR-0030) and audit fields (`created_at`, `recorded_at`, actor).

The baseline sections below are reproduced from the master blueprint so implementers have one file to read; when they diverge, the master blueprint plus accepted ADRs win until this document is promoted by a Phase B decision. The ontology release and F0065 additions below are explicitly proposed contracts rather than existing runtime schema.

## Derived retrieval contracts (planning amendment, 2026-11-06)

Proposed [ADR-0076](decisions/ADR-0076-governed-graph-assisted-evidence-retrieval.md) and the [retrieval design](governed-evidence-retrieval-design.md#4-contract-design-to-bind-during-phase-b) add contract requirements for F0033–F0036 and conditional F0068, with no new authoritative entity or table introduced here:

- Evidence-block references pin artifact/content versions, block identity, locator precision and zero-or-many source/canonical bindings. Business validity and acceptance are resolved per binding; they are not single attributes of an immutable block.
- Typed evidence edges retain original direction, relationship type, input versions and dependency lineage. Raw retrieval signals and numerical weights remain derivatives; symmetrization cannot change domain semantics.
- Execution bases and evidence contexts record one snapshot, both time coordinates, root/mode/current-authority references, actual projection/profile/model/tokenizer versions, selected evidence and gaps. Selection alone does not establish answer use.
- F0068 numerical manifests pin the complete authorized influence domain, node map, adjacency/eigenpair checksums and atomic publication state. They are rebuildable, access-controlled artifacts, not a canonical graph or an authorization grant.

Reuse existing identity, scope, temporal, content and evidence types. Schema naming, storage placement, retention and projection checkpoints are assigned Phase B decisions in the design's D5–D9 map; the handoff's illustrative objects are not new deployed tables. Worked/boundary examples: [EX-RET-001–006](../examples/governed-evidence-retrieval.md).

## Deployed schema index (reconciled 2026-11-21)

Migrations 0001–0015 are deployed. The [master blueprint section 78](master-blueprint.md#78-core-postgresql-tables) table maps every deployed table to its migration, feature and ADR. Feature sections below hold the exact columns. Deployed tables that have no feature section here, and so are documented only in their feature's archived assembly plan, are:

- **F0001** (0001–0003): `source_document`, `document_version`, `content_artifact`, `semantic_interpretation_run`, `assertion`, `assertion_evidence`, `principal`, `membership`, `audit_event`, `review_item`, `review_batch`, `review_decision`, `fact_slot`, `canonical_fact_version`, `canonical_fact_change`, `outbox_event`.
- **F0005 document jobs** (0004, 0009–0010; ADR-0074): `document_job`, `document_job_event`, `document_job_outbox`, `document_artifact_lease`.
- **F0002 AuthX substrate** (0005–0007): `policy_release`, `policy_release_pointer`, `authentication_event` and the commit ownership registry `canonical_commit`, beside the structural tables listed in the F0002 section below.
- **F0004 content contract** (0008): `content_artifact_state_event` and `content_repair_record`, beside the block/table/cell/date tables in the F0004 section below.

## Core PostgreSQL Tables (master blueprint section 78, target inventory)

```text
tenant
workspace
knowledge_base
principal
membership
role
permission

source_document
document_version
content_artifact
content_block
content_table
content_table_cell

document_profile
document_classification_assertion

ontology
ontology_version
ontology_module
ontology_release                proposed composed release (ADR-0045)
ontology_release_module         proposed exact module-version membership (ADR-0045)
ontology_concept
ontology_property
ontology_relation
ontology_axiom
ontology_label
ontology_alias

extraction_profile
extraction_profile_module
semantic_interpretation_run

assertion                       assertion_kind: OPEN_STATEMENT | TYPED_ASSERTION (ADR-0063)
assertion_value
assertion_relationship
assertion_evidence
assertion_qualifier             role-word qualifiers on open statements; includes mood (ADR-0065)
typed_assertion_source          open statements behind a materialized typed assertion (ADR-0063)
time_mention                    verbatim time expression, interpretation, computed interval, grade (ADR-0064)
document_time_context           per document version and run (ADR-0064)
interpretation_drop             refused / truncated / uninterpreted items with reason (ADR-0065)

kind_word_binding               (ADR-0063, F0066)
signature_binding               with decision basis (ADR-0063, ADR-0068)
implication_rule
implication_rule_version
phrase_reading

entity
entity_type
entity_alias                    search projection over name facts (ADR-0066)

fact_slot
fact_slot_qualifier
canonical_fact_version
canonical_relationship_version  # not created: RELATIONSHIP slots version in canonical_fact_version (ADR-0078 D6)
canonical_fact_evidence
canonical_fact_change

derivation
derivation_input

learning_candidate
learning_evidence
knowledge_gap
reasoning_pattern_candidate

conversation
conversation_turn
conversation_turn_citation
conversation_attachment
conversation_feedback
conversation_context
conversation_knowledge_artifact
conversation_hypothesis
conversation_derivation

entity_merge
entity_merge_history
conflict
review_item
review_batch
review_decision
review_decision_evidence

process_type
process_instance
process_state_definition
process_transition_definition
process_event
process_constraint
normative_constraint
hypothetical_scenario

decision
decision_input

automated_decision              action, confidence, precedents, trace, undo, status (ADR-0067)
automation_fuse                 per KB and automation type (ADR-0067)
action_definition               revisioned (ADR-0069)
action_attempt                  request identity, dispatch token, state (ADR-0069)

embedding

audit_event
outbox_event
```

## Proposed ontology release records (F0012/F0013, ADR-0045)

An authored module version and a composed release have different identities. A release fixes the complete set of module versions used together. F0012/F0013 Phase B must settle the following logical records and ownership constraints under [ADR-0045](decisions/ADR-0045-ontology-release-compatibility.md), which remains Proposed. These are planning targets, not persistence migrations.

| Record | Proposed contract |
|---|---|
| `ontology_module` | Stable module identity and namespace; labels are separate from immutable term identities. |
| `ontology_version` | Immutable revision of one module, with its module reference, version, content digest, authoring-schema version, supported semantics, constraints and dependency declarations. F0012 must make this module-version role explicit in its schema. |
| `ontology_release` | Immutable composed release ID, ownership scope, manifest/dependency-lock digest, references and hashes for ontology and associated profile/template/compiler/validation/projection-mapping artifacts, and creation actor/time. Retain the compatibility report and migration mappings for each reviewed predecessor-to-candidate comparison. |
| `ontology_release_module` | Exact release-to-module-version membership; one selected version per module per release. Every declared dependency resolves to a member at an exact version and digest. No runtime resolution of a floating `latest` reference. |

Semantic content retains tenant/KB ownership and audit requirements under ADR-0002/ADR-0030, subject to the identity-control exceptions in ADR-0061. Shared vocabulary distribution must not bypass scoped release installation or tenant-extension isolation; F0012 Phase B settles those references. Content hashes establish artifact identity, not authorization or semantic compatibility.

Interpretation runs pin the composed ontology release and exact profile/template/compiler versions. Typed assertions and canonical fact versions retain their producing interpretation/release context; rule versions, derived results, and saved assessments retain the exact releases and inputs used. Do not resolve historical records through the currently active release. Activation and rollback are separately audited selections for future processing; neither edits published release contents nor rewrites earlier facts or assessments.

Term IRIs identify concepts across releases, while the release identifies their definitions at a specific revision. Pair stable IRIs with explicit semantic-change, split, merge, retirement, and migration records. Worked and boundary examples: [ontology release contracts](../examples/ontology-release-contracts.md).

### F0012 Phase B physical design (2026-11-25, proposed ADR-0081)

F0012 settles the F0012 share of these records: `ontology_module_version`, `ontology_release` (content-addressed `release_ref = ontrel:sha256-<manifest digest>`), `ontology_release_module`, `ontology_term` (normalized terms with predicate contracts and `temporal_kind`), `ontology_change_record`, `ontology_impact_report`, `ontology_release_review` and `ontology_release_selection`, all tenant/KB-owned and append-only (migration 0017). See the [migration design](../features/archive/F0012-foundation-ontology/migration-design.sql) and [ADR-0081](decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md). Design only until the F0012 feature run.

## AGE Graph Labels (master blueprint section 79)

Potential vertices:

```text
Entity
Document
Concept
Process
Decision
ConversationArtifact
```

Potential edges:

```text
RELATED_TO
CONTAINS
MENTIONS
SUBMITTED_BY
INSURED_BY
BROKERED_BY
HAS_COVERAGE
HAS_LIMIT
HAS_FORM
HAS_TRIGGER
HAS_LOCATION
ARISES_UNDER
DERIVED_FROM
EVIDENCED_BY
SUPERSEDES
PART_OF
```

Graph labels are ontology-mapped semantic relationships.

The following proposed GL mapping makes that phrase concrete. F0012/F0013 and the projection consumer must freeze a mapping version in the release manifest before computing projection impact; these are planning labels, not claims that AGE edges exist today.

| Ontology relation ID | Blueprint shorthand | Proposed AGE label | Direction |
|---|---|---|---|
| `insurance.coverage.has-limit` | `hasLimit` | `HAS_LIMIT` | coverage → limit |
| `insurance.coverage.has-form` | `hasForm` | `HAS_FORM` | coverage → form |
| `insurance.coverage.has-trigger` | `hasTrigger` | `HAS_TRIGGER` | coverage → trigger |

Each mapping records the predicate IRI, source/target type and identity rules, projected qualifiers, and mapping version/digest. It specifies how each projected record retains exact source fact/relationship versions and evidence references, tenant/KB scope, valid/recorded context and asserted/derived basis. Those per-record values belong to the projection's lineage context, not the immutable mapping definition. Scalar properties and inverse predicates explicitly declare their projection or omission. A flat edge must not erase conflicts, time, qualifiers, provenance or ownership. Changes to labels/direction/payload require declared rebuild/invalidation behavior in the release impact report; unknown mappings cannot be reported as unaffected. The [interchange manifest](../examples/ontology-interchange/ontology.yaml) shows a small proposed mapping, with synthetic evidence context in [expected results](../examples/ontology-interchange/expected-results.yaml).

## Content Storage Format (master blueprint section 80)

Recommended artifact set:

```text
manifest.json
docling-document.json
normalized.md
blocks.jsonl
tables.jsonl
layout.jsonl
```

Why:

```text
Markdown/text
    easy human + LLM consumption

JSONL
    streaming
    row-wise processing
    easy targeted reinterpretation

manifest JSON
    versions / hashes / parser metadata
```

Original source binary is retained separately through the provider-neutral `ContentArtifactStore` port. The initial
implementation is `LocalFilesystemObjectStore`, configured by committed `config/local.yaml` and writing runtime
bytes below the ignored `./content/` directory. PostgreSQL stores the authoritative artifact metadata and lifecycle
state; future S3, Azure Blob, GCS, or other adapters can satisfy the same storage port.

## Bounded v0.1B assessment records (F0065)

Master blueprint section 124 adds two proposed record types alongside the canonical kernel:

| Record | Purpose and authority boundary | Exact references |
|---|---|---|
| GuidelineRuleVersion | Reviewed immutable rule release, scoped by tenant/KB, policy/coverage, basis, currency, authority, effective interval, and release time | Rule/source/authority and ontology release |
| AssessmentRecord | Immutable on-demand evaluation at an explicit snapshot; outside canonical facts and separate from business approval | Subject, input fact versions, rule version, valid/known coordinates, comparison or gap/conflict context, evidence/derivation lineage, evaluator version, actor, and audit |

Current permissions govern both records and the complete relevant input/evidence lineage. Reassessment creates a new record; a saved historical result is not returned as a new current result. General dependency propagation remains F0056.

The [assessment contract](../features/F0065-grounded-gl-guideline-assessment/assessment-contract.md) defines semantics and proof obligations. Runtime DTOs, OpenAPI bindings, and persistence migrations must be settled against the proven upstream kernel in the [assembly plan](../features/F0065-grounded-gl-guideline-assessment/feature-assembly-plan.md). The [synthetic records](../examples/neurosymbolic-gl/records.json) use an educational schema and must not be imported as authoritative production data.

## Example Manifest (master blueprint section 81)

Illustrative layout; the accepted wire shape is `planning-mds/schemas/content-artifact-manifest.schema.json`. The parser remains Docling under ADR-0060. F0004/F0016 must version any new pipeline/run metadata contract rather than add undeclared fields to the current strict schemas.

```json
{
  "document_id": "doc_123",
  "document_version_id": "docv_456",
  "source_hash": "...",
  "parser": {
    "name": "docling",
    "version": "...",
    "config_hash": "..."
  },
  "artifacts": {
    "native_document": "docling-document.json",
    "normalized_text": "normalized.md",
    "blocks": "blocks.jsonl",
    "tables": "tables.jsonl",
    "layout": "layout.jsonl"
  },
  "artifact_hash": "..."
}
```

## Pipeline and run metadata proposed by ADR-0060 (Rejected 2026-11-08)

> **Rejected 2026-11-08.** The operator rejected [ADR-0060](decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md) after Graph dense failed F0005 live qualification. The v0.1 pipeline is Docling conversion plus the direct-baseline extraction client (ADR-0055) under the ADR-0074 controls. The text below is kept as history; master blueprint section 126 lists what survives.

Docling-Graph does not change source, content, and interpretation identity. F0004/F0016 must settle the following contract additions before implementation:

| Record | Required information and owner |
|---|---|
| Content artifact | Native document/schema hash, Docling parser version/configuration, producing pipeline revision, immutable bundle file hashes, and durable publication state — F0004/F0005 |
| Interpretation run | Artifact reference, selected block scope, profile/template/schema/prompt hashes, pipeline revision/configuration and chunking/extraction settings, model identity, attempts, status, token/cost counters — F0016 |
| Interpretation output manifest | Hashes and authorized store references for upstream graph, provenance ledger, effective configuration, and chunk/item-to-Nebula evidence mapping — F0016 |
| Document job | Tenant/KB-scoped idempotency key, lease/heartbeat, failure stage, parse checkpoint, cancellation, and retry state — F0005 |

The current manifest and InterpretationResult schemas reject undeclared fields. Version additions with compatible readers and retain old bundles; do not relabel F0001 files as new-pipeline outputs. Original graph IDs remain run-local. Nebula entity resolution, evidence bindings, and commit services remain authoritative; no graph export becomes a canonical database import.

## F0002 structural ownership and AuthX substrate (implemented by migrations 0005–0007, 2026-09-28)

The [feature ERD](../features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/README.md#feature-erd--proposed-ownership-and-security-substrate) and [assembly plan](../features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/feature-assembly-plan.md#step-1--ownership-identity-substrate-and-migration-s0001) define the exact proposed registries, ownership constraints and backfill. ADR-0061 clarifies that tenant/entity identity and global principal control records do not acquire a fabricated KB owner; authoritative semantic content remains KB-owned. Tenant entity associations do not grant access. Existing IDs and audit history survive migration.

New structural tables: tenant, workspace, knowledge_base, entity_identity, entity_knowledge_base, external_identity, principal_authority, resource_access and delegation. Existing membership gains current validity/restrictions; append-only audit supports the v1 decision payload. Source/content/assertion/review/fact/job descendants gain explicit composite ownership constraints. Migrations 0005–0007 implement them (F0002 feature run `2026-09-27-bb7c8d1d`; ADR-0061/0062 Accepted for the F0002 scope). The same migrations also add `policy_release`, `policy_release_pointer`, `authentication_event` and `canonical_commit`.

## Statements, time, and governance additions (ADR-0063 to ADR-0069)

These are proposed contract additions. The feature named for each record settles its columns in Phase B.

**Delivered so far (reconciled 2026-11-21):**
- **F0006 (migration 0011):** shipped the assertion rows as the `assertion_semantics` v2 extension, with `assertion_document_reference` and `assertion_name_claim` (see the F0006 section). `assertion_qualifier`, `mood` and `typed_assertion_source` are not yet created; ADR-0065 and ADR-0075 remain Proposed.
- **F0004 (migration 0008):** shipped the content block origin row (see the F0004 section).
- **F0008 (migrations 0014–0015, ADR-0078):** shipped the canonical fact version time row, with `attested_through` in addition to the listed attestation bounds.
- **Not yet delivered:** name facts beyond the four F0007 `sys` name predicates. Every other row is still proposed.

| Record | Required information | Owner |
|---|---|---|
| Assertion (kind) | `assertion_kind`; for open statements: nullable `predicate_id`, source relation phrase, subject/object references or literal, mandatory quote with server-computed selector; typed assertions carry the ontology release | F0006 |
| Assertion qualifier | Role word as written, value or entity reference; `mood` holds the passage's own words | F0006 |
| Typed assertion source | Typed assertion ↔ open statement(s), with binding or implication-rule version; retirement when no source holds | F0066 |
| Time mention | Text, block, offsets, run, shape/reference/anchor/offset/granularity, computed interval, resolution grade, assertions dated | F0016 |
| Document time context | Document date and its source (`CONTENT`, `SOURCE_METADATA`, `HUMAN`), defined periods and calendars, anchors, time-of-day/time-zone convention | F0004/F0016 |
| Canonical fact version (time) | Per-bound granularity; `valid_to_state` (`OPEN`, `BOUNDED`, `UNKNOWN`); `attested_from`, `attested_to` | F0008 |
| Content block (origin) | `text_origin`, producing engine/model/version, origin-specific anchor; no mixed origins | F0004 |
| Interpretation drop | Run, block, reason code, model/prompt identity, raw-item hash, access-controlled excerpt | F0016 |
| Signature binding | Signature (phrase, subject classes, object classes or VALUE), property, direction or `NONE`/`UNDECIDED` with reason, ontology release, basis hash, decider, confidence | F0066 |
| Implication rule / phrase reading | Signature or kind-word key, concluded property, object source, version; reading cached per distinct phrase including "no answer" | F0066 |
| Name facts | `hasLegalName`, `hasTradeName`, `hasFormerName`, `knownAs` FactSlots; `entity_alias` becomes a projection | F0007/F0013/F0017 |
| Automated decision | Target, action, confidence, model sentence, precedents shown, trace, undo data, status; impact-hold reason | F0027/F0043 |
| Decision basis | `basis_hash` on interpretation runs, bindings, resolution verdicts, derived facts/assessments, impact analyses | F0016/F0027/F0032/F0056/F0065/F0066 |
| Action attempt | Execution request id (unique `NULLS NOT DISTINCT` with action and scope), definition revision, dispatch token, state, response capture, timestamps, safe request snapshot | F0050/F0059 |

## Proposed party, account and role records (ADR-0070)

[ADR-0070](decisions/ADR-0070-account-party-and-role-model.md) (Proposed) sets the commercial P&C account model. In the Brain these are foundation-ontology classes and properties, stored as tenant-scoped entities with evidence-backed FactSlots and canonical fact versions. They are not new kernel tables. F0012 Phase B settles names, IRIs and constraints; the [Cedar Bridge example](../examples/commercial-pc-account/README.md) shows a proposed shape.

| Concept | Required information | Temporal kind | Constraint |
|---|---|---|---|
| Party: Organization, Person | Entity identity, name facts under ADR-0066 | names `STATE` | Broker, carrier, MGA and insured are roles, not party types |
| Organization hierarchy | Child organization, parent organization | `STATE` | No cycles; no fixed depth |
| Operating location | Organization, location | `STATE` | Not insured property unless a coverage names it |
| Employment | Person, employing organization or branch | `STATE` | Separate from any role assignment |
| Account | Account identity, its one organization, lifecycle status (`CURRENT` or `CLOSED` in the teaching vocabulary) | organization `ETERNAL`, status `STATE` | Exactly one organization per account; at most one current account per insured organization in a tenant at a valid/known coordinate. Closed accounts retain their organization link and history and permit a replacement. Missing/unknown status cannot certify uniqueness. Other systems' identifiers are aliases; brokers, branches and carriers have no accounts |
| Parent account | Account, designated parent account | `STATE` | At most one parent; no cycles; not computed from ownership |
| Ownership interest | Owner party, owned organization, percentage | parties `ETERNAL`, percentage `STATE` | 0 < percentage ≤ 100; current percentages for one organization total at most 100, less when owners are unknown; any number of owners; majority is computed |
| Role assignment | Party, role kind, scope (account, submission or policy term), optional coverage parts of a policy term, acted-for organization for a person, authoritative source when used for access | party and acted-for `STATE`; kind and scope `ETERNAL` | Broker of record is scoped to an account, a placement broker to a policy term. Only a confirmed assignment decides reach or decision rights; an account role reaches the account and its own policies, a policy-term role that policy only. A policy-term role covers the whole term unless narrowed to coverage parts. First and additional named insured are distinct role kinds |
| Policy or submission account | Policy or submission, its one account | `STATE` | Exactly one account; a policy's is normally the first named insured's |
| Program and program link | Program with its one account; each master or local policy's program | `STATE` | The program and master policy belong to the parent account, each local policy to its entity's account; at most one program per policy |

Canonical-contract alignment: `Account.primary_party_uid`, `Account.parent_account_uid`, `PartyRelationship`, `AccountPartyRole` and `PolicyPartyRole` in `nebula-insurance-data-contracts`. ADR-0070 lists the gaps to raise there.

The [close/reopen boundary](../examples/commercial-pc-account/boundaries/account-close-reopen.ttl) retains a closed account and its policy beside the replacement. The single-tenant SHACL graph counts only `CURRENT` accounts; F0012/F0017 canonical admission must enforce the same invariant across knowledge bases and time intervals. Account 360 selects owned policies independently of named-insured-role completeness ([EX-PC-020/021](../examples/commercial-pc-account/cases.md)); closure does not reassign policies.

## F0004 content and document-date refinement (implemented by migration 0008, 2026-10-21)

[ADR-0073](decisions/ADR-0073-versioned-content-contracts-and-document-metadata.md) and the [F0004 assembly plan](../features/archive/F0004-content-artifact-model/feature-assembly-plan.md) propose version-aware artifact metadata, normalized block/table/cell indexes and append-only date candidates/selections. Migration 0008 implements this additive design (F0004 feature run `2026-10-17-8a6cc79f`), and also adds `content_artifact_state_event` and `content_repair_record`. ADR-0073 remains Proposed pending its acceptance proof gates. See the [feature ERD](../features/archive/F0004-content-artifact-model/README.md#proposed-entity-relationships) and [SQL design](../features/archive/F0004-content-artifact-model/persistence-design.sql) for exact columns, scoped foreign keys, uniqueness, audit references and immutability rules.

Preserve existing source/version/artifact IDs and tenant/KB constraints. Replace only the one-artifact-per-version uniqueness after reconciliation, permitting explicitly governed replacements. Full text remains in immutable files; index rows retain line ordinal/hash and provenance. Dates belong to the document version, never the manifest. Explicit append-only selections retain a previous selection, sequence and optimistic concurrency token; no selection means undated. The semantic authorization decision UUID is separate from the authorization audit row primary key.


## F0007 FactSlot identity and answer carriers (review remediation completed 2026-11-10)

Plan run `2026-11-09-60865e32`. [ADR-0077](decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md) (Accepted 2026-11-10) and the [assembly plan](../features/archive/F0007-factslot-model/feature-assembly-plan.md#data-model-and-database-integrity) define exact columns and constraints. Shipped migration `0012` remains immutable; remediation run `2026-11-09-81798e61` adds follow-up `0013`, requiring the complete legacy/v1 identity expression to be TRUE and refusing existing malformed rows without repair. PRESENT member values must retain their canonical member key; numeric input/output share a 64-character total bound; actual answer scopes are authorized under the same read unit of work.

- **`fact_slot`:** gains nullable identity columns. A NULL `identity_version` marks a legacy pilot slot. Identity-v1 rows carry the predicate key, release reference, cardinality, slot role, optional relationship object, optional parent and member key, and a versioned fingerprint under a partial unique index per tenant/KB.
- **Members:** MULTI members are child `fact_slot` rows, so `canonical_fact_version` and its ADR-0008 exclusion are unchanged.
- **`fact_slot_qualifier`:** holds authoritative normalized qualifier rows with composite ownership keys. It is append-only.
- **Answers:** live in `canonical_fact_version.value` as `fact-answer/v1` for identity-v1 slots only. F0008 owns the version row.
- **Row-level security:** both tables are handed to F0018 for RLS.

```mermaid
erDiagram
    ENTITY_KNOWLEDGE_BASE ||--o{ FACT_SLOT : subject_in_kb
    ENTITY_KNOWLEDGE_BASE ||--o{ FACT_SLOT : relationship_object
    FACT_SLOT ||--o{ FACT_SLOT : multi_member
    FACT_SLOT ||--o{ FACT_SLOT_QUALIFIER : identity_part
    FACT_SLOT ||--o{ CANONICAL_FACT_VERSION : versions
    FACT_SLOT {
        uuid id PK
        uuid entity_id FK
        string slot_type
        int identity_version
        string predicate_key
        string cardinality
        string slot_role
        uuid parent_slot_id FK
        string member_key
        uuid object_entity_id FK
        string identity_fingerprint
    }
    FACT_SLOT_QUALIFIER {
        uuid slot_id PK,FK
        string qualifier_name PK
        string value_type
        string canonical_value
    }
```

## F0006 assertion semantics (bounded implementation)

Phase B design was approved by operator on 2026-11-01 in plan run `2026-11-01-7d6d19ce`. Feature run `2026-11-02-5a00b0ff` implemented additive migration `0011` from `0010` and the bounded versioned-storage, structural-admission and current-consumer guards; the source-bound runtime proof records 336 unique passing final-lane cases (306 engine, 15 importer, ten recovery, five existing content-worker). Use remains limited to trusted local synthetic fixtures; no live producer or production activation is granted. ADR-0065 and ADR-0075 remain Proposed. [ADR-0075](decisions/ADR-0075-versioned-assertion-semantics-and-admission.md) and the [assembly plan](../features/archive/F0006-assertion-plane-origin-and-interpretation-basis/feature-assembly-plan.md#data-model-and-database-integrity) define exact columns, constraints and migration steps. Existing assertion/evidence identities remain. The only legacy-row addition is a version discriminator defaulting to 1; missing historical quote/mode/release is not reconstructed. New version-2 assertions require one immutable semantic extension, document-scoped reference FKs and server-verified evidence; deferred trigger integrity prevents a core-only v2 record. A review correction of a v2 assertion is a v2 child. It has its own extension, child-owned evidence rows and deterministic correction hashes, and it inherits the original basis. Corrections of v1 rows keep the legacy EXPLICIT basis and stay version 1 (plan run `2026-11-01-512e9303`).

```mermaid
erDiagram
    DOCUMENT_VERSION ||--o{ ASSERTION_DOCUMENT_REFERENCE : owns
    ASSERTION_DOCUMENT_REFERENCE ||--o{ ASSERTION_NAME_CLAIM : claims
    ASSERTION_DOCUMENT_REFERENCE ||--o{ ASSERTION_SEMANTICS : subject_or_object
    ASSERTION ||--o| ASSERTION_SEMANTICS : versioned_extension
    ASSERTION ||--o{ ASSERTION_EVIDENCE : supports
    ASSERTION ||--o{ ASSERTION : correction_ancestor
    ASSERTION_SEMANTICS {
        uuid assertion_id PK,FK
        uuid subject_ref FK
        uuid object_ref FK
        string assertion_kind
        string fact_mode
        string assertion_origin
        string predicate_id
        string ontology_release
        json record
    }
    ASSERTION_DOCUMENT_REFERENCE {
        uuid id PK
        uuid document_version_id FK
        string entity_type
        string label
    }
    ASSERTION_NAME_CLAIM {
        uuid document_version_id PK,FK
        string normalized_name PK
        uuid entity_ref FK
    }
```

A document-local reference is not a canonical Entity. An admission name claim is not a canonical name FactSlot. Proposed ontology/time stores are not claimed as existing FK targets: the scoped time resolver rejects unavailable references, and release identifiers remain pinned opaque contract values until their owning features validate them. Source selectors/origins are server-computed immutable snapshots; no supplied eligibility flag is authoritative. The existing assertion version counter may still increment for stale-review detection, while original claim/evidence fields and new extension/reference/name tables reject mutation.


## F0008 bitemporal version contract (implemented by migration 0014, 2026-11-18)

Plan run `2026-11-16-208a1193`. [ADR-0078](decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) (Accepted 2026-11-19) and the [assembly plan](../features/archive/F0008-bitemporal-canonical-facts/feature-assembly-plan.md#data-model-and-database-integrity) define exact columns, CHECKs and triggers. Migration 0014 implements them (feature run `2026-11-17-1a4ae2f0`); ending evidence refs are stored in the version's `evidence` JSONB as `ending_refs`.

- **`canonical_fact_version`** gains nullable `fact-temporal/v1` columns, all NULL for legacy rows:
  - `temporal_contract`, `temporal_kind`;
  - per-bound granularity and IANA zone;
  - `valid_from_basis`, `valid_to_state`;
  - `attested_from`, `attested_through` and `attested_to`, each a value and a precision;
  - `validity_unknown_from`;
  - a composite-owned `split_of_version_id`.
- **Unchanged:** the `valid`/`recorded` ranges and the ADR-0008 exclusion. An `UNKNOWN` end closes `valid` at the end of the `attested_to` period.
- **Close-only:** triggers allow only a single close of an open recorded upper bound. DELETE and TRUNCATE are refused, and `canonical_fact_change` is append-only.
- **Envelope backstop:** a CHECK and the insert trigger enforce the `fact-answer/v1` state/value predicate for identity-v1 slots.
- **Relationships:** RELATIONSHIP slot versions live in this table. The §78 `canonical_relationship_version` table is not created.
- **No new tables.** The RLS inventory (F0018) is unchanged.


## F0009 provenance hooks (Phase B approved 2026-11-24)

Proposed [ADR-0080](decisions/ADR-0080-bounded-provenance-and-correction-reservations.md) and [assembly plan](../features/archive/F0009-provenance-and-human-correction-lineage/feature-assembly-plan.md) add two authoritative append-only scoped tables; they are not deployed by this plan. Exact proposed [DDL](../features/archive/F0009-provenance-and-human-correction-lineage/migration-design.sql) and semantic/deferred guards are in that plan.

| Table / addition | Identity and links | Invariant |
|---|---|---|
| learning_candidate_reservation | UUID PK; unique review_decision_id and corrected_assertion_id; composite tenant/KB refs to decision/original/child; reviewer/time | New effective CORRECT only; exact child/reviewer/decision time; no learning state or backfill |
| review_submission_attempt | UUID PK; unique review_item_id/event_sha256; scoped item/batch/original refs; submitted action/revision/value/evidence/comment, verified reviewer/time, authorization ID | Non-applied ALREADY_DECIDED/BATCH_REFUSED only; fully protected attribution, no accepted decision/child/candidate |
| review_decision.correction_lineage_contract | Nullable smallint; historical NULL; BEFORE INSERT stamps 1 on new decisions | Deferred constraint requires one reference for every new effective CORRECT; legacy rows remain unchanged |

New table UPDATE/DELETE/TRUNCATE are denied, and populated downgrade refuses under table locks. Existing canonical version rows retain ADR-0078 close-only immutability. The lineage reader is derived/on-demand and has no authoritative graph/cache table. Existing F0018 RLS/DB-role and F0041 learning ownership remain unchanged.

```mermaid
erDiagram
    REVIEW_DECISION ||--o| LEARNING_CANDIDATE_RESERVATION : effective_correction
    ASSERTION ||--o| LEARNING_CANDIDATE_RESERVATION : corrected_child
    REVIEW_ITEM ||--o{ REVIEW_SUBMISSION_ATTEMPT : non_applied
    ASSERTION ||--o{ REVIEW_SUBMISSION_ATTEMPT : original_claim
```

## F0021 browser sessions and throttle (Phase B design 2026-11-27, plan-review rework 2026-11-28; ADR-0082, accepted 2026-11-29)

Migration 0018 (design: [migration-design.sql](../features/archive/F0021-native-react-semantic-shell-and-oidc-session/migration-design.sql)) is expand-only.

**`browser_login_attempt`:** one row per sign-in started.

- Stores only digests of the state, browser binding and nonce, plus the encrypted PKCE verifier.
- Holds the mode (`redirect` or `popup`, with a popup reference) and the sanitized return route.
- Expires after 10 minutes and can be consumed once.

**`browser_session`:** the server-side session behind the opaque cookie.

- Keyed by a UUID session reference. Only the cookie's SHA-256 digest is stored.
- Holds the principal, issuer, subject and display name.
- Holds the idle deadline (30 min), absolute deadline (8 h) and access-token expiry.
- Tokens are an AES-256-GCM ciphertext under a key ID; ending a session sets it to NULL.
- Holds the CSRF secret twice: a SHA-256 digest for constant-time checks, and an AES-256-GCM ciphertext under the same key ID so `GET /session` returns the same token on every read. The ciphertext is NULL once the session ends.
- Holds the IdP end-session lifecycle: end-session token digest (the `__Host-nebula_logout` cookie value; column `end_session_state_digest`), request time, outcome (`pending`, then `completed`, `failed` or `unconfirmed`, set once) and outcome time.
- An ended row's end reason decides the response: timeout and renewal-failure endings give `session_expired`; other endings give `unauthenticated`.
- Also holds the renewal count, active tenant/knowledge base (composite FK to `knowledge_base(id, tenant_id)`) and the end reason.
- CHECKs tie together:
  - lifetime and D1;
  - ended state and token absence;
  - the active pair.

**`session_event`:** append-only session lifecycle audit, using the migration 0007 trigger.

- Records creation, replacement, renewal and its failure, idle and absolute endings, and principal endings.
- Records logout, with the revocation outcome and the end-session start, and later one `end_session_completed`, `end_session_failed` or `end_session_unconfirmed` event.
- Records active knowledge-base changes.

**`credential_rejection_window`:** mutable per-client counters for clock-aligned windows (default 60 s, configurable to a divisor of one hour). Each rejection reads the row first; it upserts only while the count is at or below the limit, so throttled requests after the window's `rate_limited` event write nothing. Old windows are pruned.

**Display names:** `tenant.display_name` and `knowledge_base.display_name` are nullable, server-owned names for the shell.

Rejected credentials keep using `authentication_event`, with twelve new reason codes and an optional payload (session reference, CSRF cause, client key for `rate_limited`). Authorization never reads session state: the active knowledge base narrows shell requests only.

## F0018 proposed commit-governance model (not deployed)

ADR-0086 (accepted 2026-12-29) and migrations 0021/0022 preserve all existing temporal tables/IDs and add source-policy release/selection, operator source attestation/events, context binding, commit attempt/events/source basis/referral, derivation record/inputs, lifecycle record/tombstone, delivery/receipt, explicit operator capability records and their events, operator command keys, and referral assertions and events. The complete 65-table current inventory and new-column/key contracts are in [F0018 database boundaries](../features/archive/F0018-canonical-commit-service-and-action-authorization/database-boundaries.md). Scope-ticket/transaction-context control tables are guard-owned; no runtime identity is owner/superuser/BYPASSRLS. Phase B design approved by operator `approve-phase-b` on 2026-12-27; rework run `2026-12-28-1668e166` amends it; re-approved by operator `approve-phase-b` on 2026-12-28. This is not a shipped schema.

```mermaid
erDiagram
  SOURCE_AUTHORITY_RELEASE ||--o{ COMMIT_SOURCE_BASIS : governs
  SOURCE_ATTESTATION }o--o{ COMMIT_SOURCE_BASIS : supports
  COMMIT_ATTEMPT ||--|{ COMMIT_ATTEMPT_EVENT : records
  COMMIT_ATTEMPT_EVENT }o--o| CANONICAL_COMMIT : accepts
  CANONICAL_COMMIT ||--o{ OUTBOX_EVENT : publishes
  OUTBOX_EVENT ||--o{ OUTBOX_DELIVERY : delivers
  OUTBOX_DELIVERY ||--o| PROJECTION_RECEIPT : acknowledges
  CANONICAL_COMMIT ||--o{ DERIVATION_RECORD : anchors
  DERIVATION_RECORD ||--|{ DERIVATION_INPUT : uses
  LIFECYCLE_RECORD ||--o{ SOURCE_TOMBSTONE : restricts
```
