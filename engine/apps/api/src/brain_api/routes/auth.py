"""BFF sign-in routes (F0021-S0001, ADR-0082 D2, D4, D8).

`GET /auth/login` starts an authorization-code + PKCE flow; `GET /auth/callback` completes it
and fails closed: every failure writes exactly one `authentication_event`, sets no session
cookie and shows a page that reveals no reason. Tokens never leave the server.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from typing import Annotated, Literal

from brain_persistence.browser_sessions import ConsumedAttempt, LockedSession, LockTimeoutError
from brain_persistence.identity import SqlAlchemyIdentityRepository
from brain_security.bff import cookies
from brain_security.bff.id_token import verify_id_token
from brain_security.bff.oidc_client import OidcError
from brain_security.bff.pkce import code_challenge
from brain_security.identity_profile import IdentityProfile
from brain_security.principals import PrincipalResolver
from brain_security.verification import CredentialError, CredentialVerifier
from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from brain_api import bff_pages
from brain_api.bff import Bff
from brain_api.deps import (
    Rejector,
    csrf_refusal_cause,
    get_bff,
    get_credential_verifier,
    get_identity_profile,
    get_identity_session,
    get_rejector,
    new_trace_id,
)
from brain_api.errors import (
    AmbiguousCredentialsError,
    BadRequestError,
    CsrfRejectedError,
    IdpUnavailableError,
    RateLimitedError,
    ServiceUnavailableError,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Session"])

_REAUTH_REF = re.compile(r"^[A-Za-z0-9_-]{22}$")
_NO_STORE = {"Cache-Control": "no-store"}
_FAILED_PAGE = "/sign-in-failed"
_THROTTLED_PAGE = "/too-many-attempts"


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@router.get("/login", status_code=302, operation_id="startSignIn")
async def login(
    return_to: Annotated[str | None, Query(max_length=1024)] = None,
    mode: Annotated[str, Query(max_length=16)] = "redirect",
    reauth: Annotated[str | None, Query(max_length=64)] = None,
    prompt: Annotated[str | None, Query(max_length=16)] = None,
    bff: Bff = Depends(get_bff),
) -> Response:
    if mode not in {"redirect", "popup"}:
        raise BadRequestError()
    if prompt not in {None, "login"}:
        raise BadRequestError()
    if mode == "popup" and not (reauth and _REAUTH_REF.fullmatch(reauth)):
        raise BadRequestError()
    attempt_mode: Literal["redirect", "popup"] = "popup" if mode == "popup" else "redirect"
    try:
        await bff.oidc.discovery()  # fail before a login attempt row is written
    except OidcError as exc:
        raise IdpUnavailableError() from exc
    await bff.store.sweep_unconfirmed(trace_id=new_trace_id())
    attempt = await bff.store.start_attempt(
        mode=attempt_mode,
        return_to=bff.return_routes.sanitize(return_to),
        reauth_ref=reauth if attempt_mode == "popup" else None,
        prompt_login=prompt == "login",
    )
    try:
        url = await bff.oidc.authorization_url(
            state=attempt.state,
            nonce=attempt.nonce,
            code_challenge=code_challenge(attempt.code_verifier),
            prompt_login=prompt == "login",
        )
    except OidcError as exc:
        raise IdpUnavailableError() from exc
    response = RedirectResponse(url, status_code=302, headers=_NO_STORE)
    response.set_cookie(**cookies.LOGIN.set_kwargs(attempt.binding))  # type: ignore[arg-type]
    return response


@router.get("/callback", status_code=302, operation_id="completeSignIn")
async def callback(
    request: Request,
    code: Annotated[str | None, Query(max_length=2048)] = None,
    state: Annotated[str | None, Query(max_length=128)] = None,
    error: Annotated[str | None, Query(max_length=128)] = None,
    bff: Bff = Depends(get_bff),
    session: AsyncSession = Depends(get_identity_session),
    verifier: CredentialVerifier = Depends(get_credential_verifier),
    profile: IdentityProfile = Depends(get_identity_profile),
    rejector: Rejector = Depends(get_rejector),
) -> Response:
    trace_id = new_trace_id()
    consumed = await bff.store.consume_attempt(
        state=state, binding=request.cookies.get(cookies.LOGIN_COOKIE)
    )
    attempt = consumed if isinstance(consumed, ConsumedAttempt) else None

    async def fail(reason: str) -> Response:
        outcome = await rejector.reject(request, reason)  # throttle, then one event
        return _failure(bff, attempt, throttled=isinstance(outcome, RateLimitedError))

    if error:
        return await fail("idp_error")
    if attempt is None:
        return await fail(str(consumed))
    if not code:
        return await fail("code_exchange_failed")

    try:
        tokens = await bff.oidc.exchange_code(code, attempt.code_verifier)
    except OidcError:
        return await fail("code_exchange_failed")
    if not tokens.id_token:
        return await fail("code_exchange_failed")
    issuer_profile = profile.for_issuer(bff.settings.oidc_issuer)
    if issuer_profile is None:
        raise ServiceUnavailableError()
    try:
        id_claims = await verify_id_token(
            tokens.id_token,
            await bff.id_token_keys(),
            issuer=bff.settings.oidc_issuer,
            client_id=bff.client_id,
            algorithms=list(issuer_profile.algorithms),
            nonce_digest=attempt.nonce_digest,
        )
        credential = await verifier.verify(tokens.access_token)
        if credential.subject != id_claims.subject or credential.issuer != bff.settings.oidc_issuer:
            raise CredentialError("invalid_claims", "token subject mismatch")
    except CredentialError as exc:
        return await fail(exc.code)
    except OidcError:
        return await fail("code_exchange_failed")

    resolver = PrincipalResolver(SqlAlchemyIdentityRepository(session), profile)
    try:
        principal = await resolver.resolve(credential)
        await session.commit()
    except CredentialError as exc:
        await session.rollback()
        return await fail(exc.code)
    except SQLAlchemyError as exc:
        await session.rollback()
        raise ServiceUnavailableError() from exc

    bundle = json.dumps(
        {"access_token": tokens.access_token, "refresh_token": tokens.refresh_token}
    ).encode("utf-8")
    created = await bff.store.create_session(
        principal_id=principal.id,
        issuer=credential.issuer,
        subject=credential.subject,
        display_name=id_claims.display_name,
        token_bundle=bundle,
        access_expires_at=credential.expires_at,
        previous_cookie_value=request.cookies.get(cookies.SESSION_COOKIE),
        trace_id=trace_id,
        now=datetime.now(UTC),
    )
    if attempt.mode == "popup" and attempt.reauth_ref:
        response: Response = bff_pages.popup_success(attempt.reauth_ref, bff.settings.public_origin)
    else:
        response = RedirectResponse(
            bff.shell_url(attempt.return_to), status_code=302, headers=_NO_STORE
        )
    response.set_cookie(**cookies.SESSION.set_kwargs(created.cookie_value))  # type: ignore[arg-type]
    response.delete_cookie(**cookies.LOGIN.clear_kwargs())  # type: ignore[arg-type]
    return response


def _failure(bff: Bff, attempt: ConsumedAttempt | None, *, throttled: bool = False) -> Response:
    """The same page for every reason; the cause lives only in the authentication event. A
    throttled client is sent to the shell's "too many attempts" page instead."""
    if attempt is not None and attempt.mode == "popup":
        response: Response = bff_pages.popup_failure()
    else:
        page = _THROTTLED_PAGE if throttled else _FAILED_PAGE
        response = RedirectResponse(bff.shell_url(page), status_code=302, headers=_NO_STORE)
    response.delete_cookie(**cookies.LOGIN.clear_kwargs())  # type: ignore[arg-type]
    return response


