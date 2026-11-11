# Friendly folk and rapport: design doc

**Status:** written and adopted by Claude in autonomous mode (2026-11-11, decision A-004 in
`design/AUTONOMOUS_DECISIONS.md`). The student can change or undo any of it. Numbers live in
`engine/data/npcs.json` and are tuned by the balance loop, like card numbers.

All names, looks and lines are original. They come from the general folk-tale mood only (a lamplighter, a
beekeeper, a crow, a woodcutter's boy). Nothing is taken from *Night of the Full Moon* or any other game.

---

## 1. The idea in one paragraph

Red is not alone in the wood. Four friendly folk live along the path. Each time you **give up something real**
to spend time with one of them, your **rapport** with them grows (0 to 3), and they start to help. Each helper
is tied to one part of the game's core idea, *a wolf that learns you*: one teaches you how predictable you are,
one answers the Wolf's Poison, one warns you about a Pounce, one fights beside you. Their help always goes
through hooks the Wolf's AI already has. Nobody secretly breaks the model.

## 2. Where you meet them: the Clearing

- After rounds 1, 2, 4, 5 and 7 you choose a path: Draft, Forge or Sanctum. Now there is sometimes a fourth
  choice, **the Clearing**. (Rounds 3 and 6 stay keepsake rounds.)
- The Clearing shows **up to 2 folk**. You visit **one**.
- **Who is there** is decided by a seeded draw from its own random stream (`rng_npc`), so it never changes the
  Wolf's dice or the draft. Folk you have already met (and are not yet at rapport 3) come back first, so you can
  keep building a friendship. Free places are filled with someone new.
- Anyone can turn up from the first Clearing (A-009: the Apprentice used to need a Forge visit first, so bots met him in only 2% of runs).
- If nobody can appear, there is no Clearing that round.

## 3. Rapport: it costs something real

| What you do | Rapport | The cost |
|---|---|---|
| **Visit** someone in the Clearing | +1 | Your path choice this round: no Draft, no Forge, no Sanctum |
| **Give their gift** during the visit (optional, once per visit) | +1 more | Something of yours (table below) |

Rapport is capped at 3 and can never be ground out: there are only 5 path choices in a run. Reaching rapport 3
takes 2 visits with gifts or 3 visits without, so it is a real commitment.

## 4. The four folk

Every helper follows the same ladder, so the rule is easy to learn:
**rapport 1 = a small standing perk · rapport 2 = their signature help once per run · rapport 3 = their signature help once per fight.**

Signature helps are **free actions** during your turn (no energy). They are not cards, so they do not count
toward what kind of turn the Wolf thinks you played.

| | **The Lamplighter** | **The Beekeeper** | **The Crow Who Counts** | **The Woodcutter's Apprentice** |
|---|---|---|---|---|
| Who | Keeps the waystone lanterns lit on the forest road | Lives at the forest's edge and trades honey for stories | A talking crow that tallies everything it sees | Young, eager, carries a hand-axe |
| Tied to | being modeled (the Ghost's confidence) | the Wolf's Poison (Foul Bite) | the Pounce | plain fighting |
| **Gift (cost)** | Carry the lamp oil up the hill: **lose 4 HP** | Tell her a story until dusk: **your next Draft shows 1 fewer card** | A button from your cloak: **lose 2 max HP** | Spar with him: **lose 5 HP** |
| **Rapport 1** | **"How bright you burn."** Before each fight he tells you how often the Wolf read you right last fight, and which kind of turn it expects most. Measured, never invented | **A jar for the road.** Heal 12 HP now, and every Sanctum heals 12 more | **"I counted."** Shows the habit the Wolf is closest to learning next, with the real numbers | **A keen edge.** He sharpens one of your cards (a seeded pick among the cards not yet upgraded) |
| **Signature help** | **Lantern Flash.** The Wolf is dazzled: next turn it is too unsure of you to Pounce. *Hook: the same `scale_next(0.5)` as Fog in the Hollow* | **Honey Salve.** Remove all your Poison. *Hook: the same cleanse as Shake It Off, Poison only* | **The Caw.** While the Wolf is crouched to Pounce, the crow reveals which move it predicted. *Hook: the same reveal as Read the Tracks* | **"Timber!"** The apprentice strikes the Wolf for 15 damage. *Hook: a normal attack; Block absorbs it* |
| Rapport 2 | Lantern Flash once per **run** | Honey Salve once per **run** | The Caw once per **run** | His strike once per **run** |
| Rapport 3 | once per **fight** | once per **fight** | once per **fight** | once per **fight** |

Why these four: each answers a known weak spot without becoming a must-have.
- The Beekeeper is a real answer to Foul Bite, the Axe's known weakness (Poison ignores Block).
- The Lamplighter is weaker than owning Fog in the Hollow (which works every other turn and gives Block), so
  the Stray's card stays special.
- The Crow gives every upbringing a taste of Read the Tracks.
- The Apprentice is the simple one, for players who just want to hit harder.

## 5. The Wolf notices (measured, like every intel line)

When a helper's signature help has been used in **2 or more fights of this run**, the screen *What the Wolf
Knows* can show a line about it. These lines are observations only. They do not open an eye and they do not
change the Wolf's choices.

| Trigger (measured from the run log) | Line |
|---|---|
| Honey Salve used in 2+ fights | "The Wolf has smelled honey on your cloak." |
| Lantern Flash used in 2+ fights | "It has learned to look away from lantern light." |
| The Caw used in 2+ fights | "It has heard the crow that warns you." |
| The apprentice's strike used in 2+ fights | "It has marked the boy with the hand-axe." |

## 6. Rules that protect the AI and the experiment

1. **No secret changes to the AI.** Each help uses a hook that already exists and is already tested:
   `memory.scale_next` (Lantern), the cleanse (Salve), the reveal (Caw), a normal attack (the strike).
2. **What the Wolf's network can see.** The observation stays at 223 numbers. Every help shows up through
   numbers it already reads: the Lantern dims the confidence it sees and masks the Pounce for a turn, the Salve
   removes the Poison status it sees, the strike lowers its own HP. The Caw only gives *the player*
   information, exactly like Read the Tracks. The network is **not** told in advance which helps you hold,
   the same way it is not told which card you will play.
3. **Logged.** Every visit, gift and use of help is in the run log (`npc_log`), with the round and the turn.
4. **Experiment mode.** Who appears is seeded from the run seed, so it is **identical in the adaptive and the
   frozen condition**, and rapport and help used are recorded as variables for the analysis.
5. **Deterministic.** Nothing uses global random state. Same seed, same Clearing.
6. **Engine owns the rules.** All text and numbers are in `engine/data/npcs.json`. The UI only shows them.

## 7. Balance targets (checked by the balance-analyst)

- No single helper in more than **60% of winning runs**.
- The Clearing is chosen in **10 to 40%** of path choices by bots that can see it. Below 10% it is a dead
  option; above 40% it crowds out Draft, Forge and Sanctum.
- Class win rates stay within 10 points of each other with helpers switched on.
- If a help is too strong, lower its number or move "once per fight" to "twice per run" before touching the
  rest of the game.

## 8. Build order

1. `engine/data/npcs.json` and `engine/npcs.py` (rapport, the Clearing draw, gifts, perks), with tests.
2. Signature helps as free fight actions (`{"type": "help", "npc": id}`), with tests, one file per helper.
3. Bots: when to visit, when to use help.
4. Balance check with the simulator and the balance-analyst.
5. The measured "Wolf notices" lines.
6. Terminal player first (`sim/play_cli.py`), then the web build's Clearing screen with portraits.
7. A persona-playtester pass.

## 9. Balance pass (2026-11-11, decision A-009)

Measured by the balance-analyst over 21,000 runs per condition (neural wolf, tiers 0-1): folk ON had **lowered**
bot run wins from 11.4% to 9.75%. Two thirds of that was the **bots' visit policy** (they gave up their
round-1/2 Drafts to visit). The helps themselves paid off (+1.3 points over never using them). Changes:
- **Bots:** visit only with a full deck and HP >= 60%; prefer the Crow, then Apprentice, Lamplighter, Beekeeper.
- **Numbers:** gifts Lamplighter 8 -> 4 HP, Crow 4 -> 2 max HP, Apprentice 10 -> 5 HP; Beekeeper visit heal 6 -> 12
  and jar 8 -> 12; Apprentice strike 10 -> 15; the Apprentice no longer needs a Forge visit to appear.
- **Result** (6,300 runs each, seed 41000): folk off 11.62% run wins, on 11.76%; class spread 6.7 -> 5.7 points.
- **On by default in the web game** (`webgame/session.py`), off by default in `sim.run` and `play_cli` so the baseline
  stays comparable (`--npcs` turns them on).

