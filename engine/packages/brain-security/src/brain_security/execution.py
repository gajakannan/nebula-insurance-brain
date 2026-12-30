"""Transaction-aware authorization execution (F0002-S0006, ADR-0062).

`AuthorizationExecution` is the only way an async consumer performs a protected
operation. It reloads current authority inside the caller's unit of work, evaluates
with the shared pure evaluator, and makes the audit record durable before anything
leaves the process:

| Outcome                  | Behaviour                                                        |
|--------------------------|------------------------------------------------------------------|
| allowed read             | evaluate/lock -> load payload -> append decision -> commit -> return |
| denied / missing read    | append minimal denial -> commit -> `AuthorizationDenied` (404)   |
| allowed mutation         | stage decision -> operation in same UoW -> commit together       |
| failed mutation          | rollback -> append `failed` decision in a fresh transaction      |
| refused with a sink      | rollback -> decide again -> `failed` decisions + refusal record  |
| denied mutation          | rollback -> append denial in a fresh transaction                 |
| storage/audit failure    | abort -> `AuthorizationUnavailable` (503); no payload, no success |

Lock order (policy pointer, principal authority rows by ID, delegation row,
resource-access rows by key, then the operation's own rows) is the store's
contract. Nothing is cached across operations.
"""

from __future__ import annotations

import contextlib
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import partial
from typing import Protocol, TypeVar
from uuid import UUID, uuid4

from brain_domain.authx import (
    NO_FILTER,
    Action,
    AuthorizationContext,
    AuthorizationDecision,
    Delegation,
    OperationOutcome,
    PolicyRelease,
    RequestedScope,
    ResourceEnvelope,
    ResourceKey,
    ScopeSlice,
)
from brain_domain.principal import Principal

from brain_security.evaluation import (
    DependencySet,
    PolicyEvaluator,
    collect_dependencies,
    evaluate,
    pending_dependency_keys,
)

T = TypeVar("T")

type PrepareReads = Callable[[Sequence[AuthorizationDecision]], Awaitable[Sequence[ResourceKey]]]
type RefusalSink[R] = Callable[[Exception, Sequence[AuthorizationDecision]], Awaitable[R | None]]


class AuthorizationDenied(Exception):
    """Denied or nonexistent protected resource. Callers map this to the same
    non-disclosing 404 used for a missing resource; the reason stays in audit."""

    def __init__(self, decision: AuthorizationDecision) -> None:
        super().__init__("authorization denied")
        self.decision = decision


class AuthorizationUnavailable(Exception):
    """Current authority or durable audit could not be read/written. Callers map
    this to a sanitized 503; no protected data or successful effect is released."""


@dataclass(frozen=True, slots=True)
class PrincipalAuthority:
    principal: Principal
    revision: int


class AuthorityReader(Protocol):
    """Synchronous trusted reads inside one unit of work (implemented in
    brain_persistence). Both the async API and the sync worker drive the same
    `decide` over this port, so the lock/load orchestration exists exactly once."""

    def open(
        self, principal_id: UUID, keys: Sequence[ResourceKey], delegation_id: UUID | None
    ) -> None:
        """Bind this unit of work to the principal and to the knowledge base that owns
        `keys` (F0018). Called before any other read. An unknown resource, or one the
        principal may not reach, leaves the unit of work without a scope: every later read
        finds nothing and the operation ends in the same audited denial."""
        ...

    def current_policy_release(self) -> str | None:
        """Read the current release pointer FOR SHARE."""
        ...

    def peek_delegation(self, delegation_id: UUID) -> Delegation | None:
        """Unlocked read, only to learn the (immutable) acting principal."""
        ...

    def lock_authority(self, principal_ids: Sequence[UUID]) -> dict[UUID, PrincipalAuthority]:
        """Reload principals and FOR SHARE their authority rows in ascending ID order."""
        ...

    def lock_delegation(self, delegation_id: UUID) -> Delegation | None: ...

    def scope_slices(self, principal_id: UUID) -> tuple[ScopeSlice, ...]:
        """Unrevoked grant slices; validity windows are judged by the evaluator."""
        ...

    def hydrate(
        self, key: ResourceKey, *, require_record: bool = True, for_update: bool = False
    ) -> ResourceEnvelope | None:
        """Lock the resource-access row (FOR SHARE unless `for_update`) and verify it
        against the semantic row's ownership. `None` when missing or inconsistent
        (fail closed)."""
        ...


