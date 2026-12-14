"""RDF query-row rendering shared by the semantic RDF gate and the F0013 example checks.

Kept separate so `insurance_gl_examples` does not import `validate_semantic_rdf`,
which imports it back (a cycle that double-loaded the gate when run as __main__).
"""

from __future__ import annotations


def render(value) -> str:  # type: ignore[no-untyped-def]
    """Compare query rows by IRI local name or literal lexical form; unbound is ''."""
    from rdflib import URIRef

    if value is None:
        return ""
    return str(value).rsplit("/", 1)[-1] if isinstance(value, URIRef) else str(value)
