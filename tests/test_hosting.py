"""Hosting pieces: the fetch script groups runs per player and only stores what passes the schema; the dev
server imitates api/submit with the real validator; run logs are small enough to upload."""
import importlib.util
import json
import threading
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer

from analysis.fetch_playtests import fetch
from analysis.ingest import ingest
from analysis.make_synthetic import fake_player
from webgame.session import GameSession


def _one_run_exports(pid="abcd1234efgh", n=2):
    d = fake_player(0, 970000, runs=n)
    return [json.dumps({"format": d["format"], "player_id": pid, "consent": True, "created": d["created"],
                        "runs": [r]}) for r in d["runs"]]


def _fake_store(store):
    return lambda url, token, cmd, key, *rest: store.get(key)


def test_fetch_groups_one_run_items_into_one_export_per_player(tmp_path):
    players = fetch("u", "t", call=_fake_store({"pt:players": ["abcd1234efgh"],
                                                 "pt:abcd1234efgh": _one_run_exports()}))
    exp = players["abcd1234efgh"]
    assert len(exp["runs"]) == 2 and set(exp) == {"format", "player_id", "consent", "created", "runs"}
    f = tmp_path / "e.json"
    f.write_text(json.dumps(exp))
    assert ingest(f, tmp_path / "human")[0]


def test_fetch_ignores_items_filed_under_another_player():
    players = fetch("u", "t", call=_fake_store({"pt:players": ["abcd1234efgh"],
                                                 "pt:abcd1234efgh": _one_run_exports(pid="zzzz9999zzzz")}))
    assert players == {}


def test_logs_are_small_enough_to_upload():
    s = GameSession("hexweaver", seed=31)
    while not s.run.over:
        s.act(0)
    log = s.log()
    assert len(json.dumps(log)) < 900_000                       # api/submit.js MAX_BYTES
    assert all(x == round(x, 4) for t in log["turn_log"] for x in t.get("ghost_x", []))


def test_dev_server_validates_stores_and_deletes(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("dev_server", "web/dev_server.py")
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    monkeypatch.setattr(ds, "OUT", tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(ds.Handler, directory=str(tmp_path)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def post(path, body):
        req = urllib.request.Request(base + path, data=body.encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
    try:
        good = _one_run_exports()[0]
        assert post("/api/submit", good) == 200 and len(list(tmp_path.glob("*.json"))) == 1
        bad = json.loads(good)
        bad["name"] = "Ada"
        assert post("/api/submit", json.dumps(bad)) == 400
        assert post("/api/delete", json.dumps({"player_id": "abcd1234efgh"})) == 200
        assert list(tmp_path.glob("*.json")) == []
    finally:
        srv.shutdown()
