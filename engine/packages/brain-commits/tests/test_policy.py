"""F0018-S0001: the pure source-policy evaluator, and the command rules over a fake store."""

from __future__ import annotations

import itertools
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from brain_commits.policy import (
    SourceAuthorityPolicyService,
    applicable_release,
    require_support,
    select_source,
)
from brain_commits.ports import BoundContext, CitedDocument, SourceAuthority, Statement
from brain_domain.commits import (
    ApplicabilityKey,
    CommitRefused,
    Disposition,
    EffectiveInterval,
    OperatorAction,
    OperatorRefused,
    PolicyVersionRef,
    SourceAttestation,
    SourceFamily,
    SourcePolicyRelease,
    SourcePolicyRule,
    VerifiedOperatorContext,
)

TENANT, KB = uuid4(), uuid4()
KEY = ApplicabilityKey(TENANT, KB, "commercial-pc", "gl:limit@v1", "EX-GL-001:issued-terms")
ISSUED, ASKED = SourceFamily.AUTHENTICATED_ISSUED_PACKAGE, SourceFamily.SUBMISSION
D2026, D2027 = datetime(2026, 1, 1, tzinfo=UTC), datetime(2027, 1, 1, tzinfo=UTC)
FOREVER = EffectiveInterval(None, None)


def release(rules=None, effective=FOREVER, key=KEY, version=1, policy=None):  # type: ignore[no-untyped-def]
    rules = rules or {ISSUED: Disposition.AUTHORITATIVE, ASKED: Disposition.REQUESTED_TERMS}
    return SourcePolicyRelease(
        PolicyVersionRef(policy or uuid4(), version),
        key,
        effective,
        tuple(SourcePolicyRule(f"rule-{f.value}", f, d) for f, d in rules.items()),
        "approval",
    )


def cite() -> CitedDocument:
    return CitedDocument(uuid4(), (uuid4(),))


def attested(*families: tuple[CitedDocument, SourceFamily], withdrawn=(), context=True):  # type: ignore[no-untyped-def]
    return SourceAuthority(
        BoundContext(uuid4(), KEY.context_key) if context else None,
        (),
        {
            d.document_version_id: SourceAttestation(
                uuid4(), TENANT, KB, d.document_version_id, family, KEY.context_key, "approval"
            )
            for d, family in families
        },
        frozenset(d.document_version_id for d in withdrawn),
        "none",
    )


def code(*args, **kwargs) -> tuple[str, tuple[UUID, ...]]:  # type: ignore[no-untyped-def]
    with pytest.raises(CommitRefused) as refused:
        select_source(*args, **kwargs)
    return refused.value.code, tuple(refused.value.assertion_ids)


def test_an_issued_source_is_authoritative_and_a_request_is_not() -> None:
    issued, asked = cite(), cite()
    authority, policy = attested((issued, ISSUED), (asked, ASKED)), release()
    selection = select_source(authority, policy, [issued])
    assert (selection.policy_id, selection.version) == (policy.ref.policy_id, 1)
    assert selection.rule_id == f"rule-{ISSUED.value}"
    assert code(authority, policy, [asked])[0] == "source_not_authoritative"
    assert code(authority, policy, [issued, asked])[0] == "source_authority_conflict"


def support(proposed, *stated, predicate="gl:limit@v1", raw=None, **options):  # type: ignore[no-untyped-def]
    """The refusal code and how many assertions it blames, or None."""
    qualified = options.pop("qualified", False)
    pairs = [(Statement(uuid4(), predicate, raw or {}, qualified), answer) for answer in stated]
    try:
        require_support("gl:limit@v1", proposed, pairs, **options)
    except CommitRefused as refused:
        return refused.code, len(refused.assertion_ids)
    return None


def test_a_cited_source_must_state_exactly_the_proposed_answer() -> None:
    two, five = {"state": "PRESENT", "amount": 2}, {"state": "PRESENT", "amount": 5}
    assert support(two, two, dict(reversed(two.items()))) is None
    # CR-F18-10: nothing cited for the answer supports nothing. The two exceptions are a
    # reviewed missing answer and the result of a registered rule.
    assert support(two) == ("ASSERTION_INELIGIBLE", 0)
    assert support(two, required=False) is None
    conflict = "source_authority_conflict"
    assert support(five, two) == (conflict, 1)
    assert support(two, two, five, None) == (conflict, 2)
    assert support({"amount": 2}, {"amount": 5}) == (conflict, 1)  # a legacy pilot value
    absent = {"state": "NOT_FOUND"}
    assert support(absent, None, absent) is None
    assert support(absent, two) == (conflict, 1)
    # CR-F18-12: prose that states an amount is no agreement with "not found".
    assert support(absent, None, raw={"literal": "$2,000,000"}) == (conflict, 1)
    # CR-F18-15: silence is no explicit "no", and no other state either.
    for state in ("EXPLICIT_NEGATIVE", "NOT_APPLICABLE", "AMBIGUOUS", "ILLEGIBLE"):
        assert support({"state": state}, None) == (conflict, 1)
        assert support({"state": state}, {"state": state}) is None
    assert support(two, two, qualified=True) == ("ASSERTION_INELIGIBLE", 1)
    # Another predicate is never matched by likeness, whatever the value.
    assert support(two, two, predicate="gl:limit@v2") == ("ASSERTION_INELIGIBLE", 1)


def test_order_never_decides_between_agreeing_sources() -> None:
    same = [cite(), cite()]
    chosen = {
        select_source(attested(*((d, ISSUED) for d in same)), release(), order).rule_id
        for order in itertools.permutations(same)
    }
    assert chosen == {f"rule-{ISSUED.value}"}


