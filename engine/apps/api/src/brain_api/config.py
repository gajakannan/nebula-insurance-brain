from __future__ import annotations

import ipaddress
import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from brain_security.bff.token_crypto import KeyRing

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "[::1]"})


class SettingsError(ValueError):
    """Configuration that must stop startup (F0021, ADR-0082)."""


def parse_public_origin(value: str) -> str:
    """Exact `scheme://host[:port]`: no path, query, fragment or userinfo."""
    parts = urlsplit(value)
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.path not in {"", "/"}
        or parts.query
        or parts.fragment
        or parts.username
        or parts.password
    ):
        raise SettingsError("BRAIN_PUBLIC_ORIGIN must be an exact scheme://host[:port] origin")
    return f"{parts.scheme}://{parts.netloc}"


def is_local_origin(origin: str) -> bool:
    return urlsplit(origin).hostname in {h.strip("[]") for h in _LOCAL_HOSTS}


def parse_api_prefix(value: str) -> str:
    if not value.startswith("/") or value.endswith("/") and value != "/" or "//" in value:
        raise SettingsError("BRAIN_PUBLIC_API_PREFIX must start with '/' and not end with '/'")
    return value


def parse_trusted_proxies(
    value: str,
) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    networks = []
    for part in (p.strip() for p in value.split(",")):
        if not part:
            continue
        try:
            networks.append(ipaddress.ip_network(part, strict=False))
        except ValueError as exc:
            raise SettingsError(f"BRAIN_TRUSTED_PROXIES entry {part!r} is not a CIDR") from exc
    return tuple(networks)


def parse_throttle(limit: str, window: str) -> tuple[int, int]:
    try:
        limit_value, window_value = int(limit), int(window)
    except ValueError as exc:
        raise SettingsError("throttle limit and window must be integers") from exc
    if limit_value < 1:
        raise SettingsError("BRAIN_THROTTLE_LIMIT must be at least 1")
    if window_value < 1 or 3600 % window_value != 0:
        # The window is clock-aligned, so it must divide one hour (ADR-0082 D9).
        raise SettingsError("BRAIN_THROTTLE_WINDOW_SECONDS must divide 3600")
    return limit_value, window_value


def _find_upward(start: Path, relative: str) -> str:
    for candidate_dir in (start, *start.parents):
        candidate = candidate_dir / relative
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError(f"{relative} not found by walking up from {start}")


def _optional_upward(start: Path, relative: str) -> str | None:
    try:
        return _find_upward(start, relative)
    except FileNotFoundError:
        return None


@dataclass(frozen=True, slots=True)
class Settings:
    # The `brain_app` and `brain_app_issuer` logins (F0018). Neither has a default: a process
    # that lacks one must not start with another login.
    database_url: str | None = field(repr=False)
    issuer_database_url: str | None = field(repr=False)
    oidc_issuer: str
    oidc_audience: str
    casbin_model_path: str
    casbin_policy_path: str
    identity_profile_path: str
    # Browser session / BFF (F0021, ADR-0082). The BFF is on only with both a client
    # secret and a key ring; the bearer path is unchanged either way.
    public_origin: str = "http://localhost:5173"
    public_api_prefix: str = "/api"
    oidc_client_secret: str | None = field(default=None, repr=False)
    oidc_backchannel_url: str | None = None
    session_keys: KeyRing | None = field(default=None, repr=False)
    trusted_proxies: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...] = ()
    throttle_limit: int = 20
    throttle_window_seconds: int = 60
    experience_flags_path: str | None = None
    experience_routes_path: str | None = None

    @property
    def bff_enabled(self) -> bool:
        return bool(self.oidc_client_secret) and self.session_keys is not None

    @classmethod
    def from_env(cls) -> Settings:
        repo_search_root = Path.cwd()
        model_path = os.environ.get("BRAIN_CASBIN_MODEL_PATH") or _find_upward(
            repo_search_root, "planning-mds/security/policies/model.conf"
        )
        policy_path = os.environ.get("BRAIN_CASBIN_POLICY_PATH") or _find_upward(
            repo_search_root, "planning-mds/security/policies/policy.csv"
        )
        identity_profile_path = os.environ.get("BRAIN_IDENTITY_PROFILE_PATH") or _find_upward(
            repo_search_root, "config/authx-identity-profile.yaml"
        )
        throttle_limit, throttle_window = parse_throttle(
            os.environ.get("BRAIN_THROTTLE_LIMIT", "20"),
            os.environ.get("BRAIN_THROTTLE_WINDOW_SECONDS", "60"),
        )
        raw_keys = os.environ.get("BRAIN_SESSION_KEYS")
        flags = _optional_upward(repo_search_root, "config/experience-flags.yaml")
        routes = _optional_upward(repo_search_root, "config/experience-routes.yaml")
        return cls(
            public_origin=parse_public_origin(
                os.environ.get("BRAIN_PUBLIC_ORIGIN", "http://localhost:5173")
            ),
            public_api_prefix=parse_api_prefix(os.environ.get("BRAIN_PUBLIC_API_PREFIX", "/api")),
            oidc_client_secret=os.environ.get("BRAIN_OIDC_CLIENT_SECRET") or None,
            oidc_backchannel_url=os.environ.get("BRAIN_OIDC_BACKCHANNEL_URL") or None,
            session_keys=KeyRing.parse(raw_keys) if raw_keys else None,
            trusted_proxies=parse_trusted_proxies(os.environ.get("BRAIN_TRUSTED_PROXIES", "")),
            throttle_limit=throttle_limit,
            throttle_window_seconds=throttle_window,
            experience_flags_path=os.environ.get("BRAIN_EXPERIENCE_FLAGS_PATH") or flags,
            experience_routes_path=os.environ.get("BRAIN_EXPERIENCE_ROUTES_PATH") or routes,
            database_url=os.environ.get("BRAIN_DATABASE_URL") or None,
            issuer_database_url=os.environ.get("BRAIN_ISSUER_DATABASE_URL") or None,
            oidc_issuer=os.environ.get(
                "BRAIN_OIDC_ISSUER", "http://localhost:9010/application/o/brain/"
            ),
            oidc_audience=os.environ.get("BRAIN_OIDC_AUDIENCE", "brain"),
            casbin_model_path=model_path,
            casbin_policy_path=policy_path,
            identity_profile_path=identity_profile_path,
        )
