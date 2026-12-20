"""Document packages and completeness results (ADR-0085 D5; F0014-S0006).

A package names a policy and term, a package profile of the active release and at
least one member document version (D8). Members are append-only. Every recompute
locks the package row first, then reads the latest sequence, so recomputes in the
importer, correction and command transactions serialize per package. A result is
written only when its inputs digest differs from the latest result.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID, uuid4

from brain_persistence.document_models import (
    DocumentPackageMemberRow,
    DocumentPackageRow,
    PackageCompletenessResultRow,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from brain_documents import store
from brain_documents.classification import parse_scoped
from brain_documents.completeness import (
    DECLARATIONS,
    EDITION_PREDICATE,
    FORM_PREDICATE,
    TRIGGER_PREDICATE,
    Member,
    evaluate,
)
from brain_documents.errors import DocumentReason, DocumentRefused
from brain_documents.store import ProfileRecord, Scope

CAUSES = frozenset(
    {"declared", "member_added", "run_imported", "classification_corrected", "recompute"}
)
# `authorize(artifact_ids)` raises unless every artifact is allowed (authority.require_all).
Authorize = Callable[[Sequence[UUID]], None]


@dataclass(frozen=True, slots=True)
class Recorded:
    package_id: UUID
    result: PackageCompletenessResultRow | None


def identifier_key(identifier: dict[str, Any]) -> str:
    return "|".join(
        (identifier["scheme"], identifier["identifier_type"], identifier["normalized_value"])
    )


def _allowed_kinds(profile: ProfileRecord) -> set[str]:
    kinds: set[str] = set()
    for component in profile.normalized["expected_components"]:
        value = component["document_kind"]
        kinds.update([value] if isinstance(value, str) else value)
        for source in ("trigger_source", "schedule_source"):
            if source in component:
                kinds.add(component[source]["member_kind"])
    return kinds


def _resolve_member(session: Session, scope: Scope, artifact_id: UUID) -> UUID:
    versions = store.versions_for_artifact(session, scope, artifact_id)
    if len(versions) != 1:
        # Not declared in this tenant/KB (or ambiguous): never reveal which.
        raise DocumentRefused(
            DocumentReason.MEMBER_SCOPE_INVALID,
            "member is not a declared document of this knowledge base",
        )
    return versions[0]


def _member_kinds(session: Session, scope: Scope, versions: Sequence[UUID]) -> list[str]:
    kinds = []
    for version_id in versions:
        current = store.current_classification(session, scope, version_id)
        kinds.append(current.document_kind if current is not None else "")
    return kinds


def _members(session: Session, scope: Scope, package_id: UUID) -> list[Member]:
    out = []
    for row in store.members(session, package_id):
        out.append(
            Member(
                artifact_id=row.artifact_id,
                document_version_id=row.document_version_id,
                classification=store.member_classification(session, scope, row.document_version_id),
                latest_run_status=store.latest_run_status(session, scope, row.document_version_id),
                job_mode=store.latest_job_mode(session, scope, row.document_version_id),
            )
        )
    return out


def recompute(
    session: Session,
    scope: Scope,
    package_id: UUID,
    *,
    cause: str,
    cause_classification_id: UUID | None = None,
    at: datetime | None = None,
) -> PackageCompletenessResultRow | None:
    """Evaluate and append a result when the inputs changed; returns the new row or None."""
    if cause not in CAUSES:
        raise ValueError("unknown completeness cause")
    package = store.package(session, scope, package_id, for_update=True)
    if package is None:
        raise DocumentRefused(DocumentReason.PACKAGE_NOT_FOUND, "package not found")
    profile = store.profile_by_row(session, scope, package.package_profile_row_id)
    assert profile is not None  # FK-guaranteed
    members = _members(session, scope, package_id)
    assertions = store.typed_assertions(
        session,
        scope,
        [m.document_version_id for m in members],
        (TRIGGER_PREDICATE, FORM_PREDICATE, EDITION_PREDICATE),
    )
    result = evaluate(profile.normalized, members, assertions, profile_digest=profile.digest)
    latest = store.latest_result(session, package_id)
    if latest is not None and latest.inputs_digest.strip() == result.inputs_digest:
        return None
    row = PackageCompletenessResultRow(
        id=uuid4(),
        package_id=package_id,
        tenant_id=scope[0],
        knowledge_base_id=scope[1],
        sequence=(latest.sequence if latest is not None else 0) + 1,
        state=result.state,
        components=result.components,
        processing=result.processing,
        source_freshness=result.source_freshness,
        inputs_digest=result.inputs_digest,
        cause=cause,
        cause_classification_id=cause_classification_id,
        recorded_at=at or store.now(session),
    )
    session.add(row)
    session.flush()
    return row


def recompute_for_version(
    session: Session, scope: Scope, version_id: UUID, *, cause_classification_id: UUID, at: datetime
) -> list[PackageCompletenessResultRow]:
    """D5 correction hook: every package containing the version, locked in package-ID order."""
    rows = []
    for package_id in store.packages_for_version(session, scope, version_id):
        row = recompute(
            session,
            scope,
            package_id,
            cause="classification_corrected",
            cause_classification_id=cause_classification_id,
            at=at,
        )
        if row is not None:
            rows.append(row)
    return rows


def recompute_for_import(
    session: Session, scope: Scope, version_id: UUID
) -> list[PackageCompletenessResultRow]:
    """Importer hook, after the run's assertions are flushed in the same transaction."""
    rows = []
    for package_id in store.packages_for_version(session, scope, version_id):
        row = recompute(session, scope, package_id, cause="run_imported")
        if row is not None:
            rows.append(row)
    return rows


