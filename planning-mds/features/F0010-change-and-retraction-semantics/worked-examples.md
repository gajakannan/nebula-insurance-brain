# F0010 worked examples

All examples are synthetic, illustrative development expectations extending EX-GL-001 (a fictional General Liability policy). They are not observed runtime proof. Identifiers are placeholders.

## EX-CHG-001 — Endorsement is `superseded`

Prior fact: per-occurrence limit `$2,000,000`, valid from 2026-01-01, recorded 2026-01-05 from the binder.
Endorsement dated 2026-06-01 (dated positive evidence) raises it to `$5,000,000`.
Commit: `change_reason = superseded`, successor `PRESENT`, start 2026-06-01. The predecessor closes in recorded time and a server-written `split` remainder keeps 2026-01-01 to 2026-06-01 at `$2,000,000`.
Reads: valid 2026-03-01 returns `$2,000,000`; valid 2026-07-01 returns `$5,000,000`. Both were true for their periods. Change rows: `superseded` (predecessor to new), `split` (predecessor to remainder).
**Boundary:** a start basis of `MENTION_C` is still refused `succession_start_unanchored`.

## EX-CHG-002 — Bad extraction is `corrected`

The same prior `$2,000,000` was read from a table whose column header was misattributed; the true limit was `$1,000,000` for the whole period. A reviewer's `CORRECT` decision supports a commit with `change_reason = corrected`, successor `PRESENT $1,000,000`, same valid range.
Stored rows differ from EX-CHG-001: the change row says `corrected`, the successor carries the review decision, and the explanation never says the limit changed in 2026-06. Reads at recorded time before the commit still return `$2,000,000`.
**Boundary:** the identical values committed as `superseded` would assert a real change. The two commits are distinguishable from stored rows alone.

## EX-CHG-003 — Reviewed retraction, no replacement

A date-of-loss limit `$2,000,000` was extracted from a clause that belongs to a different policy. A reviewer `REJECT`s it. Commit: `change_reason = retracted`, review decision attached, successor state `NOT_FOUND` with the F0007 scope searched, the predecessor's valid range copied exactly.
Reads: recorded before the retraction returns `$2,000,000`; recorded after, same valid time, returns `NOT_FOUND` (not `NOT_PROCESSED`, not `EXPLICIT_NEGATIVE`).
**Refusals:** successor `EXPLICIT_NEGATIVE` gives `retraction_state_invalid`; a successor covering a shorter range gives `retraction_range_mismatch`; no review decision gives `review_decision_required`; the same transition as `superseded` gives `state_supersession_refused`.

## EX-CHG-004 — Four events stay distinct

1. The source document is withdrawn by its owner: `SOURCE_WITHDRAWN`. No version changes; affected version ids are listed for review.
2. A reviewer then retracts the one affected fact: `CANONICAL_RETRACTED`.
3. A security administrator revokes a reader's grant: `ACCESS_REVOKED`. Facts are unchanged; that reader's current reads fail, including at historical coordinates.
4. An authorized deletion tombstones the document content: `AUTHORIZED_DELETION`. It is never recorded as a retraction.
**Boundary:** a payload typed `AUTHORIZED_DELETION` that carries `change_reason = retracted` is refused `lifecycle_event_substitution`.

## EX-CHG-005 — `corrected` to a missing answer versus `retracted`

A reviewer examines a limit extracted as `$2,000,000` and decides the correct answer for the slot is "not stated" in that document package, producing a corrected assertion with that missing answer (`CORRECT` decision). Commit: `change_reason = corrected`, successor `NOT_STATED`, same valid range. Allowed under PRD A1.
A different reviewer instead `REJECT`s the value as belonging to another policy; no replacement assertion exists. Commit: `retracted`, successor `NOT_FOUND`.
**Selection rule:** the decision action decides. `corrected` with a `REJECT` decision, or `retracted` with a `CORRECT` decision, is refused `change_reason_decision_mismatch`. Fixtures C03–C06 in `contract-examples.json`.
**Content binding:** the `CORRECT` decision's corrected assertion says `$1,000,000`. A commit labelled `corrected` with that decision but a `$5,000,000` successor (same `PRESENT` state), or a `NOT_FOUND` successor with a different searched scope than the corrected assertion states, is refused `correction_content_mismatch` and writes nothing (fixtures C19, C20, C22). The server derives the reviewed value from the stored decision; the caller never supplies it.

## EX-CHG-006 — Reserved reasons and their boundary cases

- `expired` (owner F0056): a fact whose own validity lapsed by rule. Boundary: a policy term that simply ended is an ordinary end revision, not `expired`.
- `invalidated` (owner F0056): a fact ended because an input it was derived from was retracted. Boundary: retracting the input (EX-CHG-003) does not itself invalidate the derived fact in F0010; the affected ids are only identified.
- `merged` (owner F0027): an entity-resolution merge. Boundary: a duplicate-party correction before F0027 is a `corrected`, never `merged`.
In v0.1 a caller supplying any of these is refused `change_reason_not_available` naming the owner; `split` supplied by a caller is refused `change_reason_reserved` (fixtures C11–C13).

## EX-CHG-007 — Retracting an ETERNAL fact

An ETERNAL predicate (valid `(,)`, for example a policy's line of business) was extracted wrongly as `GL` and a reviewer rejects it. Commit: `retracted`, successor `NOT_FOUND`, valid time still `(,)`, recorded-time only; reads before the retraction return `GL`. Without a reviewed reason the same changed answer is still `eternal_conflict` (fixtures C15–C17, C21).
**Unchanged versus changed:** re-asserting the same `GL` answer under a non-reviewed `superseded` replaces the version whole as shipped (C21); changing it to `Property` is `eternal_conflict` (C17). The server derives `answer_changed` with the existing `_same_answer` normalization.
**Source closure:** if the document that attested the original value is later revoked while the slot grant remains, the ordinary GET, the validity-unknown read and the commit response return the non-disclosing 404 rather than any copied attestation date (S0003 AC10).
