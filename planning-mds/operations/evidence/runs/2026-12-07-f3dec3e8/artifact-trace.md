# F0010 remediation artifact trace

## Artifacts Read

Archived F0010 stories, PRD, assembly plan, inventory, STATUS and examples; approved original run and independent audit reports; ADR-0083/ADR-0078; SOLUTION-PATTERNS and product instructions; relevant temporal, history, repository, domain/contracts, schema/runtime and test source; CI workflow; F0018 README. Role/action sources were read from sibling nebula-agents; gate execution uses product-pinned framework 840e724b72fdbaf8157dacfee579488252e1a193.

## Artifacts Created Or Updated

Current complete changed-file inventory and sha256 fingerprints are in artifacts/diffs/changed-files.txt and candidate-source-digests.json. Git tracked diff is in artifacts/diffs/candidate.patch; new authored files are separately listed and hashed. Runtime and docs fixes are in product source; original audit and original approved evidence are retained. Current remediation role reports and manifest are updated with actual observed results.

## Generated Evidence

Final engine JUnit/coverage and host restore retry JUnit, reconciled final-disposition.json; actual Python/generated/AJV outputs; fresh four-class scan JSON and raw logs; generated contract snapshots/models/metadata/OpenAPI; compiled KG projections/symbol/decision indices. Commands, runtimes, environments and failure/retry limits are documented in reports.

## External Or Global Evidence References

Prior PR #78 and its successful final CI are historical context only. No global evidence lane substitutes for feature-level reports. This uncommitted candidate has no claimed new remote CI run.

## Omissions And Waivers

No required artifact omission or waiver. UI/browser-specific proof is not applicable to generated-contract-only frontend scope; no component/route changed. Five unchanged jobs tests skipped for absent separate test URL are explicitly identified in test-execution-report.md; no F0010 layer skipped.

## Run Environment

- Absolute cwd: /tmp/f0010-pinned-framework — read-only extraction of the exact product-pinned framework revision, preserving its compatible KG contract instead of upgrading framework dependencies.
- Absolute cwd: /home/gajap/uSandbox/repos/nebula/nebula-insurance-brain — explicit product workspace, used for host-only Docker restore drills and evidence orchestration.
- Absolute cwd: /app/brain and /app/brain/engine — project application validation container bind mounts; source imports verified before runtime tests.
