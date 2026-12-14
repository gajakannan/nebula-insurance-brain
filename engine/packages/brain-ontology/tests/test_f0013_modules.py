"""F0013 module/release proofs; all cases are synthetic development fixtures.

These checks exercise authored vocabulary through the production compiler and
offline contract bundle. They are outside the frozen evaluation holdout.
"""

from __future__ import annotations

import copy
import re
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml
from brain_contracts.schema_runtime import ContractError, ContractRef, validate_contract
from brain_domain.ontology import sha256_jcs
from brain_ontology.compiler import check_release, compile_release, normalize_module
from brain_ontology.errors import CompileFailed
from brain_ontology.semantics import closure

REPO = Path(__file__).resolve().parents[4]
REQUEST = REPO / "ontology/releases/insurance-gl/1/release.yaml"
FOUNDATION = REPO / "ontology/modules/foundation/module.yaml"
INSURANCE = REPO / "ontology/modules/insurance-core/module.yaml"
GL = REPO / "ontology/modules/general-liability/module.yaml"
ONT = "urn:nebula:ont:"

# Master blueprint section 23, with Account reused from the shipped foundation.
SECTION_23 = {
    "Account": "foundation.account",
    "Insured": "insurance.insured",
    "Broker": "insurance.broker",
    "Carrier": "insurance.carrier",
    "MGA": "insurance.mga",
    "Underwriter": "insurance.underwriter",
    "Submission": "insurance.submission",
    "Quote": "insurance.quote",
    "Binder": "insurance.binder",
    "Policy": "insurance.policy",
    "PolicyTerm": "insurance.policy-term",
    "Endorsement": "insurance.endorsement",
    "Renewal": "insurance.renewal",
    "Coverage": "insurance.coverage",
    "CoverageForm": "insurance.coverage-form",
    "CoverageTrigger": "insurance.coverage-trigger",
    "CoverageTerm": "insurance.coverage-term",
    "Limit": "insurance.limit",
    "LimitBasis": "insurance.limit-basis",
    "Deductible": "insurance.deductible",
    "Retention": "insurance.retention",
    "Exposure": "insurance.exposure",
    "Risk": "insurance.risk",
    "Location": "insurance.location",
    "Claim": "insurance.claim",
    "Loss": "insurance.loss",
    "Premium": "insurance.premium",
    "Rate": "insurance.rate",
    "UnderwritingDecision": "insurance.underwriting-decision",
}


@pytest.fixture(scope="module")
def release() -> Any:
    return compile_release(REQUEST, root=REPO)


def _module(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text())


def _terms(release: Any) -> dict[str, Any]:
    return {row["term"]["id"]: row["term"] for row in release.normalized["terms"]}


def _mutated_request(tmp_path: Path, module_path: Path, data: dict[str, Any]) -> Path:
    mutated = tmp_path / module_path.parent.name / "module.yaml"
    mutated.parent.mkdir(parents=True)
    mutated.write_text(yaml.safe_dump(data, sort_keys=False))
    modules = [mutated if p == module_path else p for p in (FOUNDATION, INSURANCE, GL)]
    request = tmp_path / "release.yaml"
    request.write_text(
        yaml.safe_dump(
            {
                "name": "insurance-gl",
                "sequence": 1,
                "modules": [str(p) for p in modules],
                "changes": [],
                "predecessor": str(REPO / "ontology/releases/foundation/1"),
            }
        )
    )
    return request


