"""Server-side OIDC client for the BFF (ADR-0082 D1, D2, D6, D7).

Authorization-code flow with PKCE against the confidential authentik client
(`client_secret_basic`). Discovery is cached for an hour. Server-to-IdP calls (discovery,
token, revocation) go to `backchannel_url` when set, so the e2e stack can interpose a
recorder; browser-facing URLs (authorize, end-session) stay exactly as discovered. Every
call has a bounded timeout. No error, repr or log line carries a token or the secret.
"""

from __future__ import annotations

import base64
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import quote, urlencode, urlsplit, urlunsplit

import httpx2 as httpx

ErrorKind = Literal[
    "unavailable", "network", "timeout", "server", "invalid_grant", "rejected", "bad_response"
]
DISCOVERY_TTL_SECONDS = 3600.0
DEFAULT_TIMEOUT_SECONDS = 5.0
SCOPES = "openid profile email offline_access tenant_id"


class OidcError(Exception):
    """A failed IdP interaction. `kind` is stable; the message never has token material."""

    def __init__(self, kind: ErrorKind) -> None:
        self.kind = kind
        super().__init__(kind)


@dataclass(frozen=True, slots=True)
class TokenSet:
    access_token: str = field(repr=False)
    refresh_token: str | None = field(repr=False)
    id_token: str | None = field(repr=False)
    expires_in: int


@dataclass(frozen=True, slots=True)
class Discovery:
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    revocation_endpoint: str | None
    end_session_endpoint: str | None


def origin_swap(url: str, base: str | None) -> str:
    """Rewrites a public IdP URL onto the back-channel origin (same path and query)."""
    if not base:
        return url
    target, source = urlsplit(base), urlsplit(url)
    return urlunsplit((target.scheme, target.netloc, source.path, source.query, source.fragment))


def _issuer_host(issuer: str) -> str:
    return urlsplit(issuer).netloc


def basic_authorization(client_id: str, client_secret: str) -> str:
    """RFC 6749 section 2.3.1: form-urlencode both parts before base64."""
    raw = f"{quote(client_id, safe='')}:{quote(client_secret, safe='')}".encode()
    return "Basic " + base64.b64encode(raw).decode("ascii")


