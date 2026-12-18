# Feature Assembly Plan — F0014: Document Profile model

**Created:** 2026-12-18
**Author:** Claude / Architect
**Status:** Phase B approved 2026-12-18 by operator token `approve-phase-b` (R1–R6 confirmed; plan run `2026-12-17-0595a5ba`)
**Plan Run:** 2026-12-17-0595a5ba (A+B, new)
**Requirements:** Phase A approved 2026-12-18 (operator token `approve-phase-a`); eight stories, 52 ACs; G1 decisions D1–D4, D3a, D3b; assumptions A1–A13.
**Governing design:** [ADR-0085](../../architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md) (Proposed), on the as-built F0012 release runtime ([ADR-0081](../../architecture/decisions/ADR-0081-foundation-ontology-authoring-and-release-runtime.md)) and F0013 modules ([ADR-0084](../../architecture/decisions/ADR-0084-insurance-core-and-gl-modules-and-qualified-money-predicates.md)).

## Overview

Add document profiles as release artifacts, one composed release `insurance-documents@1` with five vocabulary-only modules and seven profiles, declared classification and profile selection at the trusted submitter, package completeness as recorded metadata, and two read routes. No new role, resource type or grant; one migration.

Design inputs in this folder:

- [vocabulary-module-design.yaml](vocabulary-module-design.yaml) — `insurance-documents@1`, `loss-run@1`, `loss-run-property@1`, `loss-run-casualty@1`, `loss-run-workers-comp@1`; 27 terms; no predicates, constraints or projections. Trial-compiled with the shipped compiler into a scratch `insurance-documents@1` (pass; `--check` byte-identical; log `artifacts/test-results/phase-b-trial-compile.json` in the plan run). Profiles are not in the trial because the shipped compiler does not accept them yet (Step 1).
- [document-profile-design.yaml](document-profile-design.yaml) — the `document-profile-authoring/v1` contract, reason codes and the seven profiles.

## Build Order

| Step | Scope | Stories | Depends on |
|---|---|---|---|
| 1 | Profile authoring schema, validator, normalizer, matcher/overlap, compiler `profiles:` support, `profiles.json`, impact-report profile diff | S0001, S0003 AC2–AC4 | F0012 compiler |
| 2 | Vocabulary modules; profile files; compile and commit `ontology/releases/insurance-documents/1/`; foundation and insurance-gl `--check` unchanged | S0002, S0003 AC1, AC3 | Step 1 |
| 3 | Migration 0020; install writes `document_profile` rows; persistence adapters | S0003 AC5–AC7, S0004–S0006 storage | Step 2 |
| 4 | Submitter: declared classification, correction, selection, payload/request-key change; worker lease check; importer equality and run column | S0004, S0005 | Step 3 |
| 5 | Packages: declaration, members, pure completeness evaluator, importer recompute hook, recompute command | S0006 | Steps 3–4 |
| 6 | Read routes, schemas, OpenAPI, contract bundle | S0007 | Steps 4–5 |
| 7 | Case command, examples and glossary, CI reproducibility, coverage | S0008 | Steps 1–6 |

## Existing Code (Must Be Modified)

