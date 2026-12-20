"""F0014-S0005 worker behavior offline: job modes, lease-time selection verification
and the content-only branch (ADR-0085 D4, D7; G0 R12, R13, R15)."""

from __future__ import annotations

from dataclasses import dataclass, field
from threading import Event
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from brain_ingestion import content_workflow
from brain_ingestion import document_worker as dw
from brain_ingestion.document_worker import AttemptFailed, DocumentTask, DocumentWorker
from brain_jobs.queue import JobLease
from pydantic import ValidationError

SHA = "a" * 64
DIGEST = "b" * 64


def interpret_payload(**extra: Any) -> dict[str, Any]:
    return {
        "document_id": str(uuid4()),
        "version_id": str(uuid4()),
        "source_sha256": SHA,
        "recipe_sha256": SHA,
        "profile_id": "gl-limits-a",
        "profile_version": "1",
        "schema_sha256": SHA,
        "actor_id": str(uuid4()),
        "correlation_id": str(uuid4()),
        **extra,
    }


def content_payload(selection: UUID, **extra: Any) -> dict[str, Any]:
    payload = interpret_payload(
        job_mode="content-only",
        profile_selection_id=str(selection),
        document_profile_ref="gl-coverage-form@1",
        document_profile_digest=DIGEST,
        **extra,
    )
    for name in ("profile_id", "profile_version", "schema_sha256"):
        payload.pop(name)
    return payload


def test_legacy_payload_keeps_interpret_meaning_and_byte_shape() -> None:
    payload = interpret_payload()
    task = DocumentTask.model_validate(payload)
    assert task.job_mode == "interpret" and task.profile_selection_id is None
    dumped = task.model_dump(mode="json", exclude_defaults=True)
    assert set(dumped) == set(payload)  # no new key appears in a legacy payload


def test_job_mode_field_rules() -> None:
    selection = uuid4()
    assert DocumentTask.model_validate(content_payload(selection)).job_mode == "content-only"
    with pytest.raises(ValidationError, match="no extraction profile"):
        DocumentTask.model_validate({**content_payload(selection), "profile_id": "gl-limits-a"})
    with pytest.raises(ValidationError, match="no extraction profile"):
        DocumentTask.model_validate({**content_payload(selection), "pipeline": "direct-baseline"})
    with pytest.raises(ValidationError, match="requires its profile selection"):
        bare = content_payload(selection)
        for name in ("profile_selection_id", "document_profile_ref", "document_profile_digest"):
            bare.pop(name)
        DocumentTask.model_validate(bare)
    with pytest.raises(ValidationError, match="requires its extraction profile"):
        missing = interpret_payload()
        missing.pop("schema_sha256")
        DocumentTask.model_validate(missing)
    with pytest.raises(ValidationError, match="together"):
        DocumentTask.model_validate(interpret_payload(profile_selection_id=str(selection)))


@dataclass
class _Queue:
    lease: JobLease
    lease_seconds: float = 0.3
    outcomes: list[tuple[str, str]] = field(default_factory=list)
    finished: list[tuple[str, bool]] = field(default_factory=list)
    launches: int = 0

    def claim(self) -> JobLease:
        return self.lease

    def heartbeat(self, lease: JobLease) -> None:
        return None

    def conversion_started(self, lease: JobLease) -> None:
        self.launches += 1

    def conversion_launches(self, job_id: object) -> int:
        return self.launches

    def fail(self, lease: JobLease, *, reason: str) -> None:
        self.outcomes.append(("fail", reason))

    def retry(self, lease: JobLease, *, reason: str) -> None:
        self.outcomes.append(("retry", reason))

    def finish(self, lease: JobLease, result_ref: str, *, deliver: bool = True) -> None:
        self.finished.append((result_ref, deliver))


def lease_for(payload: dict[str, Any], job_id: UUID | None = None) -> JobLease:
    return JobLease(job_id or uuid4(), uuid4(), uuid4(), uuid4(), 0, 1, payload)