class OidcClient:
    def __init__(
        self,
        *,
        issuer: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        backchannel_url: str | None = None,
        http: httpx.AsyncClient | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._issuer = issuer
        self._client_id = client_id
        self._secret = client_secret
        self._redirect_uri = redirect_uri
        self._backchannel = backchannel_url
        self._http = http or httpx.AsyncClient(timeout=timeout)
        self._timeout = timeout
        self._clock = clock
        self._discovery: Discovery | None = None
        self._discovered_at = 0.0

    def _server_headers(self, **extra: str) -> dict[str, str]:
        """authentik derives the issuer (discovery `issuer`, token `iss`) from the request
        Host. Over a back-channel base URL the Host must stay the public issuer's, or the
        issuer it reports and the `iss` it signs would name the back-channel host."""
        headers = dict(extra)
        if self._backchannel:
            headers["Host"] = _issuer_host(self._issuer)
        return headers

    def __repr__(self) -> str:  # never the secret
        return f"OidcClient(issuer={self._issuer!r}, client_id={self._client_id!r})"

    # ---- discovery ----------------------------------------------------------------

    async def discovery(self) -> Discovery:
        if self._discovery and self._clock() - self._discovered_at < DISCOVERY_TTL_SECONDS:
            return self._discovery
        url = origin_swap(
            self._issuer.rstrip("/") + "/.well-known/openid-configuration", self._backchannel
        )
        try:
            response = await self._http.get(
                url, headers=self._server_headers(), timeout=self._timeout
            )
        except httpx.HTTPError as exc:
            raise OidcError("unavailable") from exc
        if response.status_code != 200:
            raise OidcError("unavailable")
        try:
            doc: dict[str, Any] = response.json()
            if doc["issuer"] != self._issuer:
                raise OidcError("bad_response")
            found = Discovery(
                issuer=doc["issuer"],
                authorization_endpoint=doc["authorization_endpoint"],
                token_endpoint=doc["token_endpoint"],
                jwks_uri=doc["jwks_uri"],
                revocation_endpoint=doc.get("revocation_endpoint"),
                end_session_endpoint=doc.get("end_session_endpoint"),
            )
        except (ValueError, KeyError, TypeError) as exc:
            raise OidcError("bad_response") from exc
        self._discovery, self._discovered_at = found, self._clock()
        return found

    # ---- browser-facing URLs --------------------------------------------------------

    async def authorization_url(
        self, *, state: str, nonce: str, code_challenge: str, prompt_login: bool
    ) -> str:
        discovered = await self.discovery()
        params = {
            "response_type": "code",
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "scope": SCOPES,
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        if prompt_login:
            params["prompt"] = "login"
        return f"{discovered.authorization_endpoint}?{urlencode(params)}"

    async def end_session_url(self) -> str | None:
        """`client_id` only: no `id_token_hint` (no token in a URL), and no `state` or
        `post_logout_redirect_uri`, which authentik 2026.2 does not implement (D7)."""
        discovered = await self.discovery()
        if not discovered.end_session_endpoint:
            return None
        return f"{discovered.end_session_endpoint}?{urlencode({'client_id': self._client_id})}"

    # ---- back-channel grants ----------------------------------------------------------

    async def exchange_code(self, code: str, code_verifier: str) -> TokenSet:
        return await self._token_request(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self._redirect_uri,
                "code_verifier": code_verifier,
            }
        )

    async def refresh(self, refresh_token: str) -> TokenSet:
        return await self._token_request(
            {"grant_type": "refresh_token", "refresh_token": refresh_token}
        )

    async def revoke(self, refresh_token: str) -> None:
        """RFC 7009. A failure is raised, never swallowed: a failed revocation must not be
        reported as success (S0005 AC3)."""
        discovered = await self.discovery()
        if not discovered.revocation_endpoint:
            raise OidcError("rejected")
        try:
            response = await self._http.post(
                origin_swap(discovered.revocation_endpoint, self._backchannel),
                data={"token": refresh_token, "token_type_hint": "refresh_token"},
                headers=self._server_headers(
                    Authorization=basic_authorization(self._client_id, self._secret)
                ),
                timeout=self._timeout,
            )
        except httpx.TimeoutException as exc:
            raise OidcError("timeout") from exc
        except httpx.HTTPError as exc:
            raise OidcError("network") from exc
        if response.status_code >= 500:
            raise OidcError("server")
        if response.status_code >= 300:
            raise OidcError("rejected")

    async def _token_request(self, form: dict[str, str]) -> TokenSet:
        discovered = await self.discovery()
        try:
            response = await self._http.post(
                origin_swap(discovered.token_endpoint, self._backchannel),
                data=form,
                headers=self._server_headers(
                    Authorization=basic_authorization(self._client_id, self._secret)
                ),
                timeout=self._timeout,
            )
        except httpx.TimeoutException as exc:
            raise OidcError("timeout") from exc
        except httpx.HTTPError as exc:
            raise OidcError("network") from exc
        if response.status_code >= 500:
            raise OidcError("server")
        try:
            body = response.json()
        except ValueError as exc:
            raise OidcError("bad_response") from exc
        if response.status_code >= 400:
            kind: ErrorKind = (
                "invalid_grant"
                if isinstance(body, dict) and body.get("error") == "invalid_grant"
                else "rejected"
            )
            raise OidcError(kind)
        try:
            expires_in = int(body["expires_in"])
            return TokenSet(
                access_token=_non_empty(body["access_token"]),
                refresh_token=body.get("refresh_token") or None,
                id_token=body.get("id_token") or None,
                expires_in=expires_in,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise OidcError("bad_response") from exc

    async def jwks_url(self) -> str:
        """Server-to-IdP, so it follows the back-channel base like token and revocation."""
        return origin_swap((await self.discovery()).jwks_uri, self._backchannel)

    async def aclose(self) -> None:
        await self._http.aclose()


def _non_empty(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("empty token")
    return value
