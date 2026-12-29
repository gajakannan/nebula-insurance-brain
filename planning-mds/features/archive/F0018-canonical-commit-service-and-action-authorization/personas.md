# F0018 personas

Reuse established product personas; no new persona implies a permission grant.

| Persona | Existing definition | F0018 job and success evidence |
|---|---|---|
| Priya — GL Underwriter | [GL underwriter](../../../examples/personas/gl-underwriter.md) | Rely on issued rather than requested terms; inspect attributable accepted versions and exact dependencies |
| Rosa — Business Reviewer | [Business reviewer](../../../examples/personas/business-reviewer.md) | Adjudicate evidence without becoming the canonical approver; retain exact correction/decision lineage |
| Sameer — Domain Steward | [Domain steward](../../../examples/personas/domain-steward.md) | Propose an operator-reviewed policy release; see the exact applicable rule instead of confidence-based precedence |
| Dana — Platform Engineer | [Platform engineer](../../../examples/personas/platform-engineer.md) | Recover retry/outbox failures with attributable outcomes and no duplicate effects |
| Ingrid — Persistence Engineer | [Persistence engineer](../../../examples/personas/persistence-engineer.md) | Prove atomic history, secure runtime roles and tenant/KB isolation without administrative test shortcuts |
| Noor — Security Administrator | [Security administrator](../../../examples/personas/security-administrator.md) | Record authorized lifecycle intent and current restrictions without exposing deleted content |

The operator approves released source-authority policy under ADR-0038. Engineering and stewardship personas receive no implicit operator, commit, delete or policy grant. Rosa's annotation is separate from the accepting service actor. External brokers/MGAs remain outside v0.1 access scope.