def _fresh_request(tmp_path: Path, role_id: str, parent: str) -> Path:
    """Only foundation has release history, so identity checks cannot mask refusal."""
    for module_id in ("foundation", "insurance-core", "general-liability"):
        relative = Path("ontology/modules") / module_id
        shutil.copytree(REPO / relative, tmp_path / relative)
        module = _module(tmp_path / relative / "module.yaml")
        for term in module["terms"]:
            for field in ("examples", "regression_cases"):
                for ref in term.get(field, []):
                    path = Path(ref.split("#", 1)[0])
                    if (REPO / path).is_file():
                        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(REPO / path, tmp_path / path)
    relative = Path("ontology/releases/foundation")
    shutil.copytree(REPO / relative, tmp_path / relative)
    core_path = tmp_path / "ontology/modules/insurance-core/module.yaml"
    core = _module(core_path)
    next(t for t in core["terms"] if t["id"] == role_id)["parents"] = [parent]
    core_path.write_text(yaml.safe_dump(core, sort_keys=False))
    core_digest = sha256_jcs(normalize_module(core))
    gl_path = tmp_path / "ontology/modules/general-liability/module.yaml"
    gl = _module(gl_path)
    gl["module"]["dependencies"] = [
        "insurance-core@1#sha256:" + core_digest if dep.startswith("insurance-core@") else dep
        for dep in gl["module"]["dependencies"]
    ]
    gl_path.write_text(yaml.safe_dump(gl, sort_keys=False))
    request = tmp_path / "ontology/releases/insurance-gl/1/release.yaml"
    request.parent.mkdir(parents=True)
    shutil.copyfile(REQUEST, request)
    return request


@pytest.mark.parametrize("role", ["insured", "broker", "carrier", "mga", "underwriter"])
@pytest.mark.parametrize("parent", ["foundation.party", "foundation.organization"])
def test_s0001_replacing_role_parent_is_refused_without_gl_history(
    tmp_path: Path, role: str, parent: str
) -> None:
    request = _fresh_request(tmp_path, "insurance." + role, parent)
    with pytest.raises(CompileFailed) as failed:
        compile_release(request, root=tmp_path)
    assert {i.code for i in failed.value.issues} == {"AUTHORING_CONSTRAINT_VIOLATED"}
    assert any("insurance." + role in i.message for i in failed.value.issues)
    assert not (request.parent / "manifest.json").exists()


def test_s0002_required_links_declare_minima_without_new_commit_enforcement(release: Any) -> None:
    terms = _terms(release)
    inverse = terms["insurance.policy.term"]
    assert inverse["inverse_of"] == "insurance.policy-term.policy"
    assert inverse["cardinality"] == "RELATIONSHIP"
    assert "predicate_key" not in inverse
    constraints = {
        c["id"]: c for m in release.normalized["modules"] for c in m["normalized"]["constraints"]
    }
    for name, prop in (
        ("policy-has-term", "insurance.policy.term"),
        ("term-has-policy", "insurance.policy-term.policy"),
        ("program-has-account", "insurance.program.account"),
        ("form-has-identifier", "insurance.coverage-form.form-identifier"),
        ("form-has-edition", "insurance.coverage-form.edition"),
    ):
        constraint = constraints["insurance.constraint." + name]
        assert constraint["construct"] == "minCardinality"
        assert constraint["property"] == prop
        assert constraint["value"] == 1
        assert constraint["stage"] == "example-validation"
    assert constraints["insurance.constraint.policy-has-term"]["data_basis"] == {
        "inferred": "nebula-tbox-subset/v1"
    }


def test_s0001_section23_inventory_and_references(release: Any) -> None:
    text = (REPO / "planning-mds/architecture/master-blueprint.md").read_text()
    section = text.split("# 23. Insurance Core", 1)[1].split("---", 1)[0]
    names = section.split("```text", 1)[1].split("```", 1)[0].split()
    assert set(names) == set(SECTION_23)
    terms = _terms(release)
    insurance = _module(INSURANCE)
    assert "foundation.account" not in {t["id"] for t in insurance["terms"]}
    for term_id in SECTION_23.values():
        term = terms[term_id]
        assert term["kind"] == "class"
        assert term["labels"]["en-US"].strip()
        assert term["definition"].strip()
        assert term["parents"]
        for field in ("examples", "regression_cases"):
            assert term[field]
            assert all((REPO / path.split("#", 1)[0]).is_file() for path in term[field])


def test_s0001_roles_never_become_party_types(release: Any) -> None:
    terms = _terms(release)
    entailed = {(x.subject, x.relation, x.object) for x in closure(terms.values())}
    for role in ("insured", "broker", "carrier", "mga", "underwriter"):
        iri = ONT + "insurance." + role
        assert (iri, "subClassOf", ONT + "foundation.role") in entailed
        assert (iri, "subClassOf", ONT + "foundation.party") not in entailed
        for party in ("foundation.party", "foundation.person", "foundation.organization"):
            assert (ONT + party, "subClassOf", iri) not in entailed
        assert "role" in terms["insurance." + role]["definition"].lower()
    assert terms["insurance.location"]["parents"] == ["foundation.place"]
    roles = {t["id"] for t in terms.values() if t.get("code_of") == "foundation.role-kind"}
    assert {
        "insurance.role-kind.issuing-carrier",
        "insurance.role-kind.managing-general-agent",
    } <= roles


