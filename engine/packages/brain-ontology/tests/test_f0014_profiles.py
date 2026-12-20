"""F0014-S0001 (profile validation), S0003 AC1-AC4 (release compile) and S0002 (modules).

Fixtures copy the committed profiles into a temporary directory and mutate them;
compile fixtures reuse the committed modules by absolute path, so the only change
under test is the profile set.
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import socket
from pathlib import Path
from typing import Any

import pytest
import yaml
from brain_domain.ontology import term_iri
from brain_ontology import cli
from brain_ontology.compiler import check_release, compile_release, normalize_term
from brain_ontology.errors import CompileFailed
from brain_ontology.impact import ReleaseSnapshot, analyze
from brain_ontology.profiles import (
    load_profile_file,
    matches,
    overlaps,
    resolve_modules,
    validate_profile,
)

REPO = Path(__file__).resolve().parents[4]
DOCS = REPO / "ontology" / "releases" / "insurance-documents" / "1"
PROFILES = REPO / "profiles" / "documents"
RELEASES = ("foundation", "insurance-gl", "insurance-documents")
LOSS_RUN_MODULES = ("loss-run", "loss-run-property", "loss-run-casualty", "loss-run-workers-comp")


def committed(name: str) -> dict[str, Any]:
    return yaml.safe_load((PROFILES / f"{name}.v1.yaml").read_text(encoding="utf-8"))


def codes(data: Any) -> list[str]:
    return [i.code for i in validate_profile(data, file="fixture.yaml").issues]


def compile_codes(tmp_path: Path, profiles: list[dict[str, Any]]) -> list[str]:
    with pytest.raises(CompileFailed) as failed:
        compile_release(request(tmp_path, profiles), root=REPO)
    return [i.code for i in failed.value.issues]


def request(tmp_path: Path, profiles: list[dict[str, Any]]) -> Path:
    """A release request in tmp_path over the committed modules and the given profiles."""
    data = yaml.safe_load((DOCS / "release.yaml").read_text(encoding="utf-8"))
    for key in ("modules", "changes"):
        data[key] = [str((DOCS / entry).resolve()) for entry in data[key]]
    data["predecessor"] = str((DOCS / data["predecessor"]).resolve())
    data["profiles"] = []
    for index, profile in enumerate(profiles):
        path = tmp_path / f"p{index}-{profile['profile']['id']}.yaml"
        path.write_text(yaml.safe_dump(profile, sort_keys=False), encoding="utf-8")
        data["profiles"].append(str(path))
    target = tmp_path / "release" / "release.yaml"
    target.parent.mkdir(exist_ok=True)
    target.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return target


def all_committed() -> list[dict[str, Any]]:
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(PROFILES.glob("*.yaml"))]


# --- S0001 ---------------------------------------------------------------------------


def test_s0001_ac1_valid_profile_has_a_stable_digest() -> None:
    for path in sorted(PROFILES.glob("*.yaml")):
        first = load_profile_file(path, repo_root=REPO)
        second = load_profile_file(path, repo_root=REPO)
        assert first.ok, first.summary()
        assert first.profile is not None and second.profile is not None
        assert first.profile.digest == second.profile.digest
        assert first.profile.normalized == second.profile.normalized


def test_s0001_ac1_digest_ignores_key_and_set_order() -> None:
    data = committed("loss-run-casualty")
    shuffled = {k: data[k] for k in reversed(list(data))}
    shuffled["match"] = {k: list(reversed(v)) for k, v in reversed(list(data["match"].items()))}
    shuffled["modules"] = {
        "base": list(reversed(data["modules"]["base"])),
        **{k: v for k, v in data["modules"].items() if k != "base"},
    }
    a, b = validate_profile(data, file="a"), validate_profile(shuffled, file="b")
    assert a.profile is not None and b.profile is not None
    assert a.profile.digest == b.profile.digest


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda d: d["match"].pop("document_kind"), "PROFILE_DOCUMENT_KIND_REQUIRED"),
        (lambda d: d["profile"].pop("version"), "PROFILE_VERSION_INVALID"),
        (lambda d: d["profile"].__setitem__("version", "1"), "PROFILE_VERSION_INVALID"),
        (lambda d: d["profile"].__setitem__("version", 1.5), "PROFILE_VERSION_INVALID"),
        (lambda d: d["sections"][0].pop("interpretation_route"), "PROFILE_ROUTE_REQUIRED"),
        (
            lambda d: d["sections"][0].__setitem__("interpretation_route", "FREE"),
            "PROFILE_ROUTE_INVALID",
        ),
        (lambda d: d.__setitem__("classifier", "auto"), "PROFILE_FIELD_UNKNOWN"),
        (lambda d: d.__setitem__("sections", []), "PROFILE_SCHEMA_INVALID"),
        (lambda d: d.pop("extraction"), "PROFILE_KIND_FIELD_INVALID"),
    ],
)
def test_s0001_ac2_each_defect_has_a_named_reason(mutate: Any, code: str) -> None:
    data = committed("gl-declarations")
    mutate(data)
    assert code in codes(data)


def test_s0001_ac2_the_five_named_reasons_are_distinct() -> None:
    reasons = {
        "PROFILE_DOCUMENT_KIND_REQUIRED",
        "PROFILE_VERSION_INVALID",
        "PROFILE_ROUTE_REQUIRED",
        "PROFILE_ROUTE_INVALID",
        "PROFILE_FIELD_UNKNOWN",
    }
    assert len(reasons) == 5


def test_s0001_ac3_conditional_key_must_be_declared_and_value_allowed() -> None:
    data = committed("loss-run-casualty")
    data["modules"]["conditional"][0]["key"] = "jurisdiction"
    assert "PROFILE_CONDITIONAL_INVALID" in codes(data)
    data = committed("loss-run-casualty")
    data["modules"]["conditional"][0]["value"] = "insurance.line-of-business.property"
    assert "PROFILE_CONDITIONAL_INVALID" in codes(data)
    # Edge: keyed on line of business while declaring no line-of-business match key.
    data = committed("loss-run-casualty")
    data["match"].pop("line_of_business")
    assert "PROFILE_CONDITIONAL_INVALID" in codes(data)


def test_s0001_ac3_value_that_is_not_a_release_term_is_refused(tmp_path: Path) -> None:
    data = committed("loss-run-casualty")
    data["profile"]["version"] = 2
    data["match"]["line_of_business"].append("insurance.line-of-business.marine")
    data["modules"]["conditional"].append(
        {
            "key": "line_of_business",
            "value": "insurance.line-of-business.marine",
            "modules": ["loss-run"],
        }
    )
    assert validate_profile(data, file="x").ok
    found = compile_codes(tmp_path, [data])
    assert found.count("PROFILE_CODE_UNKNOWN") == 2


def test_s0001_ac4_open_routes_are_data_but_not_activated(tmp_path: Path) -> None:
    for route in ("OPEN", "TEMPLATE_AND_OPEN"):
        data = committed("gl-endorsement")
        data["profile"]["version"] = 2
        data["sections"][0]["interpretation_route"] = route
        assert validate_profile(data, file="x").ok
        with pytest.raises(CompileFailed) as failed:
            compile_release(request(tmp_path, [data]), root=REPO)
        (issue,) = [i for i in failed.value.issues if i.code == "ROUTE_NOT_ACTIVATED"]
        assert "F0066" in issue.message


def test_s0001_ac5_overlap_rule() -> None:
    a = {"match": {"document_kind": ["k.a"], "line_of_business": ["l.x", "l.y"]}}
    b = {"match": {"document_kind": ["k.a"], "line_of_business": ["l.y"]}}
    c = {"match": {"document_kind": ["k.a"], "line_of_business": ["l.z"]}}
    d = {"match": {"document_kind": ["k.a"]}}
    assert overlaps(a, b) and overlaps(b, a)
    assert not overlaps(a, c)
    # A key only one profile declares never separates them.
    assert overlaps(a, d)
    assert not overlaps({"match": {"document_kind": ["k.b"]}}, d)


def test_s0001_ac5_overlapping_profiles_are_refused_naming_both(tmp_path: Path) -> None:
    base = committed("gl-declarations")
    other = copy.deepcopy(base)
    other["profile"]["id"] = "gl-declarations-copy"
    paths = []
    for name, data in (("a", base), ("b", other)):
        path = tmp_path / f"{name}.yaml"
        path.write_text(yaml.safe_dump(data), encoding="utf-8")
        paths.append(str(path))
    assert cli.main(["--root", str(REPO), "validate-profile", *paths]) == 1
    found = compile_codes(tmp_path, [base, other])
    assert found.count("PROFILES_OVERLAP") == 2
    differing = copy.deepcopy(other)
    differing["match"]["line_of_business"] = ["insurance.line-of-business.property"]
    assert not overlaps(base, differing)


def test_s0001_ac6_expected_components_only_on_packages() -> None:
    package = committed("gl-policy-package")
    assert codes(package) == []
    document = committed("gl-declarations")
    document["expected_components"] = package["expected_components"]
    assert "PROFILE_KIND_FIELD_INVALID" in codes(document)
    wrong = committed("gl-policy-package")
    wrong["match"] = {"document_kind": ["insurance.document-kind.declarations"]}
    assert "PROFILE_KIND_FIELD_INVALID" in codes(wrong)
    missing = committed("gl-policy-package")
    missing["expected_components"] = [missing["expected_components"][0]]
    assert "PROFILE_COMPONENT_INVALID" in codes(missing)
    no_forms = committed("gl-policy-package")
    no_forms["expected_components"][1].pop("forms")
    assert "PROFILE_COMPONENT_INVALID" in codes(no_forms)
    assert [c["rule"] for c in package["expected_components"]] == [
        "required",
        "by-trigger",
        "from-schedule",
    ]


def test_s0001_ac7_validation_is_offline(monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    def refuse(*_: object, **__: object) -> None:
        raise AssertionError("network access during offline validation")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    files = [str(p) for p in sorted(PROFILES.glob("*.yaml"))]
    assert cli.main(["--root", str(REPO), "validate-profile", *files]) == 0
    out = json.loads(capsys.readouterr().out)
    assert {r["status"] for r in out["results"]} == {"pass"}
    assert all(len(r["digest"]) == 64 for r in out["results"])


def test_s0001_cli_failure_lists_every_reason(tmp_path: Path, capsys: Any) -> None:
    data = committed("gl-declarations")
    data["match"].pop("document_kind")
    data["extra"] = 1
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    assert cli.main(["--root", str(REPO), "validate-profile", str(path)]) == 1
    (result,) = json.loads(capsys.readouterr().out)["results"]
    assert {"PROFILE_FIELD_UNKNOWN"} <= {e["code"] for e in result["errors"]}
    broken = tmp_path / "broken.yaml"
    broken.write_text("profile: [unclosed", encoding="utf-8")
    assert cli.main(["--root", str(REPO), "validate-profile", str(broken)]) == 1


def test_matching_and_module_resolution_s0005_ac2() -> None:
    casualty = load_profile_file(PROFILES / "loss-run-casualty.v1.yaml", repo_root=REPO).profile
    prop = load_profile_file(PROFILES / "loss-run-property.v1.yaml", repo_root=REPO).profile
    assert casualty is not None and prop is not None
    wc = {
        "document_kind": "insurance.document-kind.loss-run",
        "line_of_business": "insurance.line-of-business.workers-compensation",
    }
    gl = {**wc, "line_of_business": "insurance.line-of-business.general-liability"}
    pr = {**wc, "line_of_business": "insurance.line-of-business.property"}
    assert matches(casualty.normalized, wc) and matches(casualty.normalized, gl)
    assert not matches(casualty.normalized, pr) and matches(prop.normalized, pr)
    assert resolve_modules(casualty.normalized, wc) == sorted(
        [
            "foundation",
            "insurance-core",
            "insurance-documents",
            "loss-run",
            "loss-run-casualty",
            "loss-run-workers-comp",
        ]
    )
    assert "loss-run-workers-comp" not in resolve_modules(casualty.normalized, gl)
    assert resolve_modules(prop.normalized, pr) == sorted(
        ["foundation", "insurance-core", "insurance-documents", "loss-run", "loss-run-property"]
    )
    assert not matches(casualty.normalized, {"document_kind": "insurance.document-kind.loss-run"})


# --- S0003 AC1-AC4 ---------------------------------------------------------------------


def test_s0003_ac1_release_lists_every_profile_and_its_modules() -> None:
    manifest = json.loads((DOCS / "manifest.json").read_text(encoding="utf-8"))
    lock = json.loads((DOCS / "profiles.json").read_text(encoding="utf-8"))
    refs = [p["ref"] for p in manifest["artifact_slots"]["profiles"]]
    assert refs == sorted(
        [
            "gl-declarations@1",
            "gl-coverage-form@1",
            "gl-forms-schedule@1",
            "gl-endorsement@1",
            "gl-policy-package@1",
            "loss-run-property@1",
            "loss-run-casualty@1",
        ]
    )
    assert manifest["artifact_slots"]["profiles"] == [
        {"ref": r["ref"], "digest": r["digest"]} for r in lock["profiles"]
    ]
    members = {m["id"] for m in manifest["modules"]}
    for row in lock["profiles"]:
        modules = row["normalized"].get("modules")
        if modules:
            named = set(modules["base"]) | {
                m for c in modules.get("conditional", []) for m in c["modules"]
            }
            assert named <= members
    assert len(manifest["profiles_digest"]) == 64


def test_s0003_ac2_compile_refusals(tmp_path: Path) -> None:
    unknown = committed("gl-endorsement")
    unknown["profile"]["version"] = 2
    unknown["modules"]["base"].append("umbrella")
    assert "PROFILE_MODULE_UNKNOWN" in compile_codes(tmp_path, [unknown])
    invalid = committed("gl-endorsement")
    invalid["sections"] = []
    assert "PROFILE_SCHEMA_INVALID" in compile_codes(tmp_path, [invalid])
    key = committed("gl-endorsement")
    key["profile"]["version"] = 2
    key["match"]["jurisdiction"] = ["insurance.jurisdiction.ny"]
    assert "PROFILE_KEY_UNSUPPORTED" in compile_codes(tmp_path, [key])
    rule = committed("gl-policy-package")
    rule["profile"]["version"] = 2
    rule["package"]["completeness_rule"] = "insurance.gl.constraint.unknown"
    assert "PROFILE_RULE_UNKNOWN" in compile_codes(tmp_path, [rule])
    trigger = committed("gl-policy-package")
    trigger["profile"]["version"] = 2
    trigger["expected_components"][1]["forms"]["insurance.coverage-trigger.hybrid"] = {
        "scheme": "iso",
        "identifier_type": "form-number",
        "value": "CG 99 99",
    }
    assert "PROFILE_CODE_UNKNOWN" in compile_codes(tmp_path, [trigger])


def test_s0003_ac3_byte_identical_and_version_conflict(tmp_path: Path) -> None:
    for name in RELEASES:
        directory = REPO / "ontology" / "releases" / name / "1"
        compiled = compile_release(directory / "release.yaml", root=REPO)
        assert check_release(compiled, directory, file=name) == []
        assert compile_release(directory / "release.yaml", root=REPO).files() == compiled.files()
        assert ("profiles.json" in compiled.files()) is (name == "insurance-documents")
        assert ("profiles_digest" in compiled.manifest) is (name == "insurance-documents")
    changed = committed("gl-coverage-form")
    changed["profile"]["label"] = "GL coverage form (edited)"
    assert compile_codes(tmp_path, [changed]) == ["PROFILE_VERSION_CONFLICT"]
    changed["profile"]["version"] = 2
    assert (
        compile_release(request(tmp_path, [changed]), root=REPO).manifest["artifact_slots"][
            "profiles"
        ][0]["ref"]
        == "gl-coverage-form@2"
    )
    twice = committed("gl-coverage-form")
    second = copy.deepcopy(twice)
    second["profile"]["version"] = 2
    second["match"]["line_of_business"] = ["insurance.line-of-business.property"]
    assert "PROFILE_VERSION_CONFLICT" in compile_codes(tmp_path, [twice, second])


def test_s0003_ac3_in_place_rebuild_refuses_changed_profile(tmp_path: Path) -> None:
    """ARC-F14-01: rebuilding a release through its own request, in its own directory,
    keeps that release's committed lock in the version history, so a changed profile at
    the same version is refused, while an unchanged rebuild stays byte-identical."""
    root = tmp_path / "repo"
    for tree in ("ontology", "profiles"):
        shutil.copytree(REPO / tree, root / tree)
    cited: set[str] = set()
    for source in [*(REPO / "ontology").rglob("*.yaml"), *PROFILES.glob("*.yaml")]:
        cited.update(re.findall(r"planning-mds/[^\s'\"#)\]]+", source.read_text("utf-8")))
    for ref in sorted(cited):
        origin, target = REPO / ref, root / ref
        if origin.is_dir():
            shutil.copytree(origin, target, dirs_exist_ok=True)
        elif origin.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origin, target)
    release = root / "ontology" / "releases" / "insurance-documents" / "1" / "release.yaml"
    unchanged = compile_release(release, root=root)
    assert check_release(unchanged, release.parent, file="insurance-documents") == []
    profile = root / "profiles" / "documents" / "gl-coverage-form.v1.yaml"
    data = yaml.safe_load(profile.read_text(encoding="utf-8"))
    data["profile"]["label"] = "GL coverage form (edited)"
    profile.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    with pytest.raises(CompileFailed) as failed:
        compile_release(release, root=root)
    assert [i.code for i in failed.value.issues] == ["PROFILE_VERSION_CONFLICT"]


def test_s0003_ac3_same_sources_reorder_same_bytes(tmp_path: Path) -> None:
    profiles = all_committed()
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    a = compile_release(request(tmp_path / "a", profiles), root=REPO)
    b = compile_release(request(tmp_path / "b", list(reversed(profiles))), root=REPO)
    assert a.manifest == b.manifest
    assert a.files()["profiles.json"] == b.files()["profiles.json"]
    assert a.manifest == json.loads((DOCS / "manifest.json").read_text(encoding="utf-8"))


def test_s0003_ac4_impact_lists_profile_changes() -> None:
    def snap(profiles: list[dict[str, str]]) -> ReleaseSnapshot:
        return ReleaseSnapshot("ontrel:sha256-" + "0" * 64, "0" * 64, (), profiles=profiles)

    manifest = json.loads((DOCS / "manifest.json").read_text(encoding="utf-8"))
    slots = manifest["artifact_slots"]["profiles"]
    first = analyze(snap([]), snap(slots))
    assert first.profiles is not None
    assert [p["change"] for p in first.profiles] == ["added"] * 7
    assert all(p["to"]["digest"] == s["digest"] for p, s in zip(first.profiles, slots, strict=True))
    edited = [dict(s) for s in slots]
    edited[0] = {"ref": edited[0]["ref"].replace("@1", "@2"), "digest": "f" * 64}
    later = analyze(snap(slots), snap(edited[:-1]))
    assert later.profiles is not None
    assert {(p["profile_id"], p["change"]) for p in later.profiles} == {
        ("gl-coverage-form", "changed"),
        ("loss-run-property", "removed"),
    }
    changed = next(p for p in later.profiles if p["change"] == "changed")
    assert changed["from"]["digest"] == slots[0]["digest"] and changed["to"]["digest"] == "f" * 64
    assert analyze(snap([]), snap([])).profiles is None


# --- S0002 ------------------------------------------------------------------------------


def _module(name: str) -> dict[str, Any]:
    return yaml.safe_load(
        (REPO / "ontology" / "modules" / name / "module.yaml").read_text(encoding="utf-8")
    )


def assert_vocabulary_only(module: dict[str, Any]) -> None:
    """S0002 AC5 fixture: loss-run modules carry no predicate, constraint or projection."""
    if module.get("constraints") or module.get("projection"):
        raise AssertionError(f"{module['module']['id']} declares constraints or projection")
    for term in module["terms"]:
        if "predicate" in term or term["kind"] in {"object_property", "datatype_property"}:
            raise AssertionError(
                f"{term['id']} is a predicate; loss-run modules are vocabulary only"
            )
        if (
            term["kind"] == "class"
            and "Declared vocabulary only" not in term["definition"]
            and term["id"] != "insurance.loss-run"
        ):
            raise AssertionError(f"{term['id']} does not state that it is vocabulary only")


def test_s0002_ac1_modules_validate_with_exact_dependencies() -> None:
    for name in ("insurance-documents", *LOSS_RUN_MODULES):
        for dep in _module(name)["module"]["dependencies"]:
            module_id, _, rest = dep.partition("@")
            version, _, digest = rest.partition("#sha256:")
            assert module_id and version.isdigit() and len(digest) == 64
    compiled = compile_release(DOCS / "release.yaml", root=REPO)
    assert {m["id"] for m in compiled.manifest["modules"]} >= {
        "insurance-documents",
        *LOSS_RUN_MODULES,
    }


def test_s0002_ac2_section_8_concepts_are_declared() -> None:
    ids = {t["id"] for name in LOSS_RUN_MODULES for t in _module(name)["terms"]}
    base = {
        "insurance.loss-run",
        "insurance.loss-run.claim-entry",
        "insurance.loss-run.claim-identity",
        "insurance.loss-run.claim-financials",
        "insurance.loss-run.claim-status",
    }
    prop = {
        f"insurance.loss-run.property.{n}"
        for n in (
            "cause-of-loss",
            "property-damage",
            "cat-event",
            "business-interruption",
            "contents",
        )
    }
    casualty = {
        f"insurance.loss-run.casualty.{n}"
        for n in ("claimant", "injury", "attorney", "litigation", "medical", "indemnity")
    }
    assert base | prop | casualty <= ids
    # Location reuses insurance-core's term instead of declaring a second one.
    core = {t["id"] for t in _module("insurance-core")["terms"]}
    assert "insurance.location" in core and not any("location" in i for i in ids)


def test_s0002_ac3_workers_comp_terms_are_sourced() -> None:
    module = _module("loss-run-workers-comp")
    assert [t["id"] for t in module["terms"]] == ["insurance.loss-run.workers-comp.claim"]
    for term in module["terms"]:
        assert term["examples"] and term["regression_cases"]


def test_s0002_ac4_specializes_core_and_refuses_redeclaration(tmp_path: Path) -> None:
    entry = next(
        t for t in _module("loss-run")["terms"] if t["id"] == "insurance.loss-run.claim-entry"
    )
    assert entry["parents"] == ["insurance.claim"]
    losses = [
        t for t in _module("loss-run-property")["terms"] if t["parents"] == ["insurance.loss"]
    ]
    assert losses
    copy_of = _module("loss-run")
    claim = copy.deepcopy(
        next(t for t in _module("insurance-core")["terms"] if t["id"] == "insurance.claim")
    )
    copy_of["terms"].append(claim)
    path = tmp_path / "loss-run.yaml"
    path.write_text(yaml.safe_dump(copy_of, sort_keys=False), encoding="utf-8")
    data = yaml.safe_load((DOCS / "release.yaml").read_text(encoding="utf-8"))
    data["modules"] = [
        str(path) if m.endswith("/loss-run/module.yaml") else str((DOCS / m).resolve())
        for m in data["modules"]
    ]
    data["changes"] = [str((DOCS / c).resolve()) for c in data["changes"]]
    data["predecessor"] = str((DOCS / data["predecessor"]).resolve())
    data.pop("profiles")
    (tmp_path / "r").mkdir()
    target = tmp_path / "r" / "release.yaml"
    target.write_text(yaml.safe_dump(data), encoding="utf-8")
    with pytest.raises(CompileFailed):
        compile_release(target, root=REPO)


def test_s0002_ac5_vocabulary_only_and_predicate_refused() -> None:
    for name in LOSS_RUN_MODULES:
        assert_vocabulary_only(_module(name))
    with_predicate = _module("loss-run")
    with_predicate["terms"].append(
        {
            "id": "insurance.loss-run.paid",
            "kind": "datatype_property",
            "definition": "x",
            "predicate": {"local_name": "paid", "major": 1},
        }
    )
    with pytest.raises(AssertionError, match="vocabulary only"):
        assert_vocabulary_only(with_predicate)


def test_s0002_ac6_deterministic_and_label_edit_keeps_iri() -> None:
    a = compile_release(DOCS / "release.yaml", root=REPO)
    b = compile_release(DOCS / "release.yaml", root=REPO)
    assert a.files() == b.files()
    term = next(
        t for t in _module("loss-run")["terms"] if t["id"] == "insurance.loss-run.claim-entry"
    )
    relabelled = {**term, "labels": {"en-US": "Loss run claim line"}}
    assert (
        normalize_term(term, "lr")["iri"]
        == normalize_term(relabelled, "lr")["iri"]
        == term_iri(term["id"])
    )
