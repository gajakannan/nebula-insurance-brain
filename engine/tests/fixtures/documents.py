"""F0014 PostgreSQL harness: the F0012 ontology world with `insurance-documents@1` active.

An owned database per test, migrated to head. `ready()` installs foundation@1,
insurance-gl@1 and insurance-documents@1 (with its profiles) in KB A and activates
each through the real F0012 report/review gate. Classification, selection and
package helpers call the `brain_documents` services in one transaction, as the
trusted submitter does. Synthetic development data only.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import date
from typing import Any
from uuid import UUID

import pytest
from alembic import command
from brain_documents import audit, classification, packages, selection
from brain_documents import store as documents
from brain_documents.authority import require_all
from brain_documents.classification import Declared
from brain_domain.principal import Principal
from brain_persistence.models import ContentArtifact
from engine.tests.fixtures import ontology as fx
from engine.tests.fixtures.factslots.harness import Owner, configuration
from sqlalchemy.orm import Session

from brain_worker.document_delivery import DocumentJobAuthorization

POLICIES = fx.PRODUCT / "planning-mds/security/policies"
DOCS = fx.PRODUCT / "ontology/releases/insurance-documents/1"
DECLARATIONS = "insurance.document-kind.declarations"
COVERAGE_FORM = "insurance.document-kind.coverage-form"
FORMS_SCHEDULE = "insurance.document-kind.forms-schedule"
ENDORSEMENT = "insurance.document-kind.endorsement"
LOSS_RUN = "insurance.document-kind.loss-run"
GL = "insurance.line-of-business.general-liability"
PROPERTY = "insurance.line-of-business.property"
WORKERS_COMP = "insurance.line-of-business.workers-compensation"
F0014_TABLES = (
    "document_profile",
    "document_classification",
    "document_profile_selection",
    "document_package",
    "document_package_member",
    "package_completeness_result",
)


def gl() -> fx.Release:
    return fx.load_release(fx.PRODUCT / "ontology/releases/insurance-gl/1")


def docs() -> fx.Release:
    return fx.load_release(DOCS)


def profiles_lock() -> dict[str, Any]:
    return json.loads((DOCS / "profiles.json").read_text(encoding="utf-8"))


class DocumentsWorld(fx.OntologyWorld):
    def __init__(self, url: str) -> None:
        super().__init__(url)
        self.jobs = DocumentJobAuthorization(
            self.sync_engine, POLICIES / "model.conf", POLICIES / "policy.csv"
        )

    # --- releases ---------------------------------------------------------------

    async def install_release(
        self, release: fx.Release, owner: Owner | None = None, principal: Principal | None = None
    ):  # type: ignore[no-untyped-def]
        lock = release.directory / "profiles.json"
        profiles = json.loads(lock.read_text(encoding="utf-8")) if lock.is_file() else None
        owner = owner or self.a
        async with self.ontology() as service:
            return await service.install(
                principal or (self.service if owner is self.a else self.service_c),
                owner.scope,
                release.manifest,
                release.normalized,
                trace_id="f0014-test",
                profiles=profiles,
            )

    async def ready(self, owner: Owner | None = None) -> None:
        for release in (fx.foundation(), gl(), docs()):
            await self.install_release(release, owner)
            _, review = await self.approve(release, owner)
            await self.activate(release, review, owner)

    # --- helpers ------------------------------------------------------------------

    def version(self, artifact_id: UUID) -> UUID:
        with Session(self.sync_engine) as session:
            row = session.get(ContentArtifact, artifact_id)
            assert row is not None
            return row.document_version_id

    def ingest(self, principal: Principal, owner: Owner, artifact_id: UUID):  # type: ignore[no-untyped-def]
        return self.jobs.decide(
            executor_id=principal.id,
            delegation_id=None,
            knowledge_base_id=owner.knowledge_base_id,
            artifact_id=artifact_id,
            action="ingest",
            trace_id="f0014-test",
        )

    def authorize(self, principal: Principal, owner: Owner):  # type: ignore[no-untyped-def]
        def decide(keys: Sequence[UUID]) -> list[bool]:
            return [self.ingest(principal, owner, k).allowed for k in keys]

        return lambda keys: require_all(decide, keys)

    def declare(
        self,
        artifact_id: UUID,
        kind: str | None,
        lob: str | None = None,
        *,
        owner: Owner | None = None,
        form: str | None = None,
        edition: str | None = None,
        correction: bool = False,
        change_reason: str | None = None,
        rationale: str | None = None,
        principal: Principal | None = None,
    ) -> tuple[classification.Outcome, list[Any]]:
        """Record a declaration or correction, its audit and (for a correction) the
        package recompute, in one transaction like the trusted submitter."""
        owner = owner or self.a
        principal = principal or self.service
        declared = Declared(kind, lob, form, edition)
        parsed = classification.validate_declared(declared)
        decision = self.ingest(principal, owner, artifact_id)
        assert decision.allowed
        version_id = self.version(artifact_id)
        with Session(self.sync_engine) as session, session.begin():
            release = documents.active_release(session, owner.scope)
            assert release is not None
            classification.check_codes(
                declared,
                documents.release_codes(session, owner.scope, release.release_id),
                documents.release_profiles(session, owner.scope, release.release_id),
            )
            at = documents.now(session)
            outcome = classification.record(
                session,
                owner.scope,
                artifact_id=artifact_id,
                version_id=version_id,
                declared=declared,
                form_identifier=parsed,
                release_id=release.release_id,
                actor_id=principal.id,
                attributed_to=self.steward.id,
                change_reason=change_reason,
                rationale=rationale,
                at=at,
                correction=correction,
            )
            if outcome.created:
                audit.record(
                    session,
                    decision,
                    event_type="document_classification_corrected"
                    if outcome.corrected
                    else "document_classification_declared",
                    resource_type="content_artifact",
                    resource_id=artifact_id,
                    outcome="recorded",
                    payload={"classification_id": str(outcome.row.id)},
                    at=at,
                )
            results = (
                packages.recompute_for_version(
                    session, owner.scope, version_id, cause_classification_id=outcome.row.id, at=at
                )
                if outcome.corrected
                else []
            )
            session.expunge_all()
        return outcome, results

    def select(
        self,
        artifact_id: UUID,
        kind: str,
        lob: str | None = None,
        *,
        owner: Owner | None = None,
        job_id: UUID | None = None,
    ) -> Any:
        owner = owner or self.a
        version_id = self.version(artifact_id)
        with Session(self.sync_engine) as session, session.begin():
            release = documents.active_release(session, owner.scope)
            profiles = (
                documents.release_profiles(session, owner.scope, release.release_id)
                if release
                else []
            )
            choice = selection.choose(
                release, profiles, {"document_kind": kind, "line_of_business": lob}
            )
            current = documents.current_classification(session, owner.scope, version_id)
            if current is not None:
                selection.record(
                    session,
                    owner.scope,
                    choice,
                    artifact_id=artifact_id,
                    version_id=version_id,
                    classification_id=current.id,
                    job_id=job_id if choice.outcome == "SELECTED" else None,
                    at=documents.now(session),
                )
            return choice

    def package(
        self,
        members: Sequence[UUID],
        *,
        policy: str = "naic:policy-number:GL-2026-0001",
        start: date = date(2026, 1, 1),
        end: date = date(2027, 1, 1),
        owner: Owner | None = None,
        principal: Principal | None = None,
        profile: str = "gl-policy-package",
    ) -> packages.Recorded:
        owner = owner or self.a
        principal = principal or self.service
        with Session(self.sync_engine) as session, session.begin():
            recorded = packages.declare(
                session,
                owner.scope,
                package_profile=profile,
                policy_identifier=policy,
                term_start=start,
                term_end=end,
                member_artifacts=members,
                authorize=self.authorize(principal, owner),
                actor_id=principal.id,
                attributed_to=None,
                at=documents.now(session),
            )
            session.expunge_all()
            return recorded

    def add_member(
        self, package_id: UUID, artifact_id: UUID, *, owner: Owner | None = None
    ) -> packages.Recorded:
        owner = owner or self.a
        with Session(self.sync_engine) as session, session.begin():
            recorded = packages.add_member(
                session,
                owner.scope,
                package_id=package_id,
                artifact_id=artifact_id,
                authorize=self.authorize(self.service, owner),
                actor_id=self.service.id,
                at=documents.now(session),
            )
            session.expunge_all()
            return recorded

    def results(self, package_id: UUID) -> list[tuple]:
        return self.rows(
            "SELECT sequence, state, cause, cause_classification_id "
            "FROM package_completeness_result WHERE package_id = %s ORDER BY sequence",
            package_id,
        )

    def f0014_counts(self) -> dict[str, int]:
        return self.table_counts(F0014_TABLES)


@pytest.fixture
async def docs_world(database):  # type: ignore[no-untyped-def]
    command.upgrade(configuration(), "head")
    world = DocumentsWorld(database)
    try:
        yield world
    finally:
        await world.close()


__all__ = ["DocumentsWorld", "docs_world"]
