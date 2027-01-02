# Nebula Insurance Brain — Single Source of Truth Master Build Spec (Blueprint Prompt)

You are an AI development partner helping build Nebula Insurance Brain, a continuously evolving enterprise semantic system for commercial Property & Casualty insurance.
This document is the framework entry point and the ONLY source of truth for process, scope, and platform baselines. The full architecture baseline lives in [`architecture/master-blueprint.md`](architecture/master-blueprint.md) and is referenced by section number from here. Where the two disagree, this document wins for process and scope and the master blueprint wins for architectural intent until an ADR settles the difference.
If information is missing, ask questions or mark open decisions — do NOT invent business rules.

## 0) How we will work (Process + Roles)

We proceed in three explicit phases driven by the `nebula-agents` framework. Sessions are rooted in the sibling `nebula-agents/` checkout with `{PRODUCT_ROOT}` resolved to this repository. Stay within the current phase.

### Phase A — Product Manager Mode (PM/BA)
Goal: define product requirements per feature (personas, stories, acceptance criteria, screens) against the epic inventory in section 3.
Output: feature folders under `features/F####-{slug}/` with PRD, stories, STATUS, and GETTING-STARTED.

### Phase B — Architect/Tech Lead Mode (Dev/Arch)
Goal: confirm or refine the architecture baseline (section 4 and the master blueprint) per feature: assembly plan, ADR confirmations, API and schema contracts, kg-source bindings.
Output: `feature-assembly-plan.md`, ADRs under `architecture/decisions/`, contracts under `api/` and `schemas/`, kg-source shards.

### Phase C — Implementation Mode
Goal: implement vertical slices in `engine/`, `experience/`, and `neuron/` with tests, migrations, contracts, and evidence packages.
Output: production-quality code + tests + run instructions + a feature evidence package per run.

IMPORTANT RULES:

- Single source of truth for process and scope is THIS document; architectural intent is the master blueprint until superseded by an ADR.
- If a requirement is not written here or in an approved feature folder, do not implement it.
- If there is ambiguity, list questions and propose minimal default assumptions labeled clearly.
- No scope creep. Build only what is specified for the current phase and feature.
- Proposed decisions in the master blueprint (sections 106 to 122, ADR-0038 to ADR-0053) are not accepted until their stated tests, owners, and release gates are satisfied.

### Framework binding

- Framework: `nebula-agents` pinned at commit `45c74111d7568f82ec0d806151d12e867f3883dd` (2026-12-27). Advance the pin deliberately, in step with `.github/workflows/ci-gates.yml`, and record the new commit here.
- Session setup: export `NEBULA_PRODUCT_ROOT=<absolute path to this repo>` before running any framework script. The framework default points at the CRM repo, not this one.
- Layout convention: `engine/`, `experience/`, `neuron/` runtime roots (section 2.3). Path-class extensions for the additional roots are declared in section 2.4 and registered in `operations/evidence/README.md` at init.
- Local guidance: [agent instructions](../docs/agent-instructions.md) and [plan review checklist](../docs/plan-review-checklist.md), declared in `../.nebula-project.yaml`, supplement this blueprint without changing its authority.
- Extension rollout: complete. The pinned revision carries `agents/scripts/project_checks.py` and `agents/scripts/project_context.py`, so the checks declared in `../.nebula-project.yaml` execute at the framework's `plan-review` extension point; see [adoption status](../docs/framework-adoption.md).

### Tracker Governance (Mandatory)

Planning trackers must stay in sync at all times. Treat stale tracker state as a process defect.

- Governance contract: `features/TRACKER-GOVERNANCE.md`
- `features/REGISTRY.md`, `features/ROADMAP.md`, and the `knowledge-graph/` projections are compiled from `kg-source/**` shards by `scripts/kg/compile.py`; never hand-edit generated regions.
- Run the framework tracker and story validators against this repo before declaring any planning or feature gate complete.

---

## 1) Product Context

### 1.1 What we're building

Name: Nebula Insurance Brain

Domain: Commercial Property & Casualty insurance enterprise knowledge (policies, endorsements, loss runs, claims, submissions, broker and account relationships).

Purpose: Ingest enterprise information once at the content level, preserve evidence, represent what sources claim, resolve claims into a governed bitemporal canonical world model with versioned ontology and mandatory provenance, and expose that knowledge through 360 views, search, graph traversal, APIs, agents, and conversation while learning from every interaction under governance (master blueprint sections 0 to 2).

What it is not: a document archive, a vector database, a chat-with-PDF system, or a static knowledge graph (section 2).

### 1.2 Target users

Baseline derived from the master blueprint surfaces (sections 64 to 75); Phase A refines these into personas per feature.

- Insurance knowledge workers (underwriters, account and claims analysts) using Entity 360, Document 360, search, and contextual chat (sections 70 to 72)
- Human reviewers adjudicating low-confidence or corrected extractions in the Nebula Review Panel (sections 75, 111, 125)
- Ontology, profile, and knowledge-governance stewards approving promotions and releases (sections 42, 112; the workbenches are v0.2)
- Agents and integrations consuming the semantic API and MCP under verified principals and bounded delegation (sections 64, 68, 69)
- Platform operators and security administrators managing tenancy, principals, policy releases, and retention (sections 65, 66, 110)

External users (brokers or MGAs) are not in v0.1 scope unless a feature explicitly states otherwise.

### 1.3 Core entities (baseline)

Semantic kernel (sections 12 to 18, 78):

- Tenant, Workspace, KnowledgeBase (structural tenancy)
- Principal, Membership, Role, Permission, ResourceScope
- SourceDocument, DocumentVersion, ContentArtifact, ContentBlock, ContentTable
- DocumentProfile, ExtractionProfile, SemanticInterpretationRun, InterpretationBasis
- Assertion, AssertionValue, AssertionRelationship, AssertionEvidence
- Entity, EntityType, EntityAlias
- FactSlot, FactSlotQualifier, CanonicalFactVersion, CanonicalRelationshipVersion, CanonicalFactChange
- Derivation, DerivationInput
- GuidelineRuleVersion, AssessmentRecord (F0065 bounded v0.1B assessment; proposed contract in its feature folder)
- ReviewItem, ReviewBatch, ReviewDecision, EvidenceLocator
- LearningCandidate, LearningEvidence, KnowledgeGap
- Conversation, ConversationTurn, ConversationContext, ConversationKnowledgeArtifact
- AuditEvent, OutboxEvent

Insurance core for the v0.1 GL slice (sections 23, 24, 86):

- Account, Insured, Policy, PolicyTerm, Endorsement
- Coverage (CGL), CoverageForm, CoverageTrigger, Limit (EachOccurrence, GeneralAggregate, ProductsCompletedOperationsAggregate), Deductible/Retention

### 1.4 Critical workflows (baseline)

Ingestion and interpretation: Source Document → Docling conversion → Persisted Content Artifact → Classify → Direct-baseline extraction with compiled profile → Assertions → Confidence/Review Policy → Deterministic Entity Resolution → Canonical Commit → FactSlots + Bitemporal Facts → Entity 360 (section 86)
Guideline assessment (v0.1B, F0065): accepted qualified facts + selected reviewed rule release + explicit time/snapshot → deterministic comparison → immutable assessment with exact lineage → authorized Entity 360 explanation (master blueprint section 124).
Human review: Assertion → ReviewItem → Nebula Review Panel → reviewer decision → ReviewDecision → corrected assertion or canonical commit → Golden Corpus (sections 75, 85, 125)
Endorsement supersession: Original fact → Endorsement (valid-time effective, recorded-time received) → superseded canonical version with both timelines queryable (sections 14 to 16, 87)
Knowledge promotion (v0.2): Conversation or learning candidate → validate and score → retain, review, or promote (sections 30 to 44)

Non-negotiables:

- Every document version is physically parsed once; reinterpretation never re-parses (ADR-0003, ADR-0016).
- No authoritative fact without evidence or derivation lineage (ADR-0010); corrections append and never rewrite evidence (ADR-0037).
- Canonical facts are fully bitemporal with database-level overlap integrity (ADR-0007, ADR-0008).
- Authorization is enforced during retrieval, commit, evidence access, graph traversal, and MCP, never after (section 66).
- Every canonical commit, review decision, and authorization decision is audited (sections 66, 89).

---

## 2) Technology and Platform (baseline decisions)

Locked unless changed by an accepted ADR (master blueprint section 3).

### 2.1 Stack

- Backend: Python 3.13+, FastAPI, Pydantic v2, SQLAlchemy 2, asyncpg, Alembic, uv; Temporal Python SDK from v0.3
- Data platform: PostgreSQL (authoritative) with JSONB, range and multirange types with btree_gist, full-text search, pgvector (retrieval projection), Apache AGE (graph projection); Qdrant optional and deferred (ADR-0033)
- Content artifacts: provider-neutral `ContentArtifactStore` port over an object-store port; v0.1 implements `LocalFilesystemObjectStore` using committed `config/local.yaml` and ignored `./content/` runtime state; S3, Azure Blob, GCS, and other adapters are future composition-root implementations (ADR-0059)
- Direct specialist dependency: Docling converts documents into the persisted native bundle; the bounded direct-baseline client (ADR-0055) extracts from saved content under the ADR-0074 execution controls. [ADR-0060](architecture/decisions/ADR-0060-docling-graph-document-pipeline-orchestration.md), which proposed Docling-Graph coordination, was **Rejected** on 2026-11-08 after Graph dense failed F0005 live qualification. Native evidence review remains governed by ADR-0057; `pdf.js` and `fflate` are rendering libraries in `experience/`.
- Frontend: React, TypeScript, Vite, React Router, TanStack Query, Zustand, React Hook Form, AJV with JSON Schema 2020-12, shadcn/ui, Tailwind CSS, TanStack Table, Cytoscape.js (v0.2), react-i18next
- AuthN: authentik OIDC. AuthZ: native Casbin adapter behind an AuthorizationService with typed resource scopes. Session transport: same-origin BFF with an opaque HttpOnly session cookie and server-held tokens (ADR-0051 decision recorded 2026-11-08; runtime choices in ADR-0082, both Accepted 2026-11-29 after F0021-S0009 proved master blueprint section 121.2 items 8 and 9)
- Semantic interchange: JSON Schema 2020-12, JSON-LD, RDF and N-Triples, OWL, RDFS, SKOS, OKF, YAML, JSONL (authoring and interchange only, never runtime truth)
- Local configuration: non-secret runtime defaults are committed under `config/`; local content storage must not require exported environment variables or a `.env` file. Secrets are never committed and are introduced only when a deployment integration requires them.
- Deploy: Docker + docker-compose for local development; the production host is an open decision (section 117.1). Clarification decisions recorded at F0001 G1 (2026-09-06): PostgreSQL 18 is the pinned major for the pgvector and Apache AGE build (fallback 17 only on build failure); the review surface is the native Nebula Review Panel (ADR-0057, 2026-09-08); the F0001 proofs use `microsoft/Phi-4-mini-instruct` served by vLLM as an OpenAI-compatible service on the host GPU (the local profile the CRM validated in nebula-insurance-crm ADR-035; 4,096-token context, bearer auth, no prompt persistence) and run in local Docker Compose. F0001-S0002/S0006 pinned and twice-verified the exact local host image: `brain-postgres:18-pgvector-age` (PostgreSQL 18, `postgres:18.0-trixie` base — server measured at 18.6, a documented in-place base-tag drift, `docker/DEPENDENCY-MATRIX.md`), pgvector v0.8.6, Apache AGE `PG18/v1.8.0-rc0`, `btree_gist` from contrib; `\dx` and `docker exec ... psql` both re-confirmed this live at S0006 with no regression across two `down -v`/`up -d` cycles. The model-provider data policy proven at S0003/S0006: the inference service is self-hosted (no third-party model API), receives chunk text only — never a user token, principal id, or tenant identifier — and persists no prompt data. The production host itself (beyond local Docker Compose) remains open, owned by F0026 (section 117.1 item 3, partially answered — see section 4.8)
- Testing: pytest for `engine/` and `neuron/` (unit, integration, evaluation against the Golden Corpus). Frontend testing confirmed at F0021 Phase B (ADR-0082 D12): Vitest with Testing Library, and Playwright with `@axe-core/playwright` for end-to-end, real-browser and accessibility proof. The F0021 shell also confirms React Router 7, TanStack Query 5, Zustand 5 (memory only), Tailwind CSS 4 with shadcn/ui, and react-i18next. Cross-cutting scans per the framework evidence contract (dependency, secrets, SAST, DAST)

