"""Observed production-IRI and counterfactual example proofs for F0013."""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

import pytest
from rdflib import URIRef

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/validation"))
import build_insurance_gl_examples as build
import insurance_gl_examples as examples


def test_production_projection_preserves_lineage_and_distinct_money_slots():
    data = build.project_records(ROOT)
    rows = [
        r
        for r in data["statements"]
        if r["property"].endswith("insurance.gl.coverage.limit")
    ]
    assert len(rows) == 4
    assert {r["value"]["basis"] for r in rows} == set(build.BASIS.values())
    assert all(len(r["source_fact_refs"]) == 4 for r in rows)
    assert all(r["qualifiers"]["basis"] == r["value"]["basis"] for r in rows)
    assert "urn:nebula:ont:insurance.limit" not in {e["type"] for e in data["entities"]}
    assert examples.validate_structure(ROOT) == []


# FR-QE-06 (run 2026-12-13-bc44f6c0): one proof node per declared query and AC,
# so a failure names its acceptance criterion instead of one aggregate result.
QUERY_ACS = {
    "queries/policy-number-scope.rq": "S0002-AC3",
    "queries/program.rq": "S0002-AC4",
    "queries/product-composition.rq": "S0002-AC5",
    "queries/submission-issued-term.rq": "S0002-AC6",
    "queries/coverage-money.rq": "S0007-AC1",
    "queries/account-360-contracting.rq": "S0007-AC1",
    "queries/broker-contact-reach.rq": "S0007-AC1",
    "queries/decision-rights.rq": "S0007-AC1",
}


def test_every_declared_query_has_an_ac_proof_node():
    assert {q["file"] for q in examples.rdf_queries(ROOT)} == set(QUERY_ACS)


def test_s0007_ac1_snapshots_isomorphic_and_generated_fixtures_current():
    assert examples.check_rdf_integrity(ROOT) == []


@pytest.mark.parametrize(
    "query_file",
    [pytest.param(f, id=f"{ac}-{Path(f).stem}") for f, ac in QUERY_ACS.items()],
)
def test_exact_production_query_rows_and_forbidden_rows(query_file):
    query = next(q for q in examples.rdf_queries(ROOT) if q["file"] == query_file)
    assert examples.check_rdf_query(ROOT, query) == []


def test_per_query_check_reports_mismatch_and_forbidden_rows():
    # CR-R3 (run 2026-12-13-bc44f6c0): a per-AC node is falsifiable.
    query = next(q for q in examples.rdf_queries(ROOT) if q["rows"])
    width = len(query["rows"][0])
    findings = examples.check_rdf_query(
        ROOT, {**query, "rows": [], "forbidden": [["*"] * width]}
    )
    assert any("expected []" in f for f in findings)
    assert any("forbidden row" in f for f in findings)


def test_aggregate_rdf_gate_matches_the_split_checks():
    assert examples.check_rdf(ROOT) == []


def test_unknown_historical_basis_label_is_a_named_error():
    # FR-CR-07: a source label without a production code fails clearly, not KeyError.
    with pytest.raises(ValueError, match="PerProject"):
        build.basis_code("PerProject")


def test_location_limits_without_endorsement_is_a_named_error():
    with pytest.raises(ValueError, match="location_endorsement"):
        examples.example_outcome(ROOT, {"location_limits": {"site-a": "1000000"}})


def test_policy_context_requires_its_own_account():
    valid = examples.example_outcome(
        ROOT, {"entity_kind": "policy", "terms": ["one"], "accounts": ["own-account"]}
    )
    assert valid["structural"] == "PASS"
    missing = examples.example_outcome(
        ROOT, {"entity_kind": "policy", "terms": ["one"], "accounts": []}
    )
    assert missing["structural"] == "FAIL"
    assert missing["errors"] == ["POLICY_ACCOUNT_MISSING"]
    assert missing["complete_limit"] == "INVALID_INPUT"
    multiple = examples.example_outcome(
        ROOT, {"entity_kind": "policy", "terms": ["one"], "accounts": ["one", "two"]}
    )
    assert multiple["structural"] == "FAIL"
    assert multiple["errors"] == ["POLICY_MULTIPLE_ACCOUNTS"]


