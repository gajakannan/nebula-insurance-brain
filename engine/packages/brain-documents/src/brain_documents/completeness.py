"""Pure package completeness evaluator (ADR-0085 D5; F0014-S0006 AC1-AC6, AC8-AC10).

`evaluate` reads only what it is given: the package profile, each member's current
declared classification, the member's latest run status and job mode, and current
asserted-mode typed assertions on member document versions. It never reads
document content, never decides authority and never writes a fact. Completeness
is recorded metadata: a missing component is reported, not asserted (A10).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from brain_domain.fact_values import ValueRejected, canonical_identifier
from brain_domain.ontology import sha256_jcs

DECLARATIONS = "insurance.document-kind.declarations"
COVERAGE_FORM = "insurance.document-kind.coverage-form"
FORMS_SCHEDULE = "insurance.document-kind.forms-schedule"
ENDORSEMENT = "insurance.document-kind.endorsement"
TRIGGER_PREDICATE = "ins:coverageTrigger@v1"
FORM_PREDICATE = "ins:formIdentifier@v1"
EDITION_PREDICATE = "ins:formEdition@v1"


@dataclass(frozen=True, slots=True)
class MemberClassification:
    """A member's current declared classification (the latest row of its chain)."""

    classification_id: UUID
    document_kind: str
    form_identifier: Mapping[str, Any] | None
    form_edition: str | None
    first_recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Member:
    artifact_id: UUID
    document_version_id: UUID
    classification: MemberClassification | None
    # Latest interpretation run status for the member artifact, if any run exists.
    latest_run_status: str | None = None
    # Job mode of the member's latest SELECTED profile selection, if any.
    job_mode: str | None = None


@dataclass(frozen=True, slots=True)
class TypedAssertion:
    """A current asserted-mode typed assertion on a member document version."""

    assertion_id: UUID
    document_version_id: UUID
    predicate_id: str
    subject_ref: UUID
    value: Any


@dataclass(frozen=True, slots=True)
class Result:
    state: str
    components: list[dict[str, Any]]
    processing: list[dict[str, Any]]
    source_freshness: datetime | None
    inputs_digest: str
    notes: dict[str, Any] = field(default_factory=dict)


def _scalar(value: Any) -> str | None:
    if isinstance(value, Mapping):
        inner = value.get("value", value.get("literal"))
        return inner if isinstance(inner, str) else None
    return value if isinstance(value, str) else None


def form_identity(raw: Mapping[str, Any] | None) -> tuple[str, str, str] | None:
    """Issuer scheme, identifier type and normalized number (ADR-0039 D5 identity)."""
    if not isinstance(raw, Mapping):
        return None
    try:
        fields = {k: raw[k] for k in ("scheme", "identifier_type", "value") if k in raw}
        identity = canonical_identifier({"type": "identifier", **fields}).identity()
    except (ValueRejected, TypeError):
        return None
    return (
        str(identity["scheme"]),
        str(identity["identifier_type"]),
        str(identity["normalized_value"]),
    )


def _form_json(identity: tuple[str, str, str], edition: str | None) -> dict[str, Any]:
    form: dict[str, Any] = {
        "scheme": identity[0],
        "identifier_type": identity[1],
        "value": identity[2],
    }
    if edition is not None:
        form["edition"] = edition
    return form


def _receivers(
    members: Sequence[Member], kinds: set[str], identity: tuple[str, str, str], edition: str | None
) -> list[str]:
    """S0006 AC6: same document kind and scoped form, and the same edition only when the
    expected component states one (R5)."""
    found = []
    for member in members:
        c = member.classification
        if (
            c is None
            or c.document_kind not in kinds
            or form_identity(c.form_identifier) != identity
        ):
            continue
        if edition is not None and c.form_edition != edition:
            continue
        found.append(str(member.artifact_id))
    return sorted(found)


