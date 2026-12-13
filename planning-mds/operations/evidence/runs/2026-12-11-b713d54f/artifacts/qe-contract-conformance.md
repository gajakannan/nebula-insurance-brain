# F0013 shared contract conformance

Owner/reviewer: Codex / Quality Engineer. Date: 2026-12-12. Run: `2026-12-11-b713d54f`.

Verdict: PASS for the shared structural contract-conformance scope (S0004/S0006/S0007). This does not replace runtime semantic, authorization or database proof.

The complete F0011 corpus contains **604 cases**, including **28 F0013 additions** (`F0011-C1400`–`F0011-C1427`). All 576 prior case objects and their expectations were preserved unchanged. The fixed corpus ID/AC grammar remains F0011-owned; new case notes trace the feature-specific qualifier behavior to F0013.

The additions cover full module and manifest objects eligible for generated-model round trips, code and entity-reference qualifier shapes, absent-qualifier compatibility, missing and forbidden conditional fields, closed item/name/boolean checks, identical-item uniqueness and 16/17 array boundaries. A same-name/different-item case is deliberately schema-valid and names its separate semantic authoring rejection. `QUALIFIER_CODE_UNKNOWN` is accepted as a slot-resolution reason; `BASIS_QUALIFIER_MISMATCH` is refused there because it belongs to answer canonicalization and the existing public ProblemDetails code mapping.

The exact source-condition map now includes the two new authoring conditional branches and refreshed hashes for the three widened schema surfaces. No schema or contract source was edited by this QE follow-up.

Executed application-runtime proof:

- New Python JSON Schema + source-gated generated-model checks: 28 cases, 56 results, zero mismatches (`test-results/qe-new-conformance-python.txt`).
- Root-owned live AJV execution: 604 cases, zero failed (`test-results/ajv-results.json`).
- Complete joined JSON Schema/Pydantic/AJV proof: **604 cases / 1812 results, zero mismatches** (`test-results/conformance.json`, `python-results.json`, `contracts-full-conformance.txt`).
- Behavior map: 40 source conditionals, 85 behavior entries, 139 exact conditional witnesses; required supported keyword/format coverage passes.
- `generate.py --check`: **131 generated artifacts reproduce**, bundle digest `8ac8aa5cc6a2b10dd3397bc221656f780750c175270a5dfcbdc25070ef738865` (`test-results/contracts-generated-check.txt`).

Raw result paths above are relative to this run's `artifacts/`. Engine execution used the verified `brain-f0013-engine:2026-12-11-b713d54f`; AJV used the verified node validation image with current corpus and bundle mounts. Commands are recorded in the run's `commands.log`.
