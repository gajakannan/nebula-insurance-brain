"""F0002-S0004 trusted submission: `worker_cli --enqueue` declares the artifact's
restrictions (no default label) and provisions its security metadata before the
shared evaluator authorizes ingest/interpret. Real PostgreSQL and the real
worker logins."""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from brain_content.config import LocalObjectStoreConfig
from brain_domain.principal import Principal, PrincipalKind, PrincipalStatus
from brain_ingestion import worker_cli
from brain_jobs.queue import jobs
from brain_persistence.models import AuditEventRow, ResourceAccessRow
from brain_testing import fixtures, runtime_roles
from brain_testing.documents import DECLARATIONS, GL, seed_documents_release
from brain_worker.identity import WorkerIdentity
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[3]
POLICY = ROOT / "planning-mds/security/policies"


@pytest.fixture
def database() -> Iterator[tuple[Engine, str]]:
    url = os.environ.get("BRAIN_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("set BRAIN_TEST_POSTGRES_URL for the PostgreSQL enqueue proof")
    with runtime_roles.migrated_database(url, ROOT / "engine/migrations/alembic.ini") as plain:
        engine = create_engine(plain.replace("postgresql://", "postgresql+psycopg://"))
        yield engine, plain
        engine.dispose()


def _seed(engine: Engine) -> tuple[UUID, UUID, UUID]:
    tenant, kb = uuid4(), uuid4()
    with Session(engine) as session, session.begin():
        fixtures.activate_policy(session, POLICY / "model.conf", POLICY / "policy.csv")
        service = fixtures.seed_principal(
            session, issuer="local", subject="ingest-submitter", kind=PrincipalKind.SERVICE
        )
        fixtures.seed_grant(session, service.id, tenant, kb, "ServicePrincipal")
        # F0014: submissions select a profile of the KB's active release.
        seed_documents_release(session, tenant, kb, service.id)
    url = engine.url.render_as_string(hide_password=False)
    runtime_roles.bind(url, "brain_worker_issuer", service.id)
    return tenant, kb, service.id


# F0014 (ADR-0085 D3): the declared classification replaces `--profile`.
DECLARED = ["--document-kind", DECLARATIONS, "--line-of-business", GL]


def _run(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, url: str, actor: UUID, argv: list[str]
) -> int:
    monkeypatch.setenv("BRAIN_ENABLE_GRAPH_CANDIDATE", "1")
    # The real logins; only the token exchange is synthetic.
    for name, role in (
        ("BRAIN_WORKER", "brain_worker"),
        ("BRAIN_WORKER_ISSUER", "brain_worker_issuer"),
    ):
        monkeypatch.setenv(f"{name}_DATABASE_URL", runtime_roles.login(url, role))
    identity = runtime_roles.SyntheticIdentity(
        Principal(actor, PrincipalKind.SERVICE, "local", "ingest-submitter", PrincipalStatus.ACTIVE)
    )
    monkeypatch.setattr(WorkerIdentity, "from_environment", lambda _environment: identity)
    monkeypatch.setattr(
        worker_cli,
        "load_local_object_store_config",
        lambda: LocalObjectStoreConfig("filesystem", tmp_path / "objects", True),
    )
    monkeypatch.setattr(sys, "argv", ["worker_cli", "--policy-dir", str(POLICY), *argv])
    return worker_cli.main()


def test_enqueue_provisions_declared_restrictions_then_authorizes(
    database: tuple[Engine, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine, url = database
    tenant, kb, actor = _seed(engine)
    pdf = tmp_path / "policy.pdf"
    pdf.write_bytes(b"%PDF-1.4 synthetic")
    args = ["--enqueue", str(pdf), "--tenant", str(tenant), "--knowledge-base", str(kb), *DECLARED]

    with pytest.raises(SystemExit):  # no default label: a classification is mandatory
        _run(monkeypatch, tmp_path, url, actor, args)
    with Session(engine) as session:
        assert session.scalars(select(ResourceAccessRow)).all() == []

    assert (
        _run(
            monkeypatch,
            tmp_path,
            url,
            actor,
            [*args, "--classification", "internal", "--source-acl", "acl-broker"],
        )
        == 0
    )
    with Session(engine) as session:
        access = session.scalars(select(ResourceAccessRow)).one()
        assert (access.tenant_id, access.knowledge_base_id) == (tenant, kb)
        assert access.classifications == ["internal"] and access.source_acl_ids == ["acl-broker"]
        decisions = session.scalars(
            select(AuditEventRow).where(AuditEventRow.event_type == "authorization_decision")
        ).all()
        assert sorted(d.action for d in decisions) == ["ingest", "interpret"]
        assert all(d.decision and d.actor_principal_id == actor for d in decisions)
        assert session.scalar(select(jobs.c.state)) == "queued"


def test_enqueue_beyond_queue_depth_is_rejected_explicitly(
    database: tuple[Engine, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import yaml  # type: ignore[import-untyped]

    engine, url = database
    tenant, kb, actor = _seed(engine)
    config = tmp_path / "local.yaml"
    config.write_text(
        yaml.safe_dump(
            {
                "content": {"v2_writer_enabled": False},
                "extraction": {"pipeline": "direct-baseline"},
                "jobs": {"max_queue_depth": 1},
                "object_store": {"provider": "filesystem", "root": str(tmp_path / "objects")},
            }
        )
    )
    monkeypatch.setenv("BRAIN_LOCAL_CONFIG_PATH", str(config))
    outcomes = []
    for name in ("first.pdf", "second.pdf"):
        pdf = tmp_path / name
        pdf.write_bytes(b"%PDF-1.4 synthetic " + name.encode())
        args = [
            "--enqueue",
            str(pdf),
            "--tenant",
            str(tenant),
            "--knowledge-base",
            str(kb),
            "--classification",
            "internal",
            *DECLARED,
        ]
        outcomes.append(_run(monkeypatch, tmp_path, url, actor, args))
    assert outcomes == [0, 4]
    assert capsys.readouterr().out.strip().splitlines()[-1] == "queue_depth_exceeded"
    with Session(engine) as session:
        assert len(session.execute(select(jobs.c.id)).all()) == 1
    # The rejected source was never stored as accepted work.
    assert len(list((tmp_path / "objects" / "sources").rglob("*.pdf"))) == 1
