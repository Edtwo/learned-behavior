"""GameSession: everything the browser needs to play one run, using ONLY the engine, NumPy and .npz models.

The JavaScript front end (web/) never contains game rules. It asks this class for the state, shows it, and
sends back the player's choice:

    s = GameSession("bastion", seed=1234, condition="adaptive")
    view = s.view()          # {"state": ..., "legal_actions": [...], "events": [...], "done": False}
    view = s.act(0)          # play legal_actions[0] (or pass the action dict itself)
    ...
    log = s.log()            # the complete run log, for the playtest pipeline (data/human/ only with consent)

The same JSON shapes as `python -m sim.play_cli --json`, so the terminal player, the bots and the browser all
speak one language.

condition: "adaptive" = the Ghost studies the player (since A-019 after EVERY fight: a light study after beasts,
elites and rivals, the full study before each Wolf fight); "frozen" = it never does (the experiment's control
condition, see ai/experiment_cp4.py). The wolf itself is identical in both.

The Peddler (A-027) needs nothing special here: its phase is "peddler", its stock is state["peddler"], and its
choices ({"type": "buy" | "remove" | "leave", ...}) come through legal_actions like every other decision. The same holds
for the ? events (A-031: phase "mystery", state["mystery"], {"type": "mystery", "choice" | "slot": i}) and the night
(A-032: state["night"]).
"""
from __future__ import annotations

import json
import random

from ai.ghost import GhostPredictor
from ai.mnemos_policy import NeuralPolicy
from engine import unlocks as unl
from engine.content import classes
from engine.run import Run

CONDITIONS = ("adaptive", "frozen")
BOSS_NPZ = "models/mnemos_draw.npz"      # the draw-pile wolf and Ghost (A-015); the cp4/cp3 ones need all cards
GHOST_NPZ = "models/ghost_draw.npz"
VERSION = "v0.7-mysteries"               # A-031..A-033: ? events, the night, rarer heal cards; v0.6-peddler: thread (A-026..A-028)


def _compact(turns: list[dict]) -> list[dict]:
    """The Ghost's input numbers per turn, rounded to 4 decimals: about 3x smaller uploads, same analysis."""
    return [{**t, "ghost_x": [round(x, 4) for x in t["ghost_x"]]} if "ghost_x" in t else t for t in turns]


