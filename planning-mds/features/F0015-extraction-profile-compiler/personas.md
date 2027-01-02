# F0015 personas

These are existing product personas. F0015 adds no persona and no runtime role.

| Persona | Job in F0015 | Pain / required outcome | Story ownership |
|---|---|---|---|
| [Sameer — Domain Steward](../../examples/personas/domain-steward.md) | Authors, reviews and releases extraction profiles and their field meanings | Field meaning is hidden in Python code; needs each field's predicate, basis and conventions as data they can review | S0001, S0002, S0003 |
| [Mateo — Document Intelligence Engineer](../../examples/personas/document-intelligence-engineer.md) | Runs compiled profiles on saved content and measures them | Long documents are refused, endorsements are not read, and extracted values support nothing; needs complete reads with named refusals | S0004, S0005, S0006, S0007 |
| [Rosa — Business Reviewer](../../examples/personas/business-reviewer.md) | Will review mapped values once F0016 stores them | Needs the printed text and every disputed candidate, not a silently chosen one | Beneficiary of S0004, S0005 |
| [Priya — GL Underwriter](../../examples/personas/gl-underwriter.md) | Will rely on limits, dates and forms read from policies | A general aggregate shown as the each-occurrence limit would mislead a decision | Beneficiary of S0004, S0007 |

Rosa's and Priya's screens belong to F0022 and F0023. F0015 uses command-line and worker entry points only.
