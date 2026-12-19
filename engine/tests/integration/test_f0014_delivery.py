"""F0014 engine delivery seams on PostgreSQL: the importer's selection binding check
(S0005 AC4, ADR-0085 D4) and the publication-time classification identity guard
(G0 R14). Synthetic rows only."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from brain_content.checkpoints import ArtifactIntegrityError
from brain_jobs.queue import JobLease
from engine.tests.fixtures import documents as dx
from engine.tests.fixtures.factslots.harness import _clean_fact_tables, database
from sqlalchemy.orm import Session

from brain_worker.document_delivery import _selection_binding, verify_classification

docs_world = dx.docs_world
__all__ = ["_clean_fact_tables", "database"]


def result(profile: str = "gl-limits-a", version: str = "1", schema: str | None = None) -> Any:
    return SimpleNamespace(
        run_configuration=SimpleNamespace(
            profile_id=profile, profile_version=version, schema_hash=schema
        )
    )


async def test_importer_requires_the_selection_binding(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg = w.artifact(w.a), w.artifact(w.a)
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01")
    job = uuid4()
    w.select(dec, dx.DECLARATIONS, dx.GL, job_id=job)
    w.select(cg, dx.COVERAGE_FORM, dx.GL, job_id=uuid4())
    ((selection_id, schema),) = w.rows(
        "SELECT id, extraction_schema_sha256 FROM document_profile_selection WHERE job_mode = 'INTERPRET'"
    )
    ((content_only,),) = w.rows(
        "SELECT id FROM document_profile_selection WHERE job_mode = 'CONTENT_ONLY'"
    )
    schema = schema.strip()

    def lease(selection: Any, job_id: Any = job, owner: Any = w.a) -> JobLease:
        payload = {} if selection is None else {"profile_selection_id": str(selection)}
        return JobLease(job_id, owner.tenant_id, owner.knowledge_base_id, dec, 0, 1, payload)

    with Session(w.sync_engine) as session:
        assert _selection_binding(session, lease(None), result()) is None  # legacy payload
        assert (
            _selection_binding(session, lease(selection_id), result(schema=schema)) == selection_id
        )
        for bad_lease, bad_result in (
            (lease(selection_id), result(profile="gl-limits-b", schema=schema)),
            (lease(selection_id), result(version="2", schema=schema)),
            (lease(selection_id), result(schema="0" * 64)),
            (lease(selection_id, job_id=uuid4()), result(schema=schema)),
            (lease(selection_id, owner=w.b), result(schema=schema)),
            (lease(content_only), result(schema=schema)),
            (lease(uuid4()), result(schema=schema)),
        ):
            with pytest.raises(ArtifactIntegrityError, match="interpretation profile mismatch"):
                _selection_binding(session, bad_lease, bad_result)


async def test_publication_refuses_a_classification_of_another_version(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    artifact = w.artifact(w.a)
    w.declare(artifact, dx.DECLARATIONS, dx.GL)
    version = w.version(artifact)
    with Session(w.sync_engine) as session:
        verify_classification(session, *w.a.scope, artifact, version)
        verify_classification(
            session, *w.a.scope, uuid4(), uuid4()
        )  # no classification: nothing to check
        with pytest.raises(ArtifactIntegrityError, match="classification identity mismatch"):
            verify_classification(session, *w.a.scope, artifact, uuid4())
