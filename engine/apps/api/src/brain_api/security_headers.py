"""Baseline response headers for every API response (SEC-03, F0004 SEC-L2).

`X-Content-Type-Options: nosniff` stops browsers from reinterpreting JSON,
problem details or stored content as another type; `Cross-Origin-Resource-Policy:
same-origin` stops other origins from embedding responses. The middleware is pure
ASGI so streamed and error responses are covered too, and it never overrides a
header a route set deliberately. Unhandled exceptions are answered outside user
middleware by Starlette, so the 500 handler in `errors.py` sets these headers
itself.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
}
_ENCODED = [
    (name.lower().encode("latin-1"), value.encode("latin-1"))
    for name, value in SECURITY_HEADERS.items()
]


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                _add_missing(message)
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _add_missing(message: MutableMapping[str, Any]) -> None:
    headers = list(message.get("headers", []))
    present = {name.lower() for name, _ in headers}
    headers.extend((name, value) for name, value in _ENCODED if name not in present)
    message["headers"] = headers


_SESSION_COOKIE_MARK = b"__Host-nebula_session="


class CookieResponseMiddleware:
    """Responses to a request that carries the session cookie are never stored or shared:
    `Cache-Control: no-store` and `Vary: Cookie` (ADR-0082 D5; F0021-S0002). It covers
    errors (401, 403, 429) too, and it adds no CORS header."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not any(
            name == b"cookie" and _SESSION_COOKIE_MARK in value for name, value in scope["headers"]
        ):
            await self.app(scope, receive, send)
            return

        async def send_marked(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() not in {b"cache-control", b"vary"}
                ]
                vary = [
                    value for name, value in message.get("headers", []) if name.lower() == b"vary"
                ]
                joined = b", ".join([*vary, b"Cookie"]) if vary else b"Cookie"
                headers.append((b"cache-control", b"no-store"))
                headers.append((b"vary", joined))
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_marked)
