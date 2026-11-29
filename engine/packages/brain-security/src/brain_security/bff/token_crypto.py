"""AES-256-GCM key ring for session tokens, the CSRF secret and the PKCE verifier.

ADR-0082 D3: `BRAIN_SESSION_KEYS` is an ordered `kid:base64key` list. The first key
encrypts, every key decrypts, so keys rotate without ending sessions. The additional
authenticated data binds a ciphertext to its row, its key ID and its purpose, so a
ciphertext copied to another row or purpose fails authentication.
"""

from __future__ import annotations

import base64
import binascii
import os
import re
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

Purpose = Literal["tokens", "csrf", "pkce"]
_PURPOSES: frozenset[str] = frozenset({"tokens", "csrf", "pkce"})
_KEY_ID = re.compile(r"^[a-z0-9-]{1,32}$")
_NONCE_BYTES = 12
_KEY_BYTES = 32


class KeyRingError(ValueError):
    """The configured key ring is unusable; startup must refuse it."""


class DecryptionError(Exception):
    """A ciphertext did not authenticate (wrong key, row, purpose or tampering).

    Carries no ciphertext, key or plaintext material."""


@dataclass(frozen=True, slots=True)
class KeyRing:
    """Ordered keys; `keys[0]` encrypts."""

    keys: tuple[tuple[str, bytes], ...]

    @classmethod
    def parse(cls, raw: str) -> KeyRing:
        entries = [part.strip() for part in raw.split(",") if part.strip()]
        if not entries:
            raise KeyRingError("the session key ring is empty")
        seen: set[str] = set()
        parsed: list[tuple[str, bytes]] = []
        for entry in entries:
            key_id, separator, encoded = entry.partition(":")
            if not separator or not _KEY_ID.fullmatch(key_id):
                raise KeyRingError("each session key must be 'kid:base64key' with a valid key ID")
            if key_id in seen:
                raise KeyRingError(f"duplicate session key ID {key_id!r}")
            try:
                key = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise KeyRingError(f"session key {key_id!r} is not valid base64") from exc
            if len(key) != _KEY_BYTES:
                raise KeyRingError(f"session key {key_id!r} must be exactly 32 bytes")
            seen.add(key_id)
            parsed.append((key_id, key))
        return cls(tuple(parsed))

    @property
    def active_key_id(self) -> str:
        return self.keys[0][0]

    def key(self, key_id: str) -> bytes | None:
        for candidate_id, key in self.keys:
            if candidate_id == key_id:
                return key
        return None


def associated_data(row_id: uuid.UUID, key_id: str, purpose: Purpose) -> bytes:
    if purpose not in _PURPOSES:
        raise ValueError(f"unknown purpose {purpose!r}")
    return row_id.bytes + key_id.encode("ascii") + b"\x00" + purpose.encode("ascii")


class TokenCipher:
    def __init__(self, ring: KeyRing) -> None:
        self._ring = ring

    @property
    def active_key_id(self) -> str:
        return self._ring.active_key_id

    def encrypt(
        self,
        plaintext: bytes,
        *,
        row_id: uuid.UUID,
        purpose: Purpose,
        key_id: str | None = None,
    ) -> tuple[bytes, str]:
        """Return `(nonce || ciphertext, key_id)`. Defaults to the active key; pass
        `key_id` to keep a bundle's token and CSRF ciphertexts under one key."""
        used = key_id or self._ring.active_key_id
        key = self._ring.key(used)
        if key is None:
            raise KeyRingError(f"unknown session key ID {used!r}")
        nonce = os.urandom(_NONCE_BYTES)
        sealed = AESGCM(key).encrypt(nonce, plaintext, associated_data(row_id, used, purpose))
        return nonce + sealed, used

    def decrypt(
        self, ciphertext: bytes, *, row_id: uuid.UUID, key_id: str, purpose: Purpose
    ) -> bytes:
        key = self._ring.key(key_id)
        if key is None or len(ciphertext) <= _NONCE_BYTES:
            raise DecryptionError("ciphertext cannot be decrypted")
        nonce, sealed = ciphertext[:_NONCE_BYTES], ciphertext[_NONCE_BYTES:]
        try:
            return AESGCM(key).decrypt(nonce, sealed, associated_data(row_id, key_id, purpose))
        except InvalidTag as exc:
            raise DecryptionError("ciphertext cannot be decrypted") from exc


def generate_key_ring_entry(key_id: str) -> str:
    """Helper for dev tooling and tests: a fresh `kid:base64key` entry."""
    if not _KEY_ID.fullmatch(key_id):
        raise KeyRingError("invalid key ID")
    return f"{key_id}:{base64.b64encode(os.urandom(_KEY_BYTES)).decode('ascii')}"


def parse_many(entries: Iterable[str]) -> KeyRing:
    return KeyRing.parse(",".join(entries))
