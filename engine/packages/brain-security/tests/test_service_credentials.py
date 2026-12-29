"""F0018-S0009: the worker's identity comes from a verified token, never from a setting."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx2 as httpx
import pytest
from brain_security.service_credentials import (
    ServiceCredential,
    ServiceCredentialError,
    ServiceTokenSource,
    load_service_credential,
)
from brain_security.verification import CredentialError, OidcJwksVerifier, VerifiedCredential

ISSUER = "https://idp.example/application/o/brain/"
SECRET = "synthetic-secret-value"


def credential_file(tmp_path: Path, document: object, mode: int = 0o600) -> Path:
    path = tmp_path / "worker.json"
    path.write_text(document if isinstance(document, str) else json.dumps(document))
    path.chmod(mode)
    return path


def test_only_a_private_regular_file_is_read(tmp_path: Path) -> None:
    good = {"client_id": "worker", "client_secret": SECRET}
    loaded = load_service_credential(credential_file(tmp_path, good))
    assert loaded == ServiceCredential("worker", SECRET)
    assert SECRET not in repr(loaded)
    for mode in (0o640, 0o604, 0o644):
        with pytest.raises(ServiceCredentialError, match="credential_file_permissions"):
            load_service_credential(credential_file(tmp_path, good, mode))
    link = tmp_path / "link"
    link.symlink_to(credential_file(tmp_path, good))
    for path in (link, tmp_path / "absent"):
        with pytest.raises(ServiceCredentialError, match="credential_file_invalid"):
            load_service_credential(path)


@pytest.mark.parametrize(
    "document",
    [
        "not json",
        [],
        {"client_id": "worker"},
        {"client_id": "worker", "client_secret": ""},
        {"client_id": "worker", "client_secret": 1},
        {"client_id": "worker", "client_secret": SECRET, "scope": "admin"},
        {"client_id": "worker", "username": "x"},
    ],
)
def test_an_unusable_document_is_refused_without_quoting_it(
    tmp_path: Path, document: object
) -> None:
    with pytest.raises(ServiceCredentialError) as refused:
        load_service_credential(credential_file(tmp_path, document))
    assert str(refused.value) == "credential_file_invalid"
    assert refused.value.__cause__ is None


class Verifier(OidcJwksVerifier):
    """Accepts `token-N` as an identity that expires after `lifetime`."""

    def __init__(self, lifetime: timedelta) -> None:
        super().__init__(issuer=ISSUER, audience="brain")
        self.lifetime = lifetime

    def verify_token(self, bearer_token: str) -> VerifiedCredential:
        if not bearer_token.startswith("token-"):
            raise CredentialError("invalid_signature")
        now = datetime.now(UTC)
        return VerifiedCredential(ISSUER, bearer_token, "brain", now + self.lifetime, None, "k")


class Issuer:
    def __init__(self, **override: object) -> None:
        self.requests: list[httpx.Request] = []
        self.override = override
        self.issued = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.method == "GET":
            document = {"issuer": ISSUER, "token_endpoint": "https://idp.example/token/"}
            return httpx.Response(200, json={**document, **self.override})  # type: ignore[dict-item]
        self.issued += 1
        status = int(str(self.override.get("status", 200)))
        return httpx.Response(status, json={"access_token": f"token-{self.issued}"})


def source(issuer: Issuer, lifetime=timedelta(minutes=5), credential=None, **kwargs):  # type: ignore[no-untyped-def]
    return ServiceTokenSource(
        credential or ServiceCredential("worker", SECRET),
        Verifier(lifetime),
        http=httpx.Client(transport=httpx.MockTransport(issuer)),
        **kwargs,
    )


def test_the_token_is_held_and_renewed_before_it_expires() -> None:
    issuer = Issuer()
    held = source(issuer)
    assert [held.current().subject, held.current().subject] == ["token-1", "token-1"]
    renewing = source(Issuer(), lifetime=timedelta(seconds=30))
    assert [renewing.current().subject, renewing.current().subject] == ["token-1", "token-2"]


def test_the_secret_travels_in_the_token_request_only() -> None:
    issuer = Issuer()
    source(issuer, backchannel_url="http://idp:9000").current()
    discovery, exchange = issuer.requests
    assert discovery.url.host == exchange.url.host == "idp"
    assert discovery.headers["host"] == exchange.headers["host"] == "idp.example"
    assert "authorization" not in discovery.headers
    assert exchange.headers["authorization"].startswith("Basic ")
    assert b"grant_type=client_credentials" in exchange.content
    account = Issuer()
    source(account, credential=ServiceCredential("brain", None, "brain-service", SECRET)).current()
    assert "authorization" not in account.requests[1].headers
    assert b"username=brain-service" in account.requests[1].content


@pytest.mark.parametrize(
    ("override", "code"),
    [
        ({"status": 401}, "credential_rejected"),
        ({"status": 400}, "credential_rejected"),
        ({"status": 503}, "issuer_unavailable"),
        ({"issuer": "https://other.example/"}, "issuer_unavailable"),
        ({"token_endpoint": None}, "issuer_unavailable"),
    ],
)
def test_a_failed_exchange_establishes_no_identity(override: dict, code: str) -> None:
    with pytest.raises(ServiceCredentialError, match=code):
        source(Issuer(**override)).current()


def test_an_unverifiable_token_and_an_unreachable_issuer_are_refused() -> None:
    class Forged(Issuer):
        def __call__(self, request: httpx.Request) -> httpx.Response:
            response = super().__call__(request)
            if request.method == "POST":
                return httpx.Response(200, json={"access_token": "forged"})
            return response

    with pytest.raises(ServiceCredentialError, match="token_rejected"):
        source(Forged()).current()

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ServiceCredentialError, match="issuer_unavailable") as refused:
        source(down).current()  # type: ignore[arg-type]
    assert SECRET not in repr(refused.value)
