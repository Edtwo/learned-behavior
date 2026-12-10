"""Classes v2 (A-054, design/CLASSES_V2.md): re-sorts engine/data/cards.json around the three class mechanics.

Run once:  python design/tools/classes_v2_cards.py
It rewrites some existing cards (new mechanic, same id so saves and logs keep working), adds new cards, moves
generic cards to the shared pool and RETIRES cards that blurred the classes (owner "retired": never offered in a
draft, but still loadable, so old runs, events and keepsakes that name them still work). Running it twice is safe.
"""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "engine" / "data" / "cards.json"


# --- effect helpers --------------------------------------------------------------------------------------------
def D(n, hits=1, **kw):
    e = {"op": "damage", "amount": n, **kw}
    if hits != 1:
        e["hits"] = hits
    return e
def B(n, **kw): return {"op": "block", "amount": n, **kw}
def A(status, n): return {"op": "apply", "status": status, "amount": n}
def G(n, **kw): return {"op": "grit", "amount": n, **kw}
def SG(n, effects, all_=False):
    e = {"op": "spend_grit", "amount": n, "effects": effects}
    if all_:
        e["all"] = True
    return e
def F(n, **kw): return {"op": "fletch", "amount": n, **kw}
def AIM(n): return {"op": "aim", "amount": n}
def DRAW(n): return {"op": "draw", "amount": n}
def HEAL(n): return {"op": "heal", "amount": n}
def PW(pid, hook, effects, filt=None):
    e = {"op": "power", "id": pid, "hook": hook, "effects": effects}
    if filt:
        e["filter"] = filt
    return e


def card(cid, name, owner, type_, rarity, cost, tag, effects, text, p_effects=None, p_text=None, *, p_cost=None,
         keywords=(), arrows=0, act_only=True, starter=False):
    d = {"id": cid, "name": name, "owner": owner, "type": type_, "rarity": rarity, "cost": cost, "tag": tag}
    if starter:
        d["starter"] = True
    if keywords:
        d["keywords"] = list(keywords)
    if arrows:
        d["arrows"] = arrows
    d["effects"] = effects
    d["text"] = text
    plus = {}
    if p_cost is not None:
        plus["cost"] = p_cost
    if p_effects is not None:
        plus["effects"] = p_effects
    plus["text"] = p_text or text
    d["plus"] = plus
    if act_only:
        d["act_only"] = True
    return d


W, H, T = "bastion", "hexweaver", "trickster"

