from __future__ import annotations

import logging
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cache
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from brain_commits.coordinator import CanonicalCommitCoordinator
from brain_commits.derivations import DELIVERED_RULES
from brain_content.config import load_local_object_store_config
from brain_content.object_store import LocalFilesystemObjectStore
from brain_content.store import ContentArtifactStore, LocalContentArtifactStore
from brain_domain.authx import AuthenticationEvent, AuthenticationReason
from brain_domain.principal import Principal
from brain_factslots.ports import PredicateContractRegistry
from brain_factslots.predicates import ReleasePredicateRegistry, production_registry
from brain_persistence.authx import SqlAlchemyAuthorityStore
from brain_persistence.browser_sessions import (
    EXPIRED_END_REASONS,
    BrowserSessionStore,
    SessionRecord,
)
from brain_persistence.change_history import SqlAlchemyChangeHistoryRepository
from brain_persistence.commit_runtime import commit_coordinator
from brain_persistence.credential_throttle import CredentialThrottle
from brain_persistence.identity import (
    SqlAlchemyAuthenticationEventSink,
    SqlAlchemyIdentityRepository,
)
from brain_persistence.ontology_releases import OntologyReleaseStore
from brain_persistence.provenance import SqlAlchemyProvenanceRepository
from brain_persistence.runtime_scope import AsyncRuntime
from brain_provenance import ProvenanceReader
from brain_provenance.change_history import ChangeHistoryReader
from brain_security.audit import AuthenticationEventSink
from brain_security.bff import cookies
from brain_security.bff.client_key import resolve_client_key
from brain_security.bff.oidc_client import origin_swap
from brain_security.casbin_adapter import CasbinAuthorizationAdapter
from brain_security.execution import AuthorizationExecution
from brain_security.identity_profile import IdentityProfile, load_identity_profile
from brain_security.principals import PrincipalResolver
from brain_security.verification import (
    CredentialError,
    CredentialVerifier,
    OidcJwksVerifier,
    VerifiedCredential,
)
from fastapi import Depends, Header, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from brain_api.bff import Bff, build_bff
from brain_api.config import Settings, SettingsError
from brain_api.errors import (
    AmbiguousCredentialsError,
    BrainError,
    CsrfRejectedError,
    RateLimitedError,
    ServiceUnavailableError,
    SessionExpiredError,
)
from brain_api.renewal import renew_if_needed

logger = logging.getLogger(__name__)

settings = Settings.from_env()
_identity_profile = load_identity_profile(settings.identity_profile_path)
_issuer_profile = _identity_profile.for_issuer(settings.oidc_issuer)
if _issuer_profile is None:
    raise RuntimeError("BRAIN_OIDC_ISSUER is not declared in the identity profile")
# Signing keys are fetched server to server: behind a back-channel (a container, the e2e
# recorder) the public issuer host is not reachable from here.
_jwks_url = origin_swap(
    _issuer_profile.jwks_url or f"{_issuer_profile.issuer.rstrip('/')}/jwks/",
    settings.oidc_backchannel_url,
)
_credential_verifier = OidcJwksVerifier(profile=_issuer_profile, jwks_url=_jwks_url)
_casbin_adapter = CasbinAuthorizationAdapter(
    settings.casbin_model_path, settings.casbin_policy_path
)
_content_store = LocalContentArtifactStore(
    LocalFilesystemObjectStore(load_local_object_store_config())
)


@cache
def runtime() -> AsyncRuntime:
    """The API's two database pools. Built on first use, so that composing the app (for
    OpenAPI or a test with its own sessions) needs no database; `verify_startup` checks both
    before the server accepts a request."""
    if settings.database_url is None or settings.issuer_database_url is None:
        raise SettingsError("BRAIN_DATABASE_URL and BRAIN_ISSUER_DATABASE_URL are required")
    return AsyncRuntime("brain_app", settings.database_url, settings.issuer_database_url)


