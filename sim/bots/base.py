"""Scripted bot players. They produce SYNTHETIC data only (never used in experiment results).

A bot looks at the Run's pending decision and returns one legal action.
Fight decisions use `fight.preview(slot)` to score each playable card with the bot's style weights,
then play the best card until nothing scores above zero, then end the turn.
"""
from __future__ import annotations

import random

from engine.content import cards


def card_static_value(card_id: str, w: dict) -> float:
    """Rough value of a card from its base effects, for drafting."""
    c = cards()[card_id]
    v = 0.0
    for e in c.base.effects:
        op = e["op"]
        if op == "damage":
            v += w["damage"] * (e["amount"] + e.get("bonus_if_block", 0) / 2 + e.get("bonus_if_enemy_status", 0) / 2
                                + e.get("per_enemy_status", 0) + e.get("per_kairos_miss", 0) * 0.5) * e.get("hits", 1)
        elif op == "damage_equal_block":
            v += w["damage"] * 8
        elif op == "block":
            v += w["block"] * (e["amount"] + e.get("bonus_if_attack_intent", 0) / 2)
        elif op == "heal":
            v += w["heal"] * e["amount"]
        elif op == "apply":
            v += w["setup"] * e["amount"] * 2
        else:
            v += w["setup"] * 4
    if c.is_echo:
        v *= 1.5
    if c.is_ritual:
        v *= 2.0           # lasts the whole fight
    if c.is_consume:
        v *= 0.8
    return v / max(c.base.cost, 0.5)


