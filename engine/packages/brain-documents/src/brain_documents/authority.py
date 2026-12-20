"""Fail-closed multi-artifact authority (ADR-0085 D6, rework D8; S0006 AC7, S0007 AC3)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from uuid import UUID


class AuthorityDenied(PermissionError):
    """At least one key was denied, or there was nothing to decide on."""


def require_all(decide: Callable[[Sequence[UUID]], Sequence[bool]], keys: Sequence[UUID]) -> None:
    """Allow only when every key is decided and allowed.

    An empty key list is denied before `decide` is called: with no decision at all,
    "every decision allowed" would be vacuously true (D8). A decision list of the
    wrong length is a denial, never a partial allow.
    """
    if not keys:
        raise AuthorityDenied("no member to decide authority on")
    unique = list(dict.fromkeys(keys))
    decisions = list(decide(unique))
    if len(decisions) != len(unique) or not all(decisions):
        raise AuthorityDenied("authority denied for at least one member")


def require_keys(keys: Sequence[UUID]) -> list[UUID]:
    """The route-side half of the same rule: an empty key set is denied before any
    decision is requested (D8), and duplicates are decided once."""
    if not keys:
        raise AuthorityDenied("no member to decide authority on")
    return list(dict.fromkeys(keys))


__all__ = ["AuthorityDenied", "require_all", "require_keys"]
