"""Read-only review probe: execute production route AST with deterministic interleaving.

No database or source changes. Collaborators model the metadata snapshot and a
writer committing after discovery but before the read authorization acquires locks.
"""
import ast
import asyncio
import pathlib
from types import SimpleNamespace
from uuid import UUID

ROOT = pathlib.Path('/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain')
path = ROOT / 'engine/apps/api/src/brain_api/routes/packages.py'
tree = ast.parse(path.read_text())
fn = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef))
fn.decorator_list = []
fn.args.defaults = []
fn.returns = None
for arg in fn.args.args:
    arg.annotation = None
module = ast.Module(body=[fn], type_ignores=[])
old = UUID(int=1)
restricted = UUID(int=2)
state = {'members': [old]}
authorized = []

class Reads:
    def package_member_keys(self, s, package_id):
        return ('tenant', 'kb'), list(state['members'])
    def package_view(self, s, scope, package_id):
        return {'result': {'processing': [{'artifact_id': str(m)} for m in state['members']]}}

class Session:
    async def run_sync(self, f):
        return f(None)

class Execution:
    async def read(self, principal, key, action, *, trace_id, load, prepare_reads):
        # Legal writer commit before auth locking: old keys were already captured.
        state['members'].append(restricted)
        keys = [key, *(await prepare_reads())]
        authorized.extend(k.id for k in keys)
        assert restricted not in authorized
        return await load(None)

scope = {
    'reads': Reads(), 'ResourceKey': lambda kind, id: SimpleNamespace(id=id),
    'ResourceType': SimpleNamespace(CONTENT_ARTIFACT='content_artifact'),
    'require_keys': lambda keys: keys, 'Action': SimpleNamespace(READ='read'),
    'new_trace_id': lambda: 'review-probe', 'NotFoundError': LookupError,
    'AuthorityDenied': PermissionError, 'HEADERS': {},
    'JSONResponse': lambda content, headers: content,
}
exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), scope)
result = asyncio.run(scope['get_package_completeness'](UUID(int=3), None, Execution(), Session()))
assert str(restricted) in str(result)
print('production_route=' + str(path.relative_to(ROOT)))
print('authorized_artifacts=' + str(authorized))
print('restricted_new_member=' + str(restricted))
print('response=' + str(result))
print('CONFIRMED: response includes restricted new member not in authorization key set')
