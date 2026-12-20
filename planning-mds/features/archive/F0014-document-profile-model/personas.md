# F0014 personas

These are existing product personas, reused without inventing research or runtime roles.

| Persona | Job in F0014 | Pain / required outcome | Story ownership |
|---|---|---|---|
| [Mateo — Document Intelligence Engineer](../../../examples/personas/document-intelligence-engineer.md) | Declares each document's classification and each policy package at intake; relies on the selected profile before extraction | A hand-typed profile string decides what a run interprets; needs one released profile chosen deterministically, or a named refusal | S0004, S0005, S0006 |
| [Sameer — Domain Steward](../../../examples/personas/domain-steward.md) | Authors and approves profiles and the loss-run vocabulary; reviews the impact report and activates the release | A profile that names a missing module or overlaps another profile silently changes interpretation; needs every profile reviewed before use | S0001, S0002, S0003 |
| [Rosa — Business Reviewer](../../../examples/personas/business-reviewer.md) | Reads a package's completeness and a document's selected profile through the read route (later on Document 360, F0022) | Cannot tell whether a form is absent from the policy or absent from the package; needs the missing component named | S0007 |
| [Priya — GL Underwriter](../../../examples/personas/gl-underwriter.md) | Relies on answers that report an incomplete package | "No exclusion" stated when the exclusion endorsement was simply not supplied (EX-OWN-002) | Beneficiary of S0006, S0007 |
| [Noor — Security Administrator](../../../examples/personas/security-administrator.md) | Needs the new route to reveal nothing outside the caller's tenant and knowledge base | A completeness answer that leaks another tenant's document or form | S0007 |
| [Ingrid — Persistence Engineer](../../../examples/personas/persistence-engineer.md) | Keeps classification, selection and completeness records append-only and consistent with the job lease | A corrected classification that rewrites history, or a run whose profile differs from its selection | S0004, S0005, S0008 |

Success means every planned acceptance criterion later has observed proof, no interpretation job starts without a recorded released-profile selection, and no persona gains install, activation or business authority implicitly. Rosa's and Priya's screens remain F0022/F0023; these requirements use command-line, service, worker and API entry points.
