"""F0021-S0002 (cookie request path, CSRF/origin checks, outcomes) and S0008 (throttle).

Real HTTP layer and PostgreSQL. Sessions are created through the real store; the access
token inside each session is RSA-signed and verified by the same code as a bearer call."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from brain_persistence.browser_sessions import BrowserSessionStore, CreatedSession
from brain_persistence.credential_throttle import CredentialThrottle
from brain_persistence.session import session_scope
from brain_security.bff.oidc_client import OidcClient
from brain_security.bff.return_routes import ReturnRouteAllowlist
from brain_security.bff.token_crypto import KeyRing, TokenCipher, generate_key_ring_entry
from brain_security.identity_profile import IdentityProfile
from brain_security.verification import OidcJwksVerifier
from engine.tests.security.conftest import (
    IDENTITY_PROFILE,
    ISSUER,
    ISSUER_PROFILE,
    FakeContentStore,
    FakeVerifier,
    make_token,
    seed_content_artifact,
    seed_principal,
)
from engine.tests.security.test_bff_login_callback import DISCOVERY
from fastapi import Depends, Request
from sqlalchemy import text

from brain_api.app import create_app
from brain_api.bff import Bff
from brain_api.config import Settings
from brain_api.deps import (
    current_principal,
    get_bff,
    get_content_store,
    get_credential_throttle,
    get_credential_verifier,
    get_db_session,
    get_identity_profile,
    get_optional_bff,
    get_session_factory,
)

ORIGIN = "http://localhost:5173"
COOKIE = "__Host-nebula_session"
LIMIT = 3


class IdpStub:
    """Discovery plus a scriptable token endpoint; records every token call."""

    def __init__(self) -> None:
        self.token_calls: list[dict[str, list[str]]] = []
        self.script: list[object] = []  # httpx.Response | Exception, consumed in order
        self.revoke_calls: list[dict[str, list[str]]] = []
        self.revoke_script: list[object] = []  # default: 200
        self.discovery: dict = dict(DISCOVERY)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("openid-configuration"):
            return httpx.Response(200, json=self.discovery)
        if request.url.path.endswith("/revoke/"):
            self.revoke_calls.append(parse_qs(request.content.decode()))
            step = self.revoke_script.pop(0) if self.revoke_script else httpx.Response(200)
            if isinstance(step, Exception):
                raise step
            return step  # type: ignore[return-value]
        if request.url.path.endswith("/token/"):
            self.token_calls.append(parse_qs(request.content.decode()))
            step = self.script.pop(0) if self.script else httpx.Response(500)
            if isinstance(step, Exception):
                raise step
            return step  # type: ignore[return-value]
        return httpx.Response(404)


class Stack:
    def __init__(self, http, factory, store, rsa_key, bff, app) -> None:  # noqa: ANN001
        self.http, self.factory, self.store, self.rsa_key = http, factory, store, rsa_key
        self.bff, self.app = bff, app

    async def rows(self, sql: str, **params: object) -> list[tuple]:
        async with session_scope(self.factory) as session:
            return [tuple(r) for r in (await session.execute(text(sql), params)).all()]

    async def events(self) -> list[dict]:
        return [
            r[0]
            for r in await self.rows(
                "SELECT payload FROM authentication_event ORDER BY occurred_at, event_id"
            )
        ]

    async def reasons(self) -> list[str]:
        return [e["reason_code"] for e in await self.events()]

    async def make_session(self, subject: str = "alice", *, access_sub: str | None = None):  # noqa: ANN201
        principal = await seed_principal(self.factory, subject=access_sub or subject)
        token = make_token(self.rsa_key, access_sub or subject)
        bundle = json.dumps({"access_token": token, "refresh_token": "RT"}).encode()
        created = await self.store.create_session(
            principal_id=principal,
            issuer=ISSUER,
            subject=access_sub or subject,
            display_name=None,
            token_bundle=bundle,
            access_expires_at=datetime.now(UTC) + timedelta(minutes=5),
        )
        return principal, created

    def get(self, url: str, created: CreatedSession | str | None = None, **kw):  # noqa: ANN001, ANN201
        return self.http.get(url, headers=_cookie(created) | kw.pop("headers", {}), **kw)

    def post(self, url: str, created: CreatedSession | str | None = None, **kw):  # noqa: ANN001, ANN201
        return self.http.post(url, headers=_cookie(created) | kw.pop("headers", {}), **kw)


def _cookie(created: CreatedSession | str | None) -> dict[str, str]:
    if created is None:
        return {}
    value = created if isinstance(created, str) else created.cookie_value
    return {"Cookie": f"{COOKIE}={value}"}


def _unsafe(created: CreatedSession, **headers: str) -> dict[str, str]:
    base = {"Origin": ORIGIN, "X-CSRF-Token": created.csrf_token}
    merged = base | headers
    return {k: v for k, v in merged.items() if v != ""}


@pytest.fixture
async def stack(rsa_key, pg_session_factory, api_pools):  # type: ignore[no-untyped-def]
    settings = Settings(
        database_url="x",
        issuer_database_url="x",
        oidc_issuer=ISSUER,
        oidc_audience="brain",
        casbin_model_path="x",
        casbin_policy_path="x",
        identity_profile_path="x",
        public_origin=ORIGIN,
        oidc_client_secret="dev-secret",
        session_keys=KeyRing.parse(generate_key_ring_entry("k1")),
    )
    idp = IdpStub()
    store = BrowserSessionStore(api_pools.identities, TokenCipher(settings.session_keys))  # type: ignore[arg-type]
    bff = Bff(
        settings=settings,
        store=store,
        oidc=OidcClient(
            issuer=ISSUER,
            client_id="brain",
            client_secret="x",
            redirect_uri=f"{ORIGIN}/api/auth/callback",
            http=httpx.AsyncClient(transport=httpx.MockTransport(idp)),
        ),
        return_routes=ReturnRouteAllowlist(["^/$"]),
    )
    app = create_app(enable_bff=True)

    async def db():  # type: ignore[no-untyped-def]
        async with api_pools.session() as session:
            yield session

    content = FakeContentStore(pg_session_factory)
    app.dependency_overrides[get_bff] = lambda: bff
    app.dependency_overrides[get_optional_bff] = lambda: bff
    app.dependency_overrides[get_db_session] = db
    app.dependency_overrides[get_session_factory] = lambda: api_pools.identities
    app.dependency_overrides[get_credential_verifier] = lambda: FakeVerifier(rsa_key)
    app.dependency_overrides[get_identity_profile] = lambda: IDENTITY_PROFILE
    app.dependency_overrides[get_content_store] = lambda: content
    # A one-hour window keeps the counter deterministic: no test straddles a boundary.
    app.dependency_overrides[get_credential_throttle] = lambda: CredentialThrottle(
        api_pools.identities, limit=LIMIT, window_seconds=3600
    )
    handled: list[str] = []

    async def handler(request: Request) -> dict[str, str]:
        handled.append(request.method)
        return {"ok": "1"}

    # The engine has no PUT/PATCH/DELETE route yet; this one proves the dependency covers them.
    app.add_api_route(
        "/__unsafe",
        handler,
        methods=["POST", "PUT", "PATCH", "DELETE"],
        dependencies=[Depends(current_principal)],
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as http:
        s = Stack(http, pg_session_factory, store, rsa_key, bff, app)
        s.content = content  # type: ignore[attr-defined]
        s.idp = idp  # type: ignore[attr-defined]
        s.handled = handled  # type: ignore[attr-defined]
        yield s


async def _artifact(stack: Stack, subject: str = "alice") -> str:
    tenant, kb = uuid4(), uuid4()
    principal, created = await stack.make_session(subject)
    from engine.tests.security.conftest import seed_grant

    await seed_grant(stack.factory, principal, tenant_id=tenant, knowledge_base_id=kb)
    artifact = await seed_content_artifact(stack.factory, tenant_id=tenant, knowledge_base_id=kb)
    stack.created = created  # type: ignore[attr-defined]
    return f"/content/{artifact}/files/source.pdf"


# ---- S0002 AC1: the cookie reaches the route under the session's principal ---------------


async def test_cookie_call_reaches_the_route_like_a_bearer_call(stack: Stack) -> None:
    url = await _artifact(stack)
    created = stack.created  # type: ignore[attr-defined]
    response = await stack.get(url, created)
    assert response.status_code == 200 and response.content.startswith(b"%PDF")
    bearer = await stack.http.get(
        url, headers={"Authorization": f"Bearer {make_token(stack.rsa_key, 'alice')}"}
    )
    assert bearer.status_code == 200 and bearer.content == response.content
    assert await stack.reasons() == []


async def test_authorization_denial_is_the_existing_404_and_keeps_the_session(
    stack: Stack,
) -> None:
    """AC4: a denial is not a 401 and not a 403; the session survives it."""
    await stack.make_session("alice")  # alice has no grant
    _, other = await stack.make_session("bob")
    tenant, kb = uuid4(), uuid4()
    artifact = await seed_content_artifact(stack.factory, tenant_id=tenant, knowledge_base_id=kb)
    response = await stack.get(f"/content/{artifact}/files/source.pdf", other)
    assert response.status_code == 404 and response.json()["code"] == "not_found"
    record = await stack.store.lookup(other.cookie_value)
    assert record is not None and record.is_live
    assert await stack.reasons() == []


# ---- S0002 AC2: CSRF and origin refusals ----------------------------------------------------

UNSAFE_URL = "/reviews/batches/00000000-0000-0000-0000-000000000001/decisions"
TEST_URL = "/__unsafe"


@pytest.mark.parametrize(
    ("cause", "headers"),
    [
        ("token_missing", {"X-CSRF-Token": ""}),
        ("token_mismatch", {"X-CSRF-Token": "not-the-token"}),
        ("cross_site", {"Sec-Fetch-Site": "cross-site"}),
        ("origin_mismatch", {"Origin": "http://evil.example"}),
        ("origin_mismatch", {"Origin": "null"}),
        ("origin_missing", {"Origin": ""}),
        ("origin_mismatch", {"Origin": "", "Referer": "http://evil.example/x"}),
    ],
)
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
async def test_every_csrf_refusal_cause_stops_before_any_handler(
    stack: Stack, cause: str, headers: dict[str, str], method: str
) -> None:
    _, created = await stack.make_session()
    audits = await stack.rows("SELECT count(*) FROM audit_event")  # not truncated between tests
    response = await stack.http.request(
        method, TEST_URL, headers=_cookie(created) | _unsafe(created, **headers), json={}
    )
    assert stack.handled == []  # type: ignore[attr-defined]
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_rejected"
    events = await stack.events()
    assert [e["reason_code"] for e in events] == ["csrf_rejected"]
    assert events[0]["cause"] == cause and events[0]["session_id"] == str(created.session_id)
    assert "token" not in json.dumps(events[0]).lower().replace("token_", "")
    # no handler, no write: nothing reached authorization or the review tables
    assert await stack.rows("SELECT count(*) FROM review_decision") == [(0,)]
    assert await stack.rows("SELECT count(*) FROM audit_event") == audits


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
async def test_every_unsafe_method_with_a_valid_proof_reaches_the_handler(
    stack: Stack, method: str
) -> None:
    _, created = await stack.make_session()
    response = await stack.http.request(
        method, TEST_URL, headers=_cookie(created) | _unsafe(created), json={}
    )
    assert response.status_code == 200 and stack.handled == [method]  # type: ignore[attr-defined]


async def test_a_matching_token_and_origin_reach_the_handler(stack: Stack) -> None:
    _, created = await stack.make_session()
    response = await stack.post(UNSAFE_URL, created, headers=_unsafe(created), json={})
    assert response.status_code == 422  # the handler's body validation ran: CSRF passed
    assert await stack.reasons() == []


async def test_referer_is_the_fallback_when_origin_is_absent(stack: Stack) -> None:
    _, created = await stack.make_session()
    response = await stack.post(
        UNSAFE_URL,
        created,
        headers=_unsafe(created, Origin="", Referer=f"{ORIGIN}/reviews/x"),
        json={},
    )
    assert response.status_code == 422 and await stack.reasons() == []


async def test_a_csrf_token_from_an_earlier_session_is_refused_after_re_authentication(
    stack: Stack,
) -> None:
    principal, first = await stack.make_session()
    second = await stack.store.create_session(
        principal_id=principal,
        issuer=ISSUER,
        subject="alice",
        display_name=None,
        token_bundle=json.dumps({"access_token": make_token(stack.rsa_key, "alice")}).encode(),
        access_expires_at=datetime.now(UTC) + timedelta(minutes=5),
        previous_cookie_value=first.cookie_value,
    )
    stale = await stack.post(
        UNSAFE_URL, second, headers=_unsafe(second, **{"X-CSRF-Token": first.csrf_token}), json={}
    )
    assert stale.status_code == 403 and stale.json()["code"] == "csrf_rejected"
    old = await stack.post(UNSAFE_URL, first, headers=_unsafe(first), json={})
    assert old.status_code == 401 and old.json()["code"] == "unauthenticated"  # ended: replaced


# ---- S0002 AC3: safe methods ---------------------------------------------------------------


async def test_safe_methods_are_not_csrf_checked_and_add_no_cors_headers(stack: Stack) -> None:
    url = await _artifact(stack)
    created = stack.created  # type: ignore[attr-defined]
    response = await stack.get(
        url, created, headers={"Sec-Fetch-Site": "cross-site", "Origin": "http://evil.example"}
    )
    assert response.status_code == 200
    assert not any(h.lower().startswith("access-control-") for h in response.headers)
    head = await stack.http.request("HEAD", url, headers=_cookie(created))
    assert head.status_code in {200, 405}


async def test_cookie_responses_are_never_stored_or_shared(stack: Stack) -> None:
    url = await _artifact(stack)
    created = stack.created  # type: ignore[attr-defined]
    for response in (
        await stack.get(url, created),  # 200
        await stack.get(url, "unknown"),  # 401
        await stack.post(UNSAFE_URL, created, headers={"Origin": ORIGIN}, json={}),  # 403
    ):
        assert response.headers["cache-control"] == "no-store"
        assert "cookie" in response.headers["vary"].lower()
    bearer = await stack.http.get(
        url, headers={"Authorization": f"Bearer {make_token(stack.rsa_key, 'alice')}"}
    )
    assert "cookie" not in bearer.headers.get("vary", "").lower()


# ---- S0002 AC4: distinct, stable outcomes ------------------------------------------------


async def test_unknown_session_is_unauthenticated(stack: Stack) -> None:
    response = await stack.get("/reviews/00000000-0000-0000-0000-000000000001", "unknown-cookie")
    assert response.status_code == 401 and response.json()["code"] == "unauthenticated"
    assert await stack.reasons() == ["session_unknown"]
    assert "session_unknown" not in response.text


async def _age(stack: Stack, session_id: object, interval: str) -> None:
    """Shift the whole session timeline into the past (the table's CHECKs keep it coherent)."""
    async with session_scope(stack.factory) as session:
        await session.execute(
            text(
                f"UPDATE browser_session SET created_at = created_at - interval '{interval}', "
                f"last_activity_at = last_activity_at - interval '{interval}', "
                f"idle_expires_at = idle_expires_at - interval '{interval}', "
                f"absolute_expires_at = absolute_expires_at - interval '{interval}' WHERE id = :i"
            ),
            {"i": session_id},
        )


@pytest.mark.parametrize(
    ("age", "ended"), [("31 minutes", "idle_timeout"), ("481 minutes", "absolute_timeout")]
)
async def test_a_session_past_a_deadline_is_session_expired_and_stays_so(
    stack: Stack, age: str, ended: str
) -> None:
    _, created = await stack.make_session()
    await _age(stack, created.session_id, age)
    expected = "session_expired"
    url = "/reviews/00000000-0000-0000-0000-000000000001"
    first = await stack.get(url, created)
    assert first.status_code == 401 and first.json()["code"] == expected
    assert (await stack.store.get(created.session_id)).end_reason == ended  # type: ignore[union-attr]
    later = await stack.get(url, created)  # another tab, a waiter: the same recoverable outcome
    assert later.status_code == 401 and later.json()["code"] == "session_expired"
    assert (await stack.reasons())[:2] == ["session_expired", "session_expired"]


@pytest.mark.parametrize(
    ("reason", "code"),
    [
        ("renewal_failed", "session_expired"),
        ("logout", "unauthenticated"),
        ("replaced", "unauthenticated"),
        ("principal_changed", "unauthenticated"),
        ("principal_disabled", "unauthenticated"),
        ("principal_mismatch", "unauthenticated"),
    ],
)
async def test_an_ended_session_maps_by_its_stored_end_reason(
    stack: Stack, reason: str, code: str
) -> None:
    _, created = await stack.make_session()
    if reason == "logout":
        await stack.store.end(
            created.session_id,
            "logout",
            trace_id="t",
            event_type="logout",
            payload={"revocation": "not_attempted", "end_session": {"status": "pending"}},
        )
    else:
        await stack.store.end(created.session_id, reason, trace_id="t")  # type: ignore[arg-type]
    response = await stack.get("/reviews/00000000-0000-0000-0000-000000000001", created)
    assert response.status_code == 401 and response.json()["code"] == code


# ---- S0002 AC5: ambiguity --------------------------------------------------------------------


async def test_cookie_plus_authorization_is_refused_and_no_route_runs(stack: Stack) -> None:
    url = await _artifact(stack)
    created = stack.created  # type: ignore[attr-defined]
    bearer = {"Authorization": f"Bearer {make_token(stack.rsa_key, 'alice')}"}
    response = await stack.get(url, created, headers=bearer)
    assert response.status_code == 400 and response.json()["code"] == "ambiguous_credentials"
    assert stack.content.file_reads == []  # type: ignore[attr-defined]
    assert await stack.reasons() == ["ambiguous_credentials"]
    garbage = await stack.get(url, created, headers={"Authorization": "x"})
    assert garbage.status_code == 400


# ---- cookie path: principal checks and activity -----------------------------------------------


async def test_a_token_for_a_different_principal_ends_the_session(stack: Stack) -> None:
    principal, created = await stack.make_session("alice")
    other = await seed_principal(stack.factory, subject="mallory")
    async with session_scope(stack.factory) as session:  # the session now points at someone else
        await session.execute(
            text("UPDATE browser_session SET principal_id = :p WHERE id = :i"),
            {"p": other, "i": created.session_id},
        )
    response = await stack.get("/reviews/00000000-0000-0000-0000-000000000001", created)
    assert response.status_code == 401 and response.json()["code"] == "unauthenticated"
    assert (await stack.store.get(created.session_id)).end_reason == "principal_mismatch"  # type: ignore[union-attr]
    assert await stack.reasons() == ["principal_mismatch"]


async def test_a_disabled_principal_ends_the_session(stack: Stack) -> None:
    principal, created = await stack.make_session("alice")
    async with session_scope(stack.factory) as session:
        await session.execute(
            text("UPDATE principal SET status = 'disabled' WHERE id = :p"), {"p": principal}
        )
    response = await stack.get("/reviews/00000000-0000-0000-0000-000000000001", created)
    assert response.status_code == 401
    assert (await stack.store.get(created.session_id)).end_reason == "principal_disabled"  # type: ignore[union-attr]


async def test_background_requests_do_not_extend_the_idle_deadline(stack: Stack) -> None:
    url = await _artifact(stack)
    created = stack.created  # type: ignore[attr-defined]
    await _age(stack, created.session_id, "5 minutes")
    before = await stack.store.get(created.session_id)
    await stack.get(url, created, headers={"X-Nebula-Activity": "background"})
    assert (await stack.store.get(created.session_id)).idle_expires_at == before.idle_expires_at  # type: ignore[union-attr]
    await stack.get(url, created)
    after = await stack.store.get(created.session_id)
    assert after.idle_expires_at > before.idle_expires_at  # type: ignore[union-attr]
    assert after.idle_expires_at <= after.absolute_expires_at  # type: ignore[union-attr]


# ---- S0008: the throttle ------------------------------------------------------------------------


async def _bad(stack: Stack, n: int = 1) -> list[httpx.Response]:
    return [
        await stack.http.get(
            "/reviews/00000000-0000-0000-0000-000000000001",
            headers={"Authorization": "Bearer not-a-jwt"},
        )
        for _ in range(n)
    ]


async def test_the_limit_then_one_rate_limited_event_then_silence(stack: Stack) -> None:
    first = await _bad(stack, LIMIT)
    assert [r.status_code for r in first] == [401] * LIMIT
    assert await stack.reasons() == ["malformed"] * LIMIT  # AC1: answered and recorded as today
    crossed = (await _bad(stack))[0]
    assert crossed.status_code == 429 and crossed.json()["code"] == "rate_limited"
    assert 1 <= int(crossed.headers["retry-after"]) <= 3600
    events = await stack.events()
    assert [e["reason_code"] for e in events].count("rate_limited") == 1
    limited = next(e for e in events if e["reason_code"] == "rate_limited")
    assert limited["client_key"] == "127.0.0.1"
    before = await stack.rows("SELECT rejected_count FROM credential_rejection_window")
    later = await _bad(stack, 5)  # AC2: no per-request event and no write of any kind
    assert {r.status_code for r in later} == {429} and all(
        "retry-after" in r.headers for r in later
    )
    assert len(await stack.events()) == LIMIT + 1
    assert await stack.rows("SELECT rejected_count FROM credential_rejection_window") == before


async def test_a_burst_writes_at_most_limit_plus_one_events(stack: Stack) -> None:
    import asyncio

    responses = await asyncio.gather(*[_bad(stack) for _ in range(60)])
    codes = [r[0].status_code for r in responses]
    assert set(codes) <= {401, 429} and codes.count(429) >= 60 - (LIMIT + 5)
    assert len(await stack.events()) <= LIMIT + 1 + 0


async def test_a_throttled_client_with_a_valid_credential_is_still_served(stack: Stack) -> None:
    url = await _artifact(stack)
    created = stack.created  # type: ignore[attr-defined]
    await _bad(stack, LIMIT + 1)
    assert (await _bad(stack))[0].status_code == 429
    cookie_ok = await stack.get(url, created)
    bearer_ok = await stack.http.get(
        url, headers={"Authorization": f"Bearer {make_token(stack.rsa_key, 'alice')}"}
    )
    assert cookie_ok.status_code == 200 and bearer_ok.status_code == 200  # AC4
    other = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=stack.app, client=("10.9.9.9", 1)), base_url="http://test"
    )
    async with other:
        fresh = await other.get(url, headers={"Authorization": "Bearer not-a-jwt"})
    assert fresh.status_code == 401  # another client is unaffected


