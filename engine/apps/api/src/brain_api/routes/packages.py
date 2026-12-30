"""F0014-S0007: package completeness read (ADR-0085 D6, rework D8).

The package is visible only when every member artifact allows `read` under the
existing content-artifact decision. Members are loaded server-side first, from
metadata only; an empty member set is a 404 without any decision (fail closed),
and any denial, unknown or cross-scope ID is the same non-disclosing 404. Reading
never recomputes completeness (S0007 AC6).

The read is pinned to one recorded result (SEC-FR14-01): discovery fixes the result
sequence and authorizes the current members plus every artifact that result names,
and the body is built from exactly that result. A member committed after discovery
cannot appear in this response; the next read sees it and is denied.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from brain_documents import reads
from brain_documents.authority import AuthorityDenied, require_keys
from brain_domain.authx import Action, AuthorizationDecision, ResourceKey, ResourceType
from brain_domain.principal import Principal
from brain_persistence.authx import in_package_scope
from brain_security.execution import AuthorizationExecution
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from brain_api.deps import (
    current_principal,
    get_authorization_execution,
    get_db_session,
    new_trace_id,
)
from brain_api.errors import NotFoundError

router = APIRouter(prefix="/packages", tags=["Packages"])

HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


async def _nothing(_decision: AuthorizationDecision) -> None:
    return None


@router.get("/{package_id}")
async def get_package_completeness(
    package_id: UUID,
    principal: Principal = Depends(current_principal),
    execution: AuthorizationExecution = Depends(get_authorization_execution),
    session: AsyncSession = Depends(get_db_session),
) -> JSONResponse:
    snapshot = await session.run_sync(
        lambda s: in_package_scope(
            s,
            principal.id,
            package_id,
            lambda scoped: reads.package_read_snapshot(scoped, package_id),
        )
    )
    if snapshot is None:
        # The same audited 404 for an unknown package and for one the caller may not reach.
        # A package is no authorization resource, so its ID names an artifact that is none.
        await execution.read(
            principal,
            ResourceKey(ResourceType.CONTENT_ARTIFACT, package_id),
            Action.READ,
            trace_id=new_trace_id(),
            load=_nothing,
        )
        raise NotFoundError()
    try:
        require_keys(list(snapshot.members))
        keys = [
            ResourceKey(ResourceType.CONTENT_ARTIFACT, a)
            for a in require_keys(list(snapshot.authorize))
        ]
    except AuthorityDenied:
        raise NotFoundError() from None
    authorized = frozenset(snapshot.authorize)

    async def load(_decision: AuthorizationDecision) -> dict[str, Any] | None:
        return await session.run_sync(
            lambda s: reads.package_view(
                s, snapshot.scope, package_id, sequence=snapshot.sequence, authorized=authorized
            )
        )

    async def others() -> list[ResourceKey]:
        return keys[1:]

    body = await execution.read(
        principal,
        keys[0],
        Action.READ,
        trace_id=new_trace_id(),
        load=load,
        prepare_reads=others,
    )
    if body is None:
        raise NotFoundError()
    return JSONResponse(content=body, headers=HEADERS)
