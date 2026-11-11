import os,json,glob,collections
exec(open('analyze.py').read().split("print(len(on)")[0])
rows=[s for s in on if s['bot']!='random']
wins=[s for s in rows if s['won']]
print('runs',len(rows),'wins',len(wins))
met=collections.Counter(); metw=collections.Counter(); r3=collections.Counter()
for s in rows:
    for n,r in s['folk']['rapport'].items(): met[n]+=1; r3[(n,r)]+=1
for s in wins:
    for n in s['folk']['rapport']: metw[n]+=1
print('met share of runs',{n:round(c/len(rows),3) for n,c in met.items()})
print('share of winning runs',{n:round(c/len(wins),3) for n,c in metw.items()}, 'any friend',round(sum(1 for s in wins if s['folk']['rapport'])/len(wins),3))
print('rapport dist',dict(r3))
# win rate by friend met (confounded)
for n in met:
    a=[s['won'] for s in rows if n in s['folk']['rapport']]; print(n,'winrate with',round(sum(a)/len(a),3),len(a))
# help usage: per run, per fight. A help is "available" in a fight if rapport>=2 at fight start. approximate with fight-level: for each fight, helps_used; compute per-run uses vs capacity
use=collections.Counter(); cap=collections.Counter(); usedruns=collections.Counter(); elig=collections.Counter()
for s in rows:
    f=s['folk']; log=f['log']
    for n,r in f['rapport'].items():
        ev=[e for e in log if e.get('npc')==n and e['event']=='visit']
        # round when rapport first reached >=2 (help usable from next fight = same round index after path)
        r2=[e['round'] for e in ev if e['rapport']>=2]; r3r=[e['round'] for e in ev if e['rapport']>=3]
        if not r2: continue
        elig[n]+=1
        used=[e for e in log if e['event']=='help' and e['npc']==n]
        if used: usedruns[n]+=1
        last=max(f2['round'] for f2 in s['fights']) 
        start=r2[0]+1
        # fights available: rounds start..last
        nf=max(0,last-start+1)
        cap[n]+= (1 if r3r==[] else 0) *1 + 0  # placeholder
        use[n]+=len(used)
print('runs with rapport>=2',dict(elig)); print('of which used help at least once',{n:round(usedruns[n]/elig[n],3) for n in elig}); print('helps used total/ per eligible run',{n:round(use[n]/elig[n],2) for n in elig})
r3run=collections.Counter(); r3use=collections.Counter(); r3fights=collections.Counter(); r3used_fights=collections.Counter()
for s in rows:
    f=s['folk']; ev=f['log']
    for n,r in f['rapport'].items():
        if r>=3:
            rr=[e['round'] for e in ev if e.get('npc')==n and e['event']=='visit' and e['rapport']>=3][0]
            for fi in s['fights']:
                if fi['round']>rr:
                    r3fights[n]+=1; r3used_fights[n]+= n in fi['helps_used']
print('rapport3: fights available',dict(r3fights),'fight usage rate',{n:round(r3used_fights[n]/r3fights[n],3) for n in r3fights})
# visit timing: hp at visit and what path displaced? hp_pct in paths
hp=[p['hp_pct'] for s in rows for p in s['paths'] if p['choice']=='clearing']
import statistics as st
print('hp_pct at clearing choice mean',round(st.mean(hp),3),'n',len(hp), 'share <0.5',round(sum(h<0.5 for h in hp)/len(hp),3))
hpo=[p['hp_pct'] for s in rows for p in s['paths'] if p['choice'] in('draft','forge')]
print('hp at draft/forge mean',round(st.mean(hpo),3))
# gifts cost
gi=collections.Counter(); vi=collections.Counter()
for s in rows:
    for e in s['folk']['log']:
        if e['event']=='visit': vi[e['npc']]+=1; gi[e['npc']]+=e['gift']
print('visits',dict(vi),'gift share',{n:round(gi[n]/vi[n],2) for n in vi})
# round of visits
rd=collections.Counter(p['round'] for s in rows for p in s['paths'] if p['choice']=='clearing'); print('clearing by round',sorted(rd.items()))
# clearing availability proxy: fraction of non-relic path decisions by round
tot=collections.Counter(p['round'] for s in rows for p in s['paths'] if p['choice']!='relic')
print('clearing share of non-relic path decisions',round(sum(rd.values())/sum(tot.values()),3))
# per class win and per class-vs-off
