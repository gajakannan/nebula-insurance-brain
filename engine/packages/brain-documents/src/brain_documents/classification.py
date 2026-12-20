"""Declared document classification (ADR-0085 D3; F0014-S0004).

A classification is an append-only record of what the trusted submitter declares
about one document version, keyed by the minted artifact and version IDs. A
correction is a new row that supersedes the current one, with change reason
`corrected` (ADR-0083 vocabulary) and a rationale. Identical resubmission records
nothing. Nothing here proposes or infers a classification.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from brain_domain.fact_values import ValueRejected, canonical_identifier
from brain_ontology.profiles import CLASSIFICATION_KEYS
from brain_persistence.document_models import DocumentClassificationRow
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from brain_documents import store
from brain_documents.errors import DocumentReason, DocumentRefused
from brain_documents.store import ProfileRecord, Scope

# R4: coverage forms and endorsements need a form identifier, which A8 matching uses.
FORM_KINDS = frozenset(
    {"insurance.document-kind.coverage-form", "insurance.document-kind.endorsement"}
)
CORRECTED = "corrected"


@dataclass(frozen=True, slots=True)
class Declared:
    document_kind: str | None
    line_of_business: str | None = None
    form_identifier: str | None = None
    form_edition: str | None = None

    def keys(self) -> dict[str, str | None]:
        """Classification key -> declared value (the profile matching input)."""
        return {"document_kind": self.document_kind, "line_of_business": self.line_of_business}


def parse_scoped(raw: str, *, reason: DocumentReason) -> dict[str, Any]:
    """`scheme:identifier_type:value` -> the ADR-0039 D5 identifier JSON."""
    scheme, sep1, rest = raw.partition(":")
    id_type, sep2, value = rest.partition(":")
    if not (sep1 and sep2 and value.strip()):
        raise DocumentRefused(reason, "expected scheme:identifier_type:value")
    try:
        return canonical_identifier(
            {"type": "identifier", "scheme": scheme, "identifier_type": id_type, "value": value}
        ).to_json()
    except ValueRejected as exc:
        raise DocumentRefused(reason, "identifier is not a valid scoped identifier") from exc


def validate_declared(declared: Declared) -> dict[str, Any] | None:
    """S0004 AC2: refusals that need no database (nothing is written on failure)."""
    if not declared.document_kind:
        raise DocumentRefused(DocumentReason.DOCUMENT_KIND_REQUIRED, "document kind is required")
    if declared.document_kind in FORM_KINDS and not declared.form_identifier:
        raise DocumentRefused(
            DocumentReason.FORM_IDENTIFIER_REQUIRED,
            f"{declared.document_kind} requires a form identifier",
        )
    if declared.form_identifier is None:
        return None
    return parse_scoped(declared.form_identifier, reason=DocumentReason.FORM_IDENTIFIER_INVALID)


def check_codes(
    declared: Declared, codes: Mapping[str, set[str]], profiles: Sequence[ProfileRecord]
) -> None:
    """S0004 AC3: every declared value is a term of the active release, and every
    declared key is one some released document profile matches on."""
    matched_keys = {
        k for p in profiles if p.kind == "document" for k in p.normalized.get("match", {})
    }
    for key, value in declared.keys().items():
        if value is None:
            continue
        class_id = CLASSIFICATION_KEYS.get(key)
        if class_id is None or class_id not in codes or key not in matched_keys:
            raise DocumentRefused(
                DocumentReason.CLASSIFICATION_KEY_UNSUPPORTED, f"no released profile declares {key}"
            )
        if value not in codes[class_id]:
            raise DocumentRefused(
                DocumentReason.CLASSIFICATION_CODE_UNKNOWN,
                f"{key}={value} is not a term of the active release",
            )


@dataclass(frozen=True, slots=True)
class Outcome:
    row: DocumentClassificationRow
    created: bool
    corrected: bool


def _values(row: DocumentClassificationRow) -> tuple[Any, ...]:
    return (row.document_kind, row.line_of_business, row.form_identifier, row.form_edition)


def record(
    session: Session,
    scope: Scope,
    *,
    artifact_id: UUID,
    version_id: UUID,
    declared: Declared,
    form_identifier: dict[str, Any] | None,
    release_id: UUID,
    actor_id: UUID,
    attributed_to: UUID | None,
    change_reason: str | None,
    rationale: str | None,
    at: datetime,
    correction: bool,
) -> Outcome:
    """Insert a first classification or a correction; an identical resubmission is a no-op.

    Concurrent writers serialize on the first-row and successor unique indexes: the
    loser reloads the current row once and either finds its values already there or
    supersedes the new current row; a second collision is a named conflict.
    """
    values = (
        declared.document_kind,
        declared.line_of_business,
        form_identifier,
        declared.form_edition,
    )
    for attempt in (1, 2):
        current = store.current_classification(session, scope, version_id)
        if current is not None and _values(current) == values:
            return Outcome(current, created=False, corrected=False)
        if current is None and correction:
            raise DocumentRefused(
                DocumentReason.CLASSIFICATION_NOT_FOUND, "no classification to correct"
            )
        if current is not None and (change_reason != CORRECTED or not (rationale or "").strip()):
            raise DocumentRefused(
                DocumentReason.CHANGE_REASON_REQUIRED,
                "a different classification is a correction: it needs change reason "
                "corrected and a rationale",
            )
        row = DocumentClassificationRow(
            id=uuid4(),
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            artifact_id=current.artifact_id if current is not None else artifact_id,
            document_version_id=version_id,
            document_kind=declared.document_kind,
            line_of_business=declared.line_of_business,
            form_identifier=form_identifier,
            form_edition=declared.form_edition,
            basis="DECLARED",
            release_id=release_id,
            declared_by=actor_id,
            attributed_to=attributed_to,
            supersedes=current.id if current is not None else None,
            change_reason=CORRECTED if current is not None else None,
            rationale=rationale.strip() if current is not None and rationale else None,
            recorded_at=at,
        )
        try:
            with session.begin_nested():
                session.add(row)
                session.flush()
        except IntegrityError:
            if attempt == 2:
                raise DocumentRefused(
                    DocumentReason.CLASSIFICATION_CONFLICT, "a concurrent classification won; retry"
                ) from None
            session.expire_all()
            continue
        return Outcome(row, created=True, corrected=current is not None)
    raise AssertionError("unreachable")  # pragma: no cover


def history(session: Session, scope: Scope, artifact_id: UUID) -> list[DocumentClassificationRow]:
    rows: list[DocumentClassificationRow] = []
    for version_id in store.versions_for_artifact(session, scope, artifact_id):
        rows.extend(store.classification_chain(session, scope, version_id))
    return rows


__all__ = [
    "CORRECTED",
    "FORM_KINDS",
    "Declared",
    "Outcome",
    "check_codes",
    "history",
    "parse_scoped",
    "record",
    "validate_declared",
]
