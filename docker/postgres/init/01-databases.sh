#!/bin/bash
# Creates the authentik database alongside the default `brain` database
# (POSTGRES_DB). Mounted into /docker-entrypoint-initdb.d/ and runs once on
# first container start.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    SELECT 'CREATE DATABASE authentik'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'authentik')\gexec
    -- F0018 (SD-16): a Brain runtime login reaches the brain database only.
    REVOKE CONNECT ON DATABASE authentik, postgres, template1 FROM PUBLIC;
EOSQL