### 2.2 Contract locations

- OpenAPI: `api/brain-api.yaml` (semantic API, section 68). MCP tool surface documented in `api/brain-mcp.yaml` (section 69)
- Design-time shared JSON Schemas: `schemas/` under this planning tree. Runtime canonical and generated schemas live in the repository root `schemas/` tree (ADR-0013)
- Python package prefix: `brain_` (for example `brain_domain`, `brain_extraction`). Distribution directories keep the hyphenated `brain-*` names from master blueprint section 77

### 2.3 Repository layout and role ownership

Three runtime roots follow the framework convention; master blueprint section 77 holds the full tree.

| Root | Contents | Owning role | Notes |
|------|----------|-------------|-------|
| `engine/` | FastAPI API, worker, and the semantic kernel packages: domain, persistence, content, schema, ontology, graph, temporal, process, provenance, resolution (deterministic), search, decisions, governance, review, security; Alembic migrations; backend tests | backend-developer | Business logic and canonical truth live here |
| `neuron/` | AI and semantic runtime packages: ingestion (bundle publication and checkpoint callback), extraction (pipeline-neutral port, direct-baseline adapter, and evidence mapping), interpretation, reasoning, conversation, learning, evolution, agent-tools (MCP); AI tests | ai-engineer | Proposes assertions and candidates; never writes canonical truth directly (ADR-0001, section 64) |
| `experience/` | React web app: 360 views, search, evidence, chat, graph explorer | frontend-developer | Semantic-first; chat is one modality (ADR-0036) |
| `ontology/`, `profiles/`, `schemas/`, `knowledge-packs/` | Authored ontology modules, document and extraction profiles, runtime JSON Schemas, OKF packs | architect (design), backend-developer (compiler and runtime loading) | Versioned, modular, compiled into normalized runtime structures (ADR-0011, ADR-0012) |
| `golden-corpus/` | Version-controlled regression fixtures exported from Nebula review decisions | quality-engineer | Section 96; frozen holdout rules in section 115.1 |
| `scripts/kg/` | Product-owned knowledge-graph toolchain | architect | Copied from the framework; `scripts/kg/mcp_server.py` exposes it over MCP to any harness |

Boundary rules:

- Shared semantics (entities, FactSlots, ontology, schemas, policies) change only through the architect and kg-source shards.
- `neuron/` writes assertions, candidates, and review items through engine commit services under the acting principal; it has no direct canonical SQL write path (sections 64, 69).
- Frontend consumes contracts from `api/` and `schemas/`; it never embeds business rules.

### 2.4 Path-class extensions (register at init)

The framework defaults cover `engine/**` and `experience/**`. Register these additive extensions in `operations/evidence/README.md`:

| Path class (glob) | Forces |
|-------------------|--------|
| `neuron/**` excluding test-only subtrees | `runtime_bearing = true` |
| `neuron/**/migrations/**` | `runtime_bearing = true` and `deployment_config_changed = true` |
| `ontology/**`, `profiles/**`, `schemas/**`, `knowledge-packs/**` | `runtime_bearing = true` |
| `golden-corpus/**` | `runtime_bearing = true` |
| `**/brain_security/**`, `**/brain-security/**`, `**/auth/**`, `**/authz/**`, `**/identity/**`, `**/principals/**` | `security_sensitive_scope = true` (Python paths are lowercase; the framework defaults match capitalized names only) |

Architecture constraints:

- Clean architecture inside `engine/`: domain → application → infrastructure → api; application depends on repository interfaces.
- Canonical commit is transactional with audit and outbox in one boundary; projections (AGE, pgvector, FTS) are rebuildable and never authoritative (ADR-0002, ADR-0022, ADR-0023, proposed ADR-0041).
- Assertions, review decisions, audit events, and canonical fact versions are append-only.
- Tenant and knowledge-base identifiers are structural on every authoritative row (ADR-0030).
- API error contract must be consistent across all services (ProblemDetails pattern; confirm in Phase B).

---

## 3) Phase A — Product Manager Spec

Status: epic inventory established; personas, stories, and screens are authored per feature by the plan action.

### 3.1 Vision & Non-goals

Vision: master blueprint sections 0 and 103. Non-goals: section 2 and the v0.1 exclusions in section 89.

### 3.2 Personas

Derived per feature from section 1.2 of this document; persona files land in `examples/personas/` and feature PRDs.

Engineering personas established by F0001 Phase A (2026-09-06):

- Dana the Platform Engineer — `examples/personas/platform-engineer.md`
- Mateo the Document Intelligence Engineer — `examples/personas/document-intelligence-engineer.md`
- Ingrid the Persistence Engineer — `examples/personas/persistence-engineer.md`
- Rosa the Business Reviewer — `examples/personas/business-reviewer.md`

End-user personas established by F0065 Phase A (2026-09-07), ahead of F0021 to F0023, because F0065 was
planned first and its stories are written against them:

- Priya the GL Underwriter — `examples/personas/gl-underwriter.md`
- Sameer the Domain Steward — `examples/personas/domain-steward.md`

Remaining end-user personas (analysts, and any further steward or governance roles) are authored with the
first user-facing features, F0021 to F0023.

F0021 Phase A (2026-11-27) adds Noor the Security Administrator — `examples/personas/security-administrator.md` — and reuses Rosa, Priya and Dana.

### 3.3 Epics & Features

The runtime epic inventory is the master blueprint section 95 roadmap (original F0001 to F0063, plus F0065–F0068), sequenced per sections 115.3, 124 and 127. F0064 tracks repository tooling separately. The authoritative registry is `features/REGISTRY.md` and the sequencing view is `features/ROADMAP.md`, both generated from `kg-source/features/**`. The original 63 runtime features retain their identifiers and stages. F0065 adds a bounded neurosymbolic assessment in v0.1B under the user-authorized 2026-09-07 amendment; its draft architecture remains subject to proof and review. F0066 adds open-statement extraction and signature alignment in v0.2B under ADR-0063, accepted as direction on 2026-09-25. F0067 adds the read-only Graph Observatory in v0.2B under proposed ADR-0071 and ADR-0072 (2026-10-13); its trace contract is carried into F0016, F0021, F0034, F0036 to F0038, F0040 to F0042, F0045 and F0058 first. F0068 reserves conditional spectral/heat retrieval experiments at v0.4+ after the measured F0035/F0036 baseline (2026-11-06); it adds no baseline dependency or runtime activation. Story links are appended by the plan action as each feature is planned.

**Completed**

- [F0001 — Repository and engineering foundation](features/archive/F0001-repository-and-engineering-foundation/README.md) - Done and archived 2026-09-11; remediation evidence refreshed 2026-09-12
- [F0002 — Tenancy-aware domain kernel + verified stable principal and scope contracts](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/README.md) - Done and archived 2026-09-28 (feature run 2026-09-27-bb7c8d1d; six stories; ADR-0061/0062 accepted for the bounded F0002 scope)
  - [F0002-S0001](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0001-structural-tenancy-and-entity-identity.md) - Done
  - [F0002-S0002](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0002-verified-stable-principal-resolution.md) - Done
  - [F0002-S0003](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0003-current-membership-and-request-scope.md) - Done
  - [F0002-S0004](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0004-conjunctive-resource-authorization.md) - Done
  - [F0002-S0005](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0005-bounded-delegation-and-service-authority.md) - Done
  - [F0002-S0006](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/F0002-S0006-audit-and-consumer-contract-proof.md) - Done
- [F0003 — PostgreSQL persistence](features/archive/F0003-postgresql-persistence/README.md) - Done and archived 2026-10-04 (feature run 2026-10-03-57d14a51; four stories verified; PostgreSQL upgrade and acceptance evidence passed; all five required roles signed off)
  - [F0003-S0001](features/archive/F0003-postgresql-persistence/F0003-S0001-persistence-inventory-and-ownership.md) - Done
  - [F0003-S0002](features/archive/F0003-postgresql-persistence/F0003-S0002-persisted-ownership-and-reference-integrity.md) - Done
  - [F0003-S0003](features/archive/F0003-postgresql-persistence/F0003-S0003-temporal-and-transaction-integrity.md) - Done
  - [F0003-S0004](features/archive/F0003-postgresql-persistence/F0003-S0004-safe-schema-evolution.md) - Done
- [F0004 — Content artifact model](features/archive/F0004-content-artifact-model/README.md) - Done (four stories; feature run 2026-10-17-8a6cc79f; G4 approved 2026-10-21)
  - [F0004-S0001](features/archive/F0004-content-artifact-model/F0004-S0001-publish-and-reuse-content-bundle.md) - Done
  - [F0004-S0002](features/archive/F0004-content-artifact-model/F0004-S0002-content-structure-and-text-origin.md) - Done
  - [F0004-S0003](features/archive/F0004-content-artifact-model/F0004-S0003-document-date-provenance.md) - Done
  - [F0004-S0004](features/archive/F0004-content-artifact-model/F0004-S0004-authorized-consumers-and-compatibility.md) - Done
- [F0005 — One-time document ingestion](features/archive/F0005-one-time-docling-ingestion/README.md) - Done / Archived (2026-10-28; feature run `2026-10-25-4020923b`; Graph dense rejected, direct-baseline stays default)
  - [F0005-S0001](features/archive/F0005-one-time-docling-ingestion/F0005-S0001-pin-and-process-source-documents.md) — Done
  - [F0005-S0002](features/archive/F0005-one-time-docling-ingestion/F0005-S0002-persist-artifacts-and-recover-jobs.md) — Done
  - [F0005-S0003](features/archive/F0005-one-time-docling-ingestion/F0005-S0003-reinterpret-saved-json-and-map-evidence.md) — Done
  - [F0005-S0004](features/archive/F0005-one-time-docling-ingestion/F0005-S0004-evaluate-and-activate-proven-pipeline.md) — Done — evaluated and rejected (S0004-AC7)
  - [F0005-S0005](features/archive/F0005-one-time-docling-ingestion/F0005-S0005-qualify-text-origin-and-enable-v2-publication.md) — Done
- [F0006 — Assertion plane + origin + interpretation basis](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/README.md) - Done / Archived (2026-11-05; feature run `2026-11-02-5a00b0ff`; SEC-01 trusted-local-fixture mitigation accepted)
  - [F0006-S0001](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0001-preserve-typed-source-claims.md) — Done
  - [F0006-S0002](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0002-retain-open-statements-and-version-contracts.md) — Done
  - [F0006-S0003](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0003-check-structural-admission-and-evidence.md) — Done
  - [F0006-S0004](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0004-guard-mood-and-described-evidence.md) — Done
  - [F0006-S0005](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/F0006-S0005-preserve-existing-consumer-boundaries.md) — Done
- [F0007 — FactSlot model](features/archive/F0007-factslot-model/README.md) - Done / Archived after approved remediation (2026-11-10; current feature run `2026-11-09-81798e61`)
  - [F0007-S0001](features/archive/F0007-factslot-model/F0007-S0001-resolve-stable-factslot-identity.md) — Done
  - [F0007-S0002](features/archive/F0007-factslot-model/F0007-S0002-distinguish-single-multi-and-relationship-slots.md) — Done
  - [F0007-S0003](features/archive/F0007-factslot-model/F0007-S0003-carry-information-state-separately-from-value.md) — Done
  - [F0007-S0004](features/archive/F0007-factslot-model/F0007-S0004-type-money-and-identifiers.md) — Done
  - [F0007-S0005](features/archive/F0007-factslot-model/F0007-S0005-define-name-factslots.md) — Done
  - [F0007-S0006](features/archive/F0007-factslot-model/F0007-S0006-preserve-pilot-slots-and-ownership.md) — Done
