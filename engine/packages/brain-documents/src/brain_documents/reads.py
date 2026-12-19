"""Read models for the two F0014 routes (ADR-0085 D6; F0014-S0007).

Reads never recompute completeness or reselect a profile (S0007 AC6): they return
recorded rows only. Authorization happens in the route before any payload is
built; `package_member_keys` is metadata-only and is used to decide it.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from brain_persistence.document_models import DocumentClassificationRow, DocumentProfileSelectionRow
from sqlalchemy.orm import Session

from brain_documents import classification, store
from brain_documents.store import Scope

PROFILE_READ_CONTRACT = "document-profile-read/v1"
PACKAGE_READ_CONTRACT = "package-completeness/v1"


def _iso(value: datetime | date | None) -> str | None:
    return value.isoformat() if value is not None else None


def _classification(
    session: Session, row: DocumentClassificationRow, superseded_by: UUID | None
) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "document_version_id": str(row.document_version_id),
        "document_kind": row.document_kind,
        "line_of_business": row.line_of_business,
        "form_identifier": row.form_identifier,
        "form_edition": row.form_edition,
        "basis": row.basis,
        "release_ref": store.release_ref(session, row.release_id),
        "declared_by": str(row.declared_by),
        "attributed_to": str(row.attributed_to) if row.attributed_to else None,
        "supersedes": str(row.supersedes) if row.supersedes else None,
        "superseded_by": str(superseded_by) if superseded_by else None,
        "change_reason": row.change_reason,
        "rationale": row.rationale,
        "recorded_at": _iso(row.recorded_at),
    }


def _selection(session: Session, scope: Scope, row: DocumentProfileSelectionRow) -> dict[str, Any]:
    profile = (
        store.profile_by_row(session, scope, row.profile_row_id) if row.profile_row_id else None
    )
    return {
        "id": str(row.id),
        "outcome": row.outcome,
        "reason": row.reason,
        "profile_ref": profile.ref if profile else None,
        "profile_digest": profile.digest if profile else None,
        "release_ref": store.release_ref(session, row.release_id),
        "job_mode": row.job_mode,
        "resolved_modules": list(row.resolved_modules),
        "extraction_ref": row.extraction_ref,
        "classification_id": str(row.classification_id),
        "job_id": str(row.job_id) if row.job_id else None,
        "recorded_at": _iso(row.recorded_at),
    }


def profile_view(session: Session, scope: Scope, artifact_id: UUID) -> dict[str, Any]:
    rows = classification.history(session, scope, artifact_id)
    successor = {r.supersedes: r.id for r in rows if r.supersedes is not None}
    history = [_classification(session, r, successor.get(r.id)) for r in rows]
    current = next((h for h in reversed(history) if h["superseded_by"] is None), None)
    return {
        "contract": PROFILE_READ_CONTRACT,
        "artifact_id": str(artifact_id),
        "classification": current,
        "classification_history": history,
        "selections": [
            _selection(session, scope, s)
            for s in store.selections_for_artifact(session, scope, artifact_id)
        ],
        "package_ids": [str(p) for p in store.packages_for_artifact(session, scope, artifact_id)],
    }


def package_member_keys(session: Session, package_id: UUID) -> tuple[Scope, list[UUID]] | None:
    """The package's owner scope and member artifact IDs, or None when absent."""
    package = store.package_any_scope(session, package_id)
    if package is None:
        return None
    members = store.members(session, package_id)
    return (package.tenant_id, package.knowledge_base_id), sorted(
        {m.artifact_id for m in members}, key=str
    )


def package_view(session: Session, scope: Scope, package_id: UUID) -> dict[str, Any] | None:
    package = store.package(session, scope, package_id)
    if package is None:
        return None
    profile = store.profile_by_row(session, scope, package.package_profile_row_id)
    latest = store.latest_result(session, package_id)
    assert profile is not None and latest is not None  # FK and declaration guarantee both
    return {
        "contract": PACKAGE_READ_CONTRACT,
        "package_id": str(package.id),
        "policy_identifier": package.policy_identifier,
        "term": {"start": _iso(package.term_start), "end": _iso(package.term_end)},
        "package_profile_ref": profile.ref,
        "package_profile_digest": profile.digest,
        "result": {
            "sequence": latest.sequence,
            "state": latest.state,
            "components": latest.components,
            "processing": latest.processing,
            "source_freshness": _iso(latest.source_freshness),
            "cause": latest.cause,
            "recorded_at": _iso(latest.recorded_at),
        },
    }


__all__ = [
    "PACKAGE_READ_CONTRACT",
    "PROFILE_READ_CONTRACT",
    "package_member_keys",
    "package_view",
    "profile_view",
]
