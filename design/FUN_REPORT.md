# Fun Report

- **Round 1 (v0.0.2):** below. All 20 changes approved and applied 2026-11-07.
- **Round 2 (v0.0.3):** F1–F8 approved and applied 2026-11-08.
- **Round 3 (v0.0.4, final):** at the end of this file. **Verdict: ready to tag v0.1** after the honesty fixes G1–G4 (§R3.4).

---

# Round 1 (v0.0.2)

**Date:** 2026-11-07 · **Status:** approved (all of A–E applied in v0.0.3)
**Sources (all SYNTHETIC data — never experiment results):**
- `reports/sim_v0.0.2_full.json`: 72,000 runs (3 classes × 4 tiers × 6 bots × 1,000), scripted Mnemos, 46 s
- 4 persona playtests (`persona-playtester`, 3 runs each, logs in `data/synthetic/personas/`): Berserker, Mender, Planner, Deceiver
- `balance-analyst` (with in-memory what-if experiments, no files changed), `fun-critic`, `rules-auditor` (v0 + v0.2: 455 tests)

---

## 1. Scorecard

| Metric | v0.0.2 | Target | Verdict |
|---|---|---|---|
| **Run win rate** (all bots) | **0.02%** (≈15 of 72,000) | winnable | ❌ overrides everything else |
| Avg rounds cleared | 0.84 / 8 | — | ❌ |
| Player fight win rate by round | R1 65% → **R2 22%** → R3 25% → R4 16% | smooth curve | ❌ cliff at round 2 |
| Close-game rate | 34.7% | ≥ 40% | ⚠️ below, and inflated by lopsided fights |
| Comeback rate | 41.4% | track | — (can't judge in a dying game) |
| Meaningful choices / turn | 3.95 | ≥ 3 | ✅ on paper; personas say choices *feel* obvious |
| Fight length | 8.4 turns | 5–10 | ✅ overall; ❌ Bastion turtle 13–16, Hexweaver combo 4 |
| Dominant strategy | none flagged | none > 60% | ⚠️ can't measure: almost no winning runs |
| Dead cards | Bloom of Rot, Forget | none | ❌ |
| Run variety | 0.34 | track | — (too few wins) |
| Class balance | 0.0 / 0.0 / 0.05% | within 10 pts | ⚠️ meaningless at ~0% |
| Kairos success | 80.8% (≈100% vs most bots, 45% vs Trickster) | far from 0% and 100% | ❌ solved one way or the other |
| Engine health | 0 crashes, 0 invariant failures, 0 timeouts | 0 | ✅ |

### Persona results (tier 0)
| Persona | Classes | Best result | One-line verdict |
|---|---|---|---|
| Berserker (all-in attack) | Bastion, Trickster | died in round 1 (×3) | Starter decks can't spend the 3rd energy: about 10 damage per turn max |
| Mender (heals when low) | Hexweaver, Bastion | round 3 | Mend heals too little for its slot; Sanctum is the only real healing |
| Planner (reads intents, builds) | Hexweaver, Bastion | **round 8** | Seep + Hex Bolt + block is a no-skill loop; Unweave wipes Venom plans |
| Deceiver (tricks the boss) | Trickster | **round 8** | Feint + playing the opposite dodged **26/26** Kairos |

### What works (keep it!)
- **Intel lines are honest.** Every persona confirmed the lines matched what they did ("Mnemos has memorized Flicker", 100% of 11 turns).
- **Mnemos visibly adapts.** After "When the Eye asks, you hide", Shatter landed 3 of 4 times. After "memorized Seep", Recall Seep appeared.
- The engine is solid: 635 tests, 0 crashes in 100k+ simulated runs.

---

## 2. Top 5 fun problems

### Problem 1: The game isn't winnable (round-2 cliff)
- **Evidence:** 0.02% run wins. Mnemos HP is 80 + 8 per round while player HP stays flat. Its attacks deal over 100 damage per fight.
- **Cause:** the balance-analyst tested *what-ifs* in memory. Turning Kairos off made bots do **worse** (misses give free Stagger turns). Raising the Kairos cooldown did nothing. The cause is raw Mnemos HP and damage scaling, not the AI.
- **Measured fix (package P1, healer + combo bots):**

| Tier | Run win rate | Rounds cleared |
|---|---|---|
| 0 | 31.9% | 5.5 |
| 1 | 22.5% | 4.8 |
| 2 | 6.7% | 3.6 |
| 3 | 3.6% | 2.9 |

### Problem 2: Kairos is solved from both sides
- **Mnemos side:** deterministic bots get read about 100% of the time, and the Berserker was read 8 of 8 times within 3 turns.
- **Player side:** Feint reveals the prediction, so the Deceiver dodged all 26. The scripted Mnemos never learns to stop gambling after misses, which is exactly the skill the CP4 network must learn.
- **"?" gives no information** without Feint, so for the other classes it feels like a coin flip.

### Problem 3: Starter decks and class loops
- **Damage:** the starter decks have 2 attacks at cooldown 1, so the 3rd energy point often has nothing to buy.
- **Bastion:** its starter deck can't deal enough damage, so fights take 13–20 turns.
- **Hexweaver:** "Seep + Hex Bolt + block" every turn is mindless but strong, and Unweave (Kairos vs setup) wipes its Venom with no counterplay.
- **Unravel spam:** stacks Exposed on the player up to 8, with no answer except Clean Slate.

### Problem 4: Card and path economy
- **Dead cards:** Bloom of Rot (4% pick rate) and Forget.
- **Healing:** Mend (heal 6) isn't worth a slot.
- **Paths:** Forge is chosen 1.5% of the time and Sanctum 53%. The path choice has become "heal or die".
- **Rounds 3 and 6** offer only a relic, with no heal: a hidden attrition spike.

### Problem 5: Honesty and readability of what Mnemos knows
- **Lines shown below their trigger rate:** a line stays visible until its rate drops below *half* the trigger (hysteresis, per the GDD), so "Always." can show at 54%. That reads as dishonest.
- **"You open every battle with X"** counts *any* card played on turn 1, not the first one.
- **Intent text doesn't explain statuses** (what does "Exposed 2" do to me?).
- **The Eye's confidence glow** (already in the design) isn't shown in the CLI, so "?" turns have no tell.
- **Some intel lines almost never unlock:** heal_low (1 time in 72k runs), turtle_after_hit (1), pounce_exposed (2).

---

## 3. What I'm NOT proposing (and why)
- **Tuning Kairos accuracy against the current bots.** They are perfectly predictable, so any number tuned against them would be wrong for humans. First add a noisy, human-like bot (C3).
- **The fun-critic's idea to make debuff bonuses "fresh only".** It isn't a bug: the auditor showed total damage payout is conserved. It's low severity.
- **Changing Sanctum's 30% heal or Forge rewards yet.** The path economy will shift after P1, so re-measure first.

---

## 4. Proposed changes for round 2 (please approve, edit or reject each)

**Legend:** 🧪 = measured in a what-if experiment. 💡 = a design proposal, not yet measured.

### A. Difficulty (Problem 1), from the balance-analyst, 🧪 measured
| # | Change | File / key | Old → New |
|---|---|---|---|
| A1 | Mnemos HP | `mnemos.json` `base_hp`, `hp_per_round` | 80 / +8 → **60 / +4** |
| A2 | Mnemos attacks about −30% | `mnemos.json` `intents.*.damage` | Strike 10→**7**, Crush 16→**11**, Barrage 4→**3**, Guarded 7→**5**, Drain 6→**4** |
| A3 | Kairos counters about −40% | `mnemos.json` `kairos.counters` | Turnabout 75%/min 10 → **50%/min 6**, Shatter 14→**8**, Unmend 10→**6** (+2×heal), Unweave 12→**8** |
| A4 | Hexweaver HP 💡 | `classes.json` | 66 → **70** |

### B. Starter decks and class loops (Problem 3), 💡
| # | Change |
|---|---|
| B1 | **Starting decks become 5 cards.** Bastion adds Shield Bash (damage *and* block). Hexweaver and Trickster add Echoing Blow (spends spare energy). Max stays 6, so there's still room to draft. |
| B2 | **Unweave halves Mnemos's Venom** instead of erasing it (it still removes Exposed/Sapped/Staggered). A read Hexweaver is punished, not reset. |
| B3 | **Cap Exposed and Sapped at 4 turns** on either side, so Unravel spam can't stack to 8. |

### C. Kairos as a real mind game (Problem 2), 💡
| # | Change |
|---|---|
| C1 | **Mnemos learns from misses (scripted version):** each Kairos miss raises its confidence threshold by +0.10 for the rest of that fight. It gambles less after being fooled. This is a hand-written preview of what the network must learn in CP4. |
| C2 | **Feint's cooldown goes 2 → 3**, so it can't cover every Kairos (Kairos comes about every 3 turns). |
| C3 | **Add a 7th bot, "noisy":** plays like Healer but makes a random legal choice 30% of the time, to stand in for a human. From now on, tune Kairos success against it, aiming for **55–70%**. |
| C4 | **Show The Eye's glow** (4 levels of Mnemos's prediction confidence) in the CLI and JSON state, as the GDD already specifies. "?" turns get a tell: bright eye = it's sure. |

