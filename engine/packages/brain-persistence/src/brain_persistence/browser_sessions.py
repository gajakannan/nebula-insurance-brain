"""Server-side browser sessions, single-use login attempts and session events (F0021).

ADR-0082 D3, D5-D7. The cookie value, CSRF secret, PKCE verifier, state and nonce are never
stored in clear: only SHA-256 digests and AES-256-GCM ciphertext. Every state change is a
conditional UPDATE so it is safe across workers; renewal and logout serialize on the session
row lock in their own short transaction.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, cast

from brain_security.bff.token_crypto import DecryptionError, TokenCipher
from sqlalchemy import CursorResult, delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from brain_persistence.browser_session_models import (
    BrowserLoginAttemptRow,
    BrowserSessionRow,
    SessionEventRow,
)

ATTEMPT_LIFETIME = timedelta(minutes=10)
ATTEMPT_RETENTION = timedelta(hours=1)  # expired attempts are kept this long, then purged
IDLE_LIMIT = timedelta(minutes=30)  # operator decision D1; mirrored by the migration CHECK
ABSOLUTE_LIMIT = timedelta(hours=8)
TOUCH_INTERVAL = timedelta(seconds=30)
END_SESSION_WINDOW = timedelta(minutes=2)
RENEWAL_LOCK_TIMEOUT_MS = 15_000

EndReason = Literal[
    "logout",
    "idle_timeout",
    "absolute_timeout",
    "renewal_failed",
    "replaced",
    "principal_changed",
    "principal_disabled",
    "principal_mismatch",
]
# ADR-0082 D5 step 3 (ARCH-02): these end reasons answer `401 session_expired`; every other
# ending, and an unknown digest, answers `401 unauthenticated`.
EXPIRED_END_REASONS: frozenset[str] = frozenset(
    {"idle_timeout", "absolute_timeout", "renewal_failed"}
)

_END_EVENT: dict[str, str] = {
    "idle_timeout": "ended_idle",
    "absolute_timeout": "ended_absolute",
    "renewal_failed": "renewal_failed",
    "replaced": "session_replaced",
    "principal_changed": "ended_principal_changed",
    "principal_disabled": "ended_principal_disabled",
    "principal_mismatch": "ended_principal_mismatch",
}


def digest(value: str | bytes) -> bytes:
    raw = value.encode("utf-8") if isinstance(value, str) else value
    return hashlib.sha256(raw).digest()


def new_secret() -> str:
    """256 random bits, URL-safe, no padding."""
    return secrets.token_urlsafe(32)


def _now() -> datetime:
    return datetime.now(UTC)


class LockTimeoutError(Exception):
    """The renewal row lock was not acquired in time; the caller answers 503, never 401."""


@dataclass(frozen=True, slots=True)
class SessionRecord:
    id: uuid.UUID
    principal_id: uuid.UUID
    issuer: str
    subject: str
    display_name: str | None
    created_at: datetime
    last_activity_at: datetime
    idle_expires_at: datetime
    absolute_expires_at: datetime
    access_expires_at: datetime | None
    key_id: str | None
    renewal_count: int
    active_tenant_id: uuid.UUID | None
    active_knowledge_base_id: uuid.UUID | None
    ended_at: datetime | None
    end_reason: str | None
    end_session_outcome: str | None
    token_ciphertext: bytes | None = field(default=None, repr=False)
    csrf_ciphertext: bytes | None = field(default=None, repr=False)
    csrf_digest: bytes = field(default=b"", repr=False)

    @property
    def is_live(self) -> bool:
        return self.ended_at is None


def _record(row: BrowserSessionRow) -> SessionRecord:
    return SessionRecord(
        id=row.id,
        principal_id=row.principal_id,
        issuer=row.issuer,
        subject=row.subject,
        display_name=row.display_name,
        created_at=row.created_at,
        last_activity_at=row.last_activity_at,
        idle_expires_at=row.idle_expires_at,
        absolute_expires_at=row.absolute_expires_at,
        access_expires_at=row.access_expires_at,
        key_id=row.key_id,
        renewal_count=row.renewal_count,
        active_tenant_id=row.active_tenant_id,
        active_knowledge_base_id=row.active_knowledge_base_id,
        ended_at=row.ended_at,
        end_reason=row.end_reason,
        end_session_outcome=row.end_session_outcome,
        token_ciphertext=row.token_ciphertext,
        csrf_ciphertext=row.csrf_ciphertext,
        csrf_digest=row.csrf_digest,
    )


@dataclass(frozen=True, slots=True)
class MembershipView:
    id: uuid.UUID
    tenant_id: uuid.UUID
    knowledge_base_id: uuid.UUID
    role: str
    grant_revision: int
    tenant_name: str | None
    knowledge_base_name: str | None


@dataclass(frozen=True, slots=True)
class LoginAttemptStart:
    state: str
    binding: str
    nonce: str
    code_verifier: str


@dataclass(frozen=True, slots=True)
class ConsumedAttempt:
    code_verifier: str
    nonce_digest: bytes
    mode: str
    reauth_ref: str | None
    return_to: str
    prompt_login: bool


AttemptFailure = Literal["state_invalid", "binding_mismatch"]


@dataclass(frozen=True, slots=True)
class CreatedSession:
    session_id: uuid.UUID
    cookie_value: str
    csrf_token: str
    replaced_session_id: uuid.UUID | None = None


class BrowserSessionStore:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        cipher: TokenCipher,
    ) -> None:
        self._factory = session_factory
        self._cipher = cipher

    # ---- login attempts (S0001) -------------------------------------------------------

    async def start_attempt(
        self,
        *,
        mode: Literal["redirect", "popup"],
        return_to: str,
        reauth_ref: str | None = None,
        prompt_login: bool = False,
        now: datetime | None = None,
    ) -> LoginAttemptStart:
        started = LoginAttemptStart(new_secret(), new_secret(), new_secret(), new_secret())
        created = now or _now()
        attempt_id = uuid.uuid4()
        ciphertext, key_id = self._cipher.encrypt(
            started.code_verifier.encode("ascii"), row_id=attempt_id, purpose="pkce"
        )
        async with self._factory() as session:
            session.add(
                BrowserLoginAttemptRow(
                    id=attempt_id,
                    state_digest=digest(started.state),
                    binding_digest=digest(started.binding),
                    nonce_digest=digest(started.nonce),
                    code_verifier_ciphertext=ciphertext,
                    key_id=key_id,
                    mode=mode,
                    reauth_ref=reauth_ref,
                    return_to=return_to,
                    prompt_login=prompt_login,
                    created_at=created,
                    expires_at=created + ATTEMPT_LIFETIME,
                )
            )
            # `/auth/login` is open to anyone, so its rows must not accumulate: remove a bounded
            # batch of attempts that expired more than an hour ago (indexed on `expires_at`).
            await session.execute(
                delete(BrowserLoginAttemptRow).where(
                    BrowserLoginAttemptRow.id.in_(
                        select(BrowserLoginAttemptRow.id)
                        .where(BrowserLoginAttemptRow.expires_at < created - ATTEMPT_RETENTION)
                        .limit(100)
                    )
                )
            )
            await session.commit()
        return started

    async def consume_attempt(
        self, *, state: str | None, binding: str | None, now: datetime | None = None
    ) -> ConsumedAttempt | AttemptFailure:
        """Single use across workers: one conditional UPDATE … RETURNING. A state is spent
        even when the binding then fails, so a guessed state cannot be retried."""
        if not state:
            return "state_invalid"
        moment = now or _now()
        async with self._factory() as session:
            row = (
                await session.execute(
                    update(BrowserLoginAttemptRow)
                    .where(
                        BrowserLoginAttemptRow.state_digest == digest(state),
                        BrowserLoginAttemptRow.consumed_at.is_(None),
                        BrowserLoginAttemptRow.expires_at > moment,
                    )
                    .values(consumed_at=moment)
                    .returning(BrowserLoginAttemptRow)
                )
            ).scalar_one_or_none()
            await session.commit()
        if row is None:
            return "state_invalid"
        if not binding or not hmac.compare_digest(row.binding_digest, digest(binding)):
            return "binding_mismatch"
        try:
            verifier = self._cipher.decrypt(
                row.code_verifier_ciphertext, row_id=row.id, key_id=row.key_id, purpose="pkce"
            )
        except DecryptionError:
            return "state_invalid"
        return ConsumedAttempt(
            code_verifier=verifier.decode("ascii"),
            nonce_digest=row.nonce_digest,
            mode=row.mode,
            reauth_ref=row.reauth_ref,
            return_to=row.return_to,
            prompt_login=row.prompt_login,
        )

    # ---- sessions (S0001, S0003) ------------------------------------------------------

    async def create_session(
        self,
        *,
        principal_id: uuid.UUID,
        issuer: str,
        subject: str,
        display_name: str | None,
        token_bundle: bytes,
        access_expires_at: datetime,
        previous_cookie_value: str | None = None,
        trace_id: str = "untraced",
        now: datetime | None = None,
    ) -> CreatedSession:
        """Create a session and, in the same transaction, end the browser's previous one
        as `replaced` (same principal) or `principal_changed` (different principal)."""
        moment = now or _now()
        session_id = uuid.uuid4()
        cookie_value, csrf_secret = new_secret(), new_secret()
        token_ct, key_id = self._cipher.encrypt(token_bundle, row_id=session_id, purpose="tokens")
        csrf_ct, _ = self._cipher.encrypt(
            csrf_secret.encode("ascii"), row_id=session_id, purpose="csrf", key_id=key_id
        )
        absolute = moment + ABSOLUTE_LIMIT
        replaced: uuid.UUID | None = None
        async with self._factory() as session:
            if previous_cookie_value:
                old = (
                    await session.execute(
                        select(BrowserSessionRow)
                        .where(
                            BrowserSessionRow.cookie_digest == digest(previous_cookie_value),
                            BrowserSessionRow.ended_at.is_(None),
                        )
                        .with_for_update()
                    )
                ).scalar_one_or_none()
                if old is not None:
                    reason = "replaced" if old.principal_id == principal_id else "principal_changed"
                    await self._end_row(session, old.id, reason, moment, trace_id)
                    replaced = old.id
            session.add(
                BrowserSessionRow(
                    id=session_id,
                    cookie_digest=digest(cookie_value),
                    principal_id=principal_id,
                    issuer=issuer,
                    subject=subject,
                    display_name=display_name,
                    created_at=moment,
                    last_activity_at=moment,
                    idle_expires_at=min(moment + IDLE_LIMIT, absolute),
                    absolute_expires_at=absolute,
                    access_expires_at=access_expires_at,
                    token_ciphertext=token_ct,
                    key_id=key_id,
                    renewal_count=0,
                    csrf_digest=digest(csrf_secret),
                    csrf_ciphertext=csrf_ct,
                )
            )
            await session.flush()
            session.add(_event(session_id, principal_id, "session_created", trace_id, moment, {}))
            await session.commit()
        return CreatedSession(session_id, cookie_value, csrf_secret, replaced)

    async def lookup(
        self, cookie_value: str, *, now: datetime | None = None, trace_id: str = "untraced"
    ) -> SessionRecord | None:
        """Find the session by cookie digest and enforce the idle and absolute limits
        (ADR-0082 D6): a live session past a limit is ended here, as `idle_timeout` or
        `absolute_timeout`, and returned ended so the caller answers `session_expired`."""
        moment = now or _now()
        async with self._factory() as session:
            row = (
                await session.execute(
                    select(BrowserSessionRow).where(
                        BrowserSessionRow.cookie_digest == digest(cookie_value)
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            if row.ended_at is None:
                reason: EndReason | None = None
                if moment >= row.absolute_expires_at:
                    reason = "absolute_timeout"
                elif moment >= row.idle_expires_at:
                    reason = "idle_timeout"
                if reason is not None:
                    await self._end_row(session, row.id, reason, moment, trace_id)
                    await session.commit()
                    row = (
                        await session.execute(
                            select(BrowserSessionRow).where(BrowserSessionRow.id == row.id)
                        )
                    ).scalar_one()
            return _record(row)

    async def get(self, session_id: uuid.UUID) -> SessionRecord | None:
        async with self._factory() as session:
            row = await session.get(BrowserSessionRow, session_id)
            return _record(row) if row else None

    async def touch(self, session_id: uuid.UUID, *, now: datetime | None = None) -> bool:
        """Extend the idle deadline, at most once every 30 s; the absolute limit is never
        extended. Returns whether a row changed."""
        moment = now or _now()
        async with self._factory() as session:
            result = await session.execute(
                update(BrowserSessionRow)
                .where(
                    BrowserSessionRow.id == session_id,
                    BrowserSessionRow.ended_at.is_(None),
                    BrowserSessionRow.last_activity_at <= moment - TOUCH_INTERVAL,
                )
                .values(
                    last_activity_at=moment,
                    idle_expires_at=func.least(
                        moment + IDLE_LIMIT, BrowserSessionRow.absolute_expires_at
                    ),
                )
            )
            await session.commit()
            return bool(cast(CursorResult[Any], result).rowcount)

    async def end(
        self,
        session_id: uuid.UUID,
        reason: EndReason,
        *,
        now: datetime | None = None,
        trace_id: str = "untraced",
        event_type: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> bool:
        async with self._factory() as session:
            ended = await self._end_row(
                session, session_id, reason, now or _now(), trace_id, event_type, payload
            )
            await session.commit()
            return ended

    async def _end_row(
        self,
        session: AsyncSession,
        session_id: uuid.UUID,
        reason: str,
        moment: datetime,
        trace_id: str,
        event_type: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> bool:
        """Conditional on `ended_at IS NULL`, so concurrent endings write one row and one event.
        An ended session holds no tokens and no CSRF secret (migration CHECKs)."""
        principal_id = (
            await session.execute(
                update(BrowserSessionRow)
                .where(BrowserSessionRow.id == session_id, BrowserSessionRow.ended_at.is_(None))
                .values(
                    ended_at=moment,
                    end_reason=reason,
                    token_ciphertext=None,
                    key_id=None,
                    csrf_ciphertext=None,
                    access_expires_at=None,
                )
                .returning(BrowserSessionRow.principal_id)
            )
        ).scalar_one_or_none()
        if principal_id is None:
            return False
        kind = event_type or _END_EVENT.get(reason)
        if kind is None:
            raise ValueError(f"end reason {reason!r} needs an explicit event_type and payload")
        session.add(_event(session_id, principal_id, kind, trace_id, moment, payload or {}))
        return True

    # ---- CSRF (S0002, S0006) ----------------------------------------------------------

    def csrf_token(self, record: SessionRecord) -> str | None:
        """The same token on every read of one live session, from any worker."""
        if record.csrf_ciphertext is None or record.key_id is None:
            return None
        try:
            return self._cipher.decrypt(
                record.csrf_ciphertext, row_id=record.id, key_id=record.key_id, purpose="csrf"
            ).decode("ascii")
        except DecryptionError:
            return None

    def access_token(self, record: SessionRecord) -> str | None:
        """The session's current access token, or None when it holds none or cannot be read."""
        if record.token_ciphertext is None or record.key_id is None:
            return None
        try:
            bundle = json.loads(
                self._cipher.decrypt(
                    record.token_ciphertext,
                    row_id=record.id,
                    key_id=record.key_id,
                    purpose="tokens",
                )
            )
        except (DecryptionError, ValueError):
            return None
        token = bundle.get("access_token") if isinstance(bundle, dict) else None
        return token if isinstance(token, str) and token else None

    @staticmethod
    def verify_csrf(record: SessionRecord, presented: str | None) -> bool:
        if not presented or not record.csrf_digest:
            return False
        return hmac.compare_digest(record.csrf_digest, digest(presented))

    # ---- renewal lock (S0003) ---------------------------------------------------------

    @asynccontextmanager
    async def renewal_lock(self, session_id: uuid.UUID) -> AsyncIterator[LockedSession]:
        """Separate short transaction holding `SELECT … FOR UPDATE` on the live row. The
        holder re-reads state after acquiring it; a waiter that finds the session ended sees
        `record.ended_at` and its `end_reason`. A lock timeout raises `LockTimeoutError`."""
        async with self._factory() as session:
            await session.execute(
                text("SELECT set_config('lock_timeout', :ms, true)"),
                {"ms": f"{int(RENEWAL_LOCK_TIMEOUT_MS)}ms"},
            )
            try:
                row = (
                    await session.execute(
                        select(BrowserSessionRow)
                        .where(BrowserSessionRow.id == session_id)
                        .with_for_update()
                        .execution_options(populate_existing=True)
                    )
                ).scalar_one_or_none()
            except Exception as exc:  # asyncpg LockNotAvailableError
                if "lock timeout" in str(exc).lower() or "55P03" in str(exc):
                    raise LockTimeoutError from exc
                raise
            locked = LockedSession(self, session, row)
            try:
                yield locked
            except BaseException:
                await session.rollback()
                raise
            await session.commit()

    # ---- memberships and the active knowledge base (S0006) ----------------------------

    async def memberships(
        self, principal_id: uuid.UUID, *, now: datetime | None = None
    ) -> list[MembershipView]:
        """The principal's current (unrevoked, in-window) memberships with display names."""
        moment = now or _now()
        async with self._factory() as session:
            rows = (
                await session.execute(
                    text(
                        "SELECT m.id, m.tenant_id, m.knowledge_base_id, m.role, m.grant_revision, "
                        "t.display_name, kb.display_name FROM membership m "
                        "JOIN tenant t ON t.id = m.tenant_id "
                        "JOIN knowledge_base kb ON kb.id = m.knowledge_base_id "
                        "WHERE m.principal_id = :p AND m.revoked_at IS NULL "
                        "AND m.valid_from <= :now "
                        "AND (m.expires_at IS NULL OR m.expires_at > :now) "
                        "ORDER BY m.tenant_id, m.knowledge_base_id, m.id"
                    ),
                    {"p": principal_id, "now": moment},
                )
            ).all()
        return [MembershipView(*row) for row in rows]

    async def set_active_knowledge_base(
        self,
        record: SessionRecord,
        target: tuple[uuid.UUID, uuid.UUID] | None,
        *,
        trace_id: str = "untraced",
        now: datetime | None = None,
    ) -> bool:
        """Store the session's active knowledge base (a preference, never authority). Records
        `active_knowledge_base_changed` only when the value changes."""
        tenant_id, kb_id = target if target else (None, None)
        if (record.active_tenant_id, record.active_knowledge_base_id) == (tenant_id, kb_id):
            return False
        async with self._factory() as session:
            changed = (
                await session.execute(
                    update(BrowserSessionRow)
                    .where(BrowserSessionRow.id == record.id, BrowserSessionRow.ended_at.is_(None))
                    .values(active_tenant_id=tenant_id, active_knowledge_base_id=kb_id)
                    .returning(BrowserSessionRow.id)
                )
            ).scalar_one_or_none()
            if changed is not None:
                session.add(
                    _event(
                        record.id,
                        record.principal_id,
                        "active_knowledge_base_changed",
                        trace_id,
                        now or _now(),
                        {
                            "tenant_id": str(tenant_id) if tenant_id else None,
                            "knowledge_base_id": str(kb_id) if kb_id else None,
                        },
                    )
                )
            await session.commit()
            return changed is not None

    # ---- events -----------------------------------------------------------------------

    async def record_event(
        self,
        session_id: uuid.UUID,
        principal_id: uuid.UUID,
        event_type: str,
        *,
        trace_id: str = "untraced",
        payload: dict[str, Any] | None = None,
        now: datetime | None = None,
    ) -> None:
        async with self._factory() as session:
            session.add(
                _event(session_id, principal_id, event_type, trace_id, now or _now(), payload or {})
            )
            await session.commit()

    # ---- end-session (S0005) ----------------------------------------------------------

    async def begin_end_session(
        self, session_id: uuid.UUID, *, now: datetime | None = None
    ) -> str | None:
        """Store the digest of a fresh end-session token and mark `pending`; returns the token,
        which the logout response sets as the `__Host-nebula_logout` cookie (ADR-0082 D7).
        Valid on an ended session (logout ends it first). Returns None when an end-session was
        already started for this session (a double submit), so only one cookie is ever bound."""
        state = new_secret()
        async with self._factory() as session:
            started = (
                await session.execute(
                    update(BrowserSessionRow)
                    .where(
                        BrowserSessionRow.id == session_id,
                        BrowserSessionRow.ended_at.is_not(None),
                        BrowserSessionRow.end_session_outcome.is_(None),
                    )
                    .values(
                        end_session_state_digest=digest(state),
                        end_session_requested_at=now or _now(),
                        end_session_outcome="pending",
                    )
                    .returning(BrowserSessionRow.id)
                )
            ).scalar_one_or_none()
            await session.commit()
        return state if started is not None else None

    async def mark_end_session_failed(
        self, session_id: uuid.UUID, *, now: datetime | None = None
    ) -> None:
        """No end-session endpoint: outcome is `failed` from the start."""
        moment = now or _now()
        async with self._factory() as session:
            await session.execute(
                update(BrowserSessionRow)
                .where(
                    BrowserSessionRow.id == session_id,
                    BrowserSessionRow.ended_at.is_not(None),
                    BrowserSessionRow.end_session_outcome.is_(None),
                )
                .values(
                    end_session_requested_at=moment,
                    end_session_outcome="failed",
                    end_session_outcome_at=moment,
                )
            )
            await session.commit()

    async def complete_end_session(
        self,
        state: str | None,
        *,
        error: bool = False,
        now: datetime | None = None,
        trace_id: str = "untraced",
    ) -> Literal["completed", "failed", "unconfirmed"] | None:
        """Single use, bound by the logout cookie value. Within 2 minutes → `completed`; an
        `error` flag → `failed` (kept at store level, unused by the return route);
        later → `unconfirmed`. Returns None for an unknown or already-resolved state."""
        if not state:
            return None
        moment = now or _now()
        outcome = _end_session_outcome_sql(error, moment)
        async with self._factory() as session:
            row = (
                await session.execute(
                    update(BrowserSessionRow)
                    .where(
                        BrowserSessionRow.end_session_state_digest == digest(state),
                        BrowserSessionRow.end_session_outcome == "pending",
                    )
                    .values(end_session_outcome=outcome, end_session_outcome_at=moment)
                    .returning(
                        BrowserSessionRow.id,
                        BrowserSessionRow.principal_id,
                        BrowserSessionRow.end_session_outcome,
                        BrowserSessionRow.end_session_requested_at,
                    )
                )
            ).one_or_none()
            if row is None:
                await session.commit()
                return None
            session.add(
                _event(
                    row.id,
                    row.principal_id,
                    f"end_session_{row.end_session_outcome}",
                    trace_id,
                    moment,
                    {"requested_at": row.end_session_requested_at.isoformat()},
                )
            )
            await session.commit()
            return row.end_session_outcome

    async def sweep_unconfirmed(
        self, *, now: datetime | None = None, limit: int = 100, trace_id: str = "untraced"
    ) -> int:
        """Mark logouts whose end-session never returned `unconfirmed` after 2 minutes
        (`FOR UPDATE SKIP LOCKED`, so workers never double-write)."""
        moment = now or _now()
        async with self._factory() as session:
            ids = (
                (
                    await session.execute(
                        select(BrowserSessionRow.id)
                        .where(
                            BrowserSessionRow.end_session_outcome == "pending",
                            BrowserSessionRow.end_session_requested_at
                            < moment - END_SESSION_WINDOW,
                        )
                        .order_by(BrowserSessionRow.end_session_requested_at)
                        .limit(limit)
                        .with_for_update(skip_locked=True)
                    )
                )
                .scalars()
                .all()
            )
            if not ids:
                await session.commit()
                return 0
            rows = (
                await session.execute(
                    update(BrowserSessionRow)
                    .where(BrowserSessionRow.id.in_(ids))
                    .values(end_session_outcome="unconfirmed", end_session_outcome_at=moment)
                    .returning(
                        BrowserSessionRow.id,
                        BrowserSessionRow.principal_id,
                        BrowserSessionRow.end_session_requested_at,
                    )
                )
            ).all()
            for row in rows:
                session.add(
                    _event(
                        row.id,
                        row.principal_id,
                        "end_session_unconfirmed",
                        trace_id,
                        moment,
                        {"requested_at": row.end_session_requested_at.isoformat()},
                    )
                )
            await session.commit()
            return len(rows)


