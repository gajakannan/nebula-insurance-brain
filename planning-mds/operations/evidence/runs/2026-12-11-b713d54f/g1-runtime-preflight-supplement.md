# F0013 runtime preflight supplement

**Reviewer:** Codex / DevOps
**Date:** 2026-12-12
**Run:** 2026-12-11-b713d54f
**Verdict:** PASS

The original G1 report remains the initial readiness receipt. Subsequent validation exposed two additional runtime requirements; both were restored before interpreting the affected failures as code defects.

1. The application validation image initially lacked the root-declared optional RDF tools. A separate `semantic-validation` stage was added to `docker/contracts/Dockerfile`, inheriting the engine build and installing exactly rdflib 7.1.4, pySHACL 0.30.1 and OWL-RL 7.1.4. The non-root stage has an import healthcheck and strict RDF default command. Build/import receipts are `artifacts/devops-semantic-image-build.txt` and `artifacts/devops-semantic-imports.txt`. The unchanged failed module selection then passed 20 tests in `artifacts/test-results/architect-module-tests-restored.txt`/XML. The RDF-only leaf was subsequently assigned to the root tooling tests, preserving the deployed engine dependency graph.

2. Three existing backup/restore cases require Docker exec inside the validation job and connectivity to their isolated database clone. The native statically linked Docker CLI was mounted read-only, the existing daemon socket was mounted, and its container-side GID 1001 was added to the non-root `app` user. Client/server version, nested pg_dump and SQL probes pass in `artifacts/devops-nested-docker-restored.txt`. Docker Desktop could not route the clone's published loopback port from the host-network parent; the existing `BRAIN_RESTORE_NETWORK=nebula-insurance-brain_default` hook, matching parent bridge and `brain-postgres` DNS admin endpoint restored that path. The orchestrator's exact three unchanged cases pass in `artifacts/test-results/engine-bridge-restored-retry.txt`/XML. No backup/restore product or test logic changed for restoration.

Resumed service/image readiness is recorded in `artifacts/devops-resume-health.txt` and `artifacts/devops-resume-engine-postgres.txt`. PostgreSQL and existing identity services remain healthy. The sole leaked clone explicitly named in this run's failed-test receipt, `brain-restore-20261212063957-332`, was inspected and removed; `artifacts/devops-owned-restore-clone-inspect.txt` and `artifacts/devops-owned-restore-clone-cleanup.txt` record the exact cleanup. Raw failure evidence remains preserved. No unrelated stack or main database container was removed or recreated.

These are validation-job execution requirements. They add no deployed service, migration, tenant activation, production authority or secret contract. Runtime tests remain in the declared containers; no host test fallback or dependency-based skip was used.