### D. Card and path economy (Problem 4), 💡
| # | Change |
|---|---|
| D1 | **Mend:** heal 6 → **9** (Mend+ 9 → **12**). |
| D2 | **Bloom of Rot:** cost 2 → **1**, cooldown 3 → **2** (Bloom of Rot+: cost 0). |
| D3 | **Forget:** cost 2 → **1**, and it also **resets Kairos's cooldown**, so no Kairos for 3 turns. It becomes "make Mnemos lose its read on me". New engine hook: `mnemos.last_kairos_turn = turn`. |
| D4 | **Relic rounds (3, 6):** after choosing (or skipping) the relic, **heal 15% of max HP**, which removes the hidden attrition spike. |

### E. Honesty and readability (Problem 5), 💡
| # | Change |
|---|---|
| E1 | **An intel line is *shown* only while its current rate ≥ its trigger.** The eye still closes only below half the trigger (hysteresis for the eye, honesty for the text). |
| E2 | **"You open every battle with X"** measures the **first** card played on turn 1. |
| E3 | **Intent text explains statuses,** e.g. "Exposed 2 (you take +50% damage)". |
| E4 | **Re-check rare intel lines after A–D** (heal_low and others) before changing their thresholds. Better balance means more low-HP turns, so they may start firing on their own. |

