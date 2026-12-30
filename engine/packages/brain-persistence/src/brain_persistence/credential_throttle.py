"""Rejected-credential counters (F0021-S0008, ADR-0082 D9).

Read first; write only while the count is at or below the limit. A client already over the
limit is answered `throttled` with no write, so a flood does not become a write flood. The
window is clock-aligned (`BRAIN_THROTTLE_WINDOW_SECONDS` divides one hour), so every worker
derives the same `window_start` without coordination.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from brain_persistence import guarded

Verdict = Literal["rejected", "limit_crossed", "throttled"]


@dataclass(frozen=True, slots=True)
class ThrottleDecision:
    """`rejected`: normal 401 plus its authentication event. `limit_crossed`: exactly one
    `rate_limited` event plus 429. `throttled`: 429, no event."""

    verdict: Verdict
    count: int
    retry_after_seconds: int

    @property
    def is_throttled(self) -> bool:
        return self.verdict != "rejected"


def window_start(moment: datetime, window_seconds: int) -> datetime:
    epoch = int(moment.timestamp())
    return datetime.fromtimestamp(epoch - epoch % window_seconds, tz=UTC)


class CredentialThrottle:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        limit: int = 20,
        window_seconds: int = 60,
    ) -> None:
        if limit < 1 or window_seconds < 1 or 3600 % window_seconds != 0:
            raise ValueError("limit must be >= 1 and the window must divide 3600")
        self._factory = session_factory
        self.limit = limit
        self.window_seconds = window_seconds

    def _retry_after(self, start: datetime, moment: datetime) -> int:
        remaining = (start + timedelta(seconds=self.window_seconds) - moment).total_seconds()
        return max(1, int(remaining) + (0 if remaining == int(remaining) else 1))

    async def is_throttled(self, client_key: str, *, now: datetime | None = None) -> bool:
        """Read-only: used by the request path to decide before any credential is judged."""
        moment = now or datetime.now(UTC)
        start = window_start(moment, self.window_seconds)
        async with self._factory() as session:
            count = await session.scalar(
                *guarded.call("rejection_count", client=client_key, window=start)
            )
        return count is not None and count > self.limit

    async def record_rejection(
        self, client_key: str, *, now: datetime | None = None
    ) -> ThrottleDecision:
        moment = now or datetime.now(UTC)
        start = window_start(moment, self.window_seconds)
        retry = self._retry_after(start, moment)
        async with self._factory() as session:
            current = await session.scalar(
                *guarded.call("rejection_count", client=client_key, window=start)
            )
            if current is not None and current > self.limit:
                return ThrottleDecision("throttled", current, retry)  # steady path: no write
            horizon = max(timedelta(minutes=10), timedelta(seconds=10 * self.window_seconds))
            returned = await session.scalar(
                *guarded.call(
                    "count_rejection",
                    client=client_key,
                    window=start,
                    purge_before=moment - horizon,
                )
            )
            assert returned is not None  # an upsert always counts
            await session.commit()
        if returned <= self.limit:
            return ThrottleDecision("rejected", returned, retry)
        if returned == self.limit + 1:
            return ThrottleDecision("limit_crossed", returned, retry)
        return ThrottleDecision("throttled", returned, retry)
