"""Mnemos's memory of the player (Checkpoint 1 version: a frequency counter, NOT a neural network).

Every player turn is stored as a record. To guess what the player will do next, Mnemos asks:
"in situations like this one, how often did the player do each category of turn?"

This is the stand-in for the Ghost (the PyTorch player model built in CP3). The Ghost will replace
`predict()` behind the same interface, so the rest of the game won't need to change.

Trickster hooks (clearly defined, never hidden sabotage):
  scale_next(factor)  <- Obscure: next prediction's confidence is multiplied by `factor`
  forget_recent(n)    <- Forget: the last n turn records are erased from memory
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from engine.content import TAGS

MIN_SAMPLES = 3


def hp_band(hp_pct: float) -> str:
    if hp_pct < 0.4:
        return "low"
    if hp_pct < 0.7:
        return "mid"
    return "high"


@dataclass
class Prediction:
    probs: dict          # category -> probability (already discounted by how general the match was)
    samples: int         # how many past turns the guess is based on

    @property
    def best(self) -> str | None:
        if self.samples == 0:
            return None
        return max(TAGS, key=lambda t: self.probs[t])  # ties -> earliest in TAGS order

    @property
    def confidence(self) -> float:
        return self.probs[self.best] if self.best else 0.0


class Memory:
    def __init__(self):
        self.records: list[dict] = []   # player turn records (can be erased by Forget)
        self._scale_next = 1.0
        self.forgotten = 0

    # --- recording -------------------------------------------------------
    def record(self, rec: dict) -> None:
        self.records.append(rec)

    # --- predicting ------------------------------------------------------
    def predict(self, intent_cat: str, band: str) -> Prediction:
        """Back off from specific to general situations until there's enough data.

        Level 1: same intent category AND same HP band   (full confidence)
        Level 2: same HP band                             (x0.9 - less sure, the situation differs)
        Level 3: any turn                                 (x0.8)
        """
        levels = (
            (lambda r: r["intent_cat"] == intent_cat and r["hp_band"] == band, 1.0),
            (lambda r: r["hp_band"] == band, 0.9),
            (lambda r: True, 0.8),
        )
        # Forced turns (her hand allowed only one kind of turn, A-015) say nothing about her: left out.
        chosen = [r for r in self.records if not r.get("forced")]
        for match, factor in levels:
            counts = Counter(r["category"] for r in chosen if match(r))
            n = sum(counts.values())
            if n >= MIN_SAMPLES:
                return Prediction({t: factor * counts[t] / n for t in TAGS}, n)
        return Prediction({t: 0.0 for t in TAGS}, 0)

    # --- Trickster hooks -------------------------------------------------
    def scale_next(self, factor: float) -> None:
        self._scale_next *= factor

    def peek_scale(self) -> float:
        """The pending confidence scale WITHOUT using it up (1.0 = nothing pending). The neural wolf reads
        this to build its observation and its action mask before the intent is chosen."""
        return self._scale_next

    def take_scale(self) -> float:
        """Read and reset the pending confidence scale (called once per intent choice)."""
        s, self._scale_next = self._scale_next, 1.0
        return s

    def forget_recent(self, n: int) -> int:
        n = min(n, len(self.records))
        if n:
            del self.records[-n:]
        self.forgotten += n
        return n
