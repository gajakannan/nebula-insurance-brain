"""Released profile selection (ADR-0085 D4; F0014-S0005).

`choose` is pure and deterministic: the document profiles of the active release
whose `match` admits the classification; exactly one is selected, otherwise the
submission is rejected (`NO_ACTIVE_RELEASE`, `NO_PROFILE`, `AMBIGUOUS_PROFILE`).
No default profile, no model and no network call. A selected profile with an
extraction binding runs `INTERPRET`; one without runs `CONTENT_ONLY` (D7).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from brain_ontology.profiles import matches, resolve_modules
from brain_persistence.document_models import DocumentProfileSelectionRow
from sqlalchemy.orm import Session

from brain_documents.errors import DocumentReason
from brain_documents.store import ActiveRelease, ProfileRecord, Scope

INTERPRET = "INTERPRET"
CONTENT_ONLY = "CONTENT_ONLY"


@dataclass(frozen=True, slots=True)
class Choice:
    outcome: str
    reason: DocumentReason | None
    release: ActiveRelease | None
    profile: ProfileRecord | None = None
    modules: tuple[str, ...] = ()

    @property
    def job_mode(self) -> str | None:
        if self.profile is None:
            return None
        return INTERPRET if self.extraction is not None else CONTENT_ONLY

    @property
    def extraction(self) -> Mapping[str, str] | None:
        if self.profile is None:
            return None
        value = self.profile.normalized.get("extraction")
        return value if isinstance(value, Mapping) else None

    @property
    def extraction_pair(self) -> tuple[str, str] | None:
        """`(profile_id, profile_version)` of the bound extraction template."""
        if self.extraction is None:
            return None
        profile_id, _, version = self.extraction["profile_ref"].rpartition("@")
        return profile_id, version


def choose(
    release: ActiveRelease | None,
    profiles: Sequence[ProfileRecord],
    classification: Mapping[str, str | None],
) -> Choice:
    if release is None:
        return Choice("REJECTED", DocumentReason.NO_ACTIVE_RELEASE, None)
    candidates = [
        p for p in profiles if p.kind == "document" and matches(p.normalized, classification)
    ]
    if not candidates:
        return Choice("REJECTED", DocumentReason.NO_PROFILE, release)
    if len(candidates) > 1:
        return Choice("REJECTED", DocumentReason.AMBIGUOUS_PROFILE, release)
    (profile,) = candidates
    return Choice(
        "SELECTED",
        None,
        release,
        profile,
        tuple(resolve_modules(profile.normalized, classification)),
    )


def record(
    session: Session,
    scope: Scope,
    choice: Choice,
    *,
    selection_id: UUID | None = None,
    artifact_id: UUID,
    version_id: UUID,
    classification_id: UUID,
    job_id: UUID | None,
    at: datetime,
) -> DocumentProfileSelectionRow:
    extraction = choice.extraction
    row = DocumentProfileSelectionRow(
        id=selection_id or uuid4(),
        tenant_id=scope[0],
        knowledge_base_id=scope[1],
        artifact_id=artifact_id,
        document_version_id=version_id,
        classification_id=classification_id,
        release_id=choice.release.release_id if choice.release else None,
        outcome=choice.outcome,
        reason=choice.reason.value if choice.reason else None,
        profile_row_id=choice.profile.row_id if choice.profile else None,
        job_mode=choice.job_mode,
        resolved_modules=list(choice.modules),
        extraction_ref=extraction["profile_ref"] if extraction else None,
        extraction_schema_sha256=extraction["schema_sha256"] if extraction else None,
        job_id=job_id,
        recorded_at=at,
    )
    session.add(row)
    session.flush()
    return row


__all__ = ["CONTENT_ONLY", "INTERPRET", "Choice", "choose", "record"]
