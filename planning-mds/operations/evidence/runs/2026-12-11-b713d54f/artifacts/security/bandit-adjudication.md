# Supplemental Bandit disposition

Reviewer: Codex / independent Security Reviewer. Date: 2026-12-12.

The required primary SAST is the actual Semgrep wrapper scan (`sast-semgrep.txt` and its SARIF). Bandit is supplemental, not a silent replacement.

`sast-bandit.txt` is an invalid scan: Bandit 1.8.6 under Python 3.14 raised scan exceptions on every file despite exit 0. It is not a clean result. `sast-bandit-py313.txt` records an unavailable interpreter. `sast-bandit-compatible.txt` and `sast-bandit.json` record the completed Bandit 1.8.6 / Python 3.13 scanner-only retry: 15 authored Python sources, 4,858 lines, zero scan errors, eight low B101 assertions, and no medium/high alerts. No application dependency, lockfile or deployed runtime was changed to run the scanner.

| Source anchor | Existing assertion | Manual disposition |
|---|---|---|
| `engine/packages/brain-domain/src/brain_domain/fact_values.py:153` | Decimal exponent is an integer | Existing lexical validation admits finite decimals only; no input validation depends on the assertion. |
| `engine/packages/brain-factslots/src/brain_factslots/answers.py:164` | Answer value is present | Helper is called only inside the explicit `answer.value is not None` branch. |
| `engine/packages/brain-factslots/src/brain_factslots/resolution.py:89` | Rejected result has a reason | Internal result serialization invariant; no authority or untrusted-input check. |
| `engine/packages/brain-factslots/src/brain_factslots/resolution.py:243` | Raw qualifiers are a mapping | `_parse` already calls `canonical_qualifiers`, which rejects non-mappings before insertion. |
| `engine/packages/brain-ontology/src/brain_ontology/authoring.py:497` | Clean term is a dictionary | Schema/clean authoring processing establishes the term shape. |
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py:303` | Cardinality constraint names an existing property | Existing validated constraint-reference processing establishes the property before this internal branch. |
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py:311` | Domain constraint names an existing property | Same validated reference invariant. |
| `engine/packages/brain-ontology/src/brain_ontology/compiler.py:315` | Range constraint names an existing property | Same validated reference invariant. |

All eight assertions are preexisting lines in the reviewed files, not new F0013 trust-boundary guards. Removing them under optimized Python does not remove authorization, tenant/KB, qualifier, value, schema or transaction validation. They are adjudicated informational tool matches, with no new security finding or waiver.
