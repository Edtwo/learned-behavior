# AI design decisions for the neural Mnemos (CP2–CP4)

These are the choices that will matter most once Mnemos becomes a neural network.
**Defaults** are what `ai/gym_env.py` does today. **Each one is yours to confirm before CP2 training starts.**

| # | Decision | Default now | Why it matters | Options |
|---|---|---|---|---|
| 1 | **Reward** | +1 win / −1 loss / 0 timeout; shaping off | The only definition of "good". Sparse = slow learning; shaped = risk of reward hacking (e.g. stalling) | Add small HP-swing shaping (your Challenge 01); add a Kairos-specific bonus? (risky) |
| 2 | **What Kairos guesses** | The network decides *whether* to gamble; the *guess* is sampled from memory (later the Ghost) | Keeps the network's job "learn when to gamble", the core idea | Let the network pick the guess too (4 Kairos actions), which is harder to learn but more expressive |
| 3 | **Action space** | 11 intents, numbers fixed by data | A small space trains fast | Let it choose the *size* of attacks (more actions); add a "Feint-aware" option |
| 4 | **Masking** | Real rules only (Kairos cooldown/data, Recall phase 2) | Masking style rules would bake in our biases | Also mask "Crush twice" (closer to scripted, less to discover) |
| 5 | **Observation** | 223 numbers: both fighters, card *features*, fight info, memory prediction, previous intent | The network can only learn from what it sees | Add the last 3 player turn categories (cheap, likely strong); hide the memory prediction to make it learn its own |
| 6 | **Episode** | One fight, randomized class/deck/round/HP/bot, fresh memory | Fresh memory means Kairos is rare early in an episode | Multi-fight episodes with persistent memory (closer to a real run, slower) |
| 7 | **Opponents** | All 7 bots equally | The 90%+ vs Random target is easy; the real test is noisy/healer/combo | Weight toward noisy and adaptive bots; a curriculum from easy to hard |
| 8 | **What "win" means for the CP2 target** | Fight win rate vs the Random bot | CP2 says "beat a random bot 90%+" | Also report vs noisy (a more honest number) |
| 9 | **Network size and training budget** | sb3 default MLP (2×64), CPU | Must train in reasonable time on a laptop; CP4 between-round fine-tuning must fit in 30–60 s | Smaller net for CP4 speed |
| 10 | **Frozen vs adaptive experiment** | Same starting weights; adaptive fine-tunes between rounds | This is the experiment's independent variable | Decide the exact fine-tune budget per tier (15/30/45/60 s from the GDD) |

**Known balance backlog that the network will interact with** (design/FUN_REPORT.md §R3.3):
- Feint + playing the opposite is a deterministic dodge.
- A 100% attacker is always read.
- Hexweaver Rot fights are very short.
