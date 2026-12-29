"""The one path to a persistent canonical commit (F0018-S0002 to S0005, ADR-0086).

Order inside the unit of work: authority and resource locks (facade), policy, context
and source locks, attempt identity, slot. The attempt is resolved before any
expectation is checked, so the resend of a commit that landed never looks stale.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from brain_contracts.schema_runtime import ContractError
from brain_domain.assertions import SourceAccessProof
from brain_domain.authx import (
    Action,
    AuthorizationDecision,
    OperationOutcome,
    ReasonCode,
    ResourceKey,
    ResourceType,
)
from brain_domain.commits import (
    REFUSALS,
    CommitAttemptResult,
    CommitBasis,
    CommitIdentity,
    CommitReason,
    CommitRefused,
    EffectiveInterval,
    OperatorAction,
    PolicyVersionRef,
    ResultRef,
    SourcePolicyRelease,
)
from brain_domain.fact_answers import FactAnswerRejected
from brain_domain.facts import ChangeReason, CommitProposal, CommitResult, FactVersion
from brain_domain.principal import Principal
from brain_domain.temporal import TemporalReason, TemporalRejected
from brain_security.execution import (
    AuthorizationDenied,
    AuthorizationExecution,
    AuthorizationUnavailable,
)
from brain_temporal.commit import (
    AcceptanceProof,
    CanonicalCommitService,
    FactSlotNotFound,
    LegacyTemporalUnsupported,
    StaleVersionError,
    is_reviewed_missing,
)
from brain_temporal.ranges import InvalidRangeError, TimeRange

from brain_commits.derivations import DerivationRecorder
from brain_commits.lifecycle import RetractionRecorder
from brain_commits.policy import applicable_release, require_support, select_source
from brain_commits.ports import (
    Acceptance,
    AttemptRecord,
    AuthorizedMutation,
    CitedSources,
    CommitStore,
    ReferralRequest,
    RefusalMetadata,
    Scope,
    SlotFacts,
    SourceAuthority,
)

COMMIT_DOMAIN = "commercial-pc"
"""The policy domain of this installation. Never read from a request (plan R26)."""

AnswerKeys = Callable[[UUID, Mapping[str, Any]], Awaitable[Iterable[ResourceKey]]]
ResponseGuard = Callable[[CommitResult], object]


class AttemptNotFound(Exception):
    """No attempt the caller may learn about. Callers map it to the generic 404."""


def _uuid_refs(raw: object) -> tuple[UUID, ...]:
    if not isinstance(raw, list):
        return ()
    try:
        return tuple(UUID(str(ref)) for ref in raw)
    except ValueError:
        return ()


def ending_refs(temporal: object) -> tuple[UUID, ...]:
    """Well-formed ending refs. A malformed block is refused with its own reason code
    inside the operation, after authorization."""
    return _uuid_refs(temporal.get("ending_evidence_refs")) if isinstance(temporal, dict) else ()


def _instant(bound: object) -> datetime | None:
    if not isinstance(bound, dict) or not isinstance(bound.get("instant"), str):
        return None
    try:
        value = datetime.fromisoformat(bound["instant"].replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo is not None else None


def conservative_window(temporal: object) -> tuple[datetime | None, datetime | None] | None:
    """A valid-time window that contains every range the commit can place; None for a
    legacy pilot proposal. An unknown or malformed bound widens it (None: unbounded)."""
    if temporal is None:
        return None
    if not isinstance(temporal, dict):
        return None, None
    end = (
        _instant(temporal.get("valid_to")) if temporal.get("valid_to_state") == "BOUNDED" else None
    )
    return _instant(temporal.get("valid_from")), end


def _bytes(document: Mapping[str, Any]) -> bytes:
    """Sorted, compact JSON: RFC 8785 for the integer, string and boolean values the
    answer contracts allow. A legacy pilot float keeps its shortest representation."""
    try:
        return json.dumps(
            document, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (ValueError, TypeError):
        raise CommitRefused(CommitReason.INVALID_REQUEST.value) from None


def _time(value: datetime | None) -> str | None:
    return value.astimezone(UTC).isoformat() if value is not None else None


def _temporal(raw: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if raw is None:
        return None
    block = dict(raw)
    if isinstance(block.get("ending_evidence_refs"), list):
        block["ending_evidence_refs"] = sorted(map(str, block["ending_evidence_refs"]))
    return block


def _semantic(proposal: CommitProposal) -> dict[str, Any]:
    return {
        "slot_id": str(proposal.slot_id),
        "value": dict(proposal.value),
        "valid_from": _time(proposal.valid_from),
        "valid_to": _time(proposal.valid_to),
        "temporal": _temporal(proposal.temporal),
        "change_reason": proposal.change_reason.value if proposal.change_reason else None,
        "review_decision_id": str(proposal.review_decision_id)
        if proposal.review_decision_id
        else None,
        "evidence_refs": sorted({str(r) for r in proposal.evidence_refs}),
        "source_received_at": _time(proposal.source_received_at),
        "artifact_created_at": _time(proposal.artifact_created_at),
        "assertion_created_at": _time(proposal.assertion_created_at),
    }


def basis_document(basis: CommitBasis) -> dict[str, Any]:
    """The `canonical-commit-basis/v1` form."""
    document: dict[str, Any] = {
        "contract": "canonical-commit-basis/v1",
        "context_key": basis.context_key,
        "assertions": [
            {"assertion_id": str(a.assertion_id), "revision": a.revision}
            for a in sorted(basis.assertions)
        ],
        "ontology_release_ref": basis.ontology_release_ref,
        "contract_bundle_sha256": basis.contract_bundle_sha256,
        "source_attestation_ids": sorted(map(str, basis.source_attestation_ids)),
        "expected_source_policy": {
            "policy_id": str(basis.expected_source_policy.policy_id),
            "version": basis.expected_source_policy.version,
        }
        if basis.expected_source_policy
        else None,
    }
    if basis.derivation is not None:
        d = basis.derivation
        document["derivation"] = {
            "contract": "derivation-dependencies/v1",
            "tenant_id": str(d.tenant_id),
            "knowledge_base_id": str(d.knowledge_base_id),
            "rule_ref": d.rule_ref,
            "rule_version": d.rule_version,
            "decision_record_id": str(d.decision_record_id),
            "inputs": [
                {"version_id": str(i.version_id), "slot_id": str(i.slot_id)}
                for i in sorted(d.inputs)
            ],
            "evidence_refs": sorted(map(str, d.evidence_refs)),
        }
    return document


def normalize(proposal: CommitProposal, basis: CommitBasis | None) -> bytes:
    """The complete request as compared under an idempotency key."""
    return _bytes(
        {
            **_semantic(proposal),
            "expected_current_version_id": str(proposal.expected_current_version_id)
            if proposal.expected_current_version_id
            else None,
            "idempotency_key": proposal.idempotency_key,
            "basis": basis_document(basis) if basis else None,
        }
    )


def fingerprint(proposal: CommitProposal, cited: CitedSources) -> bytes:
    """The proposal as compared across idempotency keys (referral identity)."""
    return _bytes(
        {
            **_semantic(proposal),
            "assertions": [[str(a.assertion_id), a.revision] for a in sorted(cited.assertions)],
        }
    )


@dataclass(slots=True)
class _Submission:
    principal: Principal
    proposal: CommitProposal
    basis: CommitBasis | None
    normalized: bytes
    trace_id: str
    evidence_keys: frozenset[ResourceKey] = frozenset()
    policy: PolicyVersionRef | None = None
    scope: Scope | None = None

    @property
    def slot_key(self) -> ResourceKey:
        return ResourceKey(ResourceType.FACT_SLOT, self.proposal.slot_id)

    def identity(self, context: AuthorizedMutation) -> CommitIdentity:
        return CommitIdentity(
            *context.scope,
            self.principal.id,
            self.proposal.slot_id,
            self.proposal.idempotency_key,
        )


class CanonicalCommitCoordinator:
    def __init__(
        self,
        execution: AuthorizationExecution,
        store: CommitStore,
        temporal: CanonicalCommitService,
        *,
        derivations: DerivationRecorder,
        retractions: RetractionRecorder,
        contract_bundle_sha256: str,
        answer_keys: AnswerKeys,
        domain: str = COMMIT_DOMAIN,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._execution = execution
        self._store = store
        self._temporal = temporal
        self._derivations = derivations
        self._retractions = retractions
        self._bundle = contract_bundle_sha256
        self._answer_keys = answer_keys
        self._domain = domain
        self._clock = clock

    # --- entry points -----------------------------------------------------

    async def submit(
        self,
        principal: Principal,
        proposal: CommitProposal,
        basis: CommitBasis | None,
        *,
        trace_id: str,
        guard: ResponseGuard | None = None,
    ) -> CommitAttemptResult:
        """Accept, replay or refer one proposal. Every other refusal raises its shipped
        exception or `CommitRefused` after it was recorded. `guard` validates the
        response while the whole mutation can still roll back."""
        s = _Submission(principal, proposal, basis, normalize(proposal, basis), trace_id)

        async def prepare(decisions: Sequence[AuthorizationDecision]) -> Sequence[ResourceKey]:
            context = await self._entitled(s, decisions[0])
            return await self._closure(
                s,
                context.scope,
                replayed=await self._store.accepted_before(s.identity(context), s.normalized),
            )

        async def operation(decisions: Sequence[AuthorizationDecision]) -> CommitAttemptResult:
            result = await self._accept(s, decisions)
            if guard is not None and result.commit_result is not None:
                guard(result.commit_result)
            return result

        async def emission(result: CommitAttemptResult) -> Sequence[ResourceKey]:
            if result.commit_result is None:
                return ()
            assert s.scope is not None
            return await self._store.result_keys(result.commit_result, s.scope)

        async def sink(
            failure: Exception, decisions: Sequence[AuthorizationDecision]
        ) -> CommitAttemptResult | None:
            return await self._refuse(s, failure, decisions)

        return await self._execution.mutate(
            principal,
            [s.slot_key],
            Action.COMMIT,
            trace_id=trace_id,
            operation=operation,
            prepare_reads=prepare,
            emission_reads=emission,
            refusal_sink=sink,
        )

    async def read_basis(
        self, principal: Principal, proposal: CommitProposal, *, trace_id: str
    ) -> CommitBasis:
        """The server's current basis for a proposal, under the authorization `submit`
        requires. It takes no policy, attempt or slot lock and writes the read audit only."""
        s = _Submission(principal, proposal, None, normalize(proposal, None), trace_id)

        async def prepare() -> Sequence[ResourceKey]:
            scope = await self._store.owner(proposal.slot_id)
            return await self._closure(s, scope, replayed=False) if scope else ()

        async def load(decision: AuthorizationDecision) -> CommitBasis:
            context = await self._entitled(s, decision)
            slot, cited = await self._resolve(s, context)
            if cited is None:
                raise self._unsourced(slot, proposal)
            authority = await self._authority(slot, cited, context, lock=False)
            interval = await self._interval(s, context, None)
            return self._current_basis(
                authority, cited, applicable_release(authority.releases, interval)
            )

        return await self._execution.read(
            principal,
            s.slot_key,
            Action.COMMIT,
            trace_id=trace_id,
            load=load,
            prepare_reads=prepare,
        )

    async def read_attempt(
        self, principal: Principal, slot_id: UUID, attempt_id: UUID, *, trace_id: str
    ) -> CommitAttemptResult:
        """The latest recorded outcome of the caller's own attempt on `slot_id`, under
        current access to the slot, to every document a result discloses and, for a
        referral ID, to the review task. The slot comes first: it opens the knowledge base
        in which an attempt is visible at all."""
        scopes: list[Scope] = []

        async def load(decision: AuthorizationDecision) -> AttemptRecord:
            assert decision.scope is not None
            scopes.append((decision.scope.tenant_id, decision.scope.knowledge_base_id))
            record = await self._store.attempt(attempt_id)
            if record is None or (record.slot_id, record.principal_id) != (slot_id, principal.id):
                raise AttemptNotFound(str(attempt_id))
            if record.referral_id is None:
                return record
            visible = await self._sees_review(principal, record.review_item_id, trace_id)
            return record if visible else replace(record, referral_id=None)

        async def results(record: AttemptRecord) -> Sequence[ResourceKey]:
            return await self._store.result_keys(record.result, scopes[0]) if record.result else ()

        record = await self._execution.read(
            principal,
            ResourceKey(ResourceType.FACT_SLOT, slot_id),
            Action.READ,
            trace_id=trace_id,
            load=load,
            additional_reads=results,
        )
        match record.outcome:
            case "ACCEPTED":
                return CommitAttemptResult(attempt_id, "ACCEPTED", None, record.result, None)
            case "REVIEW_REQUIRED":
                return CommitAttemptResult(
                    attempt_id, "REVIEW_REQUIRED", record.reason_code, None, record.referral_id
                )
        return CommitAttemptResult(
            attempt_id, "REFUSED", record.reason_code, None, record.referral_id
        )

    # --- authority --------------------------------------------------------

    async def _entitled(
        self, s: _Submission, decision: AuthorizationDecision
    ) -> AuthorizedMutation:
        """The separate `execute_canonical_commit` ceiling. The slot grant alone, or a
        reviewer's authority, never accepts a commit."""
        assert decision.scope is not None
        scope = (decision.scope.tenant_id, decision.scope.knowledge_base_id)
        s.scope = scope
        held = await self._store.lock_capability(
            s.principal.id,
            scope,
            OperatorAction.EXECUTE_CANONICAL_COMMIT,
            s.proposal.slot_id,
            self._clock(),
        )
        if held is None:
            raise AuthorizationDenied(
                replace(
                    decision,
                    allowed=False,
                    reason_code=ReasonCode.POLICY_DENIED,
                    matched_membership_ids=(),
                    operation_outcome=OperationOutcome.DENIED,
                )
            )
        return AuthorizedMutation(
            s.principal.id, scope, s.proposal.slot_id, decision.decision_id, s.trace_id
        )

    async def _closure(
        self, s: _Submission, scope: Scope, *, replayed: bool
    ) -> Sequence[ResourceKey]:
        proposal = s.proposal
        keys = await self._store.source_keys(
            proposal,
            ending_refs(proposal.temporal),
            s.basis.derivation if s.basis else None,
            # WHY: a replay writes no remainder, so a later version's documents must not
            # hide a result that already landed.
            None if replayed else conservative_window(proposal.temporal),
            scope,
        )
        s.evidence_keys = keys.evidence
        answers = set(await self._answer_keys(proposal.slot_id, proposal.value))
        return sorted(keys.evidence | keys.other | answers)

    async def _sees_review(
        self, principal: Principal, review_item_id: UUID | None, trace_id: str
    ) -> bool:
        if review_item_id is None:
            return False
        decision = await self._execution.evaluate_now(
            principal,
            ResourceKey(ResourceType.REVIEW_TASK, review_item_id),
            Action.READ,
            trace_id=trace_id,
        )
        return decision.allowed

    # --- evaluation -------------------------------------------------------

    async def _resolve(
        self, s: _Submission, context: AuthorizedMutation
    ) -> tuple[SlotFacts, CitedSources | None]:
        slot = await self._store.slot(s.proposal.slot_id, context.scope)
        if slot is None:
            raise FactSlotNotFound(str(s.proposal.slot_id))
        cited = await self._store.cited(
            s.proposal,
            ending_refs(s.proposal.temporal),
            s.basis.derivation if s.basis else None,
            context.scope,
        )
        return slot, cited

    async def _authority(
        self,
        slot: SlotFacts,
        cited: CitedSources | None,
        context: AuthorizedMutation,
        *,
        lock: bool,
    ) -> SourceAuthority:
        return await self._store.source_authority(
            slot,
            [d.document_version_id for d in cited.documents] if cited else [],
            context.scope,
            domain=self._domain,
            lock=lock,
        )

    async def _interval(
        self,
        s: _Submission,
        context: AuthorizedMutation,
        decisions: Sequence[AuthorizationDecision] | None,
    ) -> EffectiveInterval | None:
        valid: TimeRange | None = await self._temporal.preflight(
            s.proposal,
            authorized_scope=context.scope,
            source_access=self._proof(s, decisions) if decisions else None,
            # A basis read stages no source proof; submission checks eligibility.
            check_sources=decisions is not None,
        )
        return EffectiveInterval(valid.start, valid.end) if valid is not None else None

    def _proof(
        self, s: _Submission, decisions: Sequence[AuthorizationDecision]
    ) -> SourceAccessProof | None:
        # The F0006 source proof covers exactly the evidence-derived reads; reads added
        # for the answer's scope or name evidence are authorized but excluded.
        return self._store.source_access_proof(
            [
                d
                for d in decisions
                if d.resource in s.evidence_keys
                or not (
                    d.action == Action.READ and d.resource.type == ResourceType.CONTENT_ARTIFACT
                )
            ]
        )

    @staticmethod
    def _unsourced(slot: SlotFacts, proposal: CommitProposal) -> Exception:
        if is_reviewed_missing(proposal.change_reason, proposal.value):
            if slot.identity_version is None:
                return TemporalRejected(TemporalReason.RETRACTION_LEGACY_SLOT)
            if proposal.review_decision_id is None:
                return TemporalRejected(TemporalReason.REVIEW_DECISION_REQUIRED)
            return TemporalRejected(TemporalReason.REVIEW_DECISION_INVALID)
        return CommitRefused(CommitReason.ASSERTION_INELIGIBLE.value)

    def _current_basis(
        self,
        authority: SourceAuthority,
        cited: CitedSources,
        release: SourcePolicyRelease | None,
    ) -> CommitBasis:
        return CommitBasis(
            context_key=authority.context.context_key if authority.context else None,
            assertions=cited.assertions,
            ontology_release_ref=authority.ontology_release_ref,
            contract_bundle_sha256=self._bundle,
            source_attestation_ids=tuple(
                sorted((a.attestation_id for a in authority.attestations.values()), key=str)
            ),
            expected_source_policy=release.ref if release else None,
        )

    async def _accept(
        self, s: _Submission, decisions: Sequence[AuthorizationDecision]
    ) -> CommitAttemptResult:
        proposal = s.proposal
        primary = next(
            d for d in decisions if d.resource == s.slot_key and d.action == Action.COMMIT
        )
        context = await self._entitled(s, primary)
        slot, cited = await self._resolve(s, context)
        derivation = s.basis.derivation if s.basis else None
        await self._store.lock_cited(
            slot.slot_id, cited, [i.slot_id for i in derivation.inputs] if derivation else ()
        )
        authority = await self._authority(slot, cited, context, lock=True)
        attempt = await self._store.reserve_attempt(
            s.identity(context), s.normalized, self._clock()
        )
        if not attempt.matches:
            raise CommitRefused(CommitReason.IDEMPOTENCY_PAYLOAD_MISMATCH.value)
        if attempt.accepted is not None:
            return CommitAttemptResult(attempt.attempt_id, "REPLAYED", None, attempt.accepted, None)

        interval = await self._interval(s, context, decisions)
        if derivation is not None:
            await self._derivations.validate(context, derivation)
        if cited is None:
            raise self._unsourced(slot, proposal)
        if s.basis is None:
            raise CommitRefused(CommitReason.SOURCE_AUTHORITY_REQUIRED.value)
        release = applicable_release(authority.releases, interval)
        s.policy = release.ref if release else None
        current = self._current_basis(authority, cited, release)
        if not s.basis.matches(current):
            raise CommitRefused(CommitReason.SOURCE_BASIS_STALE.value, current_basis=current)
        selection = select_source(
            authority,
            release,
            cited.documents,
            allow_withdrawn=proposal.change_reason is ChangeReason.RETRACTED,
        )

        proposed, answers = await self._temporal.answers(
            proposal, [x.value for x in cited.statements], authorized_scope=context.scope
        )
        stated = list(zip(cited.statements, answers, strict=True))
        # A reviewed correction differs from its source on purpose. Its decision is checked
        # by the temporal rules, whose refusal is more exact, so the sources follow them.
        corrected = proposal.change_reason is ChangeReason.CORRECTED
        required = derivation is None and not is_reviewed_missing(
            proposal.change_reason, proposal.value
        )
        if not corrected:
            require_support(slot.predicate_key, proposed, stated, required=required)

        # The slot inherits the restriction of every cited source and derivation input
        # before anything is written, and the accepting actor must still pass the
        # tightened envelope. Slots that would depend on each other are denied here.
        inputs = sorted({i.slot_id for i in derivation.inputs}, key=str) if derivation else ()
        await self._store.tighten_slot(proposal.slot_id, cited.artifact_ids, inputs, context.scope)
        tightened = await self._execution.evaluate_now(
            s.principal, s.slot_key, Action.COMMIT, trace_id=s.trace_id
        )
        if not tightened.allowed:
            raise AuthorizationDenied(tightened)

        readable = {d.resource for d in decisions if d.action == Action.READ and d.allowed}

        async def disclosure_check(predecessors: tuple[FactVersion, ...]) -> None:
            # SEC-F8-NEW-01: remainders repeat their predecessors' attestation dates.
            # A document missing here belongs to a version committed after the up-front
            # READ check, so the commit is a retryable 409 and returns nothing.
            refs = tuple(
                ref for v in predecessors for ref in (*v.evidence_refs, *v.ending_evidence_refs)
            )
            if not set(await self._store.attesting_keys(refs, context.scope)) <= readable:
                raise StaleVersionError("attesting documents changed concurrently")

        result = await self._temporal.commit(
            proposal,
            authorized_scope=context.scope,
            authorization_decision_id=context.decision_id,
            acceptance_proof=AcceptanceProof(
                attempt.attempt_id, context.decision_id, *context.scope, proposal.slot_id
            ),
            source_access=self._proof(s, decisions),
            disclosure_check=disclosure_check,
        )
        if corrected:
            require_support(slot.predicate_key, proposed, stated, required=required)
        if await self._store.rests_on_deleted(proposal.slot_id):
            raise CommitRefused(CommitReason.ASSERTION_INELIGIBLE.value)
        if interval is None:
            # Only a person can place such a proposal; accepting it would skip coverage.
            raise ContractError("CONTRACT_MODEL_MISMATCH")
        assert authority.context is not None
        await self._store.record_acceptance(
            context,
            Acceptance(
                attempt.attempt_id,
                result,
                selection,
                authority.context,
                current,
                fingerprint(proposal, cited),
            ),
            self._clock(),
        )
        accepted_version = result.fact_version_ids[-1]
        if derivation is not None:
            await self._derivations.record(
                context, ResultRef("FACT_VERSION", accepted_version), derivation
            )
        if proposal.change_reason is ChangeReason.RETRACTED:
            assert proposal.review_decision_id is not None
            await self._retractions.record(
                context,
                commit_id=result.commit_id,
                successor_id=accepted_version,
                review_decision_id=proposal.review_decision_id,
            )
        return CommitAttemptResult(attempt.attempt_id, "ACCEPTED", None, result, None)

    # --- refusal ----------------------------------------------------------

    def _code(self, failure: Exception) -> str | None:
        match failure:
            case CommitRefused():
                return failure.code
            case TemporalRejected():
                return failure.code.value
            case FactAnswerRejected():
                return str(failure.code).lower()
            case StaleVersionError():
                return CommitReason.STALE_VERSION.value
            case InvalidRangeError():
                return CommitReason.INVALID_RANGE.value
            case LegacyTemporalUnsupported():
                return CommitReason.INVALID_REQUEST.value
            case ContractError():
                return CommitReason.CONTRACT_INVARIANT_FAILED.value
        return self._store.classify(failure)

    async def _refuse(
        self,
        s: _Submission,
        failure: Exception,
        decisions: Sequence[AuthorizationDecision],
    ) -> CommitAttemptResult | None:
        """Record one refusal in the new transaction the facade opened after it rolled
        the business work back and authorized the same keys again. Returns the 202
        outcome, or None so that the shipped exception reaches the caller."""
        code = self._code(failure)
        if code is None:
            return None
        refusal = REFUSALS[code]
        context = await self._entitled(s, decisions[0])
        now = self._clock()
        attempt = await self._store.reserve_attempt(s.identity(context), s.normalized, now)
        if not attempt.matches:
            await self._store.record_refusal(
                context,
                RefusalMetadata(
                    attempt.attempt_id,
                    "KEY_MISMATCH",
                    CommitReason.IDEMPOTENCY_PAYLOAD_MISMATCH.value,
                    None,
                    None,
                ),
                now,
            )
            return None
        if attempt.accepted is not None:
            # A resend, or the loser of two identical requests, failed after the commit
            # landed. The attempt's outcome stays ACCEPTED.
            return None
        referral_id = item_id = None
        if refusal.family is not None:
            _slot, cited = await self._resolve(s, context)
            if cited is None:
                raise AuthorizationUnavailable("the cited sources changed")
            blamed = failure.assertion_ids if isinstance(failure, CommitRefused) else ()
            referral_id, item_id = await self._store.refer(
                context,
                ReferralRequest(
                    attempt.attempt_id,
                    refusal.family,
                    code,
                    fingerprint(s.proposal, cited),
                    # A display entry point; the lowest ID carries no precedence.
                    min(blamed or [a.assertion_id for a in cited.assertions], key=str),
                    cited,
                ),
                now,
            )
        referred = refusal.status == 202
        await self._store.record_refusal(
            context,
            RefusalMetadata(
                attempt.attempt_id,
                "REVIEW_REQUIRED" if referred else "REFUSED",
                code,
                s.policy,
                referral_id,
            ),
            now,
        )
        if not referred:
            return None
        visible = await self._sees_review(s.principal, item_id, s.trace_id)
        return CommitAttemptResult(
            attempt.attempt_id, "REVIEW_REQUIRED", code, None, referral_id if visible else None
        )
