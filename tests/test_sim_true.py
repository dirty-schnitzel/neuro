"""The exam (neuro/sim/exam.py; PLAN-simulator, step 7): how its parts count, what a forecast may know, that it is written down before a hunt is opened, and that it loads nothing it must not. That the
engine passes it is no test of the suite: python -m neuro sim exam. (tests/test_sim_exam.py is another exam's: PLAN-movement's tools/brain/sim_exam.py.)"""
import ast
import json
import math
import shutil
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest

from neuro.sim import exam as X
from neuro.sim import experiment
from neuro.sim import hunt as H
from neuro.sim.settings import Settings, fills
from neuro.sim.sheet import Sheet
from neuro.sim.world import DYING

REPO = Path(__file__).resolve().parents[1]
HG2 = 10001011
OPTIONS = Namespace(workers=1, beside_a_hunt=False, hunt=[], mine=None)


# ---- how it counts ----------------------------------------------------------------------------------------------------------
def row(t0, seed=0, **n):
    return (t0, seed, *(n.get(k.replace(" ", "_"), 0) for k in X.COUNTS))


def test_a_ratio_is_the_sums_and_its_interval_draws_whole_minutes():
    v = [row(5.0 * i, real_kills=4, kills=3 + (i // 12) % 2) for i in range(48)]                        # four minutes: 0.75, 1, 0.75, 1
    mean, lo, hi = X.ratio(v)
    assert mean == pytest.approx(0.875) and lo == pytest.approx(0.75) and hi == pytest.approx(1.0)
    assert X.ratio((v, [row(5.0 * i, kills=7) for i in range(48)]), "kills", "kills")[0] == pytest.approx(0.5)
    assert math.isnan(X.ratio([row(0.0, kills=3)])[0])


def test_the_gate_is_not_met_by_a_miss_and_an_open_row_does_not_hold_it():
    said = []
    good, bad = X._row("a", "1", "2", True, [1.0, 2.0, 3.0]), X._row("b", "1", "2", False)
    assert X.verdict(said.append, {"throws": {"gate": [good]}, "whole": {"gate": [{**bad, "open": True}]}}) is True
    assert X.verdict(said.append, {"throws": {"gate": [good]}, "whole": {"gate": [bad]}}) is False
    assert sum("MISSED" in x for x in said) == 1 and sum("open" in x for x in said) == 1 and any("1.000 / 2.000 / 3.000" in x for x in said)


def test_the_casts_a_kill_are_gated_on_every_kind_with_30_kills(monkeypatch):
    said, hits = [], X.our_hits()
    monkeypatch.setattr(X, "our_hits", lambda seed=1: hits)
    q = X.damage(said.append, OPTIONS)
    assert q["gate"][0]["met"] and "12 kinds" in q["gate"][0]["value"]
    i = next(i for i, c in enumerate(hits["casts"]) if c[2] >= 30)
    hits["casts"][i] = (*hits["casts"][i][:5], -0.11)
    assert not X.damage(said.append, OPTIONS)["gate"][0]["met"]


# ---- the supply -------------------------------------------------------------------------------------------------------------
def test_an_imposed_kill_takes_the_nearest_of_its_kind_and_the_map_fills_up_again():
    w = X.Peopled(HG2, Sheet("Neuralz"), 13)
    w.reset(4)
    alive = lambda: [m for m in w.mobs.values() if m.phase != DYING]                                    # noqa: E731
    assert len(alive()) == 13 and w.safe_until == math.inf
    kind = alive()[0].kind.id
    of = [m for m in alive() if m.kind.id == kind]
    want = min(of, key=lambda m: math.hypot(w.x(m, 1.0) - 300.0, w.y(m, 1.0) + 85.0))
    w.dies(1.0, kind, 300.0, -85.0)
    assert want.phase == DYING and len(alive()) == 12
    w.dies(1.5, 999999, 0.0, 0.0)                                                                       # (none of that kind: the nearest of all)
    assert len(alive()) == 11
    w.run(20.0)
    assert len(alive()) == 13 and not [e for e in w.events if e.what == "touch"]


def test_a_mob_counts_as_in_view_by_its_middle_and_not_under_the_minimap():
    assert X._in_view([(700.0, 400.0), (100.0, 150.0), (1400.0, 300.0), (700.0, 719.0), (700.0, 721.0)], (0.0, 0.0)) == 2


# ---- what a forecast may know -----------------------------------------------------------------------------------------------
def test_every_hunts_settings_can_be_and_no_fill_is_its_own_census():
    q = X.hunts()["hunts"]
    assert [h["name"] for h in q if h["gate"]] == ["a", "swamp"] and len({h["name"] for h in q}) == len(q)
    census = {e["fill"]: e["source"] for e in json.loads((REPO / "neuro" / "sim" / "data" / "census.json").read_text(encoding="utf-8"))[str(HG2)]}
    for h in q:
        s = Settings.from_dict(h["settings"])
        Sheet(s.character.profile, s.character.changes, s.character.buffs)
        assert s.player.name == "brain" and s.seconds >= 60 and h["why"] and subprocess.run(["git", "cat-file", "-e", h["commit"]], cwd=REPO).returncode == 0
        assert s.fill is None or s.fill in fills(s.map) and h["folder"] not in census.get(s.fill, ""), h["name"]
        assert not [c for c in s.changed() if not c.startswith(("character.level", "character.potions"))], h["name"]             # (the game as it is, he as he was)


def test_a_door_cut_out_of_the_live_hunt_is_the_engines_own():
    """Of the commit whose Door the engine's door.py was moved from: the same classes, word for word."""
    src = subprocess.run(["git", "show", "2563dbf:neuro/runtime/hunt_utility.py"], cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8")
    cut, own = (ast.parse(x) for x in (X.door_of(src), (REPO / "neuro" / "runtime" / "door.py").read_text(encoding="utf-8")))
    of = lambda t: {n.name: ast.dump(n) for n in t.body if isinstance(n, ast.ClassDef)}                 # noqa: E731
    assert set(of(cut)) == {"Expected", "Hands", "Door"} and of(cut) == of(own)
    assert not [n for n in ast.walk(cut) if isinstance(n, ast.ImportFrom) and "keyboard" in (n.module or "")]


def test_the_fingerprint_is_the_engines_and_not_the_exams(monkeypatch, tmp_path):
    was = X.fingerprint()
    for part in ("neuro", "profiles", "assets"):
        (tmp_path / part).mkdir()
    shutil.copytree(REPO / "neuro" / "sim", tmp_path / "neuro" / "sim", ignore=shutil.ignore_patterns("__pycache__"))
    for p in ("nav/body.py", "nav/camera.py", "profile.py", "gamedata.py"):
        (tmp_path / "neuro" / p).parent.mkdir(exist_ok=True)
        shutil.copy(REPO / "neuro" / p, tmp_path / "neuro" / p)
    shutil.copytree(REPO / "profiles", tmp_path / "profiles", dirs_exist_ok=True)
    (tmp_path / "assets" / "mcw").mkdir()
    shutil.copy(REPO / "assets" / "mcw" / "manifest.json", tmp_path / "assets" / "mcw")
    monkeypatch.setattr(X, "REPO", tmp_path)
    monkeypatch.setattr(X, "ASSETS", tmp_path / "assets" / "mcw")
    monkeypatch.setattr(X, "__file__", str(tmp_path / "neuro" / "sim" / "exam.py"))
    assert X.fingerprint() == was

    def more(p):
        with open(tmp_path / p, "ab") as f:
            f.write(b"\n# one more line\n")
        return X.fingerprint()
    assert more("neuro/sim/exam.py") == more("neuro/sim/app/menu.py") == more("neuro/sim/players/tape.py") == was
    a = more("neuro/sim/rules.py")
    assert a != was and more("profiles/Neuralz.toml") not in (a, was)


# ---- the forecast first, then the hunt --------------------------------------------------------------------------------------
@pytest.fixture
def bank(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "folder", lambda: tmp_path)
    monkeypatch.setattr(X, "RUNS", 2)
    monkeypatch.setattr(experiment.pool, "__defaults__", tuple((lambda: None) if d is experiment.live_hunt else d for d in experiment.pool.__defaults__))
    return tmp_path


def fake(exp):
    read = {**{k: 1.0 for k in H.TEN + H.SAID}, "EXP an hour": exp, "kills an hour": 100.0}
    return {"error": None, "read": read, "parts": [{"EXP an hour": exp}], "true": {k: 1.0 for k in X.TRUE}, "fill": 13}


def test_a_forecast_is_written_down_before_the_hunt_is_opened(bank, monkeypatch):
    seen, said = [], []

    def pool(jobs, done, a, tree=None):
        seen.append([j[2]["settings"]["seed"] for j in jobs])
        for name, _, j in jobs:
            done(name, {"seed": j["settings"]["seed"], **fake(1000.0 * (1 + j["settings"]["seed"]))})
    monkeypatch.setattr(X, "_pool", pool)
    monkeypatch.setattr(X, "tree_of", lambda rev: bank / rev)
    q = next(h for h in X.hunts()["hunts"] if h["name"] == "a")
    monkeypatch.setattr(X, "hunts", lambda: {"hunts": [q], "where": str(bank), "not read": "nothing"})
    (bank / q["folder"]).mkdir()

    def live(folder, roles):
        head = json.loads((bank / "forecasts" / f"a_{X.fingerprint()}" / "forecast.json").read_text(encoding="utf-8"))
        assert head["done"] and head["settings"]["fill"] == 13 and len(head["EXP an hour, the median of each repetition"]) == X.REPS
        assert roles["space"] == "attack"
        return "the hunt"
    monkeypatch.setattr(H, "live", live)
    monkeypatch.setattr(H, "figures", lambda h, m, s: {**fake(4000.0)["read"], "minutes": 14.9})
    monkeypatch.setattr(X, "parts_of", lambda h: [{"EXP an hour": 4000.0}])
    r = X.whole(said.append, OPTIONS)
    assert seen == [[1, 2, 3, 4, 5, 6]] and r["hunts"]["a"]["repetitions"] == [2500.0, 4500.0, 6500.0]
    a, mine = r["gate"]
    assert a["met"] and a["value"] == "-11.1 %" and mine["open"]                                        # (4000 against the middle one, 4500)
    X.whole(said.append, OPTIONS)
    assert len(seen) == 1                                                                               # (the forecast of an engine that has not changed is kept)
    monkeypatch.setattr(X, "RUNS", 3)
    X.whole(said.append, OPTIONS)
    assert seen[1] == [7, 8, 9]


def test_a_run_that_broke_off_is_told_and_not_counted(bank):
    q = {"gate": True}
    rows = [{"seed": 1, **fake(1000.0)}, {"seed": 2, "error": "KeyError(-6)"}, *({"seed": i, **fake(3000.0)} for i in range(3, 7))]
    assert X.medians(q, rows) == [1000.0, 3000.0, 3000.0] and X.runs_of({"gate": False}) == 2


def test_a_hunts_own_code_plays_in_this_engine(bank):
    """The tree of the first live hunts, whose brain knows no links yet: a few seconds of it, in a process of its own."""
    d = X.tree_of("dc61b7f7")
    assert (d / "neuro" / "brain" / "utility" / "way.py").exists() and not (d / "neuro" / "brain" / "utility" / "mover.py").exists()
    assert (d / "neuro" / "sim" / "world.py").read_bytes() == (REPO / "neuro" / "sim" / "world.py").read_bytes() and X.tree_of("dc61b7f7") == d
    s = {**next(h for h in X.hunts()["hunts"] if h["name"] == "1")["settings"], "seconds": 20.0, "seed": 2}
    got = []
    X._pool([("1", "one", {"part": "hunt", "settings": Settings.from_dict(s).to_dict()})], lambda k, r: got.append(r), OPTIONS, d)
    assert got[0]["error"] is None and got[0]["seconds"] == 20.0 and got[0]["read"]["casts a kill"] > 0 and got[0]["fill"] == 15


# ---- the user's own ---------------------------------------------------------------------------------------------------------
def test_his_rests_are_left_out_on_both_sides(monkeypatch, tmp_path):
    keys = [k for t in range(0, 100, 2) for k in ((float(t), "left", True), (t + 1.0, "left", False))]
    keys += [k for t in range(160, 260, 2) for k in ((float(t), "left", True), (t + 1.0, "left", False))]
    q = X.of_play([(50.0, 28), (200.0, 28), (300.0, 28)], keys, 260.0)
    assert q["of play"] == pytest.approx((260 - 61) / 60) and q["EXP an hour of play"] == pytest.approx(56 * 3600 / 199)
    s = Settings.from_dict({"map": 10003061, "character": {"profile": "Beeperz"}, "seconds": 260.0})
    log = [{"head": {"settings": s.to_dict()}}, *({"k": [t, "x", role, int(d)]} for t, role, d in keys), {"e": ["kill", 50.0, 1, 1, 14, 28, 1]}, {"e": ["kill", 200.0, 2, 2, 14, 28, 1]}, {"end": {"seconds": 260.0}}]
    (tmp_path / "play.jsonl").write_text("\n".join(map(json.dumps, log)), encoding="utf-8")
    monkeypatch.setattr(X, "recorded", lambda c: {"minutes": 30.0, "of play": 29.0, "EXP an hour of play": {"K1": 1100.0, "REF": 1300.0}[c], "kills an hour of play": 40.0})
    said = []
    r = X.mine(said.append, Namespace(mine=tmp_path / "play.jsonl"))
    assert r["mine"]["EXP an hour of play"] == pytest.approx(q["EXP an hour of play"]) and "-15.6 %" in r["gate"][0]["value"] and not r["gate"][0]["met"]


# ---- the command ------------------------------------------------------------------------------------------------------------
def test_the_command_writes_a_report_with_its_date_its_commit_and_the_clients_data(bank, monkeypatch, capsys):
    from neuro.sim.app import main
    assert main(["exam", "damage"]) == 0
    d = next((bank / "reports").iterdir())
    text, q = (d / "exam.txt").read_text(encoding="utf-8"), json.loads((d / "exam.json").read_text(encoding="utf-8"))
    assert q["engine"][:8] in d.name and q["engine"] in text and str(q["client"]) in text and "measured on: nothing fitted" in text and "MET" in text and q["parts"]["damage"]["seconds"] >= 0
    with pytest.raises(SystemExit):
        main(["exam", "luck"])


def test_it_loads_nothing_of_a_picture_and_nothing_that_presses_a_key():
    code = "from neuro.sim import exam, hunt\nfrom neuro.sim.players import tape\nimport sys\nprint(*sys.modules)"
    got = set(subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, check=True).stdout.split())
    assert "neuro.sim.exam" in got and not {"cv2", "torch", "PySide6", "dxcam", "mss", "serial", "neuro.keyboard", "neuro.capture", "neuro.leonardo"} & got
    assert not [m for m in got if m.startswith(("neuro.sim.draw", "neuro.sim.app", "neuro.perception", "neuro.runtime.hunt", "neuro.card.hunt"))]


def test_beside_a_live_hunt_it_starts_nothing_unless_told(monkeypatch):
    monkeypatch.setattr(experiment.pool, "__defaults__", tuple((lambda: "neuro play") if d is experiment.live_hunt else d for d in experiment.pool.__defaults__))
    with pytest.raises(SystemExit, match="neuro play is on"):
        X._pool([("x", "x", {})], None, OPTIONS)
