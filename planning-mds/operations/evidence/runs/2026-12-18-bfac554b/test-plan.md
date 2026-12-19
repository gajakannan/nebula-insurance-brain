# Test Plan — F0014 Document Profile model

- Run: `2026-12-18-bfac554b`
- Reviewer: Claude / Quality Engineer
- Date: 2026-12-19
- Result: PASS

## Strategy

The proofs follow the assembly plan's AC map. Pure rules (profile validation, matching, completeness, authority) are proved offline. Everything that depends on the database runs on PostgreSQL in owned, migrated databases: append-only triggers, partial unique indexes, the deferred member trigger, row locks, authorization, audit and the routes. The trusted submitter and worker are proved end to end in the neuron runtime with real Docling conversion and a recorded model transport. The S0008 case command reproduces the story cases from fresh submissions. No test uses a holdout, a real document or a live model.

## AC to proof map

| Story | ACs | Proof (file :: test) |
|---|---|---|
| S0001 | AC1–AC7 | `engine/packages/brain-ontology/tests/test_f0014_profiles.py` :: `test_s0001_*` (stable digest; five distinct named reasons; conditional key/value; OPEN data vs `ROUTE_NOT_ACTIVATED`; overlap naming both IDs; kind rules; offline with sockets refused; CLI failure output) |
| S0002 | AC1–AC6 | `test_f0014_profiles.py` :: `test_s0002_*` (exact deps; §8 concepts and location reuse; WC sourcing; Claim/Loss specialization and redeclaration refused; vocabulary-only fixture refuses a predicate; deterministic compile and IRI stable under relabel) |
| S0003 | AC1–AC4 | `test_f0014_profiles.py` :: `test_s0003_*` (seven refs and module membership; compile refusals; byte-identical recompile of 3 releases; version conflict; impact profile diff) |
| S0003 | AC5–AC7 | `engine/tests/integration/test_f0014_documents.py` :: `test_s0003_ac5_*`, `test_s0003_install_refuses_a_tampered_profiles_lock`, `test_s0003_ac6_ac7_*` |
| S0004 | AC1–AC7 | `test_f0014_documents.py` :: `test_s0004_*` (recorded fields and audit; refusals write nothing; key unsupported; correction supersedes and recomputes in its transaction; concurrent corrections serialize; cross-scope refused); `neuron/tests/integration/test_f0014_submission.py` :: resubmission idempotency, change reason, correction enqueues nothing, refusals |
| S0005 | AC1–AC8 | `test_f0014_documents.py` :: `test_s0005_*`; `neuron/packages/brain-ingestion/tests/test_f0014_worker.py` (job modes, lease verification terminal on every mismatch, content-only `ingest` only, zero model calls, unsupervised refusal); `test_f0014_submission.py` (INTERPRET payload/request key/decisions; loss-run module sets; content-only job with real Docling: artifact retained, no run, no outbox, no `interpret` decision); `engine/tests/integration/test_f0014_delivery.py` (importer binding equality) |
| S0006 | AC1–AC11 | `engine/packages/brain-documents/tests/test_f0014_completeness.py` (pure: EX-OWN-002, COMPLETE, UNDETERMINED reasons, edition rule R5, correction effect, trigger set empty/one/conflict/same-value, processing statuses, require_all empty-deny); `test_f0014_documents.py` :: `test_s0006_*` (declaration refusals, digest gating, deferred member trigger, correction vs recompute serialize on the package lock, no fact rows) |
| S0007 | AC1–AC6 | `test_f0014_documents.py` :: `test_s0007_*` (reads; uniform 404 incl. restricted member, revoked membership, empty member set without a decision; 405/422; 401); `engine/tests/integration/test_f0014_contracts.py` (bundle and OpenAPI publish; observed responses validate) |
| S0008 | AC1–AC5 | `scripts/validation/f0014_profile_cases.py` → `neuron/tests/integration/test_f0014_cases.py` (AC1, AC2); CI recompile and validate-profile steps (AC3); `planning-mds/examples/document-profiles.md` + `validate_semantic_examples.py` (AC4); full engine and neuron suites and changed-line coverage (AC5) |

## Regression scope

The full engine suite (PostgreSQL), the full neuron suite (PostgreSQL, Docling runtime), contract conformance (Python, generated models and AJV), and the scripts validation, contracts and kg suites. Docker-calling restore suites run on the host.

## Environments

The validation images were built from the worktree in this run: `brain-f0014-{engine,neuron,node,semantic}-head`, plus `brain-f0014-docling-head`, which adds Docling's system libraries through `artifacts/runtime/Dockerfile`. They run against Compose PostgreSQL 18.6. Restore suites and kg tests run on the host, because they call `docker` and `git`.

## Out of scope

UI (none). OPEN routes (F0066). Schedule runs (F0016). Extraction templates (F0015). Process isolation of the converter (F0005's proof; here the supervisor is replaced by an in-process stand-in that calls the same adapter).