| Path | Change |
|---|---|
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py` | Accept optional `profiles:` in `release.yaml`; validate each via `brain_ontology.profiles`; emit `profiles.json`; fill `artifact_slots.profiles` sorted by ref; absent key ⇒ unchanged output |
| `engine/packages/brain-ontology/src/brain_ontology/impact.py` | Add a `profiles` diff (added/changed/removed with digests); keep templates/compiler as `UNEXAMINED` owned by F0015 |
| `engine/packages/brain-ontology/src/brain_ontology/runtime.py`, `engine/packages/brain-persistence/src/brain_persistence/ontology_releases.py` | Install inserts `document_profile` rows for the release in the same transaction; `active_profiles(tenant, kb)` reads profiles of the currently selected release |
| `neuron/packages/brain-ingestion/src/brain_ingestion/submission.py`, `worker_cli.py` | Replace `--profile` with `--document-kind`, `--line-of-business`, `--form-identifier`, `--form-edition`, `--attributed-to`; add `--correct-classification --change-reason corrected --rationale`; add `--declare-package`, `--add-member`, `--recompute-package`. `--classification` keeps its F0002 security-label meaning. Selection in the submission transaction (ADR-0085 D4); payload gains `profile_selection_id`, `document_profile_ref`, `document_profile_digest`; request key includes them |
| `neuron/packages/brain-ingestion/src/brain_ingestion/document_worker.py` | `_execute` reloads the selection by ID before `authorize(...)`/conversion; mismatch raises `queued profile selection changed` (terminal, pre-publication); loads extraction template from the selection's binding |
| `engine/apps/worker/src/brain_worker/document_delivery.py` | Importer: run extraction pair must equal the selection binding; set `semantic_interpretation_run.document_profile_selection_id`; verify classification artifact/version IDs equal the manifest; recompute packages containing the artifact in the same transaction |
| `engine/packages/brain-persistence/src/brain_persistence/models.py` | New ORM rows; nullable `SemanticInterpretationRun.document_profile_selection_id` |
| `engine/apps/api/src/brain_api/main.py` (router registration), `engine/apps/api/src/brain_api/routes/content.py` | `GET /content/{artifactId}/profile` |
| `planning-mds/api/brain-api.yaml` | Two paths, `Packages` tag, `info.version` 0.8.0; 400/401/404/503 ProblemDetails as on `/content/{artifactId}` |
| `planning-mds/schemas/ontology-release-manifest-v1.schema.json` | Optional top-level `profiles_digest`; slot item shape unchanged |
| `scripts/contracts/sources.yaml` (+ regenerated `schemas/contracts/v1/**`, `brain_contracts/resources/v1/**`, `generated/contracts_v1.py`) | Publish new schemas via `scripts/contracts/generate.py`; no hand edits |
| `scripts/validation/validate_semantic_examples.py`, `planning-mds/examples/README.md`, `planning-mds/domain/glossary.md` | S0008 AC4 entries and case validation |

## New Files

| Path | Purpose |
|---|---|
| `engine/packages/brain-ontology/src/brain_ontology/profiles.py` | Pure: load/validate/normalize profile, digest, `matches`, `overlaps`, `resolve_modules`, `check_against_release` |
| `engine/packages/brain-documents/` (`brain_documents`: `classification.py`, `selection.py`, `packages.py`, `completeness.py`, `store.py`, `errors.py`) | Runtime records and services over SQLAlchemy Core; `completeness.evaluate` is pure |
| `engine/apps/api/src/brain_api/routes/packages.py` | `GET /packages/{packageId}` |
| `engine/migrations/versions/0020_f0014_document_profiles.py` | DDL below |
| `ontology/modules/{insurance-documents,loss-run,loss-run-property,loss-run-casualty,loss-run-workers-comp}/module.yaml`, `changes.yaml` | From the design file |
| `profiles/documents/<id>.v1.yaml` (seven) | From the design file |
| `ontology/releases/insurance-documents/1/release.yaml` + six compiled outputs (`profiles.json` new) | Composed release |
| `planning-mds/schemas/document-profile-authoring-v1.schema.json`, `document-profile-read-v1.schema.json`, `package-completeness-v1.schema.json` | Authored contracts |
| `scripts/validation/f0014_profile_cases.py` | S0008 case command (isolated PostgreSQL) |
| `engine/packages/brain-ontology/tests/test_f0014_*.py`, `engine/packages/brain-documents/tests/`, `engine/tests/integration/test_f0014_*.py`, `neuron/packages/brain-ingestion/tests/test_f0014_*.py` | Unit, integration and worker proofs |

## Step 1 — Profile contract and compiler (S0001, S0003 AC2–AC4)

1. `profiles.load(path)` validates against `document-profile-authoring/v1` (AJV/Python parity via F0011 runtime); unknown fields → `PROFILE_SCHEMA_INVALID`; `version` integer ≥ 1.
2. Kind rules → `PROFILE_KIND_FIELD_INVALID` (`expected_components` on a document profile; `match`/`sections` on a package).
3. Normalize: sort sets and keys, JCS; `digest = sha256_jcs(normalized)`.
4. `check_against_release(profile, release)`: every module ID is a release member (`PROFILE_MODULE_UNKNOWN`); every match/conditional value is a `code_value` whose `code_of` is the key's code list (`PROFILE_CODE_UNKNOWN`); key without a code list (`PROFILE_KEY_UNSUPPORTED`); conditional key not in `match` or value not in its allowed set (`PROFILE_CONDITIONAL_INVALID`); section route not in `v0_1_supported_routes` (`ROUTE_NOT_ACTIVATED`, message names F0066's parity gate); package `completeness_rule` not a release constraint (`PROFILE_RULE_UNKNOWN`).
5. Pairwise `overlaps` over document profiles → `PROFILES_OVERLAP` naming both IDs.
6. `PROFILE_VERSION_CONFLICT` when `<id>@<version>` exists in any committed release lock under `ontology/releases/**/profiles.json` with another digest.
7. A standalone `brain_ontology.cli validate-profile <files>` runs steps 1–3 offline (S0001 AC7); steps 4–6 run in `compile`.

## Step 2 — Release content (S0002, S0003 AC1, AC3)

Copy the module and profile designs; set `gl-declarations` `extraction.schema_sha256` from `PROFILES["gl-limits-a"].schema_sha256`; compile; `compile --check` all three releases in CI. Expected `artifact_slots.profiles`: seven refs.

## Step 3 — Migration 0020 and install (S0003 AC5–AC7)

All tables: `tenant_id`, `knowledge_base_id`, composite FKs to `knowledge_base(id, tenant_id)` and parents' `(id, tenant_id, knowledge_base_id)`, `brain_f0014_append_only()` triggers (UPDATE/DELETE/TRUNCATE), same privilege grants as 0017.

```sql
CREATE TABLE document_profile (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, knowledge_base_id uuid NOT NULL,
  release_id uuid NOT NULL, profile_id text NOT NULL, version integer NOT NULL CHECK (version >= 1),
  kind text NOT NULL CHECK (kind IN ('document','package')), digest char(64) NOT NULL, normalized jsonb NOT NULL,
  created_at timestamptz NOT NULL, UNIQUE (tenant_id, knowledge_base_id, release_id, profile_id),
  UNIQUE (id, tenant_id, knowledge_base_id),
  FOREIGN KEY (release_id, tenant_id, knowledge_base_id) REFERENCES ontology_release(id, tenant_id, knowledge_base_id));
