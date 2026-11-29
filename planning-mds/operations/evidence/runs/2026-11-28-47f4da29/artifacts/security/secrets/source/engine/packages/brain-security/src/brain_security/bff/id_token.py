"""ID-token validation for the authorization-code callback (ADR-0082 D2).

Signature (algorithm from the trusted profile, never the token's own header), issuer,
audience (the confidential client), expiry and the login attempt's `nonce` digest. The
nonce is compared as a SHA-256 digest in constant time: the attempt stores only the digest.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
from dataclasses import dataclass
from typing import Any, Protocol

import jwt
from jwt import PyJWKClient

from brain_security.verification import CredentialError


class SigningKeySource(Protocol):
    async def key_for(self, token: str) -> tuple[Any, str]: ...


class PyJwkKeySource:
    """JWKS-backed key lookup; the blocking `PyJWKClient` runs in a worker thread."""

    def __init__(self, jwks_url: str) -> None:
        self._client = PyJWKClient(jwks_url)

    async def key_for(self, token: str) -> tuple[Any, str]:
        try:
            signing_key = await asyncio.to_thread(self._client.get_signing_key_from_jwt, token)
        except jwt.PyJWKClientError as exc:
            raise CredentialError("invalid_signature", "no trusted signing key") from exc
        except jwt.DecodeError as exc:
            raise CredentialError("malformed", "unparseable token header") from exc
        return signing_key.key, signing_key.key_id or ""


@dataclass(frozen=True, slots=True)
class IdTokenClaims:
    subject: str
    display_name: str | None


def _display_name(payload: dict[str, Any]) -> str | None:
    """`name`, then `preferred_username`; never the subject (ADR-0082 D10)."""
    for claim in ("name", "preferred_username"):
        value = payload.get(claim)
        if isinstance(value, str) and value.strip():
            return value.strip()[:200]
    return None


async def verify_id_token(
    id_token: str,
    keys: SigningKeySource,
    *,
    issuer: str,
    client_id: str,
    algorithms: list[str],
    nonce_digest: bytes,
) -> IdTokenClaims:
    if not id_token or id_token.count(".") != 2:
        raise CredentialError("malformed", "not a compact JWS")
    key, _ = await keys.key_for(id_token)
    try:
        payload = jwt.decode(
            id_token,
            key,
            algorithms=algorithms,
            audience=client_id,
            issuer=issuer,
            options={"require": ["iss", "sub", "aud", "exp", "iat"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise CredentialError("expired", "id token expired") from exc
    except jwt.InvalidAudienceError as exc:
        raise CredentialError("wrong_audience", "audience mismatch") from exc
    except jwt.InvalidIssuerError as exc:
        raise CredentialError("wrong_issuer", "issuer mismatch") from exc
    except jwt.MissingRequiredClaimError as exc:
        raise CredentialError("invalid_claims", "required claim missing") from exc
    except (jwt.InvalidAlgorithmError, jwt.InvalidSignatureError) as exc:
        raise CredentialError("invalid_signature", "signature rejected") from exc
    except jwt.InvalidTokenError as exc:
        raise CredentialError("malformed", "id token rejected") from exc
    nonce = payload.get("nonce")
    if not isinstance(nonce, str) or not hmac.compare_digest(
        hashlib.sha256(nonce.encode("utf-8")).digest(), nonce_digest
    ):
        raise CredentialError("nonce_mismatch", "nonce mismatch")
    subject = payload["sub"]
    if not isinstance(subject, str) or not subject:
        raise CredentialError("invalid_claims", "subject must be a non-empty string")
    return IdTokenClaims(subject=subject, display_name=_display_name(payload))
