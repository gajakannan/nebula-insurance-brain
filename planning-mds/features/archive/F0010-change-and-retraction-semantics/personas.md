# F0010 personas

Existing product personas, reused without inventing research or runtime roles.

| Persona | Job in F0010 | Pain / required outcome | Story ownership |
|---|---|---|---|
| [Rosa — Business Reviewer](../../../examples/personas/business-reviewer.md) | Decide that an extraction was wrong and withdraw it on evidence | A retraction must not erase what was believed, nor imply a source said "not stated" | S0002, S0003 |
| [Ingrid — Persistence Engineer](../../../examples/personas/persistence-engineer.md) | Implement and prove reasons, guards and reads | Reasons must be unambiguous and rollback-safe; history stays append-only | S0001, S0005, S0006 |
| [Priya — GL Underwriter](../../../examples/personas/gl-underwriter.md) | Rely on endorsement history | A mis-extracted limit must never look like an endorsement | S0002 |
| [Noor — Security Administrator](../../../examples/personas/security-administrator.md) | Keep withdrawal, retraction, revocation and deletion separate | Revoking access must not change facts; deletion must not masquerade as retraction | S0004 |

Success means every acceptance criterion later has observed proof and no persona gains a new runtime role.
