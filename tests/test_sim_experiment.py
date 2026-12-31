"""Experiments without a window (neuro/sim/experiment.py, PLAN-simulator step 6): the numbers of a comparison, the workers, the guard beside a live hunt, the two commands and what they write."""
import csv
import json
import random
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from neuro.sim import experiment as X
from neuro.sim import measures as M
from neuro.sim import run
from neuro.sim.settings import Character, Factors, Mobs, Player, Settings
from test_sim_brain import SENDERS, loaded

REPO = Path(__file__).resolve().parents[1]
HG2 = 10001011


def quiet():
    return None


def settings(seconds=6.0, **kw) -> Settings:
    return Settings(HG2, Character("Neuralz"), **{**dict(fill=13, seconds=seconds, player=Player("brain", {})), **kw})


def files(d: Path) -> dict:
    return {str(p.relative_to(d)): p.read_bytes() for p in d.rglob("*") if p.is_file()}


def rows(n: int, shift=0.0, noise=1.0, setting="A", seed=0, kills=100.0) -> list:
    """Made-up runs: every figure `kills` and its noise; EXP shifted by a share."""
    r = random.Random(f"{setting}{seed}")
    return [{"setting": setting, "seed": s, "error": None, "by": {}, "figures": {k: kills * (1 + noise * r.gauss(0, 0.05)) * (1 + shift * (k == "EXP an hour")) for k in M.FIGURES}}
            for s in range(1, n + 1)]


# ---- the numbers ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("df, sure, t", [(1, 0.95, 12.706), (7, 0.95, 2.3646), (39, 0.95, 2.0227), (39, 0.99, 2.7079), (1000, 0.95, 1.9623)])
def test_students_t_is_the_tables(df, sure, t):
    assert X.t_limit(df, sure) == pytest.approx(t, abs=2e-3) and X.t_beyond(t, df) == pytest.approx(1 - sure, abs=1e-4)


def test_a_difference_is_taken_seed_by_seed():
    a, b = {1: 10.0, 2: 20.0, 3: 30.0, 9: 5.0}, {3: 32.0, 2: 21.0, 1: 13.0, 4: 1.0}
    d = X.difference(a, b)
    assert d["n"] == 3 and d["mean"] == 2.0 and d["high"] - 2 == pytest.approx(4.3027 / 3 ** 0.5, abs=1e-3) and d["of"][0] == pytest.approx(10.0)
    assert d["runs"][5] == 8 and d["runs"][2] == 50                             # ((1.96 + 0.84) x 1 / (5 % of 20))^2
    assert X.difference({1: 1.0, 2: None}, {1: 2.0, 2: 3.0}) is None
    same = X.difference(a, dict(a))
    assert (same["mean"], same["low"], same["high"], same["p"]) == (0.0, 0.0, 0.0, 1.0)


def test_the_interval_holds_the_truth_as_often_as_it_says():
    r, hit = random.Random(5), 0
    for _ in range(1000):
        d = X.difference({s: 0.0 for s in range(12)}, {s: r.gauss(3.0, 2.0) for s in range(12)})
        hit += d["low"] <= 3.0 <= d["high"]
    assert 930 <= hit <= 968


def test_the_runs_told_find_that_difference_in_8_of_10():
    r, sd, found = random.Random(8), 7.0, 0
    n = X.difference({s: 100.0 for s in range(400)}, {s: 100 + r.gauss(0, sd) for s in range(400)})["runs"][5]
    for _ in range(600):
        d = X.difference({s: 100.0 for s in range(n)}, {s: r.gauss(105.0, sd) for s in range(n)})
        found += d["low"] > 0
    assert 0.72 <= found / 600 <= 0.88


def test_a_figure_is_called_different_only_with_all_of_them_asked_at_once():
    """Thirty figures: with nothing between the two settings one or two intervals miss 0; no row is called different but in one table of twenty."""
    missed, called = 0, 0
    for k in range(60):
        t = X.table(rows(20, seed=k) + rows(20, setting="B", seed=k), ["A", "B"])
        d = [q["difference"] for q in t.values()]
        missed += sum(q["low"] > 0 or q["high"] < 0 for q in d)
        called += any(q["different"] for q in d)
    assert missed >= 60 and called <= 7
    t = X.table(rows(20) + rows(20, setting="B", shift=0.12), ["A", "B"])
    assert [k for (g, k), q in t.items() if q["difference"]["different"]] == ["EXP an hour"]


