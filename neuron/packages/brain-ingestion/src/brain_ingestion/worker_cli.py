"""Document worker CLI; credentials are read only from the environment and its 0600 file.

The process has two database logins and one verified service identity (F0018-S0009). It
opens one knowledge base at a time, chosen by the database, and never reads across them.

New submissions pin `extraction.pipeline` from the committed configuration
(`direct-baseline` until F0005's recorded acceptance). Processing acquires the
host inference guard before any queue claim, conversion or model request.
"""

from __future__ import annotations

import argparse
import os
import signal
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from threading import BoundedSemaphore, Event
from typing import Any
from uuid import UUID

import yaml  # type: ignore[import-untyped]
from brain_content.checkpoints import CheckpointStore
from brain_content.config import (
    ConfigError,
    _find_config_file,
    load_content_writer_config,
    load_conversion_config,
    load_extraction_config,
    load_job_queue_config,
    load_local_object_store_config,
)
from brain_content.object_store import LocalFilesystemObjectStore
from brain_documents import store as documents
from brain_documents.authority import AuthorityDenied
from brain_documents.classification import CORRECTED, Declared
from brain_documents.errors import DocumentRefused
from brain_extraction.vllm_graph_client import (
    DEFAULT_LIMITS,
    InferenceLimits,
    VllmGraphClient,
    cached_model_token_counter,
)
from brain_jobs.queue import DocumentJobQueue, QueueFull
from brain_security.casbin_adapter import CasbinAuthorizationAdapter
from brain_worker.content_access import SourceContentAccess
from brain_worker.content_publication import AuthorizedContentPublisher
from brain_worker.document_delivery import (
    DocumentJobAuthorization,
    DocumentResultImporter,
)
from brain_worker.identity import WorkerIdentityError, WorkerSession
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from brain_ingestion.conversion_process import (
    MIB,
    ConversionLimits,
    IsolationUnavailable,
    SupervisedConverter,
)
from brain_ingestion.document_worker import DocumentWorker, WorkerStopped
from brain_ingestion.submission import (
    add_package_member,
    declare_package,
    enqueue_document,
    recompute_package,
)
from brain_ingestion.worker_guard import GuardError, HostInferenceGuard, load_provider

# The host guard directory is fixed by the account UID; configuration cannot move it.
POLL_SECONDS = 1.0
_POLL_STEPS = 5
_FORBIDDEN_CONFIG_KEYS = ("inference_guard", "guard_directory", "inference_guard_directory")


@dataclass
class Composition:
    queue: DocumentJobQueue
    store: CheckpointStore
    authorization: DocumentJobAuthorization
    access: SourceContentAccess
    publication: AuthorizedContentPublisher
    importer: DocumentResultImporter
    load_selection: Callable[[UUID], Mapping[str, Any] | None]


def compose(engine: Engine, policy_dir: Path) -> Composition:
    config = load_local_object_store_config()
    if not config.immutable:
        raise ConfigError("document ingestion requires immutable object storage")
    store = CheckpointStore(LocalFilesystemObjectStore(config))
    authorization = DocumentJobAuthorization(
        engine, policy_dir / "model.conf", policy_dir / "policy.csv"
    )
    queue = DocumentJobQueue(engine, max_depth=load_job_queue_config().max_queue_depth)
    publication = AuthorizedContentPublisher(
        queue,
        store.verified,
        CasbinAuthorizationAdapter(policy_dir / "model.conf", policy_dir / "policy.csv"),
        objects=store.objects,
    )
    access = SourceContentAccess(engine, store.verified, publication.policy)
    importer = DocumentResultImporter(
        engine, store, authorization.for_job, read_artifact=access.read
    )

    def load_selection(selection_id: UUID) -> Mapping[str, Any] | None:
        # F0014 (G0 R15): the lease-time selection check reads the recorded row.
        with Session(engine) as session:
            return documents.selection_binding(session, selection_id)

    return Composition(queue, store, authorization, access, publication, importer, load_selection)


def reject_guard_override() -> None:
    override = os.environ.get("BRAIN_LOCAL_CONFIG_PATH")
    path = Path(override) if override else _find_config_file(Path.cwd())
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if any(key in data for key in _FORBIDDEN_CONFIG_KEYS):
        raise ConfigError("the inference guard directory cannot be configured")


def conversion_limits() -> ConversionLimits:
    """Committed SEC-01/SEC-F5-M1 isolation; each required layer fails closed."""
    config = load_conversion_config()
    return ConversionLimits(
        isolation="cgroup" if config.isolation == "cgroup" else "watchdog",
        network="isolated" if config.network == "isolated" else "host",
        memory_bytes=config.memory_max_mib * MIB,
        max_tasks=config.max_tasks,
        cpu_seconds=config.cpu_seconds,
    )


