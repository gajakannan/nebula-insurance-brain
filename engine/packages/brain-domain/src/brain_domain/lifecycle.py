"""F0010 four-event lifecycle vocabulary (Proposed ADR-0083 D7, ADR-0043 rule 2).

Source withdrawal, canonical retraction, access revocation and authorized deletion
are four distinct events with distinct effects. This module is the definition only:
a pure validator over `lifecycle-event/v1`. F0010 commits only the retraction
(through the change policy); F0018 records the other three, and F0026 proves
deletion and restore. No persistence, workflow or I/O happens here."""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum
from typing import Any

SUBSTITUTION_CODE = "lifecycle_event_substitution"


class LifecycleEventType(StrEnum):
    SOURCE_WITHDRAWN = "SOURCE_WITHDRAWN"
    CANONICAL_RETRACTED = "CANONICAL_RETRACTED"
    ACCESS_REVOKED = "ACCESS_REVOKED"
    AUTHORIZED_DELETION = "AUTHORIZED_DELETION"


class LifecycleEventRejected(Exception):
    """A lifecycle event that violates the vocabulary. `code` is a stable wire code and
    the exception carries no payload text."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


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
    # `brain-contracts` depends on this package, so the contract runtime is imported at
    # call time: the domain stays import-pure and no package import cycle exists.
    from brain_contracts.schema_runtime import ContractError, ContractRef, validate_contract

    try:
        validate_contract(
            ContractRef("lifecycle-event-v1", "1"), dict(event), profile="portable-json/v1"
        )
    except ContractError:
        raise LifecycleEventRejected("lifecycle_event_invalid") from None
    return kind
