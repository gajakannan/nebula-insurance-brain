import asyncio
import importlib.util
import sys
from pathlib import Path
from uuid import uuid4

root = Path('/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain')
test_dir = root / 'engine/packages/brain-temporal/tests'
sys.path.insert(0, str(test_dir))
spec = importlib.util.spec_from_file_location('probe_fixtures', test_dir / 'conftest.py')
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)
from test_temporal_service import block, money, proposal, utc
from brain_domain.facts import ChangeReason, ReviewDecisionFacts
from brain_domain.temporal import TemporalKind
from brain_temporal.commit import CanonicalCommitService

class Policy:
    async def canonical_value(self, slot_id, value, *, authorized_scope):
        return value
    async def temporal_kind(self, slot_id, *, authorized_scope):
        return TemporalKind.STATE

async def main():
    repo = fixtures.FakeFactCommitRepository(tenant_id=uuid4(), knowledge_base_id=uuid4())
    slot = uuid4()
    repo.seed_slot(slot, identity_v1=True)
    now = [utc('2026-01-10T00:00:00Z')]
    service = CanonicalCommitService(repo, clock=lambda: now[0], answer_policy=Policy())
    original = await service.commit(proposal(slot, money('2'), block()), authorized_scope=repo.scope, authorization_decision_id=None)
    before = repo.versions[original.fact_version_ids[-1]]
    answer = {'answer_contract': 'fact-answer/v1', 'state': 'NOT_FOUND', 'scope': {'pages': [1]}}
    decision = uuid4()
    repo.decisions = {decision: ReviewDecisionFacts(action='CORRECT', corrected_value=answer)}
    temporal = block(basis='HUMAN')
    temporal['valid_from']['granularity'] = 'MONTH'
    temporal['valid_from']['zone'] = 'America/Winnipeg'
    now[0] = utc('2026-02-01T00:00:00Z')
    result = await service.commit(proposal(slot, answer, temporal, reason=ChangeReason.CORRECTED, decision=decision), authorized_scope=repo.scope, authorization_decision_id=None)
    after = repo.versions[result.fact_version_ids[-1]]
    print('CORRECTED missing answer accepted')
    print('before temporal:', before.temporal.to_json())
    print('after temporal:', after.temporal.to_json())
    print('same full start bound:', before.temporal.valid_from == after.temporal.valid_from)
    print('same basis:', before.temporal.valid_from_basis == after.temporal.valid_from_basis)

asyncio.run(main())
