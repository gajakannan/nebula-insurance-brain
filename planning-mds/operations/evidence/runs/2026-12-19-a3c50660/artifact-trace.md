# Artifact trace

Canonical evidence is read-only at `../2026-12-18-bfac554b/`. Entry points: feature latest-run.json, evidence-manifest.json, manifest-cited role reports; exact raw receipts accessed only from report citations or findings. Full source/line traces reside in the six owned lane reports and consolidated report.

Scope and metadata: artifacts/changed-files.txt, locked-refs.txt, selected-manifest.txt, post-signoff-history.txt, post-signoff-runtime-diff.txt.

Required checks: artifacts/fr2-candidate-raw.txt, fr2-trackers-raw.txt, fr2-symbols-raw.txt, fr2-drift-raw.txt, fr2-templates-raw.txt; story currency in fr2-story-currency.txt, story-index-regenerated.md and story-index-currency.diff.

Behavioral witnesses: artifacts/architect-functional-witness.py/.txt; package-read-interleaving.py and cs-package-read-interleaving.txt. These are isolated probes, with limitations in the report. Raw code extracts corroborate the controlled interleavings and compiler calls.

Coverage: canonical artifacts/coverage/changed-lines.json and compute-changed-coverage.py; independently recomputed into this review artifacts/coverage-recomputed.json. Runtime: canonical artifacts/postclose-engine-f0014.txt and postclose-neuron-f0014.txt; current release rechecked in review artifacts/qe-current-release-check.txt. No source changes after the coverage-tested implementation were found; archive-source references changed release digests and have postclose proof.

Procedure adapters are preserved as artifacts/candidate-gate-adapter.py and story-currency-adapter.py. All shell commands issued after initialization use the review telemetry wrapper. Pre-initialization bootstrap commands are recorded retrospectively with that limitation explicitly noted in artifacts/bootstrap-telemetry-note.md.
