import subprocess,sys,json,datetime,pathlib,time
ROOT=pathlib.Path('/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain')
RUN=ROOT/'planning-mds/operations/evidence/runs/2026-12-19-a3c50660'
cwd=sys.argv[1]; cmd=sys.argv[2]; label=sys.argv[3] if len(sys.argv)>3 else None
started=datetime.datetime.now().astimezone().isoformat()
try:
 p=subprocess.run(cmd,shell=True,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
 out=p.stdout; code=p.returncode
except subprocess.TimeoutExpired as e:
 out=str(e.stdout);code=124
arts=[]
if label:
 dest=RUN/'artifacts'/f'{label}.txt';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(out);arts=[str(dest.relative_to(ROOT))]
with (RUN/'commands.log').open('a') as f:
 f.write(json.dumps(dict(schema_version=1,timestamp=started,cwd=cwd,command=cmd,exit_code=code,artifacts=arts,redactions=[]))+'\n')
print(out,end='');print(f'\n[exit_code={code}]')
sys.exit(code)
