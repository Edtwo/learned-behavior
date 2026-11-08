"""YOUR TURN — Challenge 01: design a shaped reward (optional, about 20 minutes)

Background (see learning/NOTES.md, section 5 "Reward"):
Mnemos only gets +1 for winning and -1 for losing. That's a SPARSE reward, so learning is slow.
A SHAPED reward adds a small signal every turn so the agent gets hints sooner.

Your job: fill in `shaped_reward` below. It is called once per Mnemos decision with the HP of both
fighters before and after that turn, and the fight result (if the fight just ended).

Rules your function must follow (the test in test_challenge_01.py checks every one):
  1. If the fight ended, return exactly +1.0 when result == "loss" (the PLAYER lost, so Mnemos won),
     exactly -1.0 when result == "win", and 0.0 when result == "timeout".
     (Ignore the HP numbers on the final step.)
  2. Otherwise, return:   weight * (fraction of the player's max HP that Mnemos took away this turn
                                     - fraction of Mnemos's max HP that the player took away this turn)
     e.g. player 80 -> 72 of 80 max (0.10) and Mnemos 60 -> 54 of 60 max (0.10): weight * (0.10 - 0.10) = 0.0
  3. Healing should count as NEGATIVE damage (if the player heals, Mnemos's reward goes down a little).
  4. The non-final reward must never be bigger than `weight` or smaller than -`weight`, however big the
     numbers are. (Hint: think about what the most damage in one turn could possibly be.)

Then think about it (answer in your own words in NOTES.md, this is the real learning):
  - Why must the per-turn shaping stay much smaller than the +1/-1 for winning or losing?
  - Describe one way Mnemos could "hack" a badly designed shaped reward in THIS game.

Run the test:   .\\.venv\\Scripts\\python.exe -m pytest learning/challenges -q
(It is skipped until you replace the NotImplementedError.)
"""


def shaped_reward(result: str | None,
                  player_hp_before: int, player_hp_after: int, player_max_hp: int,
                  mnemos_hp_before: int, mnemos_hp_after: int, mnemos_max_hp: int,
                  weight: float = 0.1) -> float:
    """Return the reward Mnemos gets for one turn. `result` is None while the fight continues."""
    # TODO: your code here (delete the next line when you start)
    raise NotImplementedError("Challenge 01 not attempted yet")
