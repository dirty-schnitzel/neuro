"""tools/nav/replay_body.py (PLAN-movement MV-2): its gradings on a made-up recording - a body of the same rules filmed on test_body's map - come out
right, and a game that breaks a rule of the model is told as wrong."""
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "nav"))
import replay_body as RB  # noqa: E402
from neuro.config import Body as Rules  # noqa: E402
from neuro.nav.body import AIR, STAND, Body, KeyLog, Terrain  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402
from test_body import LAG, M, ROPE_MAP, the_map  # noqa: E402


def recording(game=Rules(), hole=(), throw=None):
    """100 s filmed at 60 a second: every 5 s a jump up to the step, a jump on it, a drop to the floor under it, and a try at the rope, that the
    body of the rules `game` makes; graded with the model's own rules."""
    t = Terrain(Graph(the_map(*ROPE_MAP["more"], ropes=ROPE_MAP["ropes"]), edges=False), game)
    log = KeyLog()
    b = Body(t, log, M, LAG, game)
    b.put(STAND, 300.0, 300.0, node=1)
    rows = []
    for n in range(20):
        t0 = 5.0 * n
        for k, a, z in (("jump", 0.5, 0.56), ("jump", 1.5, 1.56), ("down", 2.4, 2.7), ("jump", 2.5, 2.56)):
            log.key(t0 + a, k, True)
            log.key(t0 + z, k, False)
        b.put(STAND, 300.0, 300.0, node=1)
        b.sync()
        while b.t < t0 + 3.6 - 1e-9:
            b.run(b.t + 1 / 60)
            rows.append((b.t, b.x, b.y, b.mode, b.node))
            if throw is not None and abs(b.t - t0 - throw) < 1 / 120:
                b.throw(1)
        log.key(t0 + 3.7, "jump", True)                             # 3 s on: at the rope from 460, up held
        log.key(t0 + 3.76, "jump", False)
        log.key(t0 + 3.65, "right", True)
        log.key(t0 + 3.9, "right", False)
        log.key(t0 + 3.8, "up", True)
        log.key(t0 + 4.3, "up", False)
        b.put(STAND, 460.0, 300.0, node=1)
        while b.t < t0 + 5.0 - 1e-9:
            b.run(b.t + 1 / 60)
            rows.append((b.t, b.x, b.y, b.mode, b.node))
    a = np.array(rows, float)
    r = RB.Rec.__new__(RB.Rec)
    cfg = Rules()
    place = a[:, 3].astype(int)
    for p, q in hole:
        place[(a[:, 0] > p) & (a[:, 0] < q)] = -1
    held = [k for k in log.by["down"]]
    pr = {"shift": [(k, k + 0.06) for k, d in log.by["jump"] if d], "up": [], "down": []}

    def is_held(at, key):
        v = [d for k, d in held if k <= at] if key == "down" else []
        return bool(v and v[-1])
    r.name, r.cfg, r.T, r.x, r.y, r.place, r.node = "made up", cfg, a[:, 0], a[:, 1], a[:, 2], place, a[:, 4].astype(int)
    r.true, r.off, r.lag, r.n, r.log, r.gravity = place, 0.0, LAG, len(a), log, M.gravity
    r.map = Terrain(t.graph, cfg)
    r.ev = {"missed": [], "knock": [], "ignored": []}
    r.jumps = [k for k, d in log.by["jump"] if d]
    c = SimpleNamespace(pr=pr, held=is_held, at=lambda at: int(np.searchsorted(r.T, at, "right")) - 1)
    r.tr = SimpleNamespace(c=c, lag=LAG, T=r.T, n=r.n, speeds=lambda at: (M.walk, M.climb, M.jump))
    from mv_g2_ends import jumps
    r.ends_ = SimpleNamespace(jumps=jumps)
    r.ok = np.ones(r.n, bool)
    r.ok[[i for i in range(1, r.n) if abs(r.x[i] - r.x[i - 1]) > 30]] = False      # (where the film was cut)
    return r


def test_a_game_with_the_models_rules_is_told_right():
    r = recording()
    e = RB.exam(r, 0, r.n)
    assert e["right"][0] == e["right"][1] >= 55 and set(e["by_kind"]) == {"jump", "drop", "rope try"} and e["same_floor"][1] >= 18
    q = RB.ends(r, 0, r.n)
    assert q["floors"][0] == q["floors"][1] and q["ropes"][0] == q["ropes"][1] >= 18
    assert RB.delay(r, 0, r.n)["jumps"] >= 15


def test_a_game_with_another_rule_is_told_wrong():
    r = recording(replace(Rules(), rope_low_px=-100.0))             # its rope is caught only 100 px higher up: never on these jumps
    e = RB.exam(r, 0, r.n)
    assert "rope try" not in e["by_kind"] and e["same_floor"][0] <= 20 < 38 <= e["same_floor"][1]
    r.ev["missed"] = [{"t": 5.0 * n + 4.1, "why": "made up"} for n in range(20)]        # ... each a try that missed, by the list
    e = RB.exam(r, 0, r.n)
    assert e["by_kind"]["rope try"][0] == 0 and e["by_kind"]["rope try"][1] >= 18 and e["share"] < 0.8


def test_a_throw_shows_as_a_flag_and_a_hole_is_come_through():
    r = recording(throw=1.2)
    r.ev = {"missed": [], "ignored": [], "knock": [{"t": 5.0 * n + 1.2, "hole": 0.0, "hp_t": 5.0 * n + 1.6} for n in range(20)]}
    q = RB.flags(r, 0, r.n)
    assert q["throws"][0] >= 17 and q["throws"][1] >= 18
    r = recording()
    assert RB.holes(r, 0, r.n, most=60)["share"] >= 0.8        # (some begin within a second of a cut in the film)


def test_the_same_ground_by_its_node_or_its_height():
    r = recording()
    k = int(np.flatnonzero(r.place == STAND)[0])
    assert r.same(STAND, int(r.node[k]), 0.0, k) and r.same(STAND, 999, r.y[k] + 4, k) and not r.same(STAND, 999, r.y[k] + 6, k)
    assert not r.same(AIR, int(r.node[k]), r.y[k], k)