def _check_declarations(kinds: Sequence[str], existing: int = 0) -> None:
    if kinds.count(DECLARATIONS) + existing > 1:
        raise DocumentRefused(
            DocumentReason.DECLARATIONS_MEMBER_DUPLICATE,
            "a package has at most one declarations member",
        )


def declare(
    session: Session,
    scope: Scope,
    *,
    package_profile: str,
    policy_identifier: str,
    term_start: date,
    term_end: date,
    member_artifacts: Sequence[UUID],
    authorize: Authorize,
    actor_id: UUID,
    attributed_to: UUID | None,
    at: datetime,
) -> Recorded:
    """S0006 AC1/AC7/AC9/AC11. Refusals write nothing; the caller rolls back."""
    if not member_artifacts:
        raise DocumentRefused(
            DocumentReason.PACKAGE_MEMBERS_REQUIRED, "declare at least one member"
        )
    identifier = parse_scoped(policy_identifier, reason=DocumentReason.POLICY_IDENTIFIER_INVALID)
    if term_end <= term_start:
        raise DocumentRefused(DocumentReason.POLICY_TERM_INVALID, "term end must follow term start")
    unique = list(dict.fromkeys(member_artifacts))
    authorize(unique)
    release = store.active_release(session, scope)
    if release is None:
        raise DocumentRefused(DocumentReason.NO_ACTIVE_RELEASE, "no active release")
    profiles = [
        p
        for p in store.release_profiles(session, scope, release.release_id, kind="package")
        if p.profile_id == package_profile
    ]
    if not profiles:
        raise DocumentRefused(
            DocumentReason.PACKAGE_PROFILE_UNKNOWN,
            f"{package_profile} is not a package profile of the active release",
        )
    (profile,) = profiles
    versions = [_resolve_member(session, scope, a) for a in unique]
    kinds = _member_kinds(session, scope, versions)
    allowed = _allowed_kinds(profile)
    for kind in kinds:
        if kind not in allowed:
            raise DocumentRefused(
                DocumentReason.MEMBER_KIND_INVALID,
                f"{kind or 'unclassified'} is not a member kind of {profile.ref}",
            )
    _check_declarations(kinds)
    key = identifier_key(identifier)
    existing = session.scalars(
        select(DocumentPackageRow.id).where(
            DocumentPackageRow.tenant_id == scope[0],
            DocumentPackageRow.knowledge_base_id == scope[1],
            DocumentPackageRow.policy_identifier_key == key,
            DocumentPackageRow.term_start == term_start,
            DocumentPackageRow.term_end == term_end,
        )
    ).first()
    if existing is not None:
        raise DocumentRefused(
            DocumentReason.PACKAGE_EXISTS, f"package {existing} already covers this policy and term"
        )
    package_id = uuid4()
    try:
        with session.begin_nested():
            session.add(
                DocumentPackageRow(
                    id=package_id,
                    tenant_id=scope[0],
                    knowledge_base_id=scope[1],
                    package_profile_row_id=profile.row_id,
                    policy_identifier=identifier,
                    policy_identifier_key=key,
                    term_start=term_start,
                    term_end=term_end,
                    declared_by=actor_id,
                    attributed_to=attributed_to,
                    created_at=at,
                )
            )
            session.flush()
            for artifact_id, version_id in zip(unique, versions, strict=True):
                session.add(
                    DocumentPackageMemberRow(
                        package_id=package_id,
                        tenant_id=scope[0],
                        knowledge_base_id=scope[1],
                        artifact_id=artifact_id,
                        document_version_id=version_id,
                        added_by=actor_id,
                        added_at=at,
                    )
                )
            session.flush()
    except IntegrityError:
        raise DocumentRefused(
            DocumentReason.PACKAGE_EXISTS, "a package already covers this policy and term"
        ) from None
    return Recorded(package_id, recompute(session, scope, package_id, cause="declared", at=at))


