"""A hunt read from the bot's own files, a live one and a simulated one by the same lines (neuro/sim/hunt.py; PLAN-simulator, the exam). It gives the ten measures of tools/brain/sim_exam.py, whose
readings of the live hunts are in PLAN-movement; the live hunts themselves are not in git: tools/sim/s7_gate.py `readers` holds the two beside each other on them."""
import functools
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from neuro.motor import gestures as G
from neuro.sim import hunt as H
from neuro.sim.run import Run
from neuro.sim.settings import Character, Player, Settings

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "brain"))
HG2 = 10001011


@functools.lru_cache(None)
def a_run() -> Run:
    r = Run(Settings(HG2, Character("Neuralz"), fill=13, seed=1, player=Player("brain"))).watch()          # (with the brain of 3aeaed7d: on 6 of the seeds 1 to 8 one to five such stands, below, part the two readers)
    r.film = []
    return r.run(300.0)                         # (in 90 s, some 87 throws, the wasted ones by the log and by the world differ by luck alone by more than the limit below: 4.4 points +- 1.1 over 15 minutes)


def roles(run) -> dict:
    return {k: r for r, k in G.roles_of(run.world.first.prof).items()}


@functools.lru_cache(None)
def read() -> dict:
    return H.figures(H.of_run(a_run()), HG2, a_run().world.first)


def test_the_ten_are_sim_exams(tmp_path):
    import sim_exam as EX
    was, got = EX.hunt(a_run().save(tmp_path / "hunt")), read()
    for k, name in zip(H.TEN, EX.KEYS):
        # (a stand of 0.15 s is one or none by the last digit there: with one of them in these 5 minutes there is one visit of a long floor more, of some 25)
        one = {"floor changes a minute": 0.68, "changes between long floors a minute": 0.21, "kills a visit of a long floor": 0.11}.get(k, 0.0)
        assert got[k] == pytest.approx(was[name], abs=max(one, 0.02 * max(1.0, was[name]))) if was[name] is not None else got[k] is None, k
    assert got["kills a minute"] > 5 and got["pauses a minute"] is not None


def test_a_run_and_its_folder_are_read_alike(tmp_path):
    """The folder of a run has no log of its casts: the rest is the same."""
    d = a_run().save(tmp_path / "hunt")
    got = H.figures(H.live(d, roles(a_run())), HG2, a_run().world.first)
    assert {k: got[k] for k in H.RATES + H.TEN + ("hits a minute", "mobs in view")} == pytest.approx({k: read()[k] for k in H.RATES + H.TEN + ("hits a minute", "mobs in view")}, nan_ok=True, rel=1e-6)


def test_what_the_files_say_is_what_happened():
    r, got = a_run(), read()
    true = r.measures()["figures"]
    assert got["EXP an hour"] == pytest.approx(true["EXP an hour"], rel=0.05) and got["kills an hour"] == pytest.approx(true["kills an hour"], rel=0.05)
    assert got["casts that hit nothing, %"] == pytest.approx(true["casts that hit nothing, %"], abs=6.0) and got["mobs in view"] == pytest.approx(true["mobs in view"], abs=1.0)
    assert got["hits a minute"] == pytest.approx(true["hits a minute"], abs=0.7)


def rows(n=300, **by) -> list:
    """Looks at 30 a second; `by`: a number's name -> f(i)."""
    base = {"me_map": lambda i: [0.0, 0.0], "mp_now": lambda i: 400, "hp_now": lambda i: 500, "exp_points": lambda i: 100, "mobs": lambda i: []}
    return [{"mode": "COMBAT", "timings": {}, "obs": {"t": i / 30, **{k: f(i) for k, f in {**base, **by}.items()}}} for i in range(n)]


