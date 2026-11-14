import os
import json,glob,collections,sys
import pandas as pd
def load(d):
    rows=[]
    for f in glob.glob(d+'/*.jsonl'):
        for l in open(f):
            s=json.loads(l); s['bot']=os.path.basename(f).split('_')[2]; rows.append(s)
    return rows
on=load('logs_on'); off=load('logs_off')
print(len(on),len(off)); print([k for k in on[0] if k not in('fights',)]); print(on[0].get('folk')); print(on[0]['paths'][:3])
def wr(rows,key=lambda s:s['class']):
    d=collections.defaultdict(list)
    for s in rows: d[key(s)].append(s['won'])
    return {k:(round(sum(v)/len(v),4),len(v)) for k,v in sorted(d.items())}
for nm,k in [('all',lambda s:'all'),('class',lambda s:s['class']),('tier',lambda s:s['tier']),('bot',lambda s:s['bot']),('class/tier',lambda s:(s['class'],s['tier']))]:
    print(nm,'ON ',wr(on,k)); print(nm,'OFF',wr(off,k))
