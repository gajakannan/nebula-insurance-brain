"""Throttle client key: the peer address, or the rightmost untrusted `X-Forwarded-For`
entry when the peer is a trusted proxy (ADR-0082 D9, F0021-S0008 AC5).

A spoofed `X-Forwarded-For` from an untrusted peer is ignored; a trusted proxy's chain is
read from the right, skipping other trusted hops, so a client cannot choose its own key.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Sequence

Network = ipaddress.IPv4Network | ipaddress.IPv6Network
_UNKNOWN = "unknown"


def _parse(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        return ipaddress.ip_address(value.strip())
    except ValueError:
        return None


def _trusted(
    address: ipaddress.IPv4Address | ipaddress.IPv6Address, nets: Sequence[Network]
) -> bool:
    return any(address in net for net in nets)


def resolve_client_key(
    peer: str | None, forwarded_for: str | None, trusted_proxies: Sequence[Network]
) -> str:
    peer_address = _parse(peer) if peer else None
    if peer_address is None:
        return _UNKNOWN
    if not _trusted(peer_address, trusted_proxies) or not forwarded_for:
        return str(peer_address)
    for entry in reversed(forwarded_for.split(",")):
        hop = _parse(entry)
        if hop is None:
            return str(peer_address)  # a malformed chain is not believed
        if not _trusted(hop, trusted_proxies):
            return str(hop)
    return str(peer_address)