def test_supplied_policy_number_requires_issuer_scope():
    context = {"entity_kind": "policy-term", "policies": ["one"]}
    assert examples.example_outcome(ROOT, context)["structural"] == "PASS"
    scoped = {
        "type": "identifier",
        "scheme": "carrier:EX-PC-MAPLE",
        "identifier_type": "policy-number",
        "value": "P-1",
    }
    assert (
        examples.example_outcome(ROOT, {**context, "policy_number": scoped})[
            "structural"
        ]
        == "PASS"
    )
    for number in (
        {"type": "identifier", "value": "P-1"},
        {**scoped, "scheme": "carrier"},
    ):
        invalid = examples.example_outcome(ROOT, {**context, "policy_number": number})
        assert invalid["structural"] == "FAIL"
        assert invalid["errors"] == ["POLICY_NUMBER_UNSCOPED"]
        assert invalid["complete_limit"] == "INVALID_INPUT"


def test_supplied_money_requires_supported_iso_currency():
    money = {
        "type": "money",
        "amount": "1",
        "currency": "ZZZ",
        "basis": "insurance.limit-basis.each-occurrence",
    }
    invalid = examples.example_outcome(ROOT, {"limits": [money]})
    assert invalid["structural"] == "FAIL"
    assert invalid["errors"] == ["CURRENCY_INVALID"]
    assert invalid["complete_limit"] == "INVALID_INPUT"
    for currency in ("USD", "EUR", "JPY"):
        valid = examples.example_outcome(
            ROOT, {"limits": [{**money, "currency": currency}]}
        )
        assert valid["structural"] == "PASS"
        assert valid["complete_limit"] == "PRESENT"


def test_policy_term_minimum_reads_the_derived_inverse():
    from owlrl import DeductiveClosure, OWLRL_Semantics
    from rdflib import RDF, Graph

    graph = build.graph_for(build.project_records(ROOT))
    graph += Graph().parse(ROOT / build.RELEASE / "release.ttl", format="turtle")
    inverse = URIRef(build.ONT + "insurance.policy.term")
    assert not list(graph.triples((None, inverse, None)))
    DeductiveClosure(OWLRL_Semantics).expand(graph)
    policies = list(graph.subjects(RDF.type, URIRef(build.ONT + "insurance.policy")))
    assert len(policies) == 7
    assert all(len(list(graph.objects(policy, inverse))) == 1 for policy in policies)