- [F0008 — Bitemporal canonical facts](features/archive/F0008-bitemporal-canonical-facts/README.md) - Done / Archived (implemented in feature run `2026-11-17-1a4ae2f0`, remediated in `2026-11-18-bce4909b` and `2026-11-19-8cfcd0ff`; planned in plan run `2026-11-16-208a1193`; seven stories [S0001](features/archive/F0008-bitemporal-canonical-facts/F0008-S0001-record-valid-time-precision-and-zone.md)–[S0007](features/archive/F0008-bitemporal-canonical-facts/F0008-S0007-preserve-pilot-versions-through-migration.md), 46 ACs; Phase B approved 2026-11-17)
- [F0011 — JSON Schema contract system](features/archive/F0011-json-schema-contract-system/README.md) - Done / Archived 2026-11-23 (planned in plan run `2026-11-20-ccb1bd39`, reviewed in `2026-11-21-b4cd07e4`; implemented in feature run `2026-11-22-885e8734`; ADR-0079 Proposed, proofs met)
  - [F0011-S0001](features/archive/F0011-json-schema-contract-system/F0011-S0001-resolve-versioned-offline-contracts.md) — Done
  - [F0011-S0002](features/archive/F0011-json-schema-contract-system/F0011-S0002-validate-information-state-and-scoped-absence.md) — Done
  - [F0011-S0003](features/archive/F0011-json-schema-contract-system/F0011-S0003-validate-qualified-money-and-scoped-identifiers.md) — Done
  - [F0011-S0004](features/archive/F0011-json-schema-contract-system/F0011-S0004-prove-cross-language-contract-conformance.md) — Done
  - [F0011-S0005](features/archive/F0011-json-schema-contract-system/F0011-S0005-preserve-existing-consumer-contracts.md) — Done
  - [F0011-S0006](features/archive/F0011-json-schema-contract-system/F0011-S0006-verify-reproducible-contract-delivery.md) — Done
- [F0009 — Provenance + human-correction lineage](features/archive/F0009-provenance-and-human-correction-lineage/README.md) - Done / Archived 2026-11-25 (planned in plan run `2026-11-24-bfdbbf04`, reworked in `2026-11-24-c32acf46`, reviewed in `2026-11-24-2af6f972`; implemented in feature run `2026-11-24-08701e37`; migration 0016; ADR-0080 Proposed, proofs met)
  - [F0009-S0001](features/archive/F0009-provenance-and-human-correction-lineage/F0009-S0001-reconstruct-source-provenance.md) — Done
  - [F0009-S0002](features/archive/F0009-provenance-and-human-correction-lineage/F0009-S0002-append-auditable-human-corrections.md) — Done
  - [F0009-S0003](features/archive/F0009-provenance-and-human-correction-lineage/F0009-S0003-trace-temporal-version-lineage.md) — Done
  - [F0009-S0004](features/archive/F0009-provenance-and-human-correction-lineage/F0009-S0004-enforce-current-authority-across-lineage.md) — Done
  - [F0009-S0005](features/archive/F0009-provenance-and-human-correction-lineage/F0009-S0005-reserve-learning-candidate-reference.md) — Done
  - [F0009-S0006](features/archive/F0009-provenance-and-human-correction-lineage/F0009-S0006-prove-compatible-lineage-delivery.md) — Done

**Repository tooling (Completed)**

- [F0064 — Repository instructions and planning-check adoption](features/archive/F0064-repository-instructions-and-planning-check-adoption/README.md) - Done / Archived 2026-11-14 (tooling delivered 2026-09-07; plan run `2026-11-10-819c4124`; feature run `2026-11-14-3325803a`)
  - [F0064-S0001](features/archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0001-declare-product-manifest.md) — Done
  - [F0064-S0002](features/archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0002-provide-agent-instructions-and-review-checklist.md) — Done
  - [F0064-S0003](features/archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0003-validate-plan-readiness-structure.md) — Done
  - [F0064-S0004](features/archive/F0064-repository-instructions-and-planning-check-adoption/F0064-S0004-enforce-checks-in-ci-and-document-setup.md) — Done
- [F0012 — Foundation ontology](features/archive/F0012-foundation-ontology/README.md) - Done / Archived 2026-11-26 (planned in plan run `2026-11-25-120320e9`; implemented in feature run `2026-11-26-54387a08`; migration 0017; ADR-0081 Proposed, proofs met)
  - [F0012-S0001](features/archive/F0012-foundation-ontology/F0012-S0001-validate-foundation-module-authoring.md) — Done
  - [F0012-S0002](features/archive/F0012-foundation-ontology/F0012-S0002-assign-stable-term-identities.md) — Done
  - [F0012-S0003](features/archive/F0012-foundation-ontology/F0012-S0003-model-parties-accounts-and-scoped-roles.md) — Done
  - [F0012-S0004](features/archive/F0012-foundation-ontology/F0012-S0004-compile-and-install-immutable-releases.md) — Done
  - [F0012-S0005](features/archive/F0012-foundation-ontology/F0012-S0005-register-predicates-and-activate-temporal-kinds.md) — Done
  - [F0012-S0006](features/archive/F0012-foundation-ontology/F0012-S0006-gate-activation-with-impact-report.md) — Done
  - [F0012-S0007](features/archive/F0012-foundation-ontology/F0012-S0007-prove-reproducible-release-delivery.md) — Done
- [F0010 — Change/retraction semantics](features/archive/F0010-change-and-retraction-semantics/README.md) - Done / Archived 2026-11-30 (planned in plan run `2026-11-29-010bdb00`; implemented in feature run `2026-11-30-119eb5ab`; migration 0019; remediation `2026-12-07-f3dec3e8` approved 2026-12-07; ADR-0083 Accepted 2026-12-07)
  - [F0010-S0001 — Define governed change reasons](features/archive/F0010-change-and-retraction-semantics/F0010-S0001-define-governed-change-reasons.md) — Done
  - [F0010-S0002 — Separate endorsement supersession from erroneous-extraction correction](features/archive/F0010-change-and-retraction-semantics/F0010-S0002-separate-endorsement-supersession-from-correction.md) — Done
  - [F0010-S0003 — Retract wrongly extracted values without rewriting history](features/archive/F0010-change-and-retraction-semantics/F0010-S0003-retract-wrongly-extracted-values.md) — Done
  - [F0010-S0004 — Keep source withdrawal, retraction, revocation and deletion distinct](features/archive/F0010-change-and-retraction-semantics/F0010-S0004-keep-lifecycle-events-distinct.md) — Done
  - [F0010-S0005 — Read change history under current authority](features/archive/F0010-change-and-retraction-semantics/F0010-S0005-read-change-history-under-current-authority.md) — Done
  - [F0010-S0006 — Prove compatible change-semantics delivery](features/archive/F0010-change-and-retraction-semantics/F0010-S0006-prove-compatible-change-semantics-delivery.md) — Done

**v0.1A (remaining — Now: F0015, F0017, F0016; F0014 done 2026-12-19)** — see v0.1B for F0018 (done 2026-12-29), F0020 and F0019 (Now).

- [F0013 — Insurance Core GL ontology](features/archive/F0013-insurance-core-gl-ontology/README.md) - Done / Archived 2026-12-12 (plan run `2026-12-11-f7db6927`; Phase A and Phase B approved 2026-12-12)
  - [F0013-S0001 — Author the insurance-core vocabulary](features/archive/F0013-insurance-core-gl-ontology/F0013-S0001-author-insurance-core-vocabulary.md) — Done
  - [F0013-S0002 — Model policies, terms and product composition](features/archive/F0013-insurance-core-gl-ontology/F0013-S0002-model-policies-terms-and-product-composition.md) — Done
  - [F0013-S0003 — Author GL coverage, forms, triggers and limit bases](features/archive/F0013-insurance-core-gl-ontology/F0013-S0003-author-gl-coverage-forms-triggers-and-bases.md) — Done
  - [F0013-S0004 — Register qualified GL money predicates](features/archive/F0013-insurance-core-gl-ontology/F0013-S0004-register-qualified-gl-money-predicates.md) — Done
  - [F0013-S0005 — Declare GL completeness and expected forms](features/archive/F0013-insurance-core-gl-ontology/F0013-S0005-declare-gl-completeness-and-expected-forms.md) — Done
  - [F0013-S0006 — Compile, install and activate the GL release](features/archive/F0013-insurance-core-gl-ontology/F0013-S0006-compile-install-and-activate-gl-release.md) — Done
  - [F0013-S0007 — Prove GL cases and reproducible delivery](features/archive/F0013-insurance-core-gl-ontology/F0013-S0007-prove-gl-cases-and-reproducible-delivery.md) — Done
- [F0014 — Document Profile model](features/archive/F0014-document-profile-model/README.md) - Done / Archived 2026-12-19 (feature run `2026-12-18-bfac554b`; planned in `2026-12-17-0595a5ba`, reworked in `2026-12-17-7291e063`; 57 ACs; ADR-0085 Accepted)
  - [F0014-S0001 — Author and validate document profiles](features/archive/F0014-document-profile-model/F0014-S0001-author-and-validate-document-profiles.md) — Done
  - [F0014-S0002 — Author vocabulary-only loss-run modules](features/archive/F0014-document-profile-model/F0014-S0002-author-vocabulary-only-loss-run-modules.md) — Done
  - [F0014-S0003 — Release profiles with an exact ontology release](features/archive/F0014-document-profile-model/F0014-S0003-release-profiles-with-an-exact-ontology-release.md) — Done
  - [F0014-S0004 — Declare document classification at intake](features/archive/F0014-document-profile-model/F0014-S0004-declare-document-classification-at-intake.md) — Done
  - [F0014-S0005 — Select one released profile before extraction](features/archive/F0014-document-profile-model/F0014-S0005-select-one-released-profile-before-extraction.md) — Done
  - [F0014-S0006 — Record expected versus received package components](features/archive/F0014-document-profile-model/F0014-S0006-record-expected-versus-received-package-components.md) — Done
  - [F0014-S0007 — Read profile selection and package completeness](features/archive/F0014-document-profile-model/F0014-S0007-read-profile-selection-and-package-completeness.md) — Done
  - [F0014-S0008 — Prove profile cases and reproducible delivery](features/archive/F0014-document-profile-model/F0014-S0008-prove-profile-cases-and-reproducible-delivery.md) — Done
- [F0015 — Extraction Profile compiler](features/F0015-extraction-profile-compiler/README.md) - Planned
  - [F0015-S0001 — Author and validate extraction profiles](features/F0015-extraction-profile-compiler/F0015-S0001-author-and-validate-extraction-profiles.md)
  - [F0015-S0002 — Compile profiles into reproducible artifacts](features/F0015-extraction-profile-compiler/F0015-S0002-compile-profiles-into-reproducible-artifacts.md)
  - [F0015-S0003 — Release the GL extraction profiles](features/F0015-extraction-profile-compiler/F0015-S0003-release-gl-extraction-profiles.md)
  - [F0015-S0004 — Map extracted values to typed answers](features/F0015-extraction-profile-compiler/F0015-S0004-map-extracted-values-to-typed-answers.md)
  - [F0015-S0005 — Budget and split long documents](features/F0015-extraction-profile-compiler/F0015-S0005-budget-and-split-long-documents.md)
  - [F0015-S0006 — Run compiled profiles through one extraction port](features/F0015-extraction-profile-compiler/F0015-S0006-run-compiled-profiles-through-one-port.md)
  - [F0015-S0007 — Measure the profiles and hand off to F0016](features/F0015-extraction-profile-compiler/F0015-S0007-measure-profiles-and-hand-off-to-f0016.md)
- [F0016 — Semantic interpretation runs](features/F0016-semantic-interpretation-runs/README.md) - Planned
- [F0017 — Deterministic entity resolution](features/F0017-deterministic-entity-resolution/README.md) - Planned

**v0.1B (F0018 done 2026-12-29; Now: F0020, F0019; Next: F0022, F0023, F0065; rest Later — 2026-12-29 roadmap review)**

