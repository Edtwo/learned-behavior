p=r'C:\dev\learned-behavior\reports\balance_npcs\variants.py'
s=open(p).read()
new='''def smart():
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
        else: patch(part)'''
s=s.replace("def init(name): patch(name)",new)
open(p,'w').write(s)