def binding(lease: JobLease, *, mode: str = "CONTENT_ONLY", **overrides: Any) -> dict[str, Any]:
    record = {
        "tenant_id": lease.tenant_id,
        "knowledge_base_id": lease.knowledge_base_id,
        "artifact_id": lease.artifact_id,
        "outcome": "SELECTED",
        "job_id": lease.job_id,
        "job_mode": mode,
        "profile_ref": lease.payload["document_profile_ref"],
        "profile_digest": lease.payload["document_profile_digest"],
        "extraction_ref": None if mode == "CONTENT_ONLY" else "gl-limits-a@1",
        "extraction_schema_sha256": None if mode == "CONTENT_ONLY" else SHA,
    }
    record.update(overrides)
    return record


def worker(
    queue: _Queue,
    *,
    selection: Any,
    supervised: bool = True,
    decisions: list[str] | None = None,
    models: list[str] | None = None,
) -> DocumentWorker:
    calls = decisions if decisions is not None else []
    model_calls = models if models is not None else []

    def authorize_for_job(lease: JobLease):  # type: ignore[no-untyped-def]
        return lambda tenant, kb, artifact, action: calls.append(action)

    def client_factory(cancelled: Event):  # type: ignore[no-untyped-def]
        model_calls.append("client")
        raise AssertionError("no model client may be created")

    return DocumentWorker(
        queue=queue,  # type: ignore[arg-type]
        store=None,  # type: ignore[arg-type]
        authorize_for_job=authorize_for_job,  # type: ignore[arg-type]
        client_factory=client_factory,  # type: ignore[arg-type]
        publish_content=lambda *_a, **_k: None,  # type: ignore[arg-type]
        converter=None if supervised else object(),  # type: ignore[arg-type]
        supervisor=object() if supervised else None,  # type: ignore[arg-type]
        load_accepted=lambda *_: None,  # type: ignore[arg-type,return-value]
        load_selection=selection,
    )