class AuthorityStore(Protocol):
    """Async unit of work used by `AuthorizationExecution`."""

    async def run_sync(self, fn: Callable[[AuthorityReader], T]) -> T:
        """Run `fn` against a synchronous reader bound to this unit of work."""
        ...

    async def append_decision(self, decision: AuthorizationDecision) -> None: ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


@dataclass(frozen=True, slots=True)
class Evaluated:
    """One evaluated resource with the trusted inputs needed for the pre-effect recheck."""

    context: AuthorizationContext
    key: ResourceKey
    envelope: ResourceEnvelope | None
    dependencies: DependencySet
    decision: AuthorizationDecision
    delegation_unresolved: bool = False


def assemble_context(
    *,
    authenticated: PrincipalAuthority,
    acting: PrincipalAuthority,
    delegation: Delegation | None,
    at: datetime,
    release: PolicyRelease,
    slices: tuple[ScopeSlice, ...],
    requested: RequestedScope,
    trace_id: str,
) -> AuthorizationContext:
    """The one context constructor shared by the async and sync adapters."""
    return AuthorizationContext(
        authenticated=authenticated.principal,
        acting=acting.principal,
        delegation=delegation,
        authorization_time=at,
        authority_revision=acting.revision,
        policy_release=release,
        scope_slices=slices,
        requested_scope=requested,
        trace_id=trace_id,
    )


def recheck(evaluated: Evaluated, policy: PolicyEvaluator, at: datetime) -> Evaluated:
    """Re-evaluate the same trusted inputs at the effect time so an expiry that
    passes between decision and effect still denies (assembly plan Step 3.7)."""
    if not evaluated.decision.allowed:
        return evaluated
    context = replace(evaluated.context, authorization_time=at)
    decision = evaluate(
        context,
        evaluated.key,
        evaluated.envelope,
        evaluated.dependencies,
        evaluated.decision.action,
        policy,
        decision_id=evaluated.decision.decision_id,
        delegation_unresolved=evaluated.delegation_unresolved,
    )
    return replace(evaluated, context=context, decision=decision)


def _with_denial(
    decisions: Sequence[AuthorizationDecision], denial: AuthorizationDecision
) -> list[AuthorizationDecision]:
    """The denial replaces the decision it narrows, or joins the set it was not in."""
    return [d for d in decisions if d.decision_id != denial.decision_id] + [denial]


def utc_now() -> datetime:
    return datetime.now(UTC)


