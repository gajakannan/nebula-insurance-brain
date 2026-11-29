from __future__ import annotations

import hashlib
import json
import time
from urllib.parse import parse_qs, urlsplit

import httpx2 as httpx
import jwt
import pytest
from brain_security.bff.id_token import verify_id_token
from brain_security.bff.oidc_client import OidcClient, OidcError, basic_authorization
from brain_security.verification import CredentialError
from cryptography.hazmat.primitives.asymmetric import rsa

ISSUER = "http://idp.test/application/o/brain/"
DISCOVERY = {
    "issuer": ISSUER,
    "authorization_endpoint": "http://idp.test/application/o/authorize/",
    "token_endpoint": "http://idp.test/application/o/token/",
    "jwks_uri": ISSUER + "jwks/",
    "revocation_endpoint": "http://idp.test/application/o/revoke/",
    "end_session_endpoint": ISSUER + "end-session/",
}
TOKENS = {"access_token": "AT", "refresh_token": "RT", "id_token": "IT", "expires_in": 300}


class Recorder:
    def __init__(
        self, token_status: int = 200, token_body: dict | None = None, discovery: dict | None = None
    ):
        self.calls: list[httpx.Request] = []
        self.token_status = token_status
        self.token_body = TOKENS if token_body is None else token_body
        self.discovery = DISCOVERY if discovery is None else discovery
        self.revoke_status = 200

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        path = request.url.path
        if path.endswith("openid-configuration"):
            return httpx.Response(200, json=self.discovery)
        if path.endswith("/token/"):
            return httpx.Response(self.token_status, json=self.token_body)
        if path.endswith("/revoke/"):
            return httpx.Response(self.revoke_status)
        return httpx.Response(404)


def client(rec: Recorder, **kw) -> OidcClient:  # type: ignore[no-untyped-def]
    return OidcClient(
        issuer=ISSUER,
        client_id="brain",
        client_secret="s3cret/+=",
        redirect_uri="http://localhost:5173/api/auth/callback",
        http=httpx.AsyncClient(transport=httpx.MockTransport(rec)),
        **kw,
    )


async def test_authorization_url_has_pkce_state_nonce_and_no_secret() -> None:
    url = await client(Recorder()).authorization_url(
        state="S", nonce="N", code_challenge="C", prompt_login=True
    )
    q = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    assert url.startswith(DISCOVERY["authorization_endpoint"])
    assert q["code_challenge_method"] == "S256" and q["code_challenge"] == "C"
    assert q["state"] == "S" and q["nonce"] == "N" and q["prompt"] == "login"
    assert q["response_type"] == "code" and "offline_access" in q["scope"]
    assert "s3cret" not in url and "client_secret" not in url


async def test_exchange_sends_basic_auth_pkce_and_returns_tokens() -> None:
    rec = Recorder()
    tokens = await client(rec).exchange_code("CODE", "V" * 43)
    request = rec.calls[-1]
    body = parse_qs(request.content.decode())
    assert body["grant_type"] == ["authorization_code"] and body["code_verifier"] == ["V" * 43]
    assert request.headers["authorization"] == basic_authorization("brain", "s3cret/+=")
    assert "client_secret" not in request.content.decode()
    assert (tokens.access_token, tokens.refresh_token, tokens.expires_in) == ("AT", "RT", 300)
    assert "AT" not in repr(tokens) and "RT" not in repr(tokens)


def test_basic_authorization_form_encodes_credentials() -> None:
    import base64

    value = basic_authorization("a b", "p:w/d")
    assert base64.b64decode(value.removeprefix("Basic ")) == b"a%20b:p%3Aw%2Fd"


@pytest.mark.parametrize(
    ("status", "body", "kind"),
    [
        (400, {"error": "invalid_grant"}, "invalid_grant"),
        (401, {"error": "invalid_client"}, "rejected"),
        (503, {}, "server"),
        (200, {"access_token": "", "expires_in": 5}, "bad_response"),
        (200, {"access_token": "x"}, "bad_response"),
    ],
)
async def test_token_failures_are_classified(status: int, body: dict, kind: str) -> None:
    with pytest.raises(OidcError) as caught:
        await client(Recorder(status, body)).exchange_code("c", "v" * 43)
    assert caught.value.kind == kind


async def test_network_error_and_unavailable_discovery() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    c = OidcClient(
        issuer=ISSUER,
        client_id="brain",
        client_secret="x",
        redirect_uri="r",
        http=httpx.AsyncClient(transport=httpx.MockTransport(boom)),
    )
    with pytest.raises(OidcError) as caught:
        await c.discovery()
    assert caught.value.kind == "unavailable"


async def test_discovery_is_cached_for_an_hour_and_issuer_must_match() -> None:
    rec = Recorder()
    now = [1000.0]
    c = client(rec, clock=lambda: now[0])
    await c.discovery()
    await c.discovery()
    assert len(rec.calls) == 1
    now[0] += 3601
    await c.discovery()
    assert len(rec.calls) == 2
    with pytest.raises(OidcError) as caught:
        await client(Recorder(discovery={**DISCOVERY, "issuer": "http://evil/"})).discovery()
    assert caught.value.kind == "bad_response"


