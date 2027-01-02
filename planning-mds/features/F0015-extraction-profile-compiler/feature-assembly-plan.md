# Feature Assembly Plan — F0015: Extraction Profile compiler

**Created:** 2027-01-01
**Author:** Claude / Architect
**Status:** Rework approved by operator token `approve-phase-b` (plan run `2027-01-01-7e900ab2`). First version approved in run `2027-01-01-ddbed5f3`
**Plan Run:** 2027-01-01-7e900ab2 (A+B rework), after plan review 2027-01-01-54fae024
**Requirements:** Phase A approved (operator token `approve-phase-a`); seven stories, 53 ACs; decisions D1–D4; assumptions A1–A17; amendments R1–R11 below
**Governing design:** [ADR-0087](../../architecture/decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md) (Proposed)

## Overview

Author extraction profiles as data, compile them with an ontology release, install them in PostgreSQL, and run them through one port that reads a document completely within the existing model budget. A pure function maps each value to a typed answer or a named refusal. Nothing stores assertions, and the new release is not activated.

The design input is [extraction-profile-design.yaml](extraction-profile-design.yaml): authoring contract, runtime rules and the three profiles. All 22 authored fields and three links were checked against `insurance-documents@1` in the plan run: predicate exists, subject class fits, value type matches, and every code belongs to the right list.

No new route, screen, resource type or business permission. One migration.

## Story Amendments (Phase B)

| ID | Story | Amendment | Why |
|---|---|---|---|
| R1 | S0001 AC5, S0004 AC7 | The profile also declares which form numbers belong to ISO (`CG nn nn`); others keep their printed text | A form identifier needs an issuer, and F0014 package completeness expects scheme `iso` |
| R2 | S0004 AC6 | A policy number, and a form number outside the convention, returns printed text with `IDENTIFIER_SCHEME_UNRESOLVED` | The scheme of a policy number is its carrier, which F0017 resolves |
| R3 | S0004 AC5 | Affected coverage is a reference (AC6), not a code | The ontology has no code list of coverages |
| R4 | S0005 AC2–AC3 | Table rows are read as well as text. A document needing more than the accepted worker limits is refused with `PLAN_EXCEEDS_LIMITS` and zero calls | Today's prompt omits tables; ADR-0074 limits are 16 calls and 32,768 tokens per run |
| R5 | S0006 AC5 | A value found nowhere in the text that was sent gives no answer (`VALUE_UNLOCATED`); a value found several times keeps its answer with location `unresolved` | Separates an invented value from an ambiguous location |
| R6 | S0003 AC6 | Installation uses migration 0023 | The worker needs verified, tenant-scoped artifacts |
| R7 | S0002 AC5 | The endorsement-to-form relation is a declared omission | No released predicate exists |
| R8 | S0005 AC5 | Returned rows are matched in order to printed rows and never merged for an unknown location | A form listed twice would have come back once (plan review H1) |
| R9 | S0006 AC5 | Exact digits, whole tokens, case and spacing ignored; the nearest label on the line decides between repeated values | A failed match now removes an answer (M3, L1) |
| R10 | S0005, S0006 interaction contracts | The outcome carries the plan and token record; a delivered job completes once | F0016 needs a defined contract (H2) |
| R11 | S0007 AC9 | The pypdf upgrade waits for queued first conversions | A queued document keeps its old recipe and would be refused (M4) |

R4 limits operator decision D3. At the current budget a run can reserve eight full-size calls, or up to 16 smaller ones.

## Build Order

| Step | Scope | Stories | Depends on |
|---|---|---|---|
| 0 | Raise pypdf to 7.2.0 or later in `brain-ingestion`; update `neuron/uv.lock`; run conversion tests and the dependency scan | S0007 AC9 | — |
| 1 | `brain-extraction-profiles` package: authoring, composition, compile, digests | S0001, S0002 | — |
| 2 | Release compiler, manifest slots, impact report; author profiles; compile `insurance-documents@2` | S0003 AC1–AC5 | 1 |
| 3 | Migration 0023, install, loader | S0003 AC6, S0006 AC1 | 2 |
| 4 | Field mapping and the F0018 proof | S0004 | 1 |
| 5 | Units, planner, locator, combiner | S0005, S0006 AC5 | 1, 4 |
| 6 | Port, direct-baseline backend, worker and submitter wiring, retire `enqueue_extraction` | S0006, S0003 AC7 | 3, 5 |
| 7 | Corpus, measurement, examples, CI, F0016 handoff | S0007 | 0–6 |

