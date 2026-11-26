# What makes Slay the Spire fun, and what it means for The Wolf That Remembers

Research for the student's request (2026-11-18). Sources: Anthony Giovannetti's GDC 2019 talk *"Slay the Spire":
Metrics Driven Design and Balance* (via GDC's session page and interview write-ups), PC Gamer's *Best Design 2019*,
and design analyses of the game (links at the bottom). Some summaries of the talk are second-hand; the two metrics
below are from an interview with Giovannetti himself.

## The lessons

1. **Risk against reward, on every screen.** The map (safe path or elites), the card reward (take it or skip it to
   keep the deck lean), the campfire (rest or upgrade), the shop, and boss relics that are strong but cost something.
   Almost every choice is "how much danger will I take for how much power".
2. **Open information.** Enemy *intents* show what is coming, so each turn is a puzzle you can solve, not a guess.
   Losing feels like your own mistake, which makes you want to try again.
3. **A simple choice that is hard to make, right at the start (Neow).** Before the first fight you pick one blessing:
   small and safe, or a trade with a downside, or a gamble on a random boss relic. It makes every run feel different
   from the first minute.
4. **Potions.** One-use items you can save for an emergency or spend to win a fight now. They add comebacks and a
   "use it or keep it" decision on top of the cards.
5. **A lean deck is a strong deck.** Skipping cards and removing weak ones is as much a skill as adding good ones.
6. **Synergies make the run.** A few cards and relics that combine turn a run into "my poison run", "my block run".
7. **Balance by numbers.** Mega Crit tracked two numbers for every card: how often it is picked when offered, and
   how often it is in winning decks. A card nobody picks "is basically not a card", and a card in nearly every win
   is a problem.
8. **Short, readable fights; one more run.** Fights take minutes, runs under an hour, and unlocks and Ascension give
   a reason to start again.

## Where this game stands

| Lesson | Here | Notes |
|---|---|---|
| 1 Risk vs reward | ✅ | Routes, elites, the night timer (long routes face a stronger Wolf), boss keepsakes with a price, ? events, the Peddler |
| 2 Open information | ✅ | Intents. The Pounce hides only *which* counter, on purpose (it is the game's core idea) |
| 3 Opening choice | ✅ **new** | **Mother's Parting Gift** (A-041), below |
| 4 Potions | ✅ **new** | **Remedies** (A-042): 2 pocket slots, drop after fights, sold by the Peddler |
| 5 Lean deck | ✅ | Skip pays +max HP; the Peddler removes cards. The new "Travel Light" gift removes a basic card |
| 6 Synergies | ✅ | ≥2 build directions per class (GDD); Rituals |
| 7 Metrics balance | ✅ **new** | Card pass A-043: pick rate, win share and lift per card; 7 outliers fixed, class spread 8.4 -> 6.4 points. Heal cards stay strongest; rarely-picked setup cards wait for human data |
| 8 Short fights, one more run | ✅ | ~8 turns a fight, unlocks (A-035), Hunger tiers |

## Built now: Mother's Parting Gift (A-041)

Before the opening draft, Red's mother offers four gifts, one from each row of `engine/data/blessings.json`:

**Reworked in A-053:** the gifts are rolled fresh each run from a bigger pool (9 small, 7 trades, 5 gambles, each
trade or gamble paired with a random price) and shown as concrete things: the named card, keepsake or curse and the
exact numbers. Small gifts include choose 1 of 3 commons and two named remedies; trades include choose 1 of 3 rares;
gambles include a named boss keepsake or two rare cards, paid with max HP, HP, or curses.

Web game only (sims and the experiment's old modes are unchanged); the pick is logged in the run summary
(`summary.blessing`) so the analysis can account for it.

## Added since (A-044 to A-046)

- No opening draft (A-044): a 10-card basic deck and Mother's gift, like Slay the Spire 2.
- Card rewards like the Spire (A-046): elite odds, a rare pity offset, upgraded rewards in acts 2-3.
- Clearer cards (A-046): live damage numbers, tinted status words with tips, "your foe" wording.
- Proposed: 12 new cards for more build variety (`design/NEW_CARDS_PROPOSAL.md`).

## Proposed next, in order

1. ~~**Potions**~~ built as remedies (A-042). Was: ("remedies" in Grandmother's basket): up to 2 held, dropped sometimes after fights and sold by the
   Peddler, used at no energy cost. Needs: engine actions, the Ghost must ignore remedy use (it is not a turn
   category), UI slots. Biggest fun gain left.
2. **A metrics pass on cards** with the two Spire numbers (pick rate, share of winning decks), then trim the
   outliers (Catch Your Breath first) and lift the cards nobody picks.
3. **Curses** from some ? events and elites (dead cards that clog the hand), to give card removal more meaning.

## Sources

- [Learn Slay the Spire's metrics-driven approach to game balancing at GDC 2019 (GDC)](https://gdconf.com/news/learn-slay-spires-successful-metrics-driven-approach-game-balancing-gdc-2019)
- [How Slay the Spire's devs use data to balance their roguelike deck-builder (Game Developer)](https://gamedeveloper.com/design/how-i-slay-the-spire-i-s-devs-use-data-to-balance-their-roguelike-deck-builder)
- [Best Design 2019: Slay the Spire (PC Gamer)](https://www.pcgamer.com/au/best-design-2019-slay-the-spire/)
- [Slay the Spire: design tensions](https://saschb2b.github.io/game-mechanics/games/slay-the-spire/design-tensions)
- [Risk and reward in the Spire (Giant Bomb user review)](https://giantbomb.com/user-reviews/uid/8831/risk-and-reward-in-the-spire)
