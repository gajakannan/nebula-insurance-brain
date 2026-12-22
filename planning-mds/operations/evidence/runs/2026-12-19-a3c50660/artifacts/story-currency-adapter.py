"""Run the real generator, capturing its only output write inside the review run."""
import pathlib,runpy,sys,difflib
root=pathlib.Path('/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain')
target=root/'planning-mds/features/STORY-INDEX.md'
review=root/'planning-mds/operations/evidence/runs/2026-12-19-a3c50660'
script='/home/gajap/uSandbox/repos/nebula/nebula-agents/agents/product-manager/scripts/generate-story-index.py'
original=pathlib.Path.write_text
captured=[]
def capture(self,data,*args,**kwargs):
 if self.resolve()!=target.resolve(): raise RuntimeError(f'Unexpected generator write: {self}')
 captured.append(data)
 return original(review/'artifacts/story-index-regenerated.md',data,*args,**kwargs)
pathlib.Path.write_text=capture
sys.argv=[script,'--product-root',str(root),str(target.parent)]
runpy.run_path(script,run_name='__main__')
pathlib.Path.write_text=original
old=target.read_text();new=captured[0]
diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=str(target),tofile='review-only-regeneration'))
(review/'artifacts/story-index-currency.diff').write_text(diff)
print('Currency: '+('FAIL (diff recorded)' if diff else 'PASS (byte-identical)'))
sys.exit(bool(diff))
