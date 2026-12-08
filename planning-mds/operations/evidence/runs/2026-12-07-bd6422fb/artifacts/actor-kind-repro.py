"""Read-only S0005 AC1 probe: real materializer, synthetic database rows.

Run from the product root using engine/.venv/bin/python <this-file>.
Only the database query is replaced; serialization and schema validation are real.
"""

import asyncio
import sys
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from brain_contracts.schema_runtime import ContractBundle, ContractRef
from brain_persistence.change_history import SqlAlchemyChangeHistoryRepository
from brain_provenance.change_history import ChangeHistoryPlan

change_id, slot_id, target_version, tenant_id, kb_id = [uuid4() for _ in range(5)]


class ProbeRepository(SqlAlchemyChangeHistoryRepository):
    async def _rows(self, slot_id, version_id, recorded_as_of):
        return [
            (
                SimpleNamespace(
                    id=change_id,
                    reason="superseded",
                    from_version_id=None,
                    to_version_id=target_version,
                ),
                SimpleNamespace(review_decision_id=None, evidence={"refs": []}),
                None,
                datetime(2026, 11, 30, tzinfo=UTC),
            )
        ]


async def main():
    plan = ChangeHistoryPlan(slot_id, None, tenant_id, kb_id, (change_id,), (), ())
    rows = await ProbeRepository(None).materialize(plan, None)
    result = {
        "contract": "change-history-result/v1",
        "root": {"kind": "fact_slot", "id": str(slot_id)},
        "completeness": "COMPLETE",
        "changes": rows,
    }
    ContractBundle.installed().validate(
        ContractRef("change-history-result-v1", "1"), result, profile="portable-json/v1"
    )
    print("Python: " + sys.version.split()[0])
    print("Actual materialize row keys: " + ", ".join(rows[0]))
    print("S0005 AC1 actor_kind present: " + str("actor_kind" in rows[0]))
    print("Installed result contract validation: PASS")


asyncio.run(main())
