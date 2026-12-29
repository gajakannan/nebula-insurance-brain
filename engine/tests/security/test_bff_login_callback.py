"""F0021-S0001: sign-in through the BFF (login, callback, session cookie, failure paths).

Real HTTP layer and PostgreSQL; the identity provider is a MockTransport that issues
RSA-signed tokens, so signature, issuer, audience, nonce and principal resolution all run
for real. Nothing here touches authentik (the real-browser proof is S0009)."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlsplit

import httpx2 as httpx
import jwt
import pytest
from brain_persistence.browser_sessions import BrowserSessionStore
from brain_persistence.session import session_scope
from brain_security.bff.oidc_client import OidcClient
from brain_security.bff.return_routes import ReturnRouteAllowlist
from brain_security.bff.token_crypto import KeyRing, TokenCipher, generate_key_ring_entry
from cryptography.hazmat.primitives.asymmetric import rsa
from engine.tests.security.conftest import (
    IDENTITY_PROFILE,
    ISSUER,
    FakeVerifier,
    make_token,
    seed_principal,
)
from sqlalchemy import text

from brain_api.app import create_app
from brain_api.bff import Bff
from brain_api.config import Settings
from brain_api.deps import (
    get_bff,
    get_credential_verifier,
    get_db_session,
    get_identity_profile,
    get_session_factory,
)

ORIGIN = "http://localhost:5173"
UUID = "0b6f2a54-31ad-4f0c-9d0e-5c3a2f1b7e11"
REF = "A" * 22
DISCOVERY = {
    "issuer": ISSUER,
    "authorization_endpoint": "https://authentik.local/application/o/authorize/",
    "token_endpoint": "https://authentik.local/application/o/token/",
    "jwks_uri": ISSUER + "jwks/",
    "revocation_endpoint": "https://authentik.local/application/o/revoke/",
    "end_session_endpoint": ISSUER + "end-session/",
}


@dataclass
class FakeIdp:
    """Issues tokens for codes the test registers after it has seen the nonce."""

    rsa_key: rsa.RSAPrivateKey
    other_key: rsa.RSAPrivateKey
    up: bool = True
    codes: dict[str, dict] = field(default_factory=dict)
    token_calls: int = 0

    def register(
        self, code: str, *, nonce: str, subject: str = "alice", **overrides: object
    ) -> None:
        self.codes[code] = {"nonce": nonce, "sub": subject, **overrides}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if not self.up:
            raise httpx.ConnectError("idp down")
        if request.url.path.endswith("openid-configuration"):
            return httpx.Response(200, json=DISCOVERY)
        if request.url.path.endswith("/token/"):
            self.token_calls += 1
            form = parse_qs(request.content.decode())
            spec = self.codes.get(form["code"][0])
            if spec is None or "code_verifier" not in form:
                return httpx.Response(400, json={"error": "invalid_grant"})
            now = int(time.time())
            id_claims = {
                "iss": spec.get("iss", ISSUER),
                "sub": spec["sub"],
                "aud": spec.get("aud", "brain"),
                "iat": now,
                "exp": now + 300,
                "nonce": spec["nonce"],
                "name": spec.get("name", "Alice A"),
            }
            id_key = self.other_key if spec.get("bad_signature") else self.rsa_key
            id_token = jwt.encode(
                id_claims, id_key, algorithm="RS256", headers={"kid": "test-key-1"}
            )
            access = make_token(
                self.rsa_key, spec.get("access_sub", spec["sub"]), azp=spec.get("azp", "brain")
            )
            return httpx.Response(
                200,
                json={
                    "access_token": access,
                    "refresh_token": "RT-" + spec["sub"],
                    "id_token": id_token,
                    "expires_in": 300,
                },
            )
        return httpx.Response(404)


class FixedKeys:
    def __init__(self, key: rsa.RSAPrivateKey) -> None:
        self.key = key

    async def key_for(self, token: str):  # type: ignore[no-untyped-def]
        return self.key.public_key(), "test-key-1"


@dataclass
class Stack:
    http: httpx.AsyncClient
    idp: FakeIdp
    factory: object
    binding: str | None = None

    async def rows(self, sql: str, **params: object) -> list[tuple]:
        async with session_scope(self.factory) as session:  # type: ignore[arg-type]
            return [tuple(r) for r in (await session.execute(text(sql), params)).all()]

    async def count(self, table: str) -> int:
        return (await self.rows(f"SELECT count(*) FROM {table}"))[0][0]

    async def reasons(self) -> list[str]:
        return [
            r[0]
            for r in await self.rows(
                "SELECT reason_code FROM authentication_event ORDER BY occurred_at"
            )
        ]

    async def start(self, **query: str) -> tuple[httpx.Response, dict[str, str]]:
        response = await self.http.get("/auth/login", params=query)
        # The test client's jar refuses `Secure` cookies over http, so read the header.
        for header in response.headers.get_list("set-cookie"):
            if header.startswith("__Host-nebula_login="):
                self.binding = header.split(";")[0].split("=", 1)[1]
        params = {
            k: v[0]
            for k, v in parse_qs(urlsplit(response.headers.get("location", "")).query).items()
        }
        return response, params

    async def finish(
        self,
        params: dict[str, str],
        code: str = "c1",
        *,
        cookies: dict | None = None,
        binding: str | None = "from-login",
        **idp: object,
    ) -> httpx.Response:
        self.idp.register(code, nonce=params["nonce"], **idp)
        jar = dict(cookies or {})
        if binding == "from-login":
            binding = self.binding
        if binding:
            jar["__Host-nebula_login"] = binding
        return await self.http.get(
            "/auth/callback", params={"code": code, "state": params["state"]}, cookies=jar
        )


@pytest.fixture
async def stack(rsa_key, pg_session_factory, api_pools):  # type: ignore[no-untyped-def]
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    idp = FakeIdp(rsa_key, other)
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
    cipher = TokenCipher(settings.session_keys)  # type: ignore[arg-type]
    oidc = OidcClient(
        issuer=ISSUER,
        client_id="brain",
        client_secret="dev-secret",
        redirect_uri=f"{ORIGIN}/api/auth/callback",
        http=httpx.AsyncClient(transport=httpx.MockTransport(idp)),
    )
    bff = Bff(
        settings=settings,
        store=BrowserSessionStore(api_pools.identities, cipher),
        oidc=oidc,
        return_routes=ReturnRouteAllowlist(["^/$", f"^/reviews/{UUID}$"]),
        _id_token_keys=FixedKeys(rsa_key),
    )
    app = create_app(enable_bff=True)

    async def db():  # type: ignore[no-untyped-def]
        async with api_pools.session() as session:
            yield session

    app.dependency_overrides[get_bff] = lambda: bff
    app.dependency_overrides[get_db_session] = db
    app.dependency_overrides[get_session_factory] = lambda: api_pools.identities
    app.dependency_overrides[get_credential_verifier] = lambda: FakeVerifier(rsa_key)
    app.dependency_overrides[get_identity_profile] = lambda: IDENTITY_PROFILE
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test", follow_redirects=False
    ) as c:
        yield Stack(c, idp, pg_session_factory)


async def test_login_redirect_carries_pkce_state_nonce_and_a_binding_cookie(stack: Stack) -> None:
    response, q = await stack.start(return_to=f"/reviews/{UUID}")
    assert response.status_code == 302 and response.headers["cache-control"] == "no-store"
    assert response.headers["location"].startswith(DISCOVERY["authorization_endpoint"])
    assert q["code_challenge_method"] == "S256" and q["response_type"] == "code"
    assert q["redirect_uri"] == f"{ORIGIN}/api/auth/callback" and "prompt" not in q
    assert len(q["state"]) >= 43 and len(q["nonce"]) >= 43
    cookie = response.headers["set-cookie"]
    assert cookie.startswith("__Host-nebula_login=") and "Max-Age=600" in cookie
    assert {"Secure", "HttpOnly", "Path=/"} <= set(re.split(r";\s*", cookie)) | {"Path=/"}
    assert "samesite=lax" in cookie.lower() and "domain" not in cookie.lower()
    row = (
        await stack.rows(
            "SELECT state_digest, nonce_digest, return_to, mode FROM browser_login_attempt"
        )
    )[0]
    assert row[2] == f"/reviews/{UUID}" and row[3] == "redirect"
    flat = repr(row) + response.text + repr(dict(response.headers))
    assert q["nonce"] not in flat.replace(response.headers["location"], "")


async def test_login_options_and_validation(stack: Stack) -> None:
    _, q = await stack.start(prompt="login")
    assert q["prompt"] == "login"
    for bad in (
        {"mode": "nope"},
        {"prompt": "none"},
        {"mode": "popup"},
        {"mode": "popup", "reauth": "short"},
    ):
        response, _ = await stack.start(**bad)
        assert response.status_code == 400 and response.json()["code"] == "invalid_request"
    ok, _ = await stack.start(mode="popup", reauth=REF)
    assert ok.status_code == 302
    assert (
        await stack.rows("SELECT mode, reauth_ref FROM browser_login_attempt WHERE mode='popup'")
    )[0] == ("popup", REF)


async def test_idp_down_is_503_and_writes_no_attempt(stack: Stack) -> None:
    stack.idp.up = False
    response = await stack.http.get("/auth/login")
    assert response.status_code == 503 and response.json()["code"] == "idp_unavailable"
    assert await stack.count("browser_login_attempt") == 0


async def test_successful_callback_creates_a_session_and_sets_the_cookie(stack: Stack) -> None:
    _, q = await stack.start(return_to=f"/reviews/{UUID}")
    response = await stack.finish(q)
    assert await stack.reasons() == []
    assert (
        response.status_code == 302 and response.headers["location"] == f"{ORIGIN}/reviews/{UUID}"
    )
    cookies = response.headers.get_list("set-cookie")
    session_cookie = next(c for c in cookies if c.startswith("__Host-nebula_session="))
    value = session_cookie.split(";")[0].split("=", 1)[1]
    assert len(value) == 43  # 256 bits, base64url
    attrs = session_cookie.lower()
    assert (
        "secure" in attrs and "httponly" in attrs and "samesite=lax" in attrs and "path=/" in attrs
    )
    assert "domain" not in attrs and "max-age" not in attrs and "expires" not in attrs
    login_clear = next(c for c in cookies if c.startswith("__Host-nebula_login="))
    assert "max-age=0" in login_clear.lower()
    rows = await stack.rows(
        "SELECT issuer, subject, display_name, renewal_count FROM browser_session"
    )
    assert rows == [(ISSUER, "alice", "Alice A", 0)]
    principal = await stack.rows(
        "SELECT p.subject FROM browser_session s JOIN principal p ON p.id = s.principal_id"
    )
    assert principal == [("alice",)]
    assert await stack.reasons() == []


async def test_no_token_or_verifier_reaches_the_browser(stack: Stack) -> None:
    _, q = await stack.start()
    response = await stack.finish(q)
    seen = response.text + repr(dict(response.headers))
    assert "RT-alice" not in seen and "eyJ" not in seen and "code_verifier" not in seen
    stored = await stack.rows(
        "SELECT token_ciphertext, csrf_ciphertext, cookie_digest FROM browser_session"
    )
    flat = repr(stored)
    assert "RT-alice" not in flat and "eyJ" not in flat


async def test_callback_is_single_use(stack: Stack) -> None:
    _, q = await stack.start()
    first = await stack.finish(q)
    again = await stack.finish(q, code="c2")
    assert first.headers["location"] == f"{ORIGIN}/"
    assert again.headers["location"] == f"{ORIGIN}/sign-in-failed"
    assert await stack.count("browser_session") == 1 and await stack.reasons() == ["state_invalid"]


@pytest.mark.parametrize(
    ("label", "reason"),
    [
        ("idp_error", "idp_error"),
        ("unknown_state", "state_invalid"),
        ("wrong_binding", "binding_mismatch"),
        ("no_binding", "binding_mismatch"),
        ("bad_code", "code_exchange_failed"),
        ("bad_nonce", "nonce_mismatch"),
        ("bad_signature", "invalid_signature"),
        ("wrong_audience", "wrong_audience"),
        ("wrong_issuer", "wrong_issuer"),
        ("non_human", "unsupported_token_type"),
    ],
)
async def test_every_failure_fails_closed_with_one_event_and_no_session(
    stack: Stack, label: str, reason: str
) -> None:
    _, q = await stack.start()
    if label == "idp_error":
        response = await stack.http.get(
            "/auth/callback", params={"error": "access_denied", "state": q["state"]}
        )
    elif label == "unknown_state":
        response = await stack.http.get("/auth/callback", params={"code": "c", "state": "unknown"})
    elif label == "wrong_binding":
        response = await stack.finish(q, binding="not-the-binding")
    elif label == "no_binding":
        response = await stack.finish(q, binding=None)
    elif label == "bad_code":
        response = await stack.http.get(
            "/auth/callback",
            params={"code": "never-issued", "state": q["state"]},
            cookies={"__Host-nebula_login": stack.binding},
        )
    elif label == "bad_nonce":
        stack.idp.register("c1", nonce="not-the-nonce")
        response = await stack.http.get(
            "/auth/callback",
            params={"code": "c1", "state": q["state"]},
            cookies={"__Host-nebula_login": stack.binding},
        )
    elif label == "bad_signature":
        response = await stack.finish(q, bad_signature=True)
    elif label == "wrong_audience":
        response = await stack.finish(q, aud="someone-else")
    elif label == "wrong_issuer":
        response = await stack.finish(q, iss="https://evil.example/")
    elif label == "non_human":
        response = await stack.finish(q, azp="service-client", subject="svc")
    else:
        raise AssertionError(label)
    assert (
        response.status_code == 302 and response.headers["location"] == f"{ORIGIN}/sign-in-failed"
    )
    assert not any(
        c.startswith("__Host-nebula_session=") for c in response.headers.get_list("set-cookie")
    )
    assert await stack.count("browser_session") == 0
    assert await stack.reasons() == [reason]
    assert reason not in response.text and reason not in response.headers["location"]


async def test_disabled_principal_is_refused_with_its_reason(stack: Stack) -> None:
    await seed_principal(stack.factory, subject="dora")  # type: ignore[arg-type]
    async with session_scope(stack.factory) as session:  # type: ignore[arg-type]
        await session.execute(
            text("UPDATE principal SET status = 'disabled' WHERE subject = 'dora'")
        )
    _, q = await stack.start()
    response = await stack.finish(q, subject="dora")
    assert response.headers["location"] == f"{ORIGIN}/sign-in-failed"
    assert (
        await stack.reasons() == ["disabled_principal"]
        and await stack.count("browser_session") == 0
    )


async def test_access_and_id_token_subjects_must_match(stack: Stack) -> None:
    _, q = await stack.start()
    response = await stack.finish(q, access_sub="mallory")
    assert response.headers["location"] == f"{ORIGIN}/sign-in-failed"
    assert await stack.reasons() == ["invalid_claims"] and await stack.count("browser_session") == 0


@pytest.mark.parametrize(
    "bad",
    [
        "https://evil.example/",
        "//evil.example",
        "/\\evil",
        "/%2F/evil",
        "/admin",
        f"/reviews/{UUID}?x=1",
        "javascript:1",
    ],
)
async def test_unregistered_return_routes_become_root(stack: Stack, bad: str) -> None:
    _, q = await stack.start(return_to=bad)
    response = await stack.finish(q)
    assert response.headers["location"] == f"{ORIGIN}/"


async def test_new_sign_in_ends_the_previous_session(stack: Stack) -> None:
    _, q1 = await stack.start()
    first = await stack.finish(q1, code="a1")
    old_cookie = next(
        c for c in first.headers.get_list("set-cookie") if c.startswith("__Host-nebula_session=")
    )
    old_value = old_cookie.split(";")[0].split("=", 1)[1]
    _, q2 = await stack.start()
    await stack.finish(q2, code="a2", cookies={"__Host-nebula_session": old_value})
    _, q3 = await stack.start()
    await stack.finish(q3, code="a3", subject="bob", cookies={"__Host-nebula_session": old_value})
    reasons = [
        r[0]
        for r in await stack.rows(
            "SELECT end_reason FROM browser_session WHERE ended_at IS NOT NULL"
        )
    ]
    assert reasons == [
        "replaced"
    ]  # the second sign-in replaced it; the third found it already ended
    live = await stack.rows("SELECT count(*) FROM browser_session WHERE ended_at IS NULL")
    assert live[0][0] == 2


async def test_different_principal_ends_the_old_session_as_principal_changed(stack: Stack) -> None:
    _, q1 = await stack.start()
    first = await stack.finish(q1, code="b1")
    old = next(
        c for c in first.headers.get_list("set-cookie") if c.startswith("__Host-nebula_session=")
    )
    value = old.split(";")[0].split("=", 1)[1]
    _, q2 = await stack.start()
    await stack.finish(q2, code="b2", subject="bob", cookies={"__Host-nebula_session": value})
    ended = await stack.rows(
        "SELECT end_reason, token_ciphertext IS NULL FROM browser_session "
        "WHERE ended_at IS NOT NULL"
    )
    assert ended == [("principal_changed", True)]
    events = [
        r[0] for r in await stack.rows("SELECT event_type FROM session_event ORDER BY occurred_at")
    ]
    assert "ended_principal_changed" in events


async def test_popup_success_page_posts_only_the_ref(stack: Stack) -> None:
    _, q = await stack.start(mode="popup", reauth=REF, return_to="/")
    response = await stack.finish(q)
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/html")
    csp = response.headers["content-security-policy"]
    nonce = re.search(r"script-src 'nonce-([^']+)'", csp).group(1)  # type: ignore[union-attr]
    assert "default-src 'none'" in csp and f'nonce="{nonce}"' in response.text
    assert f'"ref": "{REF}"' in response.text and "nebula.reauth" in response.text
    assert (
        f'postMessage(m,"{ORIGIN}")' in response.text
        and 'BroadcastChannel("nebula-session")' in response.text
    )
    assert "RT-alice" not in response.text and "eyJ" not in response.text
    assert any(
        c.startswith("__Host-nebula_session=") for c in response.headers.get_list("set-cookie")
    )


async def test_popup_failure_page_posts_nothing_and_sets_no_session(stack: Stack) -> None:
    _, q = await stack.start(mode="popup", reauth=REF)
    response = await stack.finish(q, bad_signature=True)
    assert response.status_code == 200 and "<script" not in response.text
    assert "script-src 'none'" in response.headers["content-security-policy"]
    assert "nebula.reauth" not in response.text
    assert not any(
        c.startswith("__Host-nebula_session=") for c in response.headers.get_list("set-cookie")
    )
    assert (
        await stack.reasons() == ["invalid_signature"] and await stack.count("browser_session") == 0
    )