def test_a_rest_the_users_play_and_a_hole_are_cut_and_the_time_closed_up():
    q = rows(900, exp_points=lambda i: 100 + 10 * (i // 90))
    for i in range(300, 450):
        q[i]["timings"]["u"] = {"fg": "rest"}
    for i in range(600, 660):
        q[i]["mode"] = "CONTROL"
    h = H._hunt(q, [(1.0, "left", True), (2.0, "left", False), (12.0, "left", True), (16.0, "right", True), (16.5, "right", False)], [])
    assert len(h.t) == 690 and np.diff(h.t).max() == pytest.approx(1 / 30, abs=1e-6)
    assert [k[1:] for k in h.keys] == [("left", True), ("left", False), ("right", True), ("right", False)] and h.keys[2][0] == pytest.approx(16.0 - 5.0, abs=0.05)
    assert H.rates(h)["EXP an hour"] == pytest.approx(10 * sum((i // 90) - ((i - 1) // 90) for i in range(1, 900) if not (300 <= i <= 450 or 600 <= i <= 660)) / (h.t[-1] / 3600))


def test_at_a_level_up_the_number_begins_again_and_only_its_rises_count():
    h = H._hunt(rows(3600, exp_points=lambda i: 5000 + 18 * (i // 600) if i < 1800 else 7 + 18 * ((i - 1800) // 600)), [], [])
    r = H.rates(h)
    assert r["kills an hour"] == pytest.approx(4 / (h.t[-1] / 3600)) and r["EXP an hour"] == pytest.approx(4 * 18 / (h.t[-1] / 3600))
    part = H.rates(h, until=60.0, since=0.0)
    assert part["minutes"] == pytest.approx(1.0, abs=0.01) and part["kills an hour"] == pytest.approx(2 * 60, rel=0.02)


def test_a_hit_is_a_lasting_fall_and_no_buffs_price():
    hp = lambda i: 500 if i < 60 else 470 if i < 120 else 420 if i < 180 else 9 if i == 200 else 480 if i > 240 else 420              # noqa: E731
    h = H._hunt(rows(300, hp_now=hp, mp_now=lambda i: 400 if i < 61 else 370), [], [])
    assert H.hits(h, [(30, 30)]) == [pytest.approx(4.0)] and H.hits(h) == [pytest.approx(2.0), pytest.approx(4.0)]


def test_a_cast_is_a_fall_of_the_skills_mp_at_its_key():
    h = H._hunt(rows(300, mp_now=lambda i: 400 - 10 * (i >= 60) - 10 * (i >= 90) - 7 * (i >= 150)), [(1.8, "attack", True), (4.0, "attack", False), (4.7, "attack", True), (4.8, "attack", False)], [])
    assert H.casts(h) == [pytest.approx(1.8), pytest.approx(3.0 - 0.15), pytest.approx(4.7)]


def test_our_reach_is_the_characters_on_both_sides():
    """A mob 350 px away at our height is in the reach of one who throws 400 px, and in nobody's of 250."""
    near, far = (SimpleNamespace(reach=v, buffs={}) for v in (400.0, 250.0))
    r = a_run()
    h = H.of_run(r)
    h.mobs = [np.array([[me[0] + 350.0, me[1]]]) if me else np.zeros((0, 2)) for me in h.me]
    a, b = (H.figures(h, HG2, q) for q in (near, far))
    assert a["already walking at the last kill"] != b["already walking at the last kill"]
    assert {k: v for k, v in a.items() if "last kill" not in k and "1 s after" not in k} == {k: v for k, v in b.items() if "last kill" not in k and "1 s after" not in k}


def test_the_dry_casts_are_the_brains_own_words():
    r = a_run()
    h = H.of_run(r)
    h.lines = ["12.00s cast at 11.20 s: ground shot left at mob 4 -> hit"] * 6 + ["cast at 1.0 s: hold right at mob 5 -> no reaction"] + ["cast at 1.0 s: hold right at mob 5 -> no mob in the box"] * 3
    got = H.figures(h, HG2, r.world.first)
    assert got["casts that hit nothing, %"] == pytest.approx(40.0) and got["of them no mob in the box, %"] == pytest.approx(30.0)


def test_a_folder_with_no_play_is_refused(tmp_path):
    (tmp_path / "ticks.jsonl").write_text(json.dumps({**rows(1)[0], "mode": "CONTROL"}) + "\n", encoding="utf-8")
    (tmp_path / "keys.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "log.txt").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="no look"):
        H.live(tmp_path, {})
