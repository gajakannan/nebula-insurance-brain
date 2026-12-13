# F0013 personas

These are existing product personas, reused without inventing research or runtime roles.

| Persona | Job in F0013 | Pain / required outcome | Story ownership |
|---|---|---|---|
| [Sameer — Domain Steward](../../../examples/personas/domain-steward.md) | Owns what an insurance-core or GL term means; reviews the composed release's impact report before activation | A product label mistaken for a coverage, or a role mistaken for a party type; needs every class defined once and the release reviewed before use | S0001, S0002, S0003, S0006 |
| [Mateo — Document Intelligence Engineer](../../../examples/personas/document-intelligence-engineer.md) | Consumes GL predicates and the pinned release that F0015 profiles and F0016 runs will cite | Needs exact predicate keys, bases and expected-form rules; a missing limit must be reported, not filled | S0004, S0005, contributor to S0007 |
| [Priya — GL Underwriter](../../../examples/personas/gl-underwriter.md) | Relies on GL limits compared by F0065 | An aggregate read as an occurrence limit, or two currencies compared; needs basis and currency on every limit | Beneficiary of S0003, S0004, S0005 |
| [Ingrid — Persistence Engineer](../../../examples/personas/persistence-engineer.md) | Installs the release and keeps GL commits consistent with the kernel | Unqualified money or a floating dependency makes history irreproducible; legacy rows must stay untouched | S0004, S0006, S0007 |

Success means every planned acceptance criterion later has observed proof, no GL value is stored without its basis and currency, and no persona gains install, activation or business authority implicitly. Priya's screens remain F0023/F0065; these requirements use command-line and service entry points.
