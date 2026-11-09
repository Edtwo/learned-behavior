# Rivals and the Grudge Ledger — design addendum (draft)

**Status:** APPROVED by the student (2026-11-08) · **Build:** after CP3 (the Ghost). The open questions in §10 are answered at build time.
**Decisions so far (student, 2026-11-08):**
- Rivals are **independent hunters**, not part of Mnemos.
- Rival fights happen on a **short path before each Mnemos fight**.
- Rivals **remember you across runs**.
- **Design now, build after CP3.**

---

## 0. Naming and legal note (read first)

- This system is *inspired by* the idea of personal enemy rivalries. It uses **original names**: the system is **the Grudge Ledger**, and its characters are **Rivals**. We don't call it a "Nemesis System": that name is closely associated with another company's games.
- The design deliberately has **no hierarchy**:
  - no ranks, commanders, bodyguards or army structure;
  - no rivals promoting each other, fighting each other off-screen, or filling empty slots.

  Every rivalry is **one rival ↔ the player**, and nothing happens between rivals.
- **This is not legal advice.** I can't check what a specific patent covers, and the patent number in the advice you were given wasn't verified. For a school project this is very unlikely to matter. If the game were ever sold, a lawyer should review it.

## 1. Fit with the rest of the game

Two different kinds of memory make the two systems feel different:

| | **Mnemos** (the boss) | **Rivals** (the hunters) |
|---|---|---|
| Remembers | **how you play** (your habits, turn by turn) | **what happened between you** (who won, how, how often) |
| Learns by | AI: frequency counter → Ghost network → fine-tuning | Plain rules that read the Ledger. No AI. |
| Shows it through | Intel lines, Kairos, eyes | Scars, traits, epithets, taunts |
| Lasts | one run (experiment design) | **across runs** (saved profile) |

Mnemos stays the only *learning* AI, so the ISP's AI experiment remains clean.

## 2. Run structure: a short path to each boss

Today each round is **one Mnemos fight**, then a Draft / Forge / Sanctum choice. With rivals, the path **replaces** that choice:

```
round r:   layer 1:   [Rival]        [Sanctum]
                         \    \      /    /
           layer 2:    [Draft]  [Rival]  [Forge]
                            \     |     /
                             [ MNEMOS r ]
```

- **2 layers, 2–3 nodes each.** You pick one node per layer, so 2 node visits, then Mnemos.
- **Node types:**
  - **Rival:** a fight. Reward: a draft pick, plus a *trophy* (see §6).
  - **Sanctum:** heal 30% (25% at tier 2+).
  - **Forge:** upgrade a card.
  - **Draft:** add a card.
  - **Relic** replaces one node on rounds 3 and 6.
- **Grudge hunts:** a rival with a very high grudge can **block** a node: that node becomes "*Vesk Twice-Burned is waiting here*". You can still route around it if another path exists. At most 1 hunt per round.
- **Cap:** at most **2 rival fights per round** and about 6 per run, so runs don't double in length.

**Open question Q1:** runs get longer (8 Mnemos fights plus 0–2 rival fights per round). Keep 8 rounds, or drop to 6?

## 3. Rivals: what one is

A rival is an **individual**: a generated name on top of one of 6 original **archetypes**. Each archetype has its own HP, intent pool and one gimmick. Rivals use the **same battle engine** as Mnemos (intents, Block, statuses), with a **scripted** policy. They never use Kairos; prediction is Mnemos's thing.

| Archetype | Fantasy | Gimmick |
|---|---|---|
| **Toll-Taker** (bounty hunter) | collects debts | *Toll:* steals 3 of your Block each hit |
| **Ashen Ronin** (duelist) | patient blade | *Parry:* the first attack each turn deals 50% to you instead |
| **Thistle-Witch** (poisoner) | slow rot | Venom intents; *Antidote* when she's Exposed |
| **Two-Coin** (mercenary gambler) | luck | Each intent rolls high or low; telegraphed as a range ("Attack 4–14") |
| **Hollow Warden** (armored) | immovable | Starts with Block; gains Might when its Block breaks |
| **Sable** (hexer) | curses | Applies Sapped and Exposed; weak attacks |

Names: generated, e.g. "Vesk", "Orrin", "Maud". **Epithets come from the Ledger** (§5): *Vesk* → *Vesk the Twice-Burned* → *Vesk Who Was Spared*.

## 4. Data schema

