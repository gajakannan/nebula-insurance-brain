from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from brain_assertions.eligibility import AssertionIneligible
from brain_commits.coordinator import CanonicalCommitCoordinator, basis_document
from brain_contracts.schema_runtime import ContractError
from brain_domain.authx import (
    Action,
    AuthorizationDecision,
    RequestedScope,
    ResourceKey,
    ResourceType,
)
from brain_domain.commits import CommitReason, CommitRefused
from brain_domain.fact_answers import FactAnswerRejected
from brain_domain.facts import ChangeReason, CommitProposal, CommitResult
from brain_domain.principal import Principal
from brain_domain.temporal import TemporalRejected
from brain_factslots.answers import FactAnswerReader
from brain_persistence.commits import SqlAlchemyCommitStore
from brain_persistence.fact_slots import SqlAlchemyFactSlotStore
from brain_persistence.repositories import (
    AttestationClosureRefused,
    SqlAlchemyFactCommitRepository,
)
from brain_security.execution import AuthorizationExecution
from brain_temporal.commit import (
    FactSlotNotFound,
    LegacyTemporalUnsupported,
    StaleVersionError,
)
from brain_temporal.ranges import InvalidRangeError
from brain_temporal.reader import Resolved, TemporalFactReader, ValidityUnknown
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from brain_api.contract_guards import (
    guard_commit_basis,
    guard_commit_outcome,
    guard_commit_response,
    guard_fact_response,
)
from brain_api.deps import (
    current_principal,
    get_authorization_execution,
    get_commit_coordinator,
    get_db_session,
    new_trace_id,
)
from brain_api.errors import (
    AssertionIneligibleApiError,
    BrainError,
    CommitRefusedApiError,
    ConcurrentCommitApiError,
    FactAnswerRejectedApiError,
    IdempotencyMismatchApiError,
    InvalidRangeApiError,
    NotFoundError,
    ServiceUnavailableError,
    SourceBasisStaleApiError,
    StaleVersionApiError,
    TemporalBlockUnsupportedApiError,
    TemporalConflictApiError,
    TemporalRejectedApiError,
)
from brain_api.schemas.facts import (
    CommitOutcomeOut,
    CommitProposalIn,
    CommitResponseOut,
    FactValidityUnknownOut,
    FactVersionOut,
)

router = APIRouter(prefix="/facts", tags=["Facts"])


def _slot(fact_slot_id: UUID) -> ResourceKey:
    return ResourceKey(ResourceType.FACT_SLOT, fact_slot_id)


@router.get("/{fact_slot_id}", response_model=FactVersionOut | FactValidityUnknownOut)
async def get_fact(
    fact_slot_id: UUID,
    valid_as_of: datetime | None = Query(default=None, alias="validAsOf"),
    known_as_of: datetime | None = Query(default=None, alias="knownAsOf"),
    principal: Principal = Depends(current_principal),
    execution: AuthorizationExecution = Depends(get_authorization_execution),
    session: AsyncSession = Depends(get_db_session),
) -> FactVersionOut | FactValidityUnknownOut:
    """Business valid/known coordinates select history only; authorization always
    uses current enforcement time and current grants (S0003 AC4, ADR-0053).

    F0008 (ADR-0078 D9): the internal reader resolves the coordinate. A
    validity-unknown result is an additive 200 with no value; a coordinate with
    no version keeps the pilot 404 (HTTP states stay with F0020)."""
    repository = SqlAlchemyFactCommitRepository(session)
    reader = TemporalFactReader(repository)
    answers = FactAnswerReader(SqlAlchemyFactSlotStore(session))
    now = datetime.now(UTC)
    requested = RequestedScope(
        knowledge_base_ids=None,
        selectors=(),
        business_valid_as_of=valid_as_of,
        business_known_as_of=known_as_of,
    )

    async def load(_decision: AuthorizationDecision) -> Resolved | ValidityUnknown:
        result = await reader.resolve(
            fact_slot_id, valid_at=valid_as_of or now, known_at=known_as_of or now
        )
        if not isinstance(result, Resolved | ValidityUnknown):
            raise NotFoundError()
        return result

    async def scope_reads(result: Resolved | ValidityUnknown) -> Sequence[ResourceKey]:
        # WHY: authorize the scope of this exact payload in the slot read's UoW.
        # A prior independent read commits and releases authority locks, and a
        # second version selection could return a different, unchecked scope.
        version = result.version
        keys: list[ResourceKey] = []
        if isinstance(result, Resolved):
            keys.extend(await answers.scope_keys_for_value(fact_slot_id, version.value))
        temporal = version.temporal
        if temporal is not None and (
            temporal.attested_from or temporal.attested_through or temporal.attested_to
        ):
            # ADR-0078 D4: the documents whose dates are disclosed must be readable;
            # otherwise the whole read is the non-disclosing 404 (SEC-F7-02).
            slot = await repository.get_slot(fact_slot_id)
            assert slot is not None
            keys.extend(
                await repository.evidence_artifact_keys(
                    (*version.evidence_refs, *version.ending_evidence_refs), scope=slot
                )
            )
            if not version.evidence_refs:
                # ADR-0083 D4a: a retraction successor (or its remainder) discloses copied
                # attestation while holding no evidence of its own; the documents behind
                # it must be readable too, or the whole read is the non-disclosing 404.
                try:
                    keys.extend(await repository.attestation_source_keys(version.id, scope=slot))
                except AttestationClosureRefused:
                    raise NotFoundError() from None
        return sorted(set(keys), key=lambda k: (k.type.value, str(k.id)))

    result = await execution.read(
        principal,
        _slot(fact_slot_id),
        Action.READ,
        trace_id=new_trace_id(),
        load=load,
        requested=requested,
        additional_reads=scope_reads,
    )
    response: FactVersionOut | FactValidityUnknownOut
    try:
        if isinstance(result, ValidityUnknown):
            response = FactValidityUnknownOut.from_domain(result)
        else:
            response = FactVersionOut.from_domain(result.version)
        payload = response.model_dump(mode="json")
    except (ValueError, TypeError):
        raise ContractError("CONTRACT_MODEL_MISMATCH") from None
    # All exact payload/source READ checks and the read audit have completed.
    # PR-L3's bounded SUCCEEDED-audit / invariant-500 meaning is reviewed at G3.
    guard_fact_response(payload, validity_unknown=isinstance(result, ValidityUnknown))
    return response


