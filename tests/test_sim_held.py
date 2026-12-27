"""A recording's keys played again (neuro/sim/players/tape.py; PLAN-simulator step 5's gate (a), 5b, the exam). Held: our body and the mobs are where a recording had them. Free: they go on by the
engine's rules. Lent: a mob we have not hit walks as a real one did at another moment. The tapes here are made up; that the nine real ones give step 5b's rows again: tools/sim/s5_throw.py."""
import random
from types import SimpleNamespace

import numpy as np
import pytest

from neuro.nav.body import STAND, Body
from neuro.sim import world as W
from neuro.sim.players.tape import Held, Tape, window
from neuro.sim.sheet import Sheet

HG2, SECONDS, FPS = 10001011, 40.0, 60
SHEET = Sheet("Neuralz")


def tape(live=lambda t: t >= 0, died=None, walk=None, keys=(), casts=(), real=(), other=(), dx=0.0, **kw) -> Tape:
    """We stand still for SECONDS, a mob `dx` px from us. `live`: at which frames the tracker saw it alive; `walk`: its px from there by time; `other`: more tracks, (id, its x by time)."""
    m = W.map_of(HG2)
    f = m.terrain.floors[m.start]
    x, n = (f.left + f.right) / 2, int(SECONDS * FPS)
    kind = next(k for k, v in m.files.items() if v["frames"].get("move") and not v["frames"].get("jump"))
    T, i = np.arange(n) / FPS, np.arange(n)

    def track(j, at, alive, fell=None):
        q = alive(T)
        return SimpleNamespace(id=j, kind=kind, f=i, x=at, y=np.array([f.y(v) for v in at]), n=np.full(n, m.start), live=q, lf=i[q], t0=float(T[i[q][0]]), t1=float(T[i[q][-1]]), died=fell)
    tracks = {7: track(7, x + dx + (np.zeros(n) if walk is None else walk(T)), live, died), **{j: track(j, at(T), lambda t: t >= 0) for j, at in other}}
    b = Body(m.terrain, None, None, 0.05)
    b.t, b.kt, b.held = 2.0, 1.95, {}
    b.put(STAND, x, f.y(x), node=m.start)
    body = {a: getattr(b, a) for a in Body.__slots__ if a not in ("map", "log", "c", "motion", "lag")}
    return Tape(**{**dict(name="made up", map_id=HG2, T=T, w=21, cam=np.zeros((n, 2)), lag=0.05, place=np.full(n, STAND), node=np.full(n, m.start), x=np.full(n, x), y=np.full(n, f.y(x)), keys=list(keys), holds=[],
                          motions=[(0.0, _motion())], swings=[(0.0, 0.6)], buffs=[], plain=[], left_out=[], casts=list(casts), real=list(real), steps=[], hits=[], tracks=tracks, foreign={}, last={},
                          faded=set(), dies=[], bodies={2.0: body}), **kw})


def _motion():
    from neuro.nav.body import Motion
    n = SHEET.now({})
    return Motion(n.walk, n.climb, n.jump, n.gravity)


def held(q: Tape) -> Held:
    w = Held(q, SHEET)
    w.begin(0.0, 1, w.body, (), 1, -W.INF, [], [], "right")
    assert w.put(q.tracks[7], 0, 0.0, [], None) is not None
    return w


def touches(w, until=5.9) -> list:
    w.run(until)
    return [e.t for e in w.events if e.what == "touch"]


# ---- held -------------------------------------------------------------------------------------------------------------------
def test_a_mob_the_tracker_sees_alive_touches_every_1_5_s():
    assert touches(held(tape())) == pytest.approx([0.0, 1.5, 3.0, 4.5], abs=0.03)


def test_one_that_has_died_on_the_tape_touches_nobody_and_the_stars_still_find_it():
    w = held(tape(lambda t: t < 2.0, died=2.0))
    assert touches(w, 5.0) == pytest.approx([0.0, 1.5], abs=0.03)
    assert w.mobs[7].phase != W.DYING and w.mobs[7].hp > 0