def test_refusals_name_the_assertions_they_blame() -> None:
    good, bare, odd = cite(), cite(), cite()
    authority = attested((good, ISSUED), (odd, SourceFamily.BROKER_CORRESPONDENCE))
    assert code(authority, release(), [good, bare]) == (
        "source_attestation_required",
        bare.assertion_ids,
    )
    assert code(authority, release(), [good, odd]) == (
        "source_authority_no_rule",
        odd.assertion_ids,
    )


def test_no_context_release_or_source_means_no_rule() -> None:
    document = cite()
    authority = attested((document, ISSUED))
    assert code(authority, None, [document])[0] == "source_authority_no_rule"
    assert code(authority, release(), [])[0] == "source_authority_no_rule"
    unbound = attested((document, ISSUED), context=False)
    assert code(unbound, release(), [document])[0] == "source_authority_no_rule"


def test_a_withdrawn_source_supports_only_a_reviewed_retraction() -> None:
    document = cite()
    authority = attested((document, ISSUED), withdrawn=[document])
    assert code(authority, release(), [document]) == ("source_withdrawn", document.assertion_ids)
    assert select_source(authority, release(), [document], allow_withdrawn=True)


@pytest.mark.parametrize(
    ("effective", "wanted", "matches"),
    [
        (EffectiveInterval(D2026, D2027), EffectiveInterval(D2026, D2027), True),
        (EffectiveInterval(D2026, D2027), EffectiveInterval(D2026, None), False),
        (EffectiveInterval(D2026, None), EffectiveInterval(None, D2027), False),
        (EffectiveInterval(D2027, None), EffectiveInterval(D2026, D2027), False),
        (FOREVER, EffectiveInterval(None, None), True),
        (FOREVER, None, True),
    ],
)
def test_a_release_must_cover_the_whole_interval(effective, wanted, matches) -> None:  # type: ignore[no-untyped-def]
    policy = release(effective=effective)
    assert applicable_release([policy], wanted) is (policy if matches else None)


def test_two_covering_releases_conflict_in_either_order() -> None:
    """S0001 AC4: the database forbids this state; the evaluator still never picks one."""
    pair = [release(), release({ISSUED: Disposition.ADVISORY})]
    for order in (pair, pair[::-1]):
        with pytest.raises(CommitRefused, match="source_authority_conflict"):
            applicable_release(order, EffectiveInterval(D2026, D2027))


class Store:
    """Only what a refusal can reach: any write would raise AttributeError."""

    def __init__(self, *known: SourcePolicyRelease, active=()) -> None:  # type: ignore[no-untyped-def]
        self.known = {r.ref: r for r in known}
        self.active = tuple(active)
        self.selected: list[tuple[PolicyVersionRef, bool]] = []

    async def release(self, ref, _scope):  # type: ignore[no-untyped-def]
        return self.known.get(ref)

    async def lock_key(self, _key) -> None:  # type: ignore[no-untyped-def]
        return None

    async def active_releases(self, _key):  # type: ignore[no-untyped-def]
        return self.active

    async def select_release(self, target, _operator, *, activate, **_):  # type: ignore[no-untyped-def]
        self.selected.append((target.ref, activate))
        return uuid4()


OPERATOR = VerifiedOperatorContext(
    uuid4(), TENANT, KB, OperatorAction.RELEASE_SOURCE_POLICY, uuid4(), 1, "trace", "key-00001"
)


def service(store: Store) -> SourceAuthorityPolicyService:
    return SourceAuthorityPolicyService(store, lambda: D2026)  # type: ignore[arg-type]


async def refusal(awaitable) -> str:  # type: ignore[no-untyped-def]
    with pytest.raises(OperatorRefused) as refused:
        await awaitable
    return refused.value.code


async def test_release_refuses_foreign_ambiguous_and_existing_versions() -> None:
    known = release()
    commands = service(Store(known))
    foreign = release(key=ApplicabilityKey(TENANT, uuid4(), *(KEY.domain, "p", "c")))
    assert await refusal(commands.release(OPERATOR, foreign)) == "not_found"
    twice = SourcePolicyRelease(
        PolicyVersionRef(uuid4(), 1), KEY, FOREVER, (known.rules[0], known.rules[0]), "approval"
    )
    assert await refusal(commands.release(OPERATOR, twice)) == "policy_rules_invalid"
    empty = release(effective=EffectiveInterval(D2027, D2026))
    assert await refusal(commands.release(OPERATOR, empty)) == "policy_interval_invalid"
    assert await refusal(commands.release(OPERATOR, known)) == "policy_version_exists"


async def test_activation_replaces_exactly_the_expected_version() -> None:
    old = release()
    new = release(version=2, policy=old.ref.policy_id)

    async def activate(active, expected):  # type: ignore[no-untyped-def]
        store = Store(old, new, active=active)
        await service(store).activate(
            OPERATOR, new.ref, expected_active=expected, approval_ref="approval"
        )
        return store.selected

    assert await activate((old,), old.ref) == [(old.ref, False), (new.ref, True)]
    assert await activate((), None) == [(new.ref, True)]
    assert await refusal(activate((old,), None)) == "policy_activation_conflict"
    assert await refusal(activate((), old.ref)) == "policy_activation_stale"
    assert await refusal(activate((new,), new.ref)) == "policy_activation_stale"


async def test_deactivating_an_inactive_release_is_stale() -> None:
    known = release()
    commands = service(Store(known))
    arguments = {"reason": "r", "approval_ref": "a"}
    assert await refusal(commands.deactivate(OPERATOR, known.ref, **arguments)) == (
        "policy_activation_stale"
    )
    missing = PolicyVersionRef(uuid4(), 9)
    assert await refusal(commands.deactivate(OPERATOR, missing, **arguments)) == "not_found"
