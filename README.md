# The Wolf That Remembers

*(project code name: Learned Behavior)*

A turn-based roguelike card game based on Little Red Riding Hood. You are Red, walking the woods to Grandmother's cottage; the boss, **Greymaw, the Wolf That Remembers**, is a neural network that learns your habits between rounds and counters them. (The data files are being renamed from the old placeholder names: Mnemos, Bastion, ... See `design/RETHEME.md`.)

Independent Study Project. Full design context lives in [CLAUDE.md](CLAUDE.md); the game design document will live in [design/GDD.md](design/GDD.md); what I've learned about neural networks is in [learning/NOTES.md](learning/NOTES.md).

## Setup (Windows, VS Code)

You need Python 3.14 (3.11+ works) and Git.

### 1. Create the virtual environment

A *virtual environment* is a private folder of Python packages just for this project, so its libraries never clash with other projects.

```powershell
cd C:\dev\learned-behavior
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Your prompt now starts with `(.venv)`. If PowerShell refuses to run the activate script, run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 2. Install packages

PyTorch first, from the CPU-only index (much smaller download, no GPU needed):

```powershell
python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
```

### 3. Point VS Code at the environment

1. Open the folder: **File → Open Folder → C:\dev\learned-behavior**.
2. Install the **Python** extension (Microsoft) if you don't have it.
3. `Ctrl+Shift+P` → **Python: Select Interpreter** → pick `.venv\Scripts\python.exe`.
4. Tests: click the beaker (Testing) icon → **Configure Python Tests** → **pytest** → root folder. You can then run any test with a click, or debug it with breakpoints.

## Running

```powershell
python -m pytest                     # run every test
python -m sim.play_cli               # play a run in the terminal (you pick a class)
python -m sim.play_cli --class hexweaver --tier 1 --seed 42   # a specific, repeatable run
python -m sim.run --boss-tier 1 --opponent greedy --games 1000 --seed 0 --out reports/
python -m sim.run --class all --boss-tier all --opponent all --games 1000   # everything
```

**Playing in the terminal:** type a card's slot number to play it, `e` to end your turn, `q` to quit. Between fights, type the number of an option. The same seed always gives the same run (Mnemos's dice and the draft offers don't change), so you can replay a run to try a different strategy.

**Agent / JSON mode:** `python -m sim.play_cli --json` prints one JSON line per decision (`state`, `legal_actions`, `events`) and reads back a JSON action or an index into `legal_actions`.

## Project layout

| Folder | What lives there |
|---|---|
| `engine/` | Game rules in pure Python (no UI, no AI libraries) |
| `ai/` | Gymnasium environment, the boss (MaskablePPO), the Ghost player model |
| `sim/` | Headless batch simulator, terminal play, scripted bots, fun metrics |
| `ui/` | Pygame front end (Checkpoint 5) |
| `art/`, `assets/` | Palette, sprite manifest, placeholder sprites, fonts |
| `design/` | Game design document and fun reports |
| `learning/` | My notes on AI concepts and "your turn" challenges |
| `tests/` | pytest tests |
| `reports/` | Test log, baseline metrics, plots |
| `data/synthetic/` | Bot-generated data (never used in experiment results) |
| `data/human/` | Real playtester data only |

## Backups

The project lives outside OneDrive on purpose (syncing a virtual environment and `.git` folder is slow and can corrupt the repo). Back it up by pushing to a private GitHub repository.