def _component(cid: str, status: str, expected: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {"id": cid, "status": status, "expected": expected, **extra}


def _kinds(value: Any) -> list[str]:
    return [value] if isinstance(value, str) else sorted(value)


def evaluate(
    profile: Mapping[str, Any],
    members: Sequence[Member],
    assertions: Sequence[TypedAssertion],
    *,
    profile_digest: str,
) -> Result:
    ordered = sorted(members, key=lambda m: (str(m.document_version_id), str(m.artifact_id)))
    by_kind: dict[str, list[Member]] = {}
    for member in ordered:
        if member.classification is not None:
            by_kind.setdefault(member.classification.document_kind, []).append(member)
    current = {m.document_version_id for m in ordered}
    facts = [a for a in assertions if a.document_version_id in current]
    components: list[dict[str, Any]] = []
    notes: dict[str, Any] = {}

    for spec in profile["expected_components"]:
        kinds = _kinds(spec["document_kind"])
        expected: dict[str, Any]
        if spec["rule"] == "required":
            holders = sorted(str(m.artifact_id) for k in kinds for m in by_kind.get(k, []))
            expected = {"document_kind": kinds[0] if len(kinds) == 1 else kinds}
            if holders:
                components.append(
                    _component(spec["id"], "RECEIVED", expected, received_by=holders[0])
                )
            else:
                components.append(_component(spec["id"], "MISSING", expected))
        elif spec["rule"] == "by-trigger":
            source = spec["trigger_source"]
            sources = {m.document_version_id for m in by_kind.get(source["member_kind"], [])}
            values = sorted(
                {
                    v
                    for a in facts
                    if a.predicate_id == source["predicate"]
                    and a.document_version_id in sources
                    and (v := _scalar(a.value)) is not None
                }
            )
            notes["coverage_triggers"] = values
            expected = {"document_kind": kinds[0]}
            if len(values) > 1:
                components.append(
                    _component(
                        spec["id"], "UNDETERMINED", expected, reason="COVERAGE_TRIGGER_CONFLICT"
                    )
                )
                continue
            form = spec["forms"].get(values[0]) if values else None
            if form is None:
                components.append(
                    _component(
                        spec["id"], "UNDETERMINED", expected, reason="COVERAGE_TRIGGER_UNKNOWN"
                    )
                )
                continue
            identity = form_identity(form)
            assert identity is not None  # validated authored profile data
            edition = form.get("edition")
            expected = {"document_kind": kinds[0], "form": _form_json(identity, edition)}
            holders = _receivers(ordered, set(kinds), identity, edition)
            components.append(
                _component(spec["id"], "RECEIVED", expected, received_by=holders[0])
                if holders
                else _component(spec["id"], "MISSING", expected)
            )
        else:  # from-schedule
            source = spec["schedule_source"]
            schedules = by_kind.get(source["member_kind"], [])
            if not schedules:
                continue  # F0013 rule: no schedule member, no scheduled forms expected
            form_predicate, edition_predicate = source["predicates"]
            versions = {m.document_version_id for m in schedules}
            processed = all(m.latest_run_status == "COMPLETE" for m in schedules)
            subjects: dict[UUID, dict[str, Any]] = {}
            for a in facts:
                if a.document_version_id not in versions:
                    continue
                if a.predicate_id == form_predicate:
                    subjects.setdefault(a.subject_ref, {})["form"] = a.value
                elif a.predicate_id == edition_predicate:
                    subjects.setdefault(a.subject_ref, {})["edition"] = _scalar(a.value)
            entries: dict[tuple[str, str, str, str | None], None] = {}
            for pair in subjects.values():
                identity = form_identity(pair.get("form"))
                if identity is not None:
                    entries[(*identity, pair.get("edition"))] = None
            if not processed or not entries:
                components.append(
                    _component(
                        spec["id"],
                        "UNDETERMINED",
                        {"document_kind": kinds},
                        reason="SCHEDULE_NOT_PROCESSED",
                    )
                )
                continue
            for scheme, id_type, number, edition in sorted(
                entries, key=lambda e: (e[0], e[1], e[2], e[3] or "")
            ):
                identity = (scheme, id_type, number)
                expected = {"document_kind": kinds, "form": _form_json(identity, edition)}
                cid = f"{spec['id']}:{scheme}:{id_type}:{number}" + (
                    f":{edition}" if edition else ""
                )
                holders = _receivers(ordered, set(kinds), identity, edition)
                components.append(
                    _component(cid, "RECEIVED", expected, received_by=holders[0])
                    if holders
                    else _component(cid, "MISSING", expected)
                )

    processing = []
    for member in ordered:
        if member.latest_run_status is not None:
            status = member.latest_run_status
        elif member.job_mode == "CONTENT_ONLY":
            status = "NOT_INTERPRETED"
        else:
            status = "NOT_PROCESSED"
        processing.append({"artifact_id": str(member.artifact_id), "status": status})

    statuses = {c["status"] for c in components}
    state = (
        "INCOMPLETE"
        if "MISSING" in statuses
        else "UNDETERMINED"
        if "UNDETERMINED" in statuses
        else "COMPLETE"
    )
    freshness_values = [
        m.classification.first_recorded_at for m in ordered if m.classification is not None
    ]
    freshness = max(freshness_values) if freshness_values else None
    digest = sha256_jcs(
        {
            "profile": profile_digest,
            "members": [
                [
                    str(m.document_version_id),
                    str(m.artifact_id),
                    str(m.classification.classification_id) if m.classification else None,
                ]
                for m in ordered
            ],
            "state": state,
            "components": components,
            "processing": processing,
            "source_freshness": freshness.isoformat() if freshness else None,
        }
    )
    return Result(state, components, processing, freshness, digest, notes)


__all__ = [
    "COVERAGE_FORM",
    "DECLARATIONS",
    "EDITION_PREDICATE",
    "ENDORSEMENT",
    "FORMS_SCHEDULE",
    "FORM_PREDICATE",
    "Member",
    "MemberClassification",
    "Result",
    "TRIGGER_PREDICATE",
    "TypedAssertion",
    "evaluate",
    "form_identity",
]
