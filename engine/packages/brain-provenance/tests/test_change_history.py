"""ChangeHistoryReader orchestration (F0010, ADR-0083 D5): discovery before source
authorization, materialization only after, topology and output-contract guards."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from brain_domain.authx import ResourceKey, ResourceType
from brain_domain.principal import Principal, PrincipalKind, PrincipalStatus
from brain_domain.provenance import LineageUnavailable
from brain_provenance.change_history import ChangeHistoryPlan, ChangeHistoryReader

T, K = uuid4(), uuid4()
SLOT_ID = uuid4()
SLOT = ResourceKey(ResourceType.FACT_SLOT, SLOT_ID)
ARTIFACT = ResourceKey(ResourceType.CONTENT_ARTIFACT, uuid4())
NOW = datetime(2026, 11, 30, tzinfo=UTC)
CHANGE_ID = uuid4()


def _change(reason: str = "retracted", change_id=CHANGE_ID) -> dict:  # type: ignore[no-untyped-def]
    return {
        "change_id": str(change_id),
        "reason": reason,
        "from_version_id": str(uuid4()),
        "to_version_id": str(uuid4()),
        "recorded_at": NOW.isoformat(),
        "actor_kind": "service",
    }


class FakeRepository:
    def __init__(self, events: list[str], changes: list[dict] | None = None) -> None:
        self.events = events
        self.changes = [_change()] if changes is None else changes
        self.plan = ChangeHistoryPlan(
            slot_id=SLOT_ID,
            version_id=None,
            tenant_id=T,
            knowledge_base_id=K,
            change_ids=(CHANGE_ID,),
            source_keys=(SLOT, ARTIFACT),
            incomplete=(),
        )

    async def discover(self, slot_id, version_id, recorded_as_of):  # type: ignore[no-untyped-def]
        self.events.append("discover")
        return self.plan

    async def materialize(self, plan, recorded_as_of):  # type: ignore[no-untyped-def]
        self.events.append("materialize")
        return self.changes


class FakeExecution:
    def __init__(self, events: list[str], *, deny: set[ResourceKey] | None = None) -> None:
        self.events = events
        self.deny = deny or set()
        self.authorized: list[ResourceKey] = []

    async def read(  # type: ignore[no-untyped-def]
        self, principal, key, action, *, trace_id, load, requested, prepare_reads
    ):
        keys = await prepare_reads()
        self.authorized = list(keys)
        if self.deny & set(keys):
            raise PermissionError("denied")
        return await load(None)


def _principal() -> Principal:
    return Principal(uuid4(), PrincipalKind.USER, "https://issuer", "s", PrincipalStatus.ACTIVE)


async def _read(repository, execution=None, **kw):  # type: ignore[no-untyped-def]
    reader = ChangeHistoryReader(repository, execution or FakeExecution(repository.events))
    return await reader.read(_principal(), SLOT_ID, trace_id="t", **kw)


async def test_complete_history_for_a_slot_root() -> None:
    events: list[str] = []
    execution = FakeExecution(events)
    result = await _read(FakeRepository(events), execution)
    assert events == ["discover", "materialize"]
    assert execution.authorized == [ARTIFACT]  # the anchor is not re-decided
    assert result["completeness"] == "COMPLETE"
    assert result["root"] == {"kind": "fact_slot", "id": str(SLOT_ID)}
    assert result["recorded_as_of"] is None
    assert "incomplete_reasons" not in result
    assert result["changes"][0]["actor_kind"] == "service"


async def test_version_root_and_recorded_as_of_are_echoed() -> None:
    events: list[str] = []
    version_id = uuid4()
    repository = FakeRepository(events)
    repository.plan = replace(repository.plan, version_id=version_id)
    result = await _read(repository, version_id=version_id, recorded_as_of=NOW)
    assert result["root"] == {"kind": "fact_version", "id": str(version_id)}
    assert result["recorded_as_of"] == NOW.isoformat()


async def test_unspecified_legacy_reason_marks_the_history_incomplete() -> None:
    events: list[str] = []
    repository = FakeRepository(events, [_change("unspecified")])
    result = await _read(repository)
    assert result["completeness"] == "INCOMPLETE"
    assert result["incomplete_reasons"] == ["LEGACY_REASON_UNSPECIFIED"]


async def test_plan_incomplete_reasons_are_merged_and_sorted() -> None:
    events: list[str] = []
    repository = FakeRepository(events, [_change("unspecified")])
    repository.plan = replace(repository.plan, incomplete=("TRAVERSAL_LIMIT", "CYCLE_DETECTED"))
    result = await _read(repository)
    assert result["incomplete_reasons"] == [
        "CYCLE_DETECTED",
        "LEGACY_REASON_UNSPECIFIED",
        "TRAVERSAL_LIMIT",
    ]


async def test_denied_source_means_zero_materialize_calls() -> None:
    events: list[str] = []
    with pytest.raises(PermissionError):
        await _read(FakeRepository(events), FakeExecution(events, deny={ARTIFACT}))
    assert "materialize" not in events


async def test_plan_for_a_different_slot_is_unavailable() -> None:
    events: list[str] = []
    repository = FakeRepository(events)
    repository.plan = replace(repository.plan, slot_id=uuid4())
    with pytest.raises(LineageUnavailable):
        await _read(repository)
    assert "materialize" not in events


async def test_changed_topology_is_unavailable() -> None:
    events: list[str] = []
    with pytest.raises(LineageUnavailable):
        await _read(FakeRepository(events, [_change(change_id=uuid4())]))


async def test_output_contract_violation_returns_no_partial_history() -> None:
    events: list[str] = []
    with pytest.raises(LineageUnavailable):
        await _read(FakeRepository(events, [_change("not-a-reason")]))


@pytest.mark.parametrize("actor", ["user", "service", "agent"])
async def test_actor_kind_is_preserved_from_the_repository(actor) -> None:
    change = {**_change(), "actor_kind": actor}
    result = await _read(FakeRepository([], [change]))
    assert result["changes"][0]["actor_kind"] == actor


async def test_missing_actor_kind_is_an_explicit_metadata_gap() -> None:
    repository = FakeRepository([], [{**_change(), "actor_kind": None}])
    repository.plan = replace(repository.plan, incomplete=("METADATA_UNAVAILABLE",))
    result = await _read(repository)
    assert result["changes"][0]["actor_kind"] is None
    assert result["completeness"] == "INCOMPLETE"
    assert result["incomplete_reasons"] == ["METADATA_UNAVAILABLE"]


@pytest.mark.parametrize("actor", [None, "invented"])
async def test_unknown_actor_cannot_be_returned_as_complete_history(actor) -> None:
    with pytest.raises(LineageUnavailable):
        await _read(FakeRepository([], [{**_change(), "actor_kind": actor}]))


async def test_actor_kind_cannot_be_silently_omitted() -> None:
    change = _change()
    del change["actor_kind"]
    with pytest.raises(LineageUnavailable):
        await _read(FakeRepository([], [change]))
