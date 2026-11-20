# Content expansion: toward Slay the Spire 2's amount of content (A-049)

The student asked (2026-11-20) for "more content and cards and combinations, overall similar to the amount of content
in Slay the Spire 2", plus curses and pixel art for the folk, the forest and the cards. This file tracks the targets and
what each batch added. Rules and numbers stay in `engine/data/*.json`; decisions are in `AUTONOMOUS_DECISIONS.md`.

## Targets (Slay the Spire's scale, per playstyle)

| Content | Spire (per character / total) | Here before | Target | Now |
|---|---|---|---|---|
| Cards per playstyle | ~75 | 11 | ~70 | 34 |
| Shared (colorless) cards | ~35 | 15 | ~35 | 27 |
| Curses | ~14 | 0 | ~12 | 6 |
| Keepsakes (relics) | ~180 | 30 | ~100 | 30 |
| Remedies (potions) | ~42 | 9 | ~30 | 9 |
| ? events | ~50 | 12 | ~40 | 17 |
| Beasts and elites | ~60 | 12 | ~30 | 12 |
| Pixel art | everything | Red, Wolf, beasts, rivals, Mother | folk, forest, card art | same |

Each playstyle should end with 4-5 real build directions, like a Spire character.

## Rules for every batch

- New cards are **act-mode only** (`"act_only": true` in `cards.json`): the old modes, the training env and the bots'
  random decks are unchanged, so the golden tests, the trained Wolf and the CP4 experiment stay comparable.
- Every card keeps **one tag** (attack / defend / heal / setup): the Wolf learns turns by tag. Curses are unplayable,
  so they never change what a turn counts as.
- Mechanics touch the AI only through the existing hooks (CLAUDE.md §5).
- After each batch: `pytest`, the card probe (`reports/balance_cards/probe.py NAME 0 60 WEB=true`, goal 13-18% run wins
  at tier 0, playstyles within ~6 points), an autoplay run in the browser.

## Batch 1 (2026-11-20): the toolkit, curses, 81 cards

**Engine toolkit** (`engine/combat.py`), so most future cards are data only:
- `"if"` on any effect: `hp_below`, `enemy_has`, `intent`, `block_at_least`, `played_at_least`, `fury_at_least`, `first_card`.
- `"scale"` on any amount: `{"per": cards_played | attacks_played | fury | enemy_poison | enemy_debuffs | block | spent |
  hand | missing_hp_10 | curses, "amount": k, "cap": n}`.
- **X cost** (`"cost": "X"`): spends all Energy; `"x": "hits" | "amount" | "count"`.
- **Keep** keyword (Spire's Retain), **Unplayable** (curses), curses' `end_turn` effects.
- New ops: `lose_hp`, `add_card` (cards made for one fight: Splinter, Pebble, Poison Vial), `upgrade_hand` (fight only),
  `power` (data Rituals with hooks `turn_start`, `turn_end`, `card_played` + tag/type filter, `consume`, `hit_taken`,
  `keep_block`), `block_next_turn`, `energy_next_turn`, `discard_draw`, `consume_hand`, `self_status`, `poison_burst`,
  `chip` (HP loss that ignores Block), `remove_enemy_block`.

**New build directions:**
- Defender: **Grit** (hurt yourself, hit harder when low: Bloodied Axe, Old Anger, Last Stand, Burning Grudge) and
  **the Woodpile** (Consume for Block: Clear the Woodpile, Woodsmoke, Ashes Remember, Stacked Cordwood).
- Poisoner: **Brews** (Poison Vials: Bottle It, Herb Pouch, Mortar and Pestle) and **Rot** (scales with Poison:
  Rotten Apple, Toxic Bloom, Moth Dust, Boil Over, Creeping Rot, Blight, Deathcap).
- Trickster: **Pebbles** (many free hits: Stone Toss, The Sling, Avalanche of Pebbles, Every Pebble Counts) and
  **Flow** (cards played this turn: Flurry, Ankle Kick, Cartwheel, Finishing Cut, Light on Your Feet).
- Shared: draw, next-turn Energy and Block, Mending Kit, Grandmother's Lantern (+1 Energy a turn), Fairy-Tale Ending.

**Curses (6)**: Thorn in Your Side, Heavy Heart, The Wolf's Mark, Cold Feet, Rotten Basket (Keep), Sleepless Night.
They come from 5 new ? events that trade a curse for something good (The Black Penny, The Weeping Willow, The Wolf's
Old Den, A Lost Shoe, The Inn With No Keeper); the Peddler removes them.

**Balance:** the first numbers doubled run wins (16% -> 32%); 30 cards were brought down to the old cards' curve, and
act-mode beasts and elites got ~10% more HP (`acts.json` `beasts.hp_mult` 0.75/0.9/1.05 -> 0.85/1.0/1.15, `elites`
0.85/0.95/1.0 -> 0.92/1.02/1.07). Result (tier 0, 1,260 bot runs, synthetic): **17.9% run wins**; Defender 14.5,
Poisoner 20.7, Trickster 18.3.

## Next batches

2. Cards to ~50 per playstyle and ~30 shared; 6 more curses; keepsakes to ~60 (many build-specific: "Pebbles deal
   +1", "Poison Vials apply +2", "Keep 1 card"), remedies to ~20.
3. Cards to ~70 per playstyle; keepsakes to ~100; events to ~40; beasts and elites to ~30 (new gimmicks).
4. Pixel art: the friendly folk, the forest backgrounds of each act, and card pictures (one per build first).