- [F0018 — Canonical commit service + action authorization and policy-version audit](features/archive/F0018-canonical-commit-service-and-action-authorization/README.md) - Done / Archived 2026-12-29 (feature run `2026-12-28-90eafada`; planned in `2026-12-27-ac7e0cbd`, reworked in `2026-12-28-1668e166` and `2026-12-28-75fa138e`; 70 ACs; ADR-0086 Accepted 2026-12-29)
  - [F0018-S0001 — Release and apply source-authority policy](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0001-release-and-apply-source-authority-policy.md) — Done
  - [F0018-S0002 — Enforce current authority at canonical commit](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0002-enforce-current-authority-at-canonical-commit.md) — Done
  - [F0018-S0003 — Revalidate reviewed proposals before acceptance](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0003-revalidate-reviewed-proposals-before-acceptance.md) — Done
  - [F0018-S0004 — Persist refusal reasons and review referrals](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0004-persist-refusal-reasons-and-review-referrals.md) — Done
  - [F0018-S0005 — Commit atomically under retry and concurrency](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0005-commit-atomically-under-retry-and-concurrency.md) — Done
  - [F0018-S0006 — Deliver rebuildable projections from the outbox](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0006-deliver-rebuildable-projections-from-outbox.md) — Done
  - [F0018-S0007 — Retain exact derivation dependencies](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0007-retain-exact-derivation-dependencies.md) — Done
  - [F0018-S0008 — Record distinct lifecycle events and tombstones](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0008-record-distinct-lifecycle-events-and-tombstones.md) — Done
  - [F0018-S0009 — Enforce database isolation with runtime roles](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0009-enforce-database-isolation-with-runtime-roles.md) — Done
  - [F0018-S0010 — Prove compatible canonical commit delivery](features/archive/F0018-canonical-commit-service-and-action-authorization/F0018-S0010-prove-compatible-canonical-commit-delivery.md) — Done
- [F0019 — Basic endorsement supersession](features/F0019-basic-endorsement-supersession/README.md) - Planned
- [F0020 — Minimal graph/temporal query API](features/F0020-minimal-graph-and-temporal-query-api/README.md) - Planned
- [F0021 — Native React semantic shell + OIDC/session contract and safe re-auth behavior](features/archive/F0021-native-react-semantic-shell-and-oidc-session/README.md) - Done (feature run `2026-11-28-47f4da29`, G0–G8 closed 2026-11-28; archived; ADR-0051 and ADR-0082 Accepted 2026-11-29)
  - [F0021-S0001](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0001-sign-in-through-the-bff-with-an-opaque-session.md) - Done
  - [F0021-S0002](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0002-protect-cookie-authenticated-calls-with-csrf-and-origin-checks.md) - Done
  - [F0021-S0003](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0003-renew-once-and-bound-session-lifetime.md) - Done
  - [F0021-S0004](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0004-re-authenticate-without-losing-work-or-replaying-mutations.md) - Done
  - [F0021-S0005](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0005-log-out-with-upstream-revocation-and-cache-hygiene.md) - Done
  - [F0021-S0006](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0006-show-identity-and-knowledge-base-context-in-the-shell.md) - Done
  - [F0021-S0007](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0007-provide-the-route-seam-and-rehost-the-review-panel.md) - Done
  - [F0021-S0008](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0008-throttle-rejected-credentials.md) - Done
  - [F0021-S0009](features/archive/F0021-native-react-semantic-shell-and-oidc-session/F0021-S0009-prove-session-transport-and-mutation-continuity.md) - Done
- [F0022 — Document 360 + native evidence review panel + parent/classification and reviewer authority](features/F0022-document-360-and-native-evidence-review/README.md) - Planned
- [F0023 — Minimal Entity 360](features/F0023-minimal-entity-360/README.md) - Planned
- [F0065 — Grounded GL guideline assessment](features/F0065-grounded-gl-guideline-assessment/README.md) - Planned (Phase A and B approved 2026-10-29, plan run `2026-10-28-5f9c6d6f`; plan-review `2026-10-30-ff4c758d` H1–H3 need targeted rework before implementation)
  - [F0065-S0001](features/F0065-grounded-gl-guideline-assessment/F0065-S0001-versioned-guideline-rule.md) - Not Started
  - [F0065-S0002](features/F0065-grounded-gl-guideline-assessment/F0065-S0002-evaluate-accepted-facts.md) - Not Started
  - [F0065-S0003](features/F0065-grounded-gl-guideline-assessment/F0065-S0003-preserve-assessment-lineage.md) - Not Started
  - [F0065-S0004](features/F0065-grounded-gl-guideline-assessment/F0065-S0004-temporal-reassessment.md) - Not Started
  - [F0065-S0005](features/F0065-grounded-gl-guideline-assessment/F0065-S0005-explain-assessment-in-entity-360.md) - Not Started
  - [F0065-S0006](features/F0065-grounded-gl-guideline-assessment/F0065-S0006-reproducible-worked-examples.md) - Not Started
- [F0024 — GL vertical slice](features/F0024-gl-vertical-slice/README.md) - Planned
- [F0025 — Endorsement bitemporal slice](features/F0025-endorsement-bitemporal-slice/README.md) - Planned

**v0.1C (Later)**

- [F0069 — Constrained policy question (chat with this policy)](features/F0069-constrained-policy-question/README.md) - Planned (added 2026-11-08)
- [F0026 — v0.1 hardening + Golden Corpus workflow + AuthX negative tests and policy parity](features/F0026-v0-1-hardening-golden-corpus-and-authx-tests/README.md) - Planned

**v0.2A (Later)**

- [F0033 — pgvector retrieval](features/F0033-pgvector-retrieval/README.md) - Planned
- [F0034 — AGE graph projection](features/F0034-age-graph-projection/README.md) - Planned
- [F0035 — Hybrid search + consistent authorized rows/counts/facets/graph scope](features/F0035-hybrid-search-and-authorized-scope/README.md) - Planned
- [F0036 — Evidence-aware retrieval / grounded generation](features/F0036-evidence-aware-retrieval-and-grounded-generation/README.md) - Planned
- [F0037 — Native Semantic Conversation Engine + Onyx-inspired Chat mechanics](features/F0037-native-semantic-conversation-engine/README.md) - Planned
- [F0038 — Chat with Document](features/F0038-chat-with-document/README.md) - Planned
- [F0039 — Chat with Entity](features/F0039-chat-with-entity/README.md) - Planned
- [F0040 — Conversation Graph](features/F0040-conversation-graph/README.md) - Planned
- [F0070 — Role-derived access and decision rights](features/F0070-role-derived-access/README.md) - Planned (added 2026-12-30)
- [F0044 — Expanded Entity 360](features/F0044-expanded-entity-360/README.md) - Planned
- [F0045 — Cytoscape Graph Explorer](features/F0045-cytoscape-graph-explorer/README.md) - Planned
- [F0046 — Semantic API](features/F0046-semantic-api/README.md) - Planned
- [F0047 — Read-only MCP + verified principal, bounded delegation, and evidence access](features/F0047-read-only-mcp-and-bounded-delegation/README.md) - Planned

**v0.2B (Later)**

- [F0027 — Probabilistic entity resolution](features/F0027-probabilistic-entity-resolution/README.md) - Planned
- [F0028 — Conflict and supersession](features/F0028-conflict-and-supersession/README.md) - Planned
- [F0029 — Ontology discovery](features/F0029-ontology-discovery/README.md) - Planned
- [F0030 — Ontology Workbench](features/F0030-ontology-workbench/README.md) - Planned
- [F0031 — Document/Extraction Profile Workbench](features/F0031-document-and-extraction-profile-workbench/README.md) - Planned
- [F0066 — Open-statement extraction + signature alignment](features/F0066-open-statement-extraction-and-signature-alignment/README.md) - Planned (added 2026-09-25, ADR-0063)
- [F0032 — Knowledge Evolution Engine](features/F0032-knowledge-evolution-engine/README.md) - Planned
- [F0041 — Learning Plane](features/F0041-learning-plane/README.md) - Planned
- [F0042 — Knowledge promotion/governance](features/F0042-knowledge-promotion-and-governance/README.md) - Planned
- [F0043 — Generalized review queues / governance](features/F0043-generalized-review-queues-and-governance/README.md) - Planned
- [F0067 — Graph Observatory](features/F0067-graph-observatory/README.md) - Planned (added 2026-10-13, ADR-0071/ADR-0072)

**v0.3 (Later)**

- [F0048 — Process domain model](features/F0048-process-domain-model/README.md) - Planned
- [F0049 — Canonical Transition Service](features/F0049-canonical-transition-service/README.md) - Planned
- [F0050 — Temporal.io](features/F0050-temporal-io/README.md) - Planned
- [F0051 — Process Workbench](features/F0051-process-workbench/README.md) - Planned
- [F0052 — Normative constraints](features/F0052-normative-constraints/README.md) - Planned
- [F0053 — Hypothetical scenarios](features/F0053-hypothetical-scenarios/README.md) - Planned
- [F0054 — Process reconciliation](features/F0054-process-reconciliation/README.md) - Planned

**v0.4+ (Later)**

- [F0055 — Native reasoning](features/F0055-native-reasoning/README.md) - Planned
- [F0056 — Derived dependency invalidation](features/F0056-derived-dependency-invalidation/README.md) - Planned
- [F0057 — Decision ledger](features/F0057-decision-ledger/README.md) - Planned
- [F0058 — Historical decision replay](features/F0058-historical-decision-replay/README.md) - Planned
- [F0059 — Execution gate](features/F0059-execution-gate/README.md) - Planned
- [F0060 — Reasoning-pattern governance](features/F0060-reasoning-pattern-governance/README.md) - Planned
- [F0061 — Advanced retrieval](features/F0061-advanced-retrieval/README.md) - Planned
- [F0062 — Advanced reasoners](features/F0062-advanced-reasoners/README.md) - Planned
- [F0063 — Future DSL](features/F0063-future-dsl/README.md) - Planned
- [F0068 — Spectral graph retrieval experiments](features/F0068-spectral-graph-retrieval-experiments/README.md) - Planned; conditional v0.4+, after baseline measurement

### 3.4 MVP User Stories

Authored per feature in `features/F####-{slug}/F####-S####-{slug}.md`. The v0.1 acceptance questions in sections 86 and 87 are the minimum story set for F0024 and F0025. F0001 carries seven stories: toolchain skeleton, local containers and dependency matrix, the four section 115.4 proofs, and contract settlement (see section 3.3).

### 3.4.1 Examples as acceptance artifacts

Every new or changed semantic concept needs a definition, worked example, boundary case, and owning feature/story/contract links. Start with [EX-GL-001](examples/neurosymbolic-gl/README.md) and the [coverage map](examples/README.md). Structured examples validate against declared local schemas; runtime stories must later reproduce observed outcomes. Synthetic examples, observed proof evidence, and independent frozen evaluation data remain explicitly distinguished. F0065 carries six unstarted stories; its drafted examples do not constitute runtime delivery.

### 3.5 Screen Specifications

Minimal Entity 360 and Document 360 (sections 70, 71) and the constrained chat surface (section 72) are the v0.1 screens; specs land in `screens/` during Phase A of their features. F0065 S0005 extends Entity 360 with the bounded guideline assessment panel specified in its PRD; it introduces no standalone workbench.

---

## 4) Phase B — Architect Spec

Status: the architecture baseline exists in the master blueprint; each subsection below summarizes it and points to the authoritative sections. Per-feature Phase B produces assembly plans, contract files, and ADR confirmations.

Ontology prerequisite amendment: read the [planning handoff](architecture/ontology-planning-handoff.md) before planning F0012/F0013/F0015. It records release identities, constraint execution, missingness, dependency links, and deferred F0030/F0062 work. The six affected features have planning-only KG mappings so lookup exposes their context; PRDs, stories, assembly plans and Phase A/B approvals remain pending, and ADR-0045 stays Proposed.

### 4.1 Service Boundaries

Eight architectural planes (section 4) implemented as a modular monolith across `engine/` (semantic kernel, commit services, governance, review, search, security), `neuron/` (interpretation, conversation, learning, agent tools), and `experience/` (native semantic UX, including the Review Panel), with Docling, the direct-baseline vLLM client, PostgreSQL extensions, and (from v0.3) Temporal as engines around the semantic core (ADR-0001 as amended by ADR-0057, sections 100 and 125; Docling-Graph was rejected with ADR-0060 on 2026-11-08, section 126). Engine packages as built through F0008 are listed in master blueprint section 77; the container topology is unchanged (`architecture/c4-container.md`). The deployable topology and dependency matrix are a P0 pre-build requirement (section 106.2).

### 4.2 Data Model

