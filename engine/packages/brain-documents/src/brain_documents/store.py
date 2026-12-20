"""Synchronous F0014 reads and append-only writes inside the caller's transaction.

Every query is scoped by tenant and knowledge base (ADR-0030). Nothing here
commits; callers own the transaction boundary and its audit.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from brain_persistence.assertion_models import AssertionSemantics
from brain_persistence.document_models import (
    DocumentClassificationRow,
    DocumentPackageMemberRow,
    DocumentPackageRow,
    DocumentProfileRow,
    DocumentProfileSelectionRow,
    PackageCompletenessResultRow,
)
from brain_persistence.models import Assertion, ContentArtifact, SemanticInterpretationRun
from brain_persistence.ontology_models import (
    OntologyReleaseRow,
    OntologyReleaseSelectionRow,
    OntologyTermRow,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from brain_documents.completeness import MemberClassification, TypedAssertion

Scope = tuple[UUID, UUID]


@dataclass(frozen=True, slots=True)
class ActiveRelease:
    release_id: UUID
    release_ref: str


@dataclass(frozen=True, slots=True)
class ProfileRecord:
    row_id: UUID
    release_id: UUID
    profile_id: str
    version: int
    kind: str
    digest: str
    normalized: Mapping[str, Any]

    @property
    def ref(self) -> str:
        return f"{self.profile_id}@{self.version}"


def active_release(session: Session, scope: Scope) -> ActiveRelease | None:
    """The release of the latest selection (activate or rollback) for the KB."""
    tenant_id, kb_id = scope
    row = session.execute(
        select(OntologyReleaseRow.id, OntologyReleaseRow.release_ref)
        .join(
            OntologyReleaseSelectionRow,
            (OntologyReleaseSelectionRow.release_id == OntologyReleaseRow.id)
            & (OntologyReleaseSelectionRow.tenant_id == OntologyReleaseRow.tenant_id)
            & (
                OntologyReleaseSelectionRow.knowledge_base_id
                == OntologyReleaseRow.knowledge_base_id
            ),
        )
        .where(
            OntologyReleaseSelectionRow.tenant_id == tenant_id,
            OntologyReleaseSelectionRow.knowledge_base_id == kb_id,
        )
        .order_by(OntologyReleaseSelectionRow.sequence.desc())
        .limit(1)
    ).first()
    return ActiveRelease(row[0], row[1]) if row else None


def _profile(row: DocumentProfileRow) -> ProfileRecord:
    return ProfileRecord(
        row.id,
        row.release_id,
        row.profile_id,
        row.version,
        row.kind,
        row.digest.strip(),
        row.normalized,
    )


def release_profiles(
    session: Session, scope: Scope, release_id: UUID, *, kind: str | None = None
) -> list[ProfileRecord]:
    tenant_id, kb_id = scope
    query = select(DocumentProfileRow).where(
        DocumentProfileRow.tenant_id == tenant_id,
        DocumentProfileRow.knowledge_base_id == kb_id,
        DocumentProfileRow.release_id == release_id,
    )
    if kind is not None:
        query = query.where(DocumentProfileRow.kind == kind)
    return [_profile(r) for r in session.scalars(query.order_by(DocumentProfileRow.profile_id))]


def profile_by_row(session: Session, scope: Scope, row_id: UUID) -> ProfileRecord | None:
    row = session.get(DocumentProfileRow, row_id)
    if row is None or (row.tenant_id, row.knowledge_base_id) != scope:
        return None
    return _profile(row)


def release_codes(session: Session, scope: Scope, release_id: UUID) -> dict[str, set[str]]:
    """class term ID -> code value IDs declared in the release (code lists)."""
    tenant_id, kb_id = scope
    classes: set[str] = set()
    codes: dict[str, set[str]] = {}
    for kind, normalized in session.execute(
        select(OntologyTermRow.term_kind, OntologyTermRow.normalized).where(
            OntologyTermRow.tenant_id == tenant_id,
            OntologyTermRow.knowledge_base_id == kb_id,
            OntologyTermRow.release_id == release_id,
            OntologyTermRow.term_kind.in_(("class", "code_value")),
        )
    ):
        if kind == "class":
            classes.add(normalized["id"])
        elif normalized.get("code_of"):
            codes.setdefault(normalized["code_of"], set()).add(normalized["id"])
    return {c: codes.get(c, set()) for c in classes if c in codes}


def release_ref(session: Session, release_id: UUID | None) -> str | None:
    if release_id is None:
        return None
    row = session.get(OntologyReleaseRow, release_id)
    return row.release_ref if row is not None else None


# --- classifications ---------------------------------------------------------------


def classification_chain(
    session: Session, scope: Scope, version_id: UUID
) -> list[DocumentClassificationRow]:
    """Every classification of one document version, oldest first (supersession order)."""
    tenant_id, kb_id = scope
    rows = list(
        session.scalars(
            select(DocumentClassificationRow).where(
                DocumentClassificationRow.tenant_id == tenant_id,
                DocumentClassificationRow.knowledge_base_id == kb_id,
                DocumentClassificationRow.document_version_id == version_id,
            )
        )
    )
    by_parent = {r.supersedes: r for r in rows}
    chain: list[DocumentClassificationRow] = []
    node = by_parent.get(None)
    while node is not None:
        chain.append(node)
        node = by_parent.get(node.id)
    return chain


def current_classification(
    session: Session, scope: Scope, version_id: UUID
) -> DocumentClassificationRow | None:
    chain = classification_chain(session, scope, version_id)
    return chain[-1] if chain else None


def versions_for_artifact(session: Session, scope: Scope, artifact_id: UUID) -> list[UUID]:
    tenant_id, kb_id = scope
    return sorted(
        set(
            session.scalars(
                select(DocumentClassificationRow.document_version_id).where(
                    DocumentClassificationRow.tenant_id == tenant_id,
                    DocumentClassificationRow.knowledge_base_id == kb_id,
                    DocumentClassificationRow.artifact_id == artifact_id,
                )
            )
        ),
        key=str,
    )


def member_classification(
    session: Session, scope: Scope, version_id: UUID
) -> MemberClassification | None:
    chain = classification_chain(session, scope, version_id)
    if not chain:
        return None
    tip = chain[-1]
    return MemberClassification(
        tip.id, tip.document_kind, tip.form_identifier, tip.form_edition, chain[0].recorded_at
    )


# --- selections ----------------------------------------------------------------------


def selections_for_artifact(
    session: Session, scope: Scope, artifact_id: UUID
) -> list[DocumentProfileSelectionRow]:
    tenant_id, kb_id = scope
    return list(
        session.scalars(
            select(DocumentProfileSelectionRow)
            .where(
                DocumentProfileSelectionRow.tenant_id == tenant_id,
                DocumentProfileSelectionRow.knowledge_base_id == kb_id,
                DocumentProfileSelectionRow.artifact_id == artifact_id,
            )
            .order_by(DocumentProfileSelectionRow.recorded_at, DocumentProfileSelectionRow.id)
        )
    )


def selection(session: Session, selection_id: UUID) -> DocumentProfileSelectionRow | None:
    return session.get(DocumentProfileSelectionRow, selection_id)


def selection_binding(session: Session, selection_id: UUID) -> dict[str, Any] | None:
    """What the worker verifies at lease (D4): scope, outcome, job, mode, profile and binding."""
    row = session.get(DocumentProfileSelectionRow, selection_id)
    if row is None:
        return None
    profile = session.get(DocumentProfileRow, row.profile_row_id) if row.profile_row_id else None
    return {
        "tenant_id": row.tenant_id,
        "knowledge_base_id": row.knowledge_base_id,
        "artifact_id": row.artifact_id,
        "outcome": row.outcome,
        "job_id": row.job_id,
        "job_mode": row.job_mode,
        "profile_ref": f"{profile.profile_id}@{profile.version}" if profile else None,
        "profile_digest": profile.digest.strip() if profile else None,
        "extraction_ref": row.extraction_ref,
        "extraction_schema_sha256": row.extraction_schema_sha256.strip()
        if row.extraction_schema_sha256
        else None,
    }


def classification_matches_artifact(
    session: Session, scope: Scope, artifact_id: UUID, version_id: UUID
) -> bool:
    """G0 R14: a classification keyed by this artifact must name the published version."""
    tenant_id, kb_id = scope
    versions = set(
        session.scalars(
            select(DocumentClassificationRow.document_version_id).where(
                DocumentClassificationRow.tenant_id == tenant_id,
                DocumentClassificationRow.knowledge_base_id == kb_id,
                DocumentClassificationRow.artifact_id == artifact_id,
            )
        )
    )
    return versions <= {version_id}


def latest_job_mode(session: Session, scope: Scope, version_id: UUID) -> str | None:
    tenant_id, kb_id = scope
    return session.scalars(
        select(DocumentProfileSelectionRow.job_mode)
        .where(
            DocumentProfileSelectionRow.tenant_id == tenant_id,
            DocumentProfileSelectionRow.knowledge_base_id == kb_id,
            DocumentProfileSelectionRow.document_version_id == version_id,
            DocumentProfileSelectionRow.outcome == "SELECTED",
        )
        .order_by(
            DocumentProfileSelectionRow.recorded_at.desc(), DocumentProfileSelectionRow.id.desc()
        )
        .limit(1)
    ).first()


def latest_run_status(session: Session, scope: Scope, version_id: UUID) -> str | None:
    """Latest run over any content artifact of the version (a v2 fallback included)."""
    tenant_id, kb_id = scope
    status = session.scalars(
        select(SemanticInterpretationRun.status)
        .join(ContentArtifact, ContentArtifact.id == SemanticInterpretationRun.artifact_id)
        .where(
            SemanticInterpretationRun.tenant_id == tenant_id,
            SemanticInterpretationRun.knowledge_base_id == kb_id,
            ContentArtifact.document_version_id == version_id,
        )
        .order_by(SemanticInterpretationRun.created_at.desc(), SemanticInterpretationRun.id.desc())
        .limit(1)
    ).first()
    return status.upper() if isinstance(status, str) else None


def typed_assertions(
    session: Session, scope: Scope, version_ids: Sequence[UUID], predicates: Sequence[str]
) -> list[TypedAssertion]:
    """Current asserted-mode typed assertions: not superseded by a correction (ADR-0037)."""
    if not version_ids:
        return []
    tenant_id, kb_id = scope
    corrected = select(Assertion.original_assertion_id).where(
        Assertion.original_assertion_id.is_not(None),
        Assertion.tenant_id == tenant_id,
        Assertion.knowledge_base_id == kb_id,
    )
    rows = session.execute(
        select(
            AssertionSemantics.assertion_id,
            AssertionSemantics.document_version_id,
            AssertionSemantics.predicate_id,
            AssertionSemantics.subject_ref,
            AssertionSemantics.record,
        ).where(
            AssertionSemantics.tenant_id == tenant_id,
            AssertionSemantics.knowledge_base_id == kb_id,
            AssertionSemantics.document_version_id.in_(list(version_ids)),
            AssertionSemantics.assertion_kind == "TYPED_ASSERTION",
            AssertionSemantics.fact_mode == "ASSERTED",
            AssertionSemantics.predicate_id.in_(list(predicates)),
            AssertionSemantics.assertion_id.not_in(corrected),
        )
    )
    out = []
    for assertion_id, version_id, predicate_id, subject_ref, record in rows:
        obj = record.get("object") or {}
        out.append(
            TypedAssertion(assertion_id, version_id, predicate_id, subject_ref, obj.get("value"))
        )
    return sorted(out, key=lambda a: str(a.assertion_id))


# --- packages ------------------------------------------------------------------------


def package(
    session: Session, scope: Scope, package_id: UUID, *, for_update: bool = False
) -> DocumentPackageRow | None:
    tenant_id, kb_id = scope
    query = select(DocumentPackageRow).where(
        DocumentPackageRow.id == package_id,
        DocumentPackageRow.tenant_id == tenant_id,
        DocumentPackageRow.knowledge_base_id == kb_id,
    )
    if for_update:
        # A read lock on an append-only row: it serializes recomputes, updates nothing.
        query = query.with_for_update()
    return session.scalars(query).first()


def package_any_scope(session: Session, package_id: UUID) -> DocumentPackageRow | None:
    return session.get(DocumentPackageRow, package_id)


def members(session: Session, package_id: UUID) -> list[DocumentPackageMemberRow]:
    return list(
        session.scalars(
            select(DocumentPackageMemberRow)
            .where(DocumentPackageMemberRow.package_id == package_id)
            .order_by(
                DocumentPackageMemberRow.added_at, DocumentPackageMemberRow.document_version_id
            )
        )
    )


def packages_for_version(session: Session, scope: Scope, version_id: UUID) -> list[UUID]:
    tenant_id, kb_id = scope
    return sorted(
        set(
            session.scalars(
                select(DocumentPackageMemberRow.package_id).where(
                    DocumentPackageMemberRow.tenant_id == tenant_id,
                    DocumentPackageMemberRow.knowledge_base_id == kb_id,
                    DocumentPackageMemberRow.document_version_id == version_id,
                )
            )
        ),
        key=str,
    )


def packages_for_artifact(session: Session, scope: Scope, artifact_id: UUID) -> list[UUID]:
    tenant_id, kb_id = scope
    return sorted(
        set(
            session.scalars(
                select(DocumentPackageMemberRow.package_id).where(
                    DocumentPackageMemberRow.tenant_id == tenant_id,
                    DocumentPackageMemberRow.knowledge_base_id == kb_id,
                    DocumentPackageMemberRow.artifact_id == artifact_id,
                )
            )
        ),
        key=str,
    )


def latest_result(session: Session, package_id: UUID) -> PackageCompletenessResultRow | None:
    return session.scalars(
        select(PackageCompletenessResultRow)
        .where(PackageCompletenessResultRow.package_id == package_id)
        .order_by(PackageCompletenessResultRow.sequence.desc())
        .limit(1)
    ).first()


def result_at(
    session: Session, package_id: UUID, sequence: int
) -> PackageCompletenessResultRow | None:
    return session.scalars(
        select(PackageCompletenessResultRow).where(
            PackageCompletenessResultRow.package_id == package_id,
            PackageCompletenessResultRow.sequence == sequence,
        )
    ).first()


def result_count(session: Session, package_id: UUID) -> int:
    return int(
        session.scalar(
            select(func.count())
            .select_from(PackageCompletenessResultRow)
            .where(PackageCompletenessResultRow.package_id == package_id)
        )
        or 0
    )


def now(session: Session) -> datetime:
    """The database clock, so recorded times order with the rows they describe."""
    if session.get_bind().dialect.name == "postgresql":
        return session.scalar(select(func.clock_timestamp()))  # type: ignore[return-value]
    from datetime import UTC

    return datetime.now(UTC)


__all__ = [
    "ActiveRelease",
    "ProfileRecord",
    "Scope",
    "active_release",
    "classification_chain",
    "classification_matches_artifact",
    "current_classification",
    "latest_job_mode",
    "latest_result",
    "latest_run_status",
    "member_classification",
    "members",
    "now",
    "package",
    "package_any_scope",
    "packages_for_artifact",
    "packages_for_version",
    "profile_by_row",
    "release_codes",
    "release_profiles",
    "release_ref",
    "result_count",
    "selection",
    "selection_binding",
    "selections_for_artifact",
    "typed_assertions",
    "versions_for_artifact",
]
