"""The playtest pipeline keeps data/human/ anonymous, consented and free of synthetic data."""
import copy
import json

import pytest

from analysis.cp6_report import analyze, compare_means, load_runs
from analysis.ingest import ingest
from analysis.make_synthetic import fake_player
from analysis.schema import validate_export


@pytest.fixture(scope="module")
def export():
    d = fake_player(0, 960000, runs=2)
    d.pop("synthetic")                       # pretend it came from a consenting human, for schema tests only
    d["player_id"] = "abcd1234efgh"
    return d


def test_a_clean_export_passes(export):
    assert validate_export(export) == []


@pytest.mark.parametrize("mutate, problem", [
    (lambda d: d.update(consent=False), "consent"),
    (lambda d: d.update(synthetic=True), "synthetic"),
    (lambda d: d.update(name="Ada"), "unexpected"),
    (lambda d: d.update(player_id="Ada Lovelace"), "player_id"),
    (lambda d: d.update(created="2026-01-01T10:00"), "date"),
    (lambda d: d["runs"][0].update(email="x@y.z"), "unexpected"),
    (lambda d: d["runs"][0].update(condition="secret"), "condition"),
    (lambda d: d["runs"][0]["survey"].update(fun=9), "invalid answer"),
    (lambda d: d["runs"][0]["survey"].update(comments="free text"), "unknown survey"),
])
def test_bad_exports_are_rejected(export, mutate, problem):
    d = copy.deepcopy(export)
    mutate(d)
    errs = validate_export(d)
    assert errs and any(problem in e for e in errs), errs


def test_ingest_stores_merges_and_refuses(export, tmp_path):
    src = tmp_path / "e.json"
    src.write_text(json.dumps(export))
    ok, _ = ingest(src, tmp_path / "human")
    assert ok
    ok, _ = ingest(src, tmp_path / "human")                       # same runs again: not duplicated
    stored = json.loads((tmp_path / "human" / "abcd1234efgh.json").read_text())
    assert len(stored["runs"]) == 2
    bad = copy.deepcopy(export)
    bad["consent"] = False
    src.write_text(json.dumps(bad))
    assert ingest(src, tmp_path / "human2")[0] is False
    assert not (tmp_path / "human2").exists()


def test_report_refuses_synthetic_unless_allowed(tmp_path):
    (tmp_path / "p.json").write_text(json.dumps(fake_player(1, 960000, runs=1)))
    with pytest.raises(SystemExit):
        load_runs(tmp_path, allow_synthetic=False)
    runs, info = load_runs(tmp_path, allow_synthetic=True)
    assert info["synthetic"] and runs


def test_analysis_runs_and_round_one_matches_by_construction(tmp_path):
    for i in range(6):
        (tmp_path / f"p{i}.json").write_text(json.dumps(fake_player(i, 961000, runs=2)))
    runs, _ = load_runs(tmp_path, allow_synthetic=True)
    res = analyze(runs)
    assert set(res["runs"]) == {"adaptive", "frozen"}
    assert 1 in res["accuracy_by_round"] and res["survey"]["fun"]


def test_compare_means_math():
    r = compare_means([1.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0])
    assert r["difference"] == pytest.approx(0.25)
    se = ((0.5774 / 2) ** 2 + (0.5 / 2) ** 2) ** 0.5
    assert r["se"] == pytest.approx(se, rel=1e-3) and r["likely_real"] is False