async def test_backchannel_rewrites_server_calls_but_not_browser_urls() -> None:
    rec = Recorder()
    c = client(rec, backchannel_url="http://recorder:9999")
    await c.exchange_code("c", "v" * 43)
    await c.revoke("RT")
    assert {r.url.host for r in rec.calls} == {"recorder"}
    assert (await c.jwks_url()).startswith("http://recorder:9999/")
    # authentik derives `iss` from Host: every back-channel call keeps the public host.
    assert {r.headers["host"] for r in rec.calls} == {"idp.test"}
    direct = Recorder()
    await client(direct).exchange_code("c", "v" * 43)
    assert {r.headers["host"] for r in direct.calls} == {"idp.test"}  # the URL's own host
    assert (await c.end_session_url()).startswith("http://idp.test/")  # type: ignore[union-attr]
    assert (
        await c.authorization_url(state="s", nonce="n", code_challenge="c", prompt_login=False)
    ).startswith("http://idp.test/")


async def test_end_session_url_has_client_id_only() -> None:
    url = await client(Recorder()).end_session_url()
    assert url == ISSUER + "end-session/?client_id=brain"
    assert "id_token_hint" not in url and "state" not in url and "post_logout" not in url
    no_endpoint = {k: v for k, v in DISCOVERY.items() if k != "end_session_endpoint"}
    assert await client(Recorder(discovery=no_endpoint)).end_session_url() is None


async def test_revoke_success_and_failures() -> None:
    rec = Recorder()
    c = client(rec)
    await c.revoke("RT")
    body = parse_qs(rec.calls[-1].content.decode())
    assert body == {"token": ["RT"], "token_type_hint": ["refresh_token"]}
    rec.revoke_status = 503
    with pytest.raises(OidcError) as server:
        await c.revoke("RT")
    assert server.value.kind == "server"
    rec.revoke_status = 400
    with pytest.raises(OidcError) as rejected:
        await c.revoke("RT")
    assert rejected.value.kind == "rejected"


# ---- ID token -------------------------------------------------------------------------

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FixedKeys:
    def __init__(self, key) -> None:  # type: ignore[no-untyped-def]
        self.key = key

    async def key_for(self, token: str):  # type: ignore[no-untyped-def]
        return self.key.public_key(), "kid-1"


def make(claims: dict | None = None, key=KEY) -> str:  # type: ignore[no-untyped-def]
    now = int(time.time())
    base = {
        "iss": ISSUER,
        "sub": "alice",
        "aud": "brain",
        "exp": now + 300,
        "iat": now,
        "nonce": "N-1",
        "name": "Alice A",
    }
    base.update(claims or {})
    return jwt.encode(
        {k: v for k, v in base.items() if v is not None},
        key,
        algorithm="RS256",
        headers={"kid": "kid-1"},
    )


NONCE = hashlib.sha256(b"N-1").digest()


async def verify(token: str, nonce: bytes = NONCE, keys=None):  # type: ignore[no-untyped-def]
    return await verify_id_token(
        token,
        keys or FixedKeys(KEY),
        issuer=ISSUER,
        client_id="brain",
        algorithms=["RS256"],
        nonce_digest=nonce,
    )


async def test_valid_id_token() -> None:
    claims = await verify(make())
    assert claims.subject == "alice" and claims.display_name == "Alice A"
    assert (
        await verify(make({"name": None, "preferred_username": "alice.t"}))
    ).display_name == "alice.t"
    assert (await verify(make({"name": None}))).display_name is None


@pytest.mark.parametrize(
    ("claims", "code"),
    [
        ({"nonce": "other"}, "nonce_mismatch"),
        ({"nonce": None}, "nonce_mismatch"),
        ({"iss": "http://evil/"}, "wrong_issuer"),
        ({"aud": "someone-else"}, "wrong_audience"),
        ({"exp": int(time.time()) - 10}, "expired"),
        ({"sub": None}, "invalid_claims"),
    ],
)
async def test_id_token_failures(claims: dict, code: str) -> None:
    with pytest.raises(CredentialError) as caught:
        await verify(make(claims))
    assert caught.value.code == code


async def test_signature_and_shape_failures() -> None:
    with pytest.raises(CredentialError) as caught:
        await verify(make(key=OTHER))
    assert caught.value.code == "invalid_signature"
    for bad in ("", "a.b", "not-a-jwt"):
        with pytest.raises(CredentialError):
            await verify(bad)
    hs = jwt.encode(
        {
            "iss": ISSUER,
            "sub": "a",
            "aud": "brain",
            "exp": int(time.time()) + 60,
            "iat": 1,
            "nonce": "N-1",
        },
        "x" * 32,
        algorithm="HS256",
    )
    with pytest.raises(CredentialError) as alg:
        await verify(hs)
    assert alg.value.code in {"invalid_signature", "malformed"}
    assert json.dumps(alg.value.args).find("N-1") == -1