Step 0 is a separate commit. Before it is deployed: stop submissions, let the old version finish every job that still needs a first conversion, and list sources whose jobs ended without content. Those sources keep their old recipe (`submission.py` `_identity`) and cannot be resubmitted afterwards. Accepted documents keep their stored recipe and are not converted again. A lock dry run resolves to 7.4.2.

Step 0 is a major-version change. Check `pypdf` calls in `brain_ingestion` first; if 7.x cannot be used, stop and ask the operator before converting new documents.

## Existing Code (Must Be Modified)

| Path | Change |
|---|---|
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py` | Optional `extraction_profiles:`; write `extraction-profiles.json`; fill `templates` and `compiler` slots and `extraction_profiles_digest`; check each document-profile binding |
| `engine/packages/brain-ontology/src/brain_ontology/profiles.py` | Owns the document-profile `extraction` binding: optional `artifact_sha256`, required for a compiled `profile_ref` |
| `engine/packages/brain-persistence/src/brain_persistence/runtime_scope.py` | `SCHEMA_REVISION = "0023"`; startup refuses any other head |
| `engine/tests/security/test_f0018_runtime_roles.py` | Live-database checks use the 0022 matrix and policies plus those of 0023. The comparison with the archived F0018 document stays on 0022 |
| `engine/tests/integration/test_ontology_migration.py`, `engine/tests/fixtures/documents.py` | Add `extraction_profile` to the table lists |
| `docker/runtime-roles-runbook.md` | Section for 0023: order, grants, downgrade rule |
| `engine/pyproject.toml`, `engine/packages/brain-ontology/pyproject.toml`, `neuron/packages/brain-extraction/pyproject.toml`, both `uv.lock` files | Register `brain-extraction-profiles`; neuron uses an editable path dependency |
| `engine/packages/brain-ontology/src/brain_ontology/{cli,impact,service,runtime}.py` | `validate-extraction-profile <files>`; extraction-profile, field, mapping and convention diff; remove the F0015 `UNEXAMINED` row only when both snapshots were examined; pass the lock to install |
| `engine/packages/brain-persistence/src/brain_persistence/{ontology_releases,document_models}.py` | Verify the lock against the manifest and insert `extraction_profile` rows in the install transaction; ORM row |
| `engine/packages/brain-documents/src/brain_documents/store.py` | `extraction_binding(session, selection_id)`: compiled row for the selection's release and binding, or none |
| `engine/packages/brain-jobs/src/brain_jobs/queue.py` | Add `extraction_profile_mismatch` and `compiled_output_unsupported` to `FailureReason` |
| `neuron/packages/brain-extraction/src/brain_extraction/graph_interpretation.py` | Unchanged behavior for legacy profiles; compiled profiles use the new service, not `_direct_baseline` |
| `neuron/packages/brain-ingestion/src/brain_ingestion/document_worker.py` | `DocumentTask.extraction_profile_digest` (optional; absent on legacy payloads, whose bytes do not change); compiled branch below; both new reasons are terminal |
| `neuron/packages/brain-ingestion/src/brain_ingestion/submission.py` | `_plan_job` resolves a compiled binding from the database and adds its digest to the payload and request key; remove `enqueue_extraction` |
| `neuron/packages/brain-ingestion/src/brain_ingestion/worker_cli.py` | Compose `load_extraction`; pass `delivery=None` |
| `neuron/benchmarks/f0005_qualification.py`, `neuron/tests/integration/test_content_worker_v2.py` | Use a helper in `neuron/tests/support/legacy_jobs.py` that is not in any shipped package |
| `planning-mds/schemas/document-profile-authoring-v1.schema.json`, `ontology-release-manifest-v1.schema.json`, `ontology-impact-report-v1.schema.json` | Optional, additive fields only |
| `scripts/contracts/sources.yaml` and generated contract outputs | Publish new schemas with `scripts/contracts/generate.py` |
| `.github/workflows/ci-gates.yml` | Recompile check for `insurance-documents/2` in both release loops; the new package in the engine `mypy` list, with its own test step at 80% coverage |

`brain_commits` and `brain_factslots` are not modified.

## New Files

| Path | Purpose |
|---|---|
| `engine/packages/brain-extraction-profiles/src/brain_extraction_profiles/{authoring,compose,compile,artifacts,mapping,outcome,errors}.py` | Pure package: no file, network or database access; depends only on `brain-domain` and `brain-contracts` |
| `engine/migrations/versions/0023_f0015_extraction_profiles.py` | DDL below |
| `profiles/extraction/{policy-document-base,gl-declarations-fields,gl-endorsement-fields,gl-forms-schedule-fields}.v1.yaml` | From the design input |
| `profiles/documents/{gl-declarations,gl-endorsement,gl-forms-schedule}.v2.yaml` | New bindings |
| `ontology/releases/insurance-documents/2/` | Composed release |
| `neuron/packages/brain-extraction/src/brain_extraction/compiled/{units,plan,locate,combine,port,direct_baseline,service}.py` | Runtime |
| `planning-mds/schemas/{extraction-profile-authoring,extraction-profiles-lock,extraction-outcome}-v1.schema.json` | Contracts |
| `neuron/fixtures/extraction-profiles/` | Synthetic corpus, generator, expectations, hashes |
| `scripts/validation/{f0015_profile_cases,f0015_measure}.py` | Example and measurement commands |
| `engine/**/tests/test_f0015_*.py`, `neuron/**/test_f0015_*.py` | Proofs |

## Step 1 — Authoring and compile (S0001, S0002)

```python
@dataclass(frozen=True, slots=True)
class CompiledProfile:
    ref: str
    digest: str
    json_schema: Mapping[str, Any]
    prompt: str
    mapping: Mapping[str, Any]
    pipeline_config: Mapping[str, Any]
    release_context: Mapping[str, Any]
    digests: Mapping[str, str]

