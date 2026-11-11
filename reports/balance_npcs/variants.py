import sys, json, itertools, collections, random
from multiprocessing import Pool
sys.path.insert(0, r'C:\dev\learned-behavior')
from sim.bots import base as B
from sim.bots import styles as S

def only(npc):
    orig = B.Bot.path_action
    def path_action(self, run):
        legal = {a["choice"] for a in run.legal_actions()}
        if "clearing" in legal and npc not in run.clearing:
            # pretend no clearing: roll no dice, pick draft/forge like default
            saved = self.clearing_rate; self.clearing_rate = 0
            try: return orig(self, run)
            finally: self.clearing_rate = saved
        return orig(self, run)
    B.Bot.path_action = path_action
    oc = B.Bot.clearing_action
    def clearing_action(self, run):
        a = oc(self, run); a["npc"] = npc; 
        a["gift"] = bool(a["gift"]) and run.folk.can_gift(npc, run); return a
    B.Bot.clearing_action = clearing_action

def patch(name):
    if name == "base": return
    if name == "noclear":
        for c in B.Bot.__subclasses__(): c.clearing_rate = 0
        B.Bot.clearing_rate = 0
    elif name == "nohelp": B.Bot.wants_help = lambda self, f, n: False
    elif name == "nogift":
        oc = B.Bot.clearing_action
        def ca(self, run): a = oc(self, run); a["gift"] = False; return a
        B.Bot.clearing_action = ca
    elif name == "allgift":
        B.Bot.gift_above = -1
        for c in B.Bot.__subclasses__(): c.gift_above = -1
    elif name == "rate10":
        for c in B.Bot.__subclasses__() + [B.Bot]: c.clearing_rate = 0.10
    elif name.startswith("only_"): only(name[5:])
    elif name == "healthy":      # only visit when HP above 60% and a draft slot is not empty-needed
        orig = B.Bot.path_action
        def pa(self, run):
            legal = {a["choice"] for a in run.legal_actions()}
            if "clearing" in legal and (run.hp/run.max_hp < 0.6 or len(run.deck) < run.max_slots):
                saved = self.clearing_rate; self.clearing_rate = 0
                try: return orig(self, run)
                finally: self.clearing_rate = saved
            return orig(self, run)
        B.Bot.path_action = pa

def smart():
    orig = B.Bot.path_action
    def pa(self, run):
        legal = {a["choice"] for a in run.legal_actions()}
        if "clearing" in legal and (run.hp/run.max_hp < 0.6 or len(run.deck) < run.max_slots):
            saved = self.clearing_rate; self.clearing_rate = 0
            try: return orig(self, run)
            finally: self.clearing_rate = saved
        return orig(self, run)
    B.Bot.path_action = pa
    B.Bot.npc_pref = ("crow","apprentice","lamplighter","beekeeper")
    for c in B.Bot.__subclasses__(): c.npc_pref = B.Bot.npc_pref

def nums(kind):
    from engine.npcs import npc_defs
    d = npc_defs()
    if kind in ("gifts","all"):
        d["lamplighter"]["gift"]["amount"] = 4; d["apprentice"]["gift"]["amount"] = 5; d["crow"]["gift"]["amount"] = 2
    if kind in ("helps","all"):
        d["apprentice"]["help"]["amount"] = 15; d["beekeeper"]["visit_heal"] = 12
        d["beekeeper"]["perk"]["amount"] = 12

def init(name):
    for part in name.split("+"):
        if part == "smart": smart()
        elif part.startswith("n_"): nums(part[2:])
        else: patch(part)

def job(a):
    from sim.run import play_game
    c, t, b, seed = a
    r = play_game(c, t, b, seed, False, "neural", "models/mnemos_cp4.zip", "ghost", True)
    s = r.get("summary")
    return None if s is None else (c, t, b, s["won"], s["folk"]["visits"], s["folk"]["gifts"], sum(s["folk"]["helps_used"].values()), json.dumps(s["folk"]["rapport"]), s["rounds_cleared"])

if __name__ == "__main__":
    name, games = sys.argv[1], int(sys.argv[2])
    combos = [(c, t, b, 41000 + i) for c in ("bastion","hexweaver","trickster") for t in (0,1)
              for b in ("greedy","healer","combo","adaptive","noisy","turtle") for i in range(games)]
    with Pool(8, initializer=init, initargs=(name,)) as p:
        res = [r for r in p.map(job, combos, chunksize=50) if r]
    json.dump(res, open(f"var_{name}.json", "w"))
    n = len(res); w = sum(r[3] for r in res)
    byc = collections.defaultdict(list)
    for r in res: byc[r[0]].append(r[3])
    print(name, n, "win", round(w/n,4), {k: round(sum(v)/len(v),4) for k, v in byc.items()},
          "visits/run", round(sum(r[4] for r in res)/n,3), "helps/run", round(sum(r[6] for r in res)/n,3))
