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
from neuro.sim import run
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
    monkeypatch.setattr(X, "our_hits", lambda seed=1, beside=False: hits)
    q = X.damage(said.append, OPTIONS)
    assert q["gate"][0]["met"] and "12 kinds" in q["gate"][0]["value"]
    i = next(i for i, c in enumerate(hits["casts"]) if c[2] >= 30)
    hits["casts"][i] = (*hits["casts"][i][:5], -0.11)
    assert not X.damage(said.append, OPTIONS)["gate"][0]["met"]


# ---- the two tapes beside the gate (The Murky Swamp II) ---------------------------------------------------------------------
def test_the_tapes_beside_the_gate_are_none_of_the_nine_and_say_what_they_were_used_for():
    assert set(X.MORE_TAPES) == {"K3", "CF"} and not set(X.MORE_TAPES) & set(X.TAPES) and not set(X.MORE) & set(X.SETS)
    assert len(X.TAPES) == 9 and all(len(X.USED[c]) > 20 for c in X.MORE_TAPES)
    most = {name: (s.hp, s.mp) for name, (_, profile, was, _) in X.MORE.items() for s in [Sheet(profile, was)]}
    assert most == {"K3": (1232, 1021), "CF, level 34": (1232, 1021), "CF, level 35": (1254, 1038)}      # (the HUD's, read off the recordings)
    assert [t for t, _ in X.sheets("CF")] == [0.0, 458.15] and [s.stats.level for _, s in X.sheets("CF")] == [34, 35] and len(X.sheets("K1")) == 1


def tapes_of(good, bad):
    """What _tapes brings: every window of the nine `good` kills of 4, the two beside them `bad`."""
    return lambda a, hows, caps=None: {(c, how, r): [row(5.0 * i, real_kills=4, kills=bad if c in X.MORE_TAPES and how != "lent" else good, real_touches_from_2_s=2, touches_from_2_s=3) for i in range(48)]
                                       for c in (caps or X.TAPES) for how in hows for r in range(X.REPS)}


@pytest.mark.parametrize("part", ["throws", "moves"])
def test_a_tape_beside_the_gate_is_told_and_moves_no_row_of_it(monkeypatch, part):
    monkeypatch.setattr(X, "following", lambda say: {})
    monkeypatch.setattr(X, "followed_beside", lambda say: {})
    gates, told = [], []
    for bad in (4, 0):
        said = []
        monkeypatch.setattr(X, "_tapes", tapes_of(4, bad))
        q = getattr(X, part)(said.append, OPTIONS)
        gates.append(q["gate"])
        told.append(said)
        assert set(q["beside"]) == {"K3", "CF"} and set(q["tapes"]) == set(X.TAPES)
    assert gates[0] == gates[1] and gates[0][0]["met"]
    first = [i for i, x in enumerate(told[0]) if "NOT IN THE GATE" in x][0]
    assert told[0][:first] == told[1][:first] and told[0][first:] != told[1][first:] and not any("Swamp" in x for x in told[0][:first])


def test_the_touches_beside_the_gate_are_held_against_the_recorded(monkeypatch):
    said = []
    monkeypatch.setattr(X, "_tapes", tapes_of(4, 4))
    q = X.throws(said.append, OPTIONS)["beside"]["K3"]["touches"]
    assert len(q) == X.REPS and q[0][0] == pytest.approx(1.5)
    r = X.from_2_s([0.5, 1.99, 2.0, 14.9, 15.0])
    assert r == 2


def test_the_damage_beside_the_gate_is_another_table(monkeypatch):
    was = X.our_hits()
    assert {n for n, *_ in was["hits"]} <= set(X.SETS) and {n for n, *_ in X.our_hits(1, True)["casts"]} == set(X.MORE)
    d = X.seen()
    d["beside the gate"]["casts a kill"]["K3"]["29"] = {"9": 500}
    monkeypatch.setattr(X, "seen", lambda: d)
    assert X.our_hits() == was and max(c[3] for c in X.our_hits(1, True)["casts"]) == 9.0


def test_beside_the_gate_a_stretch_too_short_for_the_figure_is_said_and_not_counted(monkeypatch):
    from types import SimpleNamespace as NS
    import numpy as np
    tau = np.arange(0, 2.0, 1 / 60)
    s = NS(kind=29, tau=tau, x=100.0 + 0 * tau, mx=300.0 + 0 * tau, same=tau >= 0, ends=(-500.0, 500.0), vw=100.0, dur=float(tau[-1]))
    said = []
    q = X._followed(said.append, {"K3, Ligator": [s, s]}, True)["K3, Ligator"]
    assert "none of 4 s" in said[0] and "nan" not in said[0] and q["of 4 s and more"] == 0


