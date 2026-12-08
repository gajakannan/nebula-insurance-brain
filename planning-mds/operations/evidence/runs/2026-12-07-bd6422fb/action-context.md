# F0010 closeout audit

Product root: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain (explicit user target).
Review run: 2026-12-07-bd6422fb.
FEATURE_ID: F0010. MODE: closeout-audit. FEATURE_RUN_ID: 2026-11-30-119eb5ab.
FEATURE_PATH: planning-mds/features/archive/F0010-change-and-retraction-semantics.
FEATURE_RUN_FOLDER: planning-mds/operations/evidence/runs/2026-11-30-119eb5ab.
DIFF_RANGE: 2976b50..270c521 (feature implementation plus two CI repairs on current checkout).
RUN_DEVOPS: yes (runtime/migration changes and disputed deployment follow-ups).
Scope: read-only; only this separate review run is writable. No implementation, planning, tracker, KG or canonical evidence repair.
Parallel roles: PM (root), Architect, QE/DevOps, Code Reviewer/Security.
Original manifest changed paths are below; current-head delta is also recorded.

- engine/apps/api/src/brain_api/deps.py
- engine/apps/api/src/brain_api/routes/facts.py
- engine/migrations/versions/0019_f0010_change_reason_check.py
- engine/packages/brain-contracts/src/brain_contracts/generated/contracts_v1.py
- engine/packages/brain-contracts/src/brain_contracts/resources/v1/brain-api.openapi.json
- engine/packages/brain-contracts/src/brain_contracts/resources/v1/change-history-result-v1.schema.json
- engine/packages/brain-contracts/src/brain_contracts/resources/v1/change-reason-policy-v1.schema.json
- engine/packages/brain-contracts/src/brain_contracts/resources/v1/lifecycle-event-v1.schema.json
- engine/packages/brain-contracts/src/brain_contracts/resources/v1/manifest.json
- engine/packages/brain-contracts/src/brain_contracts/resources/v1/ui-metadata.json
- engine/packages/brain-contracts/tests/test_schema_runtime.py
- engine/packages/brain-domain/src/brain_domain/facts.py
- engine/packages/brain-domain/src/brain_domain/lifecycle.py
- engine/packages/brain-domain/src/brain_domain/temporal.py
- engine/packages/brain-domain/tests/test_lifecycle.py
- engine/packages/brain-persistence/src/brain_persistence/change_history.py
- engine/packages/brain-persistence/src/brain_persistence/repositories.py
- engine/packages/brain-provenance/src/brain_provenance/change_history.py
- engine/packages/brain-temporal/src/brain_temporal/change_policy.py
- engine/packages/brain-temporal/src/brain_temporal/commit.py
- engine/packages/brain-temporal/tests/conftest.py
- engine/packages/brain-temporal/tests/test_change_commit.py
- engine/packages/brain-temporal/tests/test_change_policy.py
- engine/packages/brain-temporal/tests/test_temporal_service.py
- engine/tests/fixtures/temporal/harness.py
- engine/tests/integration/test_f0010_change_history.py
- engine/tests/integration/test_f0010_migration.py
- engine/tests/integration/test_f0010_retraction.py
- engine/tests/integration/test_temporal_v1_commit.py
- experience/src/generated/contracts/v1/brain-api.openapi.json
- experience/src/generated/contracts/v1/change-history-result-v1.schema.json
- experience/src/generated/contracts/v1/change-reason-policy-v1.schema.json
- experience/src/generated/contracts/v1/lifecycle-event-v1.schema.json
- experience/src/generated/contracts/v1/manifest.json
- experience/src/generated/contracts/v1/ui-metadata.json
- planning-mds/features/F0010-change-and-retraction-semantics/contract-examples.json
- schemas/contracts/v1/brain-api.openapi.json
- schemas/contracts/v1/change-history-result-v1.schema.json
- schemas/contracts/v1/change-reason-policy-v1.schema.json
- schemas/contracts/v1/lifecycle-event-v1.schema.json
- schemas/contracts/v1/manifest.json
- schemas/contracts/v1/ui-metadata.json
- scripts/contracts/case-behavior-map.json
- scripts/contracts/case-provenance.json
- scripts/contracts/cases.json
- scripts/contracts/sources.yaml