def test_s0001_future_classes_have_no_runtime_surfaces(release: Any) -> None:
    terms = _terms(release)
    future = {
        "insurance." + name
        for name in (
            "quote",
            "binder",
            "renewal",
            "claim",
            "loss",
            "premium",
            "rate",
            "exposure",
            "risk",
            "underwriting-decision",
        )
    }
    for term_id in future:
        assert "no predicate, constraint or projection" in terms[term_id]["definition"]
    for path in (INSURANCE, GL):
        module = _module(path)
        assert not any(
            t.get("domain") in future or t.get("range") in future for t in module["terms"]
        )
        assert not any(c["subject"] in future for c in module["constraints"])


def test_s0002_relations_identifiers_and_product_composition(release: Any) -> None:
    terms = _terms(release)
    expected = {
        "insurance.policy-term.policy": ("insurance.policy-term", "insurance.policy", "SINGLE"),
        "insurance.policy.account": ("insurance.policy", "foundation.account", "SINGLE"),
        "insurance.policy.program": ("insurance.policy", "insurance.program", "SINGLE"),
        "insurance.program.account": ("insurance.program", "foundation.account", "SINGLE"),
        "insurance.coverage.policy-term": ("insurance.coverage", "insurance.policy-term", "SINGLE"),
        "insurance.submission.requested-term": (
            "insurance.submission",
            "insurance.policy-term",
            "RELATIONSHIP",
        ),
        "insurance.endorsement.amends": (
            "insurance.endorsement",
            "insurance.policy-term",
            "SINGLE",
        ),
    }
    for term_id, shape in expected.items():
        term = terms[term_id]
        assert (term["domain"], term["range"], term["cardinality"]) == shape
    for term_id in (
        "insurance.policy-term.policy-number",
        "insurance.coverage-form.form-identifier",
    ):
        assert terms[term_id]["value_type"] == "identifier"
    operations = {
        t["id"].rsplit(".", 1)[-1]
        for t in terms.values()
        if t.get("code_of") == "insurance.endorsement-operation"
    }
    assert operations == {"add", "replace", "delete", "amend"}
    assert terms["insurance.policy-term.product"]["value_type"] == "code"
    assert terms["insurance.product"]["parents"] == ["foundation.thing"]
    assert "implies no coverage" in terms["insurance.policy-term.product"]["definition"]


def test_s0003_all_ten_bases_both_triggers_and_forms(release: Any) -> None:
    terms = _terms(release)
    expected = {
        "each-occurrence",
        "general-aggregate",
        "products-completed-operations-aggregate",
        "personal-advertising-injury",
        "damage-to-premises-rented",
        "medical-expense",
        "per-person",
        "per-accident",
        "per-claim",
        "aggregate",
    }
    bases = {t["id"] for t in terms.values() if t.get("code_of") == "insurance.limit-basis"}
    assert bases == {"insurance.limit-basis." + value for value in expected}
    assert all(re.fullmatch(r"[A-Za-z][A-Za-z0-9._:-]{0,63}", value) for value in bases)
    assert {
        t["id"] for t in terms.values() if t.get("code_of") == "insurance.coverage-trigger"
    } == {
        "insurance.coverage-trigger.occurrence",
        "insurance.coverage-trigger.claims-made",
    }
    assert terms["insurance.gl.coverage"]["parents"] == ["insurance.coverage"]
    assert terms["insurance.coverage-form.edition"]["value_type"] == "text"
    assert terms["insurance.coverage-form.coverage"]["inverse_of"] == "insurance.coverage.form"
    assert "predicate_key" not in terms["insurance.coverage-form.coverage"]
    assert "inverse_of" not in terms["insurance.gl.coverage.limit"]
    assert "auto" in terms["insurance.limit-basis.per-person"]["definition"]