def test_a_census_that_is_the_formulas_number_is_not_run_twice(monkeypatch):
    jobs, said = [], []

    def pool(j, done, a, tree=None):
        for k, _, q in j:
            jobs.append(k[:2])
            done(k, [3.0] * len(q["seeds"]))
    monkeypatch.setattr(X, "_pool", pool)
    monkeypatch.setattr(X, "tape", lambda c: Namespace(map_id=10003111 if c in X.MORE_TAPES else HG2 if c == "N5" else 10003061))
    monkeypatch.setattr(X, "really_in_view", lambda c: [(60.0 * i, 3) for i in range(5)])
    r = X.supply(said.append, OPTIONS)
    assert set(jobs) == {("K1", None), ("K1", 17), ("REF", None), ("REF", 17), ("N5", None), ("N5", 14), ("K3", None), ("CF", None), ("CF", 17)}
    assert len(r["gate"]) == 3 and set(r["beside"]) == {"K3, the formula's 16 = its own census", "CF, the formula's 16", "CF, its own census 17"} and len(r["rows"]) == 6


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
        assert not [c for c in s.changed() if not c.startswith(("character.level", "character.potions", "character.pet"))], h["name"]             # (the game as it is, he as he was)


def test_beeperzs_hunts_of_the_old_claw_are_played_with_it():
    """He was hunted with Steel Titans until 2026-12-28; profiles/Beeperz.toml goes on with him (another claw, gear and level): a forecast of these must not. HP and MP: the HUD's most in each hunt's own ticks.jsonl."""
    was = {"b": (34, 1232, 1021), **{n: (35, 1254, 1038) for n in ("at4", "at4, 1", "at4, 2", "at4, 3", "at4, roam", "swamp", "swamp, 52 min")}}
    sheets = {h["name"]: X._sheet(Settings.from_dict(h["settings"])) for h in X.hunts()["hunts"] if h["name"] in was}
    assert {n: (s.prof.weapon, s.prof.level, s.hp, s.mp) for n, s in sheets.items()} == {n: ("Steel Titans", *q) for n, q in was.items()}