def test_a_run_that_broke_off_is_not_counted_and_is_told():
    v = rows(5) + rows(5, setting="B")
    v[1] = {"setting": "A", "seed": 2, "error": "KeyError(-6)"}
    t = X.table(v, ["A", "B"])
    assert t[None, "EXP an hour"]["each"][0]["n"] == 4 == t[None, "EXP an hour"]["difference"]["n"] and t[None, "EXP an hour"]["each"][1]["n"] == 5


def test_runs_ended_by_the_cards_lateness_are_told_apart_from_the_bots_own_ends():
    s = Settings(10001011, Character("Neuralz"), player=Player("brain"))
    of = lambda seed, **more: {"setting": "A", "seed": seed, "error": None, "stop": None, "died": None, "fell": None, "late_stop": None, "marks": [], "fill": 13, **more}        # noqa: E731
    rows = [of(1), of(2, stop="stopped: two jump keys", late_stop=[31.2, "stopped: two jump keys"]), of(3, stop="no MP potion is left"), of(4, stop="out of stars")]
    said = [t for t, warn in X.notes({"settings": {"A": s.to_dict()}, "seeds": [1, 2, 3, 4], "apart": None, "engine": "x"}, rows) if warn]
    assert any(t.startswith("2 of 4 runs were ended by the bot itself") for t in said) and any(t.startswith("1 of 4 runs were ended by the card's lateness") for t in said)


def test_what_only_some_runs_have_counts_as_none_there():
    v = rows(2)
    v[0]["by"] = {"kills an hour, by kind": {"Slime": 40.0}}
    assert X.table(v, ["A"])["kills an hour, by kind", "Slime"]["each"][0]["mean"] == 20.0


# ---- the guard --------------------------------------------------------------------------------------------------------------
def programs(*lines) -> dict:
    return {(str(i), "08:00:00"): x for i, x in enumerate(lines)}


@pytest.mark.parametrize("line, hunts", [
    (r"C:\neuro\.venv\Scripts\python.exe -m neuro play", "neuro play"), (r'"C:\a b\python.exe" -u -m neuro serve runs\v2 --card', "neuro serve"), ("python -m neuro run runs\\v2 --seconds 9", "neuro run"),
    ("python -m neuro record --card", "neuro record"), ('"python" "-m" "neuro" "watch" "runs\\watch"', "neuro watch"),
    ("python -m neuro sim run x.json", None), ("python -m neuro sim", None), ("python -m neuro dash", None), ("python -m pytest tests/test_neuro_run.py", None), ("python tools/sim/s6_gate.py run", None)])
def test_a_live_hunt_is_known_by_its_command(line, hunts):
    assert X.live_hunt(lambda: programs("python x.py", line)) == hunts


def test_a_program_that_may_not_be_read_is_taken_for_one():
    """The live bot runs as administrator: from another console Windows does not show its command line."""
    looks = iter([programs("python a.py", None), programs("python a.py")])
    assert "administrator" in X.live_hunt(lambda: programs("python a.py", None)) and X.live_hunt(lambda: next(looks)) is None


@pytest.mark.parametrize("second", [("8", "08:00:01"), ("7", "08:00:01")])
def test_programs_that_come_and_go_are_not_taken_for_one(second):
    """One that is just starting or ending has no command line either: hidden in both looks, but not the same one (a number is given again to a new program)."""
    looks = iter([{("7", "08:00:00"): None}, {second: None}])
    assert X.live_hunt(lambda: next(looks)) is None


def test_a_hidden_hunt_is_seen_among_programs_that_come_and_go():
    bot = ("5", "07:00:00")
    looks = iter([{("7", "08:00:00"): None, bot: None}, {bot: None, ("8", "08:00:01"): None}])
    assert "administrator" in X.live_hunt(lambda: next(looks))


def test_this_pcs_own_programs_are_seen():
    p = subprocess.Popen([sys.executable, "-c", "input()\n", "a stand-in of a test"], stdin=subprocess.PIPE, text=True)   # (no hunt's words: other sessions look for them)
    try:
        a, b = ({k for k, x in X.processes().items() if x and "a stand-in of a test" in x} for _ in range(2))
        assert a and a == b and all(n.isdigit() and began for n, began in a)
    finally:
        p.communicate("\n")


def test_beside_a_live_hunt_nothing_starts_unless_told(tmp_path):
    with pytest.raises(X.HuntOn, match="neuro play is on"):
        X.experiment({"A": settings()}, [1], tmp_path / "x", look=lambda: "neuro play")
    assert not list((tmp_path / "x").iterdir())


