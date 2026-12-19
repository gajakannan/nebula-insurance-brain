"""F0014 append-only document profile rows; migration 0020 owns the database guards.

Owner keys and composite FKs are declared here as well as in the migration so a
`metadata.create_all()` schema (recovery suites) accepts them. The
`knowledge_base(id, tenant_id)` FKs, the append-only triggers, the partial unique
indexes and the deferred member-count trigger exist only in the migration.
"""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    PrimaryKeyConstraint,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from brain_persistence.base import Base
from brain_persistence.models import _JSONVariant

_TSZ = DateTime(timezone=True)


def _owner_fk(columns: list[str], table: str, name: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        [*columns, "tenant_id", "knowledge_base_id"],
        [f"{table}.id", f"{table}.tenant_id", f"{table}.knowledge_base_id"],
        name=name,
    )


class DocumentProfileRow(Base):
    __tablename__ = "document_profile"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "knowledge_base_id",
            "release_id",
            "profile_id",
            name="uq_f0014_profile_release",
        ),
        UniqueConstraint("id", "tenant_id", "knowledge_base_id", name="uq_f0014_profile_owner"),
        _owner_fk(["release_id"], "ontology_release", "fk_f0014_profile_release"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    knowledge_base_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    release_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    profile_id: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    digest: Mapped[str] = mapped_column(Text, nullable=False)
    normalized: Mapped[dict] = mapped_column(_JSONVariant, nullable=False)
    created_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)


class DocumentClassificationRow(Base):
    __tablename__ = "document_classification"
    __table_args__ = (
        UniqueConstraint(
            "id", "tenant_id", "knowledge_base_id", name="uq_f0014_classification_owner"
        ),
        _owner_fk(["release_id"], "ontology_release", "fk_f0014_classification_release"),
        _owner_fk(["supersedes"], "document_classification", "fk_f0014_classification_supersedes"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    knowledge_base_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    artifact_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    document_version_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    document_kind: Mapped[str] = mapped_column(Text, nullable=False)
    line_of_business: Mapped[str | None] = mapped_column(Text, nullable=True)
    form_identifier: Mapped[dict | None] = mapped_column(_JSONVariant, nullable=True)
    form_edition: Mapped[str | None] = mapped_column(Text, nullable=True)
    basis: Mapped[str] = mapped_column(Text, nullable=False)
    release_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    declared_by: Mapped[UUID] = mapped_column(ForeignKey("principal.id"), nullable=False)
    attributed_to: Mapped[UUID | None] = mapped_column(ForeignKey("principal.id"), nullable=True)
    supersedes: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)


class DocumentProfileSelectionRow(Base):
    __tablename__ = "document_profile_selection"
    __table_args__ = (
        UniqueConstraint("id", "tenant_id", "knowledge_base_id", name="uq_f0014_selection_owner"),
        _owner_fk(
            ["classification_id"], "document_classification", "fk_f0014_selection_classification"
        ),
        _owner_fk(["profile_row_id"], "document_profile", "fk_f0014_selection_profile"),
        _owner_fk(["release_id"], "ontology_release", "fk_f0014_selection_release"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    knowledge_base_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    artifact_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    document_version_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    classification_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    release_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    profile_row_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    job_mode: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_modules: Mapped[list] = mapped_column(_JSONVariant, nullable=False)
    extraction_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    extraction_schema_sha256: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)


class DocumentPackageRow(Base):
    __tablename__ = "document_package"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "knowledge_base_id",
            "policy_identifier_key",
            "term_start",
            "term_end",
            name="uq_f0014_package_policy_term",
        ),
        UniqueConstraint("id", "tenant_id", "knowledge_base_id", name="uq_f0014_package_owner"),
        _owner_fk(["package_profile_row_id"], "document_profile", "fk_f0014_package_profile"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    knowledge_base_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    package_profile_row_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    policy_identifier: Mapped[dict] = mapped_column(_JSONVariant, nullable=False)
    policy_identifier_key: Mapped[str] = mapped_column(Text, nullable=False)
    term_start: Mapped[date] = mapped_column(Date, nullable=False)
    term_end: Mapped[date] = mapped_column(Date, nullable=False)
    declared_by: Mapped[UUID] = mapped_column(ForeignKey("principal.id"), nullable=False)
    attributed_to: Mapped[UUID | None] = mapped_column(ForeignKey("principal.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)


class DocumentPackageMemberRow(Base):
    __tablename__ = "document_package_member"
    __table_args__ = (
        PrimaryKeyConstraint("package_id", "document_version_id"),
        _owner_fk(["package_id"], "document_package", "fk_f0014_member_package"),
    )

    package_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    knowledge_base_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    artifact_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    document_version_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    added_by: Mapped[UUID] = mapped_column(ForeignKey("principal.id"), nullable=False)
    added_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)


class PackageCompletenessResultRow(Base):
    __tablename__ = "package_completeness_result"
    __table_args__ = (
        UniqueConstraint("package_id", "sequence", name="uq_f0014_result_sequence"),
        _owner_fk(["package_id"], "document_package", "fk_f0014_result_package"),
        _owner_fk(
            ["cause_classification_id"], "document_classification", "fk_f0014_result_classification"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    package_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    knowledge_base_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    sequence: Mapped[int] = mapped_column(BigInteger, nullable=False)
    state: Mapped[str] = mapped_column(Text, nullable=False)
    components: Mapped[list] = mapped_column(_JSONVariant, nullable=False)
    processing: Mapped[list] = mapped_column(_JSONVariant, nullable=False)
    source_freshness: Mapped[datetime | None] = mapped_column(_TSZ, nullable=True)
    inputs_digest: Mapped[str] = mapped_column(Text, nullable=False)
    cause: Mapped[str] = mapped_column(Text, nullable=False)
    cause_classification_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)


__all__ = [
    "DocumentClassificationRow",
    "DocumentPackageMemberRow",
    "DocumentPackageRow",
    "DocumentProfileRow",
    "DocumentProfileSelectionRow",
    "PackageCompletenessResultRow",
]
