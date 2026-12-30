#!/usr/bin/env python3
"""Seed one realistic row of S0003/S0004/S0005 data so the backup/restore drill
(F0001-S0006) has something real to back up and verify — a content bundle with
citations, a review decision, and a committed bitemporal fact. Offline administration
only: BRAIN_MIGRATION_DATABASE_URL names the database, and there is no default. The bundle
goes to the local content root (`config/local.yaml`).

This does not replace S0003's actual parse-once proof (real Docling/vLLM) or
S0004's actual Review Panel round trip — it constructs the same *shapes* those
stories produce, directly, so the restore drill's citation check
(`scripts/ops/verify_citations.py`) has real bundle files and DB rows to
compare, without re-running live inference for what is fundamentally an
infrastructure proof (does backup/restore preserve what's there).

Usage (from the repo root, so `config/local.yaml` resolves):
    uv run --directory engine python3 ../scripts/dev/seed_restore_drill_fixture.py
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from brain_content.config import load_local_object_store_config
from brain_content.manifest import (
    ArtifactFile,
    ArtifactManifest,
    DoclingDocumentRef,
    ExecutionRecord,
    ExtractionQuality,
)
from brain_content.object_store import LocalFilesystemObjectStore
from brain_content.store import LocalContentArtifactStore
from brain_content.validation import inventory_hash
from brain_domain.authx import ResourceKey, ResourceType
from brain_domain.facts import CommitProposal
from brain_persistence.models import (
    Assertion,
    AssertionEvidence,
    ContentArtifact,
    DocumentVersion,
    ReviewBatchRow,
    ReviewDecisionRow,
    ReviewItemRow,
    SourceDocument,
)
from brain_persistence.session import make_engine, make_session_factory
from brain_temporal.commit import CanonicalCommitService
from brain_testing import fixtures
from brain_testing.commits import UnverifiedCommitRepository, acceptance
from sqlalchemy.orm import Session

ISSUER = "https://authentik.local/application/o/brain/"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


async def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    url = os.environ.get("BRAIN_MIGRATION_DATABASE_URL")
    if not url:
        raise SystemExit("BRAIN_MIGRATION_DATABASE_URL is required")
    engine = make_engine(url.replace("+psycopg", "").replace("://", "+asyncpg://", 1))
    session_factory = make_session_factory(engine)

    tenant_id, kb_id = uuid4(), uuid4()
    document_id, version_id, artifact_id = uuid4(), uuid4(), uuid4()

    blocks = [
        {
            "block_id": "text-0",
            "page": 1,
            "text": "General Aggregate Limit: $2,000,000",
            "bbox": {"l": 72.0, "t": 100.0, "r": 400.0, "b": 120.0, "page": 1},
            "char_start": 0,
            "char_end": 35,
        }
    ]
    layout = [{"page": 1, "width": 612.0, "height": 792.0}]
    docling_document_bytes = json.dumps(
        {"schema_name": "DoclingDocument", "version": "1.0.0"}
    ).encode()
    files = {
        "docling-document.json": docling_document_bytes,
        "normalized.md": b"# GL Policy Declarations\n\nGeneral Aggregate Limit: $2,000,000\n",
        "blocks.jsonl": ("\n".join(json.dumps(b) for b in blocks) + "\n").encode(),
        "tables.jsonl": b"",
        "layout.jsonl": ("\n".join(json.dumps(entry) for entry in layout) + "\n").encode(),
    }
    artifact_files = [
        ArtifactFile(path=path, sha256=_sha256(data), size_bytes=len(data))
        for path, data in sorted(files.items())
    ]
    artifact_sha256 = inventory_hash(files, 1)
    manifest = ArtifactManifest(
        artifact_contract_version=1,
        tenant_id=tenant_id,
        knowledge_base_id=kb_id,
        document_id=document_id,
        version_id=version_id,
        artifact_id=artifact_id,
        source_sha256=_sha256(b"synthetic restore-drill fixture source"),
        artifact_sha256=artifact_sha256,
        docling_document=DoclingDocumentRef(
            path="docling-document.json",
            schema_version="1.0.0",
            sha256=_sha256(docling_document_bytes),
        ),
        files=artifact_files,
        execution=ExecutionRecord(
            parser_package_version="restore-drill-fixture",
            model_artifact_digests=[],
            configuration_hash=_sha256(b"restore-drill-fixture"),
            environment_digest="n/a",
        ),
        extraction_quality=ExtractionQuality(status="complete", failed_pages=[], warnings=[]),
        page_count=1,
        created_at=datetime.now(UTC),
    )

    os.chdir(repo_root)  # so load_local_object_store_config() finds config/local.yaml
    content_store = LocalContentArtifactStore(
        LocalFilesystemObjectStore(load_local_object_store_config())
    )
    await content_store.put_bundle(manifest, files)

    async with session_factory() as session, session.begin():
        await session.run_sync(lambda s: seed_rows(s, manifest, blocks[0]["bbox"], artifact_sha256))
        slot_id = await session.run_sync(lambda s: fixtures.seed_fact_slot(s, tenant_id, kb_id))
    now = datetime.now(UTC)
    async with session_factory() as session, session.begin():
        # The low-level service: this fixture proves backup and restore, not governance.
        result = await CanonicalCommitService(UnverifiedCommitRepository(session)).commit(
            CommitProposal(
                slot_id=slot_id,
                value={"amount": "2000000.00"},
                valid_from=datetime(2026, 1, 1, tzinfo=UTC),
                valid_to=None,
                change_reason=None,
                evidence_refs=(),
                review_decision_id=None,
                source_received_at=now,
                artifact_created_at=now,
                assertion_created_at=now,
                expected_current_version_id=None,
                idempotency_key=f"restore-drill-{uuid4()}",
            ),
            **acceptance(slot_id, (tenant_id, kb_id)),
        )
    await engine.dispose()

    print("Restore-drill fixture seeded:")
    print(f"  tenant_id={tenant_id}")
    print(f"  knowledge_base_id={kb_id}")
    print(
        f"  content artifact_id={artifact_id} (bundle with 1 block-level + 1 page-level citation)"
    )
    print(f"  fact slot_id={slot_id}, commit_id={result.commit_id}")


def seed_rows(
    session: Session, manifest: ArtifactManifest, bbox: object, artifact_sha256: str
) -> None:
    """The document, its two citations and one accepted review decision."""
    tenant_id, kb_id = manifest.tenant_id, manifest.knowledge_base_id
    owner = {"tenant_id": tenant_id, "knowledge_base_id": kb_id}
    fixtures.seed_scope(session, tenant_id, kb_id)
    reviewer = fixtures.seed_principal(session, issuer=ISSUER, subject=f"drill-{uuid4()}")
    fixtures.seed_grant(session, reviewer.id, tenant_id, kb_id, "Reviewer")
    assertion_id = uuid4()
    batch_id, item_id = uuid4(), uuid4()
    for row in (
        SourceDocument(id=manifest.document_id, source_sha256=manifest.source_sha256, **owner),
        DocumentVersion(id=manifest.version_id, source_document_id=manifest.document_id, **owner),
        ContentArtifact(
            id=manifest.artifact_id,
            document_version_id=manifest.version_id,
            artifact_sha256=artifact_sha256,
            page_count=1,
            extraction_status="complete",
            **owner,
        ),
        Assertion(
            id=assertion_id,
            origin="MACHINE_EXTRACTION",
            subject_type="Policy",
            slot_type="general_aggregate_limit",
            value={"value": "$2,000,000"},
            model_confidence=0.92,
            interpretation_basis="EXPLICIT",
            **owner,
        ),
        AssertionEvidence(
            assertion_id=assertion_id,
            artifact_id=manifest.artifact_id,
            block_id="text-0",
            page=1,
            bbox=bbox,
            char_start=0,
            char_end=35,
            precision="exact-span",
            **owner,
        ),
        AssertionEvidence(
            assertion_id=assertion_id,
            artifact_id=manifest.artifact_id,
            page=1,
            precision="page",
            **owner,
        ),
        ReviewBatchRow(id=batch_id, assembling_principal_id=reviewer.id, **owner),
        ReviewItemRow(
            id=item_id,
            type="LOW_CONFIDENCE_ASSERTION",
            status="decided",
            assertion_id=assertion_id,
            assertion_version=1,
            review_batch_id=batch_id,
            **owner,
        ),
        ReviewDecisionRow(
            id=uuid4(),
            review_item_id=item_id,
            review_batch_id=batch_id,
            action="ACCEPT",
            reviewer_principal_id=reviewer.id,
            assertion_version=1,
            stale=False,
            event_sha256=_sha256(f"restore-drill-{item_id}".encode()),
            **owner,
        ),
    ):
        session.add(row)
        session.flush()
    artifact = ResourceKey(ResourceType.CONTENT_ARTIFACT, manifest.artifact_id)
    fixtures.protect(session, artifact, tenant_id, kb_id)


if __name__ == "__main__":
    asyncio.run(main())