### Suggested approval
Approve all of **A–E**. Then I'll apply them, re-run the full loop (72k sims, personas, analysts) and compare round 1 with round 2 in this report. That's round 2 of up to 3.

---

# Round 2 (v0.0.3)

**Date:** 2026-11-07 · **Status:** approved (F1–F8 applied in v0.0.4, GDD v1.2)
**Sources (SYNTHETIC):**
- `reports/sim_v0.0.3_full.json`: 84,000 runs, 7 bots (new: **noisy**, a human stand-in)
- the same 4 personas on the same seeds as round 1
- balance-analyst (what-ifs in memory), fun-critic, rules-auditor (748 tests pass, no spec mismatches)

## R2.1 Round 1 → Round 2

| Metric | Round 1 | Round 2 | Target | |
|---|---|---|---|---|
| Run win rate (all bots) | 0.02% | **15.3%** (t0 28.6 / t1 18.5 / t2 8.8 / t3 5.3) | winnable | ✅ |
| Healer bot, tiers 0–3 | ~0% | 48 / 33 / 19 / 14% | — | ✅ |
| **Noisy (human stand-in), tiers 0–3** | — | 38 / 24 / 11 / 5% | — | ⚠️ tier 3 harsh |
| Avg rounds cleared | 0.84 | **3.28** | — | ✅ |
| Round-2 fight win rate | 22% | **76%** (mild R3–R4 dip, 67–69%) | no cliff | ✅ |
| Dead cards | 2 | **0** | 0 | ✅ |
| Run variety | 0.34 | **0.66** | higher | ✅ |
| Path shares | Sanctum 53% / Forge 1.5% | Draft 34 / Sanctum 29 / Relic 23 / Forge 12 | no forced path | ✅ |
| Dominant strategy | unmeasurable | **none** | none > 60% | ✅ |
| Rare intel lines (heal_low) | 1 fire | 49 fires | appears | ⚠️ still rare |
| Meaningful choices / turn | 3.95 | 5.16 | ≥ 3 | ✅ (on paper) |
| Fight length | 8.4 | 7.3 turns | 5–10 | ✅ |
| Close-game rate | 34.7% | 29.3% | ≥ 40% | ❌ (see R2.3) |
| **Class balance** | meaningless | Bastion 23.5 / Hex 12.1 / Trick 10.4 (13-pt spread) | ≤ 10 pts | ❌ |
| **Kairos vs noisy bot** | — | 77.9% | 55–70% | ❌ |
| Timeouts | 0 | 235 (all Bastion × Adaptive turtle phase) | 0 | ❌ regression |
| Engine health | clean | clean (0 crashes / invariant failures) | 0 | ✅ |

