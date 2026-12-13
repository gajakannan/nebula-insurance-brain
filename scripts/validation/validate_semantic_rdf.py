#!/usr/bin/env python3
"""Execute the Cedar Bridge RDF, OWL-RL, SHACL and SPARQL expectations.

The checks need the optional `semantic-rdf` tools (`pip install -e '.[semantic-rdf]'`).
Without them the result is `skipped` and the exit code is 0, unless `--require`
is passed, which CI does. A pass covers only the selected expectations in
expected-results.yaml; it is not Nebula runtime, assessment or AGE behaviour.
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
from importlib import metadata
from pathlib import Path

import yaml

import insurance_gl_examples

ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path("planning-mds/examples/commercial-pc-account")
TOOLS = ("rdflib", "pyshacl", "owlrl")


def check_bundle(folder: Path) -> list[str]:
    from owlrl import DeductiveClosure, OWLRL_Semantics
    from pyshacl import validate as shacl_validate
    from rdflib import Graph
    from rdflib.compare import isomorphic

    def parse(name: str, fmt: str = "turtle") -> Graph:
        return Graph().parse(folder / name, format=fmt)

    findings: list[str] = []
    manifest = yaml.safe_load((folder / "release.yaml").read_text(encoding="utf-8"))
    expected = yaml.safe_load((folder / "expected-results.yaml").read_text(encoding="utf-8"))
    asserted = parse("snapshot.ttl")
    if not isomorphic(asserted, parse("snapshot.jsonld", "json-ld")):
        findings.append("snapshot.ttl and snapshot.jsonld are not isomorphic")

    consequences = parse("expected-inferences.ttl")
    findings += [f"expected inference already asserted: {t}" for t in consequences if t in asserted]
    closure = Graph() + asserted
    for module in manifest["modules"]:
        closure.parse(folder / module["file"], format="turtle")
    DeductiveClosure(OWLRL_Semantics).expand(closure)
    findings += [f"expected inference missing after OWL-RL: {t}" for t in consequences if t not in closure]

    for case in expected["shacl"]:
        conforms, _, report = shacl_validate(
            parse(case["data"]), shacl_graph=parse(case["shape"]),
            inference="none", meta_shacl=True, do_owl_imports=False)
        if conforms != case["conforms"]:
            findings.append(f"SHACL {case['shape']} on {case['data']}: expected conforms={case['conforms']}, "
                            f"got {conforms}\n{report}")

    for query in expected["queries"]:
        rows = sorted(
            [render(value) for value in row]
            for row in asserted.query((folder / query["file"]).read_text(encoding="utf-8")))
        wanted = sorted([str(value) for value in row] for row in query["rows"])
        if rows != wanted:
            missing = [row for row in wanted if row not in rows]
            extra = [row for row in rows if row not in wanted]
            findings.append(f"{query['file']}: expected {len(wanted)} rows, got {len(rows)}; "
                            f"missing {missing}, unexpected {extra}")
        for pattern in query.get("forbidden", []):
            hits = [row for row in rows if len(row) == len(pattern)
                    and all(want == "*" or want == got for want, got in zip(pattern, row))]
            if hits:
                findings.append(f"{query['file']}: forbidden row {pattern} returned {hits}")
    return findings


RELEASE = Path("ontology/releases/foundation/1")


def check_foundation(root: Path) -> list[str]:
    """F0012-S0003 AC7 / S0007 AC2: the compiled foundation release and the account-scoped
    Cedar Bridge cases on production IRIs."""
    from owlrl import DeductiveClosure, OWLRL_Semantics
    from pyshacl import validate as shacl_validate
    from rdflib import RDF, RDFS, Graph, URIRef
    from rdflib.compare import isomorphic

    folder = root / FOLDER / "foundation"
    release_dir = root / RELEASE
    findings: list[str] = []
    release = Graph().parse(release_dir / "release.ttl", format="turtle")
    if not isomorphic(release, Graph().parse(release_dir / "release.jsonld", format="json-ld")):
        findings.append("foundation@1: release.ttl and release.jsonld are not isomorphic")
    snapshot = Graph().parse(folder / "snapshot.ttl", format="turtle")
    if not isomorphic(snapshot, Graph().parse(folder / "snapshot.jsonld", format="json-ld")):
        findings.append("foundation: snapshot.ttl and snapshot.jsonld are not isomorphic")
    expected = yaml.safe_load((folder / "expected-results.yaml").read_text(encoding="utf-8"))
    closure = Graph() + release + Graph().parse(folder / "untyped-domain-probe.ttl", format="turtle")
    DeductiveClosure(OWLRL_Semantics).expand(closure)
    ont = "urn:nebula:ont:"
    for subject, relation, obj in expected["inferences"]["expected"]:
        triple = (URIRef(ont + subject), RDFS.subClassOf, URIRef(ont + obj))
        if relation != "subClassOf" or triple not in closure:
            findings.append(f"foundation: expected entailment missing: {subject} {relation} {obj}")
    for node, cls in expected["inferences"]["forbidden_types"]:
        if (URIRef("https://example.invalid/nebula/data/" + node), RDF.type, URIRef(ont + cls)) in closure:
            findings.append(f"foundation: domain/range inferred a type: {node} a {cls}")
    for case in expected["shacl"]:
        data = Graph().parse(folder / case["data"], format="turtle") + release
        conforms, _, report = shacl_validate(
            data, shacl_graph=Graph().parse(folder / case["shape"], format="turtle"),
            inference="rdfs", meta_shacl=True, do_owl_imports=False)
        if conforms != case["conforms"]:
            findings.append(f"foundation SHACL {case['data']}: expected conforms={case['conforms']}, got {conforms}\n{report}")
    for query in expected["queries"]:
        rows = sorted(
            [render(value) for value in row]
            for row in snapshot.query((folder / query["file"]).read_text(encoding="utf-8")))
        wanted = sorted([str(value) for value in row] for row in query["rows"])
        if rows != wanted:
            findings.append(f"foundation {query['file']}: expected {wanted}, got {rows}")
        for pattern in query.get("forbidden", []):
            hits = [row for row in rows if len(row) == len(pattern)
                    and all(want == "*" or want == got for want, got in zip(pattern, row))]
            if hits:
                findings.append(f"foundation {query['file']}: forbidden row {pattern} returned {hits}")
    return findings


def render(value) -> str:
    """Compare query rows by IRI local name or literal lexical form; unbound is ''."""
    from rdflib import URIRef
    if value is None:
        return ""
    return str(value).rsplit("/", 1)[-1] if isinstance(value, URIRef) else str(value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product-root", type=Path, default=ROOT)
    parser.add_argument("--require", action="store_true", help="fail instead of skipping when the RDF tools are absent")
    args = parser.parse_args()
    try:
        versions = {tool: metadata.version(tool) for tool in TOOLS}
    except metadata.PackageNotFoundError as error:
        print(json.dumps({"check_id": "semantic-rdf", "status": "fail" if args.require else "skipped",
                          "reason": f"optional RDF tool not installed: {error.name}; "
                                    "pip install -e '.[semantic-rdf]'"}, indent=2))
        return 1 if args.require else 0
    findings = check_bundle(args.product_root.resolve() / FOLDER)
    findings += check_foundation(args.product_root.resolve())
    findings += insurance_gl_examples.check_rdf(args.product_root.resolve())
    print(json.dumps({
        "check_id": "semantic-rdf",
        "status": "fail" if findings else "pass",
        "scope": "selected Cedar Bridge RDF equivalence, OWL-RL, SHACL and query expectations, "
                 "including production foundation@1 and insurance-gl@1 projections (F0012/F0013)",
        "python": platform.python_version(),
        "tools": versions,
        "findings": findings,
    }, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
