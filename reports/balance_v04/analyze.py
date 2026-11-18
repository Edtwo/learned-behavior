import json,glob,collections,sys
d=sys.argv[1]
b=collections.defaultdict(lambda:[0,0]); kinds=collections.Counter(); wins=0; n=0
card=collections.Counter(); rel=collections.Counter(); nodew=collections.Counter()
for f in glob.glob(d+'/*.jsonl'):
  for l in open(f):
    s=json.loads(l); n+=1
    for p in s['paths']:
      if p.get('beast'):
        t=s['tier']; b[(p['beast'],t)][1]+=1; b[(p['beast'],t)][0]+=p.get('result')!='loss'
    if s['won']:
      wins+=1
      for c in set(s['final_deck']): card[c]+=1
      for r in set(s['relics']): rel[r]+=1
      for k in set(p.get('kind') for p in s['paths']): nodew[k]+=1
print('runs',n,'wins',wins)
for k,(a,m) in sorted(b.items()): print(k,m,round(a/m,2))
print('cards',[(k,round(v/wins,2)) for k,v in card.most_common(8)])
print('relics',[(k,round(v/wins,2)) for k,v in rel.most_common()])
print('node kinds in wins',[(k,round(v/wins,2)) for k,v in nodew.most_common()])
