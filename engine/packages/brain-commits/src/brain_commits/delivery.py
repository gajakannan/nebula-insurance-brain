"""Consumer-specific outbox delivery (F0018-S0006).

Truth is the canonical commit; a delivery only tells a consumer about it. Every consumer,
version and generation has its own delivery row, so one can never consume another's work.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from brain_contracts.schema_runtime import ContractError, ContractRef, validate_contract
from brain_domain.fact_values import jcs

from brain_commits.ports import DeliveryBacklog, DeliveryStore, LeasedDelivery, Scope

logger = logging.getLogger("brain_commits.delivery")

EVENT_CONTRACT = "semantic-commit-event/v1"
MAX_BACKOFF = timedelta(hours=1)


class FenceLost(Exception):
    """The lease expired and another worker took the delivery."""


class ReceiptMismatch(Exception):
    """The receipt identity already holds different bytes; it is never overwritten."""


class EventUnreadable(Exception):
    """The stored payload is neither a current envelope nor a known legacy event."""


@dataclass(frozen=True, slots=True)
class Consumer:
    consumer_id: str
    version: str


CANONICAL_IDENTIFIERS = Consumer("canonical-identifiers", "v1")
"""The built-in receiver: it records identifiers and a digest, never a projection."""


def source_commit_id(payload: Mapping[str, Any], commit_id: UUID) -> UUID:
    """The AGE source-commit identifier an event reserved. A pre-F0018 event reserved
    none, so its own commit ID stands in; that is the explicit legacy reader."""
    if "contract" not in payload:
        if payload.get("commit_id") != str(commit_id) or "fact_version_ids" not in payload:
            raise EventUnreadable("legacy event")
        return commit_id
    try:
        validate_contract(
            ContractRef("semantic-commit-event-v1", "1"), dict(payload), profile="portable-json/v1"
        )
    except ContractError:
        raise EventUnreadable("event contract") from None
    if payload["commit_id"] != str(commit_id):
        raise EventUnreadable("event commit")
    return UUID(payload["projection_ids"]["age_source_commit"])


def payload_digest(payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(jcs(dict(payload))).hexdigest()


@dataclass(frozen=True, slots=True)
class DeliveryRun:
    delivered: int
    failed: int
    lost: int


class OutboxDeliveryService:
    def __init__(self, store: DeliveryStore, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock

    async def run_once(
        self, consumer: Consumer, generation: int, scope: Scope, limit: int = 100
    ) -> DeliveryRun:
        """Deliver what is due in one tenant and knowledge base. The receipt and the
        acknowledgement share a transaction, so a crash before it leaves the event due
        and a crash after it leaves nothing to do."""
        delivered = failed = lost = 0
        for item in await self._store.lease(
            consumer.consumer_id, consumer.version, generation, scope, limit=limit
        ):
            try:
                await self._store.deliver(
                    item,
                    consumer.consumer_id,
                    consumer.version,
                    generation,
                    scope,
                    age_source_commit_id=source_commit_id(item.payload, item.commit_id),
                    payload_sha256=payload_digest(item.payload),
                )
                delivered += 1
                outcome = "delivered"
            except FenceLost:
                lost += 1
                outcome = "lease_lost"
            except Exception as exc:  # noqa: BLE001 - one bad event must not stop the rest
                outcome = _reason(exc)
                failed += 1
                await self._fail(item, scope, outcome)
            logger.info(
                "outbox_delivery",
                extra={
                    "event_id": str(item.event_id),
                    "consumer": f"{consumer.consumer_id}/{consumer.version}",
                    "generation": generation,
                    "outcome": outcome,
                },
            )
        return DeliveryRun(delivered, failed, lost)

    async def _fail(self, item: LeasedDelivery, scope: Scope, reason: str) -> None:
        backoff = min(timedelta(seconds=2 ** min(item.attempts, 12)), MAX_BACKOFF)
        try:
            await self._store.fail(item, scope, reason=reason, retry_at=self._clock() + backoff)
        except FenceLost:
            # Another worker owns it now; its own outcome is the one that counts.
            return

    async def backlog(self, consumer: Consumer, generation: int, scope: Scope) -> DeliveryBacklog:
        return await self._store.backlog(consumer.consumer_id, consumer.version, generation, scope)


def _reason(exc: Exception) -> str:
    """A fixed code: an exception message can quote stored data."""
    if isinstance(exc, ReceiptMismatch):
        return "receipt_mismatch"
    if isinstance(exc, EventUnreadable):
        return "event_unreadable"
    return "receiver_failed"
