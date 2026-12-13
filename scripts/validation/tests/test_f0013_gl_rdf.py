"""Strict RDF proof for committed F0013 release exports (synthetic development).

This belongs to the root semantic-rdf validation runtime, which installs the
declared RDF tools. It adds no RDF dependency to engine runtime tests and never
skips a required RDF assertion.
"""

from pathlib import Path

from rdflib import OWL, RDFS, Graph, URIRef
from rdflib.compare import isomorphic

ROOT = Path(__file__).resolve().parents[3]
RELEASE = ROOT / "ontology/releases/insurance-gl/1"
ONT = "urn:nebula:ont:"


def test_s0007_rdf_roundtrip_and_validation_only_domain_range() -> None:
    turtle = Graph().parse(RELEASE / "release.ttl", format="turtle")
    jsonld = Graph().parse(RELEASE / "release.jsonld", format="json-ld")
    assert isomorphic(turtle, jsonld)
    assert (
        URIRef(ONT + "insurance.gl.coverage"),
        RDFS.subClassOf,
        URIRef(ONT + "insurance.coverage"),
    ) in turtle
    assert (
        URIRef(ONT + "insurance.coverage-form.coverage"),
        OWL.inverseOf,
        URIRef(ONT + "insurance.coverage.form"),
    ) in turtle
    assert not list(turtle.triples((None, RDFS.domain, None)))
    assert not list(turtle.triples((None, RDFS.range, None)))
