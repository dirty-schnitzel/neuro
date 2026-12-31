"""tools/brain/sim_exam.py, sim_forecast.py, sim_clocks.py, mob_census.py (PLAN-movement MV-2): a simulated run read as a real hunt's folder, the looks
that are not the bot's play left out, the exam's rule."""
import functools
import json
import sys
from argparse import Namespace
from pathlib import Path

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "brain"))
import sim_exam as EX  # noqa: E402
import sim_bot as bot  # noqa: E402


@functools.lru_cache(None)
def a_run(seconds=70.0):
    f = bot.hunt("Neuralz", 10001011, seed=1)
    f.film = []
    return f.run(seconds)


@pytest.fixture
def folder(tmp_path):
    return EX.write(a_run(), tmp_path / "hunt")


def test_a_simulated_run_is_read_as_a_hunt(folder):
    r, w = EX.hunt(folder), a_run()
    assert r["minutes"] == pytest.approx(70 / 60, abs=0.02) and r["s left out"] == 0.0
    assert r["kills a minute"] * r["minutes"] == pytest.approx(w.kills, abs=2)          # (two deaths in one look are one step; the last is still to come)
    assert r["casts a kill"] * w.kills == pytest.approx(len(w.casts), rel=0.12)
    assert set(EX.KEYS) <= set(r) and r["stuck"] == 0 and r["cases"] >= 1