def test_one_that_begins_later_stops_the_workers_and_two_go_on_when_told(monkeypatch):
    now, hunt, said = [0.0], [None], []
    monkeypatch.setattr(X.time, "monotonic", lambda: now[0])
    alone, beside = X.Gate(4, False, lambda: hunt[0], said.append), X.Gate(4, True, lambda: hunt[0], said.append)
    ask = lambda g: [g.open_for(i) for i in range(4)]                           # noqa: E731
    assert ask(alone) == ask(beside) == [True] * 4
    hunt[0], now[0] = "neuro serve", X.LOOK_S - 1
    assert ask(alone) == [True] * 4                                             # (it looks every 20 s)
    now[0] = X.LOOK_S
    assert ask(alone) == [False] * 4 and ask(beside) == [True, True, False, False] and any("wait" in x for x in said)
    hunt[0], now[0] = None, 2 * X.LOOK_S
    assert ask(alone) == [True] * 4


# ---- the runs ---------------------------------------------------------------------------------------------------------------
def test_two_settings_are_run_on_the_same_seeds_and_go_on_where_they_stopped(tmp_path):
    b = settings(mobs=Mobs(Factors(speed=1.5)))
    r, v = X.experiment({"A": settings(), "B": b}, [3, 4], tmp_path / "x", workers=2, look=quiet, say=lambda s: None)
    assert [(q["setting"], q["seed"]) for q in v] == [("A", 3), ("B", 3), ("A", 4), ("B", 4)] and len({q["digest"] for q in v}) == 4 and r["apart"] == ["mobs.every.speed: 1.0 -> 1.5"]
    assert v[0] == {**X.one(settings(seed=3)), "setting": "A", "cpu": v[0]["cpu"]}      # (in this process, the same)
    log = tmp_path / "x" / "runs.jsonl"
    kept = log.read_text(encoding="utf-8").splitlines()
    log.write_text("\n".join(kept[:3]) + "\n", encoding="utf-8")
    _, again = X.experiment({"A": settings(), "B": b}, [3, 4], tmp_path / "x", look=quiet, say=lambda s: None)
    assert [q["digest"] for q in again] == [q["digest"] for q in v] and log.read_text(encoding="utf-8").splitlines()[:3] == kept[:3]
    with pytest.raises(X.Wrong, match="another experiment"):
        X.experiment({"A": settings(), "B": settings()}, [3, 4], tmp_path / "x", look=quiet)


def nobody(jobs, done, *a, **k):
    """In the workers' place: a run is a line."""
    for name, s, _ in jobs:
        done(name, {"seed": s.seed, "error": None})


@pytest.fixture
def tree(tmp_path, monkeypatch):
    """The files a run is made of in a folder of the test's own, in the state of a commit and uncommitted changes; the runs are none."""
    to = tmp_path / "repo"
    for part in ("neuro", "styles", "profiles"):
        shutil.copytree(REPO / part, to / part, ignore=shutil.ignore_patterns("__pycache__"))
    (to / "assets" / "mcw").mkdir(parents=True)
    shutil.copy(REPO / "assets" / "mcw" / "manifest.json", to / "assets" / "mcw")
    for k, v in (("REPO", to), ("ASSETS", to / "assets" / "mcw"), ("__file__", str(to / "neuro" / "sim" / "run.py"))):
        monkeypatch.setattr(run, k, v, raising=False)
    monkeypatch.setattr(X, "commit", lambda: "abc-dirty")
    monkeypatch.setattr(X, "play", nobody)
    return to


def more(p):
    with open(p, "ab") as f:
        f.write(b"\n")


@pytest.mark.parametrize("file", ["neuro/sim/rules.py", "neuro/sim/data/mob_legs.json", "neuro/brain/utility/combat.py", "neuro/config.py", "neuro/runtime/door.py", "neuro/nav/body.py", "styles/user.brain.json",
                                  "profiles/Neuralz.toml", "profiles/New one.toml", "neuro/brain/utility/new.py"])
def test_an_experiment_goes_on_only_with_the_code_its_runs_were_made_with(tree, tmp_path, file):
    """A file changed, or a new one, without a commit: the commit's name stays the same."""
    d, go = tmp_path / "x", lambda n: X.experiment({"A": settings()}, list(range(1, n + 1)), tmp_path / "x", look=quiet)             # noqa: E731
    go(2)
    assert [r["seed"] for r in go(3)[1]] == [1, 2, 3]                                                   # (nothing changed: on)
    was = files(d)
    more(tree / file)
    with pytest.raises(X.Wrong, match="without a commit.*another --name"):
        go(4)
    assert files(d) == was
    assert [r["seed"] for r in go(3)[1]] == [1, 2, 3] and files(d) == was                               # (nothing is missing: it is told as before)


