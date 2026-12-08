# Feature review gate decisions

| Gate | Decision | Evidence |
|---|---|---|
| FR0 | PASS: current checkout/diff and canonical approved run resolved | action-context.md; artifacts/diffs/current-head.txt |
| FR1 | Review complete: PM, Architect, QE, Code Reviewer, Security, DevOps roles | feature-review-report.md |
| FR2 | PASS: all five required validators exit 0 | commands.log; lifecycle-gates.log; artifacts/fr2.txt |
| FR3 | PASS: findings checked against cited raw requirements/source, with both defects reproduced; original low deferrals distinguished from blockers | feature-review-report.md; artifacts/actor-kind-repro.txt; artifacts/correction-bounds-repro.txt |
| FR4 | NOT DONE: 2 Critical, 3 High, no new confirmed security blocker | artifacts/completion-policy.txt |

Reviewer: Codex; role lanes collaborated under nebula-agents feature-review specification. No operator approval is requested or inferred. Driver FR4 pass means the procedure ran; it does not replace the NOT DONE completion judgment.