def test_s0004_manifest_declares_basis_and_optional_location(release: Any) -> None:
    predicates = {p["predicate_key"]: p for p in release.manifest["predicates"]}
    assert len(predicates) == 40
    for name in ("limit", "deductible", "retention"):
        predicate = predicates[f"gl:{name}@v1"]
        assert predicate["cardinality"] == "SINGLE"
        assert predicate["value_type"] == "money"
        assert predicate["temporal_kind"] == "STATE"
        assert predicate["basis_required"] is True
        assert predicate["qualifiers"] == [
            {
                "name": "basis",
                "value_type": "code",
                "required": True,
                "code_of": "insurance.limit-basis",
            },
            {
                "name": "location",
                "value_type": "entity_ref",
                "required": False,
                "range": "insurance.location",
            },
        ]
    assert all(not p["qualifiers"] for key, p in predicates.items() if key.startswith("fnd:"))


def test_s0005_constraints_preserve_named_consumer_boundaries(release: Any) -> None:
    constraints = {
        c["id"]: c for m in release.normalized["modules"] for c in m["normalized"]["constraints"]
    }
    complete = constraints["insurance.gl.constraint.complete-limit"]
    assert complete["stage"] == "assessment-preconditions"
    assert "F0065" in complete["consumer"]
    assert "UNKNOWN" in complete["on_nonconformance"]
    assert complete["data_basis"] == "asserted"
    forms = constraints["insurance.gl.constraint.expected-forms"]
    assert forms["stage"] == "consumer-defined"
    assert "F0014" in forms["consumer"]
    for text in ("CG 00 01", "CG 00 02", "schedule", "undetermined, not missing"):
        assert text in forms["expression"]
    assert not any(
        c["stage"] == "canonical-admission" and c.get("property") == "insurance.gl.coverage.limit"
        for c in constraints.values()
    )
    assert (
        constraints["insurance.gl.constraint.retro-date-claims-made-only"]["stage"]
        == "example-validation"
    )


def test_s0006_reproducible_composed_and_unchanged_foundation(release: Any) -> None:
    assert compile_release(REQUEST, root=REPO).files() == release.files()
    assert check_release(release, REQUEST.parent, file=str(REQUEST)) == []
    foundation_request = REPO / "ontology/releases/foundation/1/release.yaml"
    foundation = compile_release(foundation_request, root=REPO)
    assert check_release(foundation, foundation_request.parent, file=str(foundation_request)) == []
    assert release.manifest["modules"][0] == foundation.manifest["modules"][0]
    assert {m["id"] for m in release.manifest["modules"]} == {
        "foundation",
        "insurance-core",
        "general-liability",
    }


def test_s0006_projection_covers_properties_and_money_context(release: Any) -> None:
    terms = _terms(release)
    properties = {
        term["iri"]
        for term in terms.values()
        if term["kind"] in {"object_property", "datatype_property"}
    }
    mapping = {row["term_iri"]: row for row in release.projection["properties"]}
    assert set(mapping) == properties
    for term_id, label in (
        ("insurance.gl.coverage.limit", "HAS_LIMIT"),
        ("insurance.coverage.form", "HAS_FORM"),
        ("insurance.coverage.trigger", "HAS_TRIGGER"),
    ):
        assert mapping[ONT + term_id]["label"] == label
    for term_id in (
        "insurance.gl.coverage.limit",
        "insurance.gl.coverage.deductible",
        "insurance.gl.coverage.retention",
    ):
        entry = mapping[ONT + term_id]
        assert entry["required_context"] == ["basis", "currency"]
        assert entry["optional_context"] == ["location"]
        assert entry["value_vertex"] == {"source": "fact_slot", "value_type": "money"}
    assert mapping[ONT + "insurance.coverage-form.coverage"]["disposition"] == "omitted"


