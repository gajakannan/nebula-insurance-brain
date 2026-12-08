"""Validate lifecycle payloads without reversing the contracts-to-domain dependency.

WHY: schema validation belongs above the domain vocabulary (F0010 CR-L3).
This module defines no lifecycle persistence or orchestration.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from brain_domain.lifecycle import SUBSTITUTION_CODE, LifecycleEventRejected, LifecycleEventType

from brain_contracts.schema_runtime import ContractError, ContractRef, validate_contract

# Fields that belong to exactly one event type; carrying another type's field is
# substitution, never a harmless extra (ADR-0043 rule 2).
_OWN_FIELDS: dict[LifecycleEventType, frozenset[str]] = {
    LifecycleEventType.SOURCE_WITHDRAWN: frozenset({"document_version_id", "affected_version_ids"}),
    LifecycleEventType.CANONICAL_RETRACTED: frozenset(
        {
            "retracted_version_id",
            "successor_version_id",
            "change_id",
            "review_decision_id",
            "affected_derived_ids",
        }
    ),
    LifecycleEventType.ACCESS_REVOKED: frozenset({"principal_id", "grant_id"}),
    LifecycleEventType.AUTHORIZED_DELETION: frozenset({"deletion_record_id", "tombstone_ids"}),
}
_CONTENT_REMOVED = "REMOVED_OR_TOMBSTONED"


def _substitution(kind: LifecycleEventType, event: Mapping[str, Any]) -> bool:
    foreign = set().union(*(f for t, f in _OWN_FIELDS.items() if t is not kind))
    if foreign & set(event):
        return True
    if "change_reason" in event:
        # No lifecycle event carries a change reason: a deletion that says `retracted`
        # (or a retraction that says `deleted`) is the substitution ADR-0083 D7 refuses.
        return True
    effects = event.get("effects")
    if not isinstance(effects, Mapping):
        return False
    removed = effects.get("evidence_content") == _CONTENT_REMOVED
    if kind is not LifecycleEventType.AUTHORIZED_DELETION and removed:
        return True
    return effects.get("retraction_substitute") is True


def validate_event(event: Mapping[str, Any]) -> LifecycleEventType:
    """Validate one event against `lifecycle-event/v1` and the substitution rules.

    Returns the event type. Raises `LifecycleEventRejected(lifecycle_event_substitution)`
    when one event is dressed as another, and
    `LifecycleEventRejected(lifecycle_event_invalid)` for any other contract violation."""
    try:
        kind = LifecycleEventType(str(event.get("event_type")))
    except ValueError:
        raise LifecycleEventRejected("lifecycle_event_invalid") from None
    if _substitution(kind, event):
        raise LifecycleEventRejected(SUBSTITUTION_CODE)
    try:
        validate_contract(
            ContractRef("lifecycle-event-v1", "1"), dict(event), profile="portable-json/v1"
        )
    except ContractError:
        raise LifecycleEventRejected("lifecycle_event_invalid") from None
    return kind