CREATE TABLE document_classification (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, knowledge_base_id uuid NOT NULL,
  artifact_id uuid NOT NULL, document_version_id uuid NOT NULL, document_kind text NOT NULL, line_of_business text,
  form_identifier jsonb, form_edition text, basis text NOT NULL CHECK (basis = 'DECLARED'), release_id uuid NOT NULL,
  declared_by uuid NOT NULL REFERENCES principal(id), attributed_to uuid REFERENCES principal(id),
  supersedes uuid, change_reason text, rationale text, recorded_at timestamptz NOT NULL,
  CHECK ((supersedes IS NULL AND change_reason IS NULL) OR (supersedes IS NOT NULL AND change_reason = 'corrected'
         AND length(rationale) > 0)),
  UNIQUE (id, tenant_id, knowledge_base_id));
CREATE UNIQUE INDEX uq_f0014_classification_successor ON document_classification (supersedes) WHERE supersedes IS NOT NULL;
CREATE UNIQUE INDEX uq_f0014_classification_first ON document_classification (tenant_id, knowledge_base_id, document_version_id) WHERE supersedes IS NULL;
CREATE TABLE document_profile_selection (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, knowledge_base_id uuid NOT NULL,
  artifact_id uuid NOT NULL, document_version_id uuid NOT NULL, classification_id uuid NOT NULL, release_id uuid,
  outcome text NOT NULL CHECK (outcome IN ('SELECTED','REJECTED')), reason text, profile_row_id uuid,
  resolved_modules jsonb NOT NULL, extraction_ref text, extraction_schema_sha256 char(64), job_id uuid,
  recorded_at timestamptz NOT NULL,
  CHECK ((outcome = 'SELECTED' AND reason IS NULL AND profile_row_id IS NOT NULL AND extraction_ref IS NOT NULL)
      OR (outcome = 'REJECTED' AND reason IN ('NO_ACTIVE_RELEASE','NO_PROFILE','AMBIGUOUS_PROFILE','EXTRACTION_PROFILE_UNBOUND') AND job_id IS NULL)));
