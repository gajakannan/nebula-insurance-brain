# F0014 — Document Profile model — Getting Started

**Status:** Skeleton — Phase A (plan run `2026-12-17-0595a5ba`). Implementers fill commands, paths and seed data in the feature action; nothing below has been run.

## Prerequisites

- Sibling checkouts: `nebula-agents` (framework session root) and this product repository, with `NEBULA_PRODUCT_ROOT` set to this repository's absolute path.
- The engine toolchain and local PostgreSQL stack used by F0012/F0013 (see the root README and `engine/`).
- Installed and activated composed ontology release from F0013 (`ontology/releases/insurance-gl/`) as the starting point.

## Read First

1. [PRD](PRD.md) — scope, operator decisions D1–D8 and PM assumptions A1–A13.
2. The eight story files listed in [README](README.md#stories).
3. The feature assembly plan (authored in Phase B).
4. [F0013 expected-forms rule](../archive/F0013-insurance-core-gl-ontology/F0013-S0005-declare-gl-completeness-and-expected-forms.md) and [EX-OWN-002](../../examples/source-authority-and-information-state.md#ex-own-002--listed-endorsement-not-supplied).

## Key Entry Points (planned, unverified)

- Profile validation and release compile — F0012 authoring command-line pattern (S0001–S0003).
- Trusted document submission with declared classification and package (S0004, S0006).
- Worker document job selection before the direct-baseline pipeline (S0005).
- Read-only API route group (S0007).
- Case proof command (S0008).

Exact commands, file paths, seed data and verification steps are added by implementers once they exist.

## Gotchas

- Legacy interpretation runs carry free-text `profile_id`/`profile_version`; they stay readable and are never backfilled.
- A package is never `COMPLETE` while its forms schedule has no entries; schedule entries are seeded through assertion admission in the isolated proof database until F0016 exists.
- Coverage forms, forms schedules, endorsements and loss runs run content-only jobs (no run, no model call) until F0015 binds their templates; the content-only worker path needs the supervised converter.
- A classification correction recomputes completeness of every package containing the document version in the same transaction; every recompute locks the package row first.
- `--declare-package` needs at least one `--member`; a second declarations member is refused.
- Only `TEMPLATE` sections can be released in v0.1.
