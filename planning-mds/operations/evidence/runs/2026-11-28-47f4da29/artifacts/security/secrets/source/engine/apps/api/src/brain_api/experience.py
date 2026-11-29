"""Shell feature flags (F0021-S0007 AC4, ADR-0082 D10): read from the committed
`config/experience-flags.yaml` and re-read whenever its modification time changes, so a flag
change needs no rebuild or restart. A missing or invalid file yields no flags (all off)."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)
_KEY = re.compile(r"^[a-z][a-z0-9-]{0,63}$")


class FlagReader:
    def __init__(self, path: str | Path | None) -> None:
        self._path = Path(path) if path else None
        self._mtime_ns: int | None = None
        self._flags: dict[str, bool] = {}

    def read(self) -> dict[str, bool]:
        if self._path is None:
            return {}
        try:
            mtime = self._path.stat().st_mtime_ns
        except OSError:
            self._mtime_ns, self._flags = None, {}
            return {}
        if mtime != self._mtime_ns:
            self._flags = self._load()
            self._mtime_ns = mtime
        return dict(self._flags)

    def _load(self) -> dict[str, bool]:
        assert self._path is not None
        try:
            document = yaml.safe_load(self._path.read_text(encoding="utf-8"))
            raw = document["flags"]
            if not isinstance(raw, dict):
                raise TypeError("flags must be a mapping")
            return {
                key: value
                for key, value in raw.items()
                if isinstance(key, str) and _KEY.fullmatch(key) and isinstance(value, bool)
            }
        except (OSError, KeyError, TypeError, yaml.YAMLError):
            logger.error("experience_flags_invalid", extra={"path": str(self._path)})
            return {}
