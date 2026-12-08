"""Capture exact remediation runtime commands and complete stdout in the mounted evidence run."""
from pathlib import Path
import datetime,json,os,subprocess,sys,shlex
r=Path(__file__).resolve().parents[1]
label=sys.argv[1]; argv=sys.argv[2:]; artifact=r/'artifacts'/(label+'.txt')
proc=subprocess.run(argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
artifact.write_text(proc.stdout)
record=dict(schema_version=1,timestamp=datetime.datetime.now().astimezone().isoformat(),cwd=os.getcwd(),command=shlex.join(argv),exit_code=proc.returncode,artifacts=[str(artifact.relative_to(r))],redactions=[])
# Only these local, non-secret test endpoints are captured; no ambient credentials.
record['runtime']='brain-f0021-47f4da29-engine-validation-1'
record['environment']={k:os.environ[k] for k in ('BRAIN_MIGRATION_ADMIN_URL','BRAIN_DATABASE_URL','BRAIN_TEST_DATABASE_URL') if k in os.environ}
with (r/'commands.log').open('a') as stream: stream.write(json.dumps(record)+'\n')
print(json.dumps(dict(label=label,exit_code=proc.returncode,artifact=str(artifact),tail=proc.stdout[-2500:])))
sys.exit(proc.returncode)
