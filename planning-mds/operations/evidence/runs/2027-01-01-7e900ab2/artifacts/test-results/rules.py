"""Plan-time model of the reworked F0015 location rules (R8, R9). Not product code."""
import re, unicodedata
def norm(s): return ' '.join(unicodedata.normalize('NFC', s).split()).casefold()
def occurrences(value, unit):
    v, u = norm(value), norm(unit)
    return [m.start() for m in re.finditer(re.escape(v), u)
            if not re.search(r'(\w|\d[.,])$', u[:m.start()]) and not re.match(r'\w|[.,]\d', u[m.end():])]
def owner(unit, pos, labels):
    u = norm(unit); masked = re.sub(r'\([^)]*\)', lambda m: ' ' * len(m[0]), u)
    hits = [(m.end(), f) for f, ls in labels.items() for l in ls for m in re.finditer(re.escape(norm(l)), masked[:pos])]
    return max(hits)[1] if hits else None
def scalar(field, value, units, labels):
    hits = [(i, p) for i, u in enumerate(units) for p in occurrences(value, u)]
    if not hits: return 'VALUE_UNLOCATED'
    if len(hits) == 1: return hits[0][0]
    mine = [h for h in hits if owner(units[h[0]], h[1], labels) == field]
    return mine[0][0] if len(mine) == 1 else 'unresolved'
def rows(returned, units):
    used, out = set(), []
    for row in returned:
        vals = [v for v in row if v]
        if any(not any(occurrences(v, u) for u in units) for v in vals): out.append('VALUE_UNLOCATED'); continue
        full = [i for i, u in enumerate(units) if all(occurrences(v, u) for v in vals)]
        free = [i for i in full if i not in used]
        if free: used.add(free[0]); out.append(free[0])
        else: out.append('VALUE_UNLOCATED' if full else 'unresolved')
    return out
L = {'each_occurrence': ['Each Occurrence'], 'general_aggregate': ['General Aggregate'],
     'products_aggregate': ['Products-Completed Operations', 'Products/Completed Operations']}
S = ['CG 00 01 | 04 13', 'CG 20 10 | 12 19', 'CG 20 37 | 12 19', 'CG 20 10 | 12 19']
sp = lambda s: tuple(s.split(' | '))
D = ['Each Occurrence Limit | $1,000,000', 'Personal and Advertising Injury Limit | $1,000,000',
     'General Aggregate Limit (Other Than Products-Completed Operations) | $2,000,000',
     'Products-Completed Operations Aggregate Limit | $2,000,000']
one = ['Each Occurrence $2,000,000 General Aggregate $2,000,000']
bare = ['General Aggregate Limit Other Than Products-Completed Operations | $2,000,000', D[3]]
T = [('form printed twice stays twice', rows([sp(s) for s in S], S), [0, 1, 2, 3]),
     ('shared edition located through its row', rows([sp(S[2])], S), [2]),
     ('model repeats a form printed once', rows([sp(S[0])] * 2, S), [0, 'VALUE_UNLOCATED']),
     ('edition paired with the wrong form', rows([('CG 00 01', '12 19')], S), ['unresolved']),
     ('invented form', rows([('CG 99 99', None)], S), ['VALUE_UNLOCATED']),
     ('each occurrence', scalar('each_occurrence', '$1,000,000', D, L), 0),
     ('general aggregate', scalar('general_aggregate', '$2,000,000', D, L), 2),
     ('products aggregate with parenthetical', scalar('products_aggregate', '$2,000,000', D, L), 3),
     ('no parentheses: ambiguous, never wrong', scalar('products_aggregate', '$2,000,000', bare, L), 'unresolved'),
     ('two limits on one line', len([p for p in occurrences('$2,000,000', one[0]) if owner(one[0], p, L) == 'each_occurrence']), 1),
     ('inside a larger cell', scalar('each_occurrence', '$1,000,000', ['Limit | $1,000,000 per occurrence'], L), 0),
     ('digits inside a longer number', scalar('each_occurrence', '1,000,000', ['Limit | $11,000,000', 'x | $1,000,000,000'], L), 'VALUE_UNLOCATED'),
     ('case and spacing differ', scalar('t', 'claims-made', ['Basis:  CLAIMS-MADE'], {}), 0)]
bad = 0
for name, got, want in T: bad += got != want; print('ok  ' if got == want else 'FAIL', name, '->', got)
raise SystemExit(bad)
