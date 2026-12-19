"""F0014 document profiles at runtime (ADR-0085 D3-D6).

`classification` records declared classifications and corrections, `selection`
chooses exactly one released profile, `completeness` is the pure package
evaluator, `packages` records packages, members and completeness results,
`authority` decides a set of artifact keys fail closed, and `reads` serves the
two read routes. Everything is append-only and runs inside the caller's
transaction; nothing here commits, reinterprets or writes a fact.
"""
