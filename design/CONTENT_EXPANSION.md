# Content expansion: toward Slay the Spire 2's amount of content (A-049)

The student asked (2026-11-20) for "more content and cards and combinations, overall similar to the amount of content
in Slay the Spire 2", plus curses and pixel art for the folk, the forest and the cards. This file tracks the targets and
what each batch added. Rules and numbers stay in `engine/data/*.json`; decisions are in `AUTONOMOUS_DECISIONS.md`.

## Targets (Slay the Spire's scale, per playstyle)

| Content | Spire (per character / total) | Here before | Target | Now |
|---|---|---|---|---|
| Cards per playstyle | ~75 | 11 | ~70 | 50 |
| Shared (colorless) cards | ~35 | 15 | ~35 | 35 |
| Curses | ~14 | 0 | ~12 | 12 |
| Keepsakes (relics) | ~180 | 30 | ~100 | 62 |
| Remedies (potions) | ~42 | 9 | ~30 | 20 |
| ? events | ~50 | 12 | ~40 | 17 |
| Beasts and elites | ~60 | 12 | ~30 | 12 |
| Pixel art | everything | Red, Wolf, beasts, rivals, Mother | folk, forest, card art | + folk, forest, 9 card pictures |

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

## Batch 2 (2026-11-25): 32 keepsakes, 11 remedies, 62 cards

- **Keepsakes** can now use card ops (made cards, chip, next-turn Block/Energy, in-fight upgrades), filter by tag or
  card (`"card_id": "pebble"`), fire on `consume` and `turn_end`, or only `once` a fight; pickups can add curses,
  remove them or upgrade cards. New: build keepsakes (Hatchet Charm, Witch's Thimble, Slingshot, Woodsman's Glove,
  Toadstool Ring...), turn-N keepsakes (Robin's Egg, Willow Whistle, Cuckoo Clock), Silver Bell (removes curses), and
  four boss keepsakes with a price (The Black Bell: +1 Energy, 2 curses; Grandmother's Locket; The Witch's Bargain;
  The Hunter's Horn).
- **Remedies**: Pine Resin, Jar of Fireflies, Pocket of Pebbles, Strong Coffee, Swamp Mud, Crushed Berries, Sleeping
  Draught, Spark Powder, Witch's Brew, Bottled Rot, Fright Powder.
- **Cards**: 16 more per playstyle (Felling Blow and Rage of the Woods for Fury Defenders, Unbreakable, Splinter
  synergies; Corpse Flower, Seething Hex, Witching Hour, technique-Poison for Poisoners; Grand Finale, Hail of Pebbles,
  Dance of Blades, Pebble Pouch for Tricksters), 8 shared, 6 more curses.
- **Audit** (an independent rules-auditor wrote `tests/test_audit_a049.py`): fixed curses counted as "could spend",
  Cold Feet's Weary vanishing at once, Sleepless Night pushing Energy below 0, Startled stacking, and a fight that ends
  before the first move (a keepsake's HP cost at 2 HP) hanging the run. Decided like the Spire: a Ritual never
  triggers on the card that made it.
- **Balance**: the probe is not exactly reproducible between checkouts (the batch-1 commit measured 14.1% on a second
  run, not 17.9%), so read single runs as +-3 points. The Defender trailed in every run (it dies most to the act-1
  Wolf: a Block-heavy deck is slow and easy to read). Act mode only: per-playstyle HP bonus (`acts.json`
  `class_hp_bonus`: Defender +18, Trickster +8), the Defender and Trickster start with an extra Hazel Switch instead of a
  second Pull the Hood Tight (`starter_extra` per playstyle), Bloodied Axe costs 2 HP. Result (tier 0, 1,259 runs):
  **15.3% run wins**; Defender 15.5, Poisoner 17.4, Trickster 13.1.

## Pixel art (2026-11-25, A-051)

- **The friendly folk** (`art/pixel/creatures_pixel.py`): the Lamplighter, the Beekeeper, the Crow Who Counts, the
  Woodcutter's Apprentice, and the Peddler. Shown in the Clearing (portrait and the small speaker icons) and on the
  Peddler's page.
- **The forest** (`art/pixel/world_pixel.py` -> `forest_sheet.png`): one pixel forest for each stage of the night
  (dusk, night, deep night with eyes in the trees, the witching hour, Grandmother's cottage far down the path), behind
  every fight at 1.5x.
- **Card pictures** (`cards_sheet.png`): attack, defend, heal, setup, Ritual, curse, Pebble, Splinter, Poison Vial.
  A card that already has its own paper picture keeps it; every other card (all the new ones) gets the pixel picture
  for its kind. `web/src/pixelworld.js`; `PIXEL_WORLD = false` turns it off.
- Not yet: one picture per card, keepsake and remedy icons, the floor under the hand (still the paper path).

## Next batches

3. Cards to ~70 per playstyle; keepsakes to ~100; events to ~40; beasts and elites to ~30 (new gimmicks).
4. Pixel art: the friendly folk, the forest backgrounds of each act, and card pictures (one per build first).
