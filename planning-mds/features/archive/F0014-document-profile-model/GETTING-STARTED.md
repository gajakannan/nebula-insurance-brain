# F0014 — Document Profile model — Getting Started

**Status:** Done / Archived 2026-12-19; implemented in feature run `2026-12-18-bfac554b`. The commands below were run in that run's validation containers, against the local Compose PostgreSQL. Its evidence is under `planning-mds/operations/evidence/runs/2026-12-18-bfac554b/`.

## Prerequisites

- Sibling checkouts: `nebula-agents` (framework session root) and this product repository, with `NEBULA_PRODUCT_ROOT` set to this repository's absolute path.
- The Compose stack (`docker compose up -d postgres`) and the validation images from `docker/contracts/Dockerfile` (`engine-validation`, `neuron-validation`). Converting documents inside a container needs Docling's system libraries. The run-local layer is `planning-mds/operations/evidence/runs/2026-12-18-bfac554b/artifacts/runtime/Dockerfile`.
- Migration 0020 applied (`cd engine/migrations && uv run --project .. alembic upgrade head`).
- `insurance-documents@1` installed and activated in the knowledge base through the F0012 commands. Its predecessor is `insurance-gl@1`.

## Key Files

| Concern | Path |
|---|---|
| Profile contract, validation, matching | `planning-mds/schemas/document-profile-authoring-v1.schema.json`, `engine/packages/brain-ontology/src/brain_ontology/profiles.py` |
| Release compile with profiles, impact diff | `engine/packages/brain-ontology/src/brain_ontology/compiler.py`, `impact.py` |
| Modules, profiles, composed release | `ontology/modules/{insurance-documents,loss-run,loss-run-property,loss-run-casualty,loss-run-workers-comp}/`, `profiles/documents/*.v1.yaml`, `ontology/releases/insurance-documents/1/` |
| Migration and rows | `engine/migrations/versions/0020_f0014_document_profiles.py`, `engine/packages/brain-persistence/src/brain_persistence/document_models.py` |
| Runtime services | `engine/packages/brain-documents/src/brain_documents/` (classification, selection, completeness, packages, authority, reads, store, audit) |
| Submitter and worker | `neuron/packages/brain-ingestion/src/brain_ingestion/{submission,document_worker,content_workflow,worker_cli}.py` |
| Engine seams | `engine/apps/worker/src/brain_worker/{document_delivery,content_publication}.py`, `engine/packages/brain-jobs/src/brain_jobs/queue.py` |
| Read routes and contracts | `engine/apps/api/src/brain_api/routes/{content,packages}.py`, `planning-mds/schemas/{document-profile-read,package-completeness}-v1.schema.json`, `planning-mds/api/brain-api.yaml` |
| Case command | `scripts/validation/f0014_profile_cases.py`, `neuron/tests/integration/test_f0014_cases.py` |

## Commands

```bash
# Offline profile validation and byte-identical release recompile (S0001, S0003, S0008 AC3)
uv run --project engine python -m brain_ontology.cli --root . validate-profile profiles/documents/*.yaml
for r in foundation insurance-gl insurance-documents; do
  uv run --project engine python -m brain_ontology.cli --root . compile --check ontology/releases/$r/1/release.yaml
done

# Trusted submission with a declared classification (S0004/S0005); prints "<job-id> <job mode>"
python -m brain_ingestion.worker_cli --policy-dir planning-mds/security/policies --enqueue dec.pdf \
  --tenant <tenant> --knowledge-base <kb> --classification internal \
  --document-kind insurance.document-kind.declarations \
  --line-of-business insurance.line-of-business.general-liability --attributed-to <operator>
# Correction (no job is enqueued): add --correct-classification --change-reason corrected --rationale "<why>"

# Packages (S0006); prints "<package-id> <state>"
python -m brain_ingestion.worker_cli --policy-dir planning-mds/security/policies --declare-package \
  --tenant <tenant> --knowledge-base <kb> --policy-number naic:policy-number:GL-1 \
  --term-start 2026-01-01 --term-end 2027-01-01 --member <artifact> [--member <artifact> ...]
# --add-member <package-id> --member <artifact>    |    --recompute-package <package-id>

# Reads (S0007): GET /content/{artifactId}/profile and GET /packages/{packageId}

# Case command (S0008 AC1/AC2): owned databases, real Docling conversion, recorded model
BRAIN_MIGRATION_ADMIN_URL=postgresql+psycopg://brain:brain@localhost:5432/brain \
  uv run --no-sync --project neuron python scripts/validation/f0014_profile_cases.py --output receipt.json
```

Exit codes from `worker_cli`: 5 is a named F0014 refusal (the reason is printed), 6 is a generic `not_found` (missing authority or a cross-scope member), and 4 is `queue_depth_exceeded`.

## Gotchas

- Operators no longer pass `--profile`. The released profile is selected from the classification. `--classification` keeps its F0002 meaning: security labels, not document type.
- Legacy interpretation runs carry free-text `profile_id`/`profile_version`. They stay readable and are never backfilled. `enqueue_extraction` keeps the explicit-profile path, for the parse-once regression harness and the F0005 benchmark only.
- Coverage forms, forms schedules, endorsements and loss runs run content-only jobs until F0015 binds their templates: no run, no model call, and `ingest` authority only. The content-only path needs the supervised converter.
- A package is never `COMPLETE` while its forms schedule has no `COMPLETE` run with entries. Until F0016 exists, schedule entries are seeded through assertion admission, in the isolated proof database only.
- A classification correction recomputes every package containing the document version in the same transaction. Every recompute locks the package row first.
- `--declare-package` needs at least one `--member`, and a second declarations member is refused. Members are never removed.
- A correction rationale is returned to anyone who can read the artifact: keep it factual and free of sensitive content (SEC-F14-03).
- Only `TEMPLATE` sections can be released in v0.1 (`ROUTE_NOT_ACTIVATED` names F0066's parity gate).