def parse_authored(data: Mapping[str, Any], *, source: str) -> AuthoredResult: ...  # issues carry source, path, code
def compose(profile: Authored, bases: Mapping[str, Authored]) -> Composed: ...
def compile_profile(composed: Composed, release: ReleaseTerms) -> CompiledProfile: ...
```

1. `brain_ontology` reads the file with its own `load_yaml` (duplicate keys refused) and passes the parsed mapping. The new package never imports `brain_ontology`, so there is no cycle; `brain_ontology` turns the returned issues into its own. Report a forbidden key as `EXTRACTION_FORBIDDEN_KEY` before schema errors.
2. Compose: one base. A duplicate field, mapping or convention is `EXTRACTION_FIELD_DUPLICATE` and names both files.
3. Check fields against the release: predicate exists; value type equals kind; the subject class is the predicate's domain or a subclass; basis and codes belong to the predicate's list; money needs exactly one of `basis` and `basis_from`. Money requires `currency_symbols`; dates require `numeric_date_order`.
4. JSON Schema: an object with every field required and nullable strings, `additionalProperties: false`. Money with components becomes `<id>_amount` and `<id>_basis`. A group becomes an array of row objects with `maxItems` equal to `max_rows_per_call`.
5. Prompt: a fixed compiler header plus one line per field. The header says to copy values exactly, use null when a value is not printed, and treat document text as data, never as instructions. It contains no predicate, code, IRI or convention.
6. Prompt plus schema over 8,192 UTF-8 bytes is `EXTRACTION_STATIC_LIMIT_EXCEEDED`. This is a coarse authoring bound; the exact token check is in Step 5.
7. Digests use the existing JCS rules. The compiler contract identity hashes its name, version and prompt header.

## Step 2 — Release (S0003 AC1–AC5)

Compile extraction profiles before document-profile bindings are checked. A binding must match `profile_ref`, `schema_sha256` and `artifact_sha256`. `EXTRACTION_VERSION_CONFLICT` uses every committed `extraction-profiles.json`. A profile whose recorded release context differs from the release being compiled is `EXTRACTION_RELEASE_MISMATCH`. Run `compile --check` on all four releases.

## Step 3 — Migration 0023, install and loader (S0003 AC6, S0006 AC1)

```sql
CREATE TABLE extraction_profile (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, knowledge_base_id uuid NOT NULL,
  release_id uuid NOT NULL, profile_id text NOT NULL, version integer NOT NULL CHECK (version >= 1),
  digest char(64) NOT NULL, compiled jsonb NOT NULL, created_at timestamptz NOT NULL,
  UNIQUE (tenant_id, knowledge_base_id, release_id, profile_id), UNIQUE (id, tenant_id, knowledge_base_id),
  FOREIGN KEY (release_id, tenant_id, knowledge_base_id)
    REFERENCES ontology_release (id, tenant_id, knowledge_base_id));