class GameSession:
    def __init__(self, class_id: str, seed: int, tier: int = 0, condition: str = "adaptive",
                 npcs: bool = True, models_dir: str = "models", sample: bool = True,
                 rival_profile: str | None = None, node_map: bool = True, unlock_profile: str | None = None):
        """node_map: True = the act mode (A-019: three acts, elites, campfires, keepsakes), the web game's default;
        "stretch" = the older A-016 map; False = the original one-choice path.
        rival_profile: None = rivals OFF (the default); a JSON string (use "{}" for a fresh profile, or the
        string rival_profile_json() returned after an earlier run) = rivals ON (design/RIVALS.md).
        unlock_profile: None = everything unlocked; a JSON string ("{}" = a first-time player) = unlocks on (A-035)."""
        if class_id not in classes():
            raise ValueError(f"unknown class {class_id!r}")
        if condition not in CONDITIONS:
            raise ValueError(f"condition must be one of {CONDITIONS}")
        if unlock_profile is not None and tier not in unl.tiers_open(json.loads(unlock_profile)):
            raise ValueError(f"tier {tier} is not unlocked yet")
        self.class_id, self.seed, self.tier, self.condition, self.npcs = class_id, seed, tier, condition, npcs
        boss = f"{models_dir}/{BOSS_NPZ.split('/')[-1]}"
        ghost = f"{models_dir}/{GHOST_NPZ.split('/')[-1]}"
        # sample=True: "a little random" (seeded), so people can't memorize the wolf (decision D4)
        self.run = Run(class_id, tier=tier, seed=seed,
                       policy_factory=lambda rng: NeuralPolicy(rng, numpy_path=boss, deterministic=not sample),
                       predictor=GhostPredictor(path=ghost, seed=seed, adapt=(condition == "adaptive")),
                       npcs=npcs, rivals=json.loads(rival_profile) if rival_profile is not None else None,
                       map=node_map, blessing=node_map is True, remedies=node_map is True, unlocks=json.loads(unlock_profile) if unlock_profile is not None else None)
        self.actions_taken = 0
        self._unlock_result: dict | None = None

    # ------------------------------------------------------------------
    def view(self) -> dict:
        r = self.run
        events = r.pop_events()
        if r.over:
            return {"done": True, "events": events, "summary": r.summary(), "state": r.public_state()}
        return {"done": False, "state": r.public_state(), "legal_actions": r.legal_actions(), "events": events,
                "phase": r.phase}

    def act(self, action) -> dict:
        """action: an index into the current legal_actions, or one of those action dicts."""
        r = self.run
        if r.over:
            return {"error": "the run is over", **self.view()}
        legal = r.legal_actions()
        if isinstance(action, int):
            if not 0 <= action < len(legal):
                return {"error": "illegal action index", **self.view()}
            action = legal[action]
        if action not in legal:
            return {"error": "illegal action", **self.view()}
        r.step(action)
        self.actions_taken += 1
        return self.view()

    def log(self) -> dict:
        """Everything the analysis (CP6) needs. Contains no names or contact details."""
        r = self.run
        return {"version": VERSION, "class": self.class_id, "seed": self.seed, "tier": self.tier,
                "condition": self.condition, "npcs": self.npcs, "over": r.over,
                "summary": r.summary() if r.over else None, "turn_log": _compact(r.turn_log), "path_log": r.path_log,
                "fight_log": r.fight_log, "npc_log": getattr(getattr(r, "folk", None), "log", None)}

    # --- JSON helpers for JavaScript (Pyodide passes strings most simply) ---
    def view_json(self) -> str:
        return json.dumps(self.view())

    def act_json(self, action_json: str) -> str:
        a = json.loads(action_json)
        return json.dumps(self.act(a))

    def log_json(self) -> str:
        return json.dumps(self.log())

    def rival_profile_json(self) -> str | None:
        """The updated rival profile to save in the browser after the run (None when rivals are off)."""
        p = self.run.rival_profile()
        return json.dumps(p) if p is not None else None

    def unlocks_json(self) -> str | None:
        """After the run: {"profile": the updated unlock profile to save, "new": milestones reached by this run,
        "tiers": tiers now open, "next": the next goal}. Computed once, so asking twice never counts a run twice.
        None while the run is going or when unlocks are off."""
        r = self.run
        if r.unlocks is None or not r.over:
            return None
        if self._unlock_result is None:
            prof, new = unl.record_run(r.unlocks, r.summary())
            self._unlock_result = {"profile": prof, "new": new, "tiers": unl.tiers_open(prof),
                                   "next": unl.next_goal(prof)}
        return json.dumps(self._unlock_result)


def unlock_info_json(unlock_profile: str | None) -> str:
    """For the class screen: tiers open, the next goal and how many milestones are reached."""
    p = unl.clean(json.loads(unlock_profile) if unlock_profile else None)
    return json.dumps({"tiers": unl.tiers_open(p), "next": unl.next_goal(p), "reached": len(p["unlocked"]),
                       "total": len(unl.cfg()["milestones"]), "runs": p["runs"]})


def new_session_json(class_id: str, seed: int, tier: int = 0, condition: str | None = None,
                     npcs: bool = True, rival_profile: str | None = None,
                     unlock_profile: str | None = None) -> GameSession:
    """Called from JavaScript. condition=None picks adaptive/frozen at random from the seed (experiment mode),
    so the assignment is recorded and reproducible."""
    if condition is None:
        condition = CONDITIONS[random.Random(f"{seed}-condition").randrange(2)]
    return GameSession(class_id, seed, tier=tier, condition=condition, npcs=npcs, rival_profile=rival_profile,
                       unlock_profile=unlock_profile)


def survey_json() -> str:
    """Read-only: the end-of-run survey (webgame.survey.SURVEY) as JSON, so the browser never copies the questions."""
    from webgame.survey import SURVEY
    return json.dumps(SURVEY)
