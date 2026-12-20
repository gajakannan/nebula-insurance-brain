# G0 Assembly Plan Validation — F0014 (clean)

- Run: `2026-12-18-bfac554b` (rerun_of: none)
- Canonical NEBULA_PRODUCT_ROOT: `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`
- Branch: `feature/F0014-document-profile-model` (from `plan/F0014-plan-review-rework` at `4a00a45`)
- Reviewer: Claude / Architect
- Review date: 2026-12-18
- Role: Architect
- Verdict: PASS

## Decision

PASS. The Phase B [assembly plan](../../../features/F0014-document-profile-model/feature-assembly-plan.md) exists (approved in plan run `2026-12-17-0595a5ba` and re-approved in rework run `2026-12-17-7291e063`). It was reconciled, not overwritten: a new section, "G0 reconciliation (feature run 2026-12-18-bfac554b)", records R11–R16. Each corrects a seam the plan named against the as-built code, so the build can follow it exactly:

| Item | Plan text | As-built fact | Correction |
|---|---|---|---|
| R11 | `brain_api/main.py` registers routers | Routers register in `brain_api/app.py` | Use `app.py` |
| R12 | Selection and enqueue in one transaction | `DocumentJobQueue.enqueue` opens its own transaction; `finish` always writes an outbox row the importer reads as a run | `enqueue(connection=…)`; `finish(deliver=False)` for content-only jobs |
| R13 | `content_workflow` "no signature change" | `load_or_convert_content` decides both `ingest` and `interpret` on every path | `interpret: bool = True`; optional `profile`; content-only passes `interpret=False` |
| R14 | Classification verification in `_register_artifact` | Both job modes register through `AuthorizedContentPublisher.publish_ready` → `register_ready`; `_register_artifact` is legacy v1 only | Verify in `publish_ready` and in `_register_artifact` |
| R15 | Terminal `queued profile selection changed` | A `ValueError` is classified as retryable `conversion_failed`; reasons mirror a DB CHECK constraint | Migration 0020 adds terminal `profile_selection_changed`; the unsupervised content-only refusal reuses terminal `unsupported_targeting`; selection is reloaded through an injected `load_selection` |
| R16 | Request key "includes" the selection fields | Including the selection ID would make each resubmission a new job | The key covers profile ref, digest and job mode; a matching existing job returns its recorded selection |

The eight stories, 57 ACs, ADR-0085 D1–D6, decisions D1–D8 and assumptions A1–A13 are unchanged. No new business rule, reason code (other than the R15 job-failure code), role, resource type, grant, route, screen or deployable is introduced. The R15 code is a job-history value, not a business rule: it only makes the plan's existing "terminal" mismatch enforceable.

## Plan-review disposition (operator decision)

STATUS.md and BLUEPRINT.md said that a fresh plan-review should come before this action. On 2026-12-18 the operator chose to proceed, with G0 reconciling instead (recorded in `gate-decisions.md`). Each High finding of plan review `2026-12-17-dc5ddcff` has an approved answer and an AC:

| Finding | Answer | AC |
|---|---|---|
| PM-01 freshness after classification correction | D5 / R8: recompute in the correction transaction | S0004 AC5, S0006 AC8 |
| PM-02 conflicting declarations / trigger | D6 / R9: ≤1 declarations member; `COVERAGE_TRIGGER_CONFLICT` | S0006 AC9, AC10 |
| ARCH-001 retention of unbound-profile members | D7 / R7: `CONTENT_ONLY` jobs | S0005 AC8 |
| ARCH-002 empty-package authority | D8 / R10: `PACKAGE_MEMBERS_REQUIRED`; `require_all([])` denies; 404 | S0006 AC11, S0007 AC3 |

The buildability note asks for a second reviewer and the primary owner's acknowledgment on the shared worker path (`capability:semantic-interpretation-run`, high risk band). It is carried to G3 (independent Code Reviewer pass) and G4 (operator acknowledgment).

## Checklist (Step 0.5)

- [x] **Scope split matches the stories.** Build steps 1–7 cover S0001–S0008. The proof map assigns every AC to a named test or command.
- [x] **Agent dependencies identified.** Step 1 → 2 → 3 → 4 → 5 → 6 → 7. The AI Engineer's Step 4 work depends on Backend Step 3 (selection store) and R12 (`brain_jobs`). QE's S0008 command depends on Steps 1–6.
- [x] **Integration checkpoints feasible.** Checkpoints 1–5 use PostgreSQL in the Compose stack, `compile --check` and `scripts/contracts/check.py`, all present on the base.
- [x] **No missing or conflicting artifact ownership.** The Architect owns the profile/vocabulary designs, the three authored schemas, ADR-0085 and the kg-source shards. The Backend Developer owns engine code and migration 0020. The AI Engineer owns `neuron/`. QE owns the proofs and the case command. DevOps owns CI. The Frontend Developer owns only the regenerated contract snapshots, if any.

## Scope split and ownership

| Role | Work in this run |
|---|---|
| Architect | G0; authored schemas (`document-profile-authoring-v1`, `document-profile-read-v1`, `package-completeness-v1`), OpenAPI paths, manifest schema `profiles_digest`; modules/profiles from the design files; G7 shards |
| Backend Developer | Steps 1, 3, 5, 6 and the engine half of Step 4 (submitter services, importer, publisher verification); R11, R12, R14 |
| AI Engineer | Step 4 neuron: submitter CLI flags, `DocumentTask.job_mode`, lease verification, content-only branch; R13, R15, R16 |
| Quality Engineer | Proof map, S0008 `scripts/validation/f0014_profile_cases.py`, coverage, the four security scan classes |
| DevOps | G1 preflight, CI `compile --check` for three releases, migration 0020 in the Compose stack |
| Code Reviewer / Security Reviewer | G3, in parallel, on the committed head |
| Frontend Developer | Re-verify generated contracts; no UI |
| Product Manager | G4, G5, G8 |

The Required Signoff Roles matrix in `STATUS.md` was initialized in Phase B and is confirmed unchanged: Backend Developer, AI Engineer, Quality Engineer, Code Reviewer, Security Reviewer, DevOps, Frontend Developer and Architect, all Yes.

## Risks

- **Shared worker path (high risk band).** Mitigation: legacy-payload, pinning and assertion-admission regressions run in the full neuron and engine suites at G2.
- **`--profile` removal.** Existing tests and scripts that pass it migrate in the same change; G2 runs the full suites.
- **Activation changes the KB's active release.** The impact-report proof compares predicate lists and expects the GL predicates unchanged.
- **Scale.** Eight stories exceed the action's 2–5 day guideline. Phase B approved the scope as one feature, so this run does not re-split it.
