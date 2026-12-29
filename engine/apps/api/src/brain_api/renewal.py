"""Coalesced access-token renewal (F0021-S0003, ADR-0082 D6).

The renewing request takes a row lock on the session, re-reads the expiry, and only then calls
the identity provider, so one burst of requests makes one refresh-token grant across workers.
`invalid_grant`, any other 4xx, or an exhausted retry ends the session as `renewal_failed`.
Renewal never extends the absolute deadline and is not user activity."""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from brain_persistence.browser_sessions import (
    BrowserSessionStore,
    LockTimeoutError,
    SessionRecord,
)
from brain_security.bff.oidc_client import OidcClient, OidcError
from brain_security.verification import CredentialError, CredentialVerifier

from brain_api.errors import ServiceUnavailableError

logger = logging.getLogger(__name__)

RENEWAL_MARGIN = timedelta(seconds=60)
RETRY_DELAY_SECONDS = 0.5
_RETRYABLE = frozenset({"network", "timeout", "server", "unavailable"})


@dataclass(frozen=True, slots=True)
class RenewalOutcome:
    """`record` is the session as it stands after the attempt. `access_token` is set when the
    session is live and holds a usable token; `failed` is true when this call ended it."""

    record: SessionRecord
    access_token: str | None
    failed: bool = False


def needs_renewal(record: SessionRecord, now: datetime) -> bool:
    return record.access_expires_at is None or now >= record.access_expires_at - RENEWAL_MARGIN


async def _refresh(oidc: OidcClient, refresh_token: str):  # type: ignore[no-untyped-def]
    """One retry after 500 ms, for network errors and 5xx only."""
    try:
        return await oidc.refresh(refresh_token)
    except OidcError as exc:
        if exc.kind not in _RETRYABLE:
            raise
    await asyncio.sleep(RETRY_DELAY_SECONDS)
    return await oidc.refresh(refresh_token)


async def renew_if_needed(
    store: BrowserSessionStore,
    oidc: OidcClient,
    verifier: CredentialVerifier,
    record: SessionRecord,
    *,
    trace_id: str,
    now: datetime | None = None,
) -> RenewalOutcome:
    moment = now or datetime.now(UTC)
    if not needs_renewal(record, moment):
        return RenewalOutcome(record, store.access_token(record))
    try:
        async with store.renewal_lock(record.id) as locked:
            current = locked.record
            if current is None:
                raise ServiceUnavailableError()
            if not current.is_live:
                return RenewalOutcome(current, None)
            if not needs_renewal(current, moment):  # another request renewed while we waited
                return RenewalOutcome(current, store.access_token(current))
            bundle = _bundle(locked.decrypt_tokens())
            refresh_token = bundle.get("refresh_token")
            if not refresh_token:
                return await _fail(locked, "no_refresh_token", trace_id, moment)
            try:
                tokens = await _refresh(oidc, refresh_token)
                credential = await verifier.verify(tokens.access_token)
            except OidcError as exc:
                return await _fail(locked, exc.kind, trace_id, moment)
            except CredentialError as exc:
                return await _fail(locked, f"verify_{exc.code}", trace_id, moment)
            await locked.store_tokens(
                json.dumps(
                    {
                        "access_token": tokens.access_token,
                        "refresh_token": tokens.refresh_token or refresh_token,
                    }
                ).encode("utf-8"),
                credential.expires_at,
                trace_id=trace_id,
                now=moment,
            )
            return RenewalOutcome(locked.record or current, tokens.access_token)
    except LockTimeoutError as exc:
        logger.error("session_renewal_lock_timeout", extra={"session_id": str(record.id)})
        raise ServiceUnavailableError() from exc


async def _fail(locked, kind: str, trace_id: str, moment: datetime) -> RenewalOutcome:  # type: ignore[no-untyped-def]
    await locked.end("renewal_failed", now=moment, trace_id=trace_id, payload={"reason": kind})
    return RenewalOutcome(locked.record, None, failed=True)


def _bundle(raw: bytes | None) -> dict[str, str]:
    try:
        parsed = json.loads(raw) if raw else {}
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}
