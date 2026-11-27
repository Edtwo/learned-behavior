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
  py.runPython("import sys; sys.path.insert(0, '.'); from webgame.session import new_session_json, unlock_info_json");
  const newSession = py.globals.get("new_session_json");
  const unlockInfo = py.globals.get("unlock_info_json");
  let session = null;

  const parse = (s) => JSON.parse(s);
  return {
    newRun(classId, seed, tier = 0, condition = null, npcs = true, rivalProfile = null, unlockProfile = null) {
      if (session) session.destroy();
      session = newSession(classId, seed, tier, condition, npcs, rivalProfile, unlockProfile);
      return parse(session.view_json());
    },
    act(action) {
      const a = typeof action === "number" ? action : JSON.stringify(action);
      return parse(typeof action === "number" ? session.act_json(String(action)) : session.act_json(a));
    },
    log() { return parse(session.log_json()); },
    rivalProfile() { return session ? session.rival_profile_json() : null; },   // JSON string to keep for the next run
    // Unlocks between runs (A-035): after the run, {profile, new, tiers, next} (null while it is going).
    unlocks() { const s = session ? session.unlocks_json() : null; return s ? parse(s) : null; },
    // For the class screen: {tiers, next, reached, total, runs} from a saved profile string (or null).
    unlockInfo(profile) { return parse(unlockInfo(profile)); },
    condition() { return session ? session.condition : null; },
    // Read-only display content (names, texts, card data) straight from the engine's data files, so the UI
    // never duplicates a name or a number: it asks Python.
    content() {
      return parse(py.runPython(
        "import json\n" +
        "from engine.content import cards, relics, mnemos_cfg\n" +
        "from engine.statuses import STATUS_NAMES\n" +
        "json.dumps({'cards': {k: {'name': c.name, 'type': c.type, 'tag': c.tag, 'rarity': c.rarity," +
        " 'keywords': list(c.keywords), 'cost': c.base.cost, 'text': c.base.text, 'plus_cost': c.plus.cost," +
        " 'plus_text': c.plus.text, 'arrows': c.arrows, 'owner': c.owner} for k, c in cards().items()}," +
        " 'relics': {k: {'name': r.name, 'text': r.text} for k, r in relics().items()}," +
        " 'status_names': STATUS_NAMES, 'path_names': mnemos_cfg().get('path_names', [])," +
        " 'rounds': mnemos_cfg()['rounds_per_run']," +
        " 'barks': json.loads(open('engine/data/barks.json', encoding='utf-8').read())})"));
    },
    survey() { return parse(py.runPython("from webgame.session import survey_json; survey_json()")); },
    classes() {
      return parse(py.runPython(
        "import json\nfrom engine.content import classes\n" +
        "json.dumps({k: {'name': c.name, 'title': c.title, 'hp': c.hp, 'passive': c.passive_text} for k, c in classes().items()})"));
    },
  };
}
