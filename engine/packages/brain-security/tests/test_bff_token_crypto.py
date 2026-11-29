from __future__ import annotations

import base64
import uuid

import pytest
from brain_security.bff.token_crypto import (
    DecryptionError,
    KeyRing,
    KeyRingError,
    TokenCipher,
    generate_key_ring_entry,
)


def _ring(*ids: str) -> KeyRing:
    return KeyRing.parse(",".join(generate_key_ring_entry(i) for i in ids))


def test_round_trip_and_nonce_is_fresh() -> None:
    cipher = TokenCipher(_ring("k1"))
    row = uuid.uuid4()
    a, kid = cipher.encrypt(b"secret", row_id=row, purpose="tokens")
    b, _ = cipher.encrypt(b"secret", row_id=row, purpose="tokens")
    assert a != b and kid == "k1"
    assert cipher.decrypt(a, row_id=row, key_id=kid, purpose="tokens") == b"secret"


@pytest.mark.parametrize("change", ["row", "purpose", "key"])
def test_ciphertext_is_bound_to_row_purpose_and_key(change: str) -> None:
    ring = _ring("k1", "k2")
    cipher = TokenCipher(ring)
    row = uuid.uuid4()
    sealed, kid = cipher.encrypt(b"x", row_id=row, purpose="tokens")
    with pytest.raises(DecryptionError):
        cipher.decrypt(
            sealed,
            row_id=uuid.uuid4() if change == "row" else row,
            key_id="k2" if change == "key" else kid,
            purpose="csrf" if change == "purpose" else "tokens",
        )


def test_tampering_and_truncation_are_refused() -> None:
    cipher = TokenCipher(_ring("k1"))
    row = uuid.uuid4()
    sealed, kid = cipher.encrypt(b"x", row_id=row, purpose="pkce")
    flipped = sealed[:-1] + bytes([sealed[-1] ^ 1])
    for bad in (flipped, sealed[:8], b""):
        with pytest.raises(DecryptionError):
            cipher.decrypt(bad, row_id=row, key_id=kid, purpose="pkce")


def test_rotation_first_key_encrypts_all_keys_decrypt() -> None:
    old = generate_key_ring_entry("old")
    new = generate_key_ring_entry("new")
    row = uuid.uuid4()
    sealed, kid = TokenCipher(KeyRing.parse(old)).encrypt(b"t", row_id=row, purpose="tokens")
    rotated = TokenCipher(KeyRing.parse(f"{new},{old}"))
    assert rotated.active_key_id == "new"
    assert rotated.decrypt(sealed, row_id=row, key_id=kid, purpose="tokens") == b"t"
    again, kid2 = rotated.encrypt(b"t", row_id=row, purpose="tokens")
    assert kid2 == "new"
    paired, kid3 = rotated.encrypt(b"c", row_id=row, purpose="csrf", key_id="old")
    assert kid3 == "old" and again != paired


def test_unknown_key_for_encrypt_and_decrypt() -> None:
    cipher = TokenCipher(_ring("k1"))
    row = uuid.uuid4()
    with pytest.raises(KeyRingError):
        cipher.encrypt(b"x", row_id=row, purpose="tokens", key_id="nope")
    with pytest.raises(DecryptionError):
        cipher.decrypt(b"0" * 40, row_id=row, key_id="nope", purpose="tokens")


def test_unknown_purpose_is_refused() -> None:
    with pytest.raises(ValueError):
        TokenCipher(_ring("k1")).encrypt(b"x", row_id=uuid.uuid4(), purpose="other")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "raw",
    [
        "",
        " , ",
        "nokey",
        "K1:" + base64.b64encode(b"0" * 32).decode(),  # uppercase id
        "k1:" + base64.b64encode(b"0" * 31).decode(),  # short key
        "k1:" + base64.b64encode(b"0" * 33).decode(),  # long key
        "k1:not base64!!",
        "k1:"
        + base64.b64encode(b"0" * 32).decode()
        + ",k1:"
        + base64.b64encode(b"1" * 32).decode(),
        ("a" * 33) + ":" + base64.b64encode(b"0" * 32).decode(),
    ],
)
def test_key_ring_refuses_unusable_input(raw: str) -> None:
    with pytest.raises(KeyRingError):
        KeyRing.parse(raw)
