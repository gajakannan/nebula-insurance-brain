"""PKCE S256 (RFC 7636) for the BFF authorization request (ADR-0082 D2)."""

from __future__ import annotations

import base64
import hashlib
import re

_VERIFIER = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")


def code_challenge(verifier: str) -> str:
    """BASE64URL(SHA256(verifier)) without padding."""
    if not _VERIFIER.fullmatch(verifier):
        raise ValueError("a PKCE verifier is 43-128 unreserved characters")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
