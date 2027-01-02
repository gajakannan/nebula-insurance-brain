"""Apply the design's written evidence and row rules literally to two small synthetic pages."""
def locate(value, rows, labels=()):
    hits=[i for i,r in enumerate(rows) if value in r]
    if not hits: return 'VALUE_UNLOCATED'
    if len(hits)==1: return f'row {hits[0]}'
    lab=[i for i in hits if any(l in rows[i] for l in labels)]
    return f'row {lab[0]}' if len(lab)==1 else 'unresolved'
sched=['CG 00 01 | 04 13','CG 20 10 | 12 19','CG 20 37 | 12 19','CG 20 10 | 12 19']
print('forms schedule, CG 20 10 printed twice (S0005 AC5: must stay twice)')
locs=[]
for r in sched:
    n,e=r.split(' | '); locs.append((locate(n,sched),locate(e,sched))); print('  ',r,'-> number',locs[-1][0],', edition',locs[-1][1])
print('   rows in:',len(sched),' after "rows with the same evidence location are one row":',len(set(locs)))
dec=['Each Occurrence Limit | $1,000,000','General Aggregate Limit (Other Than Products-Completed Operations) | $2,000,000','Products-Completed Operations Aggregate Limit | $2,000,000']
print('declarations limits with the usual parenthetical')
for f,v,l in (('each_occurrence','$1,000,000',['Each Occurrence']),('general_aggregate','$2,000,000',['General Aggregate']),('products_aggregate','$2,000,000',['Products-Completed Operations','Products/Completed Operations'])): print('  ',f,'->',locate(v,dec,l))