### Personas (tier 0, same seeds)
| Persona | Round 1 | Round 2 | Headline |
|---|---|---|---|
| Berserker | 0/3, all died R1 | **1/3** (R8, R4, R3) | Viable, fragile, not dominant. Turnabout read it about 15/15 times |
| Mender | 0/3 (R3/R3/R2) | 0/3 but cleared **7/5/6** rounds | Mend now worth a slot. Two deaths with Mnemos at 6 and 2 HP |
| Planner | 0/3 (R6, R8) | **3/3** | "Probably too easy at tier 0." Best mind game seen (see below) |
| Deceiver | 0/3 | **2/3** | Feint still dodges covered Kairos, but uncovered ones hit 3/4. Resisting is "possible but not trivial" |

**The best moment so far (Planner):**
1. "When the Eye asks, you hide" unlocked.
2. Kairos switched to predicting *defend*, and Shatter punished the player's hiding.
3. The player switched to attacking on "?" turns, so Kairos missed and Mnemos was Staggered.
4. In a later run the "hide" habit faded and *"You have changed. Mnemos is relearning you."* appeared.

That's the whole design working: read → counter → adapt → relearn.

## R2.2 Top 5 remaining fun problems

1. **Mnemos punishes a habit it never told you about (breaks pillar 3).**
   - The Mender healed on every low-HP turn and got hit by Unmend, but "Mnemos has noticed you heal" never appeared.
   - **Cause:** a turn is categorized by *majority* energy, so "Mend + 2 attacks" counts as an *attack* turn. The heal habit can almost never be measured, even though the predictor still sees healing.
   - The Berserker also never got a plain "you always attack" line.
2. **Kairos is still mostly solved (77.9% vs the noisy bot, 91–94% vs deterministic bots).**
   - Number knobs (threshold, per-miss caution, cooldown) **don't move it**. Mnemos fires whenever its cooldown allows, so success is just how predictable the player is.
   - **Fix that works (measured):** Mnemos *samples* its guess from its belief distribution instead of always taking the top guess. Result: **70.8%** vs noisy.
3. **Class balance and tier curve.**
   - Bastion's block supply (about 61k damage blocked vs about 7k for the Hexweaver) drives a 13-point class gap.
   - The noisy bot clears Bastion tier 0 76% of the time but Hexweaver tier 0 only 11%.
   - Tier 3 is about 5% for the human stand-in.
4. **Close games: 40% looks unreachable.**
   - Both analysts agree you can't reach 40% without making the game nearly unwinnable (about 10% win rate).
   - Fights are decisive because blocking and healing players sit safely.
   - A late-fight swing helps more than more HP.
5. **Readability.** Players are confused by:
   - an invisible turn-category rule
   - "Eye" meaning two things (the 0–3 confidence glow vs the habit-eye count)
   - Kairos cadence never shown, so Feint timing is a guess
   - Forget's text: "no Kairos for 3 turns" really blocks only 2 Mnemos turns, 1 in phase 2
   - Obscure secretly making Kairos impossible next turn (0.5 < 0.55)

## R2.3 Not proposed (and why)
- **The analyst's full "package F"** (Mnemos HP 70 / +2 per round): the fun-critic warns it makes tiers 2–3 too hard for humans (noisy bot 9% / 3%). The class-HP part is proposed alone.
- **Hold Fast 6 → 7** (would narrow the human-like class gap): it makes tier 0 too easy unless Mnemos is buffed too. Revisit in round 3 if needed.
- **A "finisher" card for the Mender:** it's a design addition. Better judged with humans in CP5.

