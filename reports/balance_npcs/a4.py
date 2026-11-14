import os,json,glob,collections
exec(open('analyze.py').read().split("print(len(on)")[0])
def m(x): x=list(x); return round(sum(x)/len(x),3)
for lab,rows in (('ON',on),('OFF',off)):
    r=[s for s in rows if s['bot']!='random']
    print(lab,'drafts picked/run',m(sum(1 for d in s['drafts'] if d.get('picked')) for s in r),'forges/run',m(sum(1 for p in s['paths'] if p['choice']=='forge') for s in r),'sanctum/run',m(sum(1 for p in s['paths'] if p['choice']=='sanctum') for s in r),'upgraded cards',m(sum(c.endswith('+') for c in s['final_deck']) for s in r),'deck',m(len(s['final_deck']) for s in r),'rounds',m(s['rounds_cleared'] for s in r))
# ON: win by first-visit round, among those who visited
rows=[s for s in on if s['bot']!='random']
d=collections.defaultdict(list)
for s in rows:
    v=[p['round'] for p in s['paths'] if p['choice']=='clearing']
    d[v[0] if v else 0].append(s['won'])
print('winrate by first-visit round (0=never)',{k:(m(v),len(v)) for k,v in sorted(d.items())})
# class win rate on/off excluding random, per class
for c in ('bastion','hexweaver','trickster'):
    a=[s['won'] for s in rows if s['class']==c]; b=[s['won'] for s in off if s['class']==c and s['bot']!='random']
    print(c,'ON',m(a),'OFF',m(b),'delta',round(m(a)-m(b),3))
# per-bot per-class delta ON-OFF
