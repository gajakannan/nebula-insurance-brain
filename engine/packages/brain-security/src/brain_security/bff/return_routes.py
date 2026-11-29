"""Sanitized post-sign-in return routes (ADR-0082 D11, F0021-S0001 AC5).

`return_to` is accepted only as a relative path that, after one percent-decoding, matches an
anchored allowlist pattern from `config/experience-routes.yaml`. Anything else becomes `/`.
The decoded, matched string is what is stored and redirected to, so no encoded or
ambiguous form survives.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import unquote

import yaml

DEFAULT_ROUTE = "/"
_MAX_LENGTH = 512
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


class ReturnRouteAllowlist:
    def __init__(self, patterns: Iterable[str]) -> None:
        compiled = []
        for pattern in patterns:
            if not (pattern.startswith("^") and pattern.endswith("$")):
                raise ValueError(f"return-route pattern must be anchored: {pattern!r}")
            compiled.append(re.compile(pattern))
        if not compiled:
            raise ValueError("the return-route allowlist is empty")
        self._patterns = tuple(compiled)

    @classmethod
    def from_file(cls, path: str | Path) -> ReturnRouteAllowlist:
        document = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls(document.get("return_routes", []))

    @property
    def patterns(self) -> tuple[str, ...]:
        return tuple(p.pattern for p in self._patterns)

    def sanitize(self, value: str | None) -> str:
        if not value or len(value) > _MAX_LENGTH:
            return DEFAULT_ROUTE
        decoded = unquote(value)
        if (
            decoded != unquote(decoded)  # double-encoded: refuse rather than guess
            or not decoded.startswith("/")
            or decoded.startswith("//")
            or "\\" in decoded
            or "://" in decoded
            or _CONTROL.search(decoded)
            or len(decoded) > _MAX_LENGTH
        ):
            return DEFAULT_ROUTE
        for pattern in self._patterns:
            if pattern.fullmatch(decoded):
                return decoded
        return DEFAULT_ROUTE
