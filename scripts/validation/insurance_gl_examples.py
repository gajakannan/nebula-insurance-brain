"""F0013 teaching-only checks over production-IRI projections and counterfactual examples."""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

import build_insurance_gl_examples as build
from rdf_values import render

# The exact alphabetic resource consumed by brain_domain.fact_values.iso4217_codes.
# Read it directly so root planning checks remain usable without importing engine packages.
KERNEL_CURRENCY_CODES = Path(
    "engine/packages/brain-domain/src/brain_domain/data/iso4217-2026-01.txt"
)


def currency_codes(root: Path) -> frozenset[str]:
    raw = (root / KERNEL_CURRENCY_CODES).read_text(encoding="utf-8")
    return frozenset(
        line.strip()
        for line in raw.splitlines()
        if line.strip() and not line.startswith("#")
    )


def example_outcome(root: Path, data: dict) -> dict:
    """Execute declared example checks, not the deferred F0014/F0065 consumers."""
    definitions = json.loads(
        (root / "planning-mds/schemas/fact-slot-key-v1.schema.json").read_text()
    )["$defs"]
    schema = definitions["money_value"]
    identifier_schema = definitions["identifier_value"]
    terms = json.loads((root / build.RELEASE / "normalized.json").read_text())["terms"]
    bases = {
        t["term"]["id"]
        for t in terms
        if t["term"].get("code_of") == "insurance.limit-basis"
    }
    errors = []
    supported_currencies = currency_codes(root)
    for value in data.get("limits", []):
        if list(Draft202012Validator(schema).iter_errors(value)):
            errors.append("MALFORMED_AMOUNT")
            continue
        try:
            if Decimal(value["amount"]) < 0:
                errors.append("MALFORMED_AMOUNT")
        except InvalidOperation:
            errors.append("MALFORMED_AMOUNT")
        if value["currency"] not in supported_currencies:
            errors.append("CURRENCY_INVALID")
        if not value.get("basis"):
            errors.append("BASIS_REQUIRED")
        elif value["basis"] not in bases:
            errors.append("QUALIFIER_CODE_UNKNOWN")
    triggers = data.get(
        "triggers", [data.get("trigger", "insurance.coverage-trigger.occurrence")]
    )
    if len(triggers) > 1:
        errors.append("MULTIPLE_TRIGGERS")
    trigger = triggers[0] if triggers else None
    if (
        data.get("retroactive_date")
        and trigger == "insurance.coverage-trigger.occurrence"
    ):
        errors.append("RETRO_DATE_OCCURRENCE")
    required_links = {
        "policy": (
            ("terms", "POLICY_TERMS_MISSING"),
            ("accounts", "POLICY_ACCOUNT_MISSING"),
        ),
        "policy-term": (("policies", "TERM_POLICY_MISSING"),),
        "program": (("accounts", "PROGRAM_ACCOUNT_MISSING"),),
    }.get(data.get("entity_kind"), ())
    for field, reason in required_links:
        if not data.get(field):
            errors.append(reason)
    if "policy_number" in data:
        number = data["policy_number"]
        if (
            list(Draft202012Validator(identifier_schema).iter_errors(number))
            or number.get("identifier_type") != "policy-number"
            or not number.get("scheme", "").startswith("carrier:")
        ):
            errors.append("POLICY_NUMBER_UNSCOPED")
    form_identity = None
    if data.get("entity_kind") == "coverage-form":
        identifier = data.get("form_identifier")
        edition = data.get("edition")
        if not identifier:
            errors.append("FORM_IDENTIFIER_MISSING")
        elif list(Draft202012Validator(identifier_schema).iter_errors(identifier)):
            errors.append("FORM_IDENTIFIER_MALFORMED")
        if not edition:
            errors.append("FORM_EDITION_MISSING")
        if identifier and edition and not errors:
            # Teaching identity tuple only; F0017 owns runtime entity resolution.
            form_identity = [identifier["scheme"], identifier["value"], edition]
    for field, code in (
        ("policies", "TERM_MULTIPLE_POLICIES"),
        ("accounts", "POLICY_MULTIPLE_ACCOUNTS"),
        ("programs", "POLICY_MULTIPLE_PROGRAMS"),
    ):
        if len(data.get(field, [])) > 1:
            errors.append(code)
    if data.get("endorsement") and (
        not data.get("operation") or not data.get("amended_term")
    ):
        errors.append("ENDORSEMENT_INCOMPLETE")
    wanted = data.get("requested_basis", "insurance.limit-basis.each-occurrence")
    complete = any(value.get("basis") == wanted for value in data.get("limits", []))
    result = {
        "structural": "FAIL" if errors else "PASS",
        "errors": sorted(set(errors)),
        "complete_limit": "INVALID_INPUT"
        if errors
        else ("PRESENT" if complete else "MISSING_INPUT"),
    }
    if form_identity:
        result["form_identity"] = form_identity
    if "received_forms" in data:
        forms = {
            "insurance.coverage-trigger.occurrence": "CG 00 01",
            "insurance.coverage-trigger.claims-made": "CG 00 02",
        }
        expected = {"declarations", *data.get("schedule", [])}
        if trigger in forms:
            expected.add(forms[trigger])
        missing = sorted(expected - set(data["received_forms"]))
        result["forms"] = {
            "status": "UNDETERMINED"
            if trigger not in forms
            else ("INCOMPLETE" if missing else "COMPLETE"),
            "missing": missing,
        }
    if "location_limits" in data:
        # Independent counterfactual snapshot, not a temporal commit implementation.
        values = dict(data["location_limits"])
        change = data.get("location_endorsement")
        if change is None:
            raise ValueError(
                "F0013: a location_limits case must declare its location_endorsement"
            )
        values[change["location"]] = change["amount"]
        result["location_limits"] = values
    return result