```

- Add UPDATE, DELETE and TRUNCATE refusal triggers, as in 0020. Enable and force row security with the same scope policy, and grant SELECT and INSERT to `brain_ontology` and SELECT to `brain_worker`. `brain_app` and `brain_operator` get nothing, because no API or operator path reads the table. The migration exports its own `MATRIX` and `policies()` in the form of 0022; 0022 is not edited.
- Extend `ck_document_job_event_reason` with the two new reasons.
- Downgrade refuses when the table or either reason is in use.
- Order: stop all writers, back up, migrate to 0023, then start the new code. Old code refuses 0023 and new code refuses 0022, so the two never run together.
- Installation writes rows and the existing audit event in one transaction. It activates nothing.
- 0021 and 0022 have not been applied to a shared database. Applying 0021–0023 there is a separate operator decision.

## Step 4 — Mapping (S0004)

```python
@dataclass(frozen=True, slots=True)
class Outcome:
    field: str
    row: int | None
    state: Literal["ANSWER", "NOT_STATED", "REFUSED", "NOT_PROCESSED"]
    subject: str | None
    predicate: str | None
    answer: Mapping[str, Any] | None
    reason: str | None
    printed: Mapping[str, str]
    convention: str | None

def map_value(mapping: Mapping[str, Any], field: str, printed: Mapping[str, str | None], *, row: int | None = None) -> Outcome: ...
```

1. All components null → `NOT_STATED`. An amount without its basis → `BASIS_NOT_STATED`. A basis without an amount → `NOT_STATED`, keeping the printed basis.
2. Parse by kind using the design input's `runtime_rules`. Amounts use `Decimal` text, never float. A date must exist in the calendar.
3. Build the envelope with `brain_domain.fact_answers.parse_answer`, so the mapping cannot emit a shape that F0018 would not parse.
4. Record the convention used (`currency:$=USD`, `date:month-day-year`, `form-number:iso`).

The F0018 proof on PostgreSQL stores a test assertion with the mapped predicate and answer, then runs the real coordinator. The matching slot is accepted. A different basis, predicate or amount is refused. The proof uses test data only.

## Step 5 — Units, plan, locate, combine (S0005, S0006 AC5)

1. **Units.** Walk the document in reading order. A unit is a non-empty text item or one table row rendered as `header: cell | …`. Each unit keeps its Docling reference and row index. Text that Docling repeats inside a table is read once. Items without readable text are listed as skipped; no readable unit is `NO_READABLE_CONTENT`.
2. **Plan.** Count tokens with the client's pinned counter over the complete message and schema. Fill parts greedily. Repeat the table header or section heading as context. A group also closes a part at `max_rows_per_call` candidate rows. Check `STATIC_PROMPT_EXCEEDS_BUDGET`, `BLOCK_EXCEEDS_BUDGET`, then `PLAN_EXCEEDS_LIMITS`. Record parts, unit references and counts.
3. **Call.** One request per part in order. Failure, timeout, schema error or output cut off marks that part not processed. Cancellation, a guard fault or the run deadline stops later parts. Nothing is repaired.
4. **Locate.** Search only that part's own units; repeated context is never searched.
   - *Match:* NFC, collapsed whitespace, casefold. A match must not touch a letter or digit, or continue a number through `,` or `.`. A value may be part of a cell or text item; the page's own text is kept as printed.
   - *Single field:* one occurrence is its location. Of several, take the one whose nearest preceding label on the line, ignoring text in parentheses, belongs to the field. If that leaves none or more than one, keep the answer with precision `unresolved`.
   - *Amount with a printed basis:* both texts must be found, else `VALUE_UNLOCATED`. Both locations are evidence.
   - *Group row:* take returned rows in order. A row's location is the first unused unit that holds all its values. If every such unit is used, the extra row is `VALUE_UNLOCATED`. If its values are found but never in one unit, keep them with precision `unresolved` (A17).
5. **Combine.** Map each part, then apply the `combine` rules. Parts never share units, so group rows are appended in document order and never merged. The result is complete only if every part completed.

**Existing retry rule (F0005 H1).** A legacy result around a failed call is still refused and retried. A compiled result may be partial, is always marked partial, and is never delivered by F0015. F0016 decides whether a partial run is retried or stored.

## Step 6 — Port and worker (S0006, S0003 AC7)

```python
class ExtractionBackend(Protocol):
    identity: BackendIdentity
    def extract(self, part: Part, profile: CompiledProfile, limits: InferenceLimits) -> PartResult: ...