PostgreSQL is authoritative (ADR-0002). Kernel entities: Tenant, Workspace, KnowledgeBase, Principal, SourceDocument, DocumentVersion, ContentArtifact, ContentBlock, DocumentProfile, ExtractionProfile, SemanticInterpretationRun, Assertion, Entity, FactSlot, CanonicalFactVersion, CanonicalRelationshipVersion (a logical name: RELATIONSHIP FactSlot versions live in `canonical_fact_version`, ADR-0078), Derivation, ReviewItem, ReviewDecision, LearningCandidate, Conversation, AuditEvent, OutboxEvent (definitions in `domain/glossary.md`). Core tables are listed in section 78 and mirrored in `architecture/data-model.md`; AGE labels in section 79; content artifact layout in sections 80 and 81. Every authoritative row carries `tenant_id`, `knowledge_base_id`, and audit fields (`created_at`, `recorded_at`, actor). FactSlot identity (section 13; ADR-0077), bitemporal fact versions (section 14; ADR-0078), and change semantics (section 16) define canonical truth. Deployed schema (migrations 0001–0015) is mapped table by table in master blueprint section 78; F0009 adds migration 0016 (two append-only lineage tables and review-decision guards, section 4.18). F0012 adds migration 0017 (eight append-only ontology release tables and the `ontology_release` access type, section 4.19).

### 4.3 Workflow Rules

Ingestion and interpretation (section 86), the human review round trip (section 75), endorsement supersession (section 87), and knowledge promotion (section 42) are the baseline workflows; every state transition is an append-only canonical commit or review decision. Process semantics and Temporal execution are v0.3 (sections 59 to 62, ADR-0028).

### 4.4 Authorization Model

Verified `(issuer, subject)` mapped to a stable internal principal; typed resource and action policies evaluated through a native Casbin adapter; tenant and knowledge-base membership resolved separately from resource scope; enforcement at API, commit, search, vector, graph, evidence, ontology, conversation context, MCP, and execution gate; user, service, and agent principals distinct with bounded delegation; every authorization decision audited with policy version (sections 66, 118 to 120; ADR-0049/ADR-0050 accepted for the F0001-S0006 boundary and ADR-0061/ADR-0062 for the F0002 scope; ADR-0051 to ADR-0053 Proposed).

### 4.5 API Contracts

Semantic REST API surface in section 68 (`GET` and `POST` over `/entities`, `/assertions`, `/facts`, `/relationships`, `/documents`, `/content`, `/ontology`, `/search`, `/graph`, `/evidence`, `/history`, `/conversations`, `/learning`, `/reviews`), and read-first MCP tools in section 69. OpenAPI lives in `api/brain-api.yaml` and is authored per feature.

### 4.6 Non-Functional Requirements

Performance, availability, scalability, and security targets are proposed gates in sections 114.2 and 115.2 and require baseline measurement and named owners before acceptance: extraction reuse with zero re-parse, evidence fidelity for every citation, temporal integrity under concurrent commits, zero unauthorized content in the isolation suite, ingestion recovery without duplicate effects, timed restore drills, and measured field precision and recall, latency, and cost on the frozen slice. Latency budgets are expressed in milliseconds per surface once measured.

### 4.7 Architecture Artifacts

- `architecture/master-blueprint.md` — full baseline
- `architecture/decisions/` — ADR-0001 to ADR-0079 (master blueprint section 76 carries the reconciled status register; Accepted architecture and Proposed contracts; ADR-0060 (Docling-Graph) was Rejected on 2026-11-08; ADR-0038/0039/0042/0043/0051/0052/0053 have operator decisions recorded (2026-11-08) and stay Proposed until proven; ADR-0063 is accepted as direction and ADR-0064 to ADR-0069 are Proposed, section 4.11; ADR-0070 proposes the account, party and role model, section 4.8; ADR-0071 and ADR-0072 propose the semantic execution trace contract and the read-only Graph Observatory boundary, see `architecture/graph-observatory-design.md`; ADR-0077 is Accepted (F0007); ADR-0078 (the F0008 bitemporal version contract) is Accepted (2026-11-19), section 4.15; ADR-0073 (F0004) and ADR-0075 (F0006) remain Proposed after their features closed, pending the proof gates named in each record; ADR-0079 (F0011 offline schema bundle) is Proposed with its acceptance proofs met in feature run 2026-11-22-885e8734, pending operator acceptance, section 4.16)
- `architecture/data-model.md` — tables, graph labels, artifact layout
- `architecture/SOLUTION-PATTERNS.md` — project conventions (seeded at F0001 Phase B)
- `architecture/c4-context.md`, `architecture/c4-container.md` — C4 L1 and L2 (Mermaid; ASCII companion in ADR-0054)
- `api/brain-api.yaml` — OpenAPI 3.1 (F0001 scope: health, protected reads, webhook, commit)
- `schemas/*.schema.json` — shared JSON Schemas (manifest, interpretation result, review decision, commit request and response, problem details); `semantic-example.schema.json` and `commercial-pc-example.schema.json` are educational fixture contracts, not runtime DTOs; `semantic-execution-trace.schema.json` is a draft contract under proposed ADR-0071, bound at F0036/F0038 Phase B
- `security/policies/` — Casbin model and policy; `security/` — AuthX contract and pending security artifacts
- `testing/evaluation-strategy.md` — Golden Corpus, metrics, regression suites, release gates

### 4.8 Open decisions

Section 117.1 tracks the decisions for implementation and production acceptance: source-authority owner, tenant and knowledge-base identity scope, production host, licensed corpus and reviewers, acceptance thresholds and budgets, retention and deletion behavior. F0001 G1 (2026-09-06) answered the extension build (PostgreSQL 18) and the proof model policy (self-hosted), and ADR-0057 (2026-09-08) settled the review surface. F0005 closed on its rejection branch and ADR-0060 was Rejected on 2026-11-08. The current status of every item is in master blueprint section 117.1 (updated 2026-11-08).

**Time-interpretation dependency for v0.1 (2026-09-25, validate finding P-1):** F0019 and F0025 take endorsement valid time from the template route's typed effective-date field. F0016 stores time mentions and document time context alongside. Resolution from time mentions (ADR-0064, Proposed) replaces the template field only after ADR-0064 passes its proof gates, which F0026 qualifies. v0.1 acceptance does not depend on a Proposed ADR.

**Document-date candidate producer (opened 2026-10-16, F0004 plan-review M-1).** F0004 delivers the append-only document-date service but no runtime caller. No feature yet owns creating CONTENT or SOURCE_METADATA date candidates. F0022 owns the verified human selection decision, which in v0.1 is the only way to select or clear a date. Operator decision (2026-10-23, F0005 plan G1): F0016 owns producing both CONTENT and SOURCE_METADATA candidates; F0005 produces none. Until F0016 delivers, consumers see every document as undated, and F0019/F0025 continue to use the template route's typed effective-date field.

**Retraction versus the information-state guard (opened 2026-11-21, drift review; owner F0010 G1).** The ADR-0078 D8 guard enforces the F0008 G1 operator rule that a `PRESENT` answer closes only to `PRESENT` or `EXPLICIT_NEGATIVE`. It is applied regardless of change reason (`brain_temporal/commit.py`, `_guard`). That protects against a silent later document erasing a known value. It also refuses a reviewed retraction of an erroneous extraction to `NOT_STATED`/`NOT_FOUND`, which section 16 (`RETRACTED_AS_ERRONEOUS_EXTRACTION`) requires.

- **Recommendation (option A):** keep the guard for `SUPERSEDED`. Permit `PRESENT` → `NOT_STATED`/`NOT_FOUND` only for `CORRECTED`/`RETRACTED` commits that carry a review decision (ADR-0044 reviewer authority) and replace the same valid range, so the change is recorded-time only.
- **Rejected alternatives:** closing with no successor, which would make reads return a false `NOT_PROCESSED` and breaks the ADR-0078 D5 insert; and using `EXPLICIT_NEGATIVE`, which fabricates a source statement.
- **Next step:** F0010 decides at plan G1 and records the result as an ADR-0078 D8 amendment, with a reason-aware guard and tests for each reason × state pair. No current caller commits retractions, so nothing is blocked before F0010.

**F0065 assessment inputs versus the shipped F0007/F0008 contracts (opened 2026-11-21, drift review; owner F0065 targeted plan rework).** F0065's approved plan (2026-10-29) predates ADR-0077/0078. Its [assessment contract](features/F0065-grounded-gl-guideline-assessment/assessment-contract.md) is conceptually compatible (missing is `UNKNOWN`, explicit negative is `NOT_APPLICABLE`) but needs three bindings:

1. Map the `fact-answer/v1` states: `PRESENT` is compared, `EXPLICIT_NEGATIVE` gives `NOT_APPLICABLE`, and every other state gives `UNKNOWN` with the state as reason. ADR-0078 D9 validity-unknown reads also give `UNKNOWN`.
2. Take valid-time precision from the ADR-0078 D2 per-bound granularity columns, not from the Proposed ADR-0064.
3. Replace the assumption that a grade-C mention carries no valid time. Under ADR-0078 a `MENTION_C` basis has bounds but cannot close a predecessor, so treat it as `valid_time_imprecise`.

Fold these into the already scheduled targeted rework for plan-review H1–H3 (with F0018/F0020 Phase B). One `plan` run with `FEATURE_MODE=existing` re-approves the contract and S0002/S0004.

**Account identity and account scope (opened 2026-10-09, direction set 2026-10-10).** The Cedar Bridge review asked whether Account is a party or a grouping of organizations, what an account-scoped grant reaches, what roots Entity 360, and how account identity relates to organization identity. The operator answered from commercial P&C practice, recorded in [ADR-0070](architecture/decisions/ADR-0070-account-party-and-role-model.md) (Proposed):

- each insured organization has its own account, with at most one designated parent account; ownership between organizations is a separate relationship with any number of percentage owners (F0012);
- a policy belongs to exactly one account, normally the first named insured's; other named insureds stay roles on the term, and a program's master and local policies link to the program, which belongs to the parent account (F0012, F0023);
- brokers are organizations with hierarchy, locations and people; each account has a dated broker of record and broker contacts, and a policy term can name a different placement broker;
- external people reach only what their authoritative roles name: an account and its own policies, or a single policy, never the parent's, a sibling's or the account behind a policy; carrier staff can see the tenant but act only where they hold the role. This needs an F0002-successor scope amendment to ADR-0062, tracked as F0070 since 2026-12-30;
- account identity and organization identity resolve separately (F0017).

ADR-0070 lists its proof gates; until it is accepted, F0012/F0013 Phase B plan against it.

**Local proof decisions from F0001-S0007, updated for ADR-0060 (2026-09-15):**

- **Item 3 (target host, PostgreSQL/extension build, model/provider data policy) — answered for the local proof scope.** The exact PostgreSQL/pgvector/AGE build is pinned and twice-verified live (S0002, re-verified at S0006 with no drift beyond an upstream base-image patch bump — `docker/DEPENDENCY-MATRIX.md`). The model/provider data policy is proven: self-hosted vLLM, chunk-text-only requests, no prompt persistence (F0001-S0003/S0006 live runs). The **production host** (as opposed to local Docker Compose) remains explicitly open, owned by F0026 per this feature's own G1 clarification and the F0001-S0006 story's stated assumption ("the production host decision waits for F0026").
- **Item 4 (exact Docling-Graph implementation and release/commit) — closed.** Docling-Graph 1.9.1 / Docling 2.126.0 were locked and proved for the synthetic development scope ([F0005 compatibility evidence](features/archive/F0005-one-time-docling-ingestion/compatibility-evidence.md)). Graph dense then failed live qualification (F0005 run `2026-10-25-4020923b`, 2026-10-27), and the operator rejected ADR-0060 on 2026-11-08. The ADR-0074 execution controls ship for the direct-baseline pipeline.

### 4.9 F0001 Phase B (2026-09-06)

Assembly plan: `features/archive/F0001-repository-and-engineering-foundation/feature-assembly-plan.md` (eight steps). New decisions: ADR-0054 (runtime roots and local topology) and ADR-0055 (Phi-4-mini-instruct on vLLM). Contracts authored: `api/brain-api.yaml`, six schemas, Casbin model and policy for the proof roles TenantMember, Reviewer, ServicePrincipal. Knowledge graph: ten capabilities, ten entities, three workflows, six endpoints, three roles, five policy rules bound to F0001; code bindings follow at feature G7.

---

### 4.10 F0002 Phase B design (2026-09-25; design approved; implemented 2026-09-28)