def add_member(
    session: Session,
    scope: Scope,
    *,
    package_id: UUID,
    artifact_id: UUID,
    authorize: Authorize,
    actor_id: UUID,
    at: datetime,
) -> Recorded:
    """S0006 AC5/AC9: a duplicate document version is a no-op; a second declarations
    member is refused under the package lock."""
    package = store.package(session, scope, package_id, for_update=True)
    if package is None:
        raise DocumentRefused(DocumentReason.PACKAGE_NOT_FOUND, "package not found")
    current = store.members(session, package_id)
    authorize([*dict.fromkeys([*(m.artifact_id for m in current), artifact_id])])
    version_id = _resolve_member(session, scope, artifact_id)
    if any(m.document_version_id == version_id for m in current):
        return Recorded(package_id, None)
    profile = store.profile_by_row(session, scope, package.package_profile_row_id)
    assert profile is not None
    (kind,) = _member_kinds(session, scope, [version_id])
    if kind not in _allowed_kinds(profile):
        raise DocumentRefused(
            DocumentReason.MEMBER_KIND_INVALID,
            f"{kind or 'unclassified'} is not a member kind of {profile.ref}",
        )
    existing = _member_kinds(session, scope, [m.document_version_id for m in current])
    _check_declarations([kind], existing.count(DECLARATIONS))
    session.add(
        DocumentPackageMemberRow(
            package_id=package_id,
            tenant_id=scope[0],
            knowledge_base_id=scope[1],
            artifact_id=artifact_id,
            document_version_id=version_id,
            added_by=actor_id,
            added_at=at,
        )
    )
    session.flush()
    return Recorded(package_id, recompute(session, scope, package_id, cause="member_added", at=at))


def recompute_command(
    session: Session, scope: Scope, *, package_id: UUID, authorize: Authorize, at: datetime
) -> Recorded:
    """`--recompute-package`: `ingest` on every member through require_all, then recompute."""
    package = store.package(session, scope, package_id, for_update=True)
    if package is None:
        raise DocumentRefused(DocumentReason.PACKAGE_NOT_FOUND, "package not found")
    authorize([m.artifact_id for m in store.members(session, package_id)])
    return Recorded(package_id, recompute(session, scope, package_id, cause="recompute", at=at))


__all__ = [
    "CAUSES",
    "Recorded",
    "add_member",
    "declare",
    "identifier_key",
    "recompute",
    "recompute_command",
    "recompute_for_import",
    "recompute_for_version",
]
