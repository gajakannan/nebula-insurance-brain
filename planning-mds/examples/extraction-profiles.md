# Extraction profiles, field mapping and split reading (F0015)

Synthetic planning examples for F0015 (v0.1A; [ADR-0087](../architecture/decisions/ADR-0087-compiled-extraction-profiles-and-released-field-mapping.md), Proposed). Outcomes are written from the [PRD](../features/F0015-extraction-profile-compiler/PRD.md) and stories. Nothing has been executed. F0015-S0007 will add the reproduction command and observed results. No example is a real document or part of a frozen holdout.

## EX-EXTPROF-001 — Released field mapping

**Definition:** The part of a compiled extraction profile that says which released predicate, subject and limit basis a printed field answers.

**Worked:** "$1,000,000" beside "Each Occurrence" becomes `gl:limit@v1` with amount 1000000, currency USD and basis `insurance.limit-basis.each-occurrence`.

**Boundary:** "Included" in the same place is `AMOUNT_UNREADABLE`. The printed word is kept and there is no answer.

**Owner:** [F0015-S0004](../features/F0015-extraction-profile-compiler/F0015-S0004-map-extracted-values-to-typed-answers.md).

## EX-EXTPROF-002 — Reading convention

**Definition:** A rule in the released profile for something the page leaves unstated: what "$" means, the order of a numeric date, or who issues a form number.

**Worked:** "01/02/2026" becomes 2026-01-02, and the result records `month-day-year`. "CG 00 01" gets the issuer scheme `iso`.

**Boundary:** "CAD 1,000,000" stays CAD. "01/02/26" has no answer. "XYZ 100" keeps its text with `IDENTIFIER_SCHEME_UNRESOLVED`.

**Owners:** [F0015-S0001](../features/F0015-extraction-profile-compiler/F0015-S0001-author-and-validate-extraction-profiles.md), F0015-S0004.

## EX-EXTPROF-003 — Composed profile

**Definition:** One base profile plus extensions that only add fields.

**Worked:** `gl-declarations-fields@1` and `gl-endorsement-fields@1` both take policy number and issuing carrier from `policy-document-base@1`.

**Boundary:** An extension that declares `policy_number` again is rejected with `EXTRACTION_FIELD_DUPLICATE`, naming both files.

**Owners:** F0015-S0001, [F0015-S0002](../features/F0015-extraction-profile-compiler/F0015-S0002-compile-profiles-into-reproducible-artifacts.md).

## EX-EXTPROF-004 — Split reading

**Definition:** Reading a long document in several planned calls and combining the answers by a fixed rule.

**Worked:** A 30-form schedule is read in several parts, and all 30 pairs come back in document order.

**Boundary:** One part says the general aggregate is $2,000,000 and another says $3,000,000. The result is `PARTS_DISAGREE` with both candidates and no answer. CG 20 10 printed on two rows comes back as two rows; if the model returns a third, that one is `VALUE_UNLOCATED`.

**Owner:** [F0015-S0005](../features/F0015-extraction-profile-compiler/F0015-S0005-budget-and-split-long-documents.md).

## EX-EXTPROF-005 — Unresolved reference

**Definition:** Printed text that names a party, form or coverage before Nebula knows which entity it is.

**Worked:** The printed carrier name is returned for the `issuing-carrier` role with `REFERENCE_UNRESOLVED`. The policy number waits for the same carrier.

**Boundary:** A carrier name that matches a known organization is still not linked here. F0017 decides identity.

**Owner:** F0015-S0004; resolution in [F0017](../features/F0017-deterministic-entity-resolution/README.md).