def test_one_that_is_not_seen_for_a_while_touches_again_when_it_is():
    assert touches(held(tape(lambda t: (t < 1.0) | (t >= 4.0)))) == pytest.approx([0.0, 4.0, 5.5], abs=0.03)


def shots(*at):
    return [k for t in at for k in ((t, "attack", True), (t + 0.1, "attack", False))]


def test_a_window_counts_the_kills_whose_key_went_down_in_it():
    """The mob stands 100 px beside us; a throw every second kills it by the damage; the real side is told as it was."""
    q = tape(dx=100.0, keys=[(0.5, "right", True), (0.6, "right", False), *shots(*np.arange(3.0, 13.0))], real=[(5.0, 7, 4, 8.0), (30.0, 7, 4, 8.0)])
    r = window(q, Held(q, SHEET), 2.0, 1)
    assert r["fell"] is None and len(r["scasts"]) == 10 and [x[1] for x in r["sim"]] == [7] and r["real"] == [[3.0, 7, 4, 8.0]]
    assert r["sim"][0][0] in [s[0] for s in r["scasts"]]                                # (its key's time, not the star's)
    assert r["scasts"][0][1] == 7 and all(s[1] is None for s in r["scasts"] if s[0] > r["sim"][0][0] + 2.0)
    assert window(q, Held(q, SHEET), 2.0, 1) == r


@pytest.mark.parametrize("more, says", [({"plain": [8.0]}, "a plain throw"), ({"left_out": [(16.0, 20.0)]}, "left out"), ({"bodies": {2.0: None}}, "our place")])
def test_a_window_that_is_no_use_says_why(more, says):
    q = tape(**more)
    assert window(q, Held(q, SHEET), 2.0, 1) == says


# ---- free and lent ----------------------------------------------------------------------------------------------------------
def begun(q: Tape, **how) -> Held:
    w = Held(q, SHEET, us=False, mobs=False, **how)
    w.begin(2.0, 1, SimpleNamespace(**q.bodies[2.0]), (), 1, -W.INF, [], [], "right")
    return w


def test_our_free_body_begins_as_the_recording_has_it():
    """Its place, its speed, what it stands on, the keys it holds: not the first floor's middle, where a world begins."""
    q = tape()
    b = SimpleNamespace(**{**q.bodies[2.0], "x": q.bodies[2.0]["x"] + 137.0, "vx": 60.0, "held": {"right": 1.0}})
    w = Held(q, SHEET, us=False, mobs=False)
    w.begin(2.0, 1, b, ("right",), 1, -W.INF, [], [], "right")
    assert (w.body.x, w.body.vx, w.body.node, w.body.held, w.body.t) == (b.x, 60.0, b.node, {"right": 1.0}, 2.0) and w.node == b.node


def test_a_free_mob_goes_on_with_the_walk_it_is_on_and_not_where_the_tape_has_it():
    v = W.World.x
    s = Held(tape(), SHEET).speeds[tape().tracks[7].kind]
    q = tape(walk=lambda t: s * np.minimum(t, 3.0), dx=-200.0)                          # it walks to the right, and on the tape it stands from 3 s on
    ends = []
    for seed in range(20):
        w = begun(q)
        k = int(2.0 * FPS)
        m = w.put(q.tracks[7], k, 2.0, [], random.Random(seed))
        assert (m.phase, m.way, m.v) == (W.WALK, 1, pytest.approx(s)) and m.x == pytest.approx(q.tracks[7].x[k])
        w.run(6.0)
        ends.append(v(w, m, 6.0) - q.tracks[7].x[k])
    assert max(ends) > 1.5 * s and len({round(e) for e in ends}) > 5                    # (each its own way from there, some well past where the tape's stood still)


