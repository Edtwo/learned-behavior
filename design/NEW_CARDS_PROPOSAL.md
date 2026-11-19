# New cards for more build variety (proposal, needs the student's OK)

Slay the Spire's fun comes from building a different deck every run. Each playstyle here has only 8 cards of its
own, and some builds depend on the Wolf's Pounce, which beasts never do (most fights). This proposes 12 new cards:
one new build direction per playstyle plus 3 shared cards, so a run can lean into something different. Numbers are
first guesses, to be tuned with `reports/balance_cards/probe.py` (pick rate, win share, lift).

"New op" = needs a small engine change; the rest use effects the engine already has.

## Defender: a third build, **The Heavy Axe** (big single hits, rewarded for holding Block)

| Card | Cost | Rarity | Text | Engine |
|---|---|---|---|---|
| Splitting Maul | 2 | uncommon | Deal 9. If you have 10+ Block, hit twice. | new op: hits_if_block |
| Woodsman's Rhythm | 1 | common | Gain 6 Block. Next turn, draw 1 more card. | new op: draw_next_turn |
| The Old Oak Falls | 3 | rare | Deal 30. Costs 1 less for every 10 Block you have. | new op: cost_by_block |

## Poisoner: a third build, **Herbal Remedies** (poison that keeps Red alive)

| Card | Cost | Rarity | Text | Engine |
|---|---|---|---|---|
| Foxglove Tea | 1 | common | Apply 2 Poison. Draw 1 card. | existing (apply + draw) |
| Sap and Salve | 1 | uncommon | Heal HP equal to your foe's Poison (at most 6). | new op: heal_by_poison |
| Witch's Garden | 2 | rare | Ritual. At the start of your turn, apply 1 Poison and 1 Weary. | new ritual |

## Trickster: a third build, **Many Small Cuts** (lots of cheap attacks, works on beasts too)

| Card | Cost | Rarity | Text | Engine |
|---|---|---|---|---|
| Sleight of Hand | 0 | common | Draw 2 cards. Consume. | existing (draw) |
| Thousand Cuts | 1 | uncommon | Deal 2 four times. | existing (hits) |
| Wrong-Footed | 2 | rare | Deal 5 three times. Double damage if your foe is Startled. | existing (hits + staggered_mult) |

## Shared

| Card | Cost | Rarity | Text | Engine |
|---|---|---|---|---|
| Sharpen the Stick | 1 | common | Gain 1 Fury. Draw 1 card. | existing (might + draw) |
| Second Wind | 1 | uncommon | Gain 5 Block for every card you played this turn. | new op: block_per_card |
| Red's Courage | 1 | rare | Ritual. The first card you play each turn costs 0. | new ritual |

## Notes

- Every card keeps a clear tag (attack / defend / heal / setup), because the Wolf learns your turns by tag.
- With the unlocks (A-035), some of these could be the rewards for later milestones instead of being in the pool
  from the first run.
- Card art: each needs a pixel picture or uses its tag's art until drawn.
