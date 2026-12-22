# Product Manager — F0014 completion audit

Reviewer: Codex / product-manager, 2026-12-19. Product root `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`. Review run `2026-12-19-a3c50660`; canonical run `2026-12-18-bfac554b`; reviewed head `b8cf066`. No feature repairs.

## Requirements Satisfaction

The eight Done stories contain 57 acceptance criteria (S0001 7, S0002 6, S0003 7, S0004 7, S0005 8, S0006 11, S0007 6, S0008 5). Requirements and approved reconciliation in `planning-mds/features/archive/F0014-document-profile-model/feature-assembly-plan.md` govern this audit. The QE lane maps every AC to raw test functions and exact runtime artifacts; those mappings establish test coverage, not universal correctness.

| Story | Audit disposition | Concrete evidence and qualification |
|---|---|---|
| S0001 | Delivered, with immutable-version qualification | `engine/packages/brain-ontology/tests/test_f0014_profiles.py:76`; ARC-F14-01 challenges same-release version-conflict enforcement |
| S0002 | PASS | Vocabulary-only release/module tests in that file at line 424; no loss-run extraction or claims semantics promised |
| S0003 | FAIL AC3 for same-release profile changes | Existing compile checks pass, but independent compiler witness accepts another digest for the same ref; ARC-F14-01 |
| S0004 | PASS | `engine/tests/integration/test_f0014_documents.py:145`, correction/recompute at line 202; new classification rather than historical mutation |
| S0005 | PASS with existing explicit-profile-path follow-up | `neuron/tests/integration/test_f0014_submission.py:65`; worker no-model/content-only proofs; original CR-F14-01 remains owned by AI Engineer for F0015 |
| S0006 | PASS | `engine/tests/integration/test_f0014_documents.py:397`, concurrency at line 493; truthful correction may produce two declarations members per story Edge Cases line 36 and AC10, so this is not misreported as a cardinality defect |
| S0007 | FAIL AC3 for concurrent membership addition | Source story line 24 requires denial on any unreadable package member; route at `engine/apps/api/src/brain_api/routes/packages.py:44` freezes keys before loading a later result. SEC-FR14-01. Malformed-ID contract drift is separately ARC-F14-02 |
| S0008 | Evidence PASS with regression wiring follow-up | Current-release compile independently passes; scoped postclose raw artifacts show 250 engine + 27 neuron tests. Coverage 92.8%. FR-DEV-01 identifies missing ongoing neuron PostgreSQL CI selection |

No UI is required (PRD D1); generated frontend contracts are the frontend slice. Forms-schedule assertion seeding is explicitly synthetic and accepted in A9. Loss-run semantic extraction, OPEN route activation, and profile workbenches remain outside F0014. No invented insurance rule is used.

## Findings By Severity

### PM-FR14-01 — medium — Archived acceptance checklist contradicts completion state

Owner: product-manager. `planning-mds/features/archive/F0014-document-profile-model/acceptance-criteria-checklist.md:3` says none of the 57 ACs has observed proof, and lines 7–63 all say Not started. `STATUS.md:3` and `STATUS.md:153` declare Done/Archived and 57/57 proved; raw tests and runtime receipts establish that evidence exists. This is evidence/documentation drift, not proof that all implementation is absent. Closeout leaves an explicitly named acceptance tracker stale and cannot be used as an internally consistent AC disposition. Route to PM closeout rework: reconcile every AC with concrete proof or a finding rather than blanket completion. No audit repair made.

## Signoff and Closeout

`STATUS.md:43` defines eight required roles. Its Story Signoff Provenance has 64 rows (eight stories × eight roles), dated 2026-12-19 with identity, verdict and canonical evidence paths; `signoff-ledger.md` mirrors those rows. Scope cells mark frontend only for S0007, while the feature-wide ledger includes all required roles. Raw files exist. Prior approval is not substituted for independent review.

Canonical `gate-decisions.md:9` records proceeding without a fresh plan-review; line 12 records the operator's acknowledgment of author/reviewer independence limitations. These recorded decisions prevent misclassifying the known exception as unacknowledged. This audit provides fresh role reviews. `pm-closeout.md` lists owners and follow-ups and acceptance lines for the original medium/low recommendations; none of those accepts the newly found high issues.

## Tracker Sync

Registry line 93, roadmap Completed line 126 and review history line 133, blueprint lines 300–308, story index lines 176–187, and `kg-source/features/F0014.yaml:3` agree on the archive path and completion state. ROADMAP's Last Reviewed remains dated 2026-12-15 and explicitly historical; its 2026-12-19 completion history makes the transition clear. Story index regeneration is byte-identical. The new behavioral findings mean the earlier completion judgment needs owning-role rework; this review does not rewrite it.

## FR3 self-review / limitations

Raw criterion, route, test and machine-readable witness paths were checked. Signoffs are verified as recorded evidence, not treated as proof that the new issues do not exist. Exact new findings are owned by their respective lanes, with no duplicate PM high. The manifest's old `scm.head_ref=a6e1746` is qualified by the canonical README Post-closeout CI fix section and current-digest postclose compile/test receipts; it is not used to allege missing postclose tests. No fresh deployment or full test suite is claimed. Counts: critical 0, high 0, medium 1, low 0 new PM findings.