def test_what_makes_no_run_stops_no_experiment(tree, tmp_path):
    go = lambda n: X.experiment({"A": settings()}, list(range(1, n + 1)), tmp_path / "x", look=quiet)                                # noqa: E731
    go(2)
    for p in ("neuro/sim/app/menu.py", "neuro/sim/draw/chart.py", "neuro/sim/exam.py", "neuro/perception/hud.py", "neuro/sim/world.py~"):
        more(tree / p)
    p = tree / "neuro/sim/world.py"
    p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    assert len(go(3)[1]) == 3


@pytest.mark.parametrize("engine, on", [("abc", True), ("abc-dirty", False), (None, False)])
def test_an_older_experiment_goes_on_only_when_its_commit_says_what_it_was(tree, tmp_path, monkeypatch, engine, on):
    """Its result.json tells no code. Of a clean commit it is that commit's; with uncommitted changes, or with no commit known, nobody can say. A whole one is told as ever."""
    monkeypatch.setattr(X, "commit", lambda: engine)
    d, go = tmp_path / "x", lambda n: X.experiment({"A": settings()}, list(range(1, n + 1)), tmp_path / "x", look=quiet)             # noqa: E731
    go(2)
    q = json.loads((d / "result.json").read_text(encoding="utf-8"))
    q.pop("code", None)
    (d / "result.json").write_text(json.dumps(q), encoding="utf-8")
    was = files(d)
    r, v = go(2)
    assert len(v) == 2 and files(d) == was and r.get("code") is None                                    # (and nothing is said of its code that nobody knows)
    if on:
        assert len(go(3)[1]) == 3
    else:
        with pytest.raises(X.Wrong, match="cannot be known.*another --name"):
            go(3)
        assert files(d) == was


def test_a_worker_that_loaded_other_code_ends_the_experiment_and_its_run_is_not_kept(tmp_path, monkeypatch):
    """A file was changed while it ran, and this worker began after that."""
    monkeypatch.setattr(X, "code", lambda: "the code it began with", raising=False)
    with pytest.raises(X.Wrong, match="changed after this experiment began.*another --name"):
        X.experiment({"A": settings()}, [1, 2], tmp_path / "x", workers=1, look=quiet)
    assert (tmp_path / "x" / "result.json").exists() and not (tmp_path / "x" / "runs.jsonl").exists()


def test_no_more_than_four_workers_ever(monkeypatch):
    seen, busy, lock = [], [0], threading.Lock()

    class Fake:
        def __init__(self, *a, creationflags, **k):
            assert creationflags & 0x40                                         # (idle priority)
            self.stdin, self.stdout = self, self

        def write(self, s):
            with lock:
                busy[0] += 1
                seen.append(busy[0])

        def __iter__(self):
            threading.Event().wait(0.03)
            with lock:
                busy[0] -= 1
            yield 'ROW {"seed": 1}\n'
        flush = close = wait = lambda s: None
    monkeypatch.setattr(X.subprocess, "Popen", Fake)
    got = []
    X.play([("A", settings(seed=i), None) for i in range(20)], lambda n, r: got.append(r), workers=9, look=quiet)
    assert len(got) == 20 and max(seen) == 4


def test_a_fault_of_the_player_is_a_row(monkeypatch):
    monkeypatch.setattr(X.Run, "run", lambda s: {}[-6])
    assert X.one(settings()) == {"seed": 1, "error": "KeyError(-6)"}


def test_what_cannot_be_played_is_said_before_anything_starts(tmp_path):
    for s, says in ((settings(player=Player("user")), "plays by himself"), (settings(player=Player("brain", {"mark": [1]})), "no such option"),
                    (Settings(HG2, Character("recorded/JenkinsJob2-2026-12-11"), player=Player("brain")), "stars")):
        with pytest.raises(ValueError, match=says):
            X.experiment({"A": s}, [1], tmp_path / "x", look=quiet)
    assert not (tmp_path / "x").exists()


# ---- the commands -----------------------------------------------------------------------------------------------------------
@pytest.fixture
def bank(tmp_path, monkeypatch):
    monkeypatch.setenv("MAPLE_CORPUS", str(tmp_path / "bank"))
    monkeypatch.setattr(X.experiment, "__defaults__", tuple(quiet if d is X.live_hunt else d for d in X.experiment.__defaults__))
    return tmp_path / "bank" / "work" / "sim"