def test_a_free_mob_we_have_hit_follows_us():
    q = tape(dx=300.0)
    w = begun(q)
    m = w.put(q.tracks[7], 120, 2.0, [0.5], random.Random(1))
    assert m.follows and m.hp < m.hp_max and m.v < 0                                    # (we are to its left)
    w.run(4.0)
    assert w.x(m, 4.0) < q.tracks[7].x[0] - 60
    w = begun(q)
    m = w.put(q.tracks[7], 120, 2.0, [1.9], random.Random(1))                           # hit a moment ago: held yet
    assert m.phase == W.HELD and w.x(m, 2.3) == pytest.approx(q.tracks[7].x[0]) and m.until == pytest.approx(1.9 + W.R.HELD_S)


def test_a_lent_walk_is_a_real_ones_steps_from_where_the_mob_is():
    """The other mob of the tape walks to and fro on another beat; ours stands, and is lent a stand or a walk of its own way before."""
    m0 = W.map_of(HG2)
    f = m0.terrain.floors[m0.start]
    s = Held(tape(), SHEET).speeds[tape().tracks[7].kind]
    mid = (f.left + f.right) / 2
    to_and_fro = lambda t: mid - 300 + s * np.abs((t + 2.0) % 8.0 - 4.0)                # noqa: E731
    q = tape(dx=150.0, other=[(9, to_and_fro)])
    w = begun(q, lend=True)
    m = w.put(q.tracks[7], 120, 2.0, [], random.Random(1))
    at = [w.x(m, t) for t in np.arange(2.0, 12.0, 0.1)]
    steps = np.abs(np.diff(at))
    assert m.id in w.lent and at[0] == pytest.approx(q.tracks[7].x[120]) and max(steps) <= 1.6 * s * 0.1 + 1e-6
    assert all(m.lo <= x <= m.hi for x in at)
    again = begun(q, lend=True)
    m2 = again.put(q.tracks[7], 120, 2.0, [], random.Random(1))
    assert [again.x(m2, t) for t in np.arange(2.0, 12.0, 0.1)] == at
    m2.follows, m2.phase, m2.until, m2.v = True, W.HOP, W.INF, 0.0                      # (once hit it is the engine's, in a hop too)
    assert {round(again.x(m2, t), 6) for t in np.arange(12.0, 20.0, 0.5)} == {round(m2.x, 6)}


def test_a_lent_walk_goes_on_over_a_one_way_joint(monkeypatch):
    """docs/game_rules.md C3, on The Murky Swamp II: from the floor 83 on to 47, and never back."""
    import sys
    monkeypatch.setattr(sys.modules[__name__], "HG2", 10003111)
    m0 = W.map_of(10003111)
    monkeypatch.setattr(m0, "start", 83)
    s = Held(tape(), SHEET).speeds[tape().tracks[7].kind]
    q = tape(dx=300.0, other=[(9, lambda t: -250 + s * np.abs((t + 2.0) % 6.0 - 3.0))])
    over = 0
    for seed in range(1, 7):
        w = begun(q, lend=True)
        m = w.put(q.tracks[7], 120, 2.0, [], random.Random(seed))
        m.walks.seed(seed)
        at, node = [], []
        for t in np.arange(2.0, 32.0, 0.1):
            at.append(w.x(m, t))
            node.append(m.node)
        assert max(np.abs(np.diff(at))) <= 1.6 * s * 0.1 + 1e-6 and all(m0.terrain.floors[n].left <= x <= m0.terrain.floors[n].right for n, x in zip(node, at))
        k = node.index(47) if 47 in node else len(node)
        over += k < len(node)
        assert set(node[:k]) == {83} and set(node[k:]) <= {47} and max(at[:k]) <= 318.0
    assert over >= 2


def test_the_donors_are_no_mob_of_a_moment_before():
    q = tape(dx=100.0, casts=[{"t": 20.0, "sw": 0.6, "tg": 7, "how": "react", "tkind": None, "tdx": 100.0, "tdy": 0.0, "kind": "x"}])
    got = q.donors(Held(q, SHEET).speeds)
    t = [float(q.T[v.f[k]]) for v, k in got[0] + got[1]]
    assert len(t) > 40 and not [x for x in t if 19.0 < x < 24.0]
