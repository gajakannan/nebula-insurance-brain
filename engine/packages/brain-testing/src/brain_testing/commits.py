"""Synthetic commit governance (F0018): test and local-harness helpers only.

`CommitGovernance` runs the real operator commands and the real provisioning functions,
so a fixture cannot create an authority that production code could not.
`UnverifiedCommitRepository` is for tests of the temporal rules alone: it drops the
acceptance check that `test_f0018_commits.py` proves against the real repository.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from brain_commits.commands import OperatorCommandRunner
from brain_commits.coordinator import COMMIT_DOMAIN, basis_document, ending_refs
from brain_domain.commits import (
    CommitBasis,
    DerivationDependencies,
    OperatorAction,
    OperatorReceipt,
    SourceFamily,
)
from brain_domain.facts import ChangeReason, CommitProposal
from brain_domain.principal import Principal, PrincipalKind
from brain_persistence.commit_runtime import installed_bundle_digest
from brain_persistence.commits import SqlAlchemyCommitStore
from brain_persistence.models import Assertion, AssertionEvidence, ContentArtifact, FactSlotRow
from brain_persistence.operator_capabilities import grant_capability
from brain_persistence.operator_commands import SqlAlchemyOperatorStore
from brain_persistence.repositories import SqlAlchemyFactCommitRepository
from brain_temporal.commit import AcceptanceProof, is_reviewed_missing
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from sqlalchemy.orm import Session

from brain_testing import fixtures

type Scope = tuple[UUID, UUID]

CONTEXT = "synthetic-issued-package"
BLANK_PREDICATE = "each_occurrence_limit"
"""The predicate of a synthetic source until `state_answers` names the slot's own."""
FAMILY = SourceFamily.AUTHENTICATED_ISSUED_PACKAGE


class UnverifiedCommitRepository(SqlAlchemyFactCommitRepository):
    async def verify_acceptance(self, proof: AcceptanceProof) -> None:
        return None


def acceptance(slot_id: UUID, scope: Scope, decision_id: UUID | None = None) -> dict[str, Any]:
    """The keyword arguments of a low-level `CanonicalCommitService.commit`."""
    decision = decision_id or uuid4()
    return {
        "authorized_scope": scope,
        "authorization_decision_id": decision,
        "acceptance_proof": AcceptanceProof(uuid4(), decision, *scope, slot_id),
    }


