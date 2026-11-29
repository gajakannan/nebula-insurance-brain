#!/bin/sh
# F0012 FRONTEND_DEP_SCAN_CMD: pnpm audit of the frozen experience lock (cwd = experience).
OUT=/app/brain/planning-mds/operations/evidence/runs/2026-11-28-47f4da29/artifacts/security/dependency
sha256sum pnpm-lock.yaml > "$OUT/experience-lock.sha256"
corepack pnpm audit --audit-level high --json > "$OUT/experience.json"
