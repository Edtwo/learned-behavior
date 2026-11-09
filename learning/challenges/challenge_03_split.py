"""YOUR TURN — Challenge 03: split the Ghost's data without cheating (optional, about 20 minutes)

Background (learning/NOTES.md, section 23 "Train / validation split, and data leakage"):
The Ghost learns from thousands of recorded turns. To check it REALLY learned, we hold some turns back
(the validation set) and test on those. But turns from the same RUN are near-copies of each other, so if
one run's turns end up on both sides, the Ghost gets graded on its own homework. That's DATA LEAKAGE.

Your job: write `split_by_run` below.

  run_ids   a list (or numpy array) with one entry per recorded turn: which run that turn came from.
            e.g. [7, 7, 7, 12, 12, 30, 30, 30, 30, ...]
  val_frac  roughly what fraction of the RUNS should go to validation (e.g. 0.2 = 20% of the runs)
  seed      makes the choice random but repeatable

Return (train, val): two lists of booleans, the same length as run_ids.
  train[i] is True if turn i is for training, val[i] is True if it is for validation.

Rules (test_challenge_03.py checks each one):
  1. Every turn is in exactly ONE of the two sets.
  2. NO run has turns in both sets (no leakage!).
  3. The number of validation RUNS is int(number_of_distinct_runs * val_frac), and at least 1.
  4. The same seed always gives the same split; a different seed usually gives a different one.
     Use random.Random(seed): never the global `random` functions (project rule: deterministic seeding).

Then think about it (answer in your own words in NOTES.md):
  - The Ghost scored 90% on validation runs. Why might it score LOWER on a real human player, even with a
    perfect split? (Hint: what kind of players were in BOTH the training and validation data?)
  - What would go wrong if you split by TURN instead of by run?

Run the test:   .\\.venv\\Scripts\\python.exe -m pytest learning/challenges -q
(It is skipped until you replace the NotImplementedError.)
"""


def split_by_run(run_ids, val_frac: float = 0.2, seed: int = 0):
    """Return (train, val) boolean lists with no run on both sides."""
    # TODO: your code here (delete the next line when you start)
    raise NotImplementedError("Challenge 03 not attempted yet")