def decide(
    reader: AuthorityReader,
    policy: PolicyEvaluator,
    release: PolicyRelease,
    *,
    authenticated_id: UUID,
    keys: Sequence[ResourceKey],
    action: str,
    requested: RequestedScope,
    trace_id: str,
    delegation_id: UUID | None,
    clock: Callable[[], datetime],
    new_id: Callable[[], UUID],
    require_record: bool = True,
    for_update: bool = False,
) -> list[Evaluated]:
    """Lock and load current trusted state, then evaluate every key (ADR-0062).

    The single orchestration shared by the async API facade and the sync worker.
    Lock order: policy pointer, principal authority rows by ID, delegation row,
    resource-access rows by key. The authorization time is read only after the
    locks are held, so a revocation committed before this call is observed.
    `require_record=False` is only for a worker step on an artifact whose trusted
    submitter provisioned its metadata before the record exists. `for_update=True` is
    for a commit, which may tighten its slot's restrictions: taking the row FOR UPDATE
    at the start avoids a share-to-update deadlock between two commits (F0018)."""
    reader.open(authenticated_id, keys, delegation_id)
    if reader.current_policy_release() != release.release_id:
        raise AuthorizationUnavailable("policy release is not current")

    acting_id = authenticated_id
    peeked: Delegation | None = None
    if delegation_id is not None:
        peeked = reader.peek_delegation(delegation_id)
        if peeked is not None:
            acting_id = peeked.acting_principal_id
    authorities = reader.lock_authority(sorted({authenticated_id, acting_id}, key=str))
    if authenticated_id not in authorities or acting_id not in authorities:
        raise AuthorizationUnavailable("principal authority is missing")

    delegation = reader.lock_delegation(delegation_id) if delegation_id else None
    delegation_valid = delegation_id is None or (
        delegation is not None
        and peeked is not None
        and delegation.acting_principal_id == peeked.acting_principal_id
        and delegation.executor_principal_id == authenticated_id
    )
    at = clock()
    if not delegation_valid:
        # A forged/unknown/mis-bound delegation: evaluate as the executor alone and
        # deny; the executor's own grants are never substituted (S0005 AC4).
        acting_id, delegation = authenticated_id, None
    context = assemble_context(
        authenticated=authorities[authenticated_id],
        acting=authorities[acting_id],
        delegation=delegation,
        at=at,
        release=release,
        slices=reader.scope_slices(acting_id),
        requested=requested,
        trace_id=trace_id,
    )
    results: list[Evaluated] = []
    for key in sorted(set(keys)):
        envelope = (
            reader.hydrate(key, require_record=require_record, for_update=True)
            if for_update
            else reader.hydrate(key, require_record=require_record)
        )
        dependencies = DependencySet()
        if envelope is not None:
            hydrated: dict[ResourceKey, ResourceEnvelope | None] = {}
            while pending := pending_dependency_keys(envelope, hydrated):
                for dependency_key in pending:
                    hydrated[dependency_key] = reader.hydrate(dependency_key)
            dependencies = collect_dependencies(envelope, hydrated)
        decision = evaluate(
            context,
            key,
            envelope,
            dependencies,
            action,
            policy,
            decision_id=new_id(),
            delegation_unresolved=not delegation_valid,
        )
        results.append(
            Evaluated(context, key, envelope, dependencies, decision, not delegation_valid)
        )
    return results


