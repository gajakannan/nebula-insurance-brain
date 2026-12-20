"""F0014-S0007 AC5: the two read payloads are published in the F0011 bundle and the
OpenAPI document, and observed route responses validate against them."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from brain_contracts.schema_runtime import (
    ContractBundle,
    ContractError,
    ContractRef,
    validate_contract,
)
from engine.tests.fixtures import documents as dx
from engine.tests.fixtures.factslots.harness import _clean_fact_tables, database

docs_world = dx.docs_world
__all__ = ["_clean_fact_tables", "database"]
PROFILE = ContractRef("document-profile-read-v1", "1")
PACKAGE = ContractRef("package-completeness-v1", "1")


def test_bundle_and_openapi_publish_both_contracts() -> None:
    bundle = ContractBundle.installed()
    for ref in (PROFILE, PACKAGE, ContractRef("document-profile-authoring-v1", "1")):
        assert bundle.schema(ref)["$id"].endswith(f"{ref.name}.schema.json")
    from brain_api.app import create_app

    paths = create_app(enable_bff=False).openapi()["paths"]
    assert set(paths["/content/{artifactId}/profile"]) == {"get"}
    assert set(paths["/packages/{packageId}"]) == {"get"}
    assert "404" in paths["/packages/{packageId}"]["get"]["responses"]


async def test_observed_responses_validate(docs_world: Any) -> None:
    w = docs_world
    await w.ready()
    dec, cg, sched, loss = (w.artifact(w.a) for _ in range(4))
    w.declare(dec, dx.DECLARATIONS, dx.GL)
    w.select(dec, dx.DECLARATIONS, dx.GL, job_id=uuid4())
    w.declare(cg, dx.COVERAGE_FORM, dx.GL, form="iso:form-number:CG 00 01", edition="04 13")
    w.select(cg, dx.COVERAGE_FORM, dx.GL, job_id=uuid4())
    w.declare(sched, dx.FORMS_SCHEDULE, dx.GL)
    w.declare(loss, dx.ENDORSEMENT, dx.PROPERTY, form="iso:form-number:CP 10 30")
    w.select(loss, dx.ENDORSEMENT, dx.PROPERTY)  # a recorded refusal
    pkg = w.package([dec, cg, sched]).package_id
    async with w.release_client(w.member) as client:
        for artifact in (dec, cg, loss, w.artifact(w.a)):
            response = await client.get(f"/content/{artifact}/profile")
            assert response.status_code == 200
            validate_contract(PROFILE, response.json(), profile="portable-json/v1")
        response = await client.get(f"/packages/{pkg}")
        assert response.status_code == 200
        body = response.json()
        validate_contract(PACKAGE, body, profile="portable-json/v1")
        assert body["result"]["state"] == "UNDETERMINED"
    broken = {**body, "result": {**body["result"], "state": "MAYBE"}}
    with pytest.raises(ContractError):
        validate_contract(PACKAGE, broken, profile="portable-json/v1")
