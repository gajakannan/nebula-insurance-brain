"""Function-backed control access of the runtime roles (F0018, ADR-0086 D6).

A runtime role has no privilege on the identity, grant, delegation, policy, audit or
capability tables. These are the calls it has instead; each takes its principal and scope
from the bound transaction, never from an argument. `authx`, `tenancy` and the repositories
use them whenever the session carries a scope handle.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from brain_domain.authx import AuthenticationEvent, ResourceKey
from sqlalchemy import (
    ARRAY,
    DateTime,
    Integer,
    Row,
    Text,
    TextClause,
    Uuid,
    bindparam,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from brain_persistence.models import AuditEventRow, DelegationRow, ResourceAccessRow

_TYPES: dict[type, Any] = {UUID: Uuid, datetime: DateTime(timezone=True)}


def call(name: str, columns: str = "*", **parameters: Any) -> tuple[TextClause, dict[str, Any]]:
    """`SELECT <columns> FROM brain_guard.<name>(...)` with typed, bound arguments. A
    `(value, type)` pair states the type of an argument that may be null."""
    values, binds = {}, []
    for key, value in parameters.items():
        kind = None
        if isinstance(value, tuple):
            value, kind = value
        else:
            kind = _TYPES.get(type(value))
        values[key] = value
        binds.append(bindparam(key, type_=kind) if kind is not None else bindparam(key))
    arguments = ", ".join(f":{key}" for key in parameters)
    return text(f"SELECT {columns} FROM brain_guard.{name}({arguments})").bindparams(*binds), values


def _scalar(session: Session, name: str, **parameters: Any) -> Any:
    statement, values = call(name, **parameters)
    return session.scalar(statement, values)


# --- authority reads --------------------------------------------------------------------


def current_policy_release(session: Session) -> str | None:
    return _scalar(session, "current_policy_release")


def lock_authority(session: Session) -> Sequence[Row[Any]]:
    """The authenticated and the acting principal with their revisions, locked."""
    return session.execute(*call("lock_authority")).all()


def delegation(session: Session, delegation_id: UUID, *, lock: bool) -> DelegationRow | None:
    statement, values = call("bound_delegation", delegation=delegation_id, lock=lock)
    return session.scalars(
        select(DelegationRow).from_statement(statement),
        values,
        execution_options={"populate_existing": True},
    ).one_or_none()


_SLICE_TYPES: dict[str, Any] = {
    "valid_from": DateTime(timezone=True),
    "expires_at": DateTime(timezone=True),
    "selectors": JSONB,
    "classifications": JSONB,
    "source_acl_ids": JSONB,
}


def scope_slices(session: Session) -> Sequence[Row[Any]]:
    statement, values = call("scope_slices")
    return session.execute(statement.columns(**_SLICE_TYPES), values).all()


def resource_access(
    session: Session, key: ResourceKey, *, for_update: bool
) -> ResourceAccessRow | None:
    statement, values = call(
        "lock_resource_access", type=key.type.value, id=key.id, for_update=for_update
    )
    return session.scalars(
        select(ResourceAccessRow).from_statement(statement),
        values,
        execution_options={"populate_existing": True},
    ).one_or_none()


def is_tombstoned(session: Session, key: ResourceKey) -> bool:
    return bool(_scalar(session, "is_tombstoned", type=key.type.value, id=key.id))


# --- writes -----------------------------------------------------------------------------


def register_resource_access(
    session: Session, key: ResourceKey, values: dict[str, Any], at: datetime
) -> None:
    _scalar(
        session,
        "register_resource_access",
        type=key.type.value,
        id=key.id,
        parents=(values["parent_chain"], JSONB),
        classifications=(values["classifications"], ARRAY(Text)),
        acls=(values["source_acl_ids"], ARRAY(Text)),
        dependencies=(values["dependency_keys"], JSONB),
        at=at,
    )


DECISION = "authorization_decision"


def append_audit(session: Session, event: Any) -> None:
    """One audit row. The database sets actor and delegate from the bound transaction."""
    at: datetime = event.occurred_at
    shared: dict[str, Any] = {
        "resource_type": event.resource_type,
        "resource_id": event.resource_id,
        "action": event.action,
        "decision": event.decision,
        "reason": event.reason_code,
        "policy": event.policy_hash,
        "revision": (event.grant_revision, Integer),
        "trace": event.trace_id,
        "decision_id": (event.decision_id, Uuid),
        "outcome": (event.operation_outcome, Text),
        "payload": (event.payload, JSONB(none_as_null=True)),
    }
    head: dict[str, Any] = {"id": event.id, "at": at if at.tzinfo else at.replace(tzinfo=UTC)}
    if event.event_type == DECISION:
        _scalar(session, "append_decision", **head, **shared)
    else:
        _scalar(session, "append_event", **head, event_type=event.event_type, **shared)


def append_authentication_event(session: Session, event: AuthenticationEvent) -> None:
    _scalar(
        session,
        "append_authentication_event",
        id=event.event_id,
        at=event.occurred_at,
        reason=event.reason_code.value,
        route=event.route_template,
        trace=event.trace_id,
        payload=(event.to_json(), JSONB),
    )


def transaction_decisions(session: Session) -> Sequence[AuditEventRow]:
    """The decisions this unit of work recorded, whatever the caller claims."""
    statement, values = call("transaction_decisions")
    return session.scalars(select(AuditEventRow).from_statement(statement), values).all()


def scoped_decision(session: Session, decision_id: UUID) -> Sequence[Row[Any]]:
    """The records of one decision, when its resource belongs to the bound scope."""
    return session.execute(*call("scoped_decision", decision=decision_id)).all()


def review_decision_recorded(session: Session, review_decision_id: UUID) -> bool:
    return bool(_scalar(session, "review_decision_recorded", decision=review_decision_id))


async def tighten_slot(
    session: AsyncSession, slot_id: UUID, artifacts: Sequence[UUID], inputs: Sequence[UUID]
) -> None:
    await session.execute(
        *call(
            "tighten_slot",
            slot=slot_id,
            artifacts=(list(artifacts), ARRAY(Uuid)),
            inputs=(list(inputs), ARRAY(Uuid)),
        )
    )


def revoke_membership(
    session: Session, membership_id: UUID, principal_id: UUID, approval_ref: str, at: datetime
) -> int | None:
    return _scalar(
        session,
        "revoke_membership",
        membership=membership_id,
        principal=principal_id,
        approval=approval_ref,
        at=at,
    )
