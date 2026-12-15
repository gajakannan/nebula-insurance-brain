"""Reproducible changed-executable-line calculation from real coverage JSON."""
import argparse
import json
import pathlib
import re
import subprocess
import sys

import yaml

p = argparse.ArgumentParser()
p.add_argument('--product-root', required=True, type=pathlib.Path)
p.add_argument('--framework-root', required=True, type=pathlib.Path)
p.add_argument('--base', required=True)
# Run 2026-12-13-bc44f6c0 (CR-R5): record the committed head instead of WORKTREE.
p.add_argument('--head', default='WORKTREE')
p.add_argument('--coverage', action='append', required=True, type=pathlib.Path)
p.add_argument('--output', required=True, type=pathlib.Path)
# Run 2026-12-13-bc44f6c0: a source that only executes out of process (e.g. the offline
# installed-wheel probe) is listed with its execution evidence, never counted as covered.
p.add_argument('--out-of-process', action='append', default=[], metavar='PATH=EVIDENCE')
a = p.parse_args()
root = a.product_root.resolve()

def git(*args):
    return subprocess.check_output(['git', *args], cwd=root, text=True).splitlines()

tracked = set(git('diff', '--name-only', a.base, '--', 'engine', 'scripts'))
untracked = set(git('ls-files', '--others', '--exclude-standard', '--', 'engine', 'scripts'))
sources = sorted(x for x in tracked | untracked if x.endswith('.py')
                 and '/tests/' not in x and not x.endswith('/conftest.py')
                 and ((root / x).is_file()))
coverage = {}
for path in a.coverage:
    data = json.loads(path.read_text())
    for name, record in data['files'].items():
        for prefix in (str(root) + '/', '/app/brain/'):
            if name.startswith(prefix):
                name = name[len(prefix):]
                break
        name = name.removeprefix('./')
        item = coverage.setdefault(name, {'statements': set(), 'executed': set()})
        item['statements'].update(record['executed_lines'])
        item['statements'].update(record['missing_lines'])
        item['executed'].update(record['executed_lines'])

files = []
unmeasured = []
out_of_process = dict(x.split('=', 1) for x in a.out_of_process)
for source in sources:
    if source in out_of_process:
        continue
    if source in untracked:
        changed = set(range(1, len((root / source).read_text().splitlines()) + 1))
    else:
        diff = '\n'.join(git('diff', '--unified=0', a.base, '--', source))
        changed = set()
        for match in re.finditer(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', diff, re.M):
            start, count = int(match[1]), int(match[2] or '1')
            changed.update(range(start, start + count))
    record = coverage.get(source)
    if record is None:
        unmeasured.append(source)
        continue
    executable = changed & record['statements']
    covered = executable & record['executed']
    files.append({'path': source, 'generated': '/generated/' in source,
                  'executable_changed': len(executable), 'covered': len(covered),
                  'missed_lines': sorted(executable - covered)})

def totals(rows):
    executable = sum(x['executable_changed'] for x in rows)
    covered = sum(x['covered'] for x in rows)
    return {'covered': covered, 'executable_changed': executable,
            'percent': 100 * covered / executable if executable else None}

contract = yaml.safe_load((a.framework_root / 'agents/actions/spec/_contract.yaml').read_text())
def find_floor(value):
    if isinstance(value, dict):
        if 'coverage_min_pct' in value:
            return value['coverage_min_pct']
        for nested in value.values():
            found = find_floor(nested)
            if found is not None:
                return found
    return None
floor = find_floor(contract)
assert floor is not None
result = {'schema_version': 1, 'base': a.base, 'head': a.head,
          'raw_coverage': [str(x) for x in a.coverage], 'coverage_min_pct': floor,
          'authored': totals([x for x in files if not x['generated']]),
          'generated': totals([x for x in files if x['generated']]),
          'all': totals(files), 'unmeasured_source_paths': unmeasured,
          'out_of_process_sources': out_of_process, 'files': files}
result['status'] = 'pass' if (not unmeasured and result['authored']['percent'] is not None
                            and result['authored']['percent'] >= floor
                            and result['all']['percent'] >= floor) else 'fail'
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k not in ('files', 'raw_coverage')}, indent=2))
sys.exit(0 if result['status'] == 'pass' else 1)
