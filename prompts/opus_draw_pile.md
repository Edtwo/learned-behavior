# Prompt for Claude Opus: a real draw pile for "The Wolf That Remembers"

Open a new Claude Code session (model: **Claude Opus 5.5**) in `C:\dev\learned-behavior` and paste everything below the line.

---

**The student decided (2026-11-15): the game switches to a real draw pile.** Each turn Red holds a random hand drawn from her deck instead of having every card available. This reverses the "NO random draw pile" rule in `CLAUDE.md` section 4, on purpose: after playing the art-pass build, the student found combat "static, the same combo over and over".

You are the code/engine/AI session (`CLAUDE.md` section 1b). Follow the learn-as-you-go rules in section 2: this change is a good lesson, because it is exactly the case the old rule warned about.

## 0. Read first

1. `CLAUDE.md` (sections 2, 4, 5, 7) and `design/GDD.md` (sections 2, 4, 8, 9).
2. `design/AUTONOMOUS_PROGRESS.md` and `design/AUTONOMOUS_DECISIONS.md` (A-012 to A-014).
3. `engine/combat.py`, `engine/run.py`, `engine/habits.py`, `ai/features.py`, `ai/ghost.py`, `ai/ghost_numpy.py`, `ai/gym_env.py`, `webgame/session.py`.

## 1. Stop and ask the student BEFORE building (propose a default for each)

The decision is made; these details are not. They are big design decisions, so ask once, as one batch:

1. **Deck size.** Today the deck is at most 6 cards (7 with A Bigger Basket). A draw pile needs more cards than the hand. Proposal: starting deck about 10, no hard cap (or a cap near 20), hand of 5.
2. **Where the extra starting cards come from.** The student also asked to draft a starting deck. Proposal: each upbringing keeps its tuned loadout as a core, then a short opening draft fills the rest.
3. **Draw rules.** Proposal: draw up to 5 at turn start, discard the rest at turn end, reshuffle the discard pile when the draw pile is empty.
4. **Cooldowns.** They were the old limit on repeating a card. Proposal: remove card cooldowns (the draw pile does that job now); keep Consume; decide what Echo means.
5. **Draft / Forge / Skip rules** with no deck cap (replace-a-card disappears; is Skip still a real choice?).
6. **Tricks that touched "all cards available"**: Catch Your Breath (cooldown 3), Timber! (cooldown 2), Many Hoods, A Bigger Basket (the seventh slot). Each needs a new meaning.

## 2. What must not be lost: the experiment

The old rule existed because random hands add noise to the Ghost's data: it cannot tell "she chose not to heal" from "she had no heal in hand". Keep the experiment honest:

- **Log the hand every turn** (which cards she could have played), in the run log and in the playtest export. Update `analysis/schema.py` and `tests/test_playtest_export_format.py` together.
- **Give the Ghost the hand** as input (card features of the cards in hand, or at least which turn categories were possible), in both `ai/ghost.py` and `ai/ghost_numpy.py`, and keep the two proven equal as before.
- **Intel lines stay measured, and must count only turns where the choice was possible.** "You heal below 40% HP" is only true over turns where a heal was in hand. Fix the rate denominators in `engine/habits.py`.
- **The Pounce** must not punish a move she could not have made any other way. Decide whether the Wolf sees the hand (it should not), and whether a forced category still counts as "predicted".
- The Wolf's observation vector changes size, so **the boss network must be retrained** (`ai/train_boss.py`), and the Ghost pretrained again. Old models stop loading: keep them, name the new ones clearly.
- **Deterministic seeding**: the shuffle uses the run's `random.Random`, never global state.

## 3. Then: test, balance, baseline

- Full workflow from `CLAUDE.md` section 7: pytest, then rules-auditor + sim-tester + ai-evaluator + balance-analyst + fun-critic. The scripted bots need to play from a hand.
- Expect the difficulty, class balance and fun metrics to move. Report them against `reports/baseline.json`; update the baseline only after the student approves.
- Update `CLAUDE.md` section 4 (the rule and its new reason), `design/GDD.md`, `learning/NOTES.md` (new concept: why what the player *could* do is part of the observation), and offer a "your turn" challenge.

## 4. The web game (display)

The art-pass front end (`web/src/`, branch `art-pass` / PR 7) already **deals cards out of the basket each turn as an animation**. Once the view's `fight.player.cards` holds only the hand, the UI works unchanged for up to 7 cards (3 across; 4 across above 6). If the hand can be bigger, or you add draw/discard pile counts to the view, write that under "Needs from Fable" in `design/AUTONOMOUS_PROGRESS.md`; small display edits in `web/src/screens.js` are fine.

## 5. Boundaries

- Work on a branch `draw-pile` from `main` (after PR 7 is merged; if it is not merged yet, branch from `art-pass`). Open a PR; the student merges.
- Stop after 3 fix-and-retest cycles and ask.
- Do not touch `data/human/`. Synthetic data stays in `data/synthetic/`.