def validate_structure(root: Path) -> list[str]:
    folder = root / build.TARGET
    findings = []
    projected = json.loads((folder / "records.json").read_text())
    if projected != build.project_records(root):
        findings.append(
            "F0013: production projection differs from selected historical source facts/release"
        )
    if json.loads((root / build.GL_TARGET).read_text()) != build.gl_projection(root):
        findings.append(
            "F0013: EX-GL-001 production projection differs from its original outcomes/lineage"
        )
    normalized = json.loads((root / build.RELEASE / "normalized.json").read_text())
    constraints = {
        c["id"]: c
        for module in normalized["modules"]
        for c in module["normalized"]["constraints"]
    }
    terms = {row["iri"] for row in normalized["terms"]}
    for entity in projected["entities"]:
        if entity["type"] not in terms:
            findings.append(f"F0013: undeclared entity type {entity['type']}")
    for row in projected["statements"]:
        if row["property"] not in terms or (
            "iri" in row["value"] and row["value"]["iri"] not in terms
        ):
            findings.append(f"F0013: undeclared property/code in {row['subject_ref']}")
        if row["value"].get("type") == "money":
            if (
                example_outcome(root, {"limits": [row["value"]]})["structural"]
                != "PASS"
            ):
                findings.append(
                    f"F0013: malformed supplied money in {row['subject_ref']}"
                )
            if row.get("qualifiers", {}).get("basis") != row["value"].get("basis"):
                findings.append(
                    f"F0013: value and slot basis disagree in {row['subject_ref']}"
                )
        if (
            row["property"] == build.ONT + "insurance.policy-term.policy-number"
            and example_outcome(root, {"policy_number": row["value"]})["structural"]
            != "PASS"
        ):
            findings.append(f"F0013: unscoped policy number in {row['subject_ref']}")
        if not all(
            row.get(key)
            for key in (
                "source_fact_refs",
                "source_assertion_refs",
                "source_evidence_refs",
                "source_commit_refs",
            )
        ):
            findings.append(
                f"F0013: missing projection lineage for {row['subject_ref']}"
            )
    for case in json.loads((folder / "boundary-cases.json").read_text())["cases"]:
        if case.get("constraint_id"):
            declaration = constraints.get(case["constraint_id"], {})
            if declaration.get("stage") != "example-validation":
                findings.append(
                    f"F0013 {case['id']}: contextual minimum is not declared for example-validation"
                )
        actual = example_outcome(root, case["input"])
        if actual != case["expected"]:
            findings.append(
                f"F0013 {case['id']}: expected {case['expected']}, got {actual}"
            )
    source = json.loads((root / build.GL_SOURCE).read_text())
    gl = json.loads((root / build.GL_TARGET).read_text())
    if [a["outcome"] for a in source["assessments"]] != [
        a["outcome"] for a in gl["assessments"]
    ]:
        findings.append("F0013: EX-GL-001 expected assessment outcomes changed")
    return findings


def _rdf_graph(root: Path):  # type: ignore[no-untyped-def]
    from rdflib import Graph

    return Graph().parse(root / build.TARGET / "snapshot.ttl", format="turtle")


def rdf_queries(root: Path) -> list[dict]:
    folder = root / build.TARGET
    return yaml.safe_load((folder / "expected-results.yaml").read_text())["queries"]


def check_rdf_integrity(root: Path, graph=None) -> list[str]:  # type: ignore[no-untyped-def]
    """Turtle/JSON-LD isomorphism and generated-fixture currency."""
    from rdflib import Graph
    from rdflib.compare import isomorphic

    folder = root / build.TARGET
    graph = graph if graph is not None else _rdf_graph(root)
    findings = []
    if not isomorphic(
        graph, Graph().parse(folder / "snapshot.jsonld", format="json-ld")
    ):
        findings.append("F0013: production Turtle/JSON-LD snapshots are not isomorphic")
    for path, content in build.outputs(root).items():
        if (root / path).read_text() != content:
            findings.append(f"F0013: stale generated production fixture {path}")
    return findings


def check_rdf_query(root: Path, query: dict, graph=None) -> list[str]:  # type: ignore[no-untyped-def]
    """One declared production query: exact expected rows and no forbidden row."""
    folder = root / build.TARGET
    graph = graph if graph is not None else _rdf_graph(root)
    findings = []
    rows = sorted(
        [render(value) for value in row]
        for row in graph.query((folder / query["file"]).read_text())
    )
    wanted = sorted([[str(value) for value in row] for row in query["rows"]])
    if rows != wanted:
        findings.append(f"F0013 {query['file']}: expected {wanted}, got {rows}")
    for pattern in query.get("forbidden", []):
        if any(
            len(row) == len(pattern)
            and all(a == "*" or a == b for a, b in zip(pattern, row))
            for row in rows
        ):
            findings.append(f"F0013 {query['file']}: forbidden row {pattern}")
    return findings


def check_rdf(root: Path) -> list[str]:
    graph = _rdf_graph(root)
    findings = check_rdf_integrity(root, graph)
    for query in rdf_queries(root):
        findings += check_rdf_query(root, query, graph)
    return findings