def _end_session_outcome_sql(error: bool, moment: datetime) -> Any:
    from sqlalchemy import case, literal

    if error:
        return literal("failed")
    return case(
        (
            moment <= BrowserSessionRow.end_session_requested_at + END_SESSION_WINDOW,
            literal("completed"),
        ),
        else_=literal("unconfirmed"),
    )


class LockedSession:
    """The row held `FOR UPDATE` inside `renewal_lock`; changes commit with the lock."""

    def __init__(
        self, store: BrowserSessionStore, session: AsyncSession, row: BrowserSessionRow | None
    ) -> None:
        self._store = store
        self._session = session
        self._row = row

    @property
    def record(self) -> SessionRecord | None:
        return _record(self._row) if self._row is not None else None

    def decrypt_tokens(self) -> bytes | None:
        row = self._row
        if row is None or row.token_ciphertext is None or row.key_id is None:
            return None
        return self._store._cipher.decrypt(
            row.token_ciphertext, row_id=row.id, key_id=row.key_id, purpose="tokens"
        )

    def store_tokens(
        self,
        token_bundle: bytes,
        access_expires_at: datetime,
        *,
        trace_id: str = "untraced",
        now: datetime | None = None,
    ) -> None:
        """Atomically replace the token bundle and re-encrypt the CSRF secret under the same
        (active) key; the CSRF value does not change. Counts one renewal and records it."""
        row = self._row
        if row is None or row.ended_at is not None or row.csrf_ciphertext is None:
            raise ValueError("only a live session can store renewed tokens")
        cipher = self._store._cipher
        csrf = cipher.decrypt(
            row.csrf_ciphertext, row_id=row.id, key_id=row.key_id or "", purpose="csrf"
        )
        token_ct, key_id = cipher.encrypt(token_bundle, row_id=row.id, purpose="tokens")
        csrf_ct, _ = cipher.encrypt(csrf, row_id=row.id, purpose="csrf", key_id=key_id)
        row.token_ciphertext, row.key_id, row.csrf_ciphertext = token_ct, key_id, csrf_ct
        row.access_expires_at = access_expires_at
        row.renewal_count += 1
        self._session.add(_event(row.id, row.principal_id, "renewed", trace_id, now or _now(), {}))

    def record_event(
        self,
        event_type: str,
        *,
        trace_id: str = "untraced",
        payload: dict[str, Any] | None = None,
        now: datetime | None = None,
    ) -> None:
        """An event in the lock's own transaction. Writing it on another connection would wait
        for this row lock (the event's foreign key) and never return."""
        row = self._row
        if row is None:
            raise ValueError("no session row is locked")
        self._session.add(
            _event(row.id, row.principal_id, event_type, trace_id, now or _now(), payload or {})
        )

    async def end(
        self,
        reason: EndReason,
        *,
        now: datetime | None = None,
        trace_id: str = "untraced",
        event_type: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> bool:
        row = self._row
        if row is None:
            return False
        ended = await self._store._end_row(
            self._session, row.id, reason, now or _now(), trace_id, event_type, payload
        )
        await self._session.flush()
        await self._session.refresh(row)
        return ended


def _event(
    session_id: uuid.UUID,
    principal_id: uuid.UUID,
    event_type: str,
    trace_id: str,
    occurred_at: datetime,
    payload: dict[str, Any],
) -> SessionEventRow:
    return SessionEventRow(
        event_id=uuid.uuid4(),
        occurred_at=occurred_at,
        session_id=session_id,
        principal_id=principal_id,
        event_type=event_type,
        trace_id=trace_id,
        payload=payload,
    )
