"""F0018-S0009: the document worker under its real logins.

Every engine here is `brain_worker` with a scope from `brain_worker_issuer`. The
administrator only seeds and inspects.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from time import sleep
from typing import Any
from uuid import UUID, uuid4

import pytest
from brain_content.config import LocalObjectStoreConfig
from brain_documents.classification import Declared
from brain_domain.principal import Principal, PrincipalKind, PrincipalStatus
from brain_ingestion import integrity_sweep, worker_cli
from brain_jobs.queue import DocumentJobQueue, LeaseLost, QueueFull
from brain_persistence.models import MembershipRow
from brain_persistence.runtime_scope import ScopeRefused, WorkerRuntime
from brain_testing import fixtures, runtime_roles
from brain_worker.identity import WorkerIdentity, WorkerIdentityError, WorkerSession
from sqlalchemy import func, text, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from f0014_support import (  # type: ignore[import-not-found]  # noqa: E402,F401 - pytest fixtures
    Env,
    database,
    make_env,
    pdf,
)

POLICIES = Path(__file__).resolve().parents[3] / "planning-mds/security/policies"


@pytest.fixture
def env(database: Engine, tmp_path) -> Env:  # type: ignore[no-untyped-def]  # noqa: F811
    return make_env(database, tmp_path)


@pytest.fixture
def pools(env: Env) -> Iterator[WorkerRuntime]:
    runtime = runtime_roles.worker(env.url)
    yield runtime
    runtime.dispose()


def another_kb(env: Env) -> tuple[UUID, UUID]:
    """A knowledge base of another tenant where the same worker is a member."""
    scope = (uuid4(), uuid4())
    with Session(env.engine) as session, session.begin():
        fixtures.seed_scope(session, *scope)
        fixtures.seed_grant(session, env.actor, *scope, "ServicePrincipal")
    return scope


def put(env: Env, pools: WorkerRuntime, scope: tuple[UUID, UUID], **changes) -> UUID:  # type: ignore[no-untyped-def]
    queue = DocumentJobQueue(pools.scoped(env.actor, scope), max_depth=changes.pop("depth", None))
    arguments: dict[str, Any] = {
        "tenant_id": scope[0],
        "knowledge_base_id": scope[1],
        "artifact_id": uuid4(),
        "request_key": str(uuid4()),
        "payload": {"actor_id": str(env.actor)},
    } | changes
    return queue.enqueue(**arguments)


def state(env: Env, job: UUID) -> tuple[str, str | None]:
    (found,) = env.rows("SELECT state FROM document_job WHERE id = %s", job)
    reasons = env.rows(
        "SELECT reason FROM document_job_event WHERE job_id = %s ORDER BY occurred_at DESC LIMIT 1",
        job,
    )
    return found[0], reasons[0][0]


def revoke(env: Env, scope: tuple[UUID, UUID] | None = None) -> None:
    with Session(env.engine) as session, session.begin():
        session.execute(
            update(MembershipRow)
            .where(
                MembershipRow.principal_id == env.actor,
                MembershipRow.knowledge_base_id == (scope[1] if scope else env.kb),
            )
            .values(revoked_at=func.now())
        )


def test_dispatch_names_every_scope_in_turn_and_no_job_is_visible_outside_it(env, pools):  # type: ignore[no-untyped-def]
    here, there = (env.tenant, env.kb), another_kb(env)
    assert pools.dispatch(env.actor, "document_job") is None
    jobs = {scope: [put(env, pools, scope) for _ in range(3)] for scope in (here, there)}
    seen = []
    for _ in range(6):
        scope = pools.dispatch(env.actor, "document_job")
        assert scope is not None
        lease = DocumentJobQueue(pools.scoped(env.actor, scope)).claim()
        assert lease is not None and lease.job_id in jobs[scope]
        seen.append(scope)
    # A busy knowledge base does not hold back the other one.
    assert set(seen[:2]) == set(seen[2:4]) == set(seen[4:]) == {here, there}
    assert pools.dispatch(env.actor, "document_job") is None


def test_parallel_first_dispatches_share_waiting_work(env, pools):  # type: ignore[no-untyped-def]
    """Security condition 20: several workers start while jobs already wait."""
    scopes = [(env.tenant, env.kb), another_kb(env)]
    jobs = {put(env, pools, scope) for scope in scopes for _ in range(3)}
    start = Barrier(6)

    def work(_: int) -> UUID | None:
        start.wait()
        for _ in range(100):  # nothing is offered while other workers hold every row
            scope = pools.dispatch(env.actor, "document_job")
            assert scope is None or scope in scopes
            lease = DocumentJobQueue(pools.scoped(env.actor, scope)).claim() if scope else None
            if lease:
                return lease.job_id
            sleep(0.05)
        return None

    with ThreadPoolExecutor(6) as workers:
        claimed = list(workers.map(work, range(6)))
    assert None not in claimed and sorted(map(str, claimed)) == sorted(map(str, jobs))


def test_a_leased_artifact_gives_no_work_and_no_spin(env, pools):  # type: ignore[no-untyped-def]
    scope, artifact = (env.tenant, env.kb), uuid4()
    for _ in range(2):
        put(env, pools, scope, artifact_id=artifact)
    queue = DocumentJobQueue(pools.scoped(env.actor, scope))
    assert queue.claim() is not None
    # The second job waits for the artifact, so the dispatcher does not offer the scope.
    assert pools.dispatch(env.actor, "document_job") is None


def test_dispatch_skips_a_scope_the_worker_may_no_longer_enter(env, pools):  # type: ignore[no-untyped-def]
    here, there = (env.tenant, env.kb), another_kb(env)
    for scope in (here, there):
        put(env, pools, scope)
    revoke(env, there)
    assert {pools.dispatch(env.actor, "document_job") for _ in range(3)} == {here}


def test_the_queue_bound_counts_every_knowledge_base(env, pools):  # type: ignore[no-untyped-def]
    there = another_kb(env)
    put(env, pools, there)
    mine = pools.scoped(env.actor, (env.tenant, env.kb))
    assert DocumentJobQueue(mine).depth() == 1
    with mine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM document_job")) == 0
    with pytest.raises(QueueFull):
        put(env, pools, (env.tenant, env.kb), depth=1)


@pytest.mark.parametrize("ending", ["retry", "fail"])
def test_a_job_that_loses_access_is_closed_without_a_scope(env, pools, ending):  # type: ignore[no-untyped-def]
    scope = (env.tenant, env.kb)
    job = put(env, pools, scope)
    queue = DocumentJobQueue(pools.scoped(env.actor, scope))
    lease = queue.claim()
    assert lease is not None and lease.job_id == job
    revoke(env)
    with pytest.raises(ScopeRefused):
        queue.heartbeat(lease)
    getattr(queue, ending)(lease, reason="authorization_denied")
    assert state(env, job) == ("failed", "authorization_denied")
    # The lease was given up with the job, so a second close has nothing to do.
    assert env.rows("SELECT leased_until FROM document_artifact_lease WHERE job_id = %s", job) == [
        (0.0,)
    ]
    with pytest.raises(LeaseLost):
        queue.fail(lease, reason="authorization_denied")


def test_the_worker_loop_ends_a_job_whose_access_was_revoked(env, tmp_path):  # type: ignore[no-untyped-def]
    submission = env.submit(
        pdf(tmp_path, "policy", "Each Occurrence $1,000,000"),
        Declared(
            document_kind="insurance.document-kind.declarations",
            line_of_business="insurance.line-of-business.general-liability",
            form_identifier=None,
            form_edition=None,
        ),
    )
    worker = env.worker()
    convert = env.supervisor.convert

    def convert_then_revoke(*args: Any, **kwargs: Any) -> Any:
        parsed = convert(*args, **kwargs)
        revoke(env)
        return parsed

    env.supervisor.convert = convert_then_revoke
    worker.run_one()
    assert worker.last_reason == "authorization_denied"
    assert state(env, submission.job_id) == ("failed", "authorization_denied")
    assert env.rows("SELECT count(*) FROM content_artifact") == [(0,)]
    assert env.model_calls == []


def test_no_transaction_starts_without_a_current_token(env, pools):  # type: ignore[no-untyped-def]
    calls = []

    def prove() -> None:
        calls.append(1)
        if len(calls) > 1:
            raise WorkerIdentityError("service_token_refused")

    engine = pools.scoped(env.actor, (env.tenant, env.kb), prove)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM knowledge_base")) == 1
    with pytest.raises(WorkerIdentityError), engine.connect() as connection:
        connection.scalar(text("SELECT 1"))


def session_environment(env: Env) -> dict[str, str]:
    return {
        "BRAIN_WORKER_DATABASE_URL": runtime_roles.login(env.url, "brain_worker"),
        "BRAIN_WORKER_ISSUER_DATABASE_URL": runtime_roles.login(env.url, "brain_worker_issuer"),
    }


def test_a_worker_session_needs_its_whole_configuration(env):  # type: ignore[no-untyped-def]
    environment = session_environment(env)
    for missing in environment:
        with (
            pytest.raises(WorkerIdentityError, match=f"{missing} is required"),
            WorkerSession.open({k: v for k, v in environment.items() if k != missing}),
        ):
            pass
    # The principal ID alone proves nothing: the token configuration is required too.
    with (
        pytest.raises(WorkerIdentityError, match="BRAIN_IDENTITY_PROFILE_PATH"),
        WorkerSession.open({**environment, "BRAIN_WORKER_PRINCIPAL_ID": str(env.actor)}),
    ):
        pass


class Tokens:
    def __init__(self, issuer: str, subject: str) -> None:
        self.issuer, self.subject = issuer, subject

    def current(self) -> Tokens:
        return self


def test_only_the_configured_active_service_becomes_the_worker(env, pools):  # type: ignore[no-untyped-def]
    with Session(env.engine) as session, session.begin():
        person = fixtures.seed_principal(
            session, issuer="local", subject="person", kind=PrincipalKind.USER
        )
        other = fixtures.seed_principal(
            session, issuer="local", subject="other", kind=PrincipalKind.SERVICE
        )
        subject = session.scalar(
            text("SELECT subject FROM principal WHERE id = :id"), {"id": env.actor}
        )
    tokens = Tokens("local", subject)

    def resolved(source: Tokens, expected: UUID):  # type: ignore[no-untyped-def]
        identity = WorkerIdentity(source, expected)  # type: ignore[arg-type]
        return WorkerSession(pools, identity).principal

    assert resolved(tokens, env.actor).id == env.actor
    for source, expected in (
        (tokens, other.id),
        (Tokens("local", "other"), other.id),  # registered, but not bound to this login
        (Tokens("local", "person"), person.id),
        (Tokens("local", "unknown"), env.actor),
    ):
        with pytest.raises(WorkerIdentityError, match="not the configured service"):
            resolved(source, expected)
    with Session(env.engine) as session, session.begin():
        session.execute(
            text("UPDATE principal SET status = 'disabled' WHERE id = :id"), {"id": env.actor}
        )
    with pytest.raises(WorkerIdentityError, match="not the configured service"):
        resolved(tokens, env.actor)


def test_the_command_line_answers_a_refused_identity_with_its_own_exit_code(  # type: ignore[no-untyped-def]
    env, monkeypatch, capsys
):
    for name in (
        "BRAIN_WORKER_DATABASE_URL",
        "BRAIN_WORKER_ISSUER_DATABASE_URL",
        "BRAIN_DATABASE_URL",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("sys.argv", ["worker", "--policy-dir", "unused", "--once"])
    monkeypatch.setattr(worker_cli, "reject_guard_override", lambda: None)
    assert worker_cli.main() == 7
    assert capsys.readouterr().out.strip() == "BRAIN_WORKER_DATABASE_URL is required"


# --- the command lines, with the real logins -------------------------------------------------


def command_line(env, tmp_path, monkeypatch, *arguments: str) -> None:  # type: ignore[no-untyped-def]
    """Only the token exchange and the storage location are synthetic."""
    for name, value in session_environment(env).items():
        monkeypatch.setenv(name, value)
    with Session(env.engine) as session:
        row = session.execute(
            text("SELECT issuer, subject FROM principal WHERE id = :id"), {"id": env.actor}
        ).one()
    principal = Principal(
        env.actor, PrincipalKind.SERVICE, row.issuer, row.subject, PrincipalStatus.ACTIVE
    )
    identity = runtime_roles.SyntheticIdentity(principal)
    monkeypatch.setattr(WorkerIdentity, "from_environment", lambda _environment: identity)
    config = LocalObjectStoreConfig("filesystem", tmp_path / "objects", True)
    for module in (worker_cli, integrity_sweep):
        monkeypatch.setattr(module, "load_local_object_store_config", lambda: config)
    monkeypatch.setattr("sys.argv", ["command", "--policy-dir", str(POLICIES), *arguments])


def test_the_import_worker_runs_one_pass_as_its_own_login(env, pools, tmp_path, monkeypatch):  # type: ignore[no-untyped-def]
    command_line(env, tmp_path, monkeypatch, "--import-only", "--once")
    monkeypatch.setattr(worker_cli, "reject_guard_override", lambda: None)
    job = put(env, pools, (env.tenant, env.kb))
    assert worker_cli.main() == 0
    assert state(env, job)[0] == "queued"  # an import-only worker leaves conversion alone

    # Without a current identity the pass claims nothing, and `--once` reports it.
    def refused(_self: Any, _consumer: str) -> None:
        raise WorkerIdentityError("issuer_unavailable")

    monkeypatch.setattr(WorkerSession, "next", refused)
    assert worker_cli.main() == 7
    assert state(env, job)[0] == "queued"


def test_the_integrity_sweep_opens_one_knowledge_base(env, tmp_path, monkeypatch, capsys):  # type: ignore[no-untyped-def]
    here = ("--tenant", str(env.tenant), "--knowledge-base", str(env.kb))
    command_line(env, tmp_path, monkeypatch, "--action", "sweep", *here)
    assert integrity_sweep.main() == 0
    assert json.loads(capsys.readouterr().out) == {"action": "sweep", "counts": {}}
    # A knowledge base where the worker is no member cannot be opened at all.
    elsewhere = ("--tenant", str(uuid4()), "--knowledge-base", str(uuid4()))
    command_line(env, tmp_path, monkeypatch, "--action", "sweep", *elsewhere)
    with pytest.raises(PermissionError):
        integrity_sweep.main()
    # Global reconciliation never falls back to a runtime login.
    monkeypatch.delenv("BRAIN_MIGRATION_DATABASE_URL", raising=False)
    command_line(
        env,
        tmp_path,
        monkeypatch,
        "--action",
        "reconcile",
        "--all-scopes",
        "--writers-quiesced",
        *here,
    )
    assert integrity_sweep.main() == 7
    assert capsys.readouterr().out.strip() == "BRAIN_MIGRATION_DATABASE_URL is required"