@asynccontextmanager
async def verify_startup(_app: object) -> AsyncIterator[None]:
    """Refuse to serve with a wrong, privileged or swapped database login, or with a schema
    whose isolation is missing (ADR-0086 D6)."""
    pools = runtime()
    try:
        await pools.verify()
        yield
    finally:
        await pools.dispose()


@cache
def _configured_bff() -> Bff | None:
    return build_bff(settings, runtime().identities) if settings.bff_enabled else None


class UnauthenticatedError(BrainError):
    """Bearer extraction -> verify -> resolve failed (F0001-S0006 logic flow steps 1-3).
    The specific reason (expired, wrong_issuer, malformed, disabled_principal, ...) is
    never disclosed in the response body — only the stable `unauthenticated` code;
    the reason is recorded in the durable authentication event only."""

    status_code = 401
    code = "unauthenticated"
    title = "Unauthenticated"

    def __init__(self, internal_reason: str) -> None:
        self.internal_reason = internal_reason
        super().__init__(None)


def new_trace_id() -> str:
    """Server-generated; a caller-supplied header never becomes an audit identifier."""
    return str(uuid4())


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    return getattr(route, "path", None) or "unmatched"


def _record_credential_failure(
    request: Request, reason_code: str, event_trace_id: str | None = None
) -> None:
    """Process diagnostics for the verification reason; never logs the bearer token.
    `event_trace_id` correlates this line with the durable authentication event."""

    logger.warning(
        "unauthenticated_request",
        extra={
            "security_event": "credential_verification_failed",
            "reason_code": reason_code,
            "method": request.method,
            "path": request.url.path,
            "trace_id": request.headers.get("x-request-id") or str(uuid4()),
            "event_trace_id": event_trace_id,
        },
    )


