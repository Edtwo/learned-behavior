import os,json,glob,collections
exec(open('analyze.py').read().split("print(len(on)")[0])
import statistics as S
def mean(x): x=list(x); return round(sum(x)/len(x),4) if x else None
nr=lambda rows:[s for s in rows if s['bot']!='random']
# path shares
def shares(rows,label):
    c=collections.Counter(); 
    for s in rows:
        for p in s['paths']: c['skip' if p.get('skipped') else p['choice']]+=1
    t=sum(c.values()); print(label,{k:round(v/t,3) for k,v in c.items()},t)
shares(nr(on),'ON  (no random)'); shares(nr(off),'OFF (no random)')
# per bot
for b in sorted({s['bot'] for s in on}):
    shares([s for s in on if s['bot']==b],'ON '+b)
# clearing choice rate among path choices where clearing was available: we dont know availability; approximate = clearing/all
# folk stats
for nm,rows in (('ALL',nr(on)),):
    v=[s for s in rows if s['folk']['visits']>0]
    print('runs with >=1 visit',len(v)/len(rows),'win',mean(s['won'] for s in v),'win no visit',mean(s['won'] for s in rows if s['folk']['visits']==0))
    print('visits/run',mean(s['folk']['visits'] for s in rows),'gifts/visit',sum(s['folk']['gifts'] for s in rows)/max(1,sum(s['folk']['visits'] for s in rows)))
# by-bot: ON vs OFF winrate paired by seed
offd={(s['class'],s['tier'],s['bot'],s['seed']):s for s in off}
# note seeds: check keys unique
print(len(offd))