class CommitGovernance:
    """Prepares slots and sources of one database for governed commits."""

    def __init__(
        self, engine: AsyncEngine, operator_session: Callable[[], AsyncSession] | None = None
    ) -> None:
        """`engine` seeds as an administrator. `operator_session` opens a runtime session of
        the operator login; without it the commands run on the seeding engine."""
        self._engine = engine
        self._operator_session = operator_session or self._session
        self._operators: dict[Scope, Principal] = {}
        self._done: set[tuple[object, ...]] = set()
        self._lock = asyncio.Lock()  # concurrent posts prepare one at a time

    def _session(self) -> AsyncSession:
        return AsyncSession(self._engine, expire_on_commit=False)

    async def grant(
        self,
        principal_id: UUID,
        scope: Scope,
        action: OperatorAction = OperatorAction.EXECUTE_CANONICAL_COMMIT,
        *,
        target_id: UUID | None = None,
        lifetime: timedelta = timedelta(hours=1),
    ) -> UUID:
        async with self._session() as session, session.begin():
            capability, _ = await session.run_sync(
                lambda s: grant_capability(
                    s,
                    principal_id=principal_id,
                    scope=scope,
                    action=action,
                    target_id=target_id,
                    expires_at=datetime.now(UTC) + lifetime,
                    operator="synthetic-operator",
                    approval_ref=fixtures.FIXTURE_APPROVAL,
                )
            )
            return capability

    async def operator(self, scope: Scope) -> Principal:
        if scope not in self._operators:
            async with self._session() as session, session.begin():
                self._operators[scope] = await session.run_sync(
                    lambda s: fixtures.seed_principal(
                        s,
                        issuer="urn:synthetic:operator",
                        subject=str(uuid4()),
                        kind=PrincipalKind.USER,
                    )
                )
            for action in OperatorAction:
                if action is not OperatorAction.EXECUTE_CANONICAL_COMMIT:
                    await self.grant(self._operators[scope].id, scope, action)
        return self._operators[scope]

    async def command(
        self,
        operation: str,
        scope: Scope,
        payload: Mapping[str, Any],
        *,
        principal: Principal | None = None,
        key: str | None = None,
    ) -> OperatorReceipt:
        actor = principal or await self.operator(scope)
        request = {
            "operation": operation,
            "idempotency_key": key or f"synthetic-{uuid4()}",
            "payload": {
                "tenant_id": str(scope[0]),
                "knowledge_base_id": str(scope[1]),
                **payload,
            },
        }
        async with self._operator_session() as session:
            runner = OperatorCommandRunner(
                SqlAlchemyOperatorStore(session), lambda: datetime.now(UTC)
            )
            return await runner.run(actor, request, trace_id="synthetic-governance")

    async def activate(
        self,
        scope: Scope,
        predicate_key: str,
        rules: Mapping[str, str] | None = None,
        *,
        context_key: str = CONTEXT,
    ) -> tuple[UUID, int]:
        policy_id = uuid4()
        approval = {"approval_ref": fixtures.FIXTURE_APPROVAL}
        await self.command(
            "release-policy",
            scope,
            {
                "contract": "source-authority-policy/v1",
                "policy_id": str(policy_id),
                "version": 1,
                "domain": COMMIT_DOMAIN,
                "predicate_key": predicate_key,
                "context_key": context_key,
                "effective": {"from": None, "to": None},
                "rules": [
                    {"rule_id": f"rule-{i}", "source_family": family, "disposition": disposition}
                    for i, (family, disposition) in enumerate(
                        (rules or {FAMILY.value: "AUTHORITATIVE"}).items()
                    )
                ],
                **approval,
            },
        )
        await self.command(
            "activate-policy",
            scope,
            {
                "release": {"policy_id": str(policy_id), "version": 1},
                "expected_active": None,
                **approval,
            },
        )
        return policy_id, 1

    async def attest(
        self,
        scope: Scope,
        document_version_id: UUID,
        family: SourceFamily = FAMILY,
        *,
        context_key: str = CONTEXT,
    ) -> UUID:
        attestation_id = uuid4()
        await self.command(
            "attest-source",
            scope,
            {
                "contract": "source-attestation/v1",
                "attestation_id": str(attestation_id),
                "document_version_id": str(document_version_id),
                "source_family": family.value,
                "context_key": context_key,
                "approval_ref": fixtures.FIXTURE_APPROVAL,
            },
        )
        return attestation_id

    async def bind(
        self, scope: Scope, slot_id: UUID, attestation_id: UUID, *, context_key: str = CONTEXT
    ) -> UUID:
        receipt = await self.command(
            "bind-context",
            scope,
            {
                "slot_id": str(slot_id),
                "context_key": context_key,
                "attestation_id": str(attestation_id),
                "approval_ref": fixtures.FIXTURE_APPROVAL,
            },
        )
        return receipt.record_id

    async def evidence(
        self,
        scope: Scope,
        value: dict[str, Any] | None = None,
        *,
        confidence: float | None = None,
        predicate: str = BLANK_PREDICATE,
        **restrictions: Any,
    ) -> UUID:
        """One legacy assertion on its own synthetic document."""
        owner = {"tenant_id": scope[0], "knowledge_base_id": scope[1]}

        def seed(session: Session) -> UUID:
            artifact = fixtures.seed_content_artifact(session, *scope, **restrictions)
            assertion = Assertion(
                id=uuid4(),
                origin="MACHINE_EXTRACTION",
                subject_type="Policy",
                slot_type=predicate,
                value=value or {},
                interpretation_basis="EXPLICIT",
                model_confidence=confidence,
                **owner,
            )
            session.add(assertion)
            session.flush()
            evidence = AssertionEvidence(
                id=uuid4(),
                assertion_id=assertion.id,
                artifact_id=artifact,
                precision="block",
                **owner,
            )
            session.add(evidence)
            session.flush()
            return evidence.id

        async with self._session() as session, session.begin():
            return await session.run_sync(seed)

    async def state_answers(self, slot_id: UUID, body: Mapping[str, Any]) -> None:
        """Let every blank synthetic source cited by `body` say what `body` proposes, about
        the slot's predicate. A source that was given a value keeps it, so a contradiction
        stays one. Assertions are immutable, hence the replica role of the administrator."""
        refs = [UUID(str(r)) for r in body.get("evidence_refs", [])]
        if not refs:
            return
        async with self._session() as session, session.begin():
            await session.execute(text("SET LOCAL session_replication_role = replica"))
            cited = select(AssertionEvidence.assertion_id).where(AssertionEvidence.id.in_(refs))
            slot_type = (
                select(FactSlotRow.slot_type).where(FactSlotRow.id == slot_id).scalar_subquery()
            )
            mine = (Assertion.id.in_(cited), Assertion.semantic_contract_version == 1)
            await session.execute(
                update(Assertion)
                .where(*mine, Assertion.slot_type == BLANK_PREDICATE, slot_type.is_not(None))
                .values(slot_type=slot_type)
            )
            if body["value"].get("state") not in ("NOT_FOUND", "NOT_STATED"):
                await session.execute(
                    update(Assertion)
                    .where(*mine, Assertion.value == {})
                    .values(value=body["value"])
                )

    async def documents(self, evidence_refs: Iterable[UUID]) -> tuple[UUID, ...]:
        async with self._session() as session:
            rows = await session.execute(
                select(ContentArtifact.document_version_id)
                .join(AssertionEvidence, AssertionEvidence.artifact_id == ContentArtifact.id)
                .where(AssertionEvidence.id.in_(list(evidence_refs)))
                .distinct()
            )
            return tuple(sorted(rows.scalars(), key=str))

    async def prepare(self, principal: Principal, slot_id: UUID, documents: Iterable[UUID]) -> None:
        """Ceiling, active policy, attestations and binding, each created once."""
        async with self._lock:
            await self._prepare(principal, slot_id, documents)

    async def _prepare(
        self, principal: Principal, slot_id: UUID, documents: Iterable[UUID]
    ) -> None:
        async with self._session() as session:
            store = SqlAlchemyCommitStore(session)
            scope = await store.owner(slot_id)
            slot = await store.slot(slot_id, scope) if scope else None
        if scope is None or slot is None:
            return
        if ("grant", principal.id, scope) not in self._done:
            await self.grant(principal.id, scope)
            self._done.add(("grant", principal.id, scope))
        if ("policy", scope, slot.predicate_key) not in self._done:
            await self.activate(scope, slot.predicate_key)
            self._done.add(("policy", scope, slot.predicate_key))
        for document in documents:
            if ("source", document) not in self._done:
                attestation = await self.attest(scope, document)
                self._done.add(("source", document))
                if ("slot", slot_id) not in self._done:
                    await self.bind(scope, slot_id, attestation)
                    self._done.add(("slot", slot_id))
            elif ("slot", slot_id) not in self._done:
                await self.bind(scope, slot_id, await self._attestation(document))
                self._done.add(("slot", slot_id))

    async def _attestation(self, document: UUID) -> UUID:
        from brain_persistence import commit_models as t

        async with self._session() as session:
            found = await session.scalar(
                select(t.source_attestation.c.id).where(
                    t.source_attestation.c.document_version_id == document
                )
            )
            assert found is not None
            return found

    async def basis(
        self,
        slot_id: UUID,
        body: Mapping[str, Any],
        derivation: DerivationDependencies | None = None,
    ) -> dict[str, Any] | None:
        """The current basis of a request body, read without locks or audit rows. None
        when the server could not resolve the cited sources either."""
        async with self._session() as session:
            store = SqlAlchemyCommitStore(session)
            scope = await store.owner(slot_id)
            slot = await store.slot(slot_id, scope) if scope else None
            if scope is None or slot is None:
                return None
            cited = await store.cited(
                _proposal(slot_id, body), ending_refs(body.get("temporal")), derivation, scope
            )
            if cited is None:
                return None
            authority = await store.source_authority(
                slot,
                [d.document_version_id for d in cited.documents],
                scope,
                domain=COMMIT_DOMAIN,
                lock=False,
            )
            return basis_document(
                CommitBasis(
                    context_key=authority.context.context_key if authority.context else None,
                    assertions=cited.assertions,
                    ontology_release_ref=authority.ontology_release_ref,
                    contract_bundle_sha256=installed_bundle_digest(),
                    source_attestation_ids=tuple(
                        a.attestation_id for a in authority.attestations.values()
                    ),
                    expected_source_policy=authority.releases[0].ref
                    if len(authority.releases) == 1
                    else None,
                    derivation=derivation,
                )
            )

    async def govern(
        self, principal: Principal, slot_id: UUID, body: Mapping[str, Any]
    ) -> dict[str, Any]:
        """`body` with a current basis, after preparing everything it cites. A document
        reached only through a review decision is attested as well. A body that cites
        nothing at all gets a source of its own: F0018 accepts no answer without one. Use
        `CommitWorld.based` to send exactly what a test wrote."""
        async with self._session() as session:
            store = SqlAlchemyCommitStore(session)
            scope = await store.owner(slot_id)
            if (
                scope
                and not body.get("evidence_refs")
                and not ending_refs(body.get("temporal"))
                and not is_reviewed_missing(_proposal(slot_id, body).change_reason, body["value"])
            ):
                body = {**body, "evidence_refs": [str(await self.evidence(scope))]}
            await self.state_answers(slot_id, body)
            cited = (
                await store.cited(
                    _proposal(slot_id, body), ending_refs(body.get("temporal")), None, scope
                )
                if scope
                else None
            )
        documents = [d.document_version_id for d in cited.documents] if cited else []
        await self.prepare(principal, slot_id, documents)
        basis = await self.basis(slot_id, body)
        return {**body, "basis": basis} if basis else dict(body)