async def test_unknown_cookies_and_callback_failures_count_like_bearer_failures(
    stack: Stack,
) -> None:
    for _ in range(2):
        await stack.get("/reviews/00000000-0000-0000-0000-000000000001", "unknown")
    callback = await stack.http.get("/auth/callback", params={"code": "x", "state": "y"})
    assert callback.status_code == 302 and callback.headers["location"].endswith("/sign-in-failed")
    over = await stack.get("/reviews/00000000-0000-0000-0000-000000000001", "unknown")
    assert over.status_code == 429  # 2 cookie + 1 callback = LIMIT; the next is over
    again = await stack.http.get("/auth/callback", params={"code": "x", "state": "y"})
    assert again.status_code == 302 and again.headers["location"].endswith("/too-many-attempts")


async def test_csrf_and_ambiguity_refusals_are_counted_too(stack: Stack) -> None:
    _, created = await stack.make_session()
    for _ in range(LIMIT):
        await stack.post(UNSAFE_URL, created, headers={"Origin": ORIGIN}, json={})
    blocked = await stack.post(UNSAFE_URL, created, headers={"Origin": ORIGIN}, json={})
    assert blocked.status_code == 429
    assert len(await stack.events()) == LIMIT + 1


class _CountingJwks:
    def __init__(self) -> None:
        self.fetches = 0
        self.jwk_set_cache = None

    def get_signing_key_from_jwt(self, token: str):  # noqa: ANN201
        self.fetches += 1
        raise jwt.PyJWKClientError("unknown kid")


