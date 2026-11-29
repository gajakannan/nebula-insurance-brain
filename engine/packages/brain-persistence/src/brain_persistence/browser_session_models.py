"""F0021 browser-session rows; migration 0018 owns the CHECKs, triggers and indexes.

Composite owner keys are declared here too so a `metadata.create_all()` schema accepts them.
No cookie value, token, CSRF secret, PKCE verifier, state or nonce is stored in clear: only
SHA-256 digests and AES-256-GCM ciphertext (ADR-0082 D3).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    LargeBinary,
    MetaData,
    PrimaryKeyConstraint,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from brain_persistence.base import Base

_TSZ = DateTime(timezone=True)
_JSON = JSON().with_variant(JSONB(), "postgresql")


# Display names (migration 0018) are read through these Core constructs, never mapped on
# `TenantRow`/`KnowledgeBaseRow`: ORM entities load every mapped column, and migration suites
# seed through them at schema revisions that predate the column.
_names = MetaData()
TENANT_NAMES = Table(
    "tenant", _names, Column("id", Uuid, primary_key=True), Column("display_name", Text)
)
KNOWLEDGE_BASE_NAMES = Table(
    "knowledge_base", _names, Column("id", Uuid, primary_key=True), Column("display_name", Text)
)


class BrowserLoginAttemptRow(Base):
    __tablename__ = "browser_login_attempt"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    state_digest: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, unique=True)
    binding_digest: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    nonce_digest: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    code_verifier_ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    key_id: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(Text, nullable=False)
    reauth_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    return_to: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_login: Mapped[bool] = mapped_column(nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(_TSZ, nullable=True)


class BrowserSessionRow(Base):
    __tablename__ = "browser_session"
    __table_args__ = (
        ForeignKeyConstraint(
            ["active_knowledge_base_id", "active_tenant_id"],
            ["knowledge_base.id", "knowledge_base.tenant_id"],
            name="fk_browser_session_active_kb",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    cookie_digest: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, unique=True)
    principal_id: Mapped[UUID] = mapped_column(ForeignKey("principal.id"), nullable=False)
    issuer: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    idle_expires_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    absolute_expires_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    access_expires_at: Mapped[datetime | None] = mapped_column(_TSZ, nullable=True)
    token_ciphertext: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    key_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    renewal_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    csrf_digest: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    csrf_ciphertext: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    active_tenant_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    active_knowledge_base_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(_TSZ, nullable=True)
    end_session_state_digest: Mapped[bytes | None] = mapped_column(
        LargeBinary, nullable=True, unique=True
    )
    end_session_requested_at: Mapped[datetime | None] = mapped_column(_TSZ, nullable=True)
    end_session_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    end_session_outcome_at: Mapped[datetime | None] = mapped_column(_TSZ, nullable=True)
    end_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class SessionEventRow(Base):
    """Append-only (trigger from migration 0018)."""

    __tablename__ = "session_event"

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("browser_session.id"), nullable=False)
    principal_id: Mapped[UUID] = mapped_column(ForeignKey("principal.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    trace_id: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(_JSON, nullable=False, default=dict)


class CredentialRejectionWindowRow(Base):
    __tablename__ = "credential_rejection_window"
    __table_args__ = (PrimaryKeyConstraint("client_key", "window_start"),)

    client_key: Mapped[str] = mapped_column(Text, nullable=False)
    window_start: Mapped[datetime] = mapped_column(_TSZ, nullable=False)
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False)