def test_s0007_temporal_conventions_and_system_names(release: Any) -> None:
    terms = _terms(release)
    assert all(
        t["temporal_kind"] in {"STATE", "EVENT", "ETERNAL"}
        for t in terms.values()
        if t["kind"] in {"object_property", "datatype_property"}
    )
    assert (
        terms["insurance.policy-period-convention.standard-time-at-insured-address"]["code_of"]
        == "insurance.policy-period-convention"
    )
    assert (
        "12:01"
        in terms["insurance.policy-period-convention.standard-time-at-insured-address"][
            "definition"
        ]
    )
    assert {
        t["id"].rsplit(".", 1)[-1]
        for t in terms.values()
        if t.get("code_of") == "insurance.name-kind"
    } == {
        "legal",
        "trade",
        "former",
        "abbreviation",
        "informal",
    }
    assert "predicate_key" not in terms["insurance.name"]
    assert "never decides identity" in terms["insurance.name"]["definition"]


@pytest.mark.parametrize(
    "mutation, expected",
    [
        ("dependency", "DEPENDENCY_UNRESOLVED"),
        ("party-role", "AUTHORING_CONSTRAINT_VIOLATED"),
        ("missing-time", "TEMPORAL_KIND_INVALID"),
        ("duplicate-label", "LABEL_PREFERRED_DUPLICATE"),
        ("duplicate-definition", "IDENTITY_REUSE_REJECTED"),
    ],
)
def test_s0001_negative_compiles_are_stable(tmp_path: Path, mutation: str, expected: str) -> None:
    data = _module(INSURANCE)
    if mutation == "dependency":
        data["module"]["dependencies"] = ["foundation@latest"]
    elif mutation == "party-role":
        next(t for t in data["terms"] if t["id"] == "insurance.carrier")["parents"].append(
            "foundation.party"
        )
    elif mutation == "missing-time":
        del next(t for t in data["terms"] if t["id"] == "insurance.policy.account")["temporal_kind"]
    else:
        duplicate = copy.deepcopy(
            next(t for t in _module(FOUNDATION)["terms"] if t["id"] == "foundation.account")
        )
        duplicate["id"] = "insurance.shadow-account"
        if mutation == "duplicate-label":
            duplicate["definition"] = (
                "Synthetic wrong duplicate account concept for the F0013 refusal test."
            )
        else:
            duplicate["labels"] = {"en-US": "Shadow account for definition refusal"}
        data["terms"].append(duplicate)
    request = _mutated_request(tmp_path, INSURANCE, data)
    with pytest.raises(CompileFailed) as first:
        compile_release(request, root=REPO)
    with pytest.raises(CompileFailed) as again:
        compile_release(request, root=REPO)
    assert first.value.issues == again.value.issues
    assert expected in {i.code for i in first.value.issues}
    if mutation in {"duplicate-label", "duplicate-definition"}:
        messages = " ".join(i.message for i in first.value.issues)
        assert "foundation.account" in messages and "insurance.shadow-account" in messages


def _foundation_dependency() -> str:
    return next(
        d for d in _module(INSURANCE)["module"]["dependencies"] if d.startswith("foundation@")
    )


@pytest.mark.parametrize(
    "dependency",
    [
        pytest.param("foundation@latest", id="latest"),
        pytest.param("foundation@>=1#sha256:{digest}", id="range"),
        pytest.param("foundation@1", id="missing-digest"),
    ],
)
def test_s0001_ac1_inexact_foundation_dependency_is_unresolved(
    tmp_path: Path, dependency: str
) -> None:
    # FR-QE-02 (run 2026-12-13-bc44f6c0): every AC1 variant on the real F0013 module.
    digest = _foundation_dependency().split("#sha256:", 1)[1]
    data = _module(INSURANCE)
    data["module"]["dependencies"] = [
        dependency.format(digest=digest) if d.startswith("foundation@") else d
        for d in data["module"]["dependencies"]
    ]
    request = _mutated_request(tmp_path, INSURANCE, data)
    with pytest.raises(CompileFailed) as exc:
        compile_release(request, root=REPO)
    assert "DEPENDENCY_UNRESOLVED" in {i.code for i in exc.value.issues}