```python
@dataclass
class EncounterRecord:            # one fight between the player and this rival
    run_id: int
    round_no: int
    outcome: str                  # see §5: PLAYER_WON | PLAYER_DIED | RIVAL_FLED | PLAYER_FLED
    finisher: str | None          # how it ended: "venom", "strike_burst", "thorns", "bulwark_slam", ...
    player_class: str
    turns: int
    player_hp_left_pct: float
    rival_hp_left_pct: float
    close_call: bool              # winner ended below 15% HP
    damage_by_tag: dict           # {"attack": 54, "setup": 12, ...} the player's damage sources

@dataclass
class GrudgeLedger:              # the "Player Interaction Log": one per rival
    encounters: list[EncounterRecord]
    player_wins: int
    rival_wins: int
    flees: int                    # times the rival escaped
    last_seen_run: int
    grudge: float                 # §7, recomputed after every encounter

@dataclass
class Rival:
    rival_id: str
    name: str
    archetype: str                # key into engine/data/rivals.json
    epithet: str | None
    traits: list[str]             # max 3, each earned from the Ledger (§5)
    scars: list[str]              # visual-only marks (for the CP5 sprite layers)
    alive: bool                   # False = fallen (stays in the codex; see "return" rule)
    returned_once: bool           # a fallen rival can come back once (§5)
    ledger: GrudgeLedger

@dataclass
class RivalProfile:              # saved to data/profiles/<profile>.json, survives across runs
    profile_id: str
    runs_played: int
    rivals: list[Rival]           # max 6 active; the oldest absent rivals retire
```

All rival content (archetypes, traits, epithets, taunts) lives in `engine/data/rivals.json`, like cards today.

## 5. Event flow: how a fight changes a rival

```
              ┌──────────── fight ends ────────────┐
              ▼                ▼                    ▼                 ▼
        PLAYER_WON       PLAYER_DIED           RIVAL_FLED       PLAYER_FLED
   (rival HP hits 0)  (run ends; rival      (rival under 25% HP  (you pay 20% HP to
                       "claims" you)         may escape instead    leave an ambush
                                             of dying)             node; new option)
              │                │                    │                 │
              ▼                ▼                    ▼                 ▼
     record + finisher   record; rival_wins++  record; flees++   record; grudge +small
              │          gain ASCENDANT trait  gain WARY trait   gain EMBOLDENED trait
              ▼
     ┌── return check ──┐   a fallen rival can come back ONCE (ON_RIVAL_SURVIVED_FATAL):
     │ chance = grudge% │   it gains a SCAR trait tied to the finisher that "killed" it,
     └──────────────────┘   and the epithet records it ("the Twice-Burned")
```

**Finisher → scar trait** (data table, max one per return):

| Finisher (what dealt the killing blow) | Scar trait | Effect | Look (CP5 sprite layer) |
|---|---|---|---|
| Venom tick | **Antivenom** | Venom you apply to it −1 per stack | green veins |
| Strike for ≥ 20 in one hit | **Hardened** | starts each fight with 8 Block | stitched plates |
| Thornwall / retaliation | **Gloved** | ignores retaliation damage | iron gauntlets |
| Bulwark Slam (your Block) | **Shield-breaker** | its first hit removes 50% of your Block | cracked shield on its belt |
| Exposed burst (hit while Exposed) | **Guarded** | can't be Exposed on turn 1 | scarf over the old wound |

**Other traits from the Ledger:**
- **Ascendant:** it killed you. +10% HP, and it gets bragging taunts.
- **Wary:** it fled. Starts with 5 Block, and will flee earlier.
- **Obsessed:** 4+ encounters. +1 Might.
- **Emboldened:** you fled from it. Its first intent is always an attack.

Every trait is shown on the node and on the fight screen. That follows pillar 3: *everything it knows, it shows*.

## 6. Taunts: chosen from the history, never invented

Like intel lines, a taunt can only say what the Ledger **proves**.

