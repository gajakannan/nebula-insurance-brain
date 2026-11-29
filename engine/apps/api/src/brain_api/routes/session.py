"""The browser session endpoint (F0021-S0006, ADR-0082 D10).

`GET /session` is the shell's one source for identity, deadlines, the CSRF token, current
memberships, the active knowledge base and feature flags. It never carries a token. The active
knowledge base is a preference that narrows what the shell asks for; the engine's authorization
never reads it.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID

from brain_persistence.browser_sessions import MembershipView
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict

from brain_api.deps import BrowserContext, current_browser_session, new_trace_id
from brain_api.errors import KnowledgeBaseNotAvailableError, ServiceUnavailableError

router = APIRouter(prefix="/session", tags=["Session"])

IDLE_WARNING_SECONDS = 120


class _KnowledgeBaseRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenant_id: UUID
    knowledge_base_id: UUID


class ActiveKnowledgeBaseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contract: Literal["active-knowledge-base-update/v1"]
    active_knowledge_base: _KnowledgeBaseRef | None


def grant_revision(memberships: list[MembershipView]) -> str:
    """Opaque digest of the sorted current `(membership id, grant revision)` pairs: any grant,
    revocation, expiry or revision change changes it."""
    pairs = sorted(f"{m.id}:{m.grant_revision}" for m in memberships)
    return hashlib.sha256("\n".join(pairs).encode("ascii")).hexdigest()


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Vary"] = "Cookie"


async def snapshot(ctx: BrowserContext, trace_id: str) -> dict[str, Any]:
    store = ctx.bff.store
    record = await store.get(ctx.record.id) or ctx.record
    memberships = await store.memberships(ctx.principal.id)
    current = {(m.tenant_id, m.knowledge_base_id) for m in memberships}
    active = (record.active_tenant_id, record.active_knowledge_base_id)
    if active[1] is not None and active not in current:  # revoked or expired: reset to none
        await store.set_active_knowledge_base(record, None, trace_id=trace_id)
        active = (None, None)
    csrf = store.csrf_token(record)
    if csrf is None:  # a live session always holds one; failing closed beats serving none
        raise ServiceUnavailableError()
    return {
        "contract": "browser-session/v1",
        "principal": {
            "id": str(ctx.principal.id),
            "display_name": record.display_name or None,
            "kind": "USER",
            "issuer": record.issuer,
        },
        "session": {
            "idle_expires_at": record.idle_expires_at.isoformat(),
            "absolute_expires_at": record.absolute_expires_at.isoformat(),
            "idle_warning_seconds": IDLE_WARNING_SECONDS,
            "server_time": datetime.now(UTC).isoformat(),
        },
        "csrf_token": csrf,
        "memberships": [
            {
                "tenant_id": str(m.tenant_id),
                "tenant_name": m.tenant_name,
                "knowledge_base_id": str(m.knowledge_base_id),
                "knowledge_base_name": m.knowledge_base_name,
                "role": m.role,
            }
            for m in memberships
        ],
        "grant_revision": grant_revision(memberships),
        "active_knowledge_base": (
            {"tenant_id": str(active[0]), "knowledge_base_id": str(active[1])}
            if active[0] is not None and active[1] is not None
            else None
        ),
        "flags": ctx.bff.flags.read(),
    }


@router.get("", operation_id="getSession")
async def get_session(
    response: Response, ctx: BrowserContext = Depends(current_browser_session)
) -> dict[str, Any]:
    _no_store(response)
    trace_id = new_trace_id()
    await ctx.bff.store.sweep_unconfirmed(trace_id=trace_id)
    return await snapshot(ctx, trace_id)


@router.put("/active-knowledge-base", operation_id="setActiveKnowledgeBase")
async def set_active_knowledge_base(
    body: ActiveKnowledgeBaseUpdate,
    response: Response,
    ctx: BrowserContext = Depends(current_browser_session),
) -> dict[str, Any]:
    _no_store(response)
    trace_id = new_trace_id()
    store = ctx.bff.store
    target = body.active_knowledge_base
    if target is not None:
        pair = (target.tenant_id, target.knowledge_base_id)
        memberships = await store.memberships(ctx.principal.id)
        if pair not in {(m.tenant_id, m.knowledge_base_id) for m in memberships}:
            raise KnowledgeBaseNotAvailableError()
        await store.set_active_knowledge_base(ctx.record, pair, trace_id=trace_id)
    else:
        await store.set_active_knowledge_base(ctx.record, None, trace_id=trace_id)
    return await snapshot(ctx, trace_id)
