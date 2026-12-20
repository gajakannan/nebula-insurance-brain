"""Trusted enqueue: reuse accepted or pending physical identity before conversion.

F0014 (ADR-0085 D3/D4): `enqueue_document` takes a declared classification, not
an extraction profile. In one transaction it records the classification (or a
correction, which recomputes the packages that contain the version), selects
exactly one profile of the active release and enqueues the job the selection
names. A rejection records the selection and enqueues nothing. `INTERPRET` jobs
are authorized for `ingest` and `interpret`; `CONTENT_ONLY` jobs for `ingest`
only, and their payload carries no extraction pair or pipeline (D7).

`enqueue_extraction` keeps the pre-F0014 explicit-profile path for parse-once
regression harnesses and benchmarks only; no command line reaches it.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal, cast
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from brain_content.checkpoints import CheckpointStore
from brain_content.identities import ParserMigrationRequired, fallback_key, new_source_identity
from brain_content.object_store import ObjectAlreadyExistsError
from brain_content.validation import ArtifactKey
from brain_documents import audit, classification, packages, selection
from brain_documents import store as documents
from brain_documents.authority import require_all
from brain_documents.errors import DocumentReason, DocumentRefused
from brain_domain.authx import AuthorizationDecision, ResourceKey, ResourceType
from brain_extraction.graph_interpretation import PIPELINES, Pipeline
from brain_extraction.profiles import load_profile
from brain_jobs.queue import DocumentJobQueue, JobLease, QueueFull, jobs
from brain_persistence.content_repository import ContentArtifactRepository
from brain_persistence.models import ResourceAccessRow
from brain_persistence.tenancy import provision_resource_access
from brain_worker.content_access import SourceContentAccess
from brain_worker.content_submissions import source_submission
from brain_worker.document_delivery import DocumentJobAuthorization
from sqlalchemy import select as sql_select
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session

from brain_ingestion.conversion_recipe import physical_recipe
from brain_ingestion.document_worker import DocumentTask


@dataclass(frozen=True, slots=True)
class _Identity:
    document_id: UUID
    version_id: UUID
    recipe: str
    contract: Literal[1, 2]
    key: ArtifactKey
    existing: bool
    accepted: bool


def _identity(
    engine: Engine,
    access: SourceContentAccess,
    *,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    source_sha: str,
    v2_writer_enabled: bool,
) -> _Identity:
    """The accepted, pending or newly minted physical identity of the source bytes."""
    with Session(engine) as session:
        repository = ContentArtifactRepository(session)
        source = repository.find_source(tenant_id, knowledge_base_id, source_sha)
        pending = (
            session.execute(
                sql_select(jobs)
                .where(
                    jobs.c.tenant_id == str(tenant_id),
                    jobs.c.knowledge_base_id == str(knowledge_base_id),
                    jobs.c.payload["source_sha256"].as_string() == source_sha,
                )
                .order_by(jobs.c.available_at, jobs.c.id)
            )
            .mappings()
            .all()
        )
    if source is not None and source[1]:
        if len(source[1]) != 1:
            raise ParserMigrationRequired("source has ambiguous accepted artifacts")
        key = source[1][0]
        probe = JobLease(
            uuid4(),
            tenant_id,
            knowledge_base_id,
            key.artifact_id,
            0,
            0,
            {
                "actor_id": str(actor_id),
                "correlation_id": str(uuid4()),
                "source_sha256": source_sha,
            },
        )
        retained = access.read(probe, key.artifact_id)
        recipe = getattr(
            retained.manifest, "recipe_sha256", retained.manifest.execution.configuration_hash
        )
        return _Identity(
            retained.manifest.document_id,
            retained.manifest.version_id,
            recipe,
            key.contract_version,
            key,
            True,
            True,
        )
    if pending:
        tasks = [DocumentTask.model_validate(row["payload"]) for row in pending]
        identities = {
            (
                task.document_id,
                task.version_id,
                task.recipe_sha256,
                task.content_contract_version,
                UUID(row["artifact_id"]),
            )
            for task, row in zip(tasks, pending, strict=True)
        }
        if len(identities) != 1:
            raise ParserMigrationRequired("pending source has conflicting physical identities")
        document_id, version_id, recipe, contract, artifact_id = identities.pop()
        key = ArtifactKey(artifact_id, tenant_id, knowledge_base_id, contract)
        return _Identity(document_id, version_id, recipe, contract, key, True, False)
    document_id = (
        source[0]
        if source
        else uuid5(NAMESPACE_URL, f"nebula:{tenant_id}:{knowledge_base_id}:{source_sha}")
    )
    new_contract: Literal[1, 2] = 2 if v2_writer_enabled else 1
    recipe = physical_recipe(new_contract)
    identity = new_source_identity(
        tenant_id=tenant_id,
        knowledge_base_id=knowledge_base_id,
        document_id=document_id,
        source_sha256=source_sha,
        recipe_sha256=recipe,
        contract_version=new_contract,
    )
    return _Identity(
        document_id, identity.version_id, recipe, new_contract, identity.key, False, False
    )


def _resources(identity: _Identity, tenant_id: UUID, knowledge_base_id: UUID) -> list[ArtifactKey]:
    resources = [identity.key]
    # Accepted v2 content needs no fallback provisioning or conversion. An
    # unaccepted v2 submission reserves both deterministic resource scopes.
    if identity.contract == 2 and not identity.accepted:
        resources.append(fallback_key(identity.version_id, tenant_id, knowledge_base_id))
    return resources


def _provision(
    engine: Engine,
    resources: Sequence[ArtifactKey],
    identity: _Identity,
    *,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    classifications: list[str],
    source_acl_ids: list[str],
) -> None:
    with Session(engine) as session, session.begin():
        for resource in resources:
            prior = session.get(ResourceAccessRow, ("content_artifact", resource.artifact_id))
            if identity.existing:
                if prior is None or (prior.tenant_id, prior.knowledge_base_id) != (
                    tenant_id,
                    knowledge_base_id,
                ):
                    raise PermissionError("retained source security metadata is unavailable")
                if set(prior.classifications) != set(classifications) or set(
                    prior.source_acl_ids
                ) != set(source_acl_ids):
                    raise PermissionError("retained source restrictions require governed change")
            else:
                provision_resource_access(
                    session,
                    ResourceKey(ResourceType.CONTENT_ARTIFACT, resource.artifact_id),
                    tenant_id=tenant_id,
                    knowledge_base_id=knowledge_base_id,
                    classifications=classifications,
                    source_acl_ids=source_acl_ids,
                    actor_id=actor_id,
                    at=datetime.now(UTC),
                    allow_before_record=True,
                )


def _store_source(
    store: CheckpointStore,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    source_sha: str,
    source_bytes: bytes,
) -> None:
    source_key = f"sources/{tenant_id}/{knowledge_base_id}/{source_sha}.pdf"
    try:
        store.objects.create_exclusive(source_key, source_bytes)
    except ObjectAlreadyExistsError:
        if store.objects.read(source_key) != source_bytes:
            raise ValueError("retained source conflict") from None


def _lease(
    identity: _Identity, tenant_id: UUID, knowledge_base_id: UUID, payload: dict[str, Any]
) -> JobLease:
    return JobLease(uuid4(), tenant_id, knowledge_base_id, identity.key.artifact_id, 0, 0, payload)


def _existing_job(
    conn: Connection, tenant_id: UUID, knowledge_base_id: UUID, request_key: str
) -> UUID | None:
    found = conn.execute(
        sql_select(jobs.c.id).where(
            jobs.c.tenant_id == str(tenant_id),
            jobs.c.knowledge_base_id == str(knowledge_base_id),
            jobs.c.request_key == request_key,
        )
    ).scalar_one_or_none()
    return UUID(found) if found else None


# --- pre-F0014 explicit-profile path (regression harnesses only) ----------------------


def enqueue_extraction(
    engine: Engine,
    queue: DocumentJobQueue,
    store: CheckpointStore,
    authorization: DocumentJobAuthorization,
    access: SourceContentAccess,
    *,
    source_path: Path,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    profile_id: str,
    classifications: list[str],
    source_acl_ids: list[str],
    v2_writer_enabled: bool,
    pipeline: str,
) -> UUID:
    """Pre-F0014 job with an explicit extraction profile and no selection.

    Kept for the parse-once regression harness and the F0005 benchmark, which
    interpret one artifact under two templates. Operators reach only
    `enqueue_document`; the worker treats these payloads as legacy jobs.
    """
    if pipeline not in PIPELINES:
        raise ValueError("unknown extraction pipeline")
    source_bytes = source_path.read_bytes()
    source_sha = hashlib.sha256(source_bytes).hexdigest()
    profile = load_profile(profile_id)
    with source_submission(engine, tenant_id, knowledge_base_id, source_sha):
        identity = _identity(
            engine,
            access,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            actor_id=actor_id,
            source_sha=source_sha,
            v2_writer_enabled=v2_writer_enabled,
        )
        key = identity.key
        task = DocumentTask(
            document_id=identity.document_id,
            version_id=identity.version_id,
            source_sha256=source_sha,
            recipe_sha256=identity.recipe,
            content_contract_version=identity.contract,
            profile_id=profile.profile_id,
            profile_version=profile.profile_version,
            schema_sha256=profile.schema_sha256,
            actor_id=actor_id,
            correlation_id=uuid4(),
            pipeline=pipeline,
        )
        # The selected pipeline is part of identity: a different engine over the same
        # immutable artifact is a different job/run, not a conflicting payload.
        request_key = hashlib.sha256(
            f"{key.artifact_id}:{actor_id}:{profile.profile_id}:{profile.profile_version}:{profile.schema_sha256}:{pipeline}".encode()
        ).hexdigest()
        task.correlation_id = uuid5(key.artifact_id, request_key)
        # Refuse new work beyond the queue bound before provisioning security
        # metadata or storing source bytes. The queue's locked check stays
        # authoritative for concurrent submitters; duplicates remain idempotent.
        if queue.max_depth is not None and queue.depth() >= queue.max_depth:
            with engine.connect() as conn:
                if _existing_job(conn, tenant_id, knowledge_base_id, request_key) is None:
                    raise QueueFull()
        payload = task.model_dump(mode="json", exclude_defaults=True)
        lease = _lease(identity, tenant_id, knowledge_base_id, payload)
        resources = _resources(identity, tenant_id, knowledge_base_id)
        _provision(
            engine,
            resources,
            identity,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            actor_id=actor_id,
            classifications=classifications,
            source_acl_ids=source_acl_ids,
        )
        for resource in resources:
            authorize = authorization.for_job(lease)
            authorize(tenant_id, knowledge_base_id, resource.artifact_id, "ingest")
            authorize(tenant_id, knowledge_base_id, resource.artifact_id, "interpret")
        _store_source(store, tenant_id, knowledge_base_id, source_sha, source_bytes)
        # Preserve the byte shape of an existing legacy task when its normalized
        # command is identical; the generic queue keeps strict payload comparison.
        with Session(engine) as session:
            prior = session.execute(
                sql_select(jobs.c.payload).where(
                    jobs.c.tenant_id == str(tenant_id),
                    jobs.c.knowledge_base_id == str(knowledge_base_id),
                    jobs.c.request_key == request_key,
                )
            ).scalar_one_or_none()
        if prior is not None and DocumentTask.model_validate(prior) == task:
            payload = prior
        return queue.enqueue(
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            artifact_id=key.artifact_id,
            request_key=request_key,
            payload=payload,
        )


# --- F0014 classification-driven submission ---------------------------------------------


@dataclass(frozen=True, slots=True)
class Submission:
    """What one trusted submission recorded. `outcome` is ENQUEUED, REJECTED,
    CORRECTED or UNCHANGED; a REJECTED submission names its reason."""

    outcome: str
    artifact_id: UUID
    classification_id: UUID | None = None
    selection_id: UUID | None = None
    job_id: UUID | None = None
    job_mode: str | None = None
    reason: str | None = None
    recomputed_packages: tuple[UUID, ...] = ()


def _decision(
    authorization: DocumentJobAuthorization,
    *,
    actor_id: UUID,
    knowledge_base_id: UUID,
    artifact_id: UUID,
    action: str,
    trace_id: str,
) -> AuthorizationDecision:
    decision = authorization.decide(
        executor_id=actor_id,
        delegation_id=None,
        knowledge_base_id=knowledge_base_id,
        artifact_id=artifact_id,
        action=action,
        trace_id=trace_id,
    )
    if not decision.allowed:
        # Generic refusal: never reveals whether the document exists elsewhere.
        raise PermissionError("document job authorization denied")
    return decision


def enqueue_document(
    engine: Engine,
    queue: DocumentJobQueue,
    store: CheckpointStore,
    authorization: DocumentJobAuthorization,
    access: SourceContentAccess,
    *,
    source_path: Path,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    declared: classification.Declared,
    classifications: list[str],
    source_acl_ids: list[str],
    v2_writer_enabled: bool,
    pipeline: str,
    attributed_to: UUID | None = None,
    correction: bool = False,
    change_reason: str | None = None,
    rationale: str | None = None,
) -> Submission:
    """S0004/S0005: declare (or correct) and select in the submission transaction."""
    if pipeline not in PIPELINES:
        raise ValueError("unknown extraction pipeline")
    form = classification.validate_declared(declared)
    source_bytes = source_path.read_bytes()
    source_sha = hashlib.sha256(source_bytes).hexdigest()
    scope = (tenant_id, knowledge_base_id)
    with source_submission(engine, tenant_id, knowledge_base_id, source_sha):
        identity = _identity(
            engine,
            access,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            actor_id=actor_id,
            source_sha=source_sha,
            v2_writer_enabled=v2_writer_enabled,
        )
        if correction and not identity.existing:
            raise DocumentRefused(
                DocumentReason.CLASSIFICATION_NOT_FOUND, "no submitted document to correct"
            )
        key = identity.key
        trace_id = str(uuid5(key.artifact_id, f"submission:{uuid4()}"))
        resources = _resources(identity, tenant_id, knowledge_base_id)
        _provision(
            engine,
            resources,
            identity,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            actor_id=actor_id,
            classifications=classifications,
            source_acl_ids=source_acl_ids,
        )
        decisions = [
            _decision(
                authorization,
                actor_id=actor_id,
                knowledge_base_id=knowledge_base_id,
                artifact_id=r.artifact_id,
                action="ingest",
                trace_id=trace_id,
            )
            for r in resources
        ]
        ingest = decisions[0]
        with Session(engine) as session:
            release = documents.active_release(session, scope)
            profiles = (
                documents.release_profiles(session, scope, release.release_id) if release else []
            )
            codes = documents.release_codes(session, scope, release.release_id) if release else {}
        if release is None:
            with Session(engine) as session, session.begin():
                audit.record(
                    session,
                    ingest,
                    event_type="document_profile_selection",
                    resource_type="content_artifact",
                    resource_id=key.artifact_id,
                    outcome=DocumentReason.NO_ACTIVE_RELEASE.value,
                    payload={
                        "outcome": "REJECTED",
                        "reason": DocumentReason.NO_ACTIVE_RELEASE.value,
                    },
                    at=datetime.now(UTC),
                )
            return Submission(
                "REJECTED", key.artifact_id, reason=DocumentReason.NO_ACTIVE_RELEASE.value
            )
        classification.check_codes(declared, codes, profiles)
        choice = None if correction else selection.choose(release, profiles, declared.keys())
        plan = (
            _plan_job(choice, identity, source_sha=source_sha, actor_id=actor_id, pipeline=pipeline)
            if choice is not None and choice.outcome == "SELECTED"
            else None
        )
        # Refuse new work beyond the queue bound before storing source bytes; the
        # queue's locked check stays authoritative; duplicates remain idempotent.
        if plan is not None and queue.max_depth is not None and queue.depth() >= queue.max_depth:
            with engine.connect() as conn:
                if _existing_job(conn, tenant_id, knowledge_base_id, plan.request_key) is None:
                    raise QueueFull()
        if not correction:
            _store_source(store, tenant_id, knowledge_base_id, source_sha, source_bytes)
        with engine.begin() as conn, Session(bind=conn) as session:
            now = documents.now(session)
            recorded = classification.record(
                session,
                scope,
                artifact_id=key.artifact_id,
                version_id=identity.version_id,
                declared=declared,
                form_identifier=form,
                release_id=release.release_id,
                actor_id=actor_id,
                attributed_to=attributed_to,
                change_reason=change_reason,
                rationale=rationale,
                at=now,
                correction=correction,
            )
            row = recorded.row
            recomputed: list[UUID] = []
            if recorded.created:
                audit.record(
                    session,
                    ingest,
                    event_type="document_classification_corrected"
                    if recorded.corrected
                    else "document_classification_declared",
                    resource_type="content_artifact",
                    resource_id=key.artifact_id,
                    outcome="recorded",
                    payload={
                        "classification_id": str(row.id),
                        "document_version_id": str(row.document_version_id),
                        "supersedes": str(row.supersedes) if row.supersedes else None,
                        "attributed_to": str(attributed_to) if attributed_to else None,
                        "document_kind": row.document_kind,
                        "line_of_business": row.line_of_business,
                    },
                    at=now,
                )
            if recorded.corrected:
                # D5: in the correction's transaction; reads recorded rows only.
                recomputed = [
                    r.package_id
                    for r in packages.recompute_for_version(
                        session, scope, identity.version_id, cause_classification_id=row.id, at=now
                    )
                ]
            if correction:
                # A5: a correction alone selects nothing and enqueues nothing.
                return Submission(
                    "CORRECTED" if recorded.created else "UNCHANGED",
                    key.artifact_id,
                    classification_id=row.id,
                    recomputed_packages=tuple(recomputed),
                )
            assert choice is not None
            if choice.outcome == "REJECTED":
                rejected = selection.record(
                    session,
                    scope,
                    choice,
                    artifact_id=key.artifact_id,
                    version_id=identity.version_id,
                    classification_id=row.id,
                    job_id=None,
                    at=now,
                )
                audit.record(
                    session,
                    ingest,
                    event_type="document_profile_selection",
                    resource_type="content_artifact",
                    resource_id=key.artifact_id,
                    outcome=choice.reason.value if choice.reason else "REJECTED",
                    payload={
                        "selection_id": str(rejected.id),
                        "outcome": "REJECTED",
                        "reason": rejected.reason,
                    },
                    at=now,
                )
                return Submission(
                    "REJECTED",
                    key.artifact_id,
                    row.id,
                    rejected.id,
                    reason=rejected.reason,
                    recomputed_packages=tuple(recomputed),
                )
            assert choice is not None and plan is not None
            task, request_key, selection_id = plan.task, plan.request_key, plan.selection_id
            existing = _existing_job(conn, tenant_id, knowledge_base_id, request_key)
            if existing is not None:
                # S0005 AC6: the recorded selection of the existing job is reused.
                return Submission(
                    "ENQUEUED",
                    key.artifact_id,
                    row.id,
                    None,
                    existing,
                    choice.job_mode,
                    recomputed_packages=tuple(recomputed),
                )
            payload = task.model_dump(mode="json", exclude_defaults=True)
            if plan.interpret:
                lease = _lease(identity, tenant_id, knowledge_base_id, payload)
                for resource in resources:
                    authorization.for_job(lease)(
                        tenant_id, knowledge_base_id, resource.artifact_id, "interpret"
                    )
            job_id = queue.enqueue(
                tenant_id=tenant_id,
                knowledge_base_id=knowledge_base_id,
                artifact_id=key.artifact_id,
                request_key=request_key,
                payload=payload,
                connection=conn,
            )
            selected = selection.record(
                session,
                scope,
                choice,
                selection_id=selection_id,
                artifact_id=key.artifact_id,
                version_id=identity.version_id,
                classification_id=row.id,
                job_id=job_id,
                at=now,
            )
            audit.record(
                session,
                ingest,
                event_type="document_profile_selection",
                resource_type="content_artifact",
                resource_id=key.artifact_id,
                outcome="SELECTED",
                payload={
                    "selection_id": str(selected.id),
                    "outcome": "SELECTED",
                    "profile_ref": choice.profile.ref if choice.profile else None,
                    "job_mode": choice.job_mode,
                    "job_id": str(job_id),
                },
                at=now,
            )
            return Submission(
                "ENQUEUED",
                key.artifact_id,
                row.id,
                selected.id,
                job_id,
                choice.job_mode,
                recomputed_packages=tuple(recomputed),
            )


@dataclass(frozen=True, slots=True)
class _JobPlan:
    task: DocumentTask
    request_key: str
    selection_id: UUID
    interpret: bool


def _plan_job(
    choice: selection.Choice, identity: _Identity, *, source_sha: str, actor_id: UUID, pipeline: str
) -> _JobPlan:
    """The payload and request key a SELECTED choice names (pure; before any write)."""
    key = identity.key
    assert choice.profile is not None
    selection_id = uuid4()
    pair = choice.extraction_pair
    if pair is not None:
        extraction = load_profile(pair[0])
        assert choice.extraction is not None
        if (extraction.profile_version, extraction.schema_sha256) != (
            pair[1],
            choice.extraction["schema_sha256"],
        ):
            raise ValueError("released extraction binding differs from the installed template")
        task = DocumentTask(
            document_id=identity.document_id,
            version_id=identity.version_id,
            source_sha256=source_sha,
            recipe_sha256=identity.recipe,
            content_contract_version=identity.contract,
            profile_id=extraction.profile_id,
            profile_version=extraction.profile_version,
            schema_sha256=extraction.schema_sha256,
            actor_id=actor_id,
            correlation_id=uuid4(),
            pipeline=cast(Pipeline, pipeline),
            profile_selection_id=selection_id,
            document_profile_ref=choice.profile.ref,
            document_profile_digest=choice.profile.digest,
        )
        # R16: profile ref and digest, never the selection ID, so an identical
        # resubmission is the same request and records no second selection.
        request_key = hashlib.sha256(
            f"{key.artifact_id}:{actor_id}:{extraction.profile_id}:{extraction.profile_version}:"
            f"{extraction.schema_sha256}:{pipeline}:{choice.profile.ref}:{choice.profile.digest}".encode()
        ).hexdigest()
    else:
        task = DocumentTask(
            document_id=identity.document_id,
            version_id=identity.version_id,
            source_sha256=source_sha,
            recipe_sha256=identity.recipe,
            content_contract_version=identity.contract,
            actor_id=actor_id,
            correlation_id=uuid4(),
            job_mode="content-only",
            profile_selection_id=selection_id,
            document_profile_ref=choice.profile.ref,
            document_profile_digest=choice.profile.digest,
        )
        request_key = hashlib.sha256(
            f"{key.artifact_id}:{actor_id}:{choice.profile.ref}:{choice.profile.digest}:content-only".encode()
        ).hexdigest()
    task.correlation_id = uuid5(key.artifact_id, request_key)
    return _JobPlan(task, request_key, selection_id, pair is not None)


# --- packages (S0006) ---------------------------------------------------------------------


def _member_authority(
    authorization: DocumentJobAuthorization,
    *,
    actor_id: UUID,
    knowledge_base_id: UUID,
    trace_id: str,
) -> tuple[packages.Authorize, list[AuthorizationDecision]]:
    decisions: list[AuthorizationDecision] = []

    def decide(keys: Sequence[UUID]) -> list[bool]:
        out = []
        for artifact_id in keys:
            decision = authorization.decide(
                executor_id=actor_id,
                delegation_id=None,
                knowledge_base_id=knowledge_base_id,
                artifact_id=artifact_id,
                action="ingest",
                trace_id=trace_id,
            )
            decisions.append(decision)
            out.append(decision.allowed)
        return out

    def authorize(keys: Sequence[UUID]) -> None:
        require_all(decide, keys)

    return authorize, decisions


def declare_package(
    engine: Engine,
    authorization: DocumentJobAuthorization,
    *,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    package_profile: str,
    policy_identifier: str,
    term_start: date,
    term_end: date,
    members: Sequence[UUID],
    attributed_to: UUID | None = None,
) -> packages.Recorded:
    if not members:
        # D8: before any read or write.
        raise DocumentRefused(
            DocumentReason.PACKAGE_MEMBERS_REQUIRED, "declare at least one member"
        )
    scope = (tenant_id, knowledge_base_id)
    authorize, decisions = _member_authority(
        authorization, actor_id=actor_id, knowledge_base_id=knowledge_base_id, trace_id=str(uuid4())
    )
    with engine.begin() as conn, Session(bind=conn) as session:
        now = documents.now(session)
        recorded = packages.declare(
            session,
            scope,
            package_profile=package_profile,
            policy_identifier=policy_identifier,
            term_start=term_start,
            term_end=term_end,
            member_artifacts=members,
            authorize=authorize,
            actor_id=actor_id,
            attributed_to=attributed_to,
            at=now,
        )
        audit.record(
            session,
            decisions[0],
            event_type="document_package_declared",
            resource_type="content_artifact",
            resource_id=decisions[0].resource.id,
            outcome="recorded",
            payload={
                "package_id": str(recorded.package_id),
                "members": [str(m) for m in dict.fromkeys(members)],
                "package_profile": package_profile,
                "result_sequence": recorded.result.sequence if recorded.result else None,
            },
            at=now,
        )
        return recorded


def add_package_member(
    engine: Engine,
    authorization: DocumentJobAuthorization,
    *,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    package_id: UUID,
    member: UUID,
) -> packages.Recorded:
    scope = (tenant_id, knowledge_base_id)
    authorize, decisions = _member_authority(
        authorization, actor_id=actor_id, knowledge_base_id=knowledge_base_id, trace_id=str(uuid4())
    )
    with engine.begin() as conn, Session(bind=conn) as session:
        now = documents.now(session)
        recorded = packages.add_member(
            session,
            scope,
            package_id=package_id,
            artifact_id=member,
            authorize=authorize,
            actor_id=actor_id,
            at=now,
        )
        audit.record(
            session,
            decisions[-1],
            event_type="document_package_member_added",
            resource_type="content_artifact",
            resource_id=member,
            outcome="recorded" if recorded.result is not None else "unchanged",
            payload={"package_id": str(package_id), "member": str(member)},
            at=now,
        )
        return recorded


def recompute_package(
    engine: Engine,
    authorization: DocumentJobAuthorization,
    *,
    tenant_id: UUID,
    knowledge_base_id: UUID,
    actor_id: UUID,
    package_id: UUID,
) -> packages.Recorded:
    scope = (tenant_id, knowledge_base_id)
    authorize, _ = _member_authority(
        authorization, actor_id=actor_id, knowledge_base_id=knowledge_base_id, trace_id=str(uuid4())
    )
    with engine.begin() as conn, Session(bind=conn) as session:
        return packages.recompute_command(
            session, scope, package_id=package_id, authorize=authorize, at=documents.now(session)
        )


__all__ = [
    "Submission",
    "add_package_member",
    "declare_package",
    "enqueue_document",
    "enqueue_extraction",
    "recompute_package",
]