CREATE TABLE document_package (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, knowledge_base_id uuid NOT NULL,
  package_profile_row_id uuid NOT NULL, policy_identifier jsonb NOT NULL, policy_identifier_key text NOT NULL,
  term_start date NOT NULL, term_end date NOT NULL CHECK (term_end > term_start), declared_by uuid NOT NULL,
  attributed_to uuid, created_at timestamptz NOT NULL,
  UNIQUE (tenant_id, knowledge_base_id, policy_identifier_key, term_start, term_end));
CREATE TABLE document_package_member (package_id uuid NOT NULL, tenant_id uuid NOT NULL, knowledge_base_id uuid NOT NULL,
  artifact_id uuid NOT NULL, document_version_id uuid NOT NULL, added_by uuid NOT NULL, added_at timestamptz NOT NULL,
  PRIMARY KEY (package_id, document_version_id));
CREATE TABLE package_completeness_result (id uuid PRIMARY KEY, package_id uuid NOT NULL, tenant_id uuid NOT NULL,
  knowledge_base_id uuid NOT NULL, sequence bigint NOT NULL CHECK (sequence >= 1),
  state text NOT NULL CHECK (state IN ('COMPLETE','INCOMPLETE','UNDETERMINED')), components jsonb NOT NULL,
  processing jsonb NOT NULL, source_freshness timestamptz, inputs_digest char(64) NOT NULL,
  cause text NOT NULL CHECK (cause IN ('declared','member_added','run_imported','recompute')),
  recorded_at timestamptz NOT NULL, UNIQUE (package_id, sequence));
ALTER TABLE semantic_interpretation_run ADD COLUMN document_profile_selection_id uuid
  REFERENCES document_profile_selection(id);
