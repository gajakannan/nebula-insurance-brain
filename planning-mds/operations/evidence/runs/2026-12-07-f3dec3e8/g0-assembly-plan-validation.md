# G0 — F0010 remediation assembly validation

Role: Architect. Reviewer: Codex. Date: 2026-12-07.
Result: PASS

The archived feature assembly plan remains the approved delivery baseline. Its Rule R is enforced for corrected missing answers as well as retractions. S0005 AC1 requires actor kind sourced from canonical commit authorization audit, not the caller performing the history read. Missing legacy attribution is explicitly incomplete rather than fabricated. No new persisted shape or route is introduced.

Implementation split and dependency order: temporal service and behavioral regressions in one lane; history repository/schema and fixtures in another; CI/review lookup in a third; lifecycle schema validator moves above pure domain definitions under root. Final contract generation waits for authored schema/fixture edits. QE executes combined tests after all lanes finish, in the existing project validation container against owned PostgreSQL databases. Security reviews attribution scoping, current-authority closure and refusal atomicity; DevOps backs up and applies existing migrations to the local development database. Architect regenerates bindings/symbols/decisions only after consolidation.

Knowledge graph: existing capabilities change-reason-governance, change-history-reader and lifecycle-event-vocabulary; bind new lifecycle validator and tests, update stale ADR note without accepting the ADR. CLI retrieval uses this product’s supported hint.py/blast.py flags. Formal ADR-0083 acceptance stays separate. Handoffs to F0018 are recorded; no downstream implementation is added.
