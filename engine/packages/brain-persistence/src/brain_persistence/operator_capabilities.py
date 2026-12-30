"""Operator capabilities (F0018): the runtime check and the provisioning calls.

The database functions own the rules. The runtime role can lock a capability it was
given; only the offline `brain_provisioner` credential can grant, revoke or list.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from brain_domain.commits import OperatorAction
from sqlalchemy import Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from brain_persistence import guarded
from brain_persistence.runtime_scope import scope_handle

_LOCK = text(
    "SELECT capability_id, revision, expires_at FROM public.brain_capability_lock("
    ":principal, :tenant, :kb, :action, :target, :at)"
).bindparams(*(bindparam(name, type_=Uuid) for name in ("principal", "tenant", "kb", "target")))


async def lock_capability(
    session: AsyncSession,
    principal_id: UUID,
    scope: tuple[UUID, UUID],
    action: OperatorAction,
    target_id: UUID | None,
    at: datetime,
) -> tuple[UUID, int, datetime] | None:
    """Lock one current matching capability until the transaction ends, so a revocation
    cannot commit between this check and the effect."""
    if await session.run_sync(scope_handle) is not None:
        # The bound transaction supplies the principal and the scope.
        statement, values = guarded.call(
            "lock_capability", action=action.value, target=(target_id, Uuid), at=at
        )
        found = (await session.execute(statement, values)).one_or_none()
        return (found.capability_id, found.revision, found.expires_at) if found else None
    row = (
        await session.execute(
            _LOCK,
            {
                "principal": principal_id,
                "tenant": scope[0],
                "kb": scope[1],
                "action": action.value,
                "target": target_id,
                "at": at,
            },
        )
    ).one_or_none()
    return (row.capability_id, row.revision, row.expires_at) if row is not None else None


def grant_capability(
    session: Session,
    *,
    principal_id: UUID,
    scope: tuple[UUID, UUID],
    action: OperatorAction,
    expires_at: datetime,
    operator: str,
    approval_ref: str,
    target_id: UUID | None = None,
) -> tuple[UUID, int]:
    row = session.execute(
        text(
            "SELECT capability_id, revision FROM brain_guard.grant_capability("
            ":principal, :tenant, :kb, :action, :target, :expires, :operator, :approval)"
        ).bindparams(
            *(bindparam(name, type_=Uuid) for name in ("principal", "tenant", "kb", "target"))
        ),
        {
            "principal": principal_id,
            "tenant": scope[0],
            "kb": scope[1],
            "action": action.value,
            "target": target_id,
            "expires": expires_at,
            "operator": operator,
            "approval": approval_ref,
        },
    ).one()
    return row.capability_id, row.revision


def revoke_capability(
    session: Session, capability_id: UUID, *, operator: str, approval_ref: str
) -> int:
    """Waits for every commit or command that holds the capability. Returns its revision."""
    row = session.execute(
        text(
            "SELECT revision FROM brain_guard.revoke_capability(:capability, :operator, :approval)"
        ).bindparams(bindparam("capability", type_=Uuid)),
        {"capability": capability_id, "operator": operator, "approval": approval_ref},
    ).one()
    return int(row.revision)


def list_capabilities(session: Session, scope: tuple[UUID, UUID]) -> list[dict[str, Any]]:
    rows = session.execute(
        text("SELECT * FROM brain_guard.list_capabilities(:tenant, :kb)").bindparams(
            bindparam("tenant", type_=Uuid), bindparam("kb", type_=Uuid)
        ),
        {"tenant": scope[0], "kb": scope[1]},
    ).mappings()
    return [dict(row) for row in rows]


def bind_issuer(
    session: Session, login: str, principal_id: UUID, *, operator: str, approval_ref: str
) -> None:
    """Allow one issuer login to act for one principal. The worker login accepts only a
    service principal."""
    _issuer(session, "bind_issuer_principal", login, principal_id, operator, approval_ref)


def unbind_issuer(
    session: Session, login: str, principal_id: UUID, *, operator: str, approval_ref: str
) -> None:
    _issuer(session, "unbind_issuer_principal", login, principal_id, operator, approval_ref)


def _issuer(
    session: Session, name: str, login: str, principal_id: UUID, operator: str, approval: str
) -> None:
    session.execute(
        *guarded.call(
            name, login=login, principal=principal_id, operator=operator, approval=approval
        )
    )
