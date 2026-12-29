"""Seed the e2e database: policy release, two principals in two tenants, display names and one
review item (S0009). Run inside the engine container; prints the ids the suite needs as JSON."""

from __future__ import annotations

import json
import os
from pathlib import Path
from uuid import uuid4

from brain_testing import fixtures
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

ISSUER = os.environ.get("BRAIN_OIDC_ISSUER", "http://localhost:9010/application/o/brain/")
ROOT = Path(__file__).resolve().parents[2]
POLICIES = ROOT / "planning-mds" / "security" / "policies"


ITEMS_PER_PERSON = 10


def main() -> None:
    engine = create_engine(os.environ["BRAIN_MIGRATION_DATABASE_URL"])
    out: dict[str, object] = {}
    with Session(engine) as session:
        fixtures.activate_policy(session, POLICIES / "model.conf", POLICIES / "policy.csv")
        for key, username, tenant_name, kb_name in (
            ("alice", "alice.tenant-a", "Tenant A", "Claims A"),
            ("bob", "bob.tenant-b", "Tenant B", "Claims B"),
        ):
            tenant, kb = uuid4(), uuid4()
            principal = fixtures.seed_principal(session, issuer=ISSUER, subject=username)
            fixtures.seed_grant(session, principal.id, tenant, kb, "Reviewer")
            session.execute(
                text("UPDATE tenant SET display_name = :n WHERE id = :i"), {"n": tenant_name, "i": tenant}
            )
            session.execute(
                text("UPDATE knowledge_base SET display_name = :n WHERE id = :i"),
                {"n": kb_name, "i": kb},
            )
            items = []
            for _ in range(ITEMS_PER_PERSON):  # specs consume one open item per test and browser
                item, batch = fixtures.seed_review_item(
                    session, tenant, kb, assembling_principal_id=principal.id
                )
                items.append({"id": str(item), "batch": str(batch)})
            out[key] = {
                "username": username,
                "principal_id": str(principal.id),
                "tenant_id": str(tenant),
                "knowledge_base_id": str(kb),
                "items": items,
            }
        session.commit()
    print(json.dumps(out))


if __name__ == "__main__":
    main()