# ================================================================================================================
# Rewritten cards (same id). act_only is copied from the old card, so the core set (used by training) stays core.
# ================================================================================================================
REWRITE = [
    # ---------------- Woodcutter: Grit ----------------
    card("answer_in_kind", "Answer the Axe", W, "strike", "common", 1, "attack",
         [D(6), SG(2, [D(5)])], "Deal 6. Spend 2 Grit: deal 5 more.",
         [D(8), SG(2, [D(7)])], "Deal 8. Spend 2 Grit: deal 7 more.", starter=True),
    card("stand_unbroken", "Rooted Like Oak", W, "technique", "common", 1, "defend",
         [B(8), G(1)], "Gain 8 Block. Gain 1 Grit.", [B(11), G(1)], "Gain 11 Block. Gain 1 Grit."),
    card("reprisal", "Settle the Score", W, "strike", "uncommon", 2, "attack",
         [D(8), SG(3, [D(10)])], "Deal 8. Spend 3 Grit: deal 10 more.",
         [D(10), SG(3, [D(13)])], "Deal 10. Spend 3 Grit: deal 13 more."),
    card("old_oak_falls", "The Old Oak Falls", W, "strike", "rare", 2, "attack",
         [SG(1, [D(0, scale={"per": "grit_spent", "amount": 4})], all_=True)],
         "Spend all your Grit: deal 4 for each.",
         [SG(1, [D(0, scale={"per": "grit_spent", "amount": 5})], all_=True)],
         "Spend all your Grit: deal 5 for each."),
    card("grit_your_teeth", "Grit Your Teeth", W, "strike", "common", 1, "attack",
         [D(7), G(1)], "Deal 7. Gain 1 Grit.", [D(10), G(1)], "Deal 10. Gain 1 Grit."),
    card("old_anger", "Old Anger", W, "technique", "uncommon", 1, "setup",
         [{"op": "lose_hp", "amount": 3}, G(3)], "Lose 3 HP. Gain 3 Grit.",
         [{"op": "lose_hp", "amount": 3}, G(4)], "Lose 3 HP. Gain 4 Grit."),
    card("rage_of_the_woods", "Rage of the Woods", W, "technique", "rare", 1, "setup",
         [G(0, scale={"per": "grit", "amount": 1})], "Consume. Double your Grit.", p_cost=0, keywords=["consume"]),
    card("deep_roots", "Deep Roots", W, "ritual", "uncommon", 2, "setup",
         [PW("deep_roots", "turn_start", [B(0, scale={"per": "grit", "amount": 1})])],
         "Ritual. At the start of your turn, gain 1 Block for each Grit.", p_cost=1),
    card("toughen_up", "Toughen Up", W, "technique", "uncommon", 1, "defend",
         [B(5, scale={"per": "grit", "amount": 2, "cap": 20})], "Gain 5 Block, +2 for each Grit (at most +20).",
         [B(8, scale={"per": "grit", "amount": 2, "cap": 20})], "Gain 8 Block, +2 for each Grit (at most +20)."),

    # ---------------- Hedge Witch: Brews ----------------
    card("festering_mark", "Simmering Hex", H, "technique", "uncommon", 1, "setup",
         [A("exposed", 1), A("venom", 3)], "Brew. Apply Torn 1 and 3 Poison.",
         [A("exposed", 1), A("venom", 5)], "Brew. Apply Torn 1 and 5 Poison.", keywords=["brew"]),
    card("crescendo", "Bitter Harvest", H, "strike", "rare", 2, "setup",
         [D(14, per_enemy_status=5)], "Brew. Deal 14, +5 for each different status on your foe.",
         [D(19, per_enemy_status=6)], "Brew. Deal 19, +6 for each different status on your foe.", keywords=["brew"]),
    card("hemlock", "Hemlock", H, "technique", "uncommon", 2, "setup",
         [A("venom", 10)], "Brew. Apply 10 Poison.", [A("venom", 14)], "Brew. Apply 14 Poison.", keywords=["brew"]),
    card("poison_garden", "The Poison Garden", H, "technique", "rare", 2, "setup",
         [A("venom", 12), A("exposed", 2), A("sapped", 2)], "Brew. Apply 12 Poison, Torn 2 and Weary 2.",
         [A("venom", 16), A("exposed", 2), A("sapped", 2)], "Brew. Apply 16 Poison, Torn 2 and Weary 2.",
         keywords=["brew"]),
    card("bitter_brew", "Bitter Brew", H, "technique", "common", 1, "setup",
         [A("venom", 4), DRAW(1)], "Brew. Apply 4 Poison. Draw 1 card.",
         [A("venom", 6), DRAW(1)], "Brew. Apply 6 Poison. Draw 1 card.", keywords=["brew"]),
    card("thicken_the_brew", "Thicken the Brew", H, "technique", "uncommon", 1, "setup",
         [A("exposed", 2), A("sapped", 2), DRAW(1)], "Brew. Apply Torn 2 and Weary 2. Draw 1 card.",
         [A("exposed", 3), A("sapped", 3), DRAW(1)], "Brew. Apply Torn 3 and Weary 3. Draw 1 card.", keywords=["brew"]),
    card("brewing_storm", "Brewing Storm", H, "strike", "uncommon", 2, "setup",
         [D(6, hits=3)], "Brew. Deal 6, three times.", [D(8, hits=3)], "Brew. Deal 8, three times.", keywords=["brew"]),
    card("grandmothers_remedy", "Grandmother's Remedy", H, "technique", "rare", 2, "heal",
         [HEAL(12), A("venom", 4)], "Brew. Consume. Heal 12. Apply 4 Poison.",
         [HEAL(16), A("venom", 5)], "Brew. Consume. Heal 16. Apply 5 Poison.", keywords=["brew", "consume"]),
    card("witchs_cauldron", "Witch's Cauldron", H, "ritual", "rare", 1, "setup",
         [PW("witchs_cauldron", "brew_done", [A("venom", 2)])],
         "Ritual. Whenever a Brew goes off, apply 2 Poison.", p_cost=0),

    # ---------------- Huntsman: Shots, Arrows, Aim ----------------
    card("quick_cut", "Loose an Arrow", T, "strike", "common", 1, "attack",
         [D(7)], "Shot. Deal 7.", [D(10)], "Shot. Deal 10.", arrows=1, starter=True),
    card("exploit_the_gap", "While It Stumbles", T, "strike", "uncommon", 2, "attack",
         [D(10, staggered_mult=3)], "Shot. Deal 10. Triple damage if your foe is Startled.",
         [D(13, staggered_mult=3)], "Shot. Deal 13. Triple damage if your foe is Startled.", arrows=1),
    card("thousand_cuts", "Volley", T, "strike", "uncommon", 1, "attack",
         [D(3, hits=4)], "Shot. Deal 3, four times.", [D(4, hits=4)], "Shot. Deal 4, four times.", arrows=1),
    card("sleight_of_hand", "Nock", T, "technique", "common", 0, "setup",
         [AIM(2), DRAW(1)], "Gain 2 Aim. Draw 1 card.", [AIM(3), DRAW(1)], "Gain 3 Aim. Draw 1 card."),
    card("right_between_the_eyes", "Right Between the Eyes", T, "strike", "rare", 2, "attack",
         [D(14)], "Shot. Keep. Deal 14.", [D(19)], "Shot. Keep. Deal 19.", keywords=["keep"], arrows=1),
    card("trick_shot", "Trick Shot", T, "strike", "uncommon", 1, "attack",
         [D(8), {"op": "draw", "amount": 2, "if": {"enemy_has": "staggered"}}],
         "Shot. Deal 8. If your foe is Startled, draw 2 cards.",
         [D(11), {"op": "draw", "amount": 2, "if": {"enemy_has": "staggered"}}],
         "Shot. Deal 11. If your foe is Startled, draw 2 cards.", arrows=1),
    card("stone_rain", "Rain of Arrows", T, "strike", "uncommon", 2, "attack",
         [D(4, hits=5)], "Shot (2 Arrows). Deal 4, five times.", [D(5, hits=5)], "Shot (2 Arrows). Deal 5, five times.",
         arrows=2),
    card("the_sling", "Fletcher's Knife", T, "ritual", "uncommon", 1, "setup",
         [PW("the_sling", "turn_start", [F(1)])], "Ritual. At the start of your turn, gain 1 Arrow.", p_cost=0),
    card("pebble_storm", "Gather Feathers", T, "technique", "uncommon", 1, "setup",
         [F(4)], "Gain 4 Arrows.", [F(4), DRAW(1)], "Gain 4 Arrows. Draw 1 card."),
    card("avalanche_of_pebbles", "Fletch by Firelight", T, "technique", "rare", "X", "setup",
         [F(1, x="amount", x_plus=1)], "Spend all your Energy. Gain that many Arrows +1, and as much Aim.",
         [F(1, x="amount", x_plus=2)], "Spend all your Energy. Gain that many Arrows +2, and as much Aim."),
    card("pebble_pouch", "Hunter's Rhythm", T, "ritual", "uncommon", 1, "setup",
         [PW("pebble_pouch", "card_played", [DRAW(1)], {"shot": True})],
         "Ritual. Whenever you play a Shot, draw 1 card.", p_cost=0),
    card("stone_toss", "Fletch", T, "technique", "common", 1, "setup",
         [F(2), DRAW(1)], "Gain 2 Arrows. Draw 1 card.", [F(3), DRAW(1)], "Gain 3 Arrows. Draw 1 card."),
]
# Fletch by Firelight also gives Aim equal to the Arrows (an X card: the "aim" op scales with the Energy spent)
for c in REWRITE:
    if c["id"] == "avalanche_of_pebbles":
        c["effects"].append({"op": "aim", "amount": 1, "x": "amount", "x_plus": 1})
        c["plus"]["effects"].append({"op": "aim", "amount": 1, "x": "amount", "x_plus": 2})

