// bridge.js: the ONLY place JavaScript talks to Python. The game's rules all live in the Python engine.
//
//   const game = await loadGame(progress => ...);
//   let view = game.newRun("bastion", 1234, 0, null);   // condition null = assigned from the seed (experiment)
//   view = game.act(view.legal_actions[0]);            // or an index
//   const log = game.log();                            // full run log (for the playtest pipeline)
//
// Views have the same shape as `python -m sim.play_cli --json`:
//   {done, phase, state, legal_actions, events}  or  {done: true, summary, state, events}

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";

export async function loadGame(onProgress = () => {}) {
  onProgress("Waking the forest (loading Python)...");
  const { loadPyodide } = await import(PYODIDE_URL + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: PYODIDE_URL });
  onProgress("Gathering herbs (loading NumPy)...");
  await py.loadPackage("numpy");
  onProgress("Unpacking the path (loading the game)...");
  const zip = await (await fetch("game.zip")).arrayBuffer();
  py.unpackArchive(zip, "zip");
  py.runPython("import sys; sys.path.insert(0, '.'); from webgame.session import new_session_json");
  const newSession = py.globals.get("new_session_json");
  let session = null;

  const parse = (s) => JSON.parse(s);
  return {
    newRun(classId, seed, tier = 0, condition = null, npcs = false) {
      if (session) session.destroy();
      session = newSession(classId, seed, tier, condition, npcs);
      return parse(session.view_json());
    },
    act(action) {
      const a = typeof action === "number" ? action : JSON.stringify(action);
      return parse(typeof action === "number" ? session.act_json(String(action)) : session.act_json(a));
    },
    log() { return parse(session.log_json()); },
    condition() { return session ? session.condition : null; },
    classes() {
      return parse(py.runPython(
        "import json\nfrom engine.content import classes\n" +
        "json.dumps({k: {'name': c.name, 'title': c.title, 'hp': c.hp, 'passive': c.passive_text} for k, c in classes().items()})"));
    },
  };
}
