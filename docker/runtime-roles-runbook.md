# Runtime database roles

For the person who installs, upgrades or repairs a Brain database. It covers migration 0022
(F0018, ADR-0086). The design and every privilege are in the feature's
`database-boundaries.md`.

Each process has two logins. The **data login** runs the work and sees no tenant row by
itself. The **issuer login** hands it a ticket for one knowledge base and one transaction.
Never give one process the logins of another.

| Process | Data URL | Issuer URL |
|---|---|---|
| API | `BRAIN_DATABASE_URL` as `brain_app` | `BRAIN_ISSUER_DATABASE_URL` as `brain_app_issuer` |
| Document worker, integrity sweep, outbox projector | `BRAIN_WORKER_DATABASE_URL` as `brain_worker` | `BRAIN_WORKER_ISSUER_DATABASE_URL` as `brain_worker_issuer` |
| Operator command line | `BRAIN_OPERATOR_DATABASE_URL` as `brain_operator` | `BRAIN_OPERATOR_ISSUER_DATABASE_URL` as `brain_operator_issuer` |
| Ontology release command line | `BRAIN_ONTOLOGY_DATABASE_URL` as `brain_ontology` | `BRAIN_ONTOLOGY_ISSUER_DATABASE_URL` as `brain_ontology_issuer` |

Three more URLs are for one offline command at a time and never belong in a process:
`BRAIN_MIGRATION_DATABASE_URL`, `BRAIN_MIGRATION_ADMIN_URL` and
`BRAIN_PROVISIONER_DATABASE_URL` (as `brain_provisioner`). There is no default URL. A process
refuses to start when a login is missing, swapped, an owner, a superuser or able to bypass
row security, and when the database is not at the expected revision.

## Install or upgrade

0022 replaces every login at once, so stop all writers first. Take a backup.

1. Migrate. The first run needs a superuser, because it creates the roles. It stops without
   a change if a role already exists with other rights, or if an unknown table exists.

   ```sh
   cd engine/migrations
   BRAIN_MIGRATION_DATABASE_URL="$ADMIN_URL" uv run --no-sync alembic upgrade head
   ```

2. Set the passwords. The roles have none yet. On a local database:

   ```sh
   BRAIN_MIGRATION_ADMIN_URL="$ADMIN_URL" BRAIN_LOCAL_LOGIN_PASSWORD="$(openssl rand -hex 16)" \
     uv run --project engine python scripts/dev/enable_local_logins.py
   ```

   The script also stops the Brain logins from connecting to the other databases of the
   server, such as the identity provider's. On any other server, set one password per login
   from the secret store and revoke `CONNECT` on every other database from `PUBLIC`.

3. Bind the worker. Its issuer login serves only the service principals you name:

   ```sh
   python scripts/ops/provision_capability.py bind-issuer --login brain_worker_issuer \
     --principal "$WORKER_PRINCIPAL_ID" --operator "$YOUR_NAME" --approval-ref "$APPROVAL"
   ```

   Do the same with `brain_ontology_issuer` for the ontology command line. Give the worker
   principal a membership only where it must work: it can act in every knowledge base where
   it is a member.

4. Give the worker its identity: `BRAIN_IDENTITY_PROFILE_PATH`, `BRAIN_OIDC_ISSUER`,
   `BRAIN_WORKER_PRINCIPAL_ID`, and `BRAIN_WORKER_CREDENTIAL_FILE`. The file holds
   `client_id` and `client_secret`, or `client_id`, `username` and `password` of a service
   account. It must belong to the worker's account with mode 0600. The principal ID only
   cross-checks the token; alone it proves nothing.

5. Start the processes. The worker exits with code 7 and a short reason if its identity is
   refused.

## Capabilities

Commits and operator commands need a capability for one person or service, one action and one
knowledge base, granted offline with `provision_capability.py grant`. The database refuses
more than 90 days. For `record_deletion` and `revoke_access`, grant 7 days or less. A longer
one needs its reason in the approval reference. Name a target when the approval covers one
record. Use `list` to review and `revoke` to end one early.

## When something is wrong

- **A session blocks others.** Find it and end it as the migration login:

  ```sql
  SELECT pid, usename, state, xact_start, left(query, 80) FROM pg_stat_activity
   WHERE usename LIKE 'brain\_%' AND xact_start < now() - interval '1 minute';
  SELECT pg_terminate_backend(<pid>);
  ```

- **A login leaked.** `ALTER ROLE <login> PASSWORD …` for that login, restart its process, and
  end its open sessions as above. A data login alone sees no tenant row. An issuer login lets
  its holder open scopes, so treat a leaked issuer as urgent. A leaked `brain_app_issuer` can
  name any principal.
- **A worker principal is compromised.** `unbind-issuer` stops new work at once; also disable
  the account at the identity provider.
- **`brain_scope_missing` in a log.** A transaction ran without a scope. It is a defect or a
  refused request, never a reason to add a grant. Every grant change needs Security review.

## Go back

Do not. `alembic downgrade` refuses once a capability, issuer binding, commit attempt or
delivery exists. Fix forward. Before any of those exist it restores 0021, and the old
processes then need their old URLs. No step ever disables row security to get service back.

## Backup and restore

`scripts/ops/backup.sh` stores the role definitions without passwords in `roles.sql` and
leaves out tickets. `scripts/ops/restore.sh` creates the roles, restores each owner and closes
the database to `PUBLIC`. On a recovered server, set new passwords (step 2) before you start
a process. See [content-integrity-runbook.md](content-integrity-runbook.md).
