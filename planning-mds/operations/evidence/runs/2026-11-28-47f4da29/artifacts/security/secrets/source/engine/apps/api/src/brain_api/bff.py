"""Composition of the browser-session BFF (F0021, ADR-0082 D1): built only when the client
secret and the session key ring are both configured. Tests compose their own `Bff`."""

from __future__ import annotations

from dataclasses import dataclass, field

from brain_persistence.browser_sessions import BrowserSessionStore
from brain_security.bff.id_token import PyJwkKeySource, SigningKeySource
from brain_security.bff.oidc_client import OidcClient
from brain_security.bff.return_routes import DEFAULT_ROUTE, ReturnRouteAllowlist
from brain_security.bff.token_crypto import TokenCipher
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from brain_api.config import Settings
from brain_api.experience import FlagReader

CLIENT_ID = "brain"


@dataclass
class Bff:
    settings: Settings
    store: BrowserSessionStore
    oidc: OidcClient
    return_routes: ReturnRouteAllowlist
    client_id: str = CLIENT_ID
    flags: FlagReader = field(default_factory=lambda: FlagReader(None))
    _id_token_keys: SigningKeySource | None = field(default=None, repr=False)

    @property
    def callback_url(self) -> str:
        return f"{self.settings.public_origin}{self.settings.public_api_prefix}/auth/callback"

    def shell_url(self, path: str) -> str:
        """Absolute URL of a shell page on the public origin."""
        return f"{self.settings.public_origin}{path if path.startswith('/') else DEFAULT_ROUTE}"

    async def id_token_keys(self) -> SigningKeySource:
        if self._id_token_keys is None:
            self._id_token_keys = PyJwkKeySource(await self.oidc.jwks_url())
        return self._id_token_keys


def build_bff(settings: Settings, session_factory: async_sessionmaker[AsyncSession]) -> Bff | None:
    if not settings.bff_enabled or settings.session_keys is None or not settings.oidc_client_secret:
        return None
    if settings.experience_routes_path is None:
        raise RuntimeError("config/experience-routes.yaml is required when the BFF is enabled")
    callback = f"{settings.public_origin}{settings.public_api_prefix}/auth/callback"
    return Bff(
        settings=settings,
        store=BrowserSessionStore(session_factory, TokenCipher(settings.session_keys)),
        oidc=OidcClient(
            issuer=settings.oidc_issuer,
            client_id=CLIENT_ID,
            client_secret=settings.oidc_client_secret,
            redirect_uri=callback,
            backchannel_url=settings.oidc_backchannel_url,
        ),
        return_routes=ReturnRouteAllowlist.from_file(settings.experience_routes_path),
        flags=FlagReader(settings.experience_flags_path),
    )
