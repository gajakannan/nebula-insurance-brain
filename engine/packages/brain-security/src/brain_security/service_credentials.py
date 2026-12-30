"""Service credentials of non-interactive processes (F0018-S0009).

The worker proves who it is with a token from the configured issuer. The credential file
is the only stored secret; the token stays in memory and is renewed before it expires.
No error, repr or log line carries either.
"""

from __future__ import annotations

import json
import os
import stat
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any

import httpx2 as httpx

from brain_security.bff.oidc_client import (
    DEFAULT_TIMEOUT_SECONDS,
    basic_authorization,
    origin_swap,
)
from brain_security.verification import CredentialError, OidcJwksVerifier, VerifiedCredential

RENEW_BEFORE_SECONDS = 60.0
SCOPES = "openid profile"
_FIELDS = (
    frozenset({"client_id", "client_secret"}),
    frozenset({"client_id", "username", "password"}),
)


class ServiceCredentialError(Exception):
    """`credential_file_invalid`, `credential_file_permissions`, `issuer_unavailable`,
    `credential_rejected` or `token_rejected`."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ServiceCredential:
    """A confidential client, or a service account with an application password."""

    client_id: str
    client_secret: str | None = field(default=None, repr=False)
    username: str | None = None
    password: str | None = field(default=None, repr=False)

    def form(self) -> dict[str, str]:
        form = {"grant_type": "client_credentials", "scope": SCOPES}
        if self.username and self.password:
            form |= {
                "client_id": self.client_id,
                "username": self.username,
                "password": self.password,
            }
        return form

    def headers(self) -> dict[str, str]:
        if self.client_secret is None:
            return {}
        return {"Authorization": basic_authorization(self.client_id, self.client_secret)}


def read_private_file(path: Path) -> str:
    """The text of a regular file that only its owner can access."""
    try:
        # WHY: the checks and the read use one descriptor, so the file cannot be
        # swapped between them.
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), encoding="utf-8") as file:
            status = os.fstat(file.fileno())
            if not stat.S_ISREG(status.st_mode) or status.st_uid != os.geteuid():
                raise ServiceCredentialError("credential_file_permissions")
            if stat.S_IMODE(status.st_mode) & 0o077:
                raise ServiceCredentialError("credential_file_permissions")
            return file.read()
    except (OSError, ValueError):
        raise ServiceCredentialError("credential_file_invalid") from None


def load_service_credential(path: Path) -> ServiceCredential:
    text = read_private_file(path)
    try:
        document = json.loads(text)
    except ValueError:
        raise ServiceCredentialError("credential_file_invalid") from None
    if (
        not isinstance(document, dict)
        or frozenset(document) not in _FIELDS
        or not all(isinstance(v, str) and v for v in document.values())
    ):
        raise ServiceCredentialError("credential_file_invalid")
    return ServiceCredential(**document)


class ServiceTokenSource:
    """Exchanges the credential for an access token and verifies it as the API does."""

    def __init__(
        self,
        credential: ServiceCredential,
        verifier: OidcJwksVerifier,
        *,
        backchannel_url: str | None = None,
        http: httpx.Client | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._credential = credential
        self._verifier = verifier
        self._backchannel = backchannel_url
        self._http = http or httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS)
        self._clock = clock
        self._current: VerifiedCredential | None = None
        self._lock = Lock()

    def current(self) -> VerifiedCredential:
        """The verified identity; it is renewed once its token is about to expire."""
        with self._lock:
            held = self._current
            if held and held.expires_at.timestamp() - self._clock() > RENEW_BEFORE_SECONDS:
                return held
            self._current = None
            token = self._exchange()
            try:
                self._current = self._verifier.verify_token(token)
            except CredentialError:
                raise ServiceCredentialError("token_rejected") from None
            return self._current

    def _exchange(self) -> str:
        issuer = self._verifier.profile.issuer
        discovery = self._request(
            "GET", issuer.rstrip("/") + "/.well-known/openid-configuration", issuer
        )
        endpoint = discovery.get("token_endpoint")
        if discovery.get("issuer") != issuer or not isinstance(endpoint, str):
            raise ServiceCredentialError("issuer_unavailable")
        token = self._request(
            "POST",
            endpoint,
            issuer,
            data=self._credential.form(),
            headers=self._credential.headers(),
        ).get("access_token")
        if not isinstance(token, str) or not token:
            raise ServiceCredentialError("issuer_unavailable")
        return token

    def _request(
        self,
        method: str,
        url: str,
        issuer: str,
        *,
        headers: dict[str, str] | None = None,
        **kw: Any,
    ) -> dict[str, Any]:
        sent = dict(headers or {})
        if self._backchannel:
            # authentik names itself after the Host header, so it stays the public one.
            sent["Host"] = httpx.URL(issuer).netloc.decode()
        try:
            response = self._http.request(
                method, origin_swap(url, self._backchannel), headers=sent, **kw
            )
            if response.status_code in {400, 401, 403}:
                raise ServiceCredentialError("credential_rejected")
            if response.status_code != 200:
                raise ServiceCredentialError("issuer_unavailable")
            document = response.json()
        except (httpx.HTTPError, ValueError):
            raise ServiceCredentialError("issuer_unavailable") from None
        if not isinstance(document, dict):
            raise ServiceCredentialError("issuer_unavailable")
        return document