def test_s0006_ac2_foundation_byte_change_without_new_version_is_unresolved(
    tmp_path: Path,
) -> None:
    # FR-QE-02 (run 2026-12-13-bc44f6c0): one changed foundation byte, still version 1,
    # no longer matches the digest insurance-core and general-liability pinned.
    release_dir = REPO / "ontology/releases/foundation/1"
    before = {p.name: p.read_bytes() for p in sorted(release_dir.iterdir())}
    data = _module(FOUNDATION)
    assert data["module"]["version"] == 1
    term = next(t for t in data["terms"] if t["id"] == "foundation.account")
    term["definition"] = term["definition"] + " "  # one trailing byte; same version
    request = _mutated_request(tmp_path, FOUNDATION, data)
    with pytest.raises(CompileFailed) as exc:
        compile_release(request, root=REPO)
    unresolved = [i for i in exc.value.issues if i.code == "DEPENDENCY_UNRESOLVED"]
    assert unresolved and any("foundation@1" in i.message for i in unresolved)
    assert {p.name: p.read_bytes() for p in sorted(release_dir.iterdir())} == before


@pytest.mark.parametrize(
    "field, expected",
    [("labels", "LABEL_PREFERRED_DUPLICATE"), ("definition", "IDENTITY_REUSE_REJECTED")],
)
def test_foundation_reuse_guard_covers_any_composed_module(
    tmp_path: Path, field: str, expected: str
) -> None:
    # FR-ARCH-01 / FR-CR-04 (ADR-0084 amendment): a future line-of-business module
    # composed on foundation is refused like insurance-core, without an engine change.
    account = next(t for t in _module(FOUNDATION)["terms"] if t["id"] == "foundation.account")
    gl_term = _module(GL)["terms"][0]
    shadow = {
        "id": "property.shadow-account",
        "kind": "class",
        "labels": {"en-US": "Synthetic property shadow account"},
        "definition": "Synthetic property-module concept for the foundation reuse refusal test.",
        "parents": ["foundation.account"],
        "examples": gl_term["examples"],
        "regression_cases": gl_term["regression_cases"],
    }
    shadow[field] = copy.deepcopy(account[field])
    module = {
        "authoring_schema": "ontology-module-authoring/v1",
        "module": {
            "id": "commercial-property",
            "version": 1,
            "predicate_namespace": "prop",
            "dependencies": [_foundation_dependency()],
        },
        "terms": [shadow],
        "constraints": [],
        "projection": [],
    }
    path = tmp_path / "commercial-property" / "module.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(module, sort_keys=False))
    request = tmp_path / "release.yaml"
    request.write_text(
        yaml.safe_dump(
            {
                "name": "insurance-gl",
                "sequence": 1,
                "modules": [str(p) for p in (FOUNDATION, INSURANCE, GL, path)],
                "changes": [],
                "predecessor": str(REPO / "ontology/releases/foundation/1"),
            }
        )
    )
    with pytest.raises(CompileFailed) as exc:
        compile_release(request, root=REPO)
    hits = [i for i in exc.value.issues if i.code == expected]
    assert hits and "foundation.account" in hits[0].message
    assert "property.shadow-account" in hits[0].message


@pytest.mark.parametrize(
    "bad",
    [
        {"name": "basis", "value_type": "code", "required": True},
        {
            "name": "basis",
            "value_type": "code",
            "required": True,
            "code_of": "insurance.limit-basis",
            "range": "insurance.location",
        },
        {"name": "location", "value_type": "entity_ref", "required": False},
        {
            "name": "basis",
            "value_type": "code",
            "required": True,
            "code_of": "insurance.limit-basis",
            "invented": True,
        },
    ],
)
def test_s0004_closed_qualifier_shape_uses_installed_source(bad: dict[str, Any]) -> None:
    module = _module(GL)
    money = next(t for t in module["terms"] if t["id"] == "insurance.gl.coverage.limit")
    money["qualifiers"] = [bad]
    with pytest.raises(ContractError):
        validate_contract(
            ContractRef("ontology-module-authoring-v1", "1"), module, profile="portable-json/v1"
        )


def test_s0004_qualifiers_only_on_predicate_terms() -> None:
    module = _module(GL)
    module["terms"][0]["qualifiers"] = [
        {
            "name": "basis",
            "value_type": "code",
            "required": True,
            "code_of": "insurance.limit-basis",
        }
    ]
    with pytest.raises(ContractError):
        validate_contract(
            ContractRef("ontology-module-authoring-v1", "1"), module, profile="portable-json/v1"
        )
