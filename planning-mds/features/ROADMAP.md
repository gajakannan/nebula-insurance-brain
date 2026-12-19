# Feature Roadmap (Now / Next / Later)

**Last Reviewed:** 2026-12-15 — product-manager roadmap review after F0013 closed. Now = F0014 + F0018 (F0018 pulled forward from Later: all its dependencies are archived and it gates F0019, F0020, F0022 and F0065). Next = F0017, F0015, F0020, F0016. See [Review History](#review-history) for earlier reviews.

This document is the working prioritization view for feature sequencing. The tables are generated fenced regions compiled from `planning-mds/kg-source/features/**` (`roadmap_section`, `roadmap_order`, `rationale`, `validation_gate`, `completion_state`); edit the shards, never the tables. The delivery sequence is master blueprint sections 115.3 and 124: canonical foundations and 360 base views → F0065 bounded assessment → F0024/F0025 integration → F0026 release qualification. Generalized reasoning remains later.

## Purpose

- Provide a current planning dashboard for sequencing decisions.
- Keep prioritization separate from feature metadata in `REGISTRY.md`.
- Avoid constant churn in `BLUEPRINT.md`, which stays baseline strategy.

## Update Rules

- Update whenever feature priority or sequence changes, by editing the feature shard and recompiling.
- Keep entries at feature level (not story-level unless explicitly needed).
- Every feature carries a rationale for its section.

## Governed retrieval planning sequence

The [2026-11-06 design amendment](../architecture/governed-evidence-retrieval-design.md) uses the existing Now/Next/Later prioritization: baseline retrieval remains v0.2A; the read-only F0067 consumer remains v0.2B; F0068 is a conditional v0.4+ experiment. Confidence in spectral benefit is unestablished until measured; no release is accelerated by this incorporation.

F0035 Phase A can clarify the downstream problem first. F0033/F0034 projection/checkpoint contracts must settle before F0035 Phase B approval; production adapters precede F0035 integration, and F0036 binds its generation interface afterward. QE/PM plan fixtures and an executable runner before implementation measurements. The baseline can close without spectral work. F0068 needs a separate experiment scope/scheduling/cost decision after baseline results; F0061 retains its existing scope. Features remain Planned and keep their own plan actions and approvals.

## Now

<!-- generated:begin roadmap:now -->
| Feature | Status | Why Now | Validation Gate |
|---------|--------|---------|-----------------|
| [F0018 — Canonical commit service + action authorization and policy-version audit](./F0018-canonical-commit-service-and-action-authorization/README.md) | Planned | Now (2026-12-15 roadmap review, pulled forward from Later): all six dependencies (F0002, F0007 to F0011) are archived, and F0018 directly blocks F0019, F0020, F0022 and F0065, so it heads the v0.1B critical path. Runs as a second lane beside F0014; its v0.1B release grouping is unchanged. The canonical commit service is the only write path to truth, with action authorization, source-authority evaluation, policy-version audit, transactional outbox, and projection delivery (sections 66, 107.1, 109). | Plan action Phase A and Phase B approved, then plan-review READY (or High findings accepted with owner and date), before the feature action. Phase B absorbs the F0008 handoffs (SEC-F8-02, refusal reason codes) and is scheduled with the F0065 plan-review H1–H3 rework. |
<!-- generated:end roadmap:now -->

## Next

<!-- generated:begin roadmap:next -->
| Feature | Status | Why Next | Entry Criteria |
|---------|--------|----------|----------------|
| [F0017 — Deterministic entity resolution](./F0017-deterministic-entity-resolution/README.md) | Planned | Deterministic entity resolution with stable, scoped identifiers ships before probabilistic resolution (sections 53, 107.3). Extraction-local deduplication does not replace enterprise identity resolution. | Dependencies met (F0006, F0007, F0013 archived; F0013 on 2026-12-12); plan action Phase A and Phase B approved for this feature. Starts when a Now lane frees up. |
| [F0015 — Extraction Profile compiler](./F0015-extraction-profile-compiler/README.md) | Planned | Composable extraction profiles compile a shared base with line-of-business extensions; reinterpretation without reparse depends on them (section 8). Profiles compile behind a pipeline-neutral extraction port; the direct-baseline pipeline is the v0.1 backend. | F0011 to F0014 complete; plan action Phase A and Phase B approved for this feature. |
| [F0020 — Minimal graph/temporal query API](./F0020-minimal-graph-and-temporal-query-api/README.md) | Planned | Next (2026-12-15 roadmap review): follows F0018 on the commit/temporal path and unblocks F0023 and the F0065 plan-review H1–H3 rework. A minimal graph and temporal query API answers the v0.1 acceptance questions as of valid time and recorded time (sections 20, 68, 87). | F0008 and F0018 complete; plan action Phase A and Phase B approved for this feature (Phase B can run alongside F0018 Phase B). |
| [F0016 — Semantic interpretation runs](./F0016-semantic-interpretation-runs/README.md) | Planned | Semantic interpretation runs version every extraction over persisted content and are the unit of incremental reinterpretation (sections 28, 29). Each run records pipeline, profile and model identity and the exact scope it interpreted. | F0004, F0005, F0006 and F0015 complete; plan action Phase A and Phase B approved for this feature. |
<!-- generated:end roadmap:next -->

## Later

<!-- generated:begin roadmap:later -->
| Feature | Status | Notes |
|---------|--------|-------|
| [F0019 — Basic endorsement supersession](./F0019-basic-endorsement-supersession/README.md) | Planned | Basic endorsement supersession exercises change semantics and bitemporal versions on a real policy change (section 87). |
| [F0022 — Document 360 + native evidence review panel + parent/classification and reviewer authority](./F0022-document-360-and-native-evidence-review/README.md) | Planned | Document 360 with the Nebula Review Panel is the v0.1 human-correction loop, including the renderer set, the evidence anchoring contract, parent and classification checks, and reviewer authority (sections 71, 75, 111, 125). |
| [F0023 — Minimal Entity 360](./F0023-minimal-entity-360/README.md) | Planned | Minimal Entity 360 exposes current and historical facts with evidence pointers for the acceptance question (section 70). |
| [F0065 — Grounded GL guideline assessment](./F0065-grounded-gl-guideline-assessment/README.md) | Planned | Bounded neurosymbolic GL assessment: profile-guided model interpretation, governed canonical facts, and a versioned exact-decimal guideline comparison with snapshot/evidence lineage. After F0018–F0023; before F0024/F0025 integration and F0026 qualification. Phase A and B approved 2026-10-29 (plan run 2026-10-28-5f9c6d6f); runtime not started. Plan-review 2026-10-30-ff4c758d H1–H3 (completion depends on F0024/F0025, assessment trace operation absent from the shared schema, initiation interaction unassigned) need a targeted plan rework before implementation, scheduled with F0018/F0020 Phase B. |
| [F0024 — GL vertical slice](./F0024-gl-vertical-slice/README.md) | Planned | The GL vertical slice proves actual model interpretation through evidence review and canonical acceptance to the bounded F0065 guideline assessment, with exact rule/fact/evidence lineage and explicit time context (sections 86, 124). The integrated slice exercises the direct-baseline extraction pipeline. |
| [F0025 — Endorsement bitemporal slice](./F0025-endorsement-bitemporal-slice/README.md) | Planned | The endorsement slice proves both fact and F0065 assessment answers at distinct valid/recorded coordinates after retroactive endorsement, preserving historical results and current access checks (sections 87, 124). |
| [F0069 — Constrained policy question (chat with this policy)](./F0069-constrained-policy-question/README.md) | Planned | A narrow "chat with this policy" surface answers the v0.1 acceptance questions by deterministic fact lookup with structured citations, scope, time basis and abstention, after the two kernel slices (sections 113.1, 113.3, 115.3). General conversation, broad retrieval and learning stay in F0036 to F0039. |
| [F0026 — v0.1 hardening + Golden Corpus workflow + AuthX negative tests and policy parity](./F0026-v0-1-hardening-golden-corpus-and-authx-tests/README.md) | Planned | v0.1 hardening closes Golden Corpus, AuthX, recovery, deletion/revocation, and independent frozen evaluation gates, including F0065 assessment correctness, lineage, temporal freshness, and complete derived-result access (sections 96 to 98, 110, 115, 121, 124). |
| [F0033 — pgvector retrieval](./F0033-pgvector-retrieval/README.md) | Planned | Versioned pgvector retrieval over persisted content with eligibility inside the vector query, stable projection identity and independent rebuild/checkpoint contracts (RET-33-01–03; master blueprint section 127). |
| [F0034 — AGE graph projection](./F0034-age-graph-projection/README.md) | Planned | Rebuildable AGE projection with directed typed lineage, per-hop eligibility, compatible temporal views and consumer-specific checkpoints (RET-34-01–04). Extraction output remains separate from the canonical projection; no spectral baseline dependency. |
| [F0035 — Hybrid search + consistent authorized rows/counts/facets/graph scope](./F0035-hybrid-search-and-authorized-scope/README.md) | Planned | Governed hybrid seeding and bounded typed expansion with one execution basis, authorized rows/counts/facets/paths and safe fallback; PPR is optional (RET-35-01–09). Settle F0033/F0034 contracts before Phase B approval; measure baseline before F0068. |
| [F0036 — Evidence-aware retrieval / grounded generation](./F0036-evidence-aware-retrieval-and-grounded-generation/README.md) | Planned | Budget-aware evidence sets with exact model token counting, locator/current-authority revalidation, explicit gaps and answer-basis linkage (RET-36-01–08); typed authorized queries still own counts/amounts. No spectral prerequisite. |
| [F0037 — Native Semantic Conversation Engine + Onyx-inspired Chat mechanics](./F0037-native-semantic-conversation-engine/README.md) | Planned | The native conversation engine implements turn trees, streaming, citations, branching, attachments, and feedback studied from Onyx while keeping Nebula's semantic model and scoping (sections 37, 72). |
| [F0038 — Chat with Document](./F0038-chat-with-document/README.md) | Planned | Chat rooted on a document distinguishes what the document says from what the Brain currently accepts and cites content blocks as evidence (sections 38, 113.1). |
| [F0039 — Chat with Entity](./F0039-chat-with-entity/README.md) | Planned | Chat rooted on an account, policy, or claim expands context only through permitted relationships and answers as of valid time and recorded time (sections 39, 113.1). |
| [F0040 — Conversation Graph](./F0040-conversation-graph/README.md) | Planned | A temporary conversation graph holds hypotheses and discovered relationships outside canonical truth until explicit promotion (sections 40, 41, 43). |
| [F0044 — Expanded Entity 360](./F0044-expanded-entity-360/README.md) | Planned | Entity 360 grows to relationships, conflicts, decisions, learned insights, and conversation with valid-as-of and known-as-of controls (section 70). |
| [F0045 — Cytoscape Graph Explorer](./F0045-cytoscape-graph-explorer/README.md) | Planned | The graph explorer visualizes the AGE projection with time-aware traversal inside the native semantic UX (section 73). |
| [F0046 — Semantic API](./F0046-semantic-api/README.md) | Planned | The semantic API expands the read surface over entities, facts, relationships, evidence, history, ontology, search, and graph with permission-safe retrieval on every path (sections 68, 120.3). |
| [F0047 — Read-only MCP + verified principal, bounded delegation, and evidence access](./F0047-read-only-mcp-and-bounded-delegation/README.md) | Planned | Read-only MCP tools use the same verified principal, resource scope, and evidence restrictions as the API; agents receive bounded delegation and no canonical write path (sections 69, 120.4). |
| [F0027 — Probabilistic entity resolution](./F0027-probabilistic-entity-resolution/README.md) | Planned | Fuzzy, embedding, and model-assisted entity resolution with reversible merges follows the deterministic v0.1 resolver; every merge stays inspectable through merge history (sections 53, 90). |
| [F0028 — Conflict and supersession](./F0028-conflict-and-supersession/README.md) | Planned | Generalized conflict handling resolves disagreeing assertions into accepted state while preserving both claims and their lineage (sections 54, 90). |
| [F0029 — Ontology discovery](./F0029-ontology-discovery/README.md) | Planned | Discovery proposes concepts, relationships, and abstractions from persisted content and conversations as learning candidates rather than editing the ontology directly (sections 33, 34, 90). |
| [F0030 — Ontology Workbench](./F0030-ontology-workbench/README.md) | Planned | Ontology authoring and release management with immutable module releases, dependency locks, change classification, dry-run impact analysis, and rollback (sections 21, 112). |
| [F0031 — Document/Extraction Profile Workbench](./F0031-document-and-extraction-profile-workbench/README.md) | Planned | Profile authoring with release hashes pinned to interpretation runs so changing a profile never silently reinterprets history (sections 7, 8, 112). Includes compiled profile/configuration previews and release hashes. |
| [F0066 — Open-statement extraction + signature alignment](./F0066-open-statement-extraction-and-signature-alignment/README.md) | Planned | ADR-0063 (accepted direction): extract narrative sources as open statements in their own words, then bind them to the ontology once per signature, with implication rules and set-exact materialization of typed assertions. Placed after the F0030/F0031 workbenches and before the F0032 evolution engine, which recomputes per signature. |
| [F0032 — Knowledge Evolution Engine](./F0032-knowledge-evolution-engine/README.md) | Planned | When an ontology or profile release changes meaning, the engine determines affected profiles, content, derived facts, and candidates and schedules targeted reinterpretation over persisted content without physical reparse (sections 30, 112). |
| [F0041 — Learning Plane](./F0041-learning-plane/README.md) | Planned | The learning plane holds candidates, evidence, gaps, and reasoning-pattern candidates with independent-support rules so repetition never becomes proof (sections 31 to 35, 110.5). |
| [F0042 — Knowledge promotion/governance](./F0042-knowledge-promotion-and-governance/README.md) | Planned | Governed promotion moves conversation artifacts and learning candidates into canonical knowledge or the ontology through review and provenance checks (sections 32, 42). |
| [F0043 — Generalized review queues / governance](./F0043-generalized-review-queues-and-governance/README.md) | Planned | Review queues generalize beyond extraction correction to conflicts, merges, candidates, and promotions, with the Review Panel kept for evidence-oriented adjudication and business approval kept separate (sections 75, 111.2, 125). |
| [F0067 — Graph Observatory](./F0067-graph-observatory/README.md) | Planned | Proposed ADR-0071 and ADR-0072: make recorded answer traces and learning runs inspectable and replayable on demand, read-only, from the trace contract carried into F0016, F0036 to F0038, F0041 and F0042. Placed after the learning plane, governance and review queues it projects from. Consumes recorded governed-retrieval diagnostics (RET-67-01); rendering never gates baseline trace emission. |
| [F0048 — Process domain model](./F0048-process-domain-model/README.md) | Planned | Process semantics separate canonical, observed, and execution state so workflow state never masquerades as enterprise truth (sections 59, 60). |
| [F0049 — Canonical Transition Service](./F0049-canonical-transition-service/README.md) | Planned | Every process state change is a canonical commit through the transition service with evidence and authorization (section 61). |
| [F0050 — Temporal.io](./F0050-temporal-io/README.md) | Planned | Temporal owns durable execution and proposes state changes only through canonical commit services (section 62). Activities invoke the shared bounded document service under the ADR-0074 controls. |
| [F0051 — Process Workbench](./F0051-process-workbench/README.md) | Planned | Process definitions and instances become authorable and inspectable once transition semantics are canonical (sections 59, 91). |
| [F0052 — Normative constraints](./F0052-normative-constraints/README.md) | Planned | Obligations such as issue-within-24-hours are modeled separately from fact modes and evaluated against canonical and execution state (section 57). |
| [F0053 — Hypothetical scenarios](./F0053-hypothetical-scenarios/README.md) | Planned | Scenarios assume facts without asserting them and stay apart from canonical truth through an explicit knowledge mode (sections 58, 113.1). |
| [F0054 — Process reconciliation](./F0054-process-reconciliation/README.md) | Planned | The reconciliation view shows canonical, observed, execution, and normative state side by side and flags disagreement (section 74). |
| [F0055 — Native reasoning](./F0055-native-reasoning/README.md) | Planned | Generalized native ontology inference and broader business-rule composition extend the bounded F0065 v0.1 evaluator, preserving exact inputs, rule versions, evidence, and explicit rejection of unsupported constructs (sections 45, 92, 112, 124). |
| [F0056 — Derived dependency invalidation](./F0056-derived-dependency-invalidation/README.md) | Planned | Automatic propagation across persisted derived canonical facts invalidates and recomputes dependencies after input changes; it extends the lineage introduced by F0065 without being a prerequisite for its on-demand v0.1 assessments (sections 55, 56, 124). |
| [F0057 — Decision ledger](./F0057-decision-ledger/README.md) | Planned | Decisions record the exact fact versions, recorded-time snapshot, rule, ontology, and model versions used (section 63). |
| [F0058 — Historical decision replay](./F0058-historical-decision-replay/README.md) | Planned | Replay reconstructs what was known at decision time from the ledger and recorded-time state without reinstating revoked access (sections 63, 110). |
| [F0059 — Execution gate](./F0059-execution-gate/README.md) | Planned | Agent-proposed actions pass authorization, ontology constraints, business rules, process and temporal state, evidence requirements, and unresolved conflicts before ALLOW, DENY, or REVIEW (section 64). |
| [F0060 — Reasoning-pattern governance](./F0060-reasoning-pattern-governance/README.md) | Planned | Repeated analytical patterns become governed reasoning-pattern candidates promoted into skills, rule sets, or workflows with provenance (sections 35, 45). |
| [F0061 — Advanced retrieval](./F0061-advanced-retrieval/README.md) | Planned | Dense+sparse retrieval, multivectors, reranking and optional Qdrant when scaling warrants (ADR-0033). Spectral/heat experiments are F0068; available rerankers contribute comparison evidence without blocking the baseline. |
| [F0062 — Advanced reasoners](./F0062-advanced-reasoners/README.md) | Planned | Additional reasoner providers such as OWL-DL, Datalog, and advanced scenario simulation plug in around the semantic core without owning meaning (sections 92 to 94). |
| [F0063 — Future DSL](./F0063-future-dsl/README.md) | Planned | A PULSE-like executable process DSL compiles to canonical process semantics and never becomes a second truth store (section 94). |
| [F0068 — Spectral graph retrieval experiments](./F0068-spectral-graph-retrieval-experiments/README.md) | Planned | Conditional spectral/heat retrieval experiments after measured F0035/F0036 baseline; separate scope, scheduling and cost decision, numerical/security proofs and incremental quality/cost evaluation required. Baseline can ship without this feature; F0061 retains advanced retrieval scope. |
<!-- generated:end roadmap:later -->

## Abandoned

<!-- generated:begin roadmap:abandoned -->
| Feature | Superseded By | Rationale |
|---------|---------------|-----------|
<!-- generated:end roadmap:abandoned -->

## Completed

<!-- generated:begin roadmap:completed -->
| Feature | Completed Date | Evidence |
|---------|----------------|----------|
| [F0001 — Repository and engineering foundation](./archive/F0001-repository-and-engineering-foundation/README.md) | 2026-09-10 | All seven stories implemented and proven live; ADR-0040/0041/0044/0049/0050 accepted, ADR-0058 accepted as amended; ten capabilities bound to as-built source at G7; signoff complete for all five required roles. |
| [F0002 — Tenancy-aware domain kernel + verified stable principal and scope contracts](./archive/F0002-tenancy-aware-domain-kernel-and-principal-contracts/README.md) | 2026-09-28 | All six stories implemented and proven on PostgreSQL through every existing consumer (feature run 2026-09-27-bb7c8d1d): EX-AUTHX-001–018 observed as expected, changed-kernel coverage 94.04%; migrations 0005–0007 (0007 = BLUEPRINT §4.11 safeguards by operator scope amendment); ADR-0061/0062 accepted for the bounded F0002 scope; six capabilities bound to as-built source at G7; signoff complete for all five required roles. |
| [F0003 — PostgreSQL persistence](./archive/F0003-postgresql-persistence/README.md) | 2026-10-04 | All four stories verified in feature run 2026-10-03-57d14a51: the approved persistence ownership and phase boundaries are recorded; clean PostgreSQL upgrade reached revision 0007; all 12 live PostgreSQL acceptance tests and the 11-test persistence package CI coverage gate passed; G7 bound the as-built persistence contract to source; signoff is complete for all five required roles. No implementation source files changed in this feature run. |
| [F0004 — Content artifact model](./archive/F0004-content-artifact-model/README.md) | 2026-10-21 | All four stories and 25 ACs verified in feature run 2026-10-17-8a6cc79f; G4 explicitly approved; twenty required story/role signoffs. Engine 229, neuron 93 and restore four pass; four optional inference/tokenizer skips; changed runtime 90.60%. G7 as-built bindings and generated layers pass. V2 remains disabled; security and activation follow-ups retained. |
| [F0005 — One-time document ingestion](./archive/F0005-one-time-docling-ingestion/README.md) | 2026-10-28 | All five stories closed in feature run 2026-10-25-4020923b on the S0004-AC7 rejection branch; G3 passed after one rework round, G4 approved by the operator; twenty-five story/role signoffs. Final neuron 260, engine 424 (pre-existing failures only), seven live lanes and the post-decision check pass. |
| [F0006 — Assertion plane + origin + interpretation basis](./archive/F0006-assertion-plane-origin-and-interpretation-basis/README.md) | 2026-11-05 | Five Done stories, 35 observed ACs, 336 unique passing final product cases; changed-code coverage 1170/1266 (92.4171%). Both implementation review findings repaired. SEC-01 dependency/resource-isolation remediation is required before untrusted or production PDF ingestion. |
| [F0007 — FactSlot model](./archive/F0007-factslot-model/README.md) | 2026-11-10 | All six stories Done after seven-finding remediation; prior completion superseded through G8; no open product findings. ADR-0077 accepted 2026-11-10. |
| [F0064 — Repository instructions and planning-check adoption](./archive/F0064-repository-instructions-and-planning-check-adoption/README.md) | 2026-11-14 | All four stories Done; 23/23 ACs re-verified at framework pin d90bbb6 in feature run 2026-11-14-3325803a; 0 tooling defects, 3 stale documentation statements and review finding CR-1 repaired; QE, Code Reviewer and DevOps signoff complete; CI green on PR |
| [F0008 — Bitemporal canonical facts](./archive/F0008-bitemporal-canonical-facts/README.md) | 2026-11-19 | All seven stories Done after remediation; 46/46 ACs (S0004 AC1 and S0007 AC6 amended by the operator) and the six ADR-0078 proof gates met; no open blocking findings. ADR-0078 accepted 2026-11-19. |
| [F0011 — JSON Schema contract system](./archive/F0011-json-schema-contract-system/README.md) | 2026-11-23 | All six stories Done; 41/41 ACs observed; 443 shared cases / 1329 results agree across Python JSON Schema, generated Pydantic and AJV; five required roles signed every story; the three G3 Lows were fixed before operator approval. ADR-0079 proofs met; the ADR stays Proposed pending operator acceptance. |
| [F0009 — Provenance + human-correction lineage](./archive/F0009-provenance-and-human-correction-lineage/README.md) | 2026-11-25 | All six stories Done; 41/41 ACs observed with EX-PROV-001-005 reproduced on PostgreSQL 18; 464 shared cases / 1392 results agree across JSON Schema, generated Pydantic and AJV; five required roles signed every story; the one G3 Low was fixed before operator approval. ADR-0080 proofs met; the ADR stays Proposed pending operator acceptance. |
| [F0012 — Foundation ontology](./archive/F0012-foundation-ontology/README.md) | 2026-11-26 | Done / Archived 2026-11-26 (feature run 2026-11-26-54387a08, G0–G8); foundation@1 committed; 46/46 ACs; ADR-0081 Proposed. |
| [F0021 — Native React semantic shell + OIDC/session contract and safe re-auth behavior](./archive/F0021-native-react-semantic-shell-and-oidc-session/README.md) | 2026-11-28 | All nine stories Done; 55/55 ACs observed; engine 2123 tests, shell 60 tests and 28/28 real-browser specs (Chromium and Firefox, authentik 2026.2.0) pass; ADR-0051/0082 Accepted 2026-11-29. |
| [F0010 — Change/retraction semantics](./archive/F0010-change-and-retraction-semantics/README.md) | 2026-11-30 | Done / Archived 2026-11-30 (feature run 2026-11-30-119eb5ab); reclosed after approved remediation 2026-12-07-f3dec3e8; ADR-0083 Accepted 2026-12-07. |
| [F0013 — Insurance Core GL ontology](./archive/F0013-insurance-core-gl-ontology/README.md) | 2026-12-12 | Done / Archived; re-proved in drift-reconcile run 2026-12-13-bc44f6c0; F0013-SEC-01 resolved; caller trace F0013-SEC-02 resolved at G7. |
| [F0014 — Document Profile model](./archive/F0014-document-profile-model/README.md) | 2026-12-19 | Done / Archived in feature run 2026-12-18-bfac554b; ADR-0085 Accepted 2026-12-19; follow-ups CR-F14-01 (F0015), SEC-F14-01/02 (F0026). |
<!-- generated:end roadmap:completed -->

## Review History

Newest first. Each entry records why Now/Next changed at that review.

- 2026-12-19: F0014 closed (feature run `2026-12-18-bfac554b`) and moved to Completed; Now keeps F0018; F0015 is dependency-ready. Full roadmap re-review left to the next PM review.
- 2026-12-15: product-manager roadmap review after F0013 closed. F0018 pulled forward from Later into Now beside F0014 (all dependencies archived; gates F0019, F0020, F0022, F0065). F0020 moved from Later into Next. F0017 entry dependencies are met. Completed-table hygiene: F0010 sorted by date, F0010/F0012 evidence summaries added.
- 2026-12-12: F0013 completed and archived in feature run `2026-12-11-b713d54f`; Now leaves F0014; Next/Later priorities unchanged.
- 2026-12-07: F0010 remediation 2026-12-07-f3dec3e8 approved and ADR-0083 accepted; Now/Next priorities unchanged.
- 2026-11-30: F0010 completed and archived in feature run `2026-11-30-119eb5ab`, leaving Now = F0013, F0014; F0018 is unblocked on the temporal/commit path.
- 2026-11-29 roadmap review after F0021: Now = F0010, F0013, F0014, all dependency-ready; Next = F0017, F0015, F0016; Later unchanged.
- 2026-11-28: F0021 completed and archived in feature run `2026-11-28-47f4da29`, so Now is empty until the next roadmap review; F0022 and F0023 can build on the shell route seam.
- 2026-11-26: F0012 completed and archived in feature run `2026-11-26-54387a08`, leaving Now = F0021; F0010 heads Next and F0013 can compose on foundation@1.
- 2026-11-25: F0009 completed and archived in feature run `2026-11-24-08701e37`, leaving Now = F0012 and F0021; F0010 heads Next on the temporal/commit path.
- 2026-11-23: F0011 completed and archived in feature run `2026-11-22-885e8734`, leaving Now = F0009, F0012 and F0021; F0012's feature run is unblocked.
- 2026-11-20: PM roadmap review after F0008 closed: Now = F0011, F0009, F0012 and F0021. F0009 and F0021 are dependency-ready. F0012 is planned alongside F0011 and built after it. Next is reordered by dependency readiness: F0010, F0013, F0014, F0017, F0015, F0016.
- 2026-11-19: F0008 re-closed after second remediation run `2026-11-19-8cfcd0ff` (earlier `2026-11-18-bce4909b`); originally completed in `2026-11-17-1a4ae2f0`, leaving Now = F0011.
- 2026-11-14: F0064 retroactive closeout completed and archived in feature run `2026-11-14-3325803a`, leaving Now = F0008 + F0011.
- 2026-11-10: product-manager roadmap review after F0007 closeout: Now = F0008 + F0011 as parallel temporal and contract/ontology lanes, plus the F0064 retroactive closeout; Next reordered by dependency readiness, with F0021 pulled forward from Later as an independent UI lane; F0065 rationale records approved planning and its open plan-review H1–H3.
- 2026-11-10 (earlier the same day): F0007 rearchived after operator-approved remediation in `2026-11-09-81798e61`.
- 2026-11-06: governed retrieval carry-ins landed for F0033–F0036/F0067.
