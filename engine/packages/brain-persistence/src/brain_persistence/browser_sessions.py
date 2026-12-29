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
from typing import Any, Literal

from brain_security.bff.token_crypto import DecryptionError, TokenCipher
from sqlalchemy import Integer, Interval, LargeBinary, Text, Uuid, select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from brain_persistence import guarded
from brain_persistence.browser_session_models import BrowserLoginAttemptRow, BrowserSessionRow

ATTEMPT_LIFETIME = timedelta(minutes=10)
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

    async def _call(self, name: str, **parameters: Any) -> Any:
        """One guard function in its own transaction. The issuer login has no table access."""
        async with self._factory() as session:
            result = await session.scalar(*guarded.call(name, **parameters))
            await session.commit()
        return result

    async def _row(self, model: Any, name: str, **parameters: Any) -> Any:
        statement, values = guarded.call(name, **parameters)
        async with self._factory() as session:
            row = (
                await session.execute(select(model).from_statement(statement), values)
            ).scalar_one_or_none()
            await session.commit()
        return row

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
        # `/auth/login` is open to anyone, so its rows must not accumulate: the function also
        # removes a bounded batch of attempts that expired more than an hour ago.
        await self._call(
            "start_login_attempt",
            id=attempt_id,
            state=digest(started.state),
            binding=digest(started.binding),
            nonce=digest(started.nonce),
            verifier=ciphertext,
            key=key_id,
            mode=mode,
            reauth=(reauth_ref, Text),
            return_to=return_to,
            prompt=prompt_login,
            created=created,
            expires=created + ATTEMPT_LIFETIME,
        )
        return started

    async def consume_attempt(
        self, *, state: str | None, binding: str | None, now: datetime | None = None
    ) -> ConsumedAttempt | AttemptFailure:
        """Single use across workers: one conditional UPDATE … RETURNING. A state is spent
        even when the binding then fails, so a guessed state cannot be retried."""
        if not state:
            return "state_invalid"
        moment = now or _now()
        row = await self._row(
            BrowserLoginAttemptRow, "consume_login_attempt", state=digest(state), now=moment
        )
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
        replaced = await self._call(
            "create_session",
            id=session_id,
            cookie=digest(cookie_value),
            principal=principal_id,
            issuer=issuer,
            subject=subject,
            display_name=(display_name, Text),
            tokens=token_ct,
            key=key_id,
            csrf_digest=digest(csrf_secret),
            csrf=csrf_ct,
            created=moment,
            idle=min(moment + IDLE_LIMIT, absolute),
            absolute=absolute,
            access=access_expires_at,
            previous=(
                digest(previous_cookie_value) if previous_cookie_value else None,
                LargeBinary,
            ),
            trace=trace_id,
        )
        return CreatedSession(session_id, cookie_value, csrf_secret, replaced)

    async def lookup(
        self, cookie_value: str, *, now: datetime | None = None, trace_id: str = "untraced"
    ) -> SessionRecord | None:
        """Find the session by cookie digest and enforce the idle and absolute limits
        (ADR-0082 D6): a live session past a limit is ended here, as `idle_timeout` or
        `absolute_timeout`, and returned ended so the caller answers `session_expired`."""
        row = await self._row(
            BrowserSessionRow,
            "find_session",
            cookie=digest(cookie_value),
            now=now or _now(),
            trace=trace_id,
        )
        return _record(row) if row is not None else None

    async def get(self, session_id: uuid.UUID) -> SessionRecord | None:
        row = await self._row(BrowserSessionRow, "get_session", session=session_id)
        return _record(row) if row is not None else None

    async def touch(self, session_id: uuid.UUID, *, now: datetime | None = None) -> bool:
        """Extend the idle deadline, at most once every 30 s; the absolute limit is never
        extended. Returns whether a row changed."""
        return await self._call(
            "touch_session",
            session=session_id,
            now=now or _now(),
            interval=(TOUCH_INTERVAL, Interval),
            idle=(IDLE_LIMIT, Interval),
        )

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
        kind = event_type or _END_EVENT.get(reason)
        if kind is None:
            raise ValueError(f"end reason {reason!r} needs an explicit event_type and payload")
        return bool(
            await session.scalar(
                *guarded.call(
                    "end_session",
                    session=session_id,
                    reason=reason,
                    type=kind,
                    payload=(payload or {}, JSONB),
                    trace=trace_id,
                    now=moment,
                )
            )
        )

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
                row = await _locked_row(session, session_id)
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
        async with self._factory() as session:
            rows = (
                await session.execute(
                    *guarded.call(
                        "principal_memberships", principal=principal_id, now=now or _now()
                    )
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
        return await self._call(
            "set_active_knowledge_base",
            session=record.id,
            tenant=(tenant_id, Uuid),
            kb=(kb_id, Uuid),
            trace=trace_id,
            now=now or _now(),
        )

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
        await self._call(
            "append_session_event",
            session=session_id,
            type=event_type,
            payload=(payload or {}, JSONB),
            trace=trace_id,
            at=now or _now(),
        )

    # ---- end-session (S0005) ----------------------------------------------------------

    async def begin_end_session(
        self, session_id: uuid.UUID, *, now: datetime | None = None
    ) -> str | None:
        """Store the digest of a fresh end-session token and mark `pending`; returns the token,
        which the logout response sets as the `__Host-nebula_logout` cookie (ADR-0082 D7).
        Valid on an ended session (logout ends it first). Returns None when an end-session was
        already started for this session (a double submit), so only one cookie is ever bound."""
        state = new_secret()
        started = await self._call(
            "begin_end_session", session=session_id, state=digest(state), now=now or _now()
        )
        return state if started else None

    async def mark_end_session_failed(
        self, session_id: uuid.UUID, *, now: datetime | None = None
    ) -> None:
        """No end-session endpoint: outcome is `failed` from the start."""
        await self._call("fail_end_session", session=session_id, now=now or _now())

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
        return await self._call(
            "complete_end_session",
            state=digest(state),
            error=error,
            now=now or _now(),
            window=(END_SESSION_WINDOW, Interval),
            trace=trace_id,
        )

    async def sweep_unconfirmed(
        self, *, now: datetime | None = None, limit: int = 100, trace_id: str = "untraced"
    ) -> int:
        """Mark logouts whose end-session never returned `unconfirmed` after 2 minutes
        (`FOR UPDATE SKIP LOCKED`, so workers never double-write)."""
        return await self._call(
            "sweep_end_sessions",
            now=now or _now(),
            window=(END_SESSION_WINDOW, Interval),
            limit=(limit, Integer),
            trace=trace_id,
        )


async def _locked_row(session: AsyncSession, session_id: uuid.UUID) -> BrowserSessionRow | None:
    """The session row FOR UPDATE until the transaction ends."""
    statement, values = guarded.call("lock_session", session=session_id)
    return (
        await session.execute(
            select(BrowserSessionRow).from_statement(statement),
            values,
            execution_options={"populate_existing": True},
        )
    ).scalar_one_or_none()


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

    async def _reload(self) -> None:
        assert self._row is not None
        self._row = await _locked_row(self._session, self._row.id)

    async def store_tokens(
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
        await self._session.execute(
            *guarded.call(
                "renew_session",
                session=row.id,
                tokens=token_ct,
                key=key_id,
                csrf=csrf_ct,
                access=access_expires_at,
                trace=trace_id,
                now=now or _now(),
            )
        )
        await self._reload()

    async def record_event(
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
        await self._session.execute(
            *guarded.call(
                "append_session_event",
                session=row.id,
                type=event_type,
                payload=(payload or {}, JSONB),
                trace=trace_id,
                at=now or _now(),
            )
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
        await self._reload()
        return ended
