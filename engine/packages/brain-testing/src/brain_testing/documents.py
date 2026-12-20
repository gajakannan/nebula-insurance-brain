"""F0014 test support: the committed `insurance-documents@1` release, active in one KB.

`seed_documents_release` writes the release, its code-list terms and its seven
document profiles directly, plus one `activate` selection. It is for
`metadata.create_all()` schemas only (neuron worker suites): migrated databases
enforce the F0012 review gate and must activate through `OntologyReleaseService`.
Synthetic development data only.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from brain_persistence.document_models import DocumentProfileRow
from brain_persistence.ontology_models import (
    OntologyImpactReportRow,
    OntologyReleaseReviewRow,
    OntologyReleaseRow,
    OntologyReleaseSelectionRow,
    OntologyTermRow,
)
from sqlalchemy.orm import Session

RELEASE = (
    Path(__file__).resolve().parents[5] / "ontology" / "releases" / "insurance-documents" / "1"
)
DECLARATIONS = "insurance.document-kind.declarations"
COVERAGE_FORM = "insurance.document-kind.coverage-form"
FORMS_SCHEDULE = "insurance.document-kind.forms-schedule"
ENDORSEMENT = "insurance.document-kind.endorsement"
LOSS_RUN = "insurance.document-kind.loss-run"
GL = "insurance.line-of-business.general-liability"
PROPERTY = "insurance.line-of-business.property"
WORKERS_COMP = "insurance.line-of-business.workers-compensation"


def _json(name: str) -> dict:
    return json.loads((RELEASE / name).read_text(encoding="utf-8"))


def seed_documents_release(
    session: Session, tenant_id: UUID, knowledge_base_id: UUID, actor_id: UUID
) -> UUID:
    manifest, normalized, profiles = (
        _json("manifest.json"),
        _json("normalized.json"),
        _json("profiles.json"),
    )
    at = datetime.now(UTC)
    release_id = uuid4()
    session.add(
        OntologyReleaseRow(
            id=release_id,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            release_ref=manifest["release_ref"],
            name=manifest["name"],
            sequence=manifest["sequence"],
            manifest_digest=manifest["manifest_digest"],
            manifest=manifest,
            installed_by=actor_id,
            installed_at=at,
        )
    )
    session.flush()
    for row in normalized["terms"]:
        if row["kind"] not in ("class", "code_value"):
            continue
        session.add(
            OntologyTermRow(
                release_id=release_id,
                tenant_id=tenant_id,
                knowledge_base_id=knowledge_base_id,
                term_iri=row["iri"],
                term_kind=row["kind"],
                definition_digest=row["definition_digest"],
                normalized=row["term"],
            )
        )
    for row in profiles["profiles"]:
        session.add(
            DocumentProfileRow(
                id=uuid4(),
                tenant_id=tenant_id,
                knowledge_base_id=knowledge_base_id,
                release_id=release_id,
                profile_id=row["id"],
                version=row["version"],
                kind=row["kind"],
                digest=row["digest"],
                normalized=row["normalized"],
                created_at=at,
            )
        )
    # A synthetic approved review of a complete report: the shape activation requires.
    report_id, review_id = uuid4(), uuid4()
    session.add(
        OntologyImpactReportRow(
            id=report_id,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            predecessor_release_id=None,
            candidate_release_id=release_id,
            status="complete",
            report_digest="0" * 64,
            report={"synthetic": "F0014 create_all test seed"},
            generated_by=actor_id,
            generated_at=at,
        )
    )
    session.flush()
    session.add(
        OntologyReleaseReviewRow(
            id=review_id,
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            report_id=report_id,
            decision="approve",
            reviewer_principal_id=actor_id,
            decision_id=uuid4(),
            rationale="synthetic F0014 test seed",
            decided_at=at,
        )
    )
    session.flush()
    session.add(
        OntologyReleaseSelectionRow(
            id=uuid4(),
            tenant_id=tenant_id,
            knowledge_base_id=knowledge_base_id,
            sequence=1,
            action="activate",
            release_id=release_id,
            review_id=review_id,
            actor_principal_id=actor_id,
            decision_id=uuid4(),
            selected_at=at,
        )
    )
    session.flush()
    return release_id


__all__ = [
    "COVERAGE_FORM",
    "DECLARATIONS",
    "ENDORSEMENT",
    "FORMS_SCHEDULE",
    "GL",
    "LOSS_RUN",
    "PROPERTY",
    "WORKERS_COMP",
    "seed_documents_release",
]
