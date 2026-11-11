"""YOUR TURN — Challenge 04: is the difference real, or just luck? (optional, about 25 minutes)

Background (learning/NOTES.md, CP4 concepts "Controlled experiment" and "Noise and standard error"):
Your final experiment compares two versions of Greymaw: one whose Ghost STUDIES you between rounds (adaptive)
and one that doesn't (frozen). Suppose adaptive Greymaw won 312 of 500 fights (62.4%) and frozen won
290 of 500 (58.0%). Is adaptive really better? Or would you see a 4-point gap by luck alone, like flipping
a coin 500 times and getting 262 heads instead of 250?

The STANDARD ERROR of a win rate p measured on n fights is  sqrt(p * (1 - p) / n).
The standard error of the DIFFERENCE between two independent win rates is
    sqrt( p1*(1-p1)/n1  +  p2*(1-p2)/n2 )
A common rule of thumb: if the difference is more than about 2 standard errors, it's unlikely to be luck
(roughly a 95% confidence level). Under 2: you can't tell yet; you need more fights.

Your job: write `compare_rates` below.

  wins_a, n_a   wins and total fights for condition A (e.g. adaptive)
  wins_b, n_b   the same for condition B (e.g. frozen)

Return a dict with exactly these keys:
  "rate_a", "rate_b"   the two win rates (wins / n)
  "difference"         rate_a - rate_b
  "std_error"          standard error of the difference (formula above)
  "z"                  difference / std_error  (0.0 if std_error is 0)
  "likely_real"        True if abs(z) >= 2, else False

Rules (test_challenge_04.py checks each one):
  1. Use only the math module (no numpy/scipy), so you see every step.
  2. If n_a or n_b is 0, raise ValueError (you can't measure a rate with no fights).
  3. Round nothing: the test compares with a small tolerance.

Then think about it (answer in NOTES.md):
  - With 312/500 vs 290/500, is the difference "likely real"? How many fights per condition would make a
    4-point gap reliably detectable? (Hint: the std_error shrinks like 1/sqrt(n).)
  - Why must both conditions be played on the SAME seeds (same decks, same bots) for a fair comparison?

Run the test:   .\\.venv\\Scripts\\python.exe -m pytest learning/challenges -q
(It is skipped until you replace the NotImplementedError.)
"""


def compare_rates(wins_a: int, n_a: int, wins_b: int, n_b: int) -> dict:
    """Difference between two win rates, its standard error, and whether it's likely more than luck."""
    # TODO: your code here (delete the next line when you start)
    raise NotImplementedError("Challenge 04 not attempted yet")