def test_the_looks_of_a_rest_and_of_the_user_are_no_play(folder):
    rows = [json.loads(x) for x in open(folder / "ticks.jsonl", encoding="utf-8")]
    n = len(rows)
    for r in rows[600:900]:                                             # ten seconds of rest: the goal `rest` has the look
        r["timings"]["u"]["fg"] = "rest"
    for r in rows[1200:1350]:                                           # five of the user's
        r["mode"] = "CONTROL"
    (folder / "ticks.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    d, left = EX.played(folder)
    got = [json.loads(x)["obs"] for x in open(d / "ticks.jsonl", encoding="utf-8")]
    t = np.array([o["t"] for o in got])
    assert len(got) == n - 450 and left == pytest.approx(15.0, abs=0.1) and np.diff(t).max() < 0.05
    assert t[-1] - t[0] == pytest.approx((n - 451) / 30, abs=0.1)
    e = [o["exp_points"] for o in got]                                  # the EXP across a hole is not the bot's play
    was = [r["obs"]["exp_points"] for r in rows]
    assert e[-1] == was[-1] - (was[900] - was[599]) - (was[1350] - was[1199])
    ks = [json.loads(x) for x in open(d / "keys.jsonl", encoding="utf-8")]
    assert all(k["t"] <= t[-1] + 1.0 for k in ks) and len(ks) < sum(1 for _ in open(folder / "keys.jsonl", encoding="utf-8"))
    assert EX.hunt(folder)["minutes"] == pytest.approx((n - 450) / 1800, abs=0.02)


def rows(lo, hi, n=20):
    return [{**{k: float(v) for k in EX.KEYS}, "minutes": 15.0} for v in np.linspace(lo, hi, n)]


def test_the_exams_rule():
    on = {k: 0.6 for k in EX.KEYS} | {"minutes": 15.0}
    off = {**on, EX.A: 0.4}
    fc = rows(0.55, 0.65)
    assert EX.verdict(on, off, fc) == (True, 10, 10) and EX.verdict(on, off, fc, alone=False) == (True, 7, 7)
    for k in EX.KEYS[:3]:
        on[k] = 0.9
    assert EX.verdict(on, off, fc)[1] == 7 and "simulator PASSES (needs 7" in EX.report(on, off, fc, fc)
    on[EX.KEYS[3]] = 0.1
    assert EX.verdict(on, off, fc)[1] == 6 and "simulator FAILS (needs 7" in EX.report(on, off, fc, fc)
    on = {k: 0.6 for k in EX.KEYS} | {"minutes": 15.0}
    assert not EX.verdict(on, {**on, EX.A: 0.51}, fc)[0]                # the walk does not show without it: FAILS whatever else is inside
    assert "simulator FAILS" in EX.report(on, {**on, EX.A: 0.51}, fc, fc)
    assert "NO VERDICT" in EX.report({**on, "minutes": 10.0}, off, fc, fc)


def test_a_visit_is_a_stand_of_a_seventh_of_a_second_joined_over_the_air():
    P = EX.places(10001011)
    long = [g.nodes[0] for g in P.grounds if g.length >= EX.LONG]
    assert len(long) == 5
    a, b = long[:2]
    t = np.arange(0, 10, 0.05)
    node = np.where(t < 4, a, b)
    place = np.array(["s"] * len(t))
    place[(t >= 1) & (t < 1.6)] = "a"                                   # a hop
    place[(t >= 4) & (t < 4.5)] = "a"
    node[(t >= 7) & (t < 7.1)] = a                                      # touched for 0.1 s: no visit
    v = EX.visits(t, place, node, P)
    assert [x[0] for x in v] == [P.ground_of(a), P.ground_of(b)] and v[0][1:] == pytest.approx([0.0, 3.95], abs=0.01)


def test_a_stand_of_0_15_s_is_a_visit_wherever_it_falls_on_the_grid():
    """(Until 2026-12-28 the last digit of the difference decided: about half of them were none.)"""
    P, t = EX.places(10001011), 7.3 + np.arange(0, 60, 0.05)
    a, b = 16, 58
    for at in range(20, 1100):
        node = np.full(len(t), a)
        node[at:at + 4] = b                                             # four looks 0.05 s apart: from the first to the last 0.15 s
        assert len(EX.visits(t, np.full(len(t), "s"), node, P)) == 3, at
        node[at + 3] = a
        assert len(EX.visits(t, np.full(len(t), "s"), node, P)) == 1, at


def a_last_kill(seen=(), walk=None):
    """A stand of 20 s with one kill at look 100: a mob in reach at the looks `seen` after it, the right key down from look `walk` after it on."""
    import mv_h_lib as MH
    t, i, no = 7.3 + np.arange(0, 20, 0.05), 100, np.zeros(400, bool)
    right = no if walk is None else np.arange(400) >= i + walk
    mobs = [np.array([[50.0, 0.0, 0.0]]) if k - i in seen else np.zeros((0, 3)) for k in range(400)]
    s = MH._finish("go", 0, "claw", 400, t, np.zeros(400), np.zeros(400), np.full(400, "s"), np.ones(400, int), [no, right, no, no], [t[i] - 0.5],
                   [(t[i] + 0.01, 5)], None, mobs, t, False, "user")
    s.keydown = None
    return MH.derive(s)


def test_the_last_mob_is_dead_when_none_is_in_reach_from_0_3_s_on():
    """mv_h_features' `go`: the window begins at 0.3 s, six steps of the grid. (int(0.3 / 0.05) is 5: a mob still listed at 0.25 s hid the case.)"""
    import mv_h_features as F
    for seen, n in ((range(5), 1), (range(6), 1), (range(7), 0), ((15,), 0), ((16,), 1)):
        assert len(F.events(a_last_kill(seen))["go"]) == n, seen


def test_a_walk_0_3_s_after_the_last_kill_is_in_0_3_s(monkeypatch):
    """(6 * 0.05 is 0.30000000000000004.)"""
    import mv_h_features as F
    monkeypatch.setattr(F, "capture", lambda s, E: None)                # needs the map
    for walk, share in ((0, 0.0), (1, 1.0), (6, 1.0), (7, 0.0)):
        monkeypatch.setattr(F.H, "load", lambda name, w=walk: a_last_kill(walk=w))
        assert F.one("x")[3]["go_in_0.3s"] == share, walk


def test_the_gates_runs_and_the_hunts_fill():
    import sim_forecast as FC
    cells = FC.cells(Namespace(mode="gate", rep=0))
    assert not set(cells) & set(FC.cells(Namespace(mode="gate", rep=1)))
    assert len(cells) == len(set(cells)) == 106 and sum((w, m) == FC.LIVE_CELL for _, _, w, m in cells) == 40
    assert {w for _, _, w, m in cells if m == "Ant Tunnel IV"} == {"the reference", "the final state"}
    assert sorted(s for s, mode, w, m in cells if (mode, w, m) == ("roam", "JenkinsJob2", "Line 1")) == [1, 2, 3, 4, 5, 6]
    f = bot.hunt("Neuralz", 10001011, fill=12, tune={"utility.walk_on": False})
    assert len(f.mobs) == 12 and f.cfg.utility.walk_on is False and f.brain.combat.cfg.walk_on is False


def test_the_two_clocks_of_one_run_agree(folder):
    import sim_clocks as CL
    from collections import defaultdict
    out = defaultdict(list)
    CL.clocks(folder, out)
    assert len(out[CL.NAMES[2]]) >= 20 and np.median(out[CL.NAMES[2]]) == pytest.approx(0.042, abs=0.02)
    assert np.median(out[CL.NAMES[5]]) == pytest.approx(0.60, abs=0.05)
