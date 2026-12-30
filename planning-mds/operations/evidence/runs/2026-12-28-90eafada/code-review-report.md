# Feature Code Review Report — F0018 Canonical commit service + action authorization

- Run: `2026-12-28-90eafada`
- Reviewer: Claude / Code Reviewer
- Date: 2026-12-29
- Scope: the uncommitted worktree against base `e85b165` (`artifacts/diffs/changed-files.txt`)
- Reviews: first review; re-review 1 (R47 to R53); re-review 2 (R54 to R57); confirmation of the last two fixes, all on the same date
- Result: APPROVED WITH RECOMMENDATIONS

## Summary

- Assessment: APPROVED WITH RECOMMENDATIONS. No critical or high defect is open.
- Open now: Critical 0, High 0, Medium 0, Low 1 (CR-F18-09, a text correction in progress). CR-F18-06 (low) is accepted as it is.
- First review: Critical 0, High 1, Medium 2, Low 6. Re-review 1 added High 1, Medium 3, Low 1, and re-review 2 added Medium 1, Low 1. All of these are closed except CR-F18-06 and CR-F18-09.
- A present answer now needs a cited assertion that states it. None of my attempts to get a contradicting present value accepted succeeds any more, and a blank assertion no longer supports an explicit "no".

First review, for the record:

- The transaction, locking, delivery and rollback design held up under reading and in the suites I reran. The blocking defect is that the coordinator never compares the submitted value with what the cited source states, so source authority can be satisfied by a document that says something else.

**Reviewer independence (disclosed).** This review was made by a separate agent that did not write the code. It is the same model family as the implementers. I did not rely on their reports for the findings below.

## Reviewed Files

- Read in full: `brain_commits` (all modules), `brain_persistence/{commits,commit_delivery,commit_runtime,runtime_scope,guarded,operator_capabilities,operator_commands,operator_runtime}.py`, `brain_security/execution.py`, `brain_worker/{outbox_projector,identity}.py`, migrations 0021 and 0022 with the guard SQL, `test_f0018_commits.py`, `test_f0018_delivery.py`, the commit harness.
- Read as diffs: the API, `brain-temporal`, `brain-jobs`, `brain-ontology`, `brain-documents`, neuron `brain_ingestion`, the ops and e2e script folders, Compose, CI, runbooks, and the modified engine tests. Both deleted test files were read at the base commit.

## Validation Artifacts

I ran these myself in the worktree image against `brain-f0018-pg`:

| Run | Result |
|---|---|
| `test_f0018_commits.py`, `test_f0018_delivery.py` | 67 passed |
| `test_f0018_dependencies_lifecycle.py`, `test_f0018_migration.py`, `brain-commits/tests` | 71 passed |
| `test_f0018_runtime_roles.py`, `test_f0018_operator.py` | 49 passed |
| Throwaway reproductions, kept outside the repository | confirm CR-F18-01 to CR-F18-05 |

