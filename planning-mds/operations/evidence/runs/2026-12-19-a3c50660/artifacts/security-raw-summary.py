import json,pathlib
p=pathlib.Path('/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain/planning-mds/operations/evidence/runs/2026-12-18-bfac554b/artifacts/security')
for name in ('dependency-python-engine.json','dependency-python-neuron-final.json','dependency-frontend.json','sast-bandit.json','sast-semgrep-20261219-072348.sarif','secrets-gitleaks-20261219-033627.sarif'):
 d=json.loads((p/name).read_text())
 print(name)
 if 'dependencies' in d:
  print('dependencies',len(d['dependencies']),'advisories',sum(len(x.get('vulns',[])) for x in d['dependencies']))
 elif 'runs' in d:
  for run in d['runs']:
   print('results',len(run.get('results',[])))
   for finding in run.get('results',[]):
    print(finding.get('ruleId'),[(x.get('physicalLocation',{}).get('artifactLocation',{}).get('uri'),x.get('physicalLocation',{}).get('region',{}).get('startLine')) for x in finding.get('locations',[])])
 elif 'results' in d:
  print('parse_errors',len(d.get('errors',[])),'results',len(d['results']))
  print([(x.get('test_id'),x.get('issue_severity'),x.get('filename'),x.get('line_number')) for x in d['results'] if x.get('issue_severity') in ('MEDIUM','HIGH')])
 else:
  print(d.get('metadata',{}).get('vulnerabilities',{}))
