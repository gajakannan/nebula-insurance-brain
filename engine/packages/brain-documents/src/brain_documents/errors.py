"""Stable F0014 refusal reasons (document-profile-design.yaml reason_codes)."""

from __future__ import annotations

from enum import StrEnum


class DocumentReason(StrEnum):
    # intake (S0004)
    DOCUMENT_KIND_REQUIRED = "DOCUMENT_KIND_REQUIRED"
    CLASSIFICATION_CODE_UNKNOWN = "CLASSIFICATION_CODE_UNKNOWN"
    CLASSIFICATION_KEY_UNSUPPORTED = "CLASSIFICATION_KEY_UNSUPPORTED"
    FORM_IDENTIFIER_REQUIRED = "FORM_IDENTIFIER_REQUIRED"
    FORM_IDENTIFIER_INVALID = "FORM_IDENTIFIER_INVALID"
    CHANGE_REASON_REQUIRED = "CHANGE_REASON_REQUIRED"
    CLASSIFICATION_CONFLICT = "CLASSIFICATION_CONFLICT"
    CLASSIFICATION_NOT_FOUND = "CLASSIFICATION_NOT_FOUND"
    # selection (S0005)
    NO_ACTIVE_RELEASE = "NO_ACTIVE_RELEASE"
    NO_PROFILE = "NO_PROFILE"
    AMBIGUOUS_PROFILE = "AMBIGUOUS_PROFILE"
    # packages (S0006)
    PACKAGE_PROFILE_UNKNOWN = "PACKAGE_PROFILE_UNKNOWN"
    PACKAGE_EXISTS = "PACKAGE_EXISTS"
    PACKAGE_NOT_FOUND = "PACKAGE_NOT_FOUND"
    MEMBER_SCOPE_INVALID = "MEMBER_SCOPE_INVALID"
    MEMBER_KIND_INVALID = "MEMBER_KIND_INVALID"
    PACKAGE_MEMBERS_REQUIRED = "PACKAGE_MEMBERS_REQUIRED"
    DECLARATIONS_MEMBER_DUPLICATE = "DECLARATIONS_MEMBER_DUPLICATE"
    POLICY_IDENTIFIER_INVALID = "POLICY_IDENTIFIER_INVALID"
    POLICY_TERM_INVALID = "POLICY_TERM_INVALID"


SELECTION_REJECTIONS = frozenset(
    {DocumentReason.NO_ACTIVE_RELEASE, DocumentReason.NO_PROFILE, DocumentReason.AMBIGUOUS_PROFILE}
)


class DocumentRefused(Exception):
    """A named refusal. `detail` names the key/value or profile, never document content."""

    def __init__(self, reason: DocumentReason, detail: str = "") -> None:
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason.value}: {detail}" if detail else reason.value)


class NotFound(Exception):
    """Absent, denied and cross-scope reads are indistinguishable (S0007 AC3)."""
