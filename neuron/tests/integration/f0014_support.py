"""F0014 neuron PostgreSQL harness shared by the submission proofs and the S0008 cases.

Each test owns a new database migrated to head (`BRAIN_MIGRATION_ADMIN_URL`). The
tenant/KB has the committed `insurance-documents@1` active through a direct,
guard-satisfying seed (the F0012 review gate itself is proved in the engine suite).
Conversion uses the real Docling adapter in process; the model is a recorded
transport; synthetic schedule and trigger assertions enter through the real F0006
admission service. Everything is synthetic and labelled so.
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import tempfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from threading import BoundedSemaphore, Event
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import httpx
import psycopg
import pytest
from alembic import command
from alembic.config import Config
from brain_content.checkpoints import CheckpointStore
from brain_content.config import LocalObjectStoreConfig
from brain_content.object_store import LocalFilesystemObjectStore
from brain_content.store import LocalContentArtifactStore
from brain_documents import store as documents
from brain_documents.classification import Declared
from brain_domain.assertions import ProducerContext
from brain_domain.principal import PrincipalKind
from brain_extraction.vllm_graph_client import VllmGraphClient
from brain_ingestion.docling_adapter import DoclingAdapter
from brain_ingestion.document_worker import DocumentWorker
from brain_ingestion.submission import enqueue_document
from brain_jobs.queue import DocumentJobQueue, jobs
from brain_persistence.authx import SqlAlchemyAuthorityStore
from brain_persistence.models import ContentArtifact, SemanticInterpretationRun
from brain_security.casbin_adapter import CasbinAuthorizationAdapter
from brain_security.execution import AuthorizationExecution
from brain_testing import fixtures
from brain_testing.documents import seed_documents_release
from brain_worker.content_access import SourceContentAccess
from brain_worker.content_publication import AuthorizedContentPublisher
from brain_worker.document_delivery import DocumentJobAuthorization, DocumentResultImporter
from psycopg import sql
from reportlab.pdfgen.canvas import Canvas  # type: ignore[import-untyped]
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[3]
POLICY = ROOT / "planning-mds/security/policies"
DOCS_RELEASE_REF = json.loads(
    (ROOT / "ontology/releases/insurance-documents/1/manifest.json").read_text()
)["release_ref"]


@pytest.fixture
def database() -> Iterator[Engine]:
    admin = os.environ.get("BRAIN_MIGRATION_ADMIN_URL")
    if not admin:
        if os.environ.get("BRAIN_REQUIRE_POSTGRES") == "1":
            pytest.fail("BRAIN_REQUIRE_POSTGRES=1 but BRAIN_MIGRATION_ADMIN_URL is unset")
        pytest.skip("set BRAIN_MIGRATION_ADMIN_URL for owned F0014 PostgreSQL databases")
    admin = admin.replace("postgresql+psycopg://", "postgresql://")
    name = "f0014_qe_" + secrets.token_hex(6)
    with psycopg.connect(admin, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = admin.rsplit("/", 1)[0] + "/" + name
    os.environ["BRAIN_DATABASE_URL"] = url.replace("postgresql://", "postgresql+psycopg://")
    try:
        with psycopg.connect(url, autocommit=True) as connection:
            connection.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
        ini = ROOT / "engine/migrations/alembic.ini"
        config = Config(str(ini))
        config.set_main_option("script_location", str(ini.parent))
        command.upgrade(config, "head")
        engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://"))
        yield engine
        engine.dispose()
    finally:
        with psycopg.connect(admin, autocommit=True) as connection:
            connection.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name))
            )


class InProcessSupervisor:
    """Stand-in for `SupervisedConverter`: the same Docling adapter, in process."""

    staging_root = Path(tempfile.gettempdir())

    _adapters: dict[bool, DoclingAdapter] = {}

    def __init__(self) -> None:
        self.conversions = 0

    def convert(
        self, source: bytes, *, attempt_id: str, capture_provenance: bool, cancelled: Event
    ) -> Any:
        self.conversions += 1
        adapter = self._adapters.setdefault(
            capture_provenance, DoclingAdapter(capture_provenance=capture_provenance)
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.pdf"
            path.write_bytes(source)
            return SimpleNamespace(parsed=adapter.parse(path))


def pdf(folder: Path, name: str, *lines: str) -> Path:
    path = folder / f"{name}.pdf"
    canvas = Canvas(str(path), pagesize=(612, 792), invariant=1)
    canvas.setFont("Helvetica", 16)
    for index, line in enumerate(lines):
        canvas.drawString(72, 700 - 36 * index, line)
    canvas.save()
    return path


def recorded_model(calls: list[httpx.Request]):  # type: ignore[no-untyped-def]
    """A recorded gl-limits-a answer; no network."""

    def factory(cancelled: Event) -> VllmGraphClient:
        def response(request: httpx.Request) -> httpx.Response:
            calls.append(request)
            content = json.dumps(
                {"each_occurrence_limit": "$1,000,000", "general_aggregate_limit": "$2,000,000"}
            )
            return httpx.Response(
                200,
                json={
                    "id": "recorded-f0014",
                    "object": "chat.completion",
                    "created": 1,
                    "model": "fixture",
                    "choices": [
                        {
                            "index": 0,
                            "finish_reason": "stop",
                            "message": {"role": "assistant", "content": content},
                        }
                    ],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70},
                },
            )

        return VllmGraphClient(
            base_url="http://127.0.0.1:8000/v1",
            api_key="recorded",
            model_id="fixture",
            model_revision="a" * 40,
            token_counter=lambda *_: 200,
            slots=BoundedSemaphore(1),
            cancelled=cancelled,
            http_client=httpx.Client(transport=httpx.MockTransport(response)),
        )

    return factory


@dataclass
class Env:
    engine: Engine
    url: str
    tenant: UUID
    kb: UUID
    actor: UUID
    operator: UUID
    queue: DocumentJobQueue
    store: CheckpointStore
    authorization: DocumentJobAuthorization
    access: SourceContentAccess
    publisher: AuthorizedContentPublisher
    policy: CasbinAuthorizationAdapter
    folder: Path
    v2: bool = False
    principal: Any = None
    model_calls: list[httpx.Request] = field(default_factory=list)
    supervisor: InProcessSupervisor = field(default_factory=InProcessSupervisor)

    def submit(self, path: Path, declared: Declared, **kwargs: Any) -> Any:
        return enqueue_document(
            self.engine,
            self.queue,
            self.store,
            self.authorization,
            self.access,
            source_path=path,
            tenant_id=kwargs.pop("tenant", self.tenant),
            knowledge_base_id=kwargs.pop("kb", self.kb),
            actor_id=kwargs.pop("actor", self.actor),
            declared=declared,
            classifications=["internal"],
            source_acl_ids=[],
            v2_writer_enabled=self.v2,
            pipeline="direct-baseline",
            attributed_to=self.operator,
            **kwargs,
        )

    def worker(self) -> DocumentWorker:
        def load_selection(selection_id: UUID) -> Any:
            with Session(self.engine) as session:
                return documents.selection_binding(session, selection_id)

        return DocumentWorker(
            queue=self.queue,
            store=self.store,
            authorize_for_job=self.authorization.for_job,
            client_factory=recorded_model(self.model_calls),
            publish_content=self.publisher.publish_manifest,
            load_accepted=self.access.resolve,
            supervisor=self.supervisor,  # type: ignore[arg-type]
            v2_writer_enabled=self.v2,
            load_selection=load_selection,
        )

    def drain(self) -> None:
        """Process every queued job and import every delivered result."""
        worker = self.worker()
        importer = DocumentResultImporter(
            self.engine, self.store, self.authorization.for_job, read_artifact=self.access.read
        )
        while True:
            worked = worker.run_one()
            if worker.last_reason is not None:
                raise AssertionError(f"job failed: {worker.last_reason}")
            imported = importer.run_one()
            if not worked and not imported:
                return

    def count(self, table: Any, *where: Any) -> int:
        with Session(self.engine) as session:
            return int(session.scalar(select(func.count()).select_from(table).where(*where)) or 0)

    def rows(self, query: str, *params: Any) -> list[tuple]:
        with self.engine.connect() as conn:
            return [tuple(r) for r in conn.exec_driver_sql(query, params).fetchall()]

    def payload(self, job_id: UUID) -> dict[str, Any]:
        with Session(self.engine) as session:
            return session.scalar(select(jobs.c.payload).where(jobs.c.id == str(job_id)))  # type: ignore[return-value]

    def run_for(self, artifact_id: UUID) -> UUID | None:
        with Session(self.engine) as session:
            return session.scalar(
                select(SemanticInterpretationRun.id).where(
                    SemanticInterpretationRun.artifact_id == artifact_id
                )
            )

    # --- synthetic schedule and trigger assertions (S0008 edge case, A9) -------------

    def synthetic_run(self, artifact_id: UUID) -> UUID:
        """A synthetic COMPLETE run for a content-only member, proof database only."""
        run_id = uuid4()
        with Session(self.engine) as session, session.begin():
            session.add(
                SemanticInterpretationRun(
                    id=run_id,
                    artifact_id=artifact_id,
                    profile_id="f0014-synthetic-schedule",
                    profile_version="1",
                    status="complete",
                    counters={},
                    run_configuration={"synthetic": "F0014-S0008 A9"},
                    tenant_id=self.tenant,
                    knowledge_base_id=self.kb,
                )
            )
        return run_id

    def admit(
        self, artifact_id: UUID, run_id: UUID, subjects: Sequence[Sequence[tuple[str, Any, str]]]
    ) -> Any:
        """Admit typed assertions through the F0006 service. Each subject is a list of
        (predicate, typed value, quote); the quote must appear in a content block."""
        return asyncio.run(self._admit(artifact_id, run_id, subjects))

    async def _admit(
        self, artifact_id: UUID, run_id: UUID, subjects: Sequence[Sequence[tuple[str, Any, str]]]
    ) -> Any:
        from brain_assertions.admission import AssertionAdmissionService
        from brain_assertions.service import AssertionWriteService
        from brain_persistence.assertions import (
            SqlAlchemyAdmissionSources,
            SqlAlchemyAssertionRepository,
        )

        with Session(self.engine) as session:
            artifact = session.get(ContentArtifact, artifact_id)
            assert artifact is not None
            version_id = artifact.document_version_id
        bundle = self.access.read(_probe(self, artifact_id), artifact_id)
        blocks = {b.text: b.block_id for b in bundle.blocks}

        def evidence(quote: str) -> dict[str, Any]:
            block = next((bid for text, bid in blocks.items() if quote in text), None)
            assert block is not None, f"quote not in content: {quote!r} / {list(blocks)}"
            return {
                "artifact_id": str(artifact_id),
                "block_id": block,
                "quote": quote,
                "model_selector": {"char_start": 99999, "char_end": 100000},
            }

        entities, records = [], []
        for facts in subjects:
            subject = uuid4()
            entities.append(
                {
                    "id": str(subject),
                    "entity_type": "Document",
                    "label": facts[0][2],
                    "introducing_evidence": [evidence(facts[0][2])],
                }
            )
            for predicate, value, quote in facts:
                records.append(
                    json.dumps(
                        {
                            "id": str(uuid4()),
                            "assertion_kind": "TYPED_ASSERTION",
                            "subject_ref": str(subject),
                            "object": {"kind": "LITERAL", "value": value},
                            "predicate_id": predicate,
                            "ontology_release": DOCS_RELEASE_REF,
                            "source_relation": None,
                            "qualifiers": {},
                            "time_mention_refs": [],
                            "valid_time_claim": None,
                            "mode": "ASSERTED",
                            "origin": "DOCUMENT_INTERPRETATION",
                            "interpretation_basis": "EXPLICIT",
                            "model_confidence": 0.99,
                            "evidence": [evidence(quote)],
                        },
                        separators=(",", ":"),
                    ).encode()
                )
        context = ProducerContext(
            tenant_id=self.tenant,
            knowledge_base_id=self.kb,
            actor_id=self.actor,
            artifact_id=artifact_id,
            document_version_id=version_id,
            run_id=run_id,
            origin="DOCUMENT_INTERPRETATION",
            model_id="synthetic:no-model-call",
            prompt_hash="f0014-s0008-synthetic",
            trace_id="f0014-s0008",
        )
        engine = create_async_engine(self.url.replace("postgresql://", "postgresql+asyncpg://"))
        try:
            async with AsyncSession(engine, expire_on_commit=False) as async_session:
                content = LocalContentArtifactStore(self.store.objects)  # type: ignore[arg-type]
                service = AssertionWriteService(
                    SqlAlchemyAssertionRepository(async_session, content_store=content),
                    AssertionAdmissionService(SqlAlchemyAdmissionSources(async_session, content)),
                    AuthorizationExecution(
                        SqlAlchemyAuthorityStore(async_session), self.policy, self.policy.release
                    ),
                )
                return await service.admit(
                    self.principal,
                    context,
                    entities=cast(Any, entities),
                    items=records,
                    delivery_key=f"f0014-synthetic-{run_id}",
                )
        finally:
            await engine.dispose()


def _probe(env: Env, artifact_id: UUID) -> Any:
    from brain_jobs.queue import JobLease

    with Session(env.engine) as session:
        artifact = session.get(ContentArtifact, artifact_id)
        from brain_persistence.models import DocumentVersion, SourceDocument

        assert artifact is not None
        version = session.get(DocumentVersion, artifact.document_version_id)
        assert version is not None
        source = session.get(SourceDocument, version.source_document_id)
        assert source is not None
    return JobLease(
        uuid4(),
        env.tenant,
        env.kb,
        artifact_id,
        0,
        0,
        {
            "actor_id": str(env.actor),
            "correlation_id": str(uuid4()),
            "source_sha256": source.source_sha256,
        },
    )


def make_env(database: Engine, tmp_path: Path, *, v2: bool = False) -> Env:
    tenant, kb = uuid4(), uuid4()
    with Session(database) as session, session.begin():
        fixtures.activate_policy(session, POLICY / "model.conf", POLICY / "policy.csv")
        fixtures.seed_scope(session, tenant, kb)
        service = fixtures.seed_principal(
            session, issuer="local", subject=f"submitter-{uuid4()}", kind=PrincipalKind.SERVICE
        )
        fixtures.seed_grant(session, service.id, tenant, kb, "ServicePrincipal")
        operator = fixtures.seed_principal(
            session, issuer="local", subject=f"operator-{uuid4()}", kind=PrincipalKind.USER
        )
        seed_documents_release(session, tenant, kb, service.id)
    store = CheckpointStore(
        LocalFilesystemObjectStore(LocalObjectStoreConfig("filesystem", tmp_path / "objects", True))
    )
    policy = CasbinAuthorizationAdapter(POLICY / "model.conf", POLICY / "policy.csv")
    queue = DocumentJobQueue(database, lease_seconds=60)
    return Env(
        database,
        database.url.render_as_string(hide_password=False).replace(
            "postgresql+psycopg://", "postgresql://"
        ),
        tenant,
        kb,
        service.id,
        operator.id,
        queue,
        store,
        DocumentJobAuthorization(database, POLICY / "model.conf", POLICY / "policy.csv"),
        SourceContentAccess(database, store.verified, policy),
        AuthorizedContentPublisher(queue, store.verified, policy, objects=store.objects),
        policy,
        tmp_path,
        v2,
        service,
    )


@pytest.fixture
def env(database: Engine, tmp_path: Path) -> Env:
    return make_env(database, tmp_path)


__all__ = ["Env", "InProcessSupervisor", "database", "env", "make_env", "pdf", "recorded_model"]