def processing_worker(
    parts: Composition,
    *,
    provider_url: str,
    api_key: str,
    model: str,
    revision: str,
    guard: HostInferenceGuard,
    transport_url: str | None = None,
    limits: InferenceLimits | None = None,
    supervisor: SupervisedConverter | None = None,
    observe: Callable[[dict[str, object]], None] | None = None,
) -> DocumentWorker:
    """Compose one guarded processing worker; the caller has acquired `guard`.

    `transport_url` exists only for the test-only fault proxy that forwards this
    owner's requests; the guard key is always the recorded provider identity.
    """
    if not guard.held:
        raise GuardError("inference_guard_not_held")
    guard.require_quiescent()
    load_provider(guard)  # allowlist: only the preflight-recorded dedicated provider
    supervisor = supervisor or SupervisedConverter(guard.staging_root, limits=conversion_limits())
    supervisor.reap_orphans()
    counter = cached_model_token_counter(model, revision)
    slots = BoundedSemaphore(1)

    def client_factory(cancelled: Event) -> VllmGraphClient:
        return VllmGraphClient(
            base_url=transport_url or provider_url,
            api_key=api_key,
            model_id=model,
            model_revision=revision,
            token_counter=counter,
            slots=slots,
            cancelled=cancelled,
            dispatch_guard=guard.inflight,
            limits=limits or DEFAULT_LIMITS,
        )

    return DocumentWorker(
        queue=parts.queue,
        store=parts.store,
        authorize_for_job=parts.authorization.for_job,
        client_factory=client_factory,
        publish_content=parts.publication.publish_manifest,
        load_accepted=parts.access.resolve,
        v2_writer_enabled=load_content_writer_config().v2_writer_enabled,
        supervisor=supervisor,
        guard=guard,
        observe=observe,
        load_selection=parts.load_selection,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy-dir", type=Path, required=True)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--import-only", action="store_true")
    parser.add_argument("--enqueue", type=Path, help="Trusted operator submission of one PDF")
    parser.add_argument("--tenant", type=UUID)
    parser.add_argument("--knowledge-base", type=UUID)
    # F0014 (ADR-0085 D3): the declared document classification replaces `--profile`;
    # the released profile is selected from it, never named by the operator.
    parser.add_argument(
        "--document-kind", help="code value, e.g. insurance.document-kind.declarations"
    )
    parser.add_argument(
        "--line-of-business", help="code value, e.g. insurance.line-of-business.general-liability"
    )
    parser.add_argument(
        "--form-identifier", help="scheme:identifier_type:value, e.g. iso:form-number:CG 00 01"
    )
    parser.add_argument("--form-edition")
    parser.add_argument(
        "--attributed-to", type=UUID, help="human operator the declaration is attributed to"
    )
    parser.add_argument("--correct-classification", action="store_true")
    parser.add_argument("--change-reason")
    parser.add_argument("--rationale")
    # F0014-S0006: package declaration and completeness commands.
    parser.add_argument("--declare-package", action="store_true")
    parser.add_argument("--policy-number", help="scheme:identifier_type:value")
    parser.add_argument("--term-start", type=date.fromisoformat)
    parser.add_argument("--term-end", type=date.fromisoformat)
    parser.add_argument("--package-profile", default="gl-policy-package")
    parser.add_argument("--member", type=UUID, action="append", default=[])
    parser.add_argument("--add-member", type=UUID, metavar="PACKAGE_ID")
    parser.add_argument("--recompute-package", type=UUID, metavar="PACKAGE_ID")
    # F0002-S0004: the trusted submitter declares the artifact's restrictions (security
    # labels, not document type); there is no default label, and missing metadata
    # denies every later job step.
    parser.add_argument("--classification", action="append", default=[])
    parser.add_argument("--source-acl", action="append", default=[])
    args = parser.parse_args()
    # Unknown pipeline values fail startup; there is no environment override.
    extraction = load_extraction_config()
    reject_guard_override()
    try:
        with WorkerSession.open() as session:
            return run(parser, args, session, extraction.pipeline)
    except WorkerIdentityError as exc:
        print(exc)  # a fixed code; never a secret
        return 7