The later runs are listed in [Re-review 1](#re-review-1) and [Re-review 2](#re-review-2).

## Severity-Ranked Findings

These are the findings of the first review with their resolution. Line numbers in them refer to the code before the fixes. Later findings are in [Re-review 1](#re-review-1) and [Re-review 2](#re-review-2).

Paths are under the `packages` folder of the engine workspace unless stated.

### Critical

None.

### High

**CR-F18-01: a commit may state a value that its cited authoritative source contradicts.** Confirmed by a run.

- Where: `brain-commits/src/brain_commits/policy.py:92` (`select_source`), called from `coordinator.py:582`.
- `select_source` compares the answers of the cited assertions only with each other. Nothing compares `proposal.value` with them. `require_commit_sources` (`brain-persistence/.../assertions.py:829`) checks lineage and eligibility, not the value. I found no other check, and no document that discloses the gap.
- Scenario, run over HTTP: the attested issued package states USD 2,000,000 and the broker request states USD 5,000,000. The caller submits 5,000,000 and cites only the issued package. The response is 201, and the fact then reads as 5,000,000 with an `AUTHORITATIVE` source basis.
- The predicate is not compared either. The standard fixtures cite an assertion with `slot_type` `each_occurrence_limit` and value `{}` for a slot with predicate `test:hasAggregateLimit@v1`, and those commits succeed.
- Breaks: S0001 AC2, S0002 AC4, S0010 AC2 and EX-COMMIT-001. The audit record then names a policy and a source that do not support the fact.
- Why the tests miss it: `test_s0001_ac2_s0010_ac2_...` (`engine/tests/integration/test_f0018_commits.py:57`) always submits the value its own evidence states. Most other commits cite evidence whose value is `{}` (`engine/tests/fixtures/factslots/harness.py:174`, `brain-testing/.../commits.py:235`).
- Fix: compare the canonical proposal value with the answer of each supporting assertion, and check that the assertion concerns the slot's predicate and subject. Refuse a difference with a defined code. A reviewed correction must match the reviewed content, and a derived result needs its own explicit rule, because its value legitimately differs from its inputs. Then give the fixtures real values, and add the mismatch case.
- Limit: reproduced with a legacy (version 1) assertion. For version 2 assertions I read the same path and saw no value check, but did not run it.

- **Resolution: closed for the reported case** (R47). The reproduction now returns 202 `source_authority_conflict` and the fact stays unread. A wrong predicate returns 422. The bypass found in re-review 1 (CR-F18-10) is closed too.

### Medium

**CR-F18-02: a refusal can be recorded after the acceptance of the same attempt, and `read_attempt` then reports a landed commit as refused.** Confirmed by a run.

- Where: `coordinator.py:688` (`_refuse` ignores `attempt.accepted`) and `brain-persistence/.../commits.py:963` (`attempt` returns the latest event).
- Scenario A: a commit is accepted, and the caller resends it. The resend hits a transient database error after authorization. It answers 503 and appends `REFUSED/unavailable`. `read_attempt` then returns `REFUSED` with no commit result, although the fact exists.
- Scenario B: two identical requests race. The first fails and rolls back, the second commits, then the first records its refusal. The events are `ACCEPTED`, then `REFUSED`.
- A further resend still answers 200, so no second commit occurs. Breaks S0004 AC6 in the uncertain-commit case the design describes.
- Fix: in `_refuse`, when the attempt is already accepted, write neither a refusal nor a referral. Alternatively, make `attempt` prefer the accepted event.

- **Resolution: closed** (R48). The race and a resend with a fault at each write now leave only the `ACCEPTED` event, and `read_attempt` returns the result.

**CR-F18-03: an authorized deletion does not wait for a commit that cites its target.** Confirmed by a run.

- Where: `brain-commits/src/brain_commits/lifecycle.py:88` and `brain-persistence/.../operator_commands.py:365`. The deletion takes only the `f0018-tombstone` lock. Withdrawal and attestation take the `f0018-source` lock, which commits hold shared.
- Scenario: a commit has passed its last check of the slot. The deletion of its source artifact is recorded and committed. The commit then finishes with 201. I forced this order by running the deletion inside `record_acceptance`. When the deletion lands before the check on the tightened slot, the commit is correctly refused with 404.
- Effect: the 201 response and a new fact appear after the deletion was in force, against S0002 AC5 and S0008 AC5. By reading, later reads of the slot are denied, so the exposure is one response and one unwanted fact.
- Fix: take the exclusive source lock of the target's document versions (for a fact version, its slot) before the tombstone is written.

- **Resolution: closed** (R49). In my reproduction the deletion now waits, at both points. Citing an assertion that is already deleted was a separate gap, CR-F18-13, now closed.

### Low

- **CR-F18-04: an ACCEPT on a commit referral works as a derivation decision record.** Confirmed by a run (201). `brain-persistence/.../commits.py:1052` accepts any current ACCEPT or CORRECT. The design says an ACCEPT on such an item "grants nothing". The source policy still applies. Fix: exclude `COMMIT_REFERRAL` items. **Resolution: closed** (R50); the reproduction now returns 422.
- **CR-F18-05: evidence behind a derivation input is not checked when the result cites its own evidence.** Confirmed by a run (201). `brain-persistence/.../commits.py:378` checks the input slot only. If that slot was written before F0018, it was never tightened to its restricted source, so an actor without access to the source can derive from it. The same actor can already read the input fact (200), so nothing new is disclosed, but S0007 AC3 requires the check. Fix: always add the inputs' evidence to the closure. **Resolution: closed** (R50); the reproduction now returns 404.
- **CR-F18-06: every integrity error is reported as `concurrent_commit` (409).** By reading, not run: `brain-persistence/.../commits.py:996` includes check violations raised by triggers. A permanent refusal then looks retryable. Fix: map unique violations only, and treat the rest as an invariant failure. **Resolution: accepted, not changed** (R52). I agree: the 409 without detail is shipped behaviour that a security review fixed, and changing it is outside this feature.
- **CR-F18-07: a missing commit capability in `read_basis` may be audited as allowed and failed, not denied.** Suspected, not run: `brain_security/execution.py`, where `read` handles a denial raised inside `load`. Fix: record the denial, as `_refused` does. **Resolution: closed by reading** (R51); a denial raised inside `load` is now stored as a denial.
- **CR-F18-08: some tests prove less than they claim.** By reading, in `engine/tests/integration/test_f0018_commits.py`:
  - Line 392: the revocation race depends on a 30 ms sleep and may never race.
  - Line 726: failure injection starts near the referral write, not at the first write of the sink.
  - Line 806: the check that a key belongs to its principal ends without posting the second request. 
  - **Resolution: closed.** The race now waits for a commit that holds the capability, injection starts at the first write, and the second principal's request is posted.
- **CR-F18-09: documents disagree with the code.** `commit-design.md` (refusal taxonomy) gives 400 for a malformed body; the API answers 422, and the F0018 test expects 422. `g2-self-review.md` and `test-execution-report.md` say that all 70 criteria have an observed proof, which CR-F18-01 disproves for at least three. **Resolution: partly open.** The taxonomy now names the 422. The 70-criteria text in STATUS and the G2 reports waits for this verdict.

## Vertical-Slice Completeness

- [x] Data: migrations 0021 and 0022, models compared with the migration by a test
- [x] API: request version 2, outcome and basis problem
- [x] Worker, operator and release command lines
- [x] Frontend: regenerated contracts only, by scope
- [x] Commit rule complete for every answer state

## AC / Test Adequacy

Final verdicts:

| Story | Verdict |
|---|---|
| S0001 | Met. The issued answer wins, also when the source is cited only as ending evidence |
| S0002 | Met; CR-F18-10, CR-F18-12 and CR-F18-15 are closed |
| S0003 | Met |
| S0004 | Met; CR-F18-02 is closed |
| S0005 | Met. Failure at every write leaves no success |
| S0006 | Met. The crash, fence and rebuild tests use an administrator login; a separate test runs the projector as `brain_worker` |
| S0007 | Met by the mechanism, with a synthetic rule in tests. As shipped, every submitted derivation is refused until F0065 registers a rule (R55) |
| S0008 | Met; CR-F18-13 is closed |
| S0009 | No code defect found; the Security review decides |
| S0010 | Met; EX-GL-001 holds on every route I tried |

Modified and deleted tests:

- `test_facts_temporal_helpers.py` moved to `brain-commits/tests/test_window.py`; the cases match by name. `test_outbox.py` is replaced by stronger delivery tests.
- The API suites now use the real `brain_app` login, which is stronger than before.
- The replay expectation in `test_f0010_retraction.py` changed from 409 to 200, as S0005 requires.
- `test_batch_with_an_inaccessible_item_writes_nothing` now accepts two outcomes for the caller's own item. This follows the disclosed limit API-F18-01.
- Several older tests seed through `UnverifiedCommitRepository` or an administrator. They prove temporal logic only, as the execution report states.

## Architecture Compliance

- [x] `brain_commits` depends on ports; persistence implements them. The operator command line imports its composition lazily.
- [x] One coordinator reaches the canonical write. The low-level service needs a single-use acceptance proof.
- [x] Lock order in the commit path follows the design. The deletion command now takes the same locks in the same order.
- [x] No new third-party dependency. The wider scope (restore script, isolation amendment) is disclosed in R41 to R46.

## Coverage Verification

`coverage-report.md` matches `artifacts/coverage/changed-lines.json`: 2763 of 2904 statements (95.1%), migrations 281 of 283. The engine log adds up to 2803 passed and 3 failed. The combined coverage.py input is not kept in the run, so I could not recompute the figures from raw data.

## Not Checked

- I did not run the neuron, browser, restore, contract or dynamic-probe suites, or the full engine suite.
- The ops and e2e script folders, Compose and CI were read, not run. The restore fixture (`seed_restore_drill_fixture.py`) was not read.
- Contract schemas, OpenAPI, `sources.yaml` and the shared cases were not reviewed in detail. Generated files were not reviewed.
- `commit_models.py`, `brain_testing/runtime_roles.py` and the benchmark were not read.
- The F0018 migration, operator, process-configuration, runtime-role and worker-scope tests were reviewed by name, not line by line. Part of the neuron test diff and of the persistence diff for identity, throttling and ontology releases was not read.
- Migration 0022 was reviewed for logic, not attacked. That belongs to the Security review.

## Re-review 1

Scope: the changes for R47 to R53, their tests, and attempts to get a contradicting value accepted by other routes.

### Runs

| Run | Result |
|---|---|
| `test_f0018_commits.py`, `test_f0018_delivery.py` | 69 passed |
| `test_f0018_dependencies_lifecycle.py`, `test_f0018_migration.py`, `brain-commits/tests` | 77 passed |
| `test_f0018_operator.py`, `tests/security/test_f0018_runtime_roles.py` | 51 passed |
| `test_f0018_process_configuration.py` | 10 passed. A first run had 10 setup errors, because my shard name had a capital letter and the database was created in lower case |
| `test_f0009_corrections.py`, `test_temporal_v1_commit.py`, `test_temporal_concurrency.py`, `test_f0010_retraction.py`, `brain-temporal/tests` | 288 passed |
| My earlier reproductions of CR-F18-01 to CR-F18-05 | none reproduces |
| New throwaway reproductions, kept outside the repository | confirm CR-F18-10 to CR-F18-13 |

### New findings

**CR-F18-10 (high): a source cited only as ending evidence can still contradict the accepted value.** Confirmed by a run.
- **Resolution: closed** (R54). Both reproductions now return 422, and the existing 2,000,000 fact stays.

- Where: `brain-persistence/src/brain_persistence/commits.py:435` (`stated` holds only `evidence_refs`) and `brain-commits/src/brain_commits/policy.py:104` (`require_support` accepts an empty list).
- Scenario, over HTTP: the attested issued package states USD 2,000,000 and that fact is already accepted. The caller submits 5,000,000 with `evidence_refs: []`, the same package in `ending_evidence_refs` and an unknown end. The response is 201 with an `AUTHORITATIVE` basis. A read at noon on the first day, inside the attested window, then returns 5,000,000 instead of 2,000,000. It also works on an empty slot, and when the source is about another predicate.
- This is the harm of CR-F18-01 by another field. No supporting statement exists at all, and nothing refuses it. A commit with no evidence of either kind is refused correctly (422).
- Fix: refuse when no cited assertion states the answer, except for a reviewed missing answer or a derived result. If an end revision without supporting evidence must stay possible, allow it only when the answer equals the current version's answer. Add this case as a test that does not use `govern` (CR-F18-14).

**CR-F18-11 (medium): a derived result may contradict a source that it cites itself.** Confirmed by a run.
- **Resolution: closed** (R55). As shipped the API refuses every derivation with 422. With a registered rule, evidence that the result cites itself must agree. Tying the decision record to the result is left to F0065 in R55.

- Where: `commits.py:442` (`stated -= behind`).
- Scenario: slot A holds 2,000,000 from the issued package. The caller proposes 5,000,000 for slot B with the same predicate, cites the same package in `evidence_refs`, names A as the input, an invented `rule_ref`, and an ACCEPT decision on an unrelated assertion. The response is 201, `AUTHORITATIVE`.
- R47 decides that evidence behind an input states nothing about the result, which is right. But the exemption also removes evidence that the caller cites as support. The decision record is not tied to the inputs, the result or the rule either.
- The derivation record discloses all of this, and F0018 ships no producer. That is why it is not high. The HTTP route does accept it today.
- Fix: exempt only evidence that is reached through the inputs, and check what `evidence_refs` cites. Before F0065 adds a producer, tie the decision to the result, or keep `basis.derivation` closed to outside callers.

**CR-F18-12 (medium): a missing answer is accepted although the cited source states a value.** Confirmed by a run.
- **Resolution: closed** (R54). The unreadable amount now conflicts (202).

- Where: `policy.py:118`. A statement without a canonical form counts as agreement when the proposal is a missing answer.
- Scenario: the issued package states `{"literal": "$2,000,000"}` for the slot's predicate. The proposal `NOT_FOUND` citing it returns 201. With the canonical form of the same amount it is correctly refused (202).
- "Not readable as an answer" is not "states nothing". Fix: treat only an empty statement as agreement, and refer any other unreadable one to a person.

**CR-F18-13 (medium): a commit may cite an assertion that is already deleted, and the whole slot then becomes unreadable.** Confirmed by a run.
- **Resolution: closed** (R56). The commit now returns 422 and the older fact stays readable, also when the deletion lands just before the commit takes its locks.

- Where: no check of the cited assertions' tombstones in `coordinator._accept`. `brain_tombstoned` (migration 0021) finds an assertion only through stored fact versions or reviews, not through a proposal.
- Scenario: a slot has a readable fact. An operator deletes one other assertion. A commit that cites it returns 201, and the slot's old fact, readable before, now answers 404. History is append-only, so I see no command that repairs it. The result is the same when the deletion lands just before the commit takes its locks.
- For a deleted artifact or document version the commit is refused correctly (404), and so is a commit derived from a deleted fact version.
- Breaks S0008 AC5. Fix: after `lock_cited`, refuse with the generic 404 if a cited assertion, or one it corrects, has a tombstone.

**CR-F18-14 (low): two test helpers hide the support rule.** By reading.
- **Resolution: closed** (R54). `govern` adds a source only when nothing is cited, and the new tests send their bodies without it. `state_answers` still fills in a missing predicate, which I accept.

- `CommitGovernance.govern` adds a new source when `evidence_refs` is empty, and `state_answers` makes it agree with the proposal. No test that prepares its body this way can reveal CR-F18-10.
- `state_answers` also gives the slot's predicate to a source that has an explicit value but no predicate, so a forgotten predicate stays unnoticed. It never replaces an explicit value, so a stated contradiction still conflicts.
- I accept `state_answers` for the older suites, because `test_s0002_ac4_a_fact_never_contradicts_the_source_it_cites` uses explicit values. Those suites therefore prove nothing about support.
- Fix: do not add a source when ending evidence is present, and set the predicate only when the value is blank.

### What held

- Correction decisions: only the corrected value of a cited assertion is accepted. Another value, an ACCEPT decision, a decision on an uncited assertion, or no evidence is refused. A `superseded` commit may use the corrected value too, which is sound.
- `retracted` with a present answer, and all my malformed statement values, are refused without a 500.
- Legacy pilot slots: every proposal I tried got 400, so the raw comparison was not reached.
- Locks: documents, assertions, slots is the same order in commits and deletions. A deletion waits for a commit that holds the locks, also for a `FACT_VERSION` input, which the new tests do not cover. I saw no deadlock.
- Security changes (`write_audit`, role members, startup check): I found no functional defect. The Security review decides.

### Consequence to decide at G4

Under R47, an assertion with an extraction field name such as `each_occurrence_limit` cannot support a fact of an identity-v1 slot until F0024 releases a mapping. The rule is right, but it means that extraction output cannot become such a fact yet. The Product Manager should accept that explicitly.

### Not covered by re-review 1

Re-review 2 has since run version 2 assertions, and qualifiers are now refused.

- Version 2 assertions and name answers were checked by reading only. They use the same comparison. A name includes its own evidence reference, so a source supports it only if it states that reference too.
- An assertion's qualifiers are not compared with the slot, by reading. S0002 AC4 names qualifiers; R47 does not mention them.
- I did not rerun the full engine suite, or the neuron, browser, contract and restore suites.
- The limits under [Not Checked](#not-checked) still apply.

## Re-review 2

Scope: the changes for R54 to R56, their tests, further routes to a wrong answer, and legitimate commits that might now be refused. R57 belongs to the Security review.

### Runs

| Run | Result |
|---|---|
| `test_f0018_commits.py`, `test_f0018_delivery.py` | 69 passed |
| `test_f0018_dependencies_lifecycle.py`, `test_f0018_migration.py`, `brain-commits/tests` | 79 passed |
| `test_f0018_operator.py`, `test_f0018_runtime_roles.py`, `test_f0018_process_configuration.py` | 61 passed |
| `test_f0009_corrections.py`, `test_f0009_temporal_lineage.py`, `test_temporal_v1_commit.py`, `test_temporal_concurrency.py`, `test_temporal_reads.py` | 92 passed |
| `test_f0010_retraction.py`, `test_factslot_names.py`, `test_factslot_answers.py`, `test_assertion_consumers.py`, `brain-temporal/tests` | 280 passed |
| All my earlier reproductions | no finding reproduces. Two cases stop on mistakes in my own scripts, as before; other cases cover them |
| New throwaway tests, kept outside the repository | confirm CR-F18-15 |

### New findings

**CR-F18-15 (medium): a blank assertion supports an explicit negative.** Confirmed by a run.
- **Resolution: closed** (R54 as amended). See [Confirmation](#confirmation).

- Where: `brain-commits/src/brain_commits/policy.py:123`. Every state other than `PRESENT` counts as an absent answer, and an assertion with the value `{}` agrees with it.
- Scenario, over HTTP: the cited assertion has the slot's predicate and the value `{}`. The proposal `EXPLICIT_NEGATIVE` returns 201, and the fact is stored. This works with a version 1 source, and with a version 2 assertion that the normal admission service accepted. `NOT_APPLICABLE`, `CONFLICTING`, `AMBIGUOUS`, `ILLEGIBLE` and `NOT_PROCESSED` are accepted the same way.
- An explicit negative says that the document states "no". A blank assertion states nothing. R54 allows a blank source only for an absent answer, and `commit-design.md` (commit transaction, step 6) says that empty evidence never fabricates an explicit negative.
- It is not high, because no source is contradicted, and it needs a blank assertion with the exact predicate.
- Fix: let a blank assertion agree only with `NOT_FOUND` and `NOT_STATED`, which carry a search scope. Every other state must be stated by the source. An assertion that does state `EXPLICIT_NEGATIVE` already works (201).

**CR-F18-16 (low): the stored qualifiers and version 2 statements have no database test.** By reading.
- **Resolution: closed.** See [Confirmation](#confirmation).

- `cited()` now reads qualifiers through a join with the semantics table. Only a unit test covers the flag, with a hand-made `Statement`. If the join or its row security changed, a qualified assertion would silently count as unqualified.
- The code is right today: in my runs a version 2 assertion with a qualifier returned 422, one with the right amount 201, and one with another amount 202.
- Fix: add these three cases to the F0018 suite.

### Legitimate commits

- An honest end revision works when it cites the answer's source again, whether that source is undated or older than the ending note. A bounded end works as well.
- One case is now refused (422 `end_state_invalid`): an unknown end when the only source of the answer has the same date as the ending note. F0008 rules that positive evidence must be older than the end. Before R54 the caller could avoid this by leaving out the support. This follows from R54 and I do not count it as a defect.
- Honest version 2 assertions, reviewed corrections and reviewed retractions still pass.

### Order and scope of the new checks

- The tombstone check runs after the write in the same transaction, so a refusal leaves no fact. It looks at the whole slot. A slot with a deleted history is already denied before that point, so nothing new is refused.
- The rule set is a server constant behind a dependency without request input. A caller cannot register a rule.
- Validating the derivation before the "cites nothing" refusal only changes which 422 code is returned.

### Decisions for the Product Manager at G4

- Extraction field names cannot support an identity-v1 fact until F0024 (R47), and an assertion with any qualifier cannot either (R54).
- No derived result can be committed until F0065 registers a rule (R55).

### Not covered

- Name answers have only the existing tests, whose blank sources are filled in by the helper. I did not try a real assertion that states a name.
- I did not rerun the full engine suite, or the neuron, browser, contract and restore suites.
- R57 (event time) was not reviewed beyond the passing runtime-role tests.
- The limits under [Not Checked](#not-checked) still apply.

## Confirmation

Scope: the fixes for CR-F18-15 and CR-F18-16. By file time, only `policy.py`, the test helper `brain_testing/commits.py`, `test_policy.py` and the new `test_f0018_source_statements.py` changed among the engine, neuron and script sources since re-review 2.

- **CR-F18-15:** a blank assertion now agrees only with `NOT_FOUND` and `NOT_STATED`. My reproduction with a blank version 2 assertion now returns 202 `source_authority_conflict`. An assertion that states the explicit negative still returns 201. The unit test covers three of the other states; `CONFLICTING` and `NOT_PROCESSED` take the same path.
- **CR-F18-16:** `test_f0018_source_statements.py` runs five cases over HTTP with stored version 2 assertions: agrees, contradicts, qualified, says no, says nothing. The helper does not touch version 2 assertions, so these cases prove the rule.
- `state_answers` now makes a blank version 1 source state every proposal except those two. The older suites therefore still prove nothing about support, which I accept as before.

| Run | Result |
|---|---|
| `test_f0018_source_statements.py`, `test_f0018_commits.py`, `brain-commits/tests` | 106 passed |
| `test_f0018_dependencies_lifecycle.py`, `test_f0010_retraction.py`, `test_factslot_answers.py` | 89 passed |
| My reproductions of CR-F18-10 to CR-F18-13 and CR-F18-15 | none reproduces |

The coordinator reports a full engine run on this code in which only three restore tests failed, because they call Docker. I did not run or check that.

## Recommendation

APPROVE WITH RECOMMENDATIONS. No code finding is open. CR-F18-09 is a text correction.

## Recommendations

- [low] CR-F18-09 correct the 70-criteria claim in STATUS and the G2 reports — owner: Quality Engineer; follow-up: G7 of this run; non-blocking