CASES = json.loads((ROOT / build.TARGET / "boundary-cases.json").read_text())["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_declared_example_constraints(case):
    original = copy.deepcopy(case["input"])
    assert examples.example_outcome(ROOT, original) == case["expected"]
    assert original == case["input"]


@pytest.mark.parametrize(
    "value,error",
    [
        (
            {
                "type": "money",
                "amount": 1.25,
                "currency": "USD",
                "basis": "insurance.limit-basis.each-occurrence",
            },
            "MALFORMED_AMOUNT",
        ),
        (
            {
                "type": "money",
                "amount": "-1",
                "currency": "USD",
                "basis": "insurance.limit-basis.each-occurrence",
            },
            "MALFORMED_AMOUNT",
        ),
        ({"type": "money", "amount": "1", "currency": "USD"}, "BASIS_REQUIRED"),
        (
            {"type": "money", "amount": "1", "currency": "USD", "basis": "unknown"},
            "QUALIFIER_CODE_UNKNOWN",
        ),
    ],
)
def test_supplied_value_errors_are_not_missing_inputs(value, error):
    result = examples.example_outcome(ROOT, {"limits": [value]})
    assert result["structural"] == "FAIL"
    assert error in result["errors"]
    assert result["complete_limit"] == "INVALID_INPUT"


def test_owner_survives_ended_insured_role_on_production_graph():
    graph = build.graph_for(build.project_records(ROOT))
    party = URIRef(build.DATA + "EX-PC-CONTRACTOR")
    prop = URIRef(build.ONT + "foundation.role-assignment.party")
    for subject in list(graph.subjects(prop, party)):
        graph.remove((subject, prop, party))
    rows = list(
        graph.query(
            (ROOT / build.TARGET / "queries/account-360-contracting.rq").read_text()
        )
    )
    assert {(str(row[0]).split("/")[-1], str(row[2])) for row in rows} == {
        ("EX-PC-POLICY-GL", "owner"),
        ("EX-PC-POLICY-PROGRAM-CONTRACTOR", "owner"),
    }


def test_ex_gl_001_uses_production_predicate_without_changing_outcomes():
    source = json.loads((ROOT / build.GL_SOURCE).read_text())
    actual = build.gl_projection(ROOT)
    assert actual["slots"][0]["predicate"] == "gl:limit@v1"
    assert actual["slots"][0]["qualifiers"] == {
        "basis": "insurance.limit-basis.each-occurrence"
    }
    for field in ("facts", "evidence", "reviews", "commits"):
        assert actual[field] == source[field]
    assert [r["outcome"] for r in actual["assessments"]] == [
        r["outcome"] for r in source["assessments"]
    ]


def test_form_identity_uses_issuer_number_and_edition_only():
    identifier = {
        "type": "identifier",
        "scheme": "issuer:ISO",
        "identifier_type": "coverage-form",
        "value": "CG 00 01",
    }
    one = examples.example_outcome(
        ROOT,
        {
            "entity_kind": "coverage-form",
            "form_identifier": identifier,
            "edition": "04 13",
        },
    )
    two = examples.example_outcome(
        ROOT,
        {
            "entity_kind": "coverage-form",
            "form_identifier": identifier,
            "edition": "12 19",
        },
    )
    assert one["form_identity"] != two["form_identity"]
    bad = examples.example_outcome(
        ROOT,
        {
            "entity_kind": "coverage-form",
            "form_identifier": {"value": "CG 00 01"},
            "edition": "04 13",
        },
    )
    assert "FORM_IDENTIFIER_MALFORMED" in bad["errors"]


@pytest.fixture
def copied_root(tmp_path):
    for folder in ("planning-mds/examples", "ontology/releases/insurance-gl"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    schema = Path("planning-mds/schemas/fact-slot-key-v1.schema.json")
    (tmp_path / schema).parent.mkdir(parents=True)
    shutil.copy(ROOT / schema, tmp_path / schema)
    (tmp_path / examples.KERNEL_CURRENCY_CODES).parent.mkdir(parents=True)
    shutil.copy(
        ROOT / examples.KERNEL_CURRENCY_CODES, tmp_path / examples.KERNEL_CURRENCY_CODES
    )
    return tmp_path


def test_changed_lineage_and_basis_are_detected(copied_root):
    path = copied_root / build.TARGET / "records.json"
    data = json.loads(path.read_text())
    row = next(r for r in data["statements"] if r["value"].get("type") == "money")
    row["qualifiers"]["basis"] = "insurance.limit-basis.per-person"
    row["source_fact_refs"] = []
    path.write_text(json.dumps(data))
    findings = examples.validate_structure(copied_root)
    assert any("projection differs" in f for f in findings)
    assert any("slot basis disagree" in f for f in findings)
    assert any("missing projection lineage" in f for f in findings)


def test_generator_check_is_read_only_and_rejects_stale_snapshot(
    copied_root, monkeypatch, capsys
):
    path = copied_root / build.TARGET / "snapshot.ttl"
    path.write_text(path.read_text() + "# stale\n")
    before = path.read_bytes()
    monkeypatch.setattr(
        sys, "argv", ["build", "--product-root", str(copied_root), "--check"]
    )
    assert build.main() == 1
    assert "snapshot.ttl" in capsys.readouterr().out
    assert path.read_bytes() == before


def test_production_generation_does_not_depend_on_active_feature_path(copied_root):
    archived = (
        copied_root / "planning-mds/features/archive/F0013-insurance-core-gl-ontology"
    )
    archived.mkdir(parents=True)
    assert build.outputs(copied_root) == build.outputs(ROOT)
    for name, value in build.outputs(ROOT).items():
        assert "features/F0013-insurance-core-gl-ontology" not in value, name
    for path in (
        ROOT / build.TARGET / "README.md",
        ROOT / build.GL_TARGET.parent / "README.md",
    ):
        assert "features/F0013-insurance-core-gl-ontology" not in path.read_text()