async def get_db_session() -> AsyncGenerator[AsyncSession]:
    """The request's unit of work as `brain_app`. It can read nothing until the authorization
    step names the principal and the resource whose knowledge base it opens."""
    async with runtime().session() as session:
        yield session


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Short sessions of the issuer login: identity, browser sessions, rejected credentials."""
    return runtime().identities


async def get_identity_session(
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> AsyncGenerator[AsyncSession]:
    async with session_factory() as session:
        yield session


def get_bff() -> Bff:
    """The browser-session BFF; routes that use it are mounted only when it is configured."""
    bff = _configured_bff()
    if bff is None:
        raise RuntimeError("the BFF is not configured")
    return bff


def get_optional_bff() -> Bff | None:
    """The cookie path is on only when the BFF is configured (ADR-0082 D1)."""
    return _configured_bff()


def get_credential_verifier() -> CredentialVerifier:
    return _credential_verifier


def get_identity_profile() -> IdentityProfile:
    return _identity_profile


def get_casbin_adapter() -> CasbinAuthorizationAdapter:
    return _casbin_adapter


# F0007: the static registry holds only the `sys` system predicates. The `test`
# namespace is wired only by test composition (dependency override).
# F0012 (ADR-0081 D6): each request composes it with the predicates of ontology
# releases installed in the slot's tenant/KB, loaded in the request's session.
_predicate_registry = production_registry()


def get_predicate_registry(
    session: AsyncSession = Depends(get_db_session),
) -> PredicateContractRegistry:
    return ReleasePredicateRegistry(_predicate_registry, OntologyReleaseStore(session))


def get_authentication_event_sink(
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> AuthenticationEventSink:
    return SqlAlchemyAuthenticationEventSink(session_factory)


def _client_key(request: Request) -> str:
    peer = request.client.host if request.client else None
    return resolve_client_key(
        peer, request.headers.get("x-forwarded-for"), settings.trusted_proxies
    )


def get_credential_throttle(
    session_factory: async_sessionmaker[AsyncSession] = Depends(get_session_factory),
) -> CredentialThrottle:
    return CredentialThrottle(
        session_factory,
        limit=settings.throttle_limit,
        window_seconds=settings.throttle_window_seconds,
    )


class Rejector:
    """Every rejected credential goes through here (ADR-0082 D9, F0021-S0008): the throttle
    decides first, then at most one durable `authentication_event` is written. If the event
    cannot be persisted the caller gets a sanitized 503 and no protected operation runs."""

    def __init__(self, sink: AuthenticationEventSink, throttle: CredentialThrottle) -> None:
        self._sink = sink
        self._throttle = throttle

    async def is_throttled(self, request: Request) -> bool:
        return await self._throttle.is_throttled(_client_key(request))

    async def reject(
        self,
        request: Request,
        reason_code: str,
        *,
        error: BrainError | None = None,
        session_id: UUID | None = None,
        cause: str | None = None,
    ) -> BrainError:
        """Returns the error to raise: `error` (default: the generic 401) while the client is
        within its allowance, otherwise `429 rate_limited`."""
        client_key = _client_key(request)
        try:
            decision = await self._throttle.record_rejection(client_key)
        except Exception as exc:  # noqa: BLE001 - counter storage down is an availability failure
            logger.error("credential_throttle_unavailable", extra={"reason_code": reason_code})
            raise ServiceUnavailableError() from exc
        if decision.verdict == "throttled":
            return RateLimitedError(decision.retry_after_seconds)  # no event, no write
        crossed = decision.verdict == "limit_crossed"
        await self._record(
            request,
            AuthenticationReason.RATE_LIMITED if crossed else AuthenticationReason(reason_code),
            session_id=None if crossed else session_id,
            cause=None if crossed else cause,
            client_key=client_key if crossed else None,
        )
        if crossed:
            return RateLimitedError(decision.retry_after_seconds)
        return error if error is not None else UnauthenticatedError(reason_code)

    async def _record(
        self,
        request: Request,
        reason: AuthenticationReason,
        *,
        session_id: UUID | None,
        cause: str | None,
        client_key: str | None,
    ) -> None:
        trace_id = new_trace_id()
        _record_credential_failure(request, reason.value, trace_id)
        try:
            await self._sink.record(
                AuthenticationEvent(
                    event_id=uuid4(),
                    occurred_at=datetime.now(UTC),
                    reason_code=reason,
                    route_template=_route_template(request),
                    trace_id=trace_id,
                    session_id=session_id,
                    cause=cause,
                    client_key=client_key,
                )
            )
        except Exception as exc:  # noqa: BLE001 - any sink failure is an availability failure
            logger.error("authentication_event_unavailable", extra={"reason_code": reason.value})
            raise ServiceUnavailableError() from exc


def get_rejector(
    sink: AuthenticationEventSink = Depends(get_authentication_event_sink),
    throttle: CredentialThrottle = Depends(get_credential_throttle),
) -> Rejector:
    return Rejector(sink, throttle)


_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def csrf_refusal_cause(
    request: Request,
    record: SessionRecord | None,
    public_origin: str,
    *,
    token_required: bool = True,
) -> str | None:
    """ADR-0082 D5 step 4. Returns the refusal cause, or None when the request proves it came
    from the Nebula page. Safe methods are never checked. With `token_required=False` (logout of
    a session that already ended, D7) a missing token is accepted and a present one is checked
    against the retained digest; with no `record` only the origin checks apply."""
    if request.method not in _UNSAFE_METHODS:
        return None
    if request.headers.get("sec-fetch-site", "").lower() == "cross-site":
        return "cross_site"
    origin = request.headers.get("origin")
    if origin is not None:
        if origin != public_origin:
            return "origin_mismatch"
    else:
        referer = request.headers.get("referer")
        if not referer:
            return "origin_missing"
        parts = urlsplit(referer)
        if f"{parts.scheme}://{parts.netloc}" != public_origin:
            return "origin_mismatch"
    if record is None:
        return None
    token = request.headers.get("x-csrf-token")
    if not token:
        return "token_missing" if token_required else None
    if not BrowserSessionStore.verify_csrf(record, token):
        return "token_mismatch"
    return None


async def _resolve(
    session: AsyncSession, credential: VerifiedCredential, profile: IdentityProfile
) -> Principal:
    resolver = PrincipalResolver(SqlAlchemyIdentityRepository(session), profile)
    try:
        principal = await resolver.resolve(credential)
        await session.commit()
    except CredentialError:
        await session.rollback()
        raise
    except SQLAlchemyError as exc:
        await session.rollback()
        raise ServiceUnavailableError() from exc
    return principal


async def _bearer_principal(
    request: Request,
    authorization: str | None,
    session: AsyncSession,
    verifier: CredentialVerifier,
    profile: IdentityProfile,
    rejector: Rejector,
) -> Principal:
    if not authorization or not authorization.startswith("Bearer "):
        raise await rejector.reject(request, "malformed")
    token = authorization.removeprefix("Bearer ")
    # A throttled client's token that needs a JWKS refetch is rejected without the call.
    if (
        isinstance(verifier, OidcJwksVerifier)
        and not verifier.knows_signing_key(token)
        and await rejector.is_throttled(request)
    ):
        raise await rejector.reject(request, "invalid_signature")
    try:
        credential = await verifier.verify(token)
    except CredentialError as exc:
        raise await rejector.reject(request, exc.code) from exc
    try:
        return await _resolve(session, credential, profile)
    except CredentialError as exc:
        raise await rejector.reject(request, exc.code) from exc


async def _cookie_session(
    request: Request,
    cookie: str,
    bff: Bff,
    session: AsyncSession,
    verifier: CredentialVerifier,
    profile: IdentityProfile,
    rejector: Rejector,
) -> tuple[Principal, SessionRecord]:
    """ADR-0082 D5 steps 3-7."""
    trace_id = new_trace_id()
    record = await bff.store.lookup(cookie, trace_id=trace_id)
    if record is None:
        raise await rejector.reject(request, "session_unknown")
    if not record.is_live:
        if record.end_reason in EXPIRED_END_REASONS:
            raise await rejector.reject(
                request, "session_expired", error=SessionExpiredError(), session_id=record.id
            )
        raise await rejector.reject(request, "session_unknown", session_id=record.id)
    cause = csrf_refusal_cause(request, record, bff.settings.public_origin)
    if cause is not None:
        raise await rejector.reject(
            request,
            "csrf_rejected",
            error=CsrfRejectedError(),
            session_id=record.id,
            cause=cause,
        )
    outcome = await renew_if_needed(bff.store, bff.oidc, verifier, record, trace_id=trace_id)
    if outcome.access_token is None:
        record = outcome.record
        if record.is_live:  # a live session that holds no readable token cannot be trusted
            raise await rejector.reject(request, "session_unknown", session_id=record.id)
        if record.end_reason in EXPIRED_END_REASONS:
            raise await rejector.reject(
                request,
                "renewal_failed" if outcome.failed else "session_expired",
                error=SessionExpiredError(),
                session_id=record.id,
            )
        raise await rejector.reject(request, "session_unknown", session_id=record.id)
    record, access_token = outcome.record, outcome.access_token
    try:
        credential = await verifier.verify(access_token)
        principal = await _resolve(session, credential, profile)
    except CredentialError as exc:
        if exc.code == "disabled_principal":
            await bff.store.end(record.id, "principal_disabled", trace_id=trace_id)
        raise await rejector.reject(request, exc.code, session_id=record.id) from exc
    if principal.id != record.principal_id:
        await bff.store.end(record.id, "principal_mismatch", trace_id=trace_id)
        raise await rejector.reject(request, "principal_mismatch", session_id=record.id)
    if request.headers.get("x-nebula-activity", "").lower() != "background":
        await bff.store.touch(record.id)
    return principal, record


@dataclass(frozen=True, slots=True)
class BrowserContext:
    """A verified cookie request: the principal and the session row it ran under."""

    principal: Principal
    record: SessionRecord
    bff: Bff


async def current_browser_session(
    request: Request,
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_identity_session),
    credential_verifier: CredentialVerifier = Depends(get_credential_verifier),
    identity_profile: IdentityProfile = Depends(get_identity_profile),
    rejector: Rejector = Depends(get_rejector),
    bff: Bff | None = Depends(get_optional_bff),
) -> BrowserContext:
    """The D5 cookie pipeline for the session routes, which are cookie-only: a bearer token
    or no credential is the generic 401."""
    cookie = request.cookies.get(cookies.SESSION_COOKIE) if bff is not None else None
    if cookie and authorization is not None:
        raise await rejector.reject(
            request, "ambiguous_credentials", error=AmbiguousCredentialsError()
        )
    if bff is None or not cookie:
        raise await rejector.reject(request, "session_unknown")
    principal, record = await _cookie_session(
        request, cookie, bff, session, credential_verifier, identity_profile, rejector
    )
    return BrowserContext(principal, record, bff)


async def current_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_identity_session),
    credential_verifier: CredentialVerifier = Depends(get_credential_verifier),
    identity_profile: IdentityProfile = Depends(get_identity_profile),
    rejector: Rejector = Depends(get_rejector),
    bff: Bff | None = Depends(get_optional_bff),
) -> Principal:
    """ADR-0082 D5. Verify before any storage read, then resolve the stable principal and
    commit the identity mapping before any protected operation (F0002-S0002). A request that
    carries both a session cookie and an `Authorization` header is refused."""
    cookie = request.cookies.get(cookies.SESSION_COOKIE) if bff is not None else None
    if cookie and authorization is not None:
        raise await rejector.reject(
            request, "ambiguous_credentials", error=AmbiguousCredentialsError()
        )
    if cookie and bff is not None:
        principal, _ = await _cookie_session(
            request, cookie, bff, session, credential_verifier, identity_profile, rejector
        )
        return principal
    return await _bearer_principal(
        request, authorization, session, credential_verifier, identity_profile, rejector
    )


async def get_authorization_execution(
    session: AsyncSession = Depends(get_db_session),
    casbin_adapter: CasbinAuthorizationAdapter = Depends(get_casbin_adapter),
) -> AuthorizationExecution:
    """Composes the shared evaluator, current-state store, clock and policy release
    over the request's unit of work. No caller-assembled membership snapshot."""
    return AuthorizationExecution(
        SqlAlchemyAuthorityStore(session), casbin_adapter, casbin_adapter.release
    )