# ================================================================================================================
# New cards
# ================================================================================================================
NEW = [
    # ---------------- Woodcutter ----------------
    card("hack_and_hew", "Hack and Hew", W, "strike", "common", 1, "attack",
         [D(5), SG(1, [D(5)])], "Deal 5. Spend 1 Grit: deal 5 more.",
         [D(7), SG(1, [D(7)])], "Deal 7. Spend 1 Grit: deal 7 more."),
    card("bear_the_blow", "Bear the Blow", W, "technique", "common", 1, "defend",
         [B(7), G(1)], "Gain 7 Block. Gain 1 Grit.", [B(10), G(1)], "Gain 10 Block. Gain 1 Grit."),
    card("woodcutters_shout", "Woodcutter's Shout", W, "technique", "uncommon", 1, "setup",
         [G(3), DRAW(1)], "Gain 3 Grit. Draw 1 card.", [G(4), DRAW(1)], "Gain 4 Grit. Draw 1 card."),
    card("cleave_the_stump", "Cleave the Stump", W, "strike", "uncommon", 2, "attack",
         [D(10), SG(3, [D(10)])], "Deal 10. Spend 3 Grit: deal 10 more.",
         [D(13), SG(3, [D(13)])], "Deal 13. Spend 3 Grit: deal 13 more."),
    card("grit_and_bark", "Grit and Bark", W, "technique", "uncommon", 1, "defend",
         [SG(2, [B(12)]), B(4)], "Gain 4 Block. Spend 2 Grit: gain 12 more.",
         [SG(2, [B(15)]), B(6)], "Gain 6 Block. Spend 2 Grit: gain 15 more."),
    card("iron_will", "Iron Will", W, "ritual", "rare", 1, "setup",
         [PW("iron_will", "grit_gain", [B(2)])], "Ritual. Whenever you gain Grit, gain 2 Block.",
         [PW("iron_will", "grit_gain", [B(3)])], "Ritual. Whenever you gain Grit, gain 3 Block."),
    card("unstoppable", "Unstoppable", W, "strike", "rare", 2, "attack",
         [SG(5, [B(20), D(20)])], "Spend 5 Grit: gain 20 Block and deal 20.",
         [SG(5, [B(26), D(26)])], "Spend 5 Grit: gain 26 Block and deal 26."),
    card("second_chop", "Second Chop", W, "strike", "common", 0, "attack",
         [SG(1, [D(6)])], "Spend 1 Grit: deal 6.", [SG(1, [D(9)])], "Spend 1 Grit: deal 9."),
    card("scarred_bark", "Scarred Bark", W, "ritual", "uncommon", 1, "setup",
         [PW("scarred_bark", "turn_start", [G(1)])], "Ritual. At the start of your turn, gain 1 Grit.", p_cost=0),
    card("stand_your_ground", "Stand Your Ground", W, "technique", "uncommon", 2, "defend",
         [B(12), B(6, **{"if": {"grit_at_least": 5}})], "Gain 12 Block. If you have 5+ Grit, gain 6 more.",
         [B(15), B(8, **{"if": {"grit_at_least": 5}})], "Gain 15 Block. If you have 5+ Grit, gain 8 more."),

    # ---------------- Hedge Witch ----------------
    card("bubbling_kettle", "Bubbling Kettle", H, "strike", "common", 1, "setup",
         [D(6), A("venom", 1)], "Brew. Deal 6. Apply 1 Poison.",
         [D(9), A("venom", 2)], "Brew. Deal 9. Apply 2 Poison.", keywords=["brew"], act_only=False, starter=True),
    card("stir_the_pot", "Stir the Pot", H, "technique", "common", 0, "setup",
         [DRAW(1), B(4, **{"if": {"brewing_at_least": 1}})], "Draw 1 card. If a Brew is brewing, gain 4 Block.",
         [DRAW(1), B(7, **{"if": {"brewing_at_least": 1}})], "Draw 1 card. If a Brew is brewing, gain 7 Block."),
    card("boiling_point", "Boiling Point", H, "strike", "uncommon", 1, "attack",
         [D(4, scale={"per": "brewing", "amount": 4})], "Deal 4, +4 for each Brew brewing.",
         [D(6, scale={"per": "brewing", "amount": 5})], "Deal 6, +5 for each Brew brewing."),
    card("warding_stew", "Warding Stew", H, "technique", "common", 1, "defend",
         [B(12)], "Brew. Gain 12 Block.", [B(16)], "Brew. Gain 16 Block.", keywords=["brew"]),
    card("moonlit_brew", "Moonlit Brew", H, "strike", "rare", 2, "setup",
         [D(24)], "Brew. Deal 24.", [D(32)], "Brew. Deal 32.", keywords=["brew"]),
    card("copper_kettle", "Copper Kettle", H, "ritual", "rare", 2, "setup",
         [PW("copper_kettle", "brew_done", [DRAW(1)])], "Ritual. Whenever a Brew goes off, draw 1 card.", p_cost=1),
    card("grandmothers_soup", "Grandmother's Soup", H, "technique", "uncommon", 1, "heal",
         [HEAL(7), B(6)], "Brew. Heal 7. Gain 6 Block.", [HEAL(9), B(8)], "Brew. Heal 9. Gain 8 Block.",
         keywords=["brew"]),
    card("bubble_and_spit", "Bubble and Spit", H, "strike", "common", 1, "setup",
         [D(9), A("sapped", 1)], "Brew. Deal 9. Apply Weary 1.", [D(12), A("sapped", 2)], "Brew. Deal 12. Apply Weary 2.",
         keywords=["brew"]),
    card("quick_hex", "Quick Hex", H, "technique", "common", 0, "setup",
         [A("venom", 1), DRAW(1)], "Apply 1 Poison. Draw 1 card.", [A("venom", 2), DRAW(1)], "Apply 2 Poison. Draw 1 card."),

    # ---------------- Huntsman ----------------
    card("fletch_arrows", "Fletch Arrows", T, "technique", "common", 1, "setup",
         [F(3), DRAW(1)], "Gain 3 Arrows. Draw 1 card.", [F(4), DRAW(1)], "Gain 4 Arrows. Draw 1 card.", act_only=False),
    card("take_aim", "Take Aim", T, "technique", "common", 1, "setup",
         [AIM(5)], "Gain 5 Aim.", [AIM(7)], "Gain 7 Aim."),
    card("hold_your_breath", "Hold Your Breath", T, "technique", "uncommon", 1, "defend",
         [AIM(3), B(6)], "Gain 3 Aim. Gain 6 Block.", [AIM(4), B(8)], "Gain 4 Aim. Gain 8 Block."),
    card("piercing_shot", "Piercing Shot", T, "strike", "uncommon", 2, "attack",
         [{"op": "remove_enemy_block"}, D(14)], "Shot. Break your foe's Block. Deal 14.",
         [{"op": "remove_enemy_block"}, D(18)], "Shot. Break your foe's Block. Deal 18.", arrows=1),
    card("two_arrows", "Two Arrows at Once", T, "strike", "uncommon", 1, "attack",
         [D(7, hits=2)], "Shot (2 Arrows). Deal 7, twice.", [D(9, hits=2)], "Shot (2 Arrows). Deal 9, twice.", arrows=2),
    card("hunters_mark", "Hunter's Mark", T, "technique", "uncommon", 1, "setup",
         [A("exposed", 2), AIM(2)], "Apply Torn 2. Gain 2 Aim.", [A("exposed", 2), AIM(4)], "Apply Torn 2. Gain 4 Aim."),
    card("from_the_treeline", "From the Treeline", T, "strike", "common", 1, "attack",
         [D(6), B(5)], "Shot. Deal 6. Gain 5 Block.", [D(8), B(7)], "Shot. Deal 8. Gain 7 Block.", arrows=1),
    card("the_last_arrow", "The Last Arrow", T, "strike", "rare", 1, "attack",
         [D(8), D(14, **{"if": {"arrows_at_most": 0}})], "Shot. Deal 8. If that was your last Arrow, deal 14 more.",
         [D(10), D(18, **{"if": {"arrows_at_most": 0}})], "Shot. Deal 10. If that was your last Arrow, deal 18 more.",
         arrows=1),
    card("eagle_eye", "Eagle Eye", T, "ritual", "rare", 2, "setup",
         [PW("eagle_eye", "turn_start", [AIM(2)])], "Ritual. At the start of your turn, gain 2 Aim.", p_cost=1),
    card("pull_arrows_free", "Pull the Arrows Free", T, "technique", "common", 0, "setup",
         [F(2), DRAW(1)], "Gain 2 Arrows. Draw 1 card.", [F(3), DRAW(1)], "Gain 3 Arrows. Draw 1 card."),
]