@router.post(
    "/{fact_slot_id}/commits",
    response_model=CommitResponseOut,
    status_code=201,
    responses={200: {"model": CommitResponseOut}, 202: {"model": CommitOutcomeOut}},
)
async def commit_fact(
    fact_slot_id: UUID,
    proposal_in: CommitProposalIn,
    response: Response,
    principal: Principal = Depends(current_principal),
    coordinator: CanonicalCommitCoordinator = Depends(get_commit_coordinator),
) -> CommitResponseOut | JSONResponse:
    """Every acceptance goes through the governed coordinator (F0018, ADR-0086): current
    `fact_slot:commit` and the separate commit ceiling, READ on every source, an
    active source policy with a current attestation, then the shipped temporal rules.
    201 is accepted, 200 the entitled replay of an earlier acceptance, 202 a referral."""
    proposal = CommitProposal(
        slot_id=fact_slot_id,
        value=proposal_in.value,
        valid_from=proposal_in.valid_from,
        valid_to=proposal_in.valid_to,
        change_reason=(
            ChangeReason(proposal_in.change_reason) if proposal_in.change_reason else None
        ),
        evidence_refs=tuple(proposal_in.evidence_refs),
        review_decision_id=proposal_in.review_decision_id,
        source_received_at=proposal_in.source_received_at,
        artifact_created_at=proposal_in.artifact_created_at,
        assertion_created_at=proposal_in.assertion_created_at,
        expected_current_version_id=proposal_in.expected_current_version_id,
        idempotency_key=proposal_in.idempotency_key,
        temporal=proposal_in.temporal,
    )
    try:
        outcome = await coordinator.submit(
            principal,
            proposal,
            proposal_in.basis.to_domain() if proposal_in.basis else None,
            trace_id=new_trace_id(),
            guard=_accepted,
        )
    except (AttestationClosureRefused, FactSlotNotFound):
        raise NotFoundError() from None
    except AssertionIneligible as exc:
        raise AssertionIneligibleApiError() from exc
    except FactAnswerRejected as exc:
        raise FactAnswerRejectedApiError(exc.code) from exc
    except TemporalRejected as exc:
        raise TemporalRejectedApiError(exc.code.value) from exc
    except LegacyTemporalUnsupported as exc:
        raise TemporalBlockUnsupportedApiError() from exc
    except InvalidRangeError as exc:
        raise InvalidRangeApiError(str(exc)) from exc
    except StaleVersionError as exc:
        raise StaleVersionApiError(str(exc)) from exc
    except CommitRefused as exc:
        raise _refusal(exc) from exc
    except DBAPIError as exc:
        # The GiST exclusion constraint is the backstop if the row lock somehow
        # didn't serialize a concurrent commit on this slot (F0001-S0005 AC).
        # F0008 (ADR-0078 D6): `23P01` is the retryable temporal_conflict.
        # No database text crosses to the client: constraint messages can quote the
        # failing row (F0008 G3 security review).
        match SqlAlchemyCommitStore.classify(exc):
            case CommitReason.TEMPORAL_CONFLICT.value:
                raise TemporalConflictApiError() from exc
            case CommitReason.CONCURRENT_COMMIT.value:
                raise ConcurrentCommitApiError(None) from exc
        raise ServiceUnavailableError() from exc
    if outcome.outcome == "REVIEW_REQUIRED":
        assert outcome.reason_code is not None
        referred = CommitOutcomeOut(
            attempt_id=outcome.attempt_id,
            code=outcome.reason_code,
            referral_id=outcome.referral_id,
        ).model_dump(mode="json")
        guard_commit_outcome(referred)
        return JSONResponse(referred, status_code=202)
    assert outcome.commit_result is not None
    if outcome.outcome == "REPLAYED":
        response.status_code = 200
    return _accepted(outcome.commit_result)


def _accepted(result: CommitResult) -> CommitResponseOut:
    """Build and validate the response. The coordinator runs this inside the mutation, so
    a response invariant failure rolls back versions, changes and outbox."""
    try:
        response = CommitResponseOut.from_domain(result)
        payload = response.model_dump(mode="json")
    except (ValueError, TypeError):
        raise ContractError("CONTRACT_MODEL_MISMATCH") from None
    guard_commit_response(payload)
    return response


def _refusal(refused: CommitRefused) -> BrainError:
    if refused.current_basis is not None:
        basis = basis_document(refused.current_basis)
        guard_commit_basis(basis)
        return SourceBasisStaleApiError(basis)
    if refused.code == CommitReason.ASSERTION_INELIGIBLE.value:
        return AssertionIneligibleApiError()
    if refused.code == CommitReason.IDEMPOTENCY_PAYLOAD_MISMATCH.value:
        return IdempotencyMismatchApiError()
    return CommitRefusedApiError(refused.code, refused.classification.status)