def _proposal(slot_id: UUID, body: Mapping[str, Any]) -> CommitProposal:
    now = datetime.now(UTC)
    decision, reason = body.get("review_decision_id"), body.get("change_reason")
    return CommitProposal(
        slot_id=slot_id,
        value=body["value"],
        valid_from=None,
        valid_to=None,
        change_reason=ChangeReason(reason) if reason else None,
        evidence_refs=tuple(UUID(str(r)) for r in body.get("evidence_refs", [])),
        review_decision_id=UUID(str(decision)) if decision else None,
        source_received_at=now,
        artifact_created_at=now,
        assertion_created_at=now,
        expected_current_version_id=None,
        idempotency_key=str(body.get("idempotency_key", "synthetic")),
        temporal=body.get("temporal"),
    )


FACT_COMMITS = (
    "canonical_commit c WHERE NOT EXISTS (SELECT 1 FROM outbox_event o "
    "JOIN operator_command oc ON oc.event_id = o.id WHERE o.commit_id = c.id)"
)
"""`SELECT count(*) FROM {FACT_COMMITS}`: registry rows that no operator command wrote."""

FACT_EVENTS = (
    "outbox_event e WHERE NOT EXISTS (SELECT 1 FROM operator_command oc WHERE oc.event_id = e.id)"
)