TO_SHARED = ["stack_the_woodpile", "haul_logs", "shoulder_shove", "split_the_log", "tough_as_roots",
             "herbal_poultice", "plan_ahead", "sprint", "bag_of_tricks"]

RETIRE = [
    # Woodcutter: Splinter/Consume/Fury side-plans and near-duplicates
    "kindling_pile", "stoke_the_fire", "rising_anger", "splinter_storm", "splinter_guard", "woodsmoke",
    "clear_the_woodpile", "ashes_remember", "kindling_kick", "bark_and_bite", "chop_and_guard", "brace_for_it",
    "measured_swing", "planted_feet", "rough_bark", "counterweight", "bark_skin", "bristling_hedge",
    "brace_the_door", "woodsmans_grip", "woodsmans_patience",
    # Hedge Witch: duplicates
    "pick_mushrooms", "root_snare", "slow_tonic", "sour_milk", "thorny_tea", "mortar_and_pestle", "stinging_slap",
    "poke_the_wound", "languor", "purifying_smoke", "feverish_dance", "hexed_ground", "rotting_ground",
    "bramble_barb", "nettle_sting",
    # Huntsman: the knife-and-pebble pile that the Shots replace
    "thousand_pebbles", "flick", "pickpocket", "tumbleweed", "cutpurse", "wild_card", "blur", "ankle_kick",
    "finishing_cut", "dart", "quick_jab", "pocket_knife_flurry", "rapid_footwork", "cartwheel", "echo_step",
    "light_on_your_feet", "stalk_the_stalker", "tightrope", "nimble_fingers", "every_pebble_counts",
    "hail_of_pebbles", "knife_juggle", "tumble", "read_them", "glance_off", "roll_aside",
]


