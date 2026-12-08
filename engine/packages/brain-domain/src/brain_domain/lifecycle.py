"""F0010 four-event vocabulary and stable rejection codes (ADR-0083 D7).

Contract validation lives in brain_contracts.lifecycle, above this domain package.
F0018 owns event recording; these definitions have no persistence or workflow.
"""

from enum import StrEnum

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
