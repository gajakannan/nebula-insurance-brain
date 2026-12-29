# Secrets Management — Nebula Insurance Brain

Status: Baseline (v0.1 local scope)
Last Updated: 2026-12-28
Owner: Security + DevOps

## Objective

Keep credentials out of the repository, out of logs and out of processes that do not need them. This baseline covers the local Docker Compose topology (ADR-0054); a production secret store is a pre-pilot decision.

## Secret Categories

| Secret | Consumer | Local source |
| --- | --- | --- |
| `AUTHENTIK_SECRET_KEY`, `AUTHENTIK_BOOTSTRAP_PASSWORD` | authentik server and worker | `.env` (git-ignored); template in `.env.example` |
| `BRAIN_DATABASE_URL` and `BRAIN_ISSUER_DATABASE_URL`; the same pair for `BRAIN_WORKER_*`, `BRAIN_OPERATOR_*` and `BRAIN_ONTOLOGY_*` | One process each: API, worker, operator CLI, ontology CLI (F0018) | Environment of that process only; no default |
| `BRAIN_WORKER_CREDENTIAL_FILE` | Worker → identity provider, as its service principal | File outside the repository, mode 0600, owned by the worker account |
| `BRAIN_PROVISIONER_DATABASE_URL` | Offline capability and issuer-binding commands | Set for one command by the person who runs it |
| `BRAIN_MIGRATION_DATABASE_URL`, `BRAIN_MIGRATION_ADMIN_URL` | Migrations and offline administration | Set for one command; never in a runtime process |
| `BRAIN_INFERENCE_API_KEY` | Worker → local vLLM | `~/.brain-secrets` (mode 0600), never `.env` or the repo |
| OIDC client configuration | API / future BFF (F0021) | authentik blueprint and environment |

## Baseline Controls

- `.env*` is git-ignored except `.env.example`, which holds placeholders only.
- The worker reads credentials only from the environment (`worker_cli` docstring); configuration files cannot name the inference guard directory or carry credentials.
- The conversion child receives an allowlisted environment with no database, inference or application credentials (ADR-0074). In cgroup mode only two session paths are added (`XDG_RUNTIME_DIR`, `DBUS_SESSION_BUS_ADDRESS`), which are not credentials.
- Manifests and run metadata store secret references, never secret values (section 110.4).
- Every feature security review runs gitleaks over the changed source; F0006's final run reported zero results.

## Rotation And Revocation

- A database login is rotated with `ALTER ROLE … PASSWORD` and a restart of its one process. The data and issuer logins of a process are separate secrets; a stolen data login alone sees no row. See `docker/runtime-roles-runbook.md`.
- Local development secrets are rotated by regenerating `.env` values and restarting the stack; authentik's key rotation follows its upstream procedure.
- The inference key is rotated by replacing `~/.brain-secrets` and restarting vLLM and the worker.
- Production rotation intervals, automated rotation and revocation runbooks are defined with the production secret store before a pilot.

## Local Development Rules

- Never paste real credentials into issues, PRs, evidence runs or test fixtures.
- Test databases use isolated schemas and non-secret local credentials.
- Evidence packages record commands with environment variable names, not values.

## Incident Response Expectations

If a secret is committed or logged: revoke and rotate it immediately, purge it from history only with operator approval, record the incident in a dated review under `reviews/`, and rerun the secrets scan.

## Sign-Off

Baseline authored 2026-11-08 (SEC-02). Production secret storage remains open (blueprint 117.1 item 3).
