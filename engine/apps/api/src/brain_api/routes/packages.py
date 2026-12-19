"""F0014-S0007: package completeness read (ADR-0085 D6, rework D8).

The package is visible only when every member artifact allows `read` under the
existing content-artifact decision. Members are loaded server-side first, from
metadata only; an empty member set is a 404 without any decision (fail closed),
and any denial, unknown or cross-scope ID is the same non-disclosing 404. Reading
never recomputes completeness (S0007 AC6).
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from brain_documents import reads
from brain_documents.authority import AuthorityDenied, require_keys
from brain_domain.authx import Action, AuthorizationDecision, ResourceKey, ResourceType
from brain_domain.principal import Principal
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


@router.get("/{package_id}")
async def get_package_completeness(
    package_id: UUID,
    principal: Principal = Depends(current_principal),
    execution: AuthorizationExecution = Depends(get_authorization_execution),
    session: AsyncSession = Depends(get_db_session),
) -> JSONResponse:
    found = await session.run_sync(lambda s: reads.package_member_keys(s, package_id))
    if found is None:
        raise NotFoundError()
    scope, artifacts = found
    try:
        keys = [ResourceKey(ResourceType.CONTENT_ARTIFACT, a) for a in require_keys(artifacts)]
    except AuthorityDenied:
        raise NotFoundError() from None

    async def load(_decision: AuthorizationDecision) -> dict[str, Any] | None:
        return await session.run_sync(lambda s: reads.package_view(s, scope, package_id))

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