```

Install of a release with profiles inserts one `document_profile` row per profile in the install transaction (idempotent re-install). Activation and rollback are unchanged F0012 commands; `active_profiles` joins the latest `ontology_release_selection`.

## Step 4 — Classification and selection (S0004, S0005)

Submission transaction, in order (all inside the existing `source_submission` advisory lock):

1. Validate flags → `DOCUMENT_KIND_REQUIRED`; `FORM_IDENTIFIER_REQUIRED` for coverage-form/endorsement kinds (R4). Nothing written on failure.
2. Authorize `ingest` on the artifact through `DocumentJobAuthorization.decide` (existing). Deny → generic not-found exit, no write.
3. Resolve the active release (`NO_ACTIVE_RELEASE`, nothing written) and codes (`CLASSIFICATION_CODE_UNKNOWN`, `CLASSIFICATION_KEY_UNSUPPORTED`).
4. Insert `document_classification` (first, or a correction with `supersedes` = current row; missing reason → `CHANGE_REASON_REQUIRED`). An identical resubmission of the current values inserts nothing. Unique-index violation on concurrent corrections → retry once by reloading current, then report conflict.
5. Select: `matches` over active document profiles. 0 → `NO_PROFILE`; >1 → `AMBIGUOUS_PROFILE`; extraction binding null → `EXTRACTION_PROFILE_UNBOUND`. Insert the selection row (SELECTED or REJECTED) and an `audit_event` (action `ingest`, outcome, reason).
6. On SELECTED only: enqueue with the extended payload; set `job_id` on the selection in the same transaction. A correction alone enqueues nothing (A5).

Lease (neuron worker): reload selection by `profile_selection_id`; require `outcome = SELECTED`, equal profile ref/digest/extraction binding and same tenant/KB; else terminal `queued profile selection changed`. Retries reuse it (S0005 AC6).

Import (engine): `run_configuration.(profile_id, profile_version)` must equal the selection's `extraction_ref`; else `ArtifactIntegrityError("interpretation profile mismatch")` and no publication. Write `document_profile_selection_id` on the run.

## Step 5 — Packages and completeness (S0006)

- `--declare-package --policy-number <scheme:type:value> --term-start --term-end --package-profile gl-policy-package [--member <artifactId>…]`: authorize `ingest` on every member; `PACKAGE_PROFILE_UNKNOWN`, `PACKAGE_EXISTS`, `MEMBER_SCOPE_INVALID`, `MEMBER_KIND_INVALID` (loss-run member). Insert package, members, first result (`cause=declared`), audit.
- `--add-member`: duplicate document version is a no-op; new member → result (`cause=member_added`).
- `completeness.evaluate(profile, members, assertions, runs) -> Result` (pure): implements the D5 rules from ADR-0085 and the `gl-policy-package` components. Component entries: `{id, status: RECEIVED|MISSING|UNDETERMINED, expected: {document_kind, form?}, received_by?: artifactId, reason?}`. `processing`: per member `{artifact_id, latest_run_status | NOT_PROCESSED}`. `source_freshness`: max first-classification `recorded_at` over members.
- Write a result only when `inputs_digest` differs from the latest row; the importer hook runs after the run's assertions commit, in the same transaction (`cause=run_imported`); `--recompute-package` runs it on demand (`cause=recompute`).

## Step 6 — Read routes (S0007)

| Route | Authorization | 200 body | Errors |
|---|---|---|---|
| `GET /content/{artifactId}/profile` | `AuthorizationExecution.read` on `content_artifact` `read` for the artifact | `document-profile-read/v1`: `classification` (current), `classification_history[]`, `selections[]` (outcome, reason, profile ref/digest, release ref, modules, extraction ref, recorded_at) | 400 malformed ID; 401; 404 absent/denied/cross-scope; 503 authorization unavailable |
| `GET /packages/{packageId}` | Load members server-side; `read` on every member artifact in one `decide(keys=[...])`; all must allow | `package-completeness/v1`: package identity, policy identifier, term, profile ref, latest result (state, components, processing, freshness, recorded_at, sequence) | as above; any member denial → 404 |

GET only; other methods 405 by FastAPI routing. No recompute on read (S0007 AC6). Audit is the existing decision audit.

## Mutation Traceability

| Story interaction | Entry point → action | Service | Record | Authorization | Concurrency | Validation failure | Audit | Test expectation |
|---|---|---|---|---|---|---|---|---|
| S0004 declare | `worker_cli --enqueue … --document-kind` | `brain_documents.classification.declare` | `document_classification` | `ingest` on artifact | submission advisory lock; first-row unique index | named reason, nonzero exit, nothing written | `audit_event` | fresh read via route returns it |
| S0004 correct | `--correct-classification --change-reason corrected --rationale` | `classification.correct` | new row `supersedes` | `ingest` | successor unique index | `CHANGE_REASON_REQUIRED` | `audit_event` | history shows both; earlier run unchanged |
| S0005 select | same submission | `selection.select` | `document_profile_selection` (+job) | `ingest`; `interpret` at lease | same transaction as enqueue | REJECTED reason, no job | `audit_event` | payload/run equality |
| S0006 declare/add | `--declare-package`, `--add-member` | `packages.declare/add_member` | package, member, result | `ingest` on each member | package natural-key unique | named reason | `audit_event` | result sequence advances |
| S0006 recompute | importer hook; `--recompute-package` | `packages.recompute` | result | importer txn / `ingest` | `(package_id, sequence)` unique | n/a | result row | digest-gated, no duplicate |

## Acceptance Criteria to Implementation / Proof Map

| Story | ACs | Proof |
|---|---|---|
| S0001 | AC1–AC7 | `test_f0014_profiles.py` fixtures per reason; offline validator run |
| S0002 | AC1–AC6 | module fixtures, duplicate/predicate rejection, `compile --check` |
| S0003 | AC1–AC7 | compile rejections, impact diff, `test_f0014_release_install.py` (PostgreSQL) |
| S0004 | AC1–AC7 | `test_f0014_classification.py` (PostgreSQL, concurrency, idempotency, cross-scope) |
| S0005 | AC1–AC7 | `test_f0014_selection.py`, worker lease tests, importer mismatch test |
| S0006 | AC1–AC7 | `test_f0014_completeness.py` (pure) + PostgreSQL package tests; no-fact query |
| S0007 | AC1–AC6 | API tests per case; schema validation of responses |
| S0008 | AC1–AC5 | `scripts/validation/f0014_profile_cases.py`, CI logs, coverage |

## Phase B Reconciliation (story text amended with this plan)

1. **R1 — S0005 AC1:** selection happens at submission and is verified at lease (ADR-0085 D4), not made at lease. Reason: request-key idempotency and retry pinning.
2. **R2 — S0005 AC3:** a rejection stops the submission (no job), and `EXTRACTION_PROFILE_UNBOUND` is a fourth reason until F0015 compiles templates. Only `gl-declarations@1` is runnable in v0.1.
3. **R3 — S0005 AC4:** the run records its `document_profile_selection_id`; its extraction-profile pair equals the selection's binding (master blueprint §28 keeps document and extraction profile identity separate).
4. **R4 — S0004 AC2:** a coverage form or endorsement without a form identifier is rejected, because A8 matching needs it.
5. **R5 — S0006 AC6:** edition must match only when the expected component states one; the trigger-matched coverage form states none (F0013 rule).
6. **R6 — S0007 AC3:** reads use the existing per-artifact content read decision (tenant/KB plus F0002 labels and ACLs); a package is visible only when every member is readable. This is stricter than A13's tenant/KB scope and satisfies its EX-OWN-002 boundary now.
7. **Existing assembly plan:** none existed; nothing overwritten. **PRD conflict:** none; A1–A13 hold. AC count stays 52.
8. **Authorization:** no new role, resource type or grant.

## Scope Breakdown and Handoffs

| Role | Scope |
|---|---|
| Backend Developer | Steps 1, 3–6 (engine) |
| AI Engineer | Step 4 neuron submitter/worker changes (no model or prompt change) |
| Quality Engineer | Proof map, S0008 case command |
| DevOps | CI `compile --check` for three releases, migration in Compose stack |
| Frontend Developer | Regenerated contract snapshots only; no UI |

Handoffs: F0015 (replace extraction binding; templates in release slots), F0016 (run scope uses selection; schedule assertions), F0022/F0023 (routes), F0066 (route activation), F0031 (editing).

## Integration Checkpoints and Completion Criteria

1. After Step 2: three releases `--check` byte-identical; seven profile refs in the manifest.
2. After Step 4: on PostgreSQL, the GL declarations fixture enqueues with a selection; loss-run fixtures reject `EXTRACTION_PROFILE_UNBOUND` with recorded modules (§7/§83 sets); importer mismatch fails closed.
3. After Step 5: EX-OWN-002 `INCOMPLETE`, complete and undetermined fixtures; zero rows in fact tables added by completeness.
4. After Step 6: route matrix green; OpenAPI and schemas validated by `scripts/contracts/check.py`.
5. Coverage ≥ 80% on changed executable code.

## Risks and Blockers

- Activating `insurance-documents@1` changes the KB's active release; the impact report must show GL predicates unchanged. Mitigation: proof compares predicate lists.
- `--profile` removal changes the operator command line; existing scripts/tests that pass it must migrate in the same change.
- Importer hook adds work to the import transaction; measure import time before/after.

## DI Registration / Runtime Deployment

`brain_documents` is a new uv workspace member used by the API, worker and neuron submitter; `compose()` in `worker_cli.py` wires it. No new service or container.

## Required Role Matrix

| Role | Required | Reason |
|---|---|---|
| Backend Developer | Yes | Compiler, migration, services, routes |
| AI Engineer | Yes | Neuron submitter and worker lease changes |
| Quality Engineer | Yes | PostgreSQL and case proofs |
| Code Reviewer | Yes | Contract, runtime and migration changes |
| Security Reviewer | Yes | New read routes and multi-artifact authorization |
| DevOps | Yes | CI release checks, migration |
| Frontend Developer | Yes | Generated contract delivery; no UI |
| Architect | Yes | G0 reconciliation and ADR-0085 proof |

## Knowledge-Graph Binding Plan

Pre-build prediction; G7 reconciles against the diff. New nodes: `capability:document-profile-release`, `capability:document-profile-selection`, `capability:package-completeness`; entities `entity:document-profile`, `entity:document-classification`, `entity:document-profile-selection`, `entity:document-package`, `entity:package-completeness-result`; `adr:0085`. Code bindings (`kg-source/bindings/f0014.yaml`) and endpoint/schema nodes are added at G7 when the paths exist.
