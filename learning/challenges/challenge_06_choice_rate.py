"""YOUR TURN — Challenge 06: count only the turns where she had a choice (optional, about 20 minutes)

Background (learning/NOTES.md, concept 40 "What she COULD do is part of the data"):
Since the draw pile, Red holds a random hand of 5 cards each turn. Greymaw's intel line "You heal when you drop
below 40% HP" must be TRUE. Suppose she was below 40% HP on 10 turns and healed on 3 of them. Is her heal rate 30%?
Not if she only HELD a heal card on 4 of those turns: then she healed on 3 of 4 chances (75%). The other 6 turns
say nothing about her habit; she could not heal. Counting them would make the Wolf think she rarely heals,
when really she almost always does. engine/habits.py fixes every habit this way (the `_can` helper).

Your job: write `choice_rate` below.

  records   a list of turn records (dicts) like the ones in fight.turn_log. Each has:
              "category"   what she did: "attack", "defend", "heal" or "setup"
              "possible"   the categories she COULD choose that turn, e.g. ["attack", "defend"]
              "forced"     True when only one category was possible (no choice at all)
              "hp_pct"     her HP as a fraction of max HP, e.g. 0.35
  tag       the habit's category, e.g. "heal"
  below     only count turns with hp_pct < below (use 1.01 to count every turn)

Return a tuple (rate, n):
  n      how many turns count: hp_pct < below, NOT forced, and `tag` in "possible"
  rate   (turns among those n where category == tag) / n,  or 0.0 when n == 0

Rules (test_challenge_06.py checks each one):
  1. A turn where `tag` was not possible must change NEITHER the top nor the bottom of the fraction.
  2. Forced turns never count, even if `tag` is in "possible" (a forced "defend" turn has possible == ["defend"]).
  3. Plain Python only (no numpy).

Then think about it (answer in NOTES.md):
  - Why would the OLD way of counting (all low-HP turns) make the Wolf UNDER-estimate a habit, not over-estimate it?
  - The Ghost gets the hand as input for the same reason. Why does the Wolf still Pounce using the Ghost's
    "hand hidden" answer instead of the "hand shown" one?

Run the test:   .\\.venv\\Scripts\\python.exe -m pytest learning/challenges -q
(It is skipped until you replace the NotImplementedError.)
"""
from __future__ import annotations


def choice_rate(records: list[dict], tag: str, below: float = 1.01) -> tuple[float, int]:
    raise NotImplementedError("Challenge 06: write choice_rate")
