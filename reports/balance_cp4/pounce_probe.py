"""Read-only probe: per-class Pounce damage, usage, share of damage (writes only under reports/balance_cp4/)."""
import sys, json, random, collections
sys.path.insert(0, '.')
from sim.run import policy_factory, make_predictor
from sim.bots import BOTS
from engine.run import Run
boss, model, pm, games, seed0 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
tiers=[0,1,2]
S=lambda: collections.defaultdict(lambda: collections.defaultdict(float))
st=S(); intents=S()
for cls in ('bastion','hexweaver','trickster'):
  for tier in tiers:
    for bot in ('random','greedy','turtle','healer','combo','adaptive','noisy'):
      for g in range(games):
        seed=seed0+g
        run=Run(cls,tier=tier,seed=seed,policy_factory=policy_factory(boss,model or None),predictor=make_predictor(pm,seed))
        b=BOTS[bot](random.Random(f"{seed}-bot-{bot}"))
        n=0
        while not run.over and n<20000:
            n+=1; run.step(b.act(run)); ev=run.pop_events()
            pend=None
            for e in ev:
                if e['type']=='kairos':
                    d=st[cls]; d['att']+=1; d['hit']+=e['hit']; d['pred_'+e['prediction']]+=1
                    pend=e if e['hit'] else None
                    d['by_'+e['prediction']+'_att']+=1; d['by_'+e['prediction']+'_hit']+=e['hit']
                    st[cls]['_pend']=1 if e['hit'] else 0
                elif e['type']=='damage' and e.get('target')=='player':
                    d=st[cls]
                    d['dmg_events']+=1; d['dmg_total']+=e['amount']; d['hp_lost_total']+=e['hp_lost']
                    if pend is not None:
                        d['pounce_dmg']+=e['amount']; d['pounce_hp']+=e['hp_lost']; d['pounce_n']+=1
                        d['pounce_max']=max(d['pounce_max'],e['amount']); pend=None
                    else:
                        d['other_n']+=1; d['other_dmg']+=e['amount']; d['other_max']=max(d['other_max'],e['amount'])
            if run.phase=='fight' or True:
                pass
        s=run.summary(); d=st[cls]; d['runs']+=1; d['fights']+=s.get('fights_played',0) or 0
out={c:dict(v) for c,v in st.items()}
json.dump(out,open(sys.argv[6],'w'),indent=1)
for c,d in out.items():
    print(c,{k:round(v,2) for k,v in d.items() if not k.startswith('_')})
