# Gate decisions — F0014 feature-review

| Gate | Judgment | Evidence |
|---|---|---|
| FR0 | Scope locked: F0014, candidate-audit, selected run 2026-12-18-bfac554b, PR90 head b8cf066, RUN_DEVOPS=yes | action-context.md; artifacts/changed-files.txt |
| FR1 | Six roles complete. Two High, three Medium, one Low; no repairs | feature-review-report.md and six owned lane reports |
| FR2 | Required evidence, trackers, symbols, drift, templates PASS; story index byte-identical | artifacts/fr2-*-raw.txt; lifecycle-gates.log |
| FR3 | Each role verified raw citations, concrete witnesses and justified skips; coordinator reviewed reports and raw proofs | each lane FR3 section; artifacts/coordinator-role-self-review.txt |
| FR4 | CONDITIONALLY DONE under review-family; critical0 high2. No owner/operator mitigation acceptance; no merge approval | artifacts/fr4-policy.txt; feature-review-report.md |

Both High issues require owning-role remediation/reverification or explicit justified mitigation acceptance. Requested date 2026-12-21 is proposed by reviewers, not an operator commitment. Prior approvals do not accept new findings.