```python
# engine/rivals/taunts.py (sketch)
TAUNTS = [   # loaded from engine/data/rivals.json in the real version
    {"id": "burned_back",   "when": lambda L: L.last.finisher == "venom" and L.rival.returned_once,
     "priority": 90, "text": "{name}: \"Your poison is still in my veins. I kept it.\""},
    {"id": "killed_you",    "when": lambda L: L.last.outcome == "PLAYER_DIED",
     "priority": 80, "text": "{name}: \"Back already? You died so quickly last time.\""},
    {"id": "fled",          "when": lambda L: L.last.outcome == "RIVAL_FLED",
     "priority": 70, "text": "{name}: \"I ran. I won't need to twice.\""},
    {"id": "close_call",    "when": lambda L: L.last.close_call,
     "priority": 60, "text": "{name}: \"One more hit, last time. Just one.\""},
    {"id": "class_switch",  "when": lambda L: L.last.player_class != L.current_class,
     "priority": 50, "text": "{name}: \"New tricks? I hunt the hunter, not the coat.\""},
    {"id": "many_meetings", "when": lambda L: len(L.ledger.encounters) >= 4,
     "priority": 40, "text": "{name}: \"Meeting number {n}. Let's make it the last.\""},
    {"id": "first_meeting", "when": lambda L: not L.ledger.encounters,
     "priority": 10, "text": "{name}: \"They pay well for you.\""},
]


def pick_taunt(view, recently_used: set[str], rng) -> str:
    """Pick the most specific TRUE taunt, avoiding ones used recently.

    view: a read-only view of the rival + its Ledger + the current fight context.
    Only taunts whose condition is true right now are candidates (honesty rule).
    """
    true_ones = [t for t in TAUNTS if t["when"](view)]
    fresh = [t for t in true_ones if t["id"] not in recently_used] or true_ones
    top = max(t["priority"] for t in fresh)
    best = [t for t in fresh if t["priority"] == top]
    chosen = rng.choice(best)                      # seeded rng: reproducible
    return chosen["text"].format(name=view.rival.full_name, n=len(view.ledger.encounters) + 1)
```

Tests to write when this is built: every taunt shown is true for the Ledger, the same seed gives the same taunt, and no taunt repeats twice in a row while another true one exists.

## 7. Grudge score and who shows up on the path

There's no background simulation. Rivals only change when **you fight them**, which keeps the system event-driven and easy to test.

```
grudge = 10 * rival_wins + 6 * player_wins + 8 * flees + 5 * close_calls
         + 3 * encounters - 4 * runs_since_last_seen          (clamped to 0..100)
```

**Filling a Rival node (seeded):**
1. With probability `0.25 + grudge/200`, pick an **existing** rival, weighted by grudge. The rival isn't already on this run's path, and isn't fallen unless its return check passed.
2. Otherwise, create a **new** rival: an archetype not on the roster, with a generated name. Max 6 active rivals; the longest-absent one retires.
3. **Hunt rule:** if any rival has grudge ≥ 70 and hasn't hunted this run, it may block one node (at most 1 per round).

Rival HP and damage scale with round and tier, using the same multipliers as Mnemos.

## 8. Persistence and the experiment

- **Profile file:** `data/profiles/<profile>.json`, saved after every rival fight and at run end. Rival data is plain JSON, so you can read it.
- **Experiment control:**
  - every human playtester starts on a **fresh profile**;
  - adaptive-vs-frozen Mnemos sessions use **identical seeds and profiles**, so rivals are the same in both conditions;
  - rival fights are logged in `data/human/` like any other fight, with `enemy: "rival"` marked.
- **Ghost data (CP3+):** rival fights add more examples of how a player reacts to visible intents. Whether the Ghost trains on them is a CP3 decision (Q4).

## 9. Build plan (after CP3)

1. **Generalize the enemy.** The engine's `Mnemos` class becomes an `Enemy` base, with Mnemos and Rival on top. All 941 tests must still pass. This is the riskiest step.
2. `engine/data/rivals.json`: archetypes, traits, epithets, taunts.
3. `engine/rivals/`: the Ledger, traits, taunts, grudge, and profile save/load. Tests for each.
4. **The path map:** generation, node types and hunts. `Run` gets a "path" phase in place of the Draft/Forge/Sanctum choice.
5. **Bots learn to pick paths.** Each style gets a preference (Turtle avoids rivals, Greedy seeks them).
6. **CLI:** the path display, rival intro with taunt, and trait badges.
7. **The full testing workflow**, plus a **fun round** (Phase D style). Rivals change balance and attrition, so numbers need your approval again.

## 10. Open questions for you

1. **Q1, run length:** keep 8 rounds with the new path, or drop to 6 so a run takes about the same time?
2. **Q2, can rivals kill you?** Losing to a rival ends the run (a real threat), or only costs HP and a card? A real threat is more dramatic, but it hurts the Mnemos experiment by ending runs before Mnemos learns much.
3. **Q3, fleeing:** add the "pay 20% HP to leave an ambush node" option (it creates the PLAYER_FLED outcome), or skip it?
4. **Q4, Ghost data:** may the Ghost (CP3) train on rival-fight turns, or only on Mnemos fights?
5. **Q5, roster size:** 6 archetypes (one per row above), or start with 3 for the first build?
