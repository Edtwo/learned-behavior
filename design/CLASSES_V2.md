# Classes v2: Woodcutter, Hedge Witch, Huntsman (proposal, 2026-11-26)

The student asked for three classes that feel like **fighter, mage and archer**, each with its own playstyle and
cards, plus some shared cards. Already decided by the student (2026-11-26):

- **Names:** Woodcutter (fighter), Hedge Witch (mage), Huntsman (archer). The Huntsman is in the original tale.
- **Depth:** each class gets **its own mechanic**, and the card pools are reworked around it (engine work + retraining).
- **Anti-prediction:** the Huntsman keeps Obscure / Feint / Forget (hiding in the trees, fake shots), so the experiment
  still tests whether a player can resist being learned.

Internal ids stay `bastion` / `hexweaver` / `trickster` (save files, models, logs and the analysis keep working).
Numbers below are first guesses; the sims and balance-analyst set the final ones.

## The three mechanics

| | **Woodcutter** (fighter) | **Hedge Witch** (mage) | **Huntsman** (archer) |
|---|---|---|---|
| HP | 90 | 72 | 80 |
| Own resource | **Grit** (0-10) | **The Cauldron** (up to 3 brewing spells) | **Quiver** (Arrows) + **Aim** |
| How it works | +1 Grit each time you lose HP, +1 when your Block soaks a whole attack. Cards say "**Spend 3 Grit:** ..." for a big bonus. Grit stays all fight. | **Brew** cards go into the Cauldron instead of resolving, and go off at the **start of your next turn**, about 1.5x as strong as a normal card. Plus Poison / Weary / Torn. | Start each fight with **6 Arrows** (5 before the tuning pass). **Shot** cards cost Energy **and 1 Arrow** and hit hard; no Arrows, no Shots. Fletch cards make more. **Aim** cards add +damage to your next Shot. |
| Feels like | Trading blows: block, take hits, then one huge swing | Planning a turn ahead: big delayed spells, slow poison | Setting up a perfect shot, hiding, misleading the Wolf |
| Passive | **Heartwood:** start each fight with 2 Grit; keep 15% of unused Block. | **Grandmother's Recipes:** statuses you apply last 1 turn longer; Poison +1. | **Hunter's Patience:** Aim is kept between turns. When the Pounce misses, gain 1 Arrow and 1 Energy next turn. |
| Defense | Lots of Block | Little Block, some healing (herbs) | Little Block; hides instead (Obscure, Startle) |
| What the Wolf can learn | "She swings big when Grit is high" (readable on purpose) | "She brews when safe": a Pounce on a brew turn punishes setup | "She shoots when Aim is stacked": unless she fakes it |

Why these fit the AI experiment: each class has a habit the Wolf can learn (spending Grit, brewing on quiet turns,
shooting at full Aim), and the Huntsman has the tools to break it. That matches the old Bastion / Hexweaver /
Trickster tests (does the Wolf exploit predictable players, does it punish setup, can players resist being modeled).

## Cards

- **About 45 cards per class** (was 70) and **about 45 shared** (was 35). Existing cards are re-sorted rather than
  thrown away: e.g. the Trickster's Pebbles become **Arrows**, Bastion's "Answer the Axe" becomes a Grit spender,
  Hexweaver's big poison cards become Brews. Cards that fit no class's mechanic and are generic (draw, plain block,
  plain attacks, healing) move to the shared pool. Leftovers are cut.
- Each class still has **2+ build directions**:
  - Woodcutter: *Grit spender* (take hits, spend big) / *Wall* (Block, Block-to-damage).
  - Hedge Witch: *Cauldron* (stack 3 Brews, payoffs when Brews go off) / *Poison* (stack Poison, burst it).
  - Huntsman: *Sniper* (stack Aim, one huge Shot) / *Volley* (cheap Shots, lots of Fletching) / tricks in both.
- **Starting deck** (10 cards, act mode): 3 Strike-likes + 3 Defend-likes (shared basics) + 4 class cards that teach
  the mechanic (e.g. Huntsman: 2 Shots, 1 Fletch, 1 Aim).

## What else changes

- **Engine** (`engine/combat.py`, `engine/data/cards.json`, `classes.json`): new ops `grit` / `spend_grit`,
  the Brew keyword and Cauldron, `arrows` / `fletch` / `aim` and the Shot cost; each with its own tests.
- **UI:** a Grit meter, a Cauldron with up to 3 brewing icons, a quiver with Arrow pips and the Aim number;
  class-select art and text.
- **AI:** the Wolf's and the Ghost's observation get the new numbers (Grit, brewing count, Arrows, Aim), so both
  are **retrained** (Ghost ~1 min, Wolf ~20-40 min). `reports/baseline.json` stays until the student approves.
- **Tests and checks:** pytest, then rules-auditor + sim-tester + ai-evaluator + balance-analyst + fun-critic.
- **Text:** RETHEME.md, GDD (class section), NOTES.md (no new AI concept, but the retrain is logged).

## Order of work

1. Engine mechanics + tests (one mechanic at a time).
2. Card pools re-sorted and new cards written; starting decks.
3. UI for the three resources; class select.
4. Retrain Ghost + Wolf; sims; balance passes (up to 3 fix-and-retest cycles).
5. Log in TEST_LOG.md and AUTONOMOUS_DECISIONS.md (A-054).