def test_run_repeats_a_saved_run_to_the_last_event_and_says_when_it_does_not(bank, tmp_path, capsys):
    from neuro.sim.app import main
    s = settings(seed=5)
    s.save(tmp_path / "five.json")
    assert main(["run", str(tmp_path / "five.json"), "--name", "first", "--keep"]) == 0
    d = bank / "first" / "runs" / "five_5"
    assert {p.name for p in d.iterdir()} >= {"settings.json", "simulated.json", "events.jsonl", "looks.jsonl", "ticks.jsonl", "keys.jsonl", "log.txt"}
    capsys.readouterr()
    assert main(["run", str(d / "settings.json"), "--name", "second"]) == 0
    assert "THE SAME RUN" in capsys.readouterr().out
    q = json.loads((d / "settings.json").read_text(encoding="utf-8"))
    (d / "settings.json").write_text(json.dumps({**q, "seed": 6}), encoding="utf-8")
    assert main(["run", str(d / "settings.json"), "--name", "third"]) == 1 and "NOT THE SAME RUN" in capsys.readouterr().out


def test_compare_writes_its_settings_the_engine_and_what_is_not_the_real_games(bank, tmp_path, capsys):
    from neuro.sim.run import commit
    settings().save(tmp_path / "a.json"), settings(mobs=Mobs(Factors(hp=2.0))).save(tmp_path / "b.json")
    assert X.main(["compare", str(tmp_path / "a.json"), str(tmp_path / "b.json"), "--seeds", "7-8", "--seconds", "20", "--name", "x"]) == 0
    text, d = capsys.readouterr().out, bank / "x"
    q = json.loads((d / "result.json").read_text(encoding="utf-8"))
    assert q["engine"] == commit() and q["settings"]["B"]["mobs"]["every"]["hp"] == 2.0 and q["settings"]["A"]["seconds"] == 20 and q["changed"] == {"A": [], "B": ["mobs.hp x 2"]} and q["simulated"]
    for part in ("B: NOT THE REAL GAME'S: mobs.hp x 2", "B has: mobs.every.hp: 1.0 -> 2.0", "SIMULATION", "EXP an hour", "DIFFERENT with all"):
        assert part in text, part
    assert "A: NOT THE REAL" not in text
    table = list(csv.reader(open(d / "table.csv", encoding="utf-8")))
    head = next(r for r in table if r[0] == "group")
    row = dict(zip(head, next(r for r in table if r[1:2] == ["kills an hour"])))
    per = {n: [r["figures"]["kills an hour"] for r in map(json.loads, open(d / "runs.jsonl", encoding="utf-8")) if r["setting"] == n] for n in "AB"}
    assert float(row["A mean"]) == pytest.approx(sum(per["A"]) / 2) and float(row["difference"]) == pytest.approx((sum(per["B"]) - sum(per["A"])) / 2)
    from PIL import Image
    with Image.open(d / "table.png") as im:
        assert im.width > 800 and im.height > 700 and any(p == (176, 58, 20) for _, p in im.getcolors(1 << 20))        # (the warning's colour)


def test_what_cannot_be_read_is_said_in_a_line(bank, tmp_path, capsys):
    (tmp_path / "a.json").write_text('{"map": 10001011, "character": {"profile": "Neuralz"}, "fil": 3}', encoding="utf-8")
    assert X.main(["run", str(tmp_path / "a.json")]) == 1 and "settings.fil: no such setting" in capsys.readouterr().err
    settings(5.0).save(tmp_path / "b.json"), settings(6.0).save(tmp_path / "c.json")
    assert X.main(["compare", str(tmp_path / "b.json"), str(tmp_path / "c.json")]) == 1 and "say --seconds" in capsys.readouterr().err
    assert X.seeds_of("3") == [1, 2, 3] and X.seeds_of("41-43") == [41, 42, 43]


def test_a_worker_loads_nothing_that_can_press_a_key_and_nothing_of_a_picture():
    got = loaded("""
from neuro.sim import experiment as X
from neuro.sim.settings import Character, Player, Settings
assert X.one(Settings(10001011, Character("Neuralz"), seconds=3.0, player=Player("brain")))["error"] is None
""")
    assert not [m for m in got if any(m == k or m.startswith(k + ".") for k in SENDERS)]
    assert not {"cv2", "torch", "PySide6", "PIL"} & got and not [m for m in got if m.startswith(("neuro.sim.draw", "neuro.sim.app"))]


def test_what_two_settings_differ_in_is_said_once():
    b = settings()
    b.character.changes = {"level": 20}
    assert X.apart(settings(), b) == ["character.changes.level: null -> 20"] and X.apart(b, b) == []