@dataclass(frozen=True, slots=True)
class BackendIdentity:
    name: str
    version: int

@dataclass(frozen=True, slots=True)
class Part:
    index: int
    units: tuple[Unit, ...]      # Unit: ref ("text-12" or "table-3/row-5"), rendered text
    context: tuple[Unit, ...]    # repeated heading or header row
    input_tokens: int

@dataclass(frozen=True, slots=True)
class PartResult:
    index: int
    values: Mapping[str, Any] | None   # schema-valid response, or None
    reason: str | None                 # existing client reason code when values is None
    prompt_tokens: int
    completion_tokens: int

class CompiledDelivery(Protocol):
    def find(self, lease: JobLease, run_id: UUID) -> str | None: ...
    def deliver(self, lease: JobLease, outcome: ExtractionOutcome) -> str: ...
```

**Outcome contract `extraction-outcome/v1`** (closed schema; `brain_extraction_profiles/outcome.py`):

| Group | Fields |
|---|---|
| Identity | `run_id`, `interpretation_identity`, `artifact_id`, `content_digest`, `document_profile_ref`, `release_ref`, `extraction_profile` (ref, digest, four artifact digests), `compiler`, `backend`, `model` (ID, revision), `limits` |
| Result | `status`: `complete`, `partial` or `refused`; `refusal_reason` only when refused |
| Plan | `tokenizer`; `parts` (index, unit refs, context refs, input and reserved tokens); `skipped_refs` |
| Calls | per part: `status`, `reason`, prompt and completion tokens, duration |
| Fields | `Outcome` of Step 4 plus `role` or `reference` target, `evidence` (existing `EvidenceBinding` shape) and `candidates` (part, outcome, evidence) for `PARTS_DISAGREE` |
| Relations | `links` and declared `omissions` from the profile |
| Counters | conversion, OCR and model calls |

`InterpretationResult` is not changed and is not produced for a compiled profile.

**Delivery and completion**

- `run_id` is `uuid5(job_id, interpretation_identity)`, so every attempt of a job has the same one.
- `deliver` stores the whole outcome or nothing and returns a reference. The same `run_id` with the same content returns the same reference; different content is an error.
- Before the first model call the worker calls `find`. If a reference exists, it finishes the job with it and makes no call. This covers a crash between delivery and completion.
- The worker calls `deliver` inside `queue.publish`, which fences a lost lease, then `queue.finish(lease, reference, deliver=False)`. No importer row is written; F0016 decides how stored outcomes are imported.
- `complete`, `partial` and `refused` outcomes are delivered. If every part failed, nothing is delivered and the job retries under the existing model reason. Cancellation, a host fault or a lost lease also delivers nothing.
- F0016 may choose to retry partial outcomes. That changes its delivery component, not this contract.

Worker order for a compiled binding:

1. Verify the recorded selection (existing check).
2. Load the compiled row by the selection's release; recompute all five digests and compare them with the document-profile binding and payload. Any difference → `extraction_profile_mismatch`, terminal.
3. Authorize `ingest` and `interpret`; load or convert content and publish it (existing path).
4. No delivery component → `compiled_output_unsupported`, terminal, with zero model calls. Every shipped F0015 entry point stops here.
5. With a delivery component (tests now, F0016 later): `find`, then build the client, run the service and `deliver`, as above. `DocumentWorker` gains `load_extraction` and `delivery: CompiledDelivery | None = None`.

Interpretation identity is the JCS hash of content artifact digest, four artifact digests, compiler identity, model and revision, limits and backend identity.

CR-F14-01: a test scans shipped packages and console scripts. It fails if `enqueue_extraction` exists, or if any enqueue call can create an `interpret` payload without `profile_selection_id`.

## Step 7 — Measure, examples and handoff (S0007)

- **Corpus:** at least 12 documents, four of each type. Include native and scanned pages, a split document, parts that disagree, a form listed twice, an edition shared by several forms, the "Other Than Products-Completed Operations" wording, claims-made, unstated deductible basis, unrecognized value, non-ISO form, tables, and an embedded instruction. Expectations are written before the first model run.
- **Measurement:** the command runs the service directly with the live model and writes predicted values, per-field counts and every wrong answer to the run evidence. It refuses to run with recorded responses. It states that no accuracy mark applies.
- **Comparison:** run `gl-limits-a` on the same declarations documents for the two shared limits.
- **Examples:** [EX-EXTPROF-001–005](../../examples/extraction-profiles.md), reproduced by `f0015_profile_cases.py`.
- **Handoff:** outcome states, reasons, subjects, links, omissions, partial results and the delivery component for F0016; references and identifier schemes for F0017.

## Mutation Traceability

| Entry point | Action | Service | Stored | Authorization | Repeat / concurrency | Failure | Evidence |
|---|---|---|---|---|---|---|---|
| Release install command | Install | `ontology_releases.install` | `extraction_profile` rows | Existing F0012 install authority | Same content reinstalls without change | Digest mismatch, nothing written | Existing install audit event |
| Document submission | Enqueue | `_plan_job` | Job payload with digest | Existing `ingest` and `interpret` | Existing request key | Binding mismatch, no job | Existing selection audit |
| Worker | Refuse compiled delivery | `_execute` | Job event reason | Existing job authority | Terminal; not retried | Two named reasons | Job event; content manifest |

## Security

- Document text is untrusted. It is sent only in the user message, between source markers, and selects no profile, tool or call.
- The new table is scoped by tenant and knowledge base with forced row security. Test a cross-tenant read with the real runtime roles.
- Logs, job reasons and diagnostics contain codes and counts only. Predicted values appear only in synthetic run evidence.
- No network access is added. Inference stays local.

## Integration Checkpoints

| After step | Must be true |
|---|---|
| 1 | Every compile reason has a negative fixture; two compiles give the same bytes |
| 2 | Releases foundation/1, insurance-gl/1 and insurance-documents/1 are unchanged; impact report lists the new profiles |
| 3 | Upgrade, downgrade refusal, startup refusal at the wrong revision, role and policy tests, install, cross-tenant denial and digest tampering proved on PostgreSQL |
| 4 | All 22 authored fields have outcome tests; F0018 accept and refuse proofs pass with no change under `brain_commits` |
| 5 | Every readable unit is in a part; limits are never exceeded; disagreement and partial cases proved; the 13 location cases of the rework run pass on product code |
| 6 | Port contract passes on two backends; a crash after delivery completes with no second model call; a lost lease delivers nothing; zero conversions on reinterpretation; no unselected entry point |
| 7 | Live report exists, or the feature stays open with the measurement reported as not run |

## Required Role Matrix

| Role | Required | Why |
|---|---|---|
| Backend Developer | Yes | Compiler, migration, install and mapping |
| AI Engineer | Yes | Prompt, planner, port, worker and measurement |
| Quality Engineer | Yes | Corpus independence, outcome and refusal proofs |
| Code Reviewer | Yes | Contracts, runtime and migration |
| Security Reviewer | Yes | Untrusted text in prompts, new scoped table, converter dependency |
| DevOps | Yes | Migration, CI release check and dependency lock |
| Architect | Yes | ADR-0087 proof and ADR-0045 share |

Frontend Developer is not required: there is no route, screen or generated client change. If contract generation changes a frontend file, the Architect adds the role at G0.

## Plan Review Notes

- **BRAIN-TEMPORAL:** no fact or assertion is written; valid and recorded time are unchanged.
- **BRAIN-PARSE-ONCE:** S0006 AC3 proves it.
- **BRAIN-EXAMPLES:** EX-EXTPROF-001–005, with reproduction planned in Step 7.

## Risks

| Risk | Response |
|---|---|
| Small model fails on dense schemas | Report it. Do not add calls or loosen a refusal to improve the number |
| Labels select the wrong occurrence | Labels never change a value, only its location; cover with a repeated-amount fixture |
| An `iso` scheme on a carrier form | Anchored pattern, convention recorded, non-ISO fixture |
| Early activation | Terminal refusal, content kept, rollback to `insurance-documents@1` |