def test_a_door_cut_out_of_the_live_hunt_is_the_engines_own():
    """Of the commit whose Door the engine's door.py was moved from: the same classes, word for word, as door.py had at its move (it has grown since)."""
    src, moved = (subprocess.run(["git", "show", of], cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8") for of in ("2563dbf:neuro/runtime/hunt_utility.py", "f957929a:neuro/runtime/door.py"))
    cut, own = (ast.parse(x) for x in (X.door_of(src), moved))
    of = lambda t: {n.name: ast.dump(n) for n in t.body if isinstance(n, ast.ClassDef)}                 # noqa: E731
    assert set(of(cut)) == {"Expected", "Hands", "Door"} and of(cut) == of(own)
    assert not [n for n in ast.walk(cut) if isinstance(n, ast.ImportFrom) and "keyboard" in (n.module or "")]


def test_the_fingerprint_is_the_engines_and_not_the_exams(monkeypatch, tmp_path):
    was = X.fingerprint()
    for part in ("neuro", "profiles", "assets"):
        (tmp_path / part).mkdir()
    shutil.copytree(REPO / "neuro" / "sim", tmp_path / "neuro" / "sim", ignore=shutil.ignore_patterns("__pycache__"))
    for p in ("nav/body.py", "nav/camera.py", "facing.py", "profile.py", "gamedata.py"):
        (tmp_path / "neuro" / p).parent.mkdir(exist_ok=True)
        shutil.copy(REPO / "neuro" / p, tmp_path / "neuro" / p)
    shutil.copytree(REPO / "profiles", tmp_path / "profiles", dirs_exist_ok=True)
    (tmp_path / "assets" / "mcw").mkdir()
    shutil.copy(REPO / "assets" / "mcw" / "manifest.json", tmp_path / "assets" / "mcw")
    monkeypatch.setattr(run, "REPO", tmp_path)
    monkeypatch.setattr(run, "ASSETS", tmp_path / "assets" / "mcw")
    monkeypatch.setattr(run, "__file__", str(tmp_path / "neuro" / "sim" / "run.py"))
    assert X.fingerprint() == was

    def more(p):
        with open(tmp_path / p, "ab") as f:
            f.write(b"\n# one more line\n")
        return X.fingerprint()
    assert more("neuro/sim/exam.py") == more("neuro/sim/app/menu.py") == more("neuro/sim/players/tape.py") == was
    a = more("neuro/sim/rules.py")
    assert a != was and more("profiles/Neuralz.toml") not in (a, was)
    b = more("neuro/sim/measures.py")                                           # (a kept forecast holds the figures too: read by another definition it is another)
    assert b not in (a, was) and more("neuro/sim/hunt.py") not in (a, b, was)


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


def test_a_kept_forecast_is_the_same_brains(bank, monkeypatch):
    """Another commit in hunts.json is another brain: none of the old one's rows is told or left in the file, also of a forecast begun and not finished. The same commit written longer, or another text, is no other."""
    asked, stop = [], []

    def pool(jobs, done, a, tree=None):
        asked.append((tree.name, [j[2]["settings"]["seed"] for j in jobs]))
        for name, _, j in jobs:
            done(name, {"seed": j["settings"]["seed"], **fake(1000.0), "by": tree.name})
            if stop:
                raise stop.pop()

    def tree_of(rev):
        if rev == "bad":
            raise SystemExit("bad has no Door")
        return bank / rev
    monkeypatch.setattr(X, "_pool", pool)
    monkeypatch.setattr(X, "tree_of", tree_of)
    q = {**next(h for h in X.hunts()["hunts"] if h["name"] == "2"), "commit": "aaaa1111"}               # (two runs of it)
    d = bank / "forecasts" / f"2_{X.fingerprint()}"

    def whose(**other):
        r = X.forecast({**q, **other}, OPTIONS)
        rows = [json.loads(x) for x in (d / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
        assert rows == r["rows"] and [x["seed"] for x in rows] == [1, 2] and r["head"]["done"]
        return r["head"]["the brain's commit"], {x["by"] for x in rows}
    assert whose() == ("aaaa1111", {"aaaa1111"}) and len(asked) == 1
    assert whose(why="another text", folder="another", gate=False) == whose(commit="aaaa1111" + 32 * "0") == whose(commit="aaaa111") == ("aaaa1111", {"aaaa1111"}) and len(asked) == 1
    assert whose(commit="bbbb2222") == ("bbbb2222", {"bbbb2222"}) and asked[1:] == [("bbbb2222", [1, 2])]
    with pytest.raises(SystemExit, match="no Door"):                                                    # (a commit that cannot be played costs no row that is there)
        X.forecast({**q, "commit": "bad"}, OPTIONS)
    assert whose(commit="bbbb2222") == ("bbbb2222", {"bbbb2222"}) and len(asked) == 2

    stop.append(KeyboardInterrupt)                                                                      # begun by a third, broken off after a run
    with pytest.raises(KeyboardInterrupt):
        X.forecast({**q, "commit": "cccc3333"}, OPTIONS)
    assert whose(commit="cccc3333") == ("cccc3333", {"cccc3333"}) and asked[-1] == ("cccc3333", [2])    # (the same goes on with it)
    stop.append(KeyboardInterrupt)
    with pytest.raises(KeyboardInterrupt):
        X.forecast({**q, "commit": "dddd4444"}, OPTIONS)
    assert whose() == ("aaaa1111", {"aaaa1111"}) and asked[-1] == ("aaaa1111", [1, 2])                  # (another begins anew)


def test_a_forecast_broken_off_between_its_two_files_leaves_no_row_of_another(bank, monkeypatch):
    monkeypatch.setattr(X, "tree_of", lambda rev: bank / rev)
    monkeypatch.setattr(X, "_pool", lambda jobs, done, a, tree=None: [done(n, {"seed": j["settings"]["seed"], **fake(1000.0), "by": tree.name}) for n, _, j in jobs])
    q = {**next(h for h in X.hunts()["hunts"] if h["name"] == "2"), "commit": "aaaa1111"}
    X.forecast(q, OPTIONS)
    write = Path.write_text

    def cut(p, text, **k):
        write(p, text, **k)
        raise KeyboardInterrupt
    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):                                  # after the first file it writes
        m.setattr(Path, "write_text", cut)
        X.forecast({**q, "commit": "bbbb2222"}, OPTIONS)
    assert {r["by"] for r in X.forecast({**q, "commit": "bbbb2222"}, OPTIONS)["rows"]} == {"bbbb2222"}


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


def test_a_hunt_is_played_with_its_own_door(bank, monkeypatch):
    """Of a commit from before runtime/door.py it is cut out of its hunt_utility.py, of a later one it is that commit's file; never the present one, and none at all is told."""
    repo, door, hunt = bank / "repo", "neuro/runtime/door.py", "neuro/runtime/hunt_utility.py"
    git = lambda *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", "-c", "commit.gpgsign=false", *a], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()     # noqa: E731
    for part in ("neuro/runtime", "neuro/nav", "profiles", "styles", "assets/mcw"):
        (repo / part).mkdir(parents=True)

    def at(files):
        for p in (door, hunt):
            (repo / p).unlink(missing_ok=True)
        for p, text in files.items():
            (repo / p).write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-m", "x")
        return git("rev-parse", "HEAD")
    git("init")
    body = "class Door:\n    of = {!r}\n"
    before = at({hunt: "from .. import keyboard\n\n\n" + body.format("before"), "neuro/nav/navmap.py": "SAME = 3\n"})
    after = at({hunt: "from .door import Door\n", door: body.format("after"), "neuro/nav/navmap.py": "SAME = 4\n"})
    neither = at({hunt: "class HuntBody:\n    pass\n"})
    nothing = at({})
    at({hunt: "from .door import Door\n", door: body.format("now"), "neuro/nav/navmap.py": "SAME = 5\n"})
    monkeypatch.setattr(X, "REPO", repo)
    monkeypatch.setattr(X, "fingerprint", lambda: "engine")
    old = bank / "trees" / f"{after}_engine" / "neuro" / "runtime"                                      # (a tree of before 2026-12-28: whole, and the present door in it)
    old.mkdir(parents=True)
    (old / "door.py").write_text(body.format("now"), encoding="utf-8")
    (old.parents[1] / "whole").write_text(after, encoding="utf-8")
    for rev, of, same in ((after, "after", 4), (before, "before", 3)):
        d = X.tree_of(rev)
        text = (d / door).read_text(encoding="utf-8")
        assert f"of = {of!r}" in text and "keyboard" not in text and (d / "neuro/nav/navmap.py").read_text(encoding="utf-8") == f"SAME = {same}\n"
        (d / "kept").write_text("", encoding="utf-8")
        assert X.tree_of(rev) == d and (d / "kept").exists()
    for rev in (neither, nothing, "0" * 40):
        with pytest.raises(SystemExit, match="no Door"):
            X.tree_of(rev)


def test_all_that_a_run_of_the_bot_loads_is_the_hunts_own_or_in_the_fingerprint(bank):
    """The present brain's run and one of the first live hunts'. But this exam's own file, left out on purpose, and packages' first files that hold no code."""
    s = Settings.from_dict({"map": HG2, "character": {"profile": "Neuralz"}, "seconds": 5.0, "seed": 1, "player": {"name": "brain"}}).to_dict()
    code = f"import json, sys\nfrom neuro.sim import exam\nassert exam.played(json.loads({json.dumps(s)!r}))['error'] is None\n" \
           "print(*(m.__file__ for n, m in sorted(sys.modules.items()) if n.split('.')[0] == 'neuro'), sep='\\n')"
    known = {p.relative_to(REPO) for p in X.engine_files()} | {Path("neuro/sim/exam.py")}
    empty = lambda p: p.name == "__init__.py" and all(isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) for n in ast.parse(p.read_text(encoding="utf-8")).body)     # noqa: E731
    for root in (REPO, X.tree_of("dc61b7f7").resolve()):
        got = {Path(p).resolve().relative_to(root) for p in subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()}
        assert Path("neuro/sim/world.py") in got and Path("neuro/brain/utility/combat.py") in got
        assert not sorted(p.as_posix() for p in got if p not in known and not any(p.is_relative_to(o) for o in X.OWN) and not empty(root / p)), root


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


def test_his_hunt_on_the_murky_swamp_is_held_against_his_two_recordings_there(monkeypatch, tmp_path):
    """The sitting's map (the user, 2026-12-27): K3 and CF, the mean of both. A level he had on them is told as that, any other as a change of the game."""
    monkeypatch.setattr(X, "recorded", lambda c: {"minutes": 30.0, "of play": 29.0, "EXP an hour of play": {"K3": 58464.0, "CF": 51784.0}[c], "kills an hour of play": 1000.0})
    assert X.MINE[10003111] == ["K3", "CF"] and X.levels_on("K3") == [34] and X.levels_on("CF") == [34, 35] and X.levels_on("REF") == [33, 34]
    keys = [k for t in range(0, 900, 2) for k in ((float(t), "left", True), (t + 1.0, "left", False))]
    for changes, says, never in (({}, "of play", "NOT THE REAL"), ({"level": 34}, "at level 34, as he was on K3 and CF", "NOT THE REAL"), ({"level": 35}, "at level 35, as he was on CF", "NOT THE REAL"),
                                 ({"level": 40}, "NOT THE REAL GAME'S: character.level: 40", "as he was")):
        s = Settings.from_dict({"map": 10003111, "character": {"profile": "Beeperz", "changes": changes}, "seconds": 900.0})
        log = [{"head": {"settings": s.to_dict()}}, *({"k": [t, "x", role, int(d)]} for t, role, d in keys), *({"e": ["kill", 2.0 * i, i, i, 29, 58, 1]} for i in range(1, 238)), {"end": {"seconds": 900.0}}]
        (tmp_path / "play.jsonl").write_text("\n".join(map(json.dumps, log)), encoding="utf-8")
        said = []
        r = X.mine(said.append, Namespace(mine=tmp_path / "play.jsonl"))
        assert says in said[0] and never not in said[0] and "K3 (level 34)" in said[1] and "CF (level 34 and 35)" in said[2]
        assert "55,124" in r["gate"][0]["value"] and r["gate"][0]["met"]                          # (237 x 58 EXP in a quarter of an hour: 54,984)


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
