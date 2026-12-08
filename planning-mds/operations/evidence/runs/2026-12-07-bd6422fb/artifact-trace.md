# Artifact trace

- Target: planning-mds/features/archive/F0010-change-and-retraction-semantics (six stories, feature docs).
- Canonical evidence: planning-mds/operations/evidence/features/F0010-change-and-retraction-semantics/latest-run.json and runs/2026-11-30-119eb5ab/evidence-manifest.json, cited role reports/raw test, coverage and security artifacts.
- Selected ADRs: ADR-0083 and ADR-0078; F0018 README for receiving obligations.
- Source locations and line references: feature-review-report.md.
- Current diff inventory: artifacts/diffs/current-head.txt.
- Focused real-code probes: artifacts/actor-kind-repro.py and correction-bounds-repro.py, matching .txt outputs.
- Required structural validation: artifacts/fr2.txt, commands.log and lifecycle-gates.log.
- Completion decision calculation: artifacts/completion-policy.txt.

Review scope and limitations are stated in feature-review-report.md. Discovery and role-lane read-only commands preceding initialization/central logging are not fully reconstructed in commands.log; validator/probe/gate commands are recorded. No original evidence has been rewritten to conceal these limits.