def run(
    parser: argparse.ArgumentParser,
    args: argparse.Namespace,
    session: WorkerSession,
    pipeline: str,
) -> int:
    guard: HostInferenceGuard | None = None
    try:
        package_command = args.declare_package or args.add_member or args.recompute_package
        if package_command:
            if not args.tenant or not args.knowledge_base:
                parser.error("package commands require --tenant and --knowledge-base")
            # Every transaction of the command is bound to this one knowledge base.
            engine = session.scoped((args.tenant, args.knowledge_base))
            parts = compose(engine, args.policy_dir)
            actor = session.principal.id
            scope = {
                "tenant_id": args.tenant,
                "knowledge_base_id": args.knowledge_base,
                "actor_id": actor,
            }
            try:
                if args.declare_package:
                    if not args.policy_number or not args.term_start or not args.term_end:
                        parser.error(
                            "--declare-package requires --policy-number, --term-start "
                            "and --term-end"
                        )
                    recorded = declare_package(
                        engine,
                        parts.authorization,
                        **scope,
                        package_profile=args.package_profile,
                        policy_identifier=args.policy_number,
                        term_start=args.term_start,
                        term_end=args.term_end,
                        members=args.member,
                        attributed_to=args.attributed_to,
                    )
                elif args.add_member:
                    if len(args.member) != 1:
                        parser.error("--add-member requires exactly one --member")
                    recorded = add_package_member(
                        engine,
                        parts.authorization,
                        **scope,
                        package_id=args.add_member,
                        member=args.member[0],
                    )
                else:
                    recorded = recompute_package(
                        engine, parts.authorization, **scope, package_id=args.recompute_package
                    )
            except DocumentRefused as exc:
                print(exc.reason.value)
                return 5
            except (AuthorityDenied, PermissionError):
                # Missing authority and cross-scope members look like absence.
                print("not_found")
                return 6
            state = recorded.result.state if recorded.result is not None else "unchanged"
            print(f"{recorded.package_id} {state}")
            return 0
        if args.enqueue:
            if not args.tenant or not args.knowledge_base or args.enqueue.suffix.lower() != ".pdf":
                parser.error("enqueue requires a PDF, --tenant, and --knowledge-base")
            if not args.classification:
                parser.error("enqueue requires at least one --classification")
            if args.correct_classification and (
                args.change_reason != CORRECTED or not args.rationale
            ):
                parser.error(
                    "--correct-classification requires --change-reason corrected and --rationale"
                )
            engine = session.scoped((args.tenant, args.knowledge_base))
            parts = compose(engine, args.policy_dir)
            actor = session.principal.id
            try:
                submission = enqueue_document(
                    engine,
                    parts.queue,
                    parts.store,
                    parts.authorization,
                    parts.access,
                    source_path=args.enqueue,
                    tenant_id=args.tenant,
                    knowledge_base_id=args.knowledge_base,
                    actor_id=actor,
                    declared=Declared(
                        args.document_kind,
                        args.line_of_business,
                        args.form_identifier,
                        args.form_edition,
                    ),
                    attributed_to=args.attributed_to,
                    correction=args.correct_classification,
                    change_reason=args.change_reason,
                    rationale=args.rationale,
                    classifications=args.classification,
                    source_acl_ids=args.source_acl,
                    v2_writer_enabled=load_content_writer_config().v2_writer_enabled,
                    pipeline=pipeline,
                )
            except QueueFull as exc:
                print(exc.code)
                return 4
            except DocumentRefused as exc:
                print(exc.reason.value)
                return 5
            except PermissionError:
                print("not_found")
                return 6
            if submission.outcome == "REJECTED":
                print(submission.reason)
                return 5
            if submission.job_id is not None:
                print(f"{submission.job_id} {submission.job_mode}")
            else:
                print(f"{submission.classification_id} {submission.outcome.lower()}")
            return 0
        stop = Event()
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *_: stop.set())
        supervisor: SupervisedConverter | None = None
        if not args.import_only:
            guard = HostInferenceGuard(os.environ["BRAIN_INFERENCE_BASE_URL"])
            # Before the first claim, conversion, coupled import or inference call.
            guard.acquire()
            guard.require_quiescent()
            load_provider(guard)
            supervisor = SupervisedConverter(guard.staging_root, limits=conversion_limits())
            supervisor.reap_orphans()

        def process(engine: Engine) -> bool:
            assert guard is not None
            return processing_worker(
                compose(engine, args.policy_dir),
                provider_url=os.environ["BRAIN_INFERENCE_BASE_URL"],
                api_key=os.environ["BRAIN_INFERENCE_API_KEY"],
                model=os.environ["BRAIN_INFERENCE_MODEL"],
                revision=os.environ["BRAIN_INFERENCE_MODEL_REVISION"],
                guard=guard,
                supervisor=supervisor,
            ).run_one()

        def deliver(engine: Engine) -> bool:
            return compose(engine, args.policy_dir).importer.run_one()

        steps = [("document_import", deliver)]
        if guard is not None:
            steps.insert(0, ("document_job", process))
        idle = 0
        # One host worker / one document / one model request at a time.
        while not stop.is_set():
            offered = worked = False
            try:
                for consumer, step in steps:
                    # Each step opens the knowledge base served longest ago, so no tenant
                    # with much work holds up another.
                    opened = session.next(consumer)
                    if opened is not None:
                        offered = True
                        worked = step(opened) or worked
            except WorkerIdentityError as exc:
                # Without a current identity nothing is claimed. A running lease expires.
                if args.once:
                    raise
                print(exc, file=sys.stderr)
                offered = worked = False
            if args.once:
                break
            if worked:
                idle = 0
                continue
            # Another worker may take offered work first: wait a growing moment, and the
            # whole poll interval when there was none.
            idle = min(idle + 1, _POLL_STEPS)
            stop.wait(POLL_SECONDS * (idle / _POLL_STEPS if offered else 1))
        return 0
    except (GuardError, IsolationUnavailable) as exc:
        print(exc.code)
        return 2
    except WorkerStopped as exc:
        print(exc.code)
        return 3
    finally:
        if guard is not None:
            guard.release()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        # SDK/DB exceptions may contain credentials or source text.
        raise SystemExit(f"document_worker_failed:{type(exc).__name__}") from None
