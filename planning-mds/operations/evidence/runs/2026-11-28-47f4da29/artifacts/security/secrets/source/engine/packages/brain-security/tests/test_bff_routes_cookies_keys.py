from __future__ import annotations

import ipaddress

import pytest
from brain_security.bff.client_key import resolve_client_key
from brain_security.bff.cookies import LOGIN, LOGOUT, SESSION
from brain_security.bff.pkce import code_challenge
from brain_security.bff.return_routes import ReturnRouteAllowlist

UUID = "0b6f2a54-31ad-4f0c-9d0e-5c3a2f1b7e11"
ALLOW = ReturnRouteAllowlist(["^/$", f"^/reviews/{UUID}$"])


def nets(*cidrs: str):  # type: ignore[no-untyped-def]
    return tuple(ipaddress.ip_network(c) for c in cidrs)


def test_pkce_challenge_matches_rfc_7636_appendix_b() -> None:
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    assert code_challenge(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
    with pytest.raises(ValueError):
        code_challenge("short")
    with pytest.raises(ValueError):
        code_challenge("a" * 43 + " ")


@pytest.mark.parametrize(
    "value",
    [
        "/",
        f"/reviews/{UUID}",
        f"/reviews/{UUID.upper().lower()}",
    ],
)
def test_registered_routes_pass(value: str) -> None:
    assert ALLOW.sanitize(value) == value


def test_percent_encoded_registered_route_is_returned_decoded() -> None:
    assert ALLOW.sanitize("%2Freviews%2F" + UUID) == f"/reviews/{UUID}"


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "https://evil.example/",
        "http://localhost/",
        "//evil.example/",
        "/\\evil.example",
        "\\\\evil.example",
        "javascript:alert(1)",
        "/%2F/evil.example",  # decodes to //evil
        "%2F%2Fevil.example",
        "/%252Freviews",  # double-encoded
        "/reviews",  # unregistered
        f"/reviews/{UUID}/extra",
        f"/reviews/{UUID}?x=1",
        "/reviews/not-a-uuid",
        "/%0d%0aLocation:%20x",
        "/\x00",
        "/" + "a" * 600,
        "/path?next=https://evil",
        "/..%2F..%2Fadmin",
        "/https://evil",
    ],
)
def test_everything_else_becomes_root(value: str | None) -> None:
    assert ALLOW.sanitize(value) == "/"


def test_allowlist_must_be_anchored_and_nonempty() -> None:
    with pytest.raises(ValueError):
        ReturnRouteAllowlist(["/reviews"])
    with pytest.raises(ValueError):
        ReturnRouteAllowlist([])


def test_shipped_allowlist_file_loads() -> None:
    from pathlib import Path

    root = next(
        p
        for p in Path(__file__).resolve().parents
        if (p / "config/experience-routes.yaml").is_file()
    )
    shipped = ReturnRouteAllowlist.from_file(root / "config/experience-routes.yaml")
    assert (
        shipped.sanitize("/") == "/" and shipped.sanitize(f"/reviews/{UUID}") == f"/reviews/{UUID}"
    )
    assert shipped.sanitize("/admin") == "/"


def test_cookie_attributes() -> None:
    for spec, max_age in ((SESSION, None), (LOGIN, 600), (LOGOUT, 180)):
        kwargs = spec.set_kwargs("v")
        assert kwargs["key"].startswith("__Host-")  # type: ignore[union-attr]
        assert kwargs["secure"] is True and kwargs["httponly"] is True
        assert kwargs["samesite"] == "lax" and kwargs["path"] == "/"
        assert "domain" not in kwargs and kwargs["max_age"] == max_age
        clear = spec.clear_kwargs()
        assert {k: v for k, v in clear.items() if k != "key"} == {
            "path": "/",
            "secure": True,
            "httponly": True,
            "samesite": "lax",
        }


def test_client_key_ignores_spoofed_header_from_untrusted_peer() -> None:
    assert resolve_client_key("203.0.113.9", "1.2.3.4", nets("10.0.0.0/8")) == "203.0.113.9"
    assert resolve_client_key("203.0.113.9", "1.2.3.4", ()) == "203.0.113.9"


def test_client_key_reads_rightmost_untrusted_hop_from_a_trusted_proxy() -> None:
    trusted = nets("127.0.0.1/32", "10.0.0.0/8")
    assert resolve_client_key("127.0.0.1", "198.51.100.7", trusted) == "198.51.100.7"
    # The client prepends a fake entry; the proxy appends the real peer, read from the right.
    assert resolve_client_key("127.0.0.1", "6.6.6.6, 198.51.100.7", trusted) == "198.51.100.7"
    assert resolve_client_key("127.0.0.1", "198.51.100.7, 10.1.1.1", trusted) == "198.51.100.7"
    assert resolve_client_key("127.0.0.1", "10.1.1.1", trusted) == "127.0.0.1"


def test_client_key_degrades_safely() -> None:
    trusted = nets("127.0.0.1/32")
    assert resolve_client_key("127.0.0.1", "garbage", trusted) == "127.0.0.1"
    assert resolve_client_key("127.0.0.1", None, trusted) == "127.0.0.1"
    assert resolve_client_key(None, "1.2.3.4", trusted) == "unknown"
    assert resolve_client_key("not-an-ip", None, trusted) == "unknown"
    assert resolve_client_key("::1", "2001:db8::1", nets("::1/128")) == "2001:db8::1"