## R2.4 Proposed changes for round 3 (approve, edit or reject each)

🧪 = measured by the balance-analyst · 💡 = proposal · 🖥️ = text or UI only (no balance effect)

| # | Change | Why |
|---|---|---|
| **F1** 🧪 | Class HP: Bastion 80 → **76**, Hexweaver 70 → **80**, Trickster 70 → **80** | Class spread 13 → **6.3 pts** |
| **F2** 🧪 | **Enrage:** from turn 15 of a fight, Mnemos gains +2 Might at the start of each of its turns | Timeouts 235 → **0**. Adds a late-fight swing (helps close games) and kills turtle stalling |
| **F3** 🧪 | **Kairos samples its guess** from Mnemos's belief distribution (a 70% "attack" belief means it guesses attack about 70% of the time) instead of always taking the top guess | Kairos vs noisy 77.9% → **70.8%**, win rate unchanged. Also makes Mnemos a *gambler*, which is exactly what CP4's network must learn to do well |
| **F4** 💡 | **Heal habit measured by "played any heal card while below 40% HP"** (not majority energy). Add a 19th intel line, "always_attack": *"You only know how to strike."* (≥ 85% of turns are attack turns, min 10) | Mnemos never punishes a habit the player can't see. Fixes the pillar-3 break |
| **F5** 🖥️ | The CLI shows **"This turn counts as: ATTACK"** live while you play, and the Intel screen shows the **categories Mnemos recorded for your last 3 turns** | Makes the turn-category rule visible |
| **F6** 🖥️ | Rename the 0–3 glow to **"Certainty"**. **"Eyes"** now only means habit eyes. Add a **Kairos-ready pip** ("Kairos: ready" / "in 2") | Removes the two-meanings confusion. Lets players plan Feint |
| **F7** 🖥️ | Card text matches real behavior. **Forget:** "…and can't use Kairos for its next 2 turns." **Obscure:** "…Next turn Mnemos is too unsure to use Kairos." | Honesty (rules-auditor ambiguities 1 and 3) |
| **F8** ❓ | **Reframe the close-game target** in CLAUDE.md from "≥ 40%" to **"30–35%, plus comeback rate ≥ 35%"** | Your call: it's your ISP success criterion. Both analysts say 40% conflicts with "winnable" |

**Tier curve check:** after F1–F3 I'll check that **tier 3 stays at 10% or more for competent bots**, as the fun-critic asked. If it doesn't, I'll report it and won't change tier numbers without asking.

**Suggested approval:** all of F1–F7, and decide F8. Then round 3 (the last allowed round) re-runs the full loop, and if it's healthy, v0.1 gets tagged.

---

# Round 3 (v0.0.4) — final fun round

**Date:** 2026-11-08 · **Status:** awaiting approval of G1–G4 and the v0.1 tag (§R3.4)
**Sources (SYNTHETIC):**
- `reports/sim_v0.0.4_full.json`: 84,000 runs
- the same 4 personas on the same seeds
- balance-analyst ("ship as is"), fun-critic ("good enough to tag v0.1, no blocker"), rules-auditor (806 tests pass, no mismatches)

## R3.1 Three rounds compared

| Metric | v0.0.2 | v0.0.3 | **v0.0.4** | Target | |
|---|---|---|---|---|---|
| Run win rate (all bots) | 0.02% | 15.3% | **19.3%** | winnable | ✅ |
| Win rate by tier 0/1/2/3 | ~0 | 28.6/18.5/8.8/5.3 | **37.3/23.9/10.3/5.7** | descending | ✅ |
| Tier 3, competent bots | — | 14% | **14.7–17.6%** | ≥ 10% | ✅ |
| Avg rounds cleared | 0.84 | 3.28 | **3.72** | — | ✅ |
| Class spread | — | 13.1 pts | **5.3 pts** (21.9 / 19.5 / 16.6) | ≤ 10 | ✅ |
| Timeouts | 0 | 235 | **0** | 0 | ✅ |
| Dead cards / dominant strategies | 2 / n/a | 0 / none | **0 / none** | none | ✅ |
| Run variety | 0.34 | 0.66 | **0.67** | higher | ✅ |
| Fight length | 8.4 | 7.3 | **7.1** | 5–10 | ✅ |
| Comeback rate | 41.4% | 36.4% | **36.9%** | ≥ 35% | ✅ |
| Close-game rate | 34.7% | 29.3% | **29.3%** | 30–35% | ⚠️ 0.7 pt short |
| Kairos vs noisy bot | — | 77.9% | **~71–73%** | 55–70% | ⚠️ at the edge |
| Heal habit line fires | 1 | 49 | **344** | appears | ✅ |
| Engine health | clean | clean | **clean** | 0 | ✅ |