[Assembly plan](features/archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/feature-assembly-plan.md): structural Tenant/Workspace/KB ownership, tenant-scoped entity identity with explicit KB grants, stable verified principal aliases, complete current grant slices, conjunctive resource restrictions, bounded delegation and durable decision audit. User confirmed the entity/KB identity choice and reuse of the three existing pilot roles, then approved Phase A with `approve-phase-a` and Phase B with `approve-phase-b`. This resolves section 117.1 item 2 for the F0002 pilot scope; broader production rollout remains open.

ADR-0061/0062 (accepted 2026-09-28 for the bounded F0002 scope after feature run `2026-09-27-bb7c8d1d`; originally Proposed), AuthX v1 schema and OpenAPI design version 0.2.0 specify compatible migrations and existing-consumer integration. No new runtime or policy grants are delivered. F0002 proves review and canonical commit authorization independently; F0018 owns full review-to-canonical orchestration and F0022 owns review UI. This explicitly reconciles the old master-blueprint §116.1 F0002 wiring shorthand without broadening the approved PRD. Existing C4 deployment topology is unchanged; the feature README adds its ERD and component diagram. ADR-0042/0052/0053 remain Proposed for broader obligations.

### 4.11 Statements, time, and governance amendments (2026-09-25)

The operator reviewed Utopia's decisions made after this repository started (2026-09-05, Utopia commit `b3919ca`) and approved incorporating them.

- **[ADR-0063](architecture/decisions/ADR-0063-open-statements-and-signature-alignment.md), accepted as direction.** Open statements in the source's own words, beside typed assertions. Typed assertions come from template extraction (form-shaped sections) or from per-signature alignment (narrative sections, F0066, v0.2B).
- **[ADR-0064](architecture/decisions/ADR-0064-time-interpretation-and-valid-time-precision.md) to [ADR-0069](architecture/decisions/ADR-0069-action-attempts-and-uncertain-outcomes.md), Proposed.** They cover time interpretation and valid-time precision, assertion admission, text origin and mood, names as time-bounded claims, impact-gated automation with human precedent and a revert fuse, decision basis fingerprints, and external action attempts.

**v0.1 impact** is limited to storage and contracts, because they are expensive to retrofit after F0003, F0006, and F0008 ship:

- F0004 (document date source, text origin);
- F0006 (assertion kinds, admission, mood);
- F0007 and F0013 (name FactSlots, temporal kinds);
- F0008 (precision, unknown ends);
- F0014 (interpretation route);
- F0016 (time mentions, drops, basis);
- F0017 (identifier-first names);
- F0019, F0022, F0025, F0026.

v0.1 acceptance still runs on the template route. Later features carry the behavioural parts: F0027, F0032, F0043, F0050, F0052, F0056, F0059.

**v0.1 scope guard (validate finding P-2).** Each v0.1 feature's Phase A admits only the storage fields, contract checks, and review/display hooks named in its amendment. It does not admit:

- alignment execution;
- automated deciders;
- fingerprint-driven scheduling;
- time-mention resolution replacing template fields;
- action dispatch.

Anything beyond this guard needs a new operator scope amendment.

Scope amendments are recorded in each feature README. Master blueprint sections 3, 11, 14, 17, 29, 53, 56, 62, 64, 75, 76, 78, 95, and 99 were revised in place, and the glossary and [examples EX-SEM-001–011](examples/statements-time-and-governance.md) were added.

**Not changed:** F0002's approved plan. Utopia's same-knowledge-base provenance record (0048) matches F0002's composite ownership keys. Its extra safeguards were left as a follow-up for the F0002 implementation run, and the operator brought them into that run at its G4 approval gate (2026-09-28, scope amendment recorded in run `2026-09-27-bb7c8d1d` gate-decisions.md). Engine migration 0007 implements them:

- ownership columns made immutable by trigger (plus the principal links of memberships, identity aliases and delegations), with append-only `audit_event` and `authentication_event`;
- link tables without an owner column (`outbox_event`, `document_job_event`) have a single parent whose foreign key fixes their ownership, and every multi-parent link table carries owner columns with composite keys since 0006, so no separate link trigger is needed;
- deferrable (initially immediate) self-references on the assertion correction chain for restore.

---

### 4.12 F0006 assertion contracts and guards (implemented; archived 2026-11-05)

[Assembly plan](features/archive/F0006-assertion-plane-origin-and-interpretation-basis/feature-assembly-plan.md), plan run `2026-11-01-7d6d19ce`: Phase A and Phase B approved by operator tokens `approve-phase-a` and `approve-phase-b`; five stories and 35 ACs, now implemented in feature run `2026-11-02-5a00b0ff`. Proposed [ADR-0075](architecture/decisions/ADR-0075-versioned-assertion-semantics-and-admission.md) defines additive typed/open assertion semantics, document-local references/name admission claims, structural quote/name/time checks and eligibility guards at existing review/commit consumers. The legacy strict result contract and source history remain; new schemas are `assertion-record-v2`, `interpretation-result-v2` and `assertion-admission-result-v1`. Case/spacing normalization is deterministic with original-range mapping; repeated text never justifies a fabricated span.

No new deployable, assertion HTTP route, UI, grants or extraction activation. Current authorization's mutation facade gains optional source READ requirements in the same unit of work; it must not nest a read facade that commits the outer transaction. Existing `direct-baseline` and v1 content writer defaults follow F0005's final approved rejection decision. Full durable drops/run adoption stays F0016; full source-completeness/commit orchestration stays F0018; display stays F0022; open extraction/alignment stays F0066. New restrictions apply to attributable v2 evidence/review/correction lineage; unregistered legacy pilot references remain an explicit compatibility boundary. ADR-0065 and ADR-0075 remain Proposed until their required runtime proofs. Existing C4 topology is unchanged; feature README contains ER/component diagrams. Bounded implementation is complete: 336 unique final product cases pass and changed executable-line coverage is 1170/1266 (92.4171%). The operator approved SEC-01 only for trusted local synthetic fixtures; dependencies and resource isolation must be remediated/qualified before untrusted or production PDFs (AI Engineer + DevOps; Security verification; target 2026-11-10). Broader ADR proof/activation gates remain separate. Evidence: [PM closeout](operations/evidence/runs/2026-11-02-5a00b0ff/pm-closeout.md).

---

### 4.13 Governed retrieval and spectral planning amendment (2026-11-06)

