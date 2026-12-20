"""F0014 business audit events, each linked to the `ingest` decision that allowed it."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from brain_domain.authx import AuthorizationDecision
from brain_persistence.authx import audit_timestamp
from brain_persistence.models import AuditEventRow
from sqlalchemy.orm import Session


def record(
    session: Session,
    decision: AuthorizationDecision,
    *,
    event_type: str,
    resource_type: str,
    resource_id: UUID,
    outcome: str,
    payload: Mapping[str, Any],
    at: datetime,
) -> UUID:
    """One `document_*` event. The payload carries identities and codes, never content."""
    event_id = uuid4()
    session.add(
        AuditEventRow(
            id=event_id,
            occurred_at=audit_timestamp(at),
            actor_principal_id=decision.actor_principal_id,
            delegate_principal_id=decision.executor_principal_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action=str(decision.action),
            decision=decision.allowed,
            reason_code=outcome,
            policy_hash=decision.policy_hash,
            grant_revision=decision.grant_revision,
            trace_id=decision.trace_id,
            decision_id=decision.decision_id,
            event_type=event_type,
            operation_outcome="succeeded",
            payload=dict(payload),
        )
    )
    session.flush()
    return event_id


__all__ = ["record"]