**Personas (tier 0, wins out of 3), rounds 1 → 2 → 3:**
- **Berserker:** 0 → 1 → 0, but now reaching rounds 4, 8 and 7. Read 30/30 by Kairos, which is correct for a 100% attacker. The new "You only know how to strike." line is accurate.
- **Mender:** 0 → 0 → **3**. The heal line is honestly absent: it healed on only 45–58% of low-HP turns with one Mend, below the 70% trigger.
- **Planner:** 0 → 3 → **3**. Played Kairos on purpose using the new readouts, with about 70% dodges. "Tier 0 is easy," which suits a new-player tier.
- **Deceiver:** 0 → 2 → **3**. Feint + opposite is still a solve (11/11). Obscure before Kairos-ready looks like a real counter.

**Why the two ⚠️ aren't fixed:**
- **Kairos vs the noisy bot:** loosening Kairos's gate doesn't lower its accuracy (about 70% floor), and tightening it raises accuracy.
- **Close-game rate:** every change that reaches 30% costs 3–8 points of win rate.

Tuning harder against bots would be overfitting synthetic data, so both are left for real players in CP5.

## R3.2 The pillars after three rounds
- **Mind game: mostly working.** Sampled Kairos turned Mnemos from a deterministic reader into a gambler, and players can now play against it on purpose. Weak spots: the Feint solve, and Hexweaver fights being too short for more than about one Kairos.
- **Your habits are your enemy: strong.** The round-2 break, where Mnemos punished a habit it never named, is closed.
- **Everything it knows, it shows: much better, not finished.** Four small honesty gaps remain (G1–G4 below).

## R3.3 Backlog for CP2+ (not blockers)
- **Kairos edge cases:** the Feint solve, and a 100% attacker always being read. The CP4 network's main design question.
- **Close-game rate:** look for a late-fight swing mechanic, not more HP.
- **Hexweaver Rot** kills in 3–5 turns, about one Kairos per fight.
- **A "Mnemos expects: attack 70%" readout:** a deliberate aid, or giving the mind game away?
- **Bot artifacts to retire:** Bastion turtle never attacks (0% wins), Hexweaver turtle 98% at tier 0.
- **Rare intel lines** (turtle_after_hit, skip_drafts): re-check with human data.
- **Habit bias can make a zero-evidence category guessable.** Document it or restrict it.

**Only real humans (CP5) can judge:**
- whether "?" turns feel like a read or a coin flip
- whether the honest silence about the heal habit feels fair
- whether about 5 meaningful choices per turn feel real
- whether "relearning" is noticeable
- the tier 0 → 3 curve and the class identities

## R3.4 Proposed: honesty fixes before tagging v0.1 (text and display only, no balance effect)

| # | Fix | Why |
|---|---|---|
| **G1** | **The enrage Might is included in the displayed intent damage** (and the intent says "Enraged") | Today "Strike 7" can hit for 9 from turn 15. It's the only place the game shows a false number |
| **G2** | **"This turn counts as"** shows "nothing played yet (an empty turn counts as DEFEND)" before your first card | It read as "Mnemos thinks I'll defend" |
| **G3** | **The Kairos pip says "Kairos allowed from next turn"** / "not allowed for N turns" | "Possible" read as "coming" |
| **G4** | **"It has come prepared" becomes visible:** when Mnemos's choice this turn was shaped by a shown habit, the event log says which one, e.g. "Mnemos has come prepared: *You only know how to strike.*" | Pillar 3: shows *when* intel changes its behavior |

Then: re-run pytest and a quick health simulation, and save the fun-metrics baseline as `reports/baseline.json`. On your approval, commit and tag **v0.1**.
