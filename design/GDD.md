# Learned Behavior — Game Design Document

**Version:** 1.3 (2026-11-15) · **Status:** approved. v1.1 applied fun-round-1 changes (A1–E4); v1.2 applies fun-round-2 changes (F1–F8, design/FUN_REPORT.md §R2.4); **v1.3 replaces "every card every turn" with a real draw pile** (student's decision A-014, details A-015, §2b). Card cooldown columns in §4 are historical: card cooldowns no longer exist.
All names, cards and art are original. Numbers are starting values; the fun-testing loop (Phase D) will tune them.

---

## 1. Design pillars

1. **Every turn is a mind game.** Mnemos commits before you act. You read its intent; it reads you. Kairos turns that into a duel of guesses.
2. **Your habits are your enemy.** The thing that won you the last fight is what Mnemos will punish next. Changing how you play is a real strategy, not a gimmick.
3. **Everything it knows, it shows.** Intents are visible, intel lines come only from measured data, and every loss can be traced to a habit you can see. Mnemos is scary because it is fair.

---

## 2. Core rules summary

| Rule | Value |
|---|---|
| Energy | 3 per turn, unspent energy is lost |
| Deck (v1.3) | start with **10**: the class's 5 core cards + a 2nd Hazel Switch and a 2nd Pull the Hood Tight + **3 opening-draft picks**. **No cap**; copies allowed |
| Hand (v1.3) | draw **5** at turn start (A Bigger Basket: 6; never more than 7 in hand); the rest of the hand is discarded at turn end; the discard pile is reshuffled when the draw pile is empty. The shuffle uses the run's seeded generator |
| Card availability (v1.3) | a card can be played when it is **in your hand** and you can pay its cost. **No card cooldowns** (the draw pile limits repeats now) |
| Echo | stays in your hand after you play it, so it can be played again the same turn by paying again; costs more than a comparable card |
| Consume | after use, gone for the rest of this fight (spent pile) |
| Ritual | played once per fight (then spent); its effect lasts the whole fight |
| Block | absorbs damage; resets at the start of its owner's next turn |
| Player HP | **carries over between fights** (heal via the rest after each won fight (§9), Sanctum, Mend, Last Light) |
| Losing a fight | ends the run |

### 2b. The draw pile and the experiment (v1.3)

Random hands add noise to what Mnemos learns: "she didn't heal" can mean "she had no heal". So:
- **Every turn logs the hand**: `hand` (cards held), `available` (affordable), `possible` (turn categories she could choose; defend is always possible), `forced` (only one category possible). The playtest export requires these fields (`analysis/schema.py`).
- **The Ghost sees the hand** as input (each hand card by its features), trained with the hand shown AND hidden. **Mnemos never sees the hand**: its Pounce guess uses the hand-hidden view, and its own network sees only public deck information (pile sizes, the tag mix of the cards it hasn't seen since the last shuffle).
- **Forced turns** (one possible category) are left out of intel, the frequency counter and accuracy. A Pounce that "reads" a forced turn lands as a plain hit (the counter's base damage, no ×2, no special effect) and counts as neither hit nor miss.
- **Intel rates count only turns where the choice was possible** (§7): e.g. "heals below 40%" is measured over low-HP turns with a heal in hand.

### Turn order

```
Fight start
└─ Repeat:
   1. Player turn start: player Block resets (Bulwark keeps 15%, A-046; was 25%), Venom ticks, Energy = 3,
      draw a hand of 5, start-of-turn Rituals trigger
   2. Mnemos chooses its intent (shown to the player)          ← commits BEFORE the player acts
   3. Player plays cards from her hand (any order, energy permitting), then ends turn; the rest of the hand is discarded
      → timed statuses that count the player's turns tick down
   4. Mnemos turn start: Mnemos Block resets, Venom ticks
   5. Mnemos's intent resolves (Kairos checks its prediction here)
      → timed statuses that count Mnemos's turns tick down
```

**Duration rule** (refined 2026-11-07): a timed status counts down only on turns where it *actually does something*.
- **Exposed** counts down at the end of a turn in which its owner was hit by an attack.
- **Sapped** counts down at the end of a turn in which its owner attacked.
- **Staggered** always lasts exactly the next player turn (2 for the Trickster).

If the player applies a status mid-turn and attacks in that same turn, that turn counts (so Weak Point → Sharp Recall works).
Result: "Exposed 2" always means two turns of being hit harder, and a status never runs out unused.

**Other rulings (2026-11-07):** Drain counts as an **Attack** intent (for Stand Unbroken and Mnemos's memory). Hex Bolt's bonus counts only Exposed, Sapped or Venom.

### Status effects

| Status | Effect | Duration |
|---|---|---|
| Exposed | takes 50% more damage | 2 turns (max 4) |
| Sapped | deals 25% less damage | 2 turns (max 4) |
| Might X | +X damage on each attack hit | rest of the fight |
| Venom X | lose X HP at turn start, then X drops by 1 | until 0 |
| Staggered (Mnemos only) | takes 50% more damage | next player turn (Kairos miss) |

Multipliers **add** (Exposed + Staggered = +100%, not ×2.25). Damage is rounded down after all modifiers.

### Turn category (used by Kairos and by Mnemos's memory)

Every card has one **tag**: `attack`, `defend`, `heal` or `setup`. A turn's category is the tag with the most energy spent that turn (0-cost cards count as 0.5; ties go to the first card played). **A turn with no cards counts as `defend`** (so passing is not a free Kairos dodge).

---

## 3. Classes

All three classes use the same Mnemos. Each is designed to stress a different part of its learning.

### 3.1 The Bastion — "the wall that remembers every blow"

- **HP:** 90 (CP4, 2026-11-11: was 76. Against the trained wolf the Bastion won 33% of fights against 47% and 52% for the others, because Poison and the Pounce on a defend turn both ignore Block. Decision A-003 in `design/AUTONOMOUS_DECISIONS.md`)
- **Passive — Bulwark:** keep 15% of your unused Block (rounded down; A-046, was 25%) at the start of your turn.
- **Starting loadout:** Flicker, Hold Fast, Rampart, Answer in Kind, Shield Bash
- **Identity:** stable, high block, punishes Mnemos for attacking.
- **Relationship with Mnemos's learning:** the most predictable class. It blocks against Attack intents almost every time, so a learning Mnemos should discover Shatter (anti-block Kairos) and Debuff turns. **Tests: does Mnemos learn to exploit predictable players?**
- **Build A — Thornfort (retaliation):** Thornwall, Reprisal, Stand Unbroken, Unyielding. Win by surviving and letting Mnemos hurt itself.
- **Build B — Living Wall (block-as-damage):** Iron Memory, Bulwark Slam, Rampart, Kindled Will. Stack block, then convert it to damage.

### 3.2 The Hexweaver — "patience, then ruin"

- **HP:** 80
- **Passive — Lingering Hex:** statuses you apply to Mnemos last 1 extra turn, and Venom you apply gets +1.
- **Starting loadout:** Flicker, Hold Fast, Seep, Hex Bolt, Echoing Blow
- **Identity:** slow setup turns that pay off in big bursts or long poison.
- **Relationship with Mnemos's learning:** its turns follow a clear *setup → payoff* rhythm. A learning Mnemos should strike hardest on setup turns (Unweave Kairos, big attacks when the player is spending energy on statuses). **Tests: does Mnemos learn to punish setup turns?**
- **Build A — Rot (Venom attrition):** Seep, Bloom of Rot, Venom Shroud, Festering Mark. Stack Venom, hide behind Venom Shroud.
- **Build B — Unravel (Exposed burst):** Festering Mark, Weak Point, Eclipse, Crescendo. Pile statuses, then one huge hit.

### 3.3 The Trickster — "be someone else every turn"

- **HP:** 90 (A-036: was 84; A-018: was 76; CP4, 2026-11-11: 80 -> 76, decision A-003)
- **Passive — Unreadable:** when Kairos misses you, Staggered lasts 2 turns instead of 1 and you gain 1 Energy next turn. **A-036:** against a beast, elite or rival (they never Pounce), an attack that you fully block (it deals 0 HP) leaves the attacker Staggered for 1 turn (not if it is already Staggered).
- **Starting loadout:** Flicker, Hold Fast, Quick Cut, Feint, Echoing Blow
- **Identity:** cheap, flexible cards plus tools that attack Mnemos's model directly.
- **Relationship with Mnemos's learning:** tries to *resist being modeled*. Obscure and Forget act through defined hooks on Mnemos's memory (see §8). **Tests: can a player deliberately resist being modeled, and does Mnemos learn when NOT to gamble on Kairos?**
- **Build A — Bait (punish Kairos):** Feint, Exploit the Gap, Patient Knife, Obscure. Invite Kairos, dodge it, hit the Staggered boss.
- **Build B — Many Faces (variety tempo):** Thousand Faces, Quick Cut, Slip Away, Forget. Mix categories every turn for bonus energy and stay unreadable.

---

## 4. Cards (36)

Columns: **Cost · Type · Rarity · CD/keyword · Tag · Effect · Card+ · Enables.**
Every card's data also stores features for the Ghost (damage, block, heal, cost, type, tag, statuses applied) so the network can generalize to new cards.

### 4.1 Shared pool (12)

| Card | Cost | Type | Rarity | CD | Tag | Effect | Card+ | Enables |
|---|---|---|---|---|---|---|---|---|
| Flicker | 1 | Strike | Common (starter) | 1 | attack | Deal 6 | Deal 9 | baseline damage |
| Hold Fast | 1 | Technique | Common (starter) | 1 | defend | Gain 6 Block | Gain 9 Block | baseline defense |
| Echoing Blow | 1 | Strike | Common | Echo | attack | Deal 4 | Deal 6 | dumping spare energy; very predictable if spammed |
| Mend | 1 | Technique | Common | 3 | heal | Heal 8 (A-043: was 9) | Heal 11 | sustain across a run |
| Sharp Recall | 2 | Strike | Common | 1 | attack | Deal 12 | Deal 16 | big single hit, pairs with Exposed |
| Steady Breath | 1 | Technique | Common | — | setup | Gain 1 Energy. **Draw 1 card** (v1.3). **Consume** (A-018: cost 0 -> 1, Consume added) | Draw 2 | 4-energy turns for Rituals / bursts; digging for a card |
| Shield Bash | 2 | Strike | Uncommon | 2 | attack | Deal 7, gain 7 Block | 9 / 9 | hybrid turns that confuse Kairos |
| Weak Point | 1 | Technique | Uncommon | 2 | setup | Apply Exposed 2 | Cost 0 | burst setup for any class |
| Dull the Blade | 1 | Technique | Uncommon | 2 | setup | Apply Sapped 2, gain 3 Block | 6 Block | answers big Attack intents |
| Clean Slate | 1 | Technique | Uncommon | 3 | setup | Remove your Exposed, Sapped and Venom | also gain 5 Block | answers Mnemos debuff turns |
| Last Light | 2 | Technique | Rare | Consume | heal | Heal 16 (A-043: was 20) | Heal 22 | one emergency comeback per fight |
| Kindled Will | 2 | Ritual | Rare | Ritual | setup | Gain 2 Might | Gain 3 Might | scaling for any attack build |

### 4.2 Bastion (8)

| Card | Cost | Type | Rarity | CD | Tag | Effect | Card+ | Enables |
|---|---|---|---|---|---|---|---|---|
| Rampart | 2 | Technique | Common (starter) | 1 | defend | Gain 12 Block | 16 Block | core defense, feeds Bulwark |
| Answer in Kind | 1 | Strike | Common (starter) | 1 | attack | Deal 4; +4 if you have Block | 6 / +5 | rewards blocking first |
| Stand Unbroken | 1 | Technique | Common | 2 | defend | Gain 8 Block; +4 if Mnemos's intent is an Attack | 10 / +5 | reading intents (Thornfort) |
| Bulwark Slam | 1 | Strike | Uncommon | — | attack | Deal damage equal to your Block | +4 damage (A-043: was cost 0) | Living Wall payoff |
| Thornwall | 1 | Ritual | Uncommon | Ritual | setup | Whenever Mnemos hits you, deal 3 damage back | 5 back | Thornfort core |
| Reprisal | 2 | Strike | Uncommon | 2 | attack | Deal 11 + the HP you lost during Mnemos's last turn (A-043: was 8) | Deal 15 + | comebacks, punishes big hits |
| Iron Memory | 2 | Ritual | Rare | Ritual | setup | At the start of your turn, gain 4 Block | 6 Block | Living Wall engine |
| Unyielding | 2 | Technique | Rare | Consume | defend | Gain 25 Block (A-043: was 30) | 34 Block | survive a phase-2 burst or Kairos |

### 4.3 Hexweaver (8)

| Card | Cost | Type | Rarity | CD | Tag | Effect | Card+ | Enables |
|---|---|---|---|---|---|---|---|---|
| Seep | 1 | Technique | Common (starter) | 1 | setup | Apply 3 Venom | 4 Venom | Rot core |
| Hex Bolt | 1 | Strike | Common (starter) | 1 | attack | Deal 5; +3 if Mnemos has Exposed, Sapped or Venom | 7 / +3 | basic payoff for any status |
| Wither Hex | 1 | Technique | Common | 2 | setup | Apply Sapped 2 | Sapped 3 | defensive setup |
| Festering Mark | 1 | Technique | Uncommon | 2 | setup | Apply Exposed 1 and Venom 2 | Venom 4 | bridges both builds |
| Bloom of Rot | 1 | Technique | Uncommon | 2 | setup | Double Mnemos's Venom | Cost 0 | Rot burst |
| Venom Shroud | 1 | Ritual | Uncommon | Ritual | setup | At the start of your turn, gain Block equal to Mnemos's Venom | Cost 0 | Rot defense |
| Crescendo | 2 | Strike | Rare | 3 | attack | Deal 12 + 5 per different status on Mnemos (A-043: was cost 3, Deal 10) | Deal 16 + 5 | Unravel payoff |
| Eclipse | 2 | Ritual | Rare | Ritual | setup | Gain 2 Might; your attacks on an Exposed Mnemos also apply 1 Venom | 3 Might | Unravel engine, links both builds |

### 4.4 Trickster (8)

| Card | Cost | Type | Rarity | CD | Tag | Effect | Card+ | Enables |
|---|---|---|---|---|---|---|---|---|
| Quick Cut | 0 | Strike | Common (starter) | 1 | attack | Deal 4 | Deal 6 | free damage, cheap category mixing |
| Feint | 1 | Technique | Common (starter) | 3 | defend | Gain 4 Block. If the intent is Kairos, **reveal which move it predicted** | Cost 0 | seeing the counter and switching your play |
| Slip Away | 1 | Technique | Common | 1 | defend | Gain 10 Block (A-036: was 7) | 13 Block | reliable defense; fully blocking a beast Startles it |
| Obscure | 1 | Technique | Uncommon | 2 | setup | Gain 5 Block. Next turn, Mnemos is too unsure of you to use Kairos (its confidence is halved) | 8 Block | makes Kairos a bad gamble |
| Exploit the Gap | 2 | Strike | Uncommon | 2 | attack | Deal 11; triple damage if Mnemos is Staggered (A-043: was 9) | Deal 14 | Bait payoff |
| Patient Knife | 1 | Strike | Uncommon | Echo | attack | Deal 3, +3 for each Kairos miss this fight | 4 / +3 | Bait scaling |
| Thousand Faces | 1 | Ritual | Rare | Ritual | setup | Each turn you play cards with 3+ different tags, gain 1 Energy next turn | Cost 0 | Many Faces engine |
| Forget | 1 | Technique | Rare | Consume | setup | Mnemos forgets your last 3 turns and can't use Kairos on its next 2 turns | Last 5 turns | resets a habit Mnemos just learned |

---

## 5. Relics (5) — keepsakes

**Act mode (v1.4, A-022):** the five below are the "classic" keepsakes; the act mode has 27 in
`engine/data/relics.json` in four tiers (common / uncommon / rare / boss). Keepsakes marked `stacks` can be owned
more than once and their effect is multiplied by the number of copies (two Acorn Charms = +2 Block a turn); the
others leave the pool once owned. Boss keepsakes are strong with a drawback (four give +1 Energy every turn and take
something away: no resting at campfires, Weary on turn 1, smaller card rewards, enemies start with Block). Effects
are data: `{hook, op, amount}` run by `engine/keepsakes.py` (hooks: turn_start, card_played, hit, hp_hit, heal,
fight_won, pickup, passive). The old path and the stretch map still offer only the five classic keepsakes.

Offered after rounds 3 and 6: pick 1 of 2 random relics (or skip).

| Relic | Effect | Supports |
|---|---|---|
| Cracked Hourglass | +1 Energy on turn 1 of every fight | Ritual-heavy openers (Iron Memory, Eclipse, Thousand Faces) |
| Mourning Veil | The first time each fight you drop below 30% HP, gain 12 Block | Comebacks, Bastion Thornfort, Reprisal |
| Glass of Lethe | The first Kairos each fight automatically misses | Trickster Bait; any class that fears Kairos |
| Ink of Ruin | Statuses you apply last +1 turn; Venom you apply +1 | Hexweaver (both builds), Weak Point / Dull the Blade users |
| Seventh Slot (A Bigger Basket) | Draw 1 extra card each turn (v1.3; was "equip up to 7 cards") | Run variety, hybrid builds |

---

## 6. Mnemos, the One Who Remembers

### 6.1 Stats

HP is full at the start of every fight and grows by round.

| | Tier 0 | Tier 1 | Tier 2 | Tier 3 |
|---|---|---|---|---|
| HP (round r) | 60 + 4(r−1) | ×1.15 | ×1.30 | ×1.45 |
| Damage multiplier | ×1.0 | ×1.1 | ×1.2 | ×1.3 |
| Attack bonus per round | +1 every 2 rounds | same | same | same |
| Between-round training budget (CP4) | 15 s | 30 s | 45 s | 60 s |

Round 1, Tier 0: 60 HP. Round 8, Tier 3: about 128 HP. Ward and Guarded Strike Block do not scale.

### 6.2 Intent pool (same for every class)

The pool is identical for all classes so one network can learn them all and the experiment is clean. What changes is *which* intents Mnemos learns to pick against each player.

| # | Intent | Icon | Effect (round 1, tier 0) |
|---|---|---|---|
| 1 | Strike | sword | Attack 7 |
| 2 | Crush | sword (big) | Attack 11 (never twice in a row) |
| 3 | Barrage | sword ×3 | Attack 3 ×3 (each hit checks Block; Might applies per hit) |
| 4 | Ward | shield | Gain 14 Block (protects during your next turn). **Halved for each Ward in a row right before it (CP4): 14 → 7 → 3.** The intent shows the reduced number. |
| 5 | Guarded Strike | sword + shield | Attack 5, gain 7 Block |
| 6 | Gather | arrow up | Gain 2 Might |
| 7 | Unravel | skull | Apply Exposed 2 to you |
| 8 | Drain | skull + sword | Attack 4, apply Sapped 2 to you (counts as an Attack intent) |
| 9 | Blight | skull (green) | Apply Venom 4 to you **Halved for each Blight in a row right before it (CP4): Venom 4 → 2 → 1.** |
| 10 | **Kairos** | glowing eye "?" | Predict-and-counter (§6.3). Cooldown 3 turns, never on turn 1 |
| 11 | Recall *(phase 2 only)* | eye + card | Uses your **most-played card this fight** against you: a Strike hits you for its damage, a Block card gives Mnemos its Block, a heal heals Mnemos for half, a status card applies its status to you |

### 6.3 Kairos

When Mnemos chooses Kairos it secretly commits to a prediction of your turn's **category** (attack, defend, heal or setup) and the matching counter. You see only the "?" eye.

| Prediction | Counter (if correct) |
|---|---|
| attack | **Turnabout:** reflects 75% of the damage you dealt this turn (minimum 9) |
| defend | **Shatter:** removes all your Block, then deals 12 |
| heal | **Unmend:** deals 9 + twice the HP you healed this turn |
| setup | **Unweave:** removes Mnemos's Exposed, Sapped and Staggered, **halves** its Venom, then deals 12 |

- **A landed counter is a critical hit (CP4, approved 2026-11-08):** its final damage is **doubled** (`kairos.hit_mult` = 2). Order: the counter's base (× tier damage multiplier, rounded down), + Might, × Sapped/Exposed/Staggered, **then ×2**. The whole counter is doubled, including Turnabout's reflect and minimum and Unmend's per-heal bonus. Block then absorbs the doubled hit (except Shatter, which removes Block first). A miss deals no damage. **A single Pounce deals at most 30** (`kairos.max_damage`, CP4: without it a crit stacked with Might and Exposed reached 100, a one-shot). Reason: measured in CP4, a landed Pounce averaged ~15 damage vs ~23 for Barrage, so the trained network never gambled. The Kairos numbers above were raised in the same review (8→12, 6→9, reflect 50%→75%, minimum 6→9). A first try with them doubled AND the ×2 made Greymaw win 73% of fights and bots 0% of runs, so they were toned back to the middle.

- **The guess is sampled (v1.2):** confidence decides *whether* Mnemos gambles. The predicted category is then drawn from its beliefs: if it thinks "attack 70%, defend 20%, ...", it guesses attack about 70% of the time. A mostly-predictable player can still slip through.
- **Shown to the player (v1.2):**
  - **Certainty** is The Eye's glow, 0–3, showing how sure Mnemos is about your next move.
  - **"Kairos possible next turn / not for N turns"** shows the cooldown.
  - **"Eyes"** now only means the habit eyes Mnemos has opened (§7).
- **Correct:** counter resolves, "PREDICTED" stamp, The Eye flares.
- **Wrong:** Kairos misses completely; Mnemos is **Staggered** (takes +50% damage during your next turn).
- **Confidence:** Mnemos tracks how sure it is. In CP1 (scripted) confidence = how often you played the predicted category in similar situations (§8). It only uses Kairos when confidence ≥ 0.80 (0.55 until CP4: with the stronger CP4 Pounce it made bots win only ~1–3% of runs) **+ 0.10 per Kairos miss this fight** (it grows cautious after being fooled; the CP4 network must learn this on its own). From CP4, the network receives the Ghost's confidence as an input and must **learn** when to gamble.

### 6.4 Phase change: "The Third Eye Opens" (below 50% HP, once per fight)

- **Effect:** Mnemos removes its Exposed and Sapped (not Venom), gains 1 Might, unlocks **Recall**, and Kairos cooldown drops from 3 to 2.
- **Visual:** body cracks with violet light, background tint shifts from slate to dark violet, a large central eye opens over 3 frames, all habit eyes snap open at once.
- **Sound:** low drone swell, glass crack.

### 6.4b Enrage (v1.2)

From **turn 15** of a fight, Mnemos gains **+2 Might** at the start of each of its turns. Long fights become dangerous, so pure stalling never works. It also adds a late-fight swing.

### 6.5 Scripted policy (CP1 only)

Until the neural network replaces it in CP2, Mnemos picks intents by seeded weighted random with simple rules:

1. If Kairos is ready, it is turn 3+, and confidence ≥ 0.80 → Kairos (predicting the most likely category).
2. Otherwise weighted pick: attacks 55%, Ward/Guarded 20%, Gather 8%, debuffs 17% (Recall 15% in phase 2, taken evenly from the others).
3. Never the same attack intent 3 times in a row; Gather at most once every 3 turns.
4. **Habit counters:** each unlocked intel line (§7) shifts the weights in a defined way (e.g., "heals below 40%" raises Kairos-heal and Blight when you are low). This makes "It has come prepared" *true* even before the network exists.

---

## 7. Intel line library

Intel lines are produced by `engine/habits.py`, which measures the player's logged decisions. A line unlocks only when its trigger is met **and** the minimum sample size is reached. Each unlocked "major habit" opens a new eye on Mnemos (max 8). `{card}` fills in from data.

| # | Intel line | Exact trigger (measured) | Min sample | Scripted counter (CP1) |
|---|---|---|---|---|
| 1 | "Mnemos has noticed you heal below 40% HP. It has come prepared." | ≥70% of your turns below 40% HP include a heal card (v1.2: any heal card counts, not only majority-heal turns) | 5 such turns | Kairos-heal (Unmend) weight ×3 when you are below 40% |
| 2 | "You raise your shield whenever it raises its blade." | ≥80% of turns facing an Attack intent ≥12 are `defend` turns | 6 | More Unravel/Blight on turns it would have attacked; Kairos-defend |
| 3 | "You always strike first. Mnemos will be ready." | first card of the fight is a Strike in ≥80% of fights | 3 fights | Ward or Guarded Strike on turn 1 |
| 4 | "Mnemos has memorized {card}." | {card} is played in ≥60% of your turns | 10 turns | Recall weight ×2; Kairos predicts {card}'s tag |
| 5 | "You open every battle with {card}." | {card} played on turn 1 in ≥75% of fights | 3 fights | Turn-1 intent counters {card}'s tag |
| 6 | "Its shield does not stop you. It notices." | ≥70% of turns facing a Ward intent are still `attack` turns | 5 | Ward → Guarded Strike / Kairos-attack (Turnabout) |
| 7 | "You prepare before you strike. Mnemos watches the preparation." | a `setup` turn precedes ≥60% of your turns that play a 2+ cost Strike | 5 | Big attacks and Kairos-setup (Unweave) on setup turns |
| 8 | "You wake your rituals at once. Mnemos strikes before they settle." | all Rituals played within turns 1–2 in ≥80% of fights | 3 fights | Crush on turn 1–2 |
| 9 | "When the Eye asks, you hide." | ≥70% of Kairos turns are `defend` turns | 4 Kairos turns | Kairos-defend (Shatter) weight ×3 |
| 10 | "You pounce on weakness." | ≥85% of turns while Mnemos is Exposed are `attack` turns | 5 | Ward when Exposed; Kairos-attack (Turnabout) |
| 11 | "Wounded, you turn to stone." | after losing ≥15 HP in one Mnemos turn, ≥75% of next turns are `defend` | 4 | Debuff or Kairos-defend after a big hit |
| 12 | "{cardA}, then {cardB}. Always." | {cardA} then {cardB} in the same turn in ≥60% of turns where both are available | 6 | Kairos predicts the pair's dominant tag |
| 13 | "Cornered, you lash out." | ≥80% of turns below 30% HP are `attack` turns | 4 | Kairos-attack (Turnabout) when you are low |
| 14 | "When it stumbles, you charge." | ≥80% of turns right after a Kairos miss are `attack` turns | 3 | Ward after its own Kairos miss |
| 15 | "You move to a rhythm. Mnemos hears it." | your turn category is predicted by the category 2 turns earlier with ≥70% accuracy | 8 | Kairos uses the rhythm prediction (confidence bonus) |
| 16 | "You leave power unspent." | ≥40% of turns end with 1+ unused energy | 8 | More Crush (you are holding back anyway) |
| 17 | "You retreat to the Sanctum when wounded." | chose Sanctum every time HP was below 50% at a path choice | 3 choices | Blight and Drain earlier in fights (attrition) |
| 18 | "You hold your deck close. Few new faces." | skipped ≥60% of drafts | 3 drafts | Kairos confidence bonus (your deck is familiar) |

| 19 | "You only know how to strike." | ≥85% of all your turns are `attack` turns (added v1.2) | 10 | Kairos-attack (Turnabout) bias; Ward ×2 |

**This turn counts as (v1.2):** while you play, the screen shows which category your turn will be recorded as. The Intel screen shows how Mnemos labelled your last 3 turns.

**Display rule (v1.1):**
- A line is **shown** only while its current rate meets its trigger, so it's always true when you read it.
- Once a habit unlocks, its **eye** stays open until the rate drops below *half* the trigger. While between half and the full trigger, the line is "fading": the eye is still open but the line is hidden.
- Mnemos only counters habits whose lines are currently shown.
- The "opener" line (#5) measures the **first** card played on turn 1.

### 7.1 Relearning lines

Trigger: Mnemos's prediction accuracy over the last 2 fights drops **≥20 points** below its rolling average, **or** an unlocked habit's measured rate falls below half its trigger threshold.

- "You have changed. Mnemos is relearning you." (accuracy drop)
- "The pattern broke. Mnemos closes an eye." (one habit lost: that eye closes)
- "You are not who you were. Mnemos studies you again." (2+ habits lost in one round)
- "It does not know you anymore. Not yet." (accuracy below 40% after having been above 60%)

---

## 8. Mnemos's memory (CP1 scripted version, AI hooks)

- **Decision log:** every player turn is logged with: game state, the **visible intent at that moment**, cards played (in order), energy spent, turn category, HP before/after. Every path choice is logged too (Draft / Forge / Sanctum / Relic / Skip). Synthetic runs go to `data/synthetic/`.
- **CP1 predictor:** a frequency counter (not a neural network): "in situations like this (intent type, HP band), how often did the player do each category?" Its best guess and confidence drive Kairos. The Ghost network replaces this in CP3 behind the **same interface**: `predict(state) → (category, confidence)`.
- **Trickster hooks** (defined interface, never hidden sabotage):
  - `memory.scale_confidence(factor, turns=1)` ← Obscure (factor 0.5)
  - `memory.forget_recent(n_turns)` ← Forget (3, or 5 upgraded)
  - `memory.reveal_prediction()` ← Feint (shown to the player only)

---

## 9. Run structure

1. **Class select** (Bastion / Hexweaver / Trickster) and **tier select** (0–3, only tiers you've beaten +1 unlocked).
2. **8 rounds**, each a fight against Mnemos (full HP, scaled by round and tier). Your HP carries over.
3. After each won fight (rounds 1–7):

| After round | Choice |
|---|---|
| 1, 2, 4, 5, 7 | **Draft** / **Forge** / **Sanctum** (pick one) |
| 3, 6 | **Relic** (pick 1 of 2, or skip), then rest: heal 15% of max HP |

- **Opening draft (v1.3):** before round 1, pick 1 of 3 three times (no skip). Not a path choice (not in the path log).
- **Draft:** 3 cards from your class + shared pool (copies of cards you own can appear), weighted Common 60% / Uncommon 30% / Rare 10%. The pick is **added** (no cap, no replacing, v1.3). **Skip** gives +5 max HP and your next draft shows 4 cards. Skipping keeps your deck thin (your best cards come up more often) and familiar to Mnemos, which is the trade-off.
- **Forge:** upgrade one equipped card to Card+ (each card once).
- **Sanctum:** heal 30% of max HP.
- **Catch your breath (CP4, 2026-11-11, decision A-005):** after every **won** fight except the last, before the choice above, you recover a share of your max HP: **50% at tiers 0 and 1, 40% at tier 2, 30% at tier 3** (briefly 40/40/32/24 in A-017; back to 50/50/40/30 in A-018 because the beasts on the node map wear Red down between Wolves) (`tiers.N.rest_heal` in `engine/data/mnemos.json`). Reason: HP carries over, and a fight against the trained wolf costs most of an HP bar, so round 2 was a cliff (bots won 0.2% of runs). The rest changes no fight, only how hurt you are when the next one starts. Measured with it: bots win about 16% of tier-0 runs and about 5% at tier 1.
4. Before each fight from round 2: **Study** ("Mnemos is studying you...") then **Intel** screen.
5. Win round 8 → victory. Lose any fight → run over ("Mnemos remembers you.").

### 9b. Act mode (v1.4, decisions A-019 to A-023; the web game's default)

`Run(map=True)`. The 8-round run above is still `Run(map=False)`; the A-016 stretch map is `Run(map="stretch")`.
All numbers are in `engine/data/acts.json`.

1. **Three acts** (The Edge of the Village, The Deep Wood, Grandmother's House). Each act is ONE map, all visible:
   a start node, **12 rows** of 3-4 nodes (paths branch and merge, no dead ends), then the **act boss: the Wolf**.
   Row 1 = beast fights, row 6 = a **treasure** (a keepsake), row 12 (before the boss) = a **campfire**.
   Other rows: fight 50 / elite 12 (from row 5) / campfire 14 / clearing 12 (folk on) / hunt 6 (rivals on, max 1 per
   act) / draft 6. No two campfires and no two elites one after the other on a path.
2. **The Wolf** is the act boss (built as round 3 / 6 / 8 with HP x1.05 / x1.45 / x2.6 on top of the tier; act 3
   was x1.6 until A-029) and
   **stalks** Red once per act: one optional Wolf node in rows 5-10 (built as round 2 / 4 / 7, HP x0.9 / 1.0 / 1.1),
   which pays like an elite. Its age shows the act (young / grown / ancient; `wolf_age` in the public state).
3. **Beasts and elites** scale with a level (1 + 3 per act + 1 per 4 rows) and per-act multipliers (beasts HP
   x0.75 / 0.9 / 1.05, damage x0.75 / 0.9 / 1.0; elites HP x0.85 / 0.95 / 1.0, damage x0.85 / 1.0 / 1.0).
   **Elites**: 3 per act, about 1.6x a beast's HP, one trait each (Frenzy, Thick Hide, Filthy Beaks, Marsh Breath,
   Stubborn, Mending Dust, Thorn Coat, Thief of the Night, Evil Eye).
4. **Rewards:** every won fight = a card reward (3 cards or Skip for +5 max HP, as before). Elite or stalk Wolf =
   + one keepsake (tier rolled common 50 / uncommon 33 / rare 17). Act boss = a **rare** card reward + choose 1 of 3
   **boss keepsakes**.
5. **Healing:** no "catch your breath" after fights. **Campfire:** rest (heal 30% of max HP) **or** forge (upgrade a
   card). **After an act boss:** heal all missing HP at tiers 0-1, 75% of it at tiers 2-3. Keepsakes heal too.
6. **Losing:** to the Wolf (stalk or boss) ends the run. To a beast, elite or rival: an escape (A-018): Red walks on
   with max(HP, 25% of max HP) and no reward (`lose_ends_run` in acts.json).
7. **The Wolf watches every fight (A-019, A-023):** beast, elite and rival fights use the run's memory, so their
   turns feed the Ghost and the intel. After each of them the Ghost does a **light study** (3 training steps, no
   screen); before each Wolf fight the **full study + intel** screen as before. In non-Wolf fights the Ghost also
   logs its guess each turn (a "shadow" prediction, never used by the beast) so the experiment can measure it in
   every fight. Wolf fights are numbered in order (`wolf_fight`) for the analysis.

### 9c. Thread and the Peddler (v1.5, decisions A-026 to A-030; act mode only)

Like Slay the Spire's gold and shop (mechanics only; names and content are ours). Numbers in `engine/data/acts.json`
(`thread`, `peddler`); code in `engine/run.py` ("Thread and the Peddler"). The old path and the stretch map have no
thread and no Peddler.

1. **Thread** is the run's money. Red starts each run with **99**. Every **won** fight drops thread (a random amount,
   inclusive): beast or rival **10-20**, elite or the stalking Wolf **25-35**, an act boss **95-105** (not after the
   last one: the run is won). A lost fight drops nothing. The drops use their own random stream (`{seed}-thread`).
   `state.thread`; each act-mode `path_log` entry has `thread`; `fight_log` entries of won fights have `thread`.
2. **The Peddler** is a map stop (`kind: "peddler"`), weight 5 of the drawn rows (~5% of nodes), never two in a row,
   and **every act has at least one in rows 7-11** (if the dice gave none there, one beast-fight node there becomes the
   Peddler, on some lane only). Its stock comes from the node's own generator (`{seed}-peddler-{node}`):
   - **5 cards** from the class + shared pool (rarity-weighted like a Draft, no two the same). Price: common 45-55,
     uncommon 68-82, rare 135-165. **One card is on sale at half price.**
   - **3 keepsakes** (tier rolled 50/33/17 like a chest; owned non-stacking ones are never offered). Price: common
     143-157, uncommon 238-262, rare 285-315.
   - **Remove a card:** 75 thread, +25 for every later removal in the run; once per visit; never below 5 cards.
   - Red may buy as much as she can afford, in any order, then **leave** (leaving without buying is fine).
   Actions: `{"type": "buy", "item": "card"|"keepsake", "index": i}`, `{"type": "remove", "slot": i}`,
   `{"type": "leave"}`; `state.peddler` = the stall with today's prices, `sold`, `can_buy`, the removal price.
   Leaving writes one `path_log` entry (`choice: "peddler"`, `thread_in`, `spent`, `bought`, `removed`, `stock`).
3. **Thread keepsakes** (data hooks, A-028): **Magpie Feather** (common, stacks): won fights drop 25% more thread;
   **Spool of Red Thread** (common, stacks): gain 60 thread; **The Peddler's Favour** (uncommon): everything the
   Peddler sells (removal too) costs 25% less.
4. **Bots** (synthetic only): walk to the Peddler with 75+ thread; remove the weakest basic card (Hazel Switch /
   Hold Fast) if they can, else buy the highest-tier affordable keepsake, else the best card that beats their deck's
   average card, else leave.

### 9d. Mysteries: the ? stops (v1.6, decision A-031; act mode only)

Like Slay the Spire's ? rooms (mechanics only; every event, name and word is ours). Text and choices in
`engine/data/events.json`, odds in `engine/data/acts.json` (`node_weights.mystery`, `mystery`), code in
`engine/mysteries.py` (content) and `engine/run.py` ("Mysteries").

1. **The ? node** (`kind: "mystery"`) has weight 30 in the drawn rows (fight went 50 -> 40, campfire 14 -> 12), so
   about **22% of all nodes** are ?s (Slay the Spire: ~22%). The fixed rows and the elite / campfire / treasure /
   Peddler rules are unchanged.
2. **What a ? turns out to be** (the node's own generator, `{seed}-mystery-{node}`): an **event 85%**, a **beast
   fight 10%**, the **Peddler 3%**, a **chest 2%**. Fixed odds (Slay the Spire raises the fight chance each time it
   does not happen; we keep it simple). An event comes from this act's pool + the shared pool and is met **at most
   once per run**; when none is left, the ? is a beast fight.
3. **12 events** (3 per act + 3 shared), each 2-4 sentences with 2-3 choices. Every event has a choice anyone can
   take ("walk on"). A choice with `requires` (thread to pay, HP to lose, a card to remove/upgrade) is only
   selectable when Red can pay; the screen shows it locked otherwise.
4. **Outcomes are data** (ops done in order): heal (share of max HP), lose HP (never below 1), max HP up or down,
   gain/pay thread, a random card of a rarity, a card reward (choose 1 of 3, optionally rare only), upgrade a card
   (Red picks) or random cards, remove a card (Red picks, never below 5 cards), transform a card (Red picks; it becomes
   a random other card of the class + shared pool), a keepsake (a tier, or rolled 50/33/17), a **debuff for the next
   fight** (Torn or Weary 2, applied like an elite's Curse; there are no curse cards), a **fight** with a beast or an
   elite (normal fight rewards), and a **gamble** (`chance`: p, pass ops, fail ops, rolled on the node's generator).
5. **Logging (experiment):** one `path_log` entry per event: `choice: "event"`, `event` (id), `option` (the choice's
   id), `outcome` (short strings such as `"hp:-6"`, `"removed:flicker"`, `"chance:pass"`). Every act-mode entry made on
   a ? node also has `mystery` = what it turned into (`event` / `fight` / `peddler` / `treasure`). A fight started by an
   event logs its own entry after the event's. `summary.acts.events` lists them all.
6. **Interface:** phase `"mystery"`; `state.mystery = {id, title, text, choices: [{index, id, label, hint,
   available}], card_op, card_slots}`; actions `{"type": "mystery", "choice": i}` then (for remove / upgrade /
   transform) `{"type": "mystery", "slot": i}`. Events `mystery_roll`, `mystery_result` (the text), `mystery_card`,
   `transform`. Pending debuffs: `state.next_fight_debuffs`.
7. **Bots** (synthetic): take a ? instead of a beast about half the time (75% when hurt or at the witching hour);
   in an event they score every offered choice by a rough value of its ops (keepsake > card/remove/upgrade > thread;
   HP losses count double when hurt; fights only when healthy) and take the best.

### 9e. The night (v1.6, decision A-032; act mode only)

Risk of Rain's timer, fitted to a node map. In a Slay-the-Spire map every path is the same number of stops, so the
"long way" to the Wolf is the **slow** way: many fights, long fights. The night counts that time.

1. **The night counter** starts at 0 in each act. **+1 for every stop** Red walks to and **+1 for every 2 turns** of
   every fight (rounded down per fight). Numbers in `acts.json` `night` (`per_stop`, `turns_per_hour`).
2. **Stages** (`from` = the night value it starts at):

   | Stage | from | Beast/elite HP | Beast/elite damage | Their thread drops |
   |---|---|---|---|---|
   | Dusk | 0 | +0% | +0% | +0% |
   | Dark | 12 | +10% | +5% | +10% |
   | Deep Night | 18 | +25% | +12% | +25% |
   | Witching Hour | 24 | +50% | +30% | +50% |

   The bonuses apply when a fight **starts** (on top of the act's multipliers). Rivals are not changed.
2b. **The night reaches the Wolf (A-034, the student's answer).** The act boss and the stalking Wolf get
   `boss_hp` more HP and `boss_dmg` more attack damage by the stage Red reaches them, and **campfires burn low**: a
   rest heals `rest` x max HP at that stage (the campfire screen shows the real amount):

   | Stage | Wolf HP | Wolf damage | Campfire rest |
   |---|---|---|---|
   | Dusk | +0% | +0% | 30% |
   | Dark | +0% | +0% | 30% |
   | Deep Night | +0% | +0% | 28% |
   | Witching Hour | +12% | +5% | 24% |

   Most routes reach the boss in Deep Night, so only the Witching Hour (the slow routes) grows the Wolf. To offset,
   the act 1-2 boss HP multipliers went 1.05 / 1.45 -> 0.95 / 1.35 (act 3 stays 2.6).

   Every Wolf `fight_log` entry records `night`, `night_stage`, `night_hp_bonus`, `night_dmg_bonus`: how late a
   player met the Wolf is a **new variable between players**, so the experiment must control for it.
3. **Dawn:** after an act boss the night drops to `carry_over` x its value (**0**: every act starts at dusk). The
   night at each act boss is logged (`summary.acts.nights`: `act`, `night`, `stage`).
4. **Logging:** every act-mode `path_log` entry has `night`; beast/elite `fight_log` entries have `night` and
   `night_stage`; a `night` event fires when a stage begins (`name`, `text`), a `dawn` event after a boss.
5. **Interface:** `state.night = {value, stage, id, name, text, next_at, stages, hp_bonus, dmg_bonus, thread_bonus}` in
   every act-mode state; the web map and fight headers show the stage name as text (art: to do).
6. **Bots:** no optional elite or stalk Wolf at the witching hour; ? stops more often then.

**Heal cards are rarer in act mode (A-033).** Like Slay the Spire keeps healing scarce: in every act-mode card offer
(opening draft, fight rewards, Draft stops, ? events, the Peddler) a heal-tagged card (Honey Cake, Grandmother's
Wine) has weight `heal_offer_weight` = 0.15 inside its rarity (other cards 1.0). Card numbers are unchanged; the old
path and the stretch map pick exactly as before.

### Difficulty tiers

| Tier | Mnemos HP | Mnemos damage | Training budget (CP4) | Extra |
|---|---|---|---|---|
| 0 | ×1.0 | ×1.0 | 15 s | — |
| 1 | ×1.15 | ×1.1 | 30 s | — |
| 2 | ×1.30 | ×1.2 | 45 s | Sanctum heals 25% instead of 30% |
| 3 | ×1.45 | ×1.3 | 60 s | Phase change at 60% HP instead of 50% |

**Act-mode clarifications (rules audit, 2026-11-17; pinned by `tests/test_audit_acts.py`):**
- The last act boss pays nothing: winning it wins the run (as in Slay the Spire).
- Class and Mortar-and-Pestle status bonuses also apply to statuses that keepsakes apply (Hexweaver + Nightshade
  Vial = 4 Poison; + Torn Ribbon = Torn for 2 turns).
- "Every Nth card" keepsakes stack their effect, not their rhythm (2 Copper Buttons = 8 Block every 4th card).
- Heal bonuses add before heal penalties (Drop of Honey + Cracked Hand-Mirror = (heal + 2) × 0.5).
- Mid-turn draws (cards, keepsakes) never reshuffle the discard (stops zero-cost draw loops); only the turn-start
  draw reshuffles. Open: Slay the Spire does reshuffle mid-turn; revisit with the Phase 2-3 retune.
- An empty treasure chest still writes a path_log entry (picked: null).

---

### 9f. Unlocks between runs (v1.7, decision A-035; the web game only)

- 16 items (8 cards, 8 keepsakes) are held back at first and open through 7 milestones in `engine/data/unlocks.json`:
  1 run finished (any result), Act 2 reached, 3 runs, 3 elites slain (over all runs), Act 3 reached, 5 runs, 8 runs.
  Every milestone is reachable without winning, so a new player has everything after about 8 runs.
- **Hunger** (the difficulty tiers 0-3): Hunger N+1 opens after a won run at Hunger N. Chosen on the class screen.
- The profile is a small dict of counts on the player's device (`wolf_unlocks` in localStorage): no names, no text.
- Sims, tests and the experiment pass no profile = everything unlocked; older seeds play out exactly as before.
  A run with a profile records `summary.unlocks` (milestones reached, items held back) in the playtest export.
  Playtest mode always plays Hunger 0.

### 9g. Build-variety cards (v1.8, A-047; act mode only)

12 more cards (3 per playstyle + 3 shared), listed with their numbers in `design/AUTONOMOUS_DECISIONS.md` A-047 and in
`engine/data/cards.json`. Each playstyle gains a third build: Defender "The Heavy Axe" (hold Block for big hits),
Poisoner "Herbal Remedies" (poison that keeps Red alive), Trickster "Many Small Cuts" (cheap multi-hits that work on
beasts). The old modes keep the original 36-card pool.

## 10. Juice list

| Moment | Look (320×180, palette only) | Sound |
|---|---|---|
| **Kairos lands** | Gold "PREDICTED" stamp slams in with a 1-frame white flash; 3 px screen shake; The Eye jumps to max glow; counter name types out | Deep "thoom" + glass chime |
| **Kairos misses** | The Eye flickers and dims to level 0; Mnemos recoils 2 px; red "STAGGERED" text; 1-frame violet flash on the player | Whoosh, cracked-glass tick |
| **New eye opens** | Screen dims (navy overlay); new eye opens over 3 frames at its anchor; intel line types out letter by letter | Single heartbeat, rising tone |
| **Relearning** | Habit eye closes over 3 frames; "You have changed…" in pale lavender; The Eye drops 2 levels | Descending chime |
| **Phase change** | Cracks of glow violet across the body, background slate → dark violet, central eye opens, all eyes snap open | Low drone swell |
| **Big hit (≥15)** | Hit flash (full white, 2 frames), 2 px shake, large red damage number | Heavy impact |
| **Fully blocked** | Blue "BLOCKED" pops, shield icon flashes | Metal clang |
| **Venom tick** | Green numbers drip down 4 px | Soft hiss |
| **Comeback win** (won after being below 30%) | Freeze 6 frames on the final hit, gold border flash, "UNBROKEN" stamp | Rising arpeggio |
| **Close win** (<25% HP) | Pale-gold vignette pulse | Sustained chord |
| **Run victory** | Mnemos's eyes close one by one; "Mnemos forgets… for now." | Quiet resolve |
| **Run defeat** | All eyes open and stare; "Mnemos remembers you." | Single low bell |
| **Card upgraded (Forge)** | Card frame flashes gold, "+" appears | Anvil ring |

---

## 11. Open questions for you

1. **Rounds per run:** fixed at 8 for every tier? (Alternative: 7 at tier 0 up to 10 at tier 3.)
2. **Kairos in CP1:** use the scripted frequency-counter Kairos now (so fun-testing includes the mind game), with the Ghost replacing it later?
3. **Cooldown model:** is "CD1 = once per turn, Echo = repeatable in a turn" the rule you want?
4. **Losing a fight ends the run**, and **HP carries over** between fights: both OK?
5. **Empty turn counts as `defend`** for Kairos (stops "pass to dodge Kairos"): OK?
6. **Skip reward:** +5 max HP and a 4-card next draft. Enough to make skipping real?
7. **Phase change removes Mnemos's Exposed/Sapped** (but not Venom). This hurts the Hexweaver Unravel build a little; keep or drop?
8. **Class names:** keep Bastion / Hexweaver / Trickster, or do you want memory-themed names (e.g., the Warden, the Hexweaver, the Masque)?
9. **Starting loadout of 4 cards** (2 shared + 2 class), max 6: OK?
10. **Recall** (Mnemos uses your most-played card against you): keep it as the phase-2 signature, or too confusing?