class AuthorizationExecution:
    def __init__(
        self,
        store: AuthorityStore,
        policy: PolicyEvaluator,
        release: PolicyRelease,
        *,
        clock: Callable[[], datetime] = utc_now,
        new_id: Callable[[], UUID] = uuid4,
    ) -> None:
        self._store = store
        self._policy = policy
        self._release = release
        self._clock = clock
        self._new_id = new_id

    async def _decide(
        self,
        authenticated: Principal,
        keys: Sequence[ResourceKey],
        action: str,
        requested: RequestedScope,
        trace_id: str,
        delegation_id: UUID | None,
        for_update: bool = False,
    ) -> list[Evaluated]:
        return await self._store.run_sync(
            lambda reader: decide(
                reader,
                self._policy,
                self._release,
                authenticated_id=authenticated.id,
                keys=keys,
                action=action,
                requested=requested,
                trace_id=trace_id,
                delegation_id=delegation_id,
                clock=self._clock,
                new_id=self._new_id,
                for_update=for_update,
            )
        )

    async def _guarded_decide(
        self,
        authenticated: Principal,
        keys: Sequence[ResourceKey],
        action: str,
        requested: RequestedScope,
        trace_id: str,
        delegation_id: UUID | None,
        for_update: bool = False,
    ) -> list[Evaluated]:
        try:
            return await self._decide(
                authenticated, keys, action, requested, trace_id, delegation_id, for_update
            )
        except AuthorizationUnavailable:
            await self._safe_rollback()
            raise
        except Exception as exc:  # noqa: BLE001 - any authority read failure fails closed
            await self._safe_rollback()
            raise AuthorizationUnavailable("current authority unavailable") from exc

    async def _safe_rollback(self) -> None:
        # The original failure is what matters; a failed rollback adds nothing.
        with contextlib.suppress(Exception):
            await self._store.rollback()

    async def _persist_fresh(self, decisions: Sequence[AuthorizationDecision]) -> None:
        """Roll back any business work, then durably audit in a new transaction."""
        await self._safe_rollback()
        try:
            for decision in decisions:
                await self._store.append_decision(decision)
            await self._store.commit()
        except Exception as exc:  # noqa: BLE001
            await self._safe_rollback()
            raise AuthorizationUnavailable("decision audit could not be persisted") from exc

    async def _deny(self, evaluated: Sequence[Evaluated]) -> AuthorizationDenied:
        decisions = [
            e.decision
            if not e.decision.allowed
            else e.decision.with_outcome(OperationOutcome.FAILED)
            for e in evaluated
        ]
        await self._persist_fresh(decisions)
        denied = next(d for d in decisions if not d.allowed)
        return AuthorizationDenied(denied)

    def _recheck_all(self, evaluated: Sequence[Evaluated]) -> list[Evaluated]:
        at = self._clock()
        return [recheck(e, self._policy, at) for e in evaluated]

    async def read(
        self,
        authenticated: Principal,
        key: ResourceKey,
        action: str,
        *,
        trace_id: str,
        load: Callable[[AuthorizationDecision], Awaitable[T]],
        requested: RequestedScope = NO_FILTER,
        delegation_id: UUID | None = None,
        additional_reads: Callable[[T], Awaitable[Sequence[ResourceKey]]] | None = None,
        prepare_reads: Callable[[], Awaitable[Sequence[ResourceKey]]] | None = None,
    ) -> T:
        """Load once under the primary lock, then authorize dependencies derived
        from that exact private payload before auditing and returning it. All
        authority/resource locks remain held until the single final commit.

        `prepare_reads` (F0009, opt-in) runs after the primary decision and before
        `load`: it discovers metadata-only requirements, and every one of them is
        authorized and locked before any protected payload is loaded. A denied or
        missing requirement aborts the whole read. When it is supplied, authority
        is rechecked again after `load`, so an expiry during the load still denies."""
        evaluated = await self._guarded_decide(
            authenticated, [key], action, requested, trace_id, delegation_id
        )
        if not evaluated[0].decision.allowed:
            raise await self._deny(evaluated)
        evaluated = self._recheck_all(evaluated)
        if not evaluated[0].decision.allowed:
            raise await self._deny(evaluated)
        decision = evaluated[0].decision
        if prepare_reads is not None:
            # WHY: requirements come from metadata only, so no protected payload is
            # materialized until every source READ has been decided in this UoW.
            evaluated = await self._authorize_more(
                evaluated, prepare_reads, authenticated, requested, trace_id, delegation_id
            )
        try:
            payload = await load(decision)
        except AuthorizationDenied as denied:
            # A ceiling checked by the load itself (F0018 capability): audited as a denial.
            await self._persist_fresh(
                _with_denial(
                    [e.decision.with_outcome(OperationOutcome.FAILED) for e in evaluated],
                    denied.decision,
                )
            )
            raise
        except Exception:
            await self._persist_fresh(
                [e.decision.with_outcome(OperationOutcome.FAILED) for e in evaluated]
            )
            raise
        if prepare_reads is not None:
            evaluated = self._recheck_all(evaluated)
            if not all(e.decision.allowed for e in evaluated):
                raise await self._deny(evaluated)
        if additional_reads is not None:
            # WHY: a separate scope read would commit and release the current
            # authority locks before returning the answer. Deriving keys from
            # this exact payload also prevents authorizing one version's scope
            # and then returning a freshly selected, different version.
            try:
                source_keys = sorted(set(await additional_reads(payload)))
                source_evaluated = (
                    await self._guarded_decide(
                        authenticated, source_keys, Action.READ, requested, trace_id, delegation_id
                    )
                    if source_keys
                    else []
                )
            except Exception:
                await self._persist_fresh(
                    [e.decision.with_outcome(OperationOutcome.FAILED) for e in evaluated]
                )
                raise
            evaluated.extend(source_evaluated)
            if not all(e.decision.allowed for e in evaluated):
                raise await self._deny(evaluated)
            evaluated = self._recheck_all(evaluated)
            if not all(e.decision.allowed for e in evaluated):
                raise await self._deny(evaluated)
        try:
            for item in evaluated:
                await self._store.append_decision(
                    item.decision.with_outcome(OperationOutcome.SUCCEEDED)
                )
            await self._store.commit()
        except Exception as exc:  # noqa: BLE001 - no payload leaves without durable audit
            await self._safe_rollback()
            raise AuthorizationUnavailable("read audit could not be persisted") from exc
        return payload

    async def evaluate_now(
        self, authenticated: Principal, key: ResourceKey, action: str, *, trace_id: str
    ) -> AuthorizationDecision:
        """Current decision inside the caller's unit of work. It is not audited and
        releases nothing: the caller uses it only to narrow its own result."""
        (evaluated,) = await self._guarded_decide(
            authenticated, [key], action, NO_FILTER, trace_id, None
        )
        return evaluated.decision

    async def _authorize_more(
        self,
        evaluated: list[Evaluated],
        discover: Callable[[], Awaitable[Sequence[ResourceKey]]],
        authenticated: Principal,
        requested: RequestedScope,
        trace_id: str,
        delegation_id: UUID | None,
    ) -> list[Evaluated]:
        """Authorize metadata-derived READ requirements inside the same unit of work,
        then recheck the whole set; any denial persists the audit and raises."""
        try:
            keys = sorted(set(await discover()))
            more = (
                await self._guarded_decide(
                    authenticated, keys, Action.READ, requested, trace_id, delegation_id
                )
                if keys
                else []
            )
        except Exception:
            await self._persist_fresh(
                [e.decision.with_outcome(OperationOutcome.FAILED) for e in evaluated]
            )
            raise
        combined = [*evaluated, *more]
        if not all(e.decision.allowed for e in combined):
            raise await self._deny(combined)
        combined = self._recheck_all(combined)
        if not all(e.decision.allowed for e in combined):
            raise await self._deny(combined)
        return combined

    async def _refused(
        self,
        failure: Exception,
        evaluated: Sequence[Evaluated],
        sink: RefusalSink[T] | None,
        authenticated: Principal,
        requested: RequestedScope,
        trace_id: str,
        delegation_id: UUID | None,
    ) -> T:
        """Roll back the business work, then record the refusal durably. With a sink
        (F0018) the same keys are decided again in a new transaction, so a caller
        whose access disappeared gets the generic denial and no evidence-bearing
        record. The sink returns a replacement result, or None to keep the failure."""
        if isinstance(failure, AuthorizationDenied):
            await self._persist_fresh(
                _with_denial(
                    [e.decision.with_outcome(OperationOutcome.FAILED) for e in evaluated],
                    failure.decision,
                )
            )
            raise failure
        if sink is None or isinstance(failure, AuthorizationUnavailable):
            await self._persist_fresh(
                [e.decision.with_outcome(OperationOutcome.FAILED) for e in evaluated]
            )
            raise failure
        await self._safe_rollback()
        fresh: list[Evaluated] = []
        for action in dict.fromkeys(e.decision.action for e in evaluated):
            fresh.extend(
                await self._guarded_decide(
                    authenticated,
                    [e.key for e in evaluated if e.decision.action == action],
                    action,
                    requested,
                    trace_id,
                    delegation_id,
                    action == Action.COMMIT,
                )
            )
        fresh = self._recheck_all(fresh)
        if not all(e.decision.allowed for e in fresh):
            raise await self._deny(fresh)
        decisions = [e.decision.with_outcome(OperationOutcome.FAILED) for e in fresh]
        try:
            for decision in decisions:
                await self._store.append_decision(decision)
            replacement = await sink(failure, decisions)
            await self._store.commit()
        except AuthorizationDenied as denied:
            await self._persist_fresh(_with_denial(decisions, denied.decision))
            raise
        except Exception as exc:  # noqa: BLE001 - never claim a record that was not written
            await self._safe_rollback()
            raise AuthorizationUnavailable("refusal could not be recorded") from exc
        if replacement is None:
            raise failure
        return replacement

    async def mutate(
        self,
        authenticated: Principal,
        keys: Sequence[ResourceKey],
        action: str,
        *,
        trace_id: str,
        operation: Callable[[Sequence[AuthorizationDecision]], Awaitable[T]],
        requested: RequestedScope = NO_FILTER,
        delegation_id: UUID | None = None,
        additional_reads: Callable[[], Awaitable[Sequence[ResourceKey]]] | None = None,
        prepare_reads: PrepareReads | None = None,
        emission_reads: Callable[[T], Awaitable[Sequence[ResourceKey]]] | None = None,
        refusal_sink: RefusalSink[T] | None = None,
    ) -> T:
        """Authorize every key (resolved and locked before any mutation), run the
        operation in the same UoW, and commit its effects with the decisions.

        F0018, all opt-in: `prepare_reads` is `additional_reads` that also receives the
        allowed primary decisions. `emission_reads` names what the result discloses;
        each key is READ-authorized after the operation, and a denial rolls the whole
        mutation back. `refusal_sink` records a refusal, see `_refused`."""
        if not keys:
            raise ValueError("a protected mutation names at least one resource")
        evaluated = await self._guarded_decide(
            authenticated,
            keys,
            action,
            requested,
            trace_id,
            delegation_id,
            action == Action.COMMIT,
        )
        if not all(e.decision.allowed for e in evaluated):
            raise await self._deny(evaluated)
        evaluated = self._recheck_all(evaluated)
        if not all(e.decision.allowed for e in evaluated):
            raise await self._deny(evaluated)
        refused = partial(
            self._refused,
            sink=refusal_sink,
            authenticated=authenticated,
            requested=requested,
            trace_id=trace_id,
            delegation_id=delegation_id,
        )
        if additional_reads is not None or prepare_reads is not None:
            # WHY: source access joins this mutation's UoW. Calling the read
            # facade here would commit the caller's transaction prematurely.
            try:
                found: set[ResourceKey] = set()
                if prepare_reads is not None:
                    found.update(await prepare_reads([e.decision for e in evaluated]))
                if additional_reads is not None:
                    found.update(await additional_reads())
                source_evaluated = (
                    await self._guarded_decide(
                        authenticated,
                        sorted(found),
                        Action.READ,
                        requested,
                        trace_id,
                        delegation_id,
                    )
                    if found
                    else []
                )
            except Exception as exc:  # noqa: BLE001 - re-raised after the durable audit
                return await refused(exc, evaluated)
            evaluated.extend(source_evaluated)
            if not all(e.decision.allowed for e in evaluated):
                raise await self._deny(evaluated)
            evaluated = self._recheck_all(evaluated)
            if not all(e.decision.allowed for e in evaluated):
                raise await self._deny(evaluated)
        decisions = [e.decision for e in evaluated]
        try:
            # Mutation rows may reference this audit through an immediate FK.
            # Staging success is transactional: rollback removes it with effects.
            for decision in decisions:
                await self._store.append_decision(decision.with_outcome(OperationOutcome.SUCCEEDED))
        except Exception as exc:  # noqa: BLE001 - no effect without its audit
            await self._safe_rollback()
            raise AuthorizationUnavailable("mutation audit could not be staged") from exc
        evaluated = self._recheck_all(evaluated)
        if not all(e.decision.allowed for e in evaluated):
            raise await self._deny(evaluated)
        try:
            result = await operation(decisions)
            released = (
                sorted(set(await emission_reads(result))) if emission_reads is not None else []
            )
            emitted = (
                await self._guarded_decide(
                    authenticated, released, Action.READ, requested, trace_id, delegation_id
                )
                if released
                else []
            )
        except Exception as exc:  # noqa: BLE001 - re-raised after the durable audit
            return await refused(exc, evaluated)
        if emission_reads is not None:
            evaluated = self._recheck_all([*evaluated, *emitted])
            if not all(e.decision.allowed for e in evaluated):
                raise await self._deny(evaluated)
        try:
            for item in emitted:
                await self._store.append_decision(
                    item.decision.with_outcome(OperationOutcome.SUCCEEDED)
                )
            await self._store.commit()
        except Exception as exc:  # noqa: BLE001 - no unaudited successful mutation
            await self._safe_rollback()
            raise AuthorizationUnavailable("mutation and audit could not be committed") from exc
        return result