class Bot:
    name = "base"
    weights = {"damage": 1.0, "block": 0.3, "heal": 0.3, "setup": 0.3}
    intent_aware = True        # only values Block up to the incoming damage
    sanctum_below = 0.35       # path: go to Sanctum when HP% below this
    clearing_rate = 0.30       # path: chance to visit the Clearing when someone is there (design/NPCS.md)
    npc_pref = ("crow", "apprentice", "lamplighter", "beekeeper")   # who this style visits first (A-009: by measured value)
    gift_above = 0.60          # only pays an HP gift when HP% is above this
    hunt_rate = 0.35           # path: chance to take a rival Hunt when one waits and HP% >= hunt_min_hp (design/RIVALS.md)
    hunt_min_hp = 0.60
    big_deck = 14              # draw pile (A-015): past this many cards a bot stops treating Draft as the default path
    draft_bar = 0.9            # draft a card only if it is worth >= this x the deck's average card (else Skip)

    def __init__(self, rng: random.Random):
        self.rng = rng

    # ---------------- dispatch ----------------
    def act(self, run) -> dict:
        phase = run.phase
        if phase == "fight":
            return self.fight_action(run, run.fight)
        return getattr(self, f"{phase}_action")(run)

    # ---------------- fight ----------------
    def style_weights(self, run, fight) -> dict:
        return self.weights

    def score(self, fight, slot: int, w: dict) -> float:
        pv = fight.preview(slot)
        p = fight.player
        block = pv["block"]
        if self.intent_aware:
            incoming = max(0, fight.intent_total_damage() - p.block)
            if fight.mnemos.intent and fight.mnemos.intent["kind"] == "kairos":
                incoming = 10
            block = min(block, incoming) + 0.1 * max(0, block - incoming)
        parts = {"attack": w["damage"] * pv["damage"], "defend": w["block"] * block,
                 "heal": w["heal"] * pv["heal"], "setup": w["setup"] * pv["setup"]}
        if fight.kairos_revealed and "crow" in fight.helps:
            # The crow showed what the Wolf expects: do something else this turn. (Bots still ignore the
            # same reveal from Read the Tracks, as they always have, so older results and the trained
            # network's opponents are unchanged. Teaching bots that is a separate balance question.)
            parts[fight.mnemos.intent["prediction"]] *= 0.1
        s = sum(parts.values())
        cost = p.slots[slot].stats.cost
        if cost < 0:                       # A-049: an X card costs all the Energy left
            cost = p.energy
        return s / (cost if cost > 0 else 0.5)

    def wants_help(self, fight, npc_id: str) -> bool:
        """When a bot uses a friend's signature help (only called when the help is legal)."""
        from engine import statuses as st
        from engine.combat import eye_level
        from engine.npcs import npc_defs
        h = npc_defs()[npc_id]["help"]
        m = fight.mnemos
        if h["op"] == "salve":
            return st.get(fight.player, "venom") >= 2
        if h["op"] == "caw":
            return True
        if h["op"] == "lantern":           # the Pounce is allowed next turn and the Wolf's stare is bright
            return fight.kairos_ready_in() == 0 and eye_level(fight.eye_confidence) >= 2
        if h["op"] == "ally_strike":       # don't waste it on Block
            return m.block == 0
        return False

    def fight_action(self, run, fight) -> dict:
        for a in fight.legal_actions():
            if a["type"] == "help" and self.wants_help(fight, a["npc"]):
                return a
            if a["type"] == "remedy" and self.wants_remedy(run, fight, a["index"]):
                return a
        w = self.style_weights(run, fight)
        best, best_s = None, 0.0
        for a in fight.legal_actions():
            if a["type"] != "play":
                continue
            s = self.score(fight, a["slot"], w)
            if s > best_s:
                best, best_s = a, s
        return best or {"type": "end_turn"}

    # ---------------- between fights ----------------
    elite_min_hp = 0.65        # act mode: only takes an elite (or the stalking Wolf) above this HP%
    campfire_rest_below = 0.55 # act mode: rest at a campfire below this HP%, else forge

    def act_map_action(self, run) -> dict:
        """Act mode (A-019): rest at campfires when hurt; elites and the stalking Wolf only when healthy (they pay
        a keepsake); treasure always; otherwise a beast fight (a card) or a Draft; never the Wolf when avoidable."""
        kinds = {n["id"]: n["kind"] for n in run.stretch["nodes"]}
        reach = {}
        for a in run.legal_actions():
            reach.setdefault(kinds[a["node"]], a)
        if len(reach) == 1:
            return next(iter(reach.values()))
        hp = run.hp / run.max_hp
        if "treasure" in reach:
            return reach["treasure"]
        if hp < self.sanctum_below:
            for k in ("campfire", "clearing", "draft", "fight"):
                if k in reach:
                    return reach[k]
        late = run._night_stage() >= self.night_wary_stage    # the night (A-032): no optional elites this late
        if hp >= self.elite_min_hp and not late:
            if "elite" in reach and self.rng.random() < self.hunt_rate:
                return reach["elite"]
            if "wolf" in reach and hp >= 0.8 and self.rng.random() < self.hunt_rate / 2:
                return reach["wolf"]
            if "hunt" in reach and self.rng.random() < self.hunt_rate:
                return reach["hunt"]
        if "clearing" in reach and hp >= 0.6 and self.rng.random() < self.clearing_rate:
            return reach["clearing"]
        if "peddler" in reach and run.thread >= self.peddler_min_thread:
            return reach["peddler"]
        # a ? stop (A-031) instead of a beast about half the time (more often when hurt or late at night)
        if "mystery" in reach and self.rng.random() < (0.75 if hp < 0.5 or late else self.mystery_rate):
            return reach["mystery"]
        for k in ("fight", "mystery", "draft", "campfire", "clearing", "hunt", "elite", "peddler"):
            if k in reach:
                return reach[k]
        return next(iter(reach.values()))

    peddler_min_thread = 75    # act mode: walk to the Peddler when Red has at least this much thread (a removal)
    mystery_rate = 0.5         # act mode: chance to take a ? stop over a beast fight (A-031)
    night_wary_stage = 3       # act mode: from this night stage (witching hour) no optional elites/stalk (A-032)

    def mystery_action(self, run) -> dict:
        """A ? event (A-031): score every offered choice by a rough value of its ops and take the best. When the
        choice asks for a card: remove the weakest basic (else weakest card), upgrade the best card, transform the
        weakest card."""
        legal = run.legal_actions()
        if "slot" in legal[0]:
            op = run.mystery["card_op"]
            val = lambda a: card_static_value(run.deck[a["slot"]].card_id, self.weights)   # noqa: E731
            if op == "upgrade":
                return max(legal, key=val)
            if op == "remove":
                basics = [a for a in legal if cards()[run.deck[a["slot"]].card_id].starter
                          and cards()[run.deck[a["slot"]].card_id].owner == "shared"]
                return min(basics or legal, key=val)
            return min(legal, key=val)
        from engine.mysteries import event_defs
        choices = event_defs()[run.mystery["id"]]["choices"]
        return max(legal, key=lambda a: (self._ops_value(choices[a["choice"]]["outcome"], run), -a["choice"]))

    def _ops_value(self, ops: list, run) -> float:
        hp = run.hp / run.max_hp
        hurt = 2.0 if hp < 0.5 else 1.0
        v = 0.0
        for e in ops:
            op = e["op"]
            if op == "heal":
                gain = int(run.max_hp * e["pct"]) if "pct" in e else e["amount"]
                v += min(gain, run.max_hp - run.hp) * 0.6 * hurt
            elif op == "lose_hp":
                v -= e["amount"] * 0.8 * hurt
            elif op == "max_hp":
                v += e["amount"] * 1.2
            elif op == "thread":
                v += e["amount"] * 0.12
            elif op in ("card", "card_reward"):
                v += 6 if len(run.deck) < self.big_deck else 2
            elif op in ("upgrade", "upgrade_random"):
                v += 5 * e.get("count", 1)
            elif op == "remove":
                v += 6
            elif op == "transform":
                v += 1
            elif op == "keepsake":
                v += 14
            elif op == "debuff":
                v -= 4 * e["amount"]
            elif op == "fight":
                ok = hp >= (self.elite_min_hp if e["kind"] == "elite" else self.hunt_min_hp)
                v += (12 if e["kind"] == "elite" else 6) if ok else -25
            elif op == "chance":
                v += e["p"] * self._ops_value(e["pass"], run) + (1 - e["p"]) * self._ops_value(e["fail"], run)
        return v

    def peddler_action(self, run) -> dict:
        """The Peddler (A-027), a simple sensible shopper: first remove a basic card (the weakest shared starter card
        in the deck) if a removal is affordable; else buy the affordable keepsake with the highest tier; else the best
        affordable card if it beats the deck's average card (the same bar as a Draft); else leave."""
        legal = run.legal_actions()
        removes = [a for a in legal if a["type"] == "remove"]
        if removes:
            # the basics are the shared starter cards (Hazel Switch, Hold Fast), not the class's own core cards
            basics = [a for a in removes if cards()[run.deck[a["slot"]].card_id].starter
                      and cards()[run.deck[a["slot"]].card_id].owner == "shared"]
            if basics:
                return min(basics, key=lambda a: card_static_value(run.deck[a["slot"]].card_id, self.weights))
        stock = run.peddler
        keeps = [a for a in legal if a["type"] == "buy" and a["item"] == "keepsake"]
        if keeps:
            rank = {"common": 0, "uncommon": 1, "rare": 2}
            return max(keeps, key=lambda a: rank.get(stock["keepsakes"][a["index"]]["tier"], 0))
        buys = [a for a in legal if a["type"] == "buy" and a["item"] == "card"]
        if buys:
            val = lambda a: card_static_value(stock["cards"][a["index"]]["id"], self.weights)   # noqa: E731
            best = max(buys, key=val)
            deck_vals = [card_static_value(c.card_id, self.weights) for c in run.deck]
            if val(best) >= self.draft_bar * sum(deck_vals) / len(deck_vals):
                return best
        return {"type": "leave"}

    def campfire_action(self, run) -> dict:
        legal = {a["choice"]: a for a in run.legal_actions()}
        if "rest" in legal and (run.hp / run.max_hp < self.campfire_rest_below or "forge" not in legal):
            return legal["rest"]
        return legal["forge"]

    def map_action(self, run) -> dict:
        """The node map (A-016): walk toward what this bot needs. Sanctum when hurt; a fight or a hunt when healthy
        (they pay a card); otherwise a Draft while the deck is small, then Forge or a friend."""
        kinds = {n["id"]: n["kind"] for n in run.stretch["nodes"]}
        reach = {kinds[a["node"]]: a for a in run.legal_actions()}
        pick = lambda k: reach[k]                                   # noqa: E731
        if len(reach) == 1:
            return next(iter(reach.values()))
        hp = run.hp / run.max_hp
        if hp < self.sanctum_below and "sanctum" in reach:
            return pick("sanctum")
        if hp >= self.hunt_min_hp:
            for k in ("hunt", "fight"):
                if k in reach and self.rng.random() < self.hunt_rate:
                    return pick(k)
        if "clearing" in reach and hp >= 0.6 and len(run.deck) >= self.big_deck and self.rng.random() < self.clearing_rate:
            return pick("clearing")
        if len(run.deck) < self.big_deck and "draft" in reach:
            return pick("draft")
        for k in ("forge", "draft", "sanctum"):
            if k in reach:
                return pick(k)
        return next(iter(reach.values()))

    def path_action(self, run) -> dict:
        if getattr(run, "acts_on", False):
            return self.act_map_action(run)
        if run.map_on:
            return self.map_action(run)
        legal = {a["choice"] for a in run.legal_actions()}
        if run.hp / run.max_hp < self.sanctum_below:
            return {"type": "path", "choice": "sanctum"}
        # Rival Hunt (only legal when rivals are on, and the dice are rolled only then, so older runs are unchanged)
        if "hunt" in legal and run.hp / run.max_hp >= self.hunt_min_hp and self.rng.random() < self.hunt_rate:
            return {"type": "path", "choice": "hunt"}
        # (the dice are only rolled when someone is in the Clearing, so runs without folk are unchanged)
        # Like a sensible person: draft first, and only spend a path choice on a friend when healthy (A-009).
        full = len(run.deck) >= self.big_deck
        if (self.clearing_rate > 0 and "clearing" in legal and full and run.hp / run.max_hp >= 0.6
                and self.rng.random() < self.clearing_rate):
            return {"type": "path", "choice": "clearing"}
        if not full:
            return {"type": "path", "choice": "draft"}
        if "forge" in legal and self.rng.random() < 0.5:
            return {"type": "path", "choice": "forge"}
        return {"type": "path", "choice": "draft"}

    def wants_remedy(self, run, fight, i: int) -> bool:
        """Remedies (A-042): heal or cleanse when below half HP; spend the rest early in elite and boss fights, or
        when in danger (below 35% HP). A sensible player, not a perfect one."""
        from engine.content import remedy_defs
        ops = {e["op"] for e in remedy_defs()[fight.remedies[i]]["effects"]}
        p = fight.player
        low = p.hp < p.max_hp * 0.5
        if ops & {"heal", "cleanse"}:
            return low
        big = run.enemy_kind == "elite" or bool(getattr(run, "wolf_node", None) and run.wolf_node.get("boss"))
        return (big and fight.turn <= 2) or p.hp < p.max_hp * 0.35

    def blessing_action(self, run) -> dict:
        """Mother's Parting Gift (A-041): any of the four, at random (the bots have no taste for gambles)."""
        return self.rng.choice(run.legal_actions())

    def clearing_action(self, run) -> dict:
        """Keep building the closest friendship; otherwise follow this style's preference. Gifts that cost
        HP are only paid when healthy; the other gifts are always paid when allowed."""
        from engine.npcs import npc_defs
        present = run.clearing
        npc = max(present, key=lambda n: (run.folk.level(n), -self.npc_pref.index(n)))
        gift = False
        if run.folk.can_gift(npc, run):
            gift = npc_defs()[npc]["gift"]["op"] != "hp" or run.hp / run.max_hp > self.gift_above
        return {"type": "visit", "npc": npc, "gift": gift}

    def draft_action(self, run) -> dict:
        vals = [card_static_value(cid, self.weights) for cid in run.offers]
        best = max(range(len(vals)), key=lambda i: vals[i])
        if getattr(run, "opening_left", 0):          # the opening draft: no Skip
            return {"type": "draft", "pick": best, "replace": None}
        # No deck cap (A-015), but every extra card makes the best cards come up less often: only take a card
        # that is about as good as the deck's average card, otherwise Skip (+5 max HP, bigger next draft).
        deck_vals = [card_static_value(c.card_id, self.weights) for c in run.deck]
        if vals[best] >= self.draft_bar * sum(deck_vals) / len(deck_vals):
            return {"type": "draft", "pick": best, "replace": None}
        return {"type": "draft", "skip": True}

    def forge_action(self, run) -> dict:
        options = run.legal_actions()
        return max(options, key=lambda a: card_static_value(run.deck[a["slot"]].card_id, self.weights))

    def relic_action(self, run) -> dict:
        return {"type": "relic", "pick": 0}