async def test_a_throttled_client_triggers_no_jwks_refetch(stack: Stack) -> None:
    verifier = OidcJwksVerifier(profile=ISSUER_PROFILE)
    counting = _CountingJwks()
    verifier._jwk_client = counting  # type: ignore[assignment]  # noqa: SLF001
    stack.app.dependency_overrides[get_credential_verifier] = lambda: verifier
    unknown_kid = jwt.encode({"sub": "x"}, "k" * 32, algorithm="HS256", headers={"kid": "nope"})
    headers = {"Authorization": f"Bearer {unknown_kid}"}
    url = "/reviews/00000000-0000-0000-0000-000000000001"
    for _ in range(LIMIT + 1):
        await stack.http.get(url, headers=headers)
    assert counting.fetches == LIMIT + 1  # the crossing request was still within its allowance
    more = [await stack.http.get(url, headers=headers) for _ in range(5)]
    assert {r.status_code for r in more} == {429}
    assert counting.fetches == LIMIT + 1  # AC2: no upstream call once throttled


async def test_the_event_payload_carries_no_secret(stack: Stack) -> None:
    _, created = await stack.make_session()
    await stack.post(UNSAFE_URL, created, headers=_unsafe(created, Origin="http://evil"), json={})
    blob = json.dumps(await stack.events())
    assert created.cookie_value not in blob and created.csrf_token not in blob
    assert IdentityProfile is not None


async def test_the_real_decisions_route_is_refused_before_it_writes(stack: Stack) -> None:
    _, created = await stack.make_session()
    audits = await stack.rows("SELECT count(*) FROM audit_event")
    response = await stack.post(UNSAFE_URL, created, headers={"Origin": ORIGIN}, json={})
    assert response.status_code == 403 and response.json()["code"] == "csrf_rejected"
    assert await stack.rows("SELECT count(*) FROM review_decision") == [(0,)]
    assert await stack.rows("SELECT count(*) FROM audit_event") == audits
