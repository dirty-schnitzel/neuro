"""The programs MV-3's gate rests on (PLAN-movement, the amendment, section 8): tools/nav/sim_links.py (every link once), tools/brain/sim_movers.py (new against
old), tools/nav/takeoff_spread.py - each on made-up numbers whose answer is known, and the test world's own variations."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools" / "nav"), str(ROOT / "tools" / "brain")]
import sim_links as SL  # noqa: E402
import sim_movers as SM  # noqa: E402
import takeoff_spread as TS  # noqa: E402
from mover_world import Vary, World  # noqa: E402
from neuro.nav.body import AIR, STAND  # noqa: E402
from test_utility_mover import G  # noqa: E402


# ---- the body varied -----------------------------------------------------------------------------------------------------------
def test_the_varied_body_is_not_the_movers_own_model():
    v = [Vary(s) for s in range(60)]
    assert min(q.reach for q in v) < 20 < 28 < max(q.reach for q in v) and min(q.shown for q in v) < 0.09 < 0.13 < max(q.shown for q in v)
    w = World(G, seed=2, L=0.067, vary=Vary(2))
    assert w.b.c.rope_ahead_px == w.vary.reach != w.ways.map.cfg.rope_ahead_px and w.late == pytest.approx(w.vary.shown - w.lag)
    keep = set()
    w.put(1, 300).rest(0.2).go(4, 930)
    while w.m.status == "run" and w.now < 20:
        w.look()
        keep.add(round(w.b.c.land_keep, 4))
    assert w.m.status == "done" and len(keep) >= 2 and all(0.08 <= k <= 0.46 for k in keep)
    pressed = [(t, d) for t, r, d, _ in w.sent if r == "jump"]
    taken = w.keys.by["jump"]
    off = [b[0] - a[0] for a, b in zip(pressed, taken)]
    assert max(map(abs, off)) <= 0.0151 and max(map(abs, off)) > 0.001


def test_a_recorded_flights_error_moves_the_landing_by_as_much():
    ends = []
    for errors in ([], [(12.0, 0.0)]):
        v = Vary(3, errors)
        v.key = lambda role: 0.0
        w = World(G, seed=3, humanize=False, vary=v)
        w.put(1, 100)
        w.motor.hold({"right"})
        w.advance(0.5)
        w.motor.tap("shift", 0.1)
        while w.b.mode == STAND:
            w.advance(w.now + 0.005)
        x0 = w.b.x
        while w.b.mode == AIR:
            w.advance(w.now + 0.005)
        ends.append(w.b.x - x0)
    assert ends[1] - ends[0] == pytest.approx(12.0, abs=1.0)


# ---- every link once -----------------------------------------------------------------------------------------------------------------
def test_the_links_are_told_by_kind(capsys):
    row = lambda kind, ok, **k: {"kind": kind, "ok": ok, "stuck": False, "redraws": 0, **k}           # noqa: E731
    got = SL.say([row("jump", True)] * 3 + [row("jump", False), row("grab", True), row("grab", False, stuck=True)])
    assert got == {"jump": 0.75, "grab": 0.5}
    text = capsys.readouterr().out
    assert "stuck 1" in text and "ropes: 50.0 % of 2" in text and "jumps, drops, falls: 75.0 % of 4" in text


# ---- new against old ---------------------------------------------------------------------------------------------------------------------
def test_fewer_beyond_chance_is_fishers_one_sided_p():
    assert SM.fisher(0, 10, 0, 10) == pytest.approx(1.0)
    assert SM.fisher(1, 10, 9, 10) == pytest.approx(0.000547, rel=0.01)                     # (scipy's fisher_exact, alternative "less")
    assert SM.fisher(9, 10, 1, 10) > 0.99


def test_the_table_reads_the_two_sides(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(SM, "OUT", tmp_path)
    ten = {"kills a minute": 20.0}
    base = {"seconds": 900.0, "stuck": 0, "stop": None, "died": None, "down": [], "ms": [0.5, 1.0, 2.0], "ten": ten}
    new = [{**base, "tries": 50, "missed": 1, "drops": 20, "stood": 5, "links": {"a": 1}, "sides": [0, 0, 0, 1]}] * 4
    old = [{**base, "tries": 50, "missed": 7, "drops": 20, "stood": 19, "links": {"a": 5, "b": 2}, "sides": [1, 0, 1, 1]}] * 4
    for n, v in (("n", new), ("o", old)):
        (tmp_path / f"{n}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in v), encoding="utf-8")
    SM.table(["n", "o"])
    t = capsys.readouterr().out
    assert "4 of 200 = 2.0 %" in t and "28 of 200 = 14.0 %" in t and "20 of 80 = 25.0 %" in t and "0.00 |" in t and "2.00" in t
    assert float(t.split("ropes missed by chance: p ")[1].split(";")[0]) < 0.001


# ---- the spread -----------------------------------------------------------------------------------------------------------------------------
def test_the_spread_is_the_median_over_the_links_with_enough_on_both_sides(tmp_path, monkeypatch):
    monkeypatch.setattr(TS, "OUT", tmp_path)
    r = np.random.default_rng(1)
    users = {"K4": [["grab", 194, -13, 1, float(x), 30.0, 0.6, 162.5, 1.0] for x in r.normal(500, 16, 40)]
             + [["grab", 194, -13, -1, float(x), 30.0, 0.6, 162.5, 1.0] for x in r.normal(700, 10, 40)] + [["grab", 231, -4, 1, 1.0, 30.0, 0.6, 162.5, 1.0]] * 3}
    (tmp_path / "user_takeoffs.json").write_text(json.dumps(users), encoding="utf-8")
    moves = [{"kind": "grab", "src": 194, "dst": -13, "side": 1, "x": float(x)} for x in r.normal(500, 16, 60)] \
        + [{"kind": "grab", "src": 194, "dst": -13, "side": -1, "x": float(x)} for x in r.normal(700, 5, 60)] \
        + [{"kind": "grab", "src": 231, "dst": -4, "side": 1, "x": float(x)} for x in r.normal(100, 1, 60)]
    f = tmp_path / "runs.jsonl"
    f.write_text(json.dumps({"map": "Ant Tunnel IV", "moves": moves}) + "\n", encoding="utf-8")
    got = TS.grade([f])
    assert got["jump"] is None and 0.6 < got["grab"] < 0.9                  # (the median of about 1.0 and 0.5; the link with three tries is none)


def test_the_exam_counts_a_climb_that_turns_up_and_down():
    import sim_exam as EX
    k = lambda t, key, down=True: {"t": t, "key": key, "down": down}         # noqa: E731
    assert EX.climb_turns([k(0, "up"), k(3, "up"), k(9, "down"), k(9.7, "up")]) == (0, 0)        # (0.7 s apart: another climb)
    assert EX.climb_turns([k(0, "up"), k(.2, "down"), k(.3, "down", False), k(.5, "up"), k(.9, "right"), k(5, "down"), k(5.1, "up")]) == (2, 3)