def get_derivation_rules() -> frozenset[tuple[str, str]]:
    """The delivered derivation producers: none before F0065."""
    return DELIVERED_RULES


async def get_commit_coordinator(
    session: AsyncSession = Depends(get_db_session),
    execution: AuthorizationExecution = Depends(get_authorization_execution),
    registry: PredicateContractRegistry = Depends(get_predicate_registry),
    rules: frozenset[tuple[str, str]] = Depends(get_derivation_rules),
) -> CanonicalCommitCoordinator:
    """The one persistent acceptance path (F0018), over the request's unit of work."""
    return commit_coordinator(session, execution, registry, derivation_rules=rules)


async def get_provenance_reader(
    session: AsyncSession = Depends(get_db_session),
    execution: AuthorizationExecution = Depends(get_authorization_execution),
) -> ProvenanceReader:
    """F0009: the internal provenance reader over the request's unit of work. The
    repository and the authorization facade share one session; no route
    registers this factory yet (F0020 owns public exposure)."""
    return ProvenanceReader(SqlAlchemyProvenanceRepository(session), execution)


async def get_change_history_reader(
    session: AsyncSession = Depends(get_db_session),
    execution: AuthorizationExecution = Depends(get_authorization_execution),
) -> ChangeHistoryReader:
    """F0010: the internal change-history reader over the request's unit of work. Like
    the F0009 reader it is an exported factory only; no route registers it (F0020
    owns public exposure)."""
    return ChangeHistoryReader(SqlAlchemyChangeHistoryRepository(session), execution)


def get_content_store() -> ContentArtifactStore:
    """The async adapter shares the strict verifier with synchronous publishers.

    Protected consumers resolve ArtifactKey from metadata in their authorized
    unit of work before calling load_verified; UUID-only legacy helpers are not
    the public read composition.
    """
    return _content_store