# ---- sign-out (F0021-S0005, ADR-0082 D7) ------------------------------------------------------

_REVOCATION_REASON = {
    "timeout": "idp_timeout",
    "network": "idp_unreachable",
    "unavailable": "idp_unreachable",
    "server": "idp_unreachable",
}


def _revocation_failure(exc: OidcError) -> dict[str, str]:
    return {"status": "failed", "reason": _REVOCATION_REASON.get(exc.kind, "idp_rejected")}


async def _revoke(bff: Bff, locked: LockedSession) -> dict[str, str]:
    """RFC 7009 on the refresh token the session holds now, after any rotation; 5 s, no retry.
    A failure is reported as one, never as success."""
    try:
        bundle = json.loads(locked.decrypt_tokens() or b"{}")
    except ValueError:
        bundle = {}
    refresh = bundle.get("refresh_token") if isinstance(bundle, dict) else None
    if not refresh:
        return {"status": "not_attempted", "reason": "no_live_tokens"}
    try:
        await bff.oidc.revoke(refresh)
    except OidcError as exc:
        logger.warning("logout_revocation_failed", extra={"kind": exc.kind})
        return _revocation_failure(exc)
    return {"status": "succeeded"}


@router.post("/logout", operation_id="signOut")
async def logout(
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
    bff: Bff = Depends(get_bff),
    rejector: Rejector = Depends(get_rejector),
) -> Response:
    trace_id = new_trace_id()
    cookie = request.cookies.get(cookies.SESSION_COOKIE)
    if cookie and authorization is not None:
        raise await rejector.reject(
            request, "ambiguous_credentials", error=AmbiguousCredentialsError()
        )
    record = await bff.store.lookup(cookie, trace_id=trace_id) if cookie else None
    cause = csrf_refusal_cause(
        request,
        record,
        bff.settings.public_origin,
        token_required=record is not None and record.is_live,
    )
    if cause is not None:
        raise await rejector.reject(
            request,
            "csrf_rejected",
            error=CsrfRejectedError(),
            session_id=record.id if record else None,
            cause=cause,
        )
    await bff.store.sweep_unconfirmed(trace_id=trace_id)
    try:
        end_url = await bff.oidc.end_session_url()
    except OidcError:
        end_url = None
    end_session: dict[str, str] = (
        {"status": "pending"} if end_url else {"status": "failed", "reason": "no_endpoint"}
    )
    revocation: dict[str, str] = {"status": "not_attempted", "reason": "no_live_tokens"}
    if record is not None:
        try:
            async with bff.store.renewal_lock(record.id) as locked:
                current = locked.record
                if current is not None and current.is_live:
                    revocation = await _revoke(bff, locked)
                    await locked.end(
                        "logout",
                        trace_id=trace_id,
                        event_type="logout",
                        payload={"revocation": revocation, "end_session": end_session},
                    )
                elif current is not None and current.end_reason == "logout":
                    revocation = {"status": "not_attempted", "reason": "session_already_ended"}
                elif current is not None:
                    await locked.record_event(
                        "logout",
                        trace_id=trace_id,
                        payload={"revocation": revocation, "end_session": end_session},
                    )
        except LockTimeoutError as exc:
            raise ServiceUnavailableError() from exc
    logout_token: str | None = None
    if record is not None and end_url:
        logout_token = await bff.store.begin_end_session(record.id)
    elif record is not None:
        await bff.store.mark_end_session_failed(record.id)
    body: dict[str, object] = {
        "contract": "logout-result/v1",
        "signed_out": True,
        "revocation": revocation,
        "end_session": {"status": "pending", "url": end_url} if end_url else end_session,
    }
    response = JSONResponse(body, headers={"Cache-Control": "no-store", "Vary": "Cookie"})
    response.delete_cookie(**cookies.SESSION.clear_kwargs())  # type: ignore[arg-type]
    if logout_token is not None:
        response.set_cookie(**cookies.LOGOUT.set_kwargs(logout_token))  # type: ignore[arg-type]
    return response


@router.get("/end-session/return", status_code=302, operation_id="completeEndSession")
async def end_session_return(request: Request, bff: Bff = Depends(get_bff)) -> Response:
    """Where the IdP's invalidation flow sends the browser back. Bound by the logout cookie and
    single use: a missing, unknown or used cookie records nothing."""
    outcome = await bff.store.complete_end_session(
        request.cookies.get(cookies.LOGOUT_COOKIE), trace_id=new_trace_id()
    )
    target = f"/signed-out?end_session={outcome}" if outcome else "/signed-out"
    response = RedirectResponse(bff.shell_url(target), status_code=302, headers=_NO_STORE)
    response.delete_cookie(**cookies.LOGOUT.clear_kwargs())  # type: ignore[arg-type]
    return response