@pytest.fixture
def fake_content(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    seen: list[dict[str, Any]] = []

    def fake(**kwargs: Any) -> Any:
        seen.append(kwargs)
        kwargs["authorize"](uuid4(), uuid4(), uuid4(), "ingest")
        artifact = kwargs["lease"].artifact_id
        return SimpleNamespace(
            manifest=SimpleNamespace(source_sha256=kwargs["task"].source_sha256),
            key=SimpleNamespace(artifact_id=artifact),
        )

    monkeypatch.setattr(dw, "load_or_convert_content", fake)
    return seen


def test_content_only_retains_under_ingest_only_with_zero_model_calls(
    fake_content: list[dict[str, Any]],
) -> None:
    lease = lease_for(content_payload(uuid4()))
    queue, decisions, models = _Queue(lease), [], []
    w = worker(queue, selection=lambda _id: binding(lease), decisions=decisions, models=models)
    assert w.run_one() is True
    assert queue.outcomes == []
    ((ref, deliver),) = queue.finished
    assert deliver is False and ref.startswith(
        f"content/{lease.tenant_id}/{lease.knowledge_base_id}/"
    )
    assert set(decisions) == {"ingest"}  # never `interpret`
    assert models == []
    (call,) = fake_content
    assert call["interpret"] is False and call["converter"] is None and call["profile"] is None


def test_content_only_without_the_supervisor_is_terminal(
    fake_content: list[dict[str, Any]],
) -> None:
    lease = lease_for(content_payload(uuid4()))
    queue = _Queue(lease)
    w = worker(queue, selection=lambda _id: binding(lease), supervised=False)
    assert w.run_one() is True
    assert queue.outcomes == [("fail", "unsupported_targeting")] and fake_content == []


@pytest.mark.parametrize(
    "override",
    [
        {"outcome": "REJECTED"},
        {"job_mode": "INTERPRET"},
        {"profile_digest": "c" * 64},
        {"profile_ref": "gl-endorsement@1"},
        {"job_id": uuid4()},
        {"tenant_id": uuid4()},
        {"artifact_id": uuid4()},
        {"extraction_ref": "gl-limits-a@1"},
    ],
)
def test_selection_mismatch_is_terminal_before_any_step(
    override: dict[str, Any], fake_content: list[dict[str, Any]]
) -> None:
    lease = lease_for(content_payload(uuid4()))
    queue, decisions = _Queue(lease), []
    w = worker(queue, selection=lambda _id: binding(lease, **override), decisions=decisions)
    assert w.run_one() is True
    assert queue.outcomes == [("fail", "profile_selection_changed")]
    assert decisions == [] and fake_content == [] and queue.launches == 0


def test_missing_selection_or_loader_is_terminal(fake_content: list[dict[str, Any]]) -> None:
    lease = lease_for(content_payload(uuid4()))
    for selection in (lambda _id: None, None):
        queue = _Queue(lease)
        assert worker(queue, selection=selection).run_one() is True
        assert queue.outcomes == [("fail", "profile_selection_changed")]
    assert fake_content == []


def test_interpret_job_verifies_its_binding_and_never_degrades(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    selection = uuid4()
    payload = interpret_payload(
        profile_selection_id=str(selection),
        document_profile_ref="gl-declarations@1",
        document_profile_digest=DIGEST,
        pipeline="direct-baseline",
    )
    lease = lease_for(payload)
    reached: list[str] = []

    def interpret_path(*_a: Any, **_k: Any) -> None:
        reached.append("interpret")
        raise AttemptFailed("interpretation_failed")

    monkeypatch.setattr(dw, "load_profile", interpret_path)
    queue = _Queue(lease)
    w = worker(queue, selection=lambda _id: binding(lease, mode="INTERPRET"))
    w.run_one()
    assert reached == ["interpret"] and queue.finished == []
    # A wrong extraction binding is a selection change, not an interpretation.
    queue = _Queue(lease)
    w = worker(
        queue,
        selection=lambda _id: binding(lease, mode="INTERPRET", extraction_schema_sha256="d" * 64),
    )
    w.run_one()
    assert queue.outcomes == [("fail", "profile_selection_changed")] and reached == ["interpret"]


def test_profile_selection_changed_is_terminal() -> None:
    assert "profile_selection_changed" in dw._TERMINAL


def test_load_or_convert_decides_ingest_only_for_content_only() -> None:
    decisions: list[str] = []
    accepted = SimpleNamespace(key=SimpleNamespace(artifact_id=uuid4()))
    lease = lease_for(content_payload(uuid4()))
    task = DocumentTask.model_validate(lease.payload)

    def run(interpret: bool) -> None:
        content_workflow.load_or_convert_content(
            lease=lease,
            task=task,
            store=None,
            authorize=lambda *a: decisions.append(a[3]),  # type: ignore[arg-type]
            publisher=None,
            load_accepted=lambda _l: accepted,
            converter=None,  # type: ignore[arg-type]
            client_factory=None,
            cancelled=Event(),
            profile=None,
            v2_writer_enabled=False,  # type: ignore[arg-type]
            interpret=interpret,
        )

    run(False)
    assert decisions == ["ingest"]
    run(True)
    assert decisions == ["ingest", "ingest", "interpret"]


def test_in_process_conversion_refuses_content_only(monkeypatch: pytest.MonkeyPatch) -> None:
    lease = lease_for(content_payload(uuid4(), content_contract_version=1))
    task = DocumentTask.model_validate(lease.payload)

    class Store:
        class objects:  # noqa: N801 - stand-in namespace
            @staticmethod
            def read(_key: str) -> bytes:
                return b"x"

        @staticmethod
        def load_verified(_key: Any) -> Any:
            from brain_content.object_store import ObjectNotFoundError

            raise ObjectNotFoundError("absent")

    monkeypatch.setattr(
        content_workflow.hashlib, "sha256", lambda _b: SimpleNamespace(hexdigest=lambda: SHA)
    )
    with pytest.raises(RuntimeError, match="interpret job"):
        content_workflow.load_or_convert_content(
            lease=lease,
            task=task,
            store=Store(),
            authorize=lambda *a: None,  # type: ignore[arg-type]
            publisher=None,
            load_accepted=None,
            converter=object(),  # type: ignore[arg-type]
            client_factory=None,
            cancelled=Event(),
            profile=None,
            v2_writer_enabled=False,  # type: ignore[arg-type]
            interpret=False,
        )
