"""F0013 qualifier declarations: deterministic compile shape and authoring refusal."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from brain_ontology.authoring import validate_module
from brain_ontology.compiler import normalize_term, predicate_entry


def declared_module(kit: Any) -> dict[str, Any]:
    module = kit.module()
    module["terms"][2]["qualifiers"] = [
        {"name": "basis", "value_type": "code", "required": True, "code_of": "demo.party"},
        {"name": "location", "value_type": "entity_ref", "required": False, "range": "demo.party"},
    ]
    return module


def test_valid_qualifiers_survive_compile_without_changing_absent_term_shape(ws: Any, kit: Any):
    module = declared_module(kit)
    path = ws.write("ontology/modules/demo/module.yaml", module)
    assert validate_module(path, repo_root=ws.root).ok
    term = normalize_term(module["terms"][2], "dmo")
    assert predicate_entry(term)["qualifiers"] == module["terms"][2]["qualifiers"]
    plain = kit.module()["terms"][2]
    assert "qualifiers" not in normalize_term(plain, "dmo")
    assert predicate_entry(normalize_term(plain, "dmo"))["qualifiers"] == []


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ("duplicate", "SCHEMA_INVALID"),
        ("unknown_code_class", "REFERENCE_UNRESOLVED"),
        ("nonclass_code", "REFERENCE_UNRESOLVED"),
        ("unknown_entity_range", "REFERENCE_UNRESOLVED"),
        ("nonpredicate", "UNSUPPORTED_CONSTRUCT"),
        ("closed_item", "SCHEMA_INVALID"),
    ],
)
def test_invalid_qualifier_declarations_collect_stable_errors(ws: Any, kit: Any, change, code):
    module = declared_module(kit)
    term = module["terms"][2]
    if change == "duplicate":
        term["qualifiers"].append(deepcopy(term["qualifiers"][0]))
    elif change == "unknown_code_class":
        term["qualifiers"][0]["code_of"] = "demo.missing"
    elif change == "nonclass_code":
        term["qualifiers"][0]["code_of"] = term["id"]
    elif change == "unknown_entity_range":
        term["qualifiers"][1]["range"] = "demo.missing"
    elif change == "nonpredicate":
        del term["predicate"]
    else:
        term["qualifiers"][0]["extra"] = True
    path = ws.write("ontology/modules/demo/module.yaml", module)
    first = validate_module(path, repo_root=ws.root)
    second = validate_module(path, repo_root=ws.root)
    assert not first.ok
    assert code in {i.code for i in first.issues}
    assert first.issues == second.issues


def test_qualifier_order_is_not_source_order(kit: Any):
    module = declared_module(kit)
    term = module["terms"][2]
    shuffled = deepcopy(term)
    shuffled["qualifiers"].reverse()
    assert normalize_term(term, "dmo") == normalize_term(shuffled, "dmo")
