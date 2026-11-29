from __future__ import annotations

import pytest
from brain_security.bff.token_crypto import generate_key_ring_entry

from brain_api.config import (
    Settings,
    SettingsError,
    is_local_origin,
    parse_api_prefix,
    parse_public_origin,
    parse_throttle,
    parse_trusted_proxies,
)


@pytest.mark.parametrize("window", ["1", "30", "60", "3600"])
def test_throttle_window_must_divide_an_hour(window: str) -> None:
    assert parse_throttle("20", window) == (20, int(window))


@pytest.mark.parametrize(
    ("limit", "window"),
    [("20", "7"), ("20", "0"), ("20", "7200"), ("0", "60"), ("x", "60"), ("20", "y")],
)
def test_throttle_refuses_bad_values(limit: str, window: str) -> None:
    with pytest.raises(SettingsError):
        parse_throttle(limit, window)


@pytest.mark.parametrize(
    "value", ["ftp://x", "http://", "http://h/path", "http://h?q=1", "http://u:p@h", "h:80", ""]
)
def test_public_origin_must_be_exact(value: str) -> None:
    with pytest.raises(SettingsError):
        parse_public_origin(value)


def test_public_origin_normalized_and_local_detection() -> None:
    assert parse_public_origin("http://localhost:4173/") == "http://localhost:4173"
    assert is_local_origin("http://localhost:4173")
    assert is_local_origin("http://127.0.0.1:5173")
    assert not is_local_origin("https://brain.example.com")


def test_api_prefix_and_proxies() -> None:
    assert parse_api_prefix("/api") == "/api"
    for bad in ("api", "/api/", "/a//b"):
        with pytest.raises(SettingsError):
            parse_api_prefix(bad)
    assert len(parse_trusted_proxies("10.0.0.0/8, ::1/128, ")) == 2
    with pytest.raises(SettingsError):
        parse_trusted_proxies("not-a-cidr")


def test_bff_needs_both_secret_and_key_ring(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    for name in ("model.conf", "policy.csv"):
        (tmp_path / "planning-mds/security/policies").mkdir(parents=True, exist_ok=True)
        (tmp_path / "planning-mds/security/policies" / name).write_text("x")
    (tmp_path / "config").mkdir()
    (tmp_path / "config/authx-identity-profile.yaml").write_text("x")
    monkeypatch.chdir(tmp_path)
    for var in ("BRAIN_OIDC_CLIENT_SECRET", "BRAIN_SESSION_KEYS"):
        monkeypatch.delenv(var, raising=False)
    assert not Settings.from_env().bff_enabled
    monkeypatch.setenv("BRAIN_OIDC_CLIENT_SECRET", "super-secret-value")
    assert not Settings.from_env().bff_enabled
    entry = generate_key_ring_entry("k1")
    monkeypatch.setenv("BRAIN_SESSION_KEYS", entry)
    settings = Settings.from_env()
    assert settings.bff_enabled
    assert "super-secret-value" not in repr(settings)
    assert entry.partition(":")[2] not in repr(settings)
    monkeypatch.setenv("BRAIN_THROTTLE_WINDOW_SECONDS", "7")
    with pytest.raises(SettingsError):
        Settings.from_env()