# A-054 tuning after the balance-analyst / fun-critic pass (2026-11-26): over-picked payoffs down, dead tricks cheaper
TUNE = {
    "payback": ([D(6, scale={"per": "missing_hp_10", "amount": 3}, hits=2)],
                "Deal 6, +3 for every 10 HP you are missing, twice.",
                [D(9, scale={"per": "missing_hp_10", "amount": 3}, hits=2)],
                "Deal 9, +3 for every 10 HP you are missing, twice.", None),
    "grand_finale": ([D(22, **{"if": {"draw_empty": True}})], "Deal 22, but only if your draw pile is empty.",
                     [D(30, **{"if": {"draw_empty": True}})], "Deal 30, but only if your draw pile is empty.", None),
    "deadly_dose": ([A("venom", 4), A("exposed", 1)], "Apply 4 Poison and Torn 1.",
                    [A("venom", 6), A("exposed", 1)], "Apply 6 Poison and Torn 1.", None),
    "misdirect": (None, None, None, None, 0),
    "throw_your_voice": (None, None, None, None, 0),
}


def main():
    data = json.loads(PATH.read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in data["cards"]}
    for cid, (eff, text, p_eff, p_text, cost) in TUNE.items():
        c = by_id[cid]
        if eff is not None:
            c["effects"], c["text"] = eff, text
            c.setdefault("plus", {})["effects"], c["plus"]["text"] = p_eff, p_text
        if cost is not None:
            c["cost"] = cost
            c.get("plus", {}).pop("cost", None)
    for new in REWRITE:
        old = by_id[new["id"]]
        new = dict(new)
        if old.get("act_only"):
            new["act_only"] = True
        else:
            new.pop("act_only", None)
        if not new.get("starter") and old.get("starter"):
            new["starter"] = True
        by_id[new["id"]].clear()
        by_id[new["id"]].update(new)
    for new in NEW:
        if new["id"] in by_id:
            by_id[new["id"]].clear()
            by_id[new["id"]].update(new)
        else:
            data["cards"].append(new)
            by_id[new["id"]] = new
    for cid in TO_SHARED:
        by_id[cid]["owner"] = "shared"
    for cid in RETIRE:
        by_id[cid]["owner"] = "retired"
    # The Huntsman's starter Pocket Knife became "Loose an Arrow"; echoing_blow (Pebble Toss) leaves the Witch's and
    # Huntsman's starting decks (classes.json), so nothing else changes here.
    PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    from collections import Counter
    print(Counter(c["owner"] for c in data["cards"]))


if __name__ == "__main__":
    main()
