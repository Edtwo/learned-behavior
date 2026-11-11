import sys, random, collections, json
sys.path.insert(0,'.')
from sim.run import policy_factory, make_predictor
from sim.bots import BOTS
from engine.run import Run
boss,model,pm=sys.argv[1:4]
for cls in ('bastion','hexweaver','trickster'):
  cnt=collections.Counter(); end=collections.Counter(); tot=0; dmg=0; blk=0; turns=0; ven=0
  for bot in ('greedy','turtle','combo','noisy'):
   for g in range(8):
    seed=91000+g
    run=Run(cls,tier=1,seed=seed,policy_factory=policy_factory(boss,model or None),predictor=make_predictor(pm,seed))
    b=BOTS[bot](random.Random(f"{seed}-bot-{bot}")); n=0
    while not run.over and n<20000:
        n+=1; run.step(b.act(run))
        for e in run.pop_events():
            if e['type']=='intent': cnt[str(e['intent'].get('name'))]+=1
            if e['type']=='damage' and e.get('target')=='player': dmg+=e['hp_lost']
            if e['type'] not in ('damage',): end[e['type']]+=1
  print(cls,dict(cnt.most_common(12)))
  print('   events',dict(end.most_common(25)))