The operator requested incorporation of the [handoff](architecture/nebula-spectral-graph-intelligence-handoff.md) across planning. [Master blueprint section 127](architecture/master-blueprint.md#127-governed-evidence-retrieval-and-spectral-graph-inspiration) names SpectRAG as an inspiration and distinguishes its official implementation from the independent SpectraFuse reference. [Integrated design](architecture/governed-evidence-retrieval-design.md) and [ADR-0076](architecture/decisions/ADR-0076-governed-graph-assisted-evidence-retrieval.md) (Proposed) define the derived retrieval boundary.

- F0033/F0034 carry versioned persisted-content and typed projection/checkpoint requirements; settle their contracts before F0035 Phase B approval.
- F0035/F0036 carry authorized hybrid seeds, bounded expansion, optional PPR, exact model-budgeted evidence sets, locator/current-authority revalidation, gaps and answer-basis traces at v0.2A. Source/canonical modes, bitemporality and current grants remain controlling contracts.
- F0067 consumes recorded diagnostics later at v0.2B; baseline trace recording has no rendering dependency.
- Reserve F0068 for conditional spectral/heat experiments at v0.4+ (D3 recommended separate home). F0061 retains its advanced retrieval scope. Baseline measurement and a separate experiment scope/scheduling/cost decision precede spectral implementation or activation.

PM owns requirements and sequencing; Architect owns design, ADR and structural KG relationships; Security owns authorization/cache/replay review; AI Engineer and QE own model/numerical proposals and evaluation with PM. Numbered RET inputs are in the feature READMEs, with [worked examples](examples/governed-evidence-retrieval.md), [evaluation](testing/evaluation-strategy.md#governed-retrieval-and-spectral-experiment-evaluation) and [security](security/authorization-review.md#governed-retrieval-carry-in-2026-11-06) coverage. D4–D9 remain scoped Phase A/B decisions. This is a roadmap/design incorporation, not a completed per-feature plan, approval or implementation; all affected features remain Planned.

---

### 4.14 F0007 FactSlot identity and answer carriers (Phase B approved 2026-11-09; review remediation completed 2026-11-10)

Plan run `2026-11-09-60865e32`: Phase A and Phase B were approved on 2026-11-09 with operator tokens `approve-phase-a` and `approve-phase-b`. The [assembly plan](features/archive/F0007-factslot-model/feature-assembly-plan.md) and [ADR-0077](architecture/decisions/ADR-0077-factslot-identity-and-typed-answer-carriers.md) define the design.

- **Slot identity:** tenant, KB, subject, an opaque major-versioned predicate key and normalized qualifier rows, with a versioned SHA-256/JCS fingerprint used only for lookup. Concurrent resolvers converge on one slot. A collision is rejected, never merged.
- **Members:** MULTI members are child slot rows, so the ADR-0008 exclusion applies per member without changing the F0008-owned version table.
- **Answers:** the `fact-answer/v1` envelope carries the nine information states, scoped absence, exact money in its original currency, and scheme-scoped identifiers. It is validated at the existing commit for identity-v1 slots only.
- **Names:** the four ADR-0066 name predicates are F0007 system predicates. The display hook applies no precedence.
- **Authorization:** slot creation derives restrictions from its source artifacts under the existing `content_artifact:interpret` authority. F0007 adds no grants, routes or UI.
- **Legacy pilot slots:** they stay legacy, with no fabricated identity.
- **Row-level security:** the inventory (`fact_slot`, `fact_slot_qualifier`) is handed to F0018.

The design schemas are `fact-slot-key-v1`, `fact-answer-v1` and `fact-slot-resolution-result-v1`. The C4 topology is unchanged, and the feature README carries the ER and component views.

Feature run `2026-11-09-b94cfa12` implemented the design: domain modules in `brain_domain`, the `brain-factslots` package, migration 0012 and the commit/read hooks. The run proved all 39 ACs and the five ADR-0077 proof gates against PostgreSQL. The G3 security review fixed three access-control gaps:

- name evidence is READ-checked before any reason;
- T-08 now holds on the answer read path;
- a foreign evidence assertion is indistinguishable from a missing one.

ADR-0077 was accepted by the operator on 2026-11-10; ADR-0039 and ADR-0066 stay Proposed.

---

### 4.15 F0008 bitemporal version contract (Phase B approved 2026-11-17; implemented and archived 2026-11-18)

Plan run `2026-11-16-208a1193`. The [assembly plan](features/archive/F0008-bitemporal-canonical-facts/feature-assembly-plan.md) and [ADR-0078](architecture/decisions/ADR-0078-bitemporal-version-contract-and-close-only-immutability.md) (Accepted 2026-11-19) define the design:

- **Precision and zone:** each valid-time bound stores a granularity and an IANA zone. Truncation is checked in the service and authoritatively in a database trigger. The caller applies document conventions.
- **Ends and attestation:** `OPEN`, `BOUNDED` or `UNKNOWN`. An unknown end closes the integrity range at the end of its `attested_to` period (the ADR-0064 option). The attestation dates come from F0004 date selections, never from clocks. An unknown start is floored at `attested_from`, or refused when no evidence is dated.
- **Immutability:** closing an open recorded interval is the only permitted update. Triggers refuse every other UPDATE, DELETE and TRUNCATE, and `canonical_fact_change` is append-only. Remainders keep their predecessor's payload, evidence and timestamps.
- **Guards:** a grade-`C` or attestation-floor start closes nothing. A `PRESENT` value closes only to `PRESENT` or `EXPLICIT_NEGATIVE`. An end revision is not a succession.
- **Reads:** an internal two-coordinate reader returns the version, validity-unknown or `NOT_PROCESSED`. The existing GET adds a `temporal` block and a validity-unknown 200 variant, and a coordinate with no version stays 404.
- **Relationships:** RELATIONSHIP slots are versioned in the same table, and no separate relationship-version table is created.

No new route, grant, table or UI is added. Migration 0014 is additive with a guarded downgrade. ADR-0064 and ADR-0039 remain Proposed.

Feature run `2026-11-17-1a4ae2f0` implemented the design and was approved by the operator at G4 on 2026-11-18. It delivers migration 0014, `brain_domain.temporal`, `brain_temporal` bounds/attestation/commit/reader and the additive `/facts` changes. All 46 ACs and the six ADR-0078 proof gates pass on PostgreSQL 18 (1081 engine tests; 98.0% changed-line coverage). The operator accepted ADR-0078 on 2026-11-19 (decision run `2026-11-19-12422004`). SEC-F8-02 (the application connects as a superuser) and refusal reason persistence move to F0018. Independent review `2026-11-18-d34a095e` returned NOT DONE. Remediation run `2026-11-18-bce4909b` (approved 2026-11-19) added the commit-response temporal metadata, the legacy read shape and migration 0015 (same-slot lineage), amended S0004 AC1 and S0007 AC6, and recorded the F0018 handoffs. A second review, `2026-11-19-b21ec2de`, found that the new commit response could return a predecessor's attestation dates without READ on their documents (SEC-F8-NEW-01, High). Second remediation run `2026-11-19-8cfcd0ff` (approved 2026-11-19) refuses the whole commit with the non-disclosing 404 in that case. Evidence: [PM closeout](operations/evidence/runs/2026-11-19-8cfcd0ff/pm-closeout.md).

---

### 4.16 F0011 JSON Schema contract system (Done / Archived 2026-11-23)

Plan run `2026-11-20-ccb1bd39`: Phase A approved by operator response `approve`;
six stories and 41 ACs. Implemented and closed in feature run `2026-11-22-885e8734` (G0–G8, operator
G4 approval 2026-11-23); all six stories Done. The [assembly plan](features/archive/F0011-json-schema-contract-system/feature-assembly-plan.md)
and proposed [ADR-0079](architecture/decisions/ADR-0079-offline-schema-bundle-and-cross-language-conformance.md)
define one authored JSON Schema 2020-12 source, a generated root runtime snapshot
and installed offline bundle, source-gated generated Pydantic, headless AJV and
shared metadata/OpenAPI. The inventory has 21 payload resources; additive value
aliases reference the shipped definitions. Existing readers retain explicit
native compatibility and current authority/domain guard ordering. A fact-read
schema reconciles the stale nested OpenAPI description to the already shipped
flat timestamps. As built, the read and commit routes validate their normalized responses
after authorization (commit inside the mutation, so a failure rolls back), and the 500
handlers log a correlatable traceId.

No new registry table, migration, route, grant, deployable, screen or reparse is
required. ADR-0079 and ADR-0039 remain Proposed pending their stated proofs.
G4 ontology synchronization and all ordered G5 pre-approval exit checks passed.
The operator approved Phase B with `approve-phase-b` on 2026-11-20; G5 performs
post-approval regeneration/validation and publishes the manifest last. Independent
plan-review `2026-11-21-b4cd07e4` returned READY for that baseline. Phase B revision
`2026-11-21-e4098d22` was approved by operator token `approve-phase-b` on
2026-11-22; its G5 journal/manifest records post-approval checks and publication.
The revision adds per-resource consumer mappings,
read-only integration/dev full-history response-guard preflight, and PR-L3
Security follow-up due at feature G3. Existing C4 topology is unchanged.

### 4.17 Delivery reconciliation (2026-11-21)

A drift review compared the planning artifacts with the code delivered through F0008 (migrations 0001–0015). It reconciled the master blueprint (sections 13, 14, 76, 77, 78, 95.1, 106.3, 109, 116.1), `architecture/data-model.md` and `architecture/c4-container.md`. Three features had no Phase B summary here:

- **F0003** (feature run `2026-10-03-57d14a51`): recorded the persistence ownership and phase boundaries over migrations 0001–0007. No schema change.
- **F0004** ([assembly plan](features/archive/F0004-content-artifact-model/feature-assembly-plan.md)): migration 0008 adds version-aware artifact metadata, normalized block/table/cell indexes with `text_origin`, artifact state events, repair records, and append-only document-date candidates/selections. ADR-0073 remains Proposed.
- **F0005** ([compatibility evidence](features/archive/F0005-one-time-docling-ingestion/compatibility-evidence.md)): closed on its rejection branch. Fenced document jobs (migration 0004, reasons in 0009–0010) run under the accepted ADR-0074 controls. The direct-baseline client is the v0.1 extraction path.

Every recipient of the ADR-0077/ADR-0078 handoffs (F0009, F0010, F0012, F0013, F0016–F0020, F0022, F0023, F0025, F0026, F0065, F0069) carries a "Shipped contract carry-in" note in its README. F0011's plan already binds them. Their Phase B binds to the as-built contract, not to the original section 13/14 sketch.

---

### 4.18 F0009 provenance and correction lineage (Phase B approved 2026-11-24; implemented and archived 2026-11-25)

Plan run `2026-11-24-bfdbbf04`; Phase A explicitly approved by operator token `approve-phase-a`, six stories and 41 ACs (all Done 2026-11-25). The [assembly plan](features/archive/F0009-provenance-and-human-correction-lineage/feature-assembly-plan.md) and proposed [ADR-0080](architecture/decisions/ADR-0080-bounded-provenance-and-correction-reservations.md) define an internal metadata-first reader over exact assertion/version lineage, current READ of every linked source/review/ending/attestation resource, two append-only tables for future-learning reservations and non-applied submission attribution, and a nullable server-owned new-decision marker. Legacy rows are not backfilled; canonical writes remain with the shipped commit service and full orchestration remains F0018.

The four design schemas use F0011 delivery in the later feature action; no runtime bundle, route, grant, UI, deployable, parse or learning producer is added by plan. A losing batch keeps its existing 422 after protected audit-only persistence, and a new effective CORRECT receives one reference atomically. G4 and all seven ordered G5 pre-approval checks passed; the operator approved Phase B with exact token `approve-phase-b` on 2026-11-24. The same run’s G5 journal/manifest records post-approval regeneration, checks and final publication. ADR-0080 is Proposed until its runtime proofs and separate acceptance.

Feature run `2026-11-24-08701e37` implemented the design, with operator G4 approval on 2026-11-25. It delivers `brain_domain.provenance`, the `brain-provenance` reader (exported, not routed), the opt-in `prepare_reads` authorization hook, review-boundary preflight with refused-attempt attribution and an atomic learning reservation, and migration 0016. All 41 ACs and EX-PROV-001–005 are proven on PostgreSQL 18 (changed-line coverage 94.4%; 1392/1392 shared conformance results). G2 recorded five design corrections, among them a nullable `fact_change.from_version_id` and attempt authorization bound by `audit_event.decision_id` (see the run reports). ADR-0080 runtime proofs are met; the ADR stays Proposed pending operator acceptance. Evidence: [PM closeout](operations/evidence/runs/2026-11-24-08701e37/pm-closeout.md). F0010 owns retraction semantics; F0020/F0022/F0023 own exposure and F0041/F0026 own learning/benchmark governance.


### 4.19 F0012 foundation ontology (Phase B approved 2026-11-25; implemented and archived 2026-11-26)

Plan run `2026-11-25-120320e9`; Phase A approved by operator token `approve-phase-a` (seven stories, 46 ACs; G1 decisions D1–D8). The [assembly plan](features/archive/F0012-foundation-ontology/feature-assembly-plan.md) and proposed [ADR-0081](architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md) define: YAML modules under `ontology/` validated by `ontology-module-authoring/v1` (`parents:` only; inference `subClassOf`/`subPropertyOf`/`inverseOf`; validation-only domain/range/disjoint/cardinality with execution context; other constructs refused); `urn:nebula:ont:` IRIs with reuse/collision refusal and change records; a deterministic compiler producing content-addressed releases (`ontrel:sha256-…`) with exact locks, projection mapping and RDF/JSON-LD export; migration 0017 with eight append-only, tenant/KB-owned release tables; a release-backed predicate registry (`fnd` namespace, 15 foundation predicates) and ETERNAL/EVENT activation over the ADR-0078 D10 shapes without DDL; an impact report and reviewed, audited activation/rollback under a new `ontology_release` resource and `OntologySteward` role. The foundation module carries the section 22 classes and the ADR-0070 party/account/ownership/role vocabulary; Policy/Submission/Program stay with F0013. Canonical-admission constraints are declared for F0017/F0018. No HTTP route, screen, parse or model call. ADR-0045/0070/0081 remain Proposed. The operator approved Phase B with `approve-phase-b` on 2026-11-25. As built (feature run `2026-11-26-54387a08`, archived 2026-11-26; no plan-review ran, and the operator chose G0 reconciliation): foundation@1 is committed under `ontology/releases/foundation/1` (`ontrel:sha256-3602b71f…`). The `ontology_release` authorization resource is the KB's ontology scope with a required trusted `resource_access` row, and migration 0017 widens `ck_resource_access_type`. `fact-version-read-v1` `valid_start` is nullable for ETERNAL versions. RDF exports domain/range as `nebula:validationDomain`/`validationRange`. Reports require the steward's `review` grant.

### 4.20 F0021 native React shell and BFF session (implemented and archived 2026-11-28)

Plan run `2026-11-27-6cda122a`. Phase A was approved on 2026-11-27 with nine stories and 55 ACs. G1 decisions:

- D1: 30-minute idle and 8-hour absolute session limits;
- D2: the shell includes the rehosted Review Panel;
- D3: re-authentication in a popup, with explicit re-confirmation of blocked actions;
- D4: 20 rejected credentials per client per 60 seconds, then 429.

The [assembly plan](features/archive/F0021-native-react-semantic-shell-and-oidc-session/feature-assembly-plan.md) and accepted [ADR-0082](architecture/decisions/ADR-0082-bff-session-runtime-and-shell-foundation.md) fix the runtime choices that ADR-0051 leaves to F0021:

- **BFF placement and origin:** the BFF runs inside the engine API process. One public origin serves the shell at `/` and the engine under a stripped `/api` mount; contract paths stay at the root.
- **Identity client:** the authentik `brain` client becomes confidential, keeping the same issuer, audience and principals.
- **Session store:** migration 0018 adds:
  - `browser_login_attempt`;
  - `browser_session`, with AES-256-GCM token ciphertext under a key ring;
  - append-only `session_event`;
  - `credential_rejection_window`;
  - nullable tenant and knowledge-base display names.
- **Cookies:** `__Host-nebula_session` and `__Host-nebula_login` are 256-bit, `Secure`, `HttpOnly`, `SameSite=Lax`.
- **CSRF:** a synchronizer token from `GET /session`, plus `Origin`, `Referer` and `Sec-Fetch-Site` checks. Sending both a cookie and a bearer token is refused.
- **Renewal:** one upstream refresh per burst, coalesced by a PostgreSQL row lock (60-second margin, one bounded retry).
- **Logout:** RFC 7009 revocation with a truthful outcome, and an end-session URL without `id_token_hint`.
- **Re-authentication and other tabs:** the popup signals completion over BroadcastChannel and `postMessage`. Tabs learn about sign-out through BroadcastChannel and a 30-second background session poll.
- **Throttle:** an atomic per-client window counter in PostgreSQL, bounded at 21 events per window.
- **Session endpoint:** `browser-session-v1` carries memberships, an opaque `grant_revision`, the active knowledge base and server-side flags. The active knowledge base never authorizes anything.
- **Return routes:** a server-side allowlist.
- **Shell:** the section 2.1 stack. It has a route, flag and lazy-loading registry with a 180 kB gzip entry-chunk budget, one API client, and hygiene triggers.
- **Real-browser proof:** Playwright with a test-only IdP recorder that counts refresh grants and injects revocation failures.

The operator approved Phase B with `approve-phase-b` on 2026-11-27, confirming reconciliations R1 and R2 (wording fixes to two Phase A ACs, made by the PM at feature G0):

- R1: engine denials stay the non-disclosing 404;
- R2: verification stays local while a client is throttled.

ADR-0051 and ADR-0082 were accepted on 2026-11-29 after S0009 passed.

### 4.21 F0013 insurance core and GL ontology (implemented and archived 2026-12-12)

Plan run `2026-12-11-f7db6927`; Phase A approved 2026-12-12 by operator reply `approve phase a` (seven stories, 46 ACs; G1 decisions D1–D4). The [assembly plan](features/archive/F0013-insurance-core-gl-ontology/feature-assembly-plan.md) and [ADR-0084](architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md) add `insurance-core@1` (`ins`) and `general-liability@1` (`gl`) on `foundation@1`, composed as `insurance-gl@1`. GL limits, deductibles and retentions are SINGLE money predicates qualified by a required `basis` and an optional `location`; `QUALIFIER_CODE_UNKNOWN` (slot resolution) and `BASIS_QUALIFIER_MISMATCH` (answer canonicalization in `FactAnswerPolicy`, per rework run `2026-12-11-55bce0f4`) keep the value basis and qualifier aligned. No migration, route, screen or grant is added. Phase B approved by operator token `approve-phase-b` and re-approved after the D3 rework; plan-review precedes the feature action.

Feature run `2026-12-11-b713d54f` implemented and archived F0013 on 2026-12-12 after explicit G4 operator approval `approve`. All seven stories / 46 ACs and 49 required role signoffs pass. The composed insurance-gl@1 release reproduces unchanged foundation definitions, records qualified GL money against the named installed release, preserves exact amounts/legacy history, and supplies production-IRI example/RDF/CI proofs. Authored changed-line coverage is 96.04%; no new migration, route, grant, screen, model call or production activation. G7 graph/caller reconciliation passes. The development-tool advisories (F0013-SEC-01) were resolved on 2026-12-12. Drift-reconcile run `2026-12-13-bc44f6c0` (after feature review `2026-12-13-89b8cdfd`) re-proved the feature on a committed head. It generalised the GL-only guards (no shipped behaviour change), hardened CI and the validation images, and closed the tracker drift. ADR-0084 was accepted by the operator on 2026-12-14. [PM closeout](operations/evidence/runs/2026-12-11-b713d54f/pm-closeout.md).

### 4.22 F0014 document profile model (Done / Archived 2026-12-19; feature run `2026-12-18-bfac554b`)

Plan run `2026-12-17-0595a5ba`; Phase A approved 2026-12-18 by operator token `approve-phase-a` (eight stories, 52 ACs; G1 decisions D1–D4, D3a, D3b). The [assembly plan](features/archive/F0014-document-profile-model/feature-assembly-plan.md) and proposed [ADR-0085](architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md) make document profiles release artifacts of one composed `insurance-documents@1` (predecessor `insurance-gl@1`; five vocabulary-only modules, seven profiles; only `TEMPLATE` sections in v0.1). The trusted submitter records a declared classification and selects exactly one profile in the same transaction (rejections `NO_ACTIVE_RELEASE`, `NO_PROFILE`, `AMBIGUOUS_PROFILE`); the worker verifies it at lease and the importer binds the run to it. A profile without an extraction binding runs a content-only job that retains the document with no run and zero model calls. Package completeness (`COMPLETE`/`INCOMPLETE`/`UNDETERMINED`) is recorded metadata, never a fact. It is recomputed under a package lock, including in the transaction of a member classification correction. A package has at least one member and at most one declarations member, and a conflicting coverage trigger is `UNDETERMINED`. Two read routes reuse the content-artifact `read` decision; no role, resource type or grant is added; one migration (0020). Story amendments R1–R6 are recorded in the plan. Phase B approved 2026-12-18 by operator token `approve-phase-b`. Plan review `2026-12-17-dc5ddcff` returned CONDITIONALLY READY (four High findings); rework run `2026-12-17-7291e063` answers them with operator decisions D5–D8 (57 ACs; reconciliation R7–R10). Phase A and Phase B were re-approved 2026-12-18 (operator tokens `approve-phase-a`, `approve-phase-b`); a fresh plan-review precedes the feature action.

As built (feature run `2026-12-18-bfac554b`, G0 reconciliation R11–R16; operator chose G0 reconciliation instead of a fresh plan-review): `insurance-documents@1` (`ontrel:sha256-a9c4dbba…`) is committed under `ontology/releases/insurance-documents/1` with seven profiles; foundation@1 and insurance-gl@1 recompile byte-identically. Migration 0020 adds six append-only tables, a deferred member trigger, the nullable run selection column and the terminal job reason `profile_selection_changed`. The new `brain-documents` package carries classification, selection, the pure completeness evaluator, packages under a row lock and fail-closed `require_all`. The submitter selects and enqueues in one transaction; the worker verifies the selection at lease; `CONTENT_ONLY` jobs retain content under `ingest` only with no run and zero model calls. `GET /content/{artifactId}/profile` and `GET /packages/{packageId}` reuse the content-artifact read decision. Operators pass `--document-kind`/`--line-of-business`/`--form-identifier` instead of `--profile`. ADR-0085 Accepted 2026-12-19.

---

## 5) Phase C — Implementation Plan (locked order)

Sequence per master blueprint sections 115.3 and 124; original identifiers F0001 to F0063 are preserved. F0065 is the bounded v0.1 assessment addition; F0064 is repository tooling.

1. Archived F0001 supplies the measured foundation contracts. Archived F0005 supplies the checkpoint/reuse, recovery and execution-control proof (ADR-0074); its Docling-Graph candidate was rejected (ADR-0060 Rejected 2026-11-08; sections 115.4, 126).
2. v0.1A — F0002 to F0017: typed domain contracts, durable ingestion, immutable evidence, assertion extraction
3. v0.1B — F0018 to F0023 establish authorized commits, temporal reads, evidence review, and minimal 360 views; F0065 adds bounded on-demand GL guideline assessment; F0024/F0025 prove real interpretation-to-assessment and temporal reassessment end to end
4. v0.1C — F0069 (constrained policy question, added 2026-11-08) then F0026: recovery, deletion and revocation minimum, audit, independent frozen evaluation, constrained policy question, and F0065 assessment/lineage/freshness/access challenge cases
5. v0.2A — F0033 to F0040, F0044 to F0047 and F0070 (role-derived access, provisional); v0.2B — F0027 to F0032, F0066 (open-statement alignment, ADR-0063), F0041 to F0043, and F0067 (Graph Observatory, ADR-0071/ADR-0072)
6. v0.3 and later — F0048 to F0063: full process, generalized reasoning, automatic derivation propagation, decision replay, and advanced semantics; F0065 is already in v0.1B
7. v0.4+ conditional — F0068 spectral graph retrieval experiments, only after the F0035/F0036 baseline is measured and its own experiment scope/scheduling/cost decision is recorded. Baseline delivery does not depend on this branch.

Baseline authenticated writes, approval checks, source restrictions, and audit are v0.1 obligations even though the full Execution Gate and Decision Ledger come later (section 89).

---

## 6) Next Step Guidance

Current position (2026-12-29): F0001 to F0014, F0018, F0021 and F0064 are done and archived; F0018 (canonical commit service) closed on 2026-12-29 in feature run `2026-12-28-90eafada`. Migrations 0021 and 0022 have not been applied to a shared database. Earlier review positions are kept in the [roadmap review history](features/ROADMAP.md#review-history).

1. Now (2026-12-29 roadmap review): five features in four lanes, each running `plan` → `plan-review` → `feature`.
   - **F0015 → F0016** (extraction profile compiler, then interpretation runs) — the longest remaining v0.1 path, leading to F0022 and F0065. F0015 is dependency-ready and closes CR-F14-01. F0016 planning can start once F0015 Phase B is approved; its feature action waits until F0015 is complete.
   - **F0020** (minimal graph/temporal query API) — dependency-ready; the only open blocker of F0023. Its Phase B is scheduled with the F0065 plan-review H1–H3 rework, which was not done with F0018 and runs as its own plan.
   - **F0019** (basic endorsement supersession) — pulled forward from Later; dependency-ready and blocks F0025 and F0065. No extracted value supports a fact until the F0015 mapping is delivered and F0016 emits it, so Phase A states how the endorsement is supplied.
   - **F0017** (deterministic entity resolution) — dependency-ready and independent of the other lanes. Plan G1 confirms the Proposed ADR-0070 identity rules.

   Next, by dependency readiness: F0022 (after F0016 and F0017), F0023 (after F0020), F0065 (after both, the rest of Now and its plan rework).

   The [2026-12-30 roadmap review](architecture/roadmap-review-2026-12-30.md) retains that prioritization and records contract gates: F0065's completion cycle, trace/interaction gaps and ADR-0086 integration need its separate plan rework; F0023 needs the shared F0017 identity contract. The operator decided on 2026-12-30 that F0015 owns the extracted-field mapping, that the first F0023 release serves internal users under existing grants, that F0070 owns ADR-0070 role-derived access, and that F0044 owns account hierarchy and ownership views. The operator also decided the F0065 H1–H3 answers for its rework, gave F0022 the review-to-commit step (now after F0017), and set the v0.1 extraction field list for F0015. Later ordering now places F0041 before F0029, F0043 before F0066 and F0056 before F0055; F0066 activation waits for F0043 queues and F0032 alignment acceptance consumes F0066. These are planning obligations, not new approvals or delivered capabilities.
2. Carry ADR-0070 (account, party and role model, Proposed) into F0012/F0013 Phase B. The operator aligns the data contracts and CRM separately, following the [cross-repository plan](architecture/account-model-cross-repo-plan.md).
3. F0012 is done (2026-11-26); F0013 composes its shipped GL release on the foundation release, as described in the [ontology planning handoff](architecture/ontology-planning-handoff.md) and the [commercial P&C handoff](architecture/commercial-pc-example-handoff.md).
4. Once per clone: `git config core.hooksPath .githooks`, and `pip install -e '.[test,semantic-rdf]'` so the `semantic_rdf` gate runs instead of skipping.


### F0007 review remediation

F0007 remediation is complete and archived in run `2026-11-09-81798e61`, with explicit operator G4 approval. All seven independent findings were resolved and revalidated; original completion/audits remain historical. No new route, producer, permission or formal ADR acceptance.

### 4.23 F0018 canonical commit architecture (implemented)

**As built (feature run `2026-12-28-90eafada`, 2026-12-29):** `brain-commits` coordinates every acceptance; migration 0021 adds 21 governance tables; 0022 adds the runtime, issuer and guard roles with forced row security. Every process needs its own data and issuer login. An accepted answer must be the answer its cited sources state. Extracted field names support no fact until a released mapping exists (F0015 since the 2026-12-30 operator decision; previously F0024), and no derivation is accepted until F0065 registers a rule. Neither migration has been applied to a shared database. ADR-0086 was accepted by the operator on 2026-12-29. The next paragraph is the planning record.

Plan run `2026-12-27-ac7e0cbd`: Phase A approved by operator `approve-phase-a` (ten stories/70 ACs; Q1/Q2 confirmed). The [assembly plan](features/archive/F0018-canonical-commit-service-and-action-authorization/feature-assembly-plan.md) and proposed [ADR-0086](architecture/decisions/ADR-0086-authorized-canonical-orchestration-and-runtime-isolation.md) add an application coordinator around the shipped temporal algorithm, separately attributed operator source attestation, exact approved source-policy selection, durable byte-bound retry/refusal/referral, consumer-specific delivery receipts, exact derivation and lifecycle/tombstone hooks, and a complete actual-role row-isolation/bootstrap inventory. Proposed migrations 0021/0022 are not executed by plan. Eight design schemas and the event contract remain uninstalled. No new UI, end-user grant, AGE/vector implementation or assessment producer; F0065 rework/F0026 qualification stay separate. G4 and all G5 pre-approval checks passed; operator approved Phase B with exact token `approve-phase-b` on 2026-12-27. Final post-approval KG refresh/publication is tracked by this run’s journal/manifest; implementation is Not Started.

### 4.24 F0015 extraction profile compiler (planned)

Plan run `2027-01-01-ddbed5f3`; Phase A approved by operator token `approve-phase-a` (seven stories, 53 ACs; decisions D1–D4); first Phase B approved by operator token `approve-phase-b` (R1–R7). Rework `2027-01-01-7e900ab2` after plan review `2027-01-01-54fae024` adds R8–R11 and the `extraction-outcome/v1` delivery contract; both phases are re-approved. The [assembly plan](features/F0015-extraction-profile-compiler/feature-assembly-plan.md) and proposed [ADR-0087](architecture/decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md) make extraction profiles release artifacts of a new `insurance-documents@2`, which F0015 installs but does not activate. Each profile compiles to a JSON Schema, prompt, field mapping and pipeline configuration with their own digests. A pure mapping returns a typed answer or a named refusal, and the F0018 source check is unchanged. Long documents, including their tables, are read in planned parts within the ADR-0074 limits; parts that disagree give no answer. Migration 0023 adds one tenant-scoped table. No route, screen or grant to users is added. F0016 stores the outcomes and then activates the release.
