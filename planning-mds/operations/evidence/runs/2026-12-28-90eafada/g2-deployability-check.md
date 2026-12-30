# G2 Deployability Check — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / DevOps
- Date: 2026-12-29
- Result: PASS WITH RECOMMENDATIONS

The full DevOps report is [deployability-check.md](deployability-check.md).

Checked: migrations 0021 and 0022 up and down, start-up refusal of every wrong login, the end-to-end stack with its new logins, backup and restore of an isolated database, CI steps and runbooks. OPS-F18-01, DEP-F18-01 and DEP-F18-02 are non-blocking.
