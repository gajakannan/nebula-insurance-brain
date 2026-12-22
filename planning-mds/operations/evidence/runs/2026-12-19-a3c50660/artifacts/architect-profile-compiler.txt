"""Document profiles: offline validation, normalization, matching (F0014-S0001, ADR-0085 D1).

Pure: reads files only, never the network, a model or a database. `load_profile_file`
runs the offline checks (YAML, `document-profile-authoring/v1`, kind rules,
conditional keys). `check_against_release`, `check_overlaps` and
`check_version_conflicts` run inside the release compile, where the composed
release supplies modules, code values and constraints. Matching and module
resolution are shared by the compiler (overlap) and the submitter (selection),
so both apply exactly one rule.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from brain_contracts.schema_runtime import ContractBundle, ContractRef
from brain_domain.ontology import sha256_jcs
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from jsonschema.exceptions import ValidationError  # type: ignore[import-untyped]

from brain_ontology.authoring import _Collector, load_yaml
from brain_ontology.errors import Code, Issue

PROFILE_AUTHORING_SCHEMA = "document-profile-authoring/v1"
PROFILE_REF = ContractRef("document-profile-authoring-v1", "1")
# A key is usable only when the release declares its code list (design `classification_keys`).
CLASSIFICATION_KEYS: Mapping[str, str] = {
    "document_kind": "insurance.document-kind",
    "line_of_business": "insurance.line-of-business",
}
# Until F0066's parity gate amends it (ADR-0063, scope guard).
V0_1_SUPPORTED_ROUTES = frozenset({"TEMPLATE"})
_DOCUMENT_ONLY = ("match", "modules", "sections", "extraction")
_PACKAGE_ONLY = ("package", "expected_components", "absent_schedule_member")

_VALIDATOR: Draft202012Validator | None = None


def _validator() -> Draft202012Validator:
    global _VALIDATOR
    if _VALIDATOR is None:
        _VALIDATOR = Draft202012Validator(dict(ContractBundle.installed().schema(PROFILE_REF)))
    return _VALIDATOR


@dataclass(frozen=True, slots=True)
class Profile:
    """A validated, normalized profile and its content digest."""

    normalized: Mapping[str, Any]
    digest: str
    file: str

    @property
    def id(self) -> str:
        return str(self.normalized["profile"]["id"])

    @property
    def version(self) -> int:
        return int(self.normalized["profile"]["version"])

    @property
    def kind(self) -> str:
        return str(self.normalized["profile"]["kind"])

    @property
    def ref(self) -> str:
        return f"{self.id}@{self.version}"

    @property
    def extraction(self) -> Mapping[str, str] | None:
        value = self.normalized.get("extraction")
        return value if isinstance(value, Mapping) else None


@dataclass(slots=True)
class ProfileResult:
    file: str
    issues: list[Issue] = field(default_factory=list)
    profile: Profile | None = None

    @property
    def ok(self) -> bool:
        return not self.issues and self.profile is not None

    def summary(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "file": self.file,
            "status": "pass" if self.ok else "failed",
            "errors": [i.to_json() for i in sorted(set(self.issues))],
        }
        if self.profile is not None and self.ok:
            out["ref"] = self.profile.ref
            out["digest"] = self.profile.digest
        return out


# --- offline validation (S0001 AC1-AC3, AC6, AC7) ----------------------------------


def _schema_issue(error: ValidationError, out: _Collector) -> None:
    path = list(error.absolute_path)
    names = [p for p in path if isinstance(p, str)]
    if error.validator == "additionalProperties" and not path:
        extra = sorted(set(error.instance) - set(error.schema.get("properties", {})))
        for name in extra or ["?"]:
            out.add([name], Code.PROFILE_FIELD_UNKNOWN, f"unknown top-level field {name}")
        return
    if path[:2] == ["profile", "version"] or (
        path == ["profile"] and error.validator == "required" and "'version'" in error.message
    ):
        out.add(["profile", "version"], Code.PROFILE_VERSION_INVALID, "version is an integer >= 1")
        return
    if len(path) >= 2 and path[0] == "sections":
        if error.validator == "required" and "interpretation_route" in error.message:
            out.add(path, Code.PROFILE_ROUTE_REQUIRED, "a section requires interpretation_route")
            return
        if names and names[-1] == "interpretation_route":
            out.add(
                path,
                Code.PROFILE_ROUTE_INVALID,
                "interpretation_route is TEMPLATE, OPEN or TEMPLATE_AND_OPEN",
            )
            return
    message = error.message if len(error.message) < 160 else error.message[:157] + "..."
    out.add(path, Code.PROFILE_SCHEMA_INVALID, message)


def _kind_rules(data: Mapping[str, Any], out: _Collector) -> None:
    kind = data["profile"]["kind"]
    if kind == "document":
        for name in _PACKAGE_ONLY:
            if name in data:
                out.add([name], Code.PROFILE_KIND_FIELD_INVALID, f"{name} is for package profiles")
        match = data.get("match")
        if not isinstance(match, Mapping) or "document_kind" not in match:
            out.add(
                ["match"], Code.PROFILE_DOCUMENT_KIND_REQUIRED, "match.document_kind is required"
            )
        for name in ("modules", "sections", "extraction"):
            if name not in data:
                hint = " (null selects CONTENT_ONLY)" if name == "extraction" else ""
                out.add(
                    [name],
                    Code.PROFILE_KIND_FIELD_INVALID,
                    f"a document profile requires {name}{hint}",
                )
        for index, entry in enumerate((data.get("modules") or {}).get("conditional", [])):
            key, value = entry["key"], entry["value"]
            allowed = match.get(key) if isinstance(match, Mapping) else None
            if allowed is None:
                out.add(
                    ["modules", "conditional", index, "key"],
                    Code.PROFILE_CONDITIONAL_INVALID,
                    f"conditional key {key} is not declared in match",
                )
            elif value not in allowed:
                out.add(
                    ["modules", "conditional", index, "value"],
                    Code.PROFILE_CONDITIONAL_INVALID,
                    f"conditional value {value} is not allowed for {key}",
                )
        return
    for name in _DOCUMENT_ONLY:
        if name in data:
            out.add([name], Code.PROFILE_KIND_FIELD_INVALID, f"{name} is for document profiles")
    for name in ("package", "expected_components"):
        if name not in data:
            out.add([name], Code.PROFILE_KIND_FIELD_INVALID, f"a package profile requires {name}")
    components = data.get("expected_components") or []
    rules = [c["rule"] for c in components]
    # F0013 expected-forms rule: declarations, the trigger-matched coverage form and,
    # with a forms-schedule member, the scheduled forms (A11).
    if (
        rules.count("required") != 1
        or rules.count("by-trigger") != 1
        or rules.count("from-schedule") > 1
    ):
        out.add(
            ["expected_components"],
            Code.PROFILE_COMPONENT_INVALID,
            "a package expects one required, one by-trigger and at most one "
            "from-schedule component",
        )
    for index, component in enumerate(components):
        needs = {"by-trigger": ("trigger_source", "forms"), "from-schedule": ("schedule_source",)}
        for name in needs.get(component["rule"], ()):
            if name not in component:
                out.add(
                    ["expected_components", index, name],
                    Code.PROFILE_COMPONENT_INVALID,
                    f"a {component['rule']} component requires {name}",
                )


def normalize(data: Mapping[str, Any]) -> dict[str, Any]:
    """Sort sets and keys; sections and components keep their authored order."""
    out = json.loads(json.dumps(data, sort_keys=True))
    out.pop("authoring_schema", None)
    out = {"authoring_schema": PROFILE_AUTHORING_SCHEMA, **out}
    if isinstance(out.get("match"), dict):
        out["match"] = {k: sorted(v) for k, v in sorted(out["match"].items())}
    if isinstance(out.get("modules"), dict):
        modules = out["modules"]
        modules["base"] = sorted(modules["base"])
        if "conditional" in modules:
            modules["conditional"] = sorted(
                (
                    {"key": c["key"], "value": c["value"], "modules": sorted(c["modules"])}
                    for c in modules["conditional"]
                ),
                key=lambda c: (c["key"], c["value"]),
            )
    out["sources"] = sorted(set(out["sources"]))
    for component in out.get("expected_components", []):
        if isinstance(component.get("document_kind"), list):
            component["document_kind"] = sorted(component["document_kind"])
    return out


def validate_profile(data: Any, *, file: str) -> ProfileResult:
    """Offline checks on one loaded document; no release, network or database."""
    out = _Collector(file)
    result = ProfileResult(file)
    if not isinstance(data, Mapping):
        out.add([], Code.PROFILE_SCHEMA_INVALID, "a profile is a mapping")
        result.issues = out.issues
        return result
    errors = sorted(_validator().iter_errors(dict(data)), key=lambda e: list(e.absolute_path))
    for error in errors:
        _schema_issue(error, out)
    if not errors:
        _kind_rules(data, out)
    result.issues = out.issues
    if not out.issues:
        normalized = normalize(data)
        result.profile = Profile(normalized, sha256_jcs(normalized), file)
    return result


def _display(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def load_profile_file(path: Path, *, repo_root: Path) -> ProfileResult:
    file = _display(path, repo_root)
    out = _Collector(file)
    data = load_yaml(path, out)
    if out.issues:
        return ProfileResult(file, list(out.issues))
    return validate_profile(data, file=file)


# --- matching (ADR-0085 D4; S0001 AC5, S0005 AC2) ---------------------------------


def matches(profile: Mapping[str, Any], classification: Mapping[str, str | None]) -> bool:
    """Every key the profile declares is declared with a value in its allowed set."""
    match = profile.get("match") or {}
    return all(classification.get(key) in allowed for key, allowed in match.items())


def overlaps(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """For every key both declare, their allowed sets intersect.

    A key only one profile declares never separates them, because one
    classification can satisfy the other profile while leaving that key free.
    """
    ma, mb = a.get("match") or {}, b.get("match") or {}
    return all(set(ma[key]) & set(mb[key]) for key in set(ma) & set(mb))


def resolve_modules(
    profile: Mapping[str, Any], classification: Mapping[str, str | None]
) -> list[str]:
    modules = set(profile["modules"]["base"])
    for entry in profile["modules"].get("conditional", []):
        if classification.get(entry["key"]) == entry["value"]:
            modules.update(entry["modules"])
    return sorted(modules)


# --- release-time checks (S0001 AC3/AC4, S0003 AC2/AC3) ----------------------------


@dataclass(frozen=True, slots=True)
class ReleaseView:
    """What a profile may reference: module IDs, normalized terms by ID and constraint IDs."""

    modules: frozenset[str]
    terms: Mapping[str, Mapping[str, Any]]
    constraints: frozenset[str]

    def code_list(self, key: str) -> str | None:
        class_id = CLASSIFICATION_KEYS.get(key)
        return class_id if class_id is not None and class_id in self.terms else None

    def is_code(self, value: str, class_id: str) -> bool:
        term = self.terms.get(value)
        return (
            term is not None
            and term.get("kind") == "code_value"
            and term.get("code_of") == class_id
        )


def _code(release: ReleaseView, key: str, value: str, path: list[object], out: _Collector) -> None:
    class_id = release.code_list(key)
    if class_id is not None and not release.is_code(value, class_id):
        out.add(
            path,
            Code.PROFILE_CODE_UNKNOWN,
            f"{value} is not a {class_id} code value in the release",
        )


def check_against_release(profile: Profile, release: ReleaseView) -> list[Issue]:
    out = _Collector(profile.file)
    data = profile.normalized
    if profile.kind == "document":
        for key, values in data["match"].items():
            if release.code_list(key) is None:
                out.add(
                    ["match", key],
                    Code.PROFILE_KEY_UNSUPPORTED,
                    f"the release declares no code list for {key}",
                )
                continue
            for value in values:
                _code(release, key, value, ["match", key], out)
        names = list(data["modules"]["base"])
        for index, entry in enumerate(data["modules"].get("conditional", [])):
            names += entry["modules"]
            _code(release, entry["key"], entry["value"], ["modules", "conditional", index], out)
        for name in sorted(set(names)):
            if name not in release.modules:
                out.add(
                    ["modules"],
                    Code.PROFILE_MODULE_UNKNOWN,
                    f"module {name} is not a release member",
                )
        for index, section in enumerate(data["sections"]):
            if section["interpretation_route"] not in V0_1_SUPPORTED_ROUTES:
                out.add(
                    ["sections", index, "interpretation_route"],
                    Code.ROUTE_NOT_ACTIVATED,
                    f"{section['interpretation_route']} is not activated in v0.1; it requires "
                    "F0066's parity gate (ADR-0063)",
                )
        return out.issues
    rule = data["package"]["completeness_rule"]
    if rule not in release.constraints:
        out.add(
            ["package", "completeness_rule"],
            Code.PROFILE_RULE_UNKNOWN,
            f"{rule} is not a release constraint",
        )
    for index, component in enumerate(data["expected_components"]):
        kinds = component["document_kind"]
        for value in [kinds] if isinstance(kinds, str) else kinds:
            _code(
                release,
                "document_kind",
                value,
                ["expected_components", index, "document_kind"],
                out,
            )
        for value in component.get("forms", {}):
            if not release.is_code(value, "insurance.coverage-trigger"):
                out.add(
                    ["expected_components", index, "forms", value],
                    Code.PROFILE_CODE_UNKNOWN,
                    f"{value} is not an insurance.coverage-trigger code value in the release",
                )
    return out.issues


def check_overlaps(profiles: Sequence[Profile]) -> list[Issue]:
    """S0001 AC5: refuse every overlapping pair, naming both profile IDs."""
    issues: list[Issue] = []
    documents = sorted((p for p in profiles if p.kind == "document"), key=lambda p: p.ref)
    for i, a in enumerate(documents):
        for b in documents[i + 1 :]:
            if overlaps(a.normalized, b.normalized):
                for profile in (a, b):
                    issues.append(
                        Issue(
                            profile.file,
                            "$.match",
                            Code.PROFILES_OVERLAP.value,
                            f"profiles {a.id} and {b.id} overlap: one classification matches both",
                        )
                    )
    return issues


def committed_profiles(root: Path, *, exclude: Path | None = None) -> dict[str, dict[str, str]]:
    """ref -> {digest: release name} for every committed `profiles.json` lock."""
    history: dict[str, dict[str, str]] = {}
    base = root / "ontology" / "releases"
    if not base.is_dir():
        return history
    for path in sorted(base.glob("*/*/profiles.json")):
        if exclude is not None and path.parent.resolve() == exclude.resolve():
            continue
        lock = json.loads(path.read_text(encoding="utf-8"))
        for row in lock["profiles"]:
            history.setdefault(row["ref"], {})[row["digest"]] = f"{lock['name']}@{lock['sequence']}"
    return history


def check_version_conflicts(
    profiles: Iterable[Profile], history: Mapping[str, Mapping[str, str]]
) -> list[Issue]:
    issues: list[Issue] = []
    seen: dict[str, Profile] = {}
    for profile in sorted(profiles, key=lambda p: (p.ref, p.file)):
        if profile.id in seen:
            issues.append(
                Issue(
                    profile.file,
                    "$.profile.id",
                    Code.PROFILE_VERSION_CONFLICT.value,
                    f"profile {profile.id} appears twice in one release",
                )
            )
            continue
        seen[profile.id] = profile
        published = history.get(profile.ref, {})
        if published and profile.digest not in published:
            releases = ", ".join(sorted(published.values()))
            issues.append(
                Issue(
                    profile.file,
                    "$.profile.version",
                    Code.PROFILE_VERSION_CONFLICT.value,
                    f"{profile.ref} was released in {releases} with other content; a changed "
                    "profile needs a new version",
                )
            )
    return issues


__all__ = [
    "CLASSIFICATION_KEYS",
    "PROFILE_AUTHORING_SCHEMA",
    "Profile",
    "ProfileResult",
    "ReleaseView",
    "V0_1_SUPPORTED_ROUTES",
    "check_against_release",
    "check_overlaps",
    "check_version_conflicts",
    "committed_profiles",
    "load_profile_file",
    "matches",
    "normalize",
    "overlaps",
    "resolve_modules",
    "validate_profile",
]
