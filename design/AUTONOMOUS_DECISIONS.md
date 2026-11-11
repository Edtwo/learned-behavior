# Autonomous decisions log

Every design, balance, reward or process decision Claude made **without asking** during the autonomous run
(`prompts/fable_complete_game.md`). Newest at the bottom. Each entry says how to undo it.

**How to read an entry:** the question, the options, the choice, why, the evidence (numbers and files), and the undo.

---

## A-001 (2026-11-11) Why did the Pounce stop paying, and what is the smallest fix?

**Question.** The final cycle-3 retrain (`models/mnemos_cp4.zip`) Pounces 0.09 times per fight. The hand-off
hypothesis was "Foul Bite spam used to wear players down so a capped Pounce could finish them; without the spam
the Pounce does not pay".

**What I measured first (no retrain, about 15 seconds of simulation).** New tool: `python -m ai.cp4_report`.

| | `mnemos_cp4` (does not Pounce) | `mnemos_cp4_cap` (the cycle-2 network, trained BEFORE the Foul Bite rule) |
|---|---|---|
| Greymaw fight wins, **today's rules** | 45.8% | **48.7%** |
| Pounces per fight | 0.09 | 1.00 |
| Pounce share of allowed turns at Ghost confidence <60 / 60-80 / 80-95 / 95+ | 4 / 3 / 4 / 3% | 16 / 28 / 38 / 42% |
| Red's HP lost on a confident Pounce turn | 19.9 (n=151) | 15.8 (n=1,937) |
| Red's HP lost on a confident Snapping Frenzy turn | 13.3 | 14.5 |
| Red's HP lost on a confident Maul turn | 12.5 | 9.4 |

Files: `reports/balance_cp4/report_mnemos_cp4.json`, `reports/balance_cp4/report_mnemos_cp4_cap.json`.

And the training histories (`python reports/balance_cp4/traj.py ...`): in BOTH earlier runs that learned to Pounce,
Pounce use sat near 0 for the first 600,000 to 900,000 steps and then jumped (and the win rate jumped with it,
+7 to +12 points). In the final run it simply never jumped within 1.5M steps.

**Conclusion.** The hypothesis is **not supported**. With the Foul Bite rule in place the old Pouncing network
still Pounces once per fight, still gambles more when the Ghost is surer, and wins MORE fights than the network
that never Pounces. A confident Pounce turn is worth more than any other single turn. The final retrain did not
"discover that the Pounce is bad". It **never discovered the Pounce at all**: an *exploration* failure. It starts
from CP2 weights, where the Pounce score is very low, so it almost never tries one, so it never learns they pay.
The earlier "forced Pounces lower the win rate" probe was misleading for the same reason: a network that has
never Pounced has no idea how to play the turns *after* a Pounce (those situations are outside what it trained on).

**Options.**
1. Warm-start the retrain from `mnemos_cp4_cap.zip` (a network that already knows how to Pounce) under today's
   rules. No rule or reward change.
2. Raise the entropy bonus (`ent_coef`) so the network explores more. Changes training for every intent.
3. Buff the Pounce again. A rule change, and round 3 of that already overshot once.
4. Add a reward bonus for Pouncing. Rejected: reward hacking risk (AI_DECISIONS P1).

**Choice: option 1.** It is the smallest change, changes no game rule and no reward, and it tests the conclusion
directly: if the Pounce really were a bad bet under today's rules, 1.5M more steps of training would unlearn it.

**Undo.** Nothing in the game changed. Delete `models/mnemos_cp4_r2*.zip` and `reports/training/mnemos_cp4_r2_*`.
The previous network is kept as `models/mnemos_cp4_nopounce.zip`.

---

## A-002 (2026-11-11) Fog in the Hollow (Obscure) did nothing against the neural wolf

**Question.** The card says "Next turn, the Wolf is too unsure of you to Pounce (its confidence is halved)".
Reading `ai/gym_env.py` showed that for the network the halving only changed the *label* stored on the Pounce
intent. The network read the un-halved confidence and could Pounce anyway. The scripted wolf was fine (halved
confidence falls under its 0.80 bar). So the card's text was false against the wolf people will actually play,
which breaks pillar 3 ("everything it knows, it shows") and the rule that Trickster hooks are real, defined hooks.

**Options.** (1) Mask the Pounce while a confidence scale is pending, and show the network the dimmed
confidence. (2) Only show the dimmed confidence and hope the network learns not to Pounce (needs Obscure-heavy
training data; the text could still be false). (3) Reword the card.

**Choice: option 1.** A mask is a *rule*, so it is true from the first game and needs no retraining. The
observation still has 223 numbers; only the confidence value is multiplied by the pending scale.

**Evidence.** `tests/test_obscure_neural.py` (4 new tests). One independent audit test pinned the old behaviour
and was rewritten with a note (`tests/test_audit_cp2.py::test_obscure_blocks_the_neural_kairos_once_then_resets`).

**Undo.** Revert the two edits in `ai/gym_env.py` (`action_masks`, `_obs`) and `Memory.peek_scale` in
`engine/memory.py`, and restore the old audit test from git.
