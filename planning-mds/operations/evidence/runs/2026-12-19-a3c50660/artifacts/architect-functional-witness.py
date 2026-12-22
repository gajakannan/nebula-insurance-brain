import asyncio, copy, json, shutil, tempfile, yaml
from pathlib import Path
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.requests import Request
from brain_api.errors import install_problem_details_handlers
from brain_ontology import compiler, profiles

root=Path('/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain')
request=root/'ontology/releases/insurance-documents/1/release.yaml'
original=compiler.load_profile_file
mutated=[]
def altered(path, *, repo_root):
    result=original(path,repo_root=repo_root)
    if Path(path).name=='gl-coverage-form.v1.yaml':
        data=copy.deepcopy(result.profile.normalized)
        data['profile']['label']='same version, changed content witness'
        result=profiles.validate_profile(data,file=result.file)
        assert result.ok
        mutated.append(result.profile)
    return result
with patch.object(compiler,'load_profile_file',altered):
    compiled=compiler.compile_release(request,root=root)
assert mutated
print(json.dumps({'case':'same-release profile mutation','profile_ref':mutated[0].ref,'compile':'ACCEPTED','history_check_without_exclusion':[i.code for i in profiles.check_version_conflicts(mutated, profiles.committed_profiles(root))]}))

with tempfile.TemporaryDirectory(prefix='fr90-release-') as scratch:
    sandbox=Path(scratch)
    for name in ['ontology','profiles','planning-mds']:
        shutil.copytree(root/name,sandbox/name,ignore=shutil.ignore_patterns('operations'))
    profile_path=sandbox/'profiles/documents/gl-coverage-form.v1.yaml'
    data=yaml.safe_load(profile_path.read_text())
    data['profile']['label']='same version, changed content witness'
    profile_path.write_text(yaml.safe_dump(data,sort_keys=False))
    # Compile the ordinary request in place against its already committed copied lock.
    result=compiler.compile_release(sandbox/'ontology/releases/insurance-documents/1/release.yaml',root=sandbox)
    old=json.loads((sandbox/'ontology/releases/insurance-documents/1/profiles.json').read_text())
    old_row=next(p for p in old['profiles'] if p['ref']=='gl-coverage-form@1')
    new_row=next(p for p in result.profiles['profiles'] if p['ref']=='gl-coverage-form@1')
    assert old_row['digest'] != new_row['digest']
    print(json.dumps({'case':'ordinary request on isolated copied root','profile_ref':new_row['ref'],'compile':'ACCEPTED','committed_digest':old_row['digest'],'new_digest':new_row['digest'],'product_files_changed':False}))

app=FastAPI()
install_problem_details_handlers(app)
error=RequestValidationError([{'type':'uuid_parsing','loc':('path','package_id'),'msg':'invalid UUID','input':'not-a-uuid'}])
handler=app.exception_handlers[RequestValidationError]
for path in ['/packages/not-a-uuid','/content/not-a-uuid/profile']:
    request_obj=Request({'type':'http','path':path,'scheme':'http','server':('test',80),'headers':[],'query_string':b''})
    response=asyncio.run(handler(request_obj,error))
    print(json.dumps({'case':'malformed path parameter','path':path,'status':response.status_code,'body':json.loads(response.body)}))
