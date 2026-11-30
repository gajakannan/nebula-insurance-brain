# Gate Decisions — F0010 plan 2026-11-29-010bdb00

## Gate Decisions

| Gate | Decision | Decider | Timestamp | Rationale | Blocking | Follow-up |
|------|----------|---------|-----------|-----------|----------|-----------|
| G1 | PASS WITH RECOMMENDATIONS | Product Manager | 2026-11-29 | Underspecified areas resolved with explicit, labelled defaults A1–A5 in the PRD; the operator confirms or amends them at G3 | No | Operator reviews A1 (retraction option A), A2 (expired/invalidated/merged vocabulary-only), A3, A4, A5 |
| G3 | PASS | Operator (approval token `approve-phase-a`) / Product Manager | 2026-11-29 | Operator approved Phase A as drafted, including assumptions A1–A5 | No | Phase B: ADR-0078 D8 amendment (A1), assembly plan, KG bindings |
| G4 | PASS | Architect | 2026-11-29 | kg-source shards bound (feature shard, 3 capabilities, 2 schemas, ADR-0083); compile and --check-drift exit 0 | No | Plan-review before feature action |
| G5 | PASS | Operator (approval token `approve-phase-b`) / Architect | 2026-11-29 | Exit validation green before approval; Phase B approved including ADR-0083 as Proposed | No | Plan-review; operator acceptance of ADR-0083 |

## G1 clarification record

- Retraction representation: BLUEPRINT.md records option A (reason-aware D8 guard) as the recommendation owned by F0010 G1. Adopted as PRD A1 pending operator confirmation.
- Vague words removed from ACs; each mutation story (S0003) carries an interaction contract naming entry point, editable state, save result, persistence proof, audit and validation failure.
- No business rule was invented beyond blueprint §16/§110.3, ADR-0009/0043/0078.

Decisions: `PASS`, `PASS WITH RECOMMENDATIONS`, `FAIL`, `SKIP`. Blocking values: `Yes` / `No`.

## Approval tokens

- `approve-phase-a` — operator, 2026-11-29, no amendments to A1–A5.
- `approve-phase-b` — operator, 2026-11-29, no amendments.

## Phase B reconciliation log

- **Requirement wording vs architecture (no PRD change):** S0001 AC4's phrase "end a version without a successor" is realized as the `PRESENT` to `NOT_STATED`/`NOT_FOUND` transition, because ADR-0078 D5 provides no commit path that ends a version without a replacement row. End revisions follow S0002 AC6 (reason optional, default `superseded`, explicit `retracted` refused).
- **S0006 AC1 downgrade clause:** the design adds only a CHECK constraint (migration 0019) and no orphanable data. The downgrade proof asserts a clean downgrade that leaves retraction rows intact and unchanged; the preflight-refusal fixture applies to the upgrade. PRD text is unchanged.
- **Start-basis/attestation guards for retraction:** ADR-0083 D3 exempts the retraction successor (range copied, nothing positive asserted); recorded as a design decision, not a PRD change.
- **ADR-0078 D8:** decision text not edited; a pointer to proposed ADR-0083 was added. ADR-0083 and ADR-0043 remain Proposed.
- Dependency audit: direct F0008/F0009 and technical F0011 approved pointers cited in artifact-trace.md; future consumers audit pending.
