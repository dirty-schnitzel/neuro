"""The simulator's world (PLAN-simulator step 1): the world alone, no brain; what the prototype lacked (buffs in
a run, the floor taken away, flying mobs); the two switches; and the same seed, the same run (few seeds here; with the bot: tools/sim/s11_gate.py)."""
import copy
import functools
import hashlib
import json
import math
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from neuro.nav.body import AIR, ROPE, STAND
from neuro.sim import rules as R
from neuro.sim import world as W
from neuro.sim.events import row
from neuro.sim.luck import Luck
from neuro.sim.settings import Character, Delays, Drops, Factors, Mobs, Settings, Spawning
from neuro.sim.world import World

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1, ANT4, FLYERS, PERION, SWAMP2, STUB = 10001011, 10003061, 10005063, 10005064, 10004040, 10003111, 10005070


def world(map_id=HG2, profile="Neuralz", buffs=(), **kw) -> World:
    return World(Settings(map_id, Character(profile, buffs=list(buffs)), **kw))


def told(w, what) -> list:
    return [e for e in w.events if e.what == what]


def put(w, node, x, up=0.0, vx=0.0, vy=0.0):
    """Us in the air, `up` px over a floor."""
    w.body.put(AIR, x, w.map.terrain.floors[node].y(x) - up, vx, vy)
    w._copy = None


def simple(w, touch=None):
    """That world's character with nothing drawn: a cast takes 1 HP at its first star, none at its second, and that throws every kind back; every touch costs `touch`."""
    w.sheet = copy.copy(w.sheet)
    for k in w.kinds.values():
        k.pushed = 0
    w.sheet.blows = lambda kind, star, r: ((1, False), (0, False))
    if touch is not None:
        w.sheet.touch = lambda kind, r: touch
    return w


def still(w, dx=100.0, casts=9):
    """One mob left, standing `dx` px from us on our floor, that so many casts kill (`simple`); -> it."""
    simple(w)
    m = next(m for m in w.mobs.values() if not m.kind.flies)
    w.mobs, w.live, w.fill = {m.id: m}, 1, 1
    f = w.map.terrain.floors[w.node]
    m.node, m.floor, m.lo, m.hi = w.node, f, f.left + 20, f.right - 20
    m.x, m.since, m.v, m.phase, m.way, m.until, m.walk_until = w.body.x + dx, w.t, 0.0, W.WALK, 0, 1e9, 1e9
    m.hp = m.hp_max = m.was = casts
    w._near_at = 0.0
    return m


def star(w, m):
    """A cast's blows at mob m now: 1 HP."""
    w._star(w.t, m, m.by + 1, None, (w.t,), ((1, False),), 1)


# ---- our body on the map ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("map_id,node", [(HG2, 16), (LINE1, 244)])
@pytest.mark.parametrize("side", [-1, 1])
def test_a_throw_at_the_maps_side_stays_on_the_map(map_id, node, side):
    """docs/game_rules.md A9: the map's sides, and a floor's walled end passed at its corner."""
    w = world(map_id, start=node)
    f, b = w.map.terrain.floors[node], w.body
    put(w, node, f.left + 40 if side < 0 else f.right - 40, 20.0, side * 264.0, -243.0)
    w.run(2.0)
    assert b.mode == STAND and f.left <= b.x <= f.right


def test_a_throw_from_on_a_wall_or_up_a_steep_slope_comes_down_on_the_floor():
    """Line 1's walled end, thrown from its very line; Ant Tunnel IV's steep right end, thrown up it: under the floor and out."""
    for map_id, node, x, vx, vy in ((LINE1, 244, -305.0, -264.0, -300.0), (ANT4, 148, 2451.6, 264.0, -337.0)):
        w = world(map_id, start=node)
        f = w.map.terrain.floors[node]
        put(w, node, x, 0.0, vx, vy)
        w.run(2.0)
        assert w.body.mode == STAND and f.left <= w.body.x <= f.right


def test_the_25_px_stub_under_a_floors_end_stops_no_flight():
    """PLAN-movement, F on N5: the user flies through them; Line 1's left end is a wall that rises over its floor and stays."""
    w = world(start=63)
    w.body.put(AIR, 43.3, -428.6, -200.0, -528.4)                       # beside 103's right end
    w.run(1.0)
    assert w.body.mode == STAND and w.body.node == 103
    assert any(x == -305 and top <= 240 and bottom >= 323 for x, top, bottom, _ in world(LINE1).map.terrain.walls)


def test_a_key_of_ours_moves_the_body_at_the_games_next_step_of_30_ms():
    """docs/game_rules.md K: 3,185 level jumps on eleven recordings, each its key's delay less its recording's own: evenly from 15 ms early to 15 late."""
    r, late = random.Random(3), []
    w = world(fill=0, delays=Delays(hand=0.045))
    for k in range(300):
        t = round(1.0 + 1.3 * k + r.uniform(0, 0.03), 4)
        w.key(t, "jump", True)
        while w.body_now().mode == STAND:
            w.run(w.t + 0.0005)
        late.append(w.t - t - w.lag)
        assert (w.t + 0.0002) % 0.030 < 0.0008
        w.key(t + 0.08, "jump", False)
        w.run(t + 1.2)
    late.sort()
    assert -0.0155 < late[0] < -0.012 and 0.012 < late[-1] < 0.0165 and abs(sum(late) / 300) < 0.0025 and abs(late[75] + 0.0075) < 0.003
    n = len(told(w, "landing"))
    w.key(w.t + 0.1, "jump", True), w.key(w.t + 0.004, "jump", False)           # (a tap shorter than a step is a jump all the same)
    w.run(w.t + 1.5)
    assert len(told(w, "landing")) == n + 1


def test_a_drop_leaves_the_floor_one_step_later_than_a_jump_and_we_walk_on_for_it():
    """docs/game_rules.md A6: 570 drops on eleven recordings, 27 ms after a jump's own delay (quartiles 18 and 35)."""
    off = {}
    for down in (False, True):
        w = world(fill=0, delays=Delays(hand=0.045))
        stand_on(w, 132)
        w.key(0.1, "right", True)
        w.run(0.5)
        if down:
            w.key(0.51, "down", True)
        w.key(0.55, "jump", True)
        while w.body_now().mode == STAND:
            w.run(w.t + 0.0005)
        off[down] = w.t, w.body_now().x, w.body_now().why
    assert off[True][2] == "drop" and off[False][2] == "jump" and off[True][0] - off[False][0] == pytest.approx(0.030, abs=0.0011)
    assert off[True][1] - off[False][1] == pytest.approx(0.030 * w.now.walk, abs=0.4)
    w = world(fill=0, delays=Delays(hand=0.045))                                # (a jump key let go before the drop began is up all the same)
    stand_on(w, 132)
    w.key(0.10, "down", True), w.key(0.155, "jump", True), w.key(0.160, "jump", False), w.key(0.25, "down", False)
    w.run(2.0)
    assert w.body.held == {} and [e.after for e in told(w, "landing")] == ["drop"]


@pytest.mark.parametrize("held, drift", [("right", 1), ("left", -1), (None, 0)])
def test_in_a_drop_a_walk_key_moves_us_9_px_a_second(held, drift):
    """docs/game_rules.md A4: 41 drops of his with a walk key down all the way, 8.1 to 10.9 px/s its way; 23 with none, 0."""
    w = world(fill=0)
    stand_on(w, 132)
    if held:
        w.key(0.1, held, True)
        w.run(0.4)
    t = w.t
    w.key(t + 0.02, "down", True), w.key(t + 0.05, "jump", True), w.key(t + 0.15, "jump", False), w.key(t + 0.2, "down", False)
    w.run(t + 0.25)
    assert w.body.mode == AIR and w.body.why == "drop"
    a = w.body.x, w.t
    w.run(t + 0.5)
    b = w.body_now()
    assert b.mode == AIR and (b.x - a[0]) / (w.t - a[1]) == pytest.approx(8.9 * drift, abs=0.4)
    w.run(t + 0.5043)                                                           # (what is read between two steps drifts too)
    assert (w.body_now().x - a[0]) / (w.t - a[1]) == pytest.approx(8.9 * drift, abs=0.4) and w.body_now() is not w.body and type(w.body_now()) is type(w.body)


def test_a_fall_along_a_wall_with_the_key_to_it_costs_no_more_than_another(monkeypatch):
    """(The push into the wall and the wall's answer to it, turn about, once cut the time into steps of 0.1 ms: Ant Tunnel IV 11 times slower.)"""
    w = world(ANT4, "Beeperz", fill=0)
    x, top, bottom, stops = max(w.map.terrain.walls, key=lambda q: q[2] - q[1])
    b, n = w.body, [0]
    b.put(AIR, x, top + 5.0)
    b.wall = stops
    air = type(b)._air

    def counted(self, h):
        n[0] += 1
        return air(self, h)
    monkeypatch.setattr(type(b), "_air", counted)
    w.log.key(-1.0, "right" if stops > 0 else "left", True)
    b.run(0.25)
    assert b.x == x and b.mode == AIR and n[0] < 60


def test_a_jump_with_speed_is_not_steered():
    """The flight goes on whatever walk key is down (game_rules.md A4: 109 backward shots)."""
    w = world(fill=0)
    stand_on(w, 86)
    w.key(0.1, "right", True), w.key(0.6, "jump", True), w.key(0.7, "right", False), w.key(0.72, "left", True)
    w.run(0.8)
    v = w.body.vx
    w.run(0.95)
    assert w.body.mode == AIR and w.body.vx == v > 100


def test_the_floors_are_the_trackers():
    """The client stores Ant Tunnel IV's 5 px ledge twice: the graph has one floor there."""
    m = W.map_of(ANT4)
    assert set(m.terrain.floors) == set(m.graph.platforms)


def test_a_fall_out_of_the_map_is_an_error():
    w = world()
    w.body.put(AIR, w.map.terrain.floors[w.start].left - 5000.0, 4990.0, 0.0, 600.0)
    with pytest.raises(W.Fell):
        w.run(1.0)


def test_a_landing_is_told_once_with_what_the_flight_was():
    w = world(fill=0)
    w.key(0.5, "jump", True), w.key(0.6, "jump", False)
    w.run(2.0)
    (e,) = told(w, "landing")
    assert e.node == w.start and e.after == "jump" and e.t == pytest.approx(0.5 + w.lag + 0.563, abs=0.02)
    w.key(3.0, "jump", True)                                            # kept down it jumps again at each landing (A5)
    w.run(5.0)
    assert len(told(w, "landing")) == 1 + 3 and told(w, "landing")[-1].node is None


# ---- spawning ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("map_id, cap", [(HG2, 15), (LINE1, 16), (ANT4, 33)])
def test_the_map_fills_to_its_capacity_or_to_the_fill_given(map_id, cap):
    """docs/game_rules.md E2: the footholds without the walls. The fill is an input of a run."""
    w = world(map_id)
    assert len(w.mobs) == w.live == w.fill == cap == len(told(w, "birth"))
    assert len(world(map_id, fill=12).mobs) == 12 and not world(map_id, fill=0).mobs
    assert world(map_id, spawning=Spawning(capacity=0.5)).fill == round(cap * 0.5)


def test_a_round_on_a_full_map_waits_for_a_death_and_falls_within_a_second_of_it():
    w = world(seed=2)
    w.safe_until = 1e9
    w.run(20.0)
    assert len(told(w, "birth")) == w.fill and w._waiting
    ids = list(w.mobs)
    m = w.mobs[ids[3]]
    m.hp = 1
    star(w, m)
    w.run(21.1)
    first = told(w, "birth")[-1].t
    assert 20.0 <= first <= 21.0 and w.live == w.fill
    m = w.mobs[ids[0]]
    m.hp = 1
    star(w, m)
    w.run(first + 7.07)
    assert len(told(w, "birth")) == w.fill + 1
    w.run(first + 7.10)                                                 # one died since: 7.083 s after the last
    assert told(w, "birth")[-1].t == pytest.approx(first + 7.083, abs=1e-6) and len(told(w, "birth")) == w.fill + 2


def test_the_first_round_comes_at_7_1_s_and_a_map_that_is_not_full_waits_for_nobody():
    w = world(seed=2, fill=500)                                         # more than its points can hold
    w.safe_until = 1e9
    assert w.live < 500
    w.run(7.09)
    assert len(told(w, "birth")) == w.live
    w.run(14.17)
    assert not w._waiting and any(e.t == pytest.approx(7.1) for e in told(w, "birth"))
    w = world(seed=2, spawning=Spawning(round_s=3.0), fill=500)
    w.run(3.05)
    assert told(w, "birth")[-1].t == pytest.approx(3.017)


def test_no_mob_is_born_within_100_px_of_one_of_its_kind():
    for far in (100.0, 0.0):
        w, near = world(ANT4, seed=4, fill=500, spawning=Spawning(block_px=far)), []
        born = w._birth

        def spy(point, t):
            x, y, kind, _ = point
            near.append(min((max(abs(w.x(m, t) - x), abs(w.y(m, t) - y)) for m in w.mobs.values() if m.kind.id == kind), default=1e9))
            born(point, t)
        w._birth = spy
        w.reset(4)
        for i in range(1, 12):
            w.run(7.0 * i)
        assert len(near) > 60 and (min(near) > 100 if far else min(near) < 100)


# ---- a mob on its own -------------------------------------------------------------------------------------------------------
def test_the_walks_and_stands_are_as_long_as_the_recordings():
    """The means of the measured table (data/mob_legs.json), and what follows a walk."""
    w = world(ANT4)
    w.safe_until = 1e9
    seen = {0: [], 1: []}
    leg = w._leg

    def spy(m, t, way):
        leg(m, t, way)
        seen[abs(way)].append(m.walk_until - t)
    w._leg = spy
    for i in range(1, 1200):
        w.run(float(i))
        for m in w.mobs.values():
            w.x(m, w.t)
    for way, name in ((1, "walk"), (0, "stand")):
        still, secs = w.legs[name]
        p = [a - b for a, b in zip([1.0] + [-v for v in still], [-v for v in still] + [0.0])]
        mean = sum(a * b for a, b in zip(p, secs + [secs[-1]]))
        n = len(seen[way])
        assert n > 1000 and sum(seen[way]) / n == pytest.approx(mean, abs=4 * 2.2 / math.sqrt(n)), name
        assert max(seen[way]) == pytest.approx(secs[-1])                # (the longest walk 10.1 s, the longest stand 18.4)


def test_a_mob_stays_on_its_floor_and_walks_at_its_speed():
    w = world(HG2, mobs=Mobs(Factors(speed=1.5), hop=False))
    w.safe_until = 1e9
    was = {}
    for i in range(1, 3000):
        w.run(i / 30)
        for m in w.mobs.values():
            x, y = w.x(m, w.t), w.y(m, w.t)
            assert m.lo <= x <= m.hi and y == pytest.approx(m.floor.y(x))
            if m.id in was:
                assert abs(x - was[m.id]) <= m.kind.v / 30 + 1e-6
            was[m.id] = x
    k = next(iter(w.kinds.values()))
    assert k.v == pytest.approx(1.5 * R.mob_speed(w.map.files[k.id]["info"], False))


@pytest.mark.parametrize("way", [-1, 1])
def test_a_walk_that_ends_at_the_floors_very_end_is_turned_back_there(way):
    """Out for 0.3 s and back for 0.3 s: the walks' lengths are multiples of 0.1 s, so this is common. The floor's end decides (it stands in 15 % and turns in the
    rest), not the walk that is over at that moment (54 % would stand)."""
    w, stood, n = world(seed=2), 0, 600
    m = still(w)
    end, inner = (m.hi, m.lo) if way > 0 else (m.lo, m.hi)
    for _ in range(n):
        t = w.t
        m.x, m.since, m.v, m.phase, m.way = end - way * m.kind.v * 0.3, t, way * m.kind.v, W.WALK, way
        m.until = m.walk_until = t + 0.3
        w._next_leg(m, m.until)
        assert m.x == pytest.approx(end) and m.way in (0, -way)
        stood += m.way == 0
        m.until = 1e9
    assert abs(stood / n - w.legs["stand at an edge"]) < 0.05
    m.x, m.since, m.v, m.phase, m.way = (end + inner) / 2, 0.0, way * m.kind.v, W.WALK, way         # (in the middle of the floor the walk is over)
    m.until = m.walk_until = 0.3
    ways = []
    for _ in range(n):
        q = m.x, m.since, m.v, m.way, m.until, m.walk_until
        w._next_leg(m, 0.3)
        ways.append(m.way)
        m.x, m.since, m.v, m.way, m.until, m.walk_until = q
    assert abs(ways.count(0) / n - w.legs["stand after a walk"]) < 0.06


# ---- the joints of its floors that lead one way (C3) ------------------------------------------------------------------------
def test_the_joints_are_the_map_files():
    """A floor's last foothold names one of another floor beside it, and that one another neighbour."""
    assert W.map_of(SWAMP2).joints == {83: {1: (318.0, 47)}, 100: {-1: (1044.0, 96)}}
    assert W.map_of(PERION).joints[83] == {1: (1102.0, 134)}
    assert not W.map_of(HG2).joints and not W.map_of(LINE1).joints


def at_joint(way=1, back=40.0, map_id=SWAMP2, node=83, **kw):
    """One mob of the floor `node`, walking to its joint from `back` px before it, for a long time; nobody is near."""
    w = simple(world(map_id, "Beeperz", **{"mobs": Mobs(hop=False), **kw}))
    m = next(m for m in w.mobs.values() if not m.kind.flies)
    w.mobs, w.live, w.fill, w.safe_until = {m.id: m}, 1, 1, 1e9
    w._room(m, node)
    m.x, m.since, m.way, m.walk_until = m.floor.right - back if way > 0 else m.floor.left + back, w.t, way, w.t + 1e3
    w._go(m, w.t)
    return w, m


@pytest.mark.parametrize("node, way, to", [(83, 1, 47), (100, -1, 96)])
def test_a_mob_walks_over_a_one_way_joint_and_belongs_to_the_next_floor(node, way, to):
    w, m = at_joint(way, node=node)
    x0, v, end = m.x, m.kind.v, W.map_of(SWAMP2).joints[node][way][0]
    tj = 40.0 / v
    for u in (0.5 * tj, 0.99 * tj, 1.01 * tj, 1.5 * tj, 2.0 * tj):
        w.run(u)
        x = w.x(m, u)
        assert x == pytest.approx(x0 + way * v * u) and m.node == m.floor.id == (node if u < tj else to), u       # (no step, no stop)
        assert w.y(m, u) == pytest.approx(w.map.terrain.floors[m.node].y(x))
    far = m.floor.right - 20 if way > 0 else m.floor.left + 20
    w.run(w.t + abs(far - w.x(m, w.t)) / v + 0.01)
    w.x(m, w.t)
    assert m.way in (0, -way) and abs(m.x - far) < 1.0              # at the far end it turns as at any floor's
    m.way, m.walk_until, m.x, m.since = -way, w.t + 1e3, far, w.t
    w._go(m, w.t)
    w.run(w.t + abs(far - end) / v - 1e-3 + (0.0 if abs(m.floor.left - end) < 20 and way > 0 or abs(m.floor.right - end) < 20 and way < 0 else 0.1))
    seen = []
    for _ in range(200):
        w.run(w.t + 0.05)
        seen.append(w.x(m, w.t))
    assert m.node == to and (min(seen) >= m.floor.left + 20 - 1e-6 if way > 0 else max(seen) <= m.floor.right - 20 + 1e-6)     # never back


def test_what_goes_on_over_a_joint_a_throw_back_a_hop_and_one_that_follows_us():
    w, m = at_joint(back=5.0)                                       # hit from the left, 5 px before it
    w.body.x = m.x - 100
    w._knock(m, 0.0)
    w.run(0.3)
    assert w.x(m, w.t) == pytest.approx(318.0 - 5.0 + R.KNOCK_PX) and m.node == 47 and m.phase == W.HELD
    w, m = at_joint(back=5.0)
    m.phase, m.hop_at = W.HOP, 1e9
    m.until = w._till(m, 0.0, R.HOP_S)
    w.run(0.2)
    assert w.x(m, w.t) == pytest.approx(313.0 + 0.2 * m.kind.v) and m.node == 47 and m.phase == W.HOP and w.y(m, w.t) == pytest.approx(m.floor.y(m.x + 0.2 * m.kind.v) - R.hop_height(0.2))
    w, m = at_joint(back=30.0)                                      # we stand on the next floor
    f = w.map.terrain.floors[47]
    w.body.put(STAND, 440.0, f.y(440.0), node=47)
    w._copy = None
    w._after_us(m, 0.0)
    m.phase, m.v, m.until, m.turn_at = W.COME, 0.0, 1e18, 0.0
    w._set_out(m, 0.0, 1)
    w.run(2.0)
    assert m.node == 47 and m.follows and m.left is None and w.x(m, w.t) > 340


class Endless(AssertionError):
    """A mob that begins leg after leg at one moment."""


def legs_counted(monkeypatch, most=500) -> dict:
    """{(a mob, a moment): the legs it began there}: `Endless` past `most`, instead of a loop for ever."""
    n, leg = Counter(), World._next_leg

    def counted(self, m, t):
        n[m.id, t] += 1
        if n[m.id, t] > most:
            raise Endless(f"mob {m.id} at {t}: x {m.x!r} on {m.lo!r} to {m.hi!r}, phase {m.phase}")
        leg(self, m, t)
    monkeypatch.setattr(World, "_next_leg", counted)
    return n


@pytest.mark.parametrize("node, way", [(151, 1), (162, -1)])
def test_one_that_follows_us_over_a_joint_onto_a_floor_with_no_room_stays_in_its_middle(node, way, monkeypatch):
    """It comes to the middle a rounding error beside it: between the two there is nothing to walk (it went to and fro there for ever, in no time)."""
    n, r = legs_counted(monkeypatch), random.Random(1)
    at, to = W.map_of(STUB).joints[node][way]
    f = W.map_of(STUB).terrain.floors[to]
    assert f.right - f.left <= R.FLOOR_LEAST_PX
    w, m = at_joint(way, map_id=STUB, node=node)
    for _ in range(60):
        t0 = r.uniform(5, 600)
        w._room(m, node)
        m.x, m.phase, m.follows, m.back, m.towards, m.turn_at = at - way * r.uniform(1, 30), W.COME, True, 0.0, True, 1e18
        w._set_out(m, t0, way)
        assert w.x(m, t0 + 5.0) == pytest.approx((f.left + f.right) / 2) and m.node == to and m.until > t0 + 5.0
    assert max(n.values()) <= 4


def test_mobs_gather_on_the_floor_a_joint_leads_to_and_no_place_of_the_map_is_lost():
    """E1, E2: the map is filled as a whole; whose floor a mob is on has no part in it."""
    w = world(SWAMP2, "Beeperz", seed=5)
    was, over, n = {}, Counter(), Counter()
    for i in range(1, 3601):
        w.safe_until = 1e9
        w.run(i / 3)
        for m in w.state().mobs:
            if m.node != was.get(m.id, m.node):
                over[was[m.id], m.node] += 1
            was[m.id] = m.node
            n[m.node] += 1
        if i % 9 == 0:                                              # (somebody hunts there)
            q = [m for m in w.mobs.values() if m.phase != W.DYING]
            w._kill(q[i % len(q)], w._t, 0)
        assert w.live <= w.fill
    assert set(over) == {(83, 47), (100, 96)} and over[83, 47] > 5
    assert w.live >= w.fill - 3


def test_a_flying_kind_drifts_round_its_point_and_hangs_while_it_is_held():
    w = world(FLYERS, seed=3)
    w.safe_until = 1e9
    fly = [m for m in w.mobs.values() if m.kind.flies]
    assert len(fly) > 5
    far, seen = 0.0, {m.id: set() for m in fly}
    for i in range(1, 3000):
        w.run(i / 30)
        for m in fly:
            x, y = w.x(m, w.t), w.y(m, w.t)
            far = max(far, abs(x - (m.lo + m.hi) / 2))
            seen[m.id].add(m.v)
            assert abs(x - (m.lo + m.hi) / 2) <= 150 and y == pytest.approx(m.home_y + 30 * math.sin(w.t + m.id))
    assert far > 120 and all(v == {-m.kind.v, 0.0, m.kind.v} for m, v in ((m, seen[m.id]) for m in fly))
    m = fly[0]
    m.hp = 9
    star(w, m)
    at, drift, t = (w.x(m, w.t), w.y(m, w.t)), m.drift, w.t
    w.run(t + 0.6)
    assert (w.x(m, w.t), w.y(m, w.t)) == at and m.phase == W.HELD
    w.run(t + 0.7)
    w.x(m, w.t)
    assert m.phase == W.FLY and m.v == drift and not m.follows          # on with the drift it had (how a flying kind follows: NOT FOUND)


# ---- a mob that was hit -----------------------------------------------------------------------------------------------------
def hit_one(dx=150.0, seed=1, **kw):
    """A world with one mob, hit now, on a floor with room for it. (No hops, unless `mobs` says so.)"""
    w = world(seed=seed, **{"mobs": Mobs(hop=False), **kw})
    m = still(w, dx)
    m.lo, m.hi, w.safe_until = m.lo - 600, m.hi + 600, 1e9
    star(w, m)
    return w, m


def stand_on(w, node):
    f = w.map.terrain.floors[node]
    x = (f.left + f.right) / 2
    w.body.put(STAND, x, f.y(x), node=node)
    w._copy = None


def way_of(w, m) -> list:
    """Its x from ours, 50 times a second for ten seconds after its hold."""
    out = []
    for i in range(500):
        w.run(R.HELD_S + 0.02 + i / 50)
        out.append(w.x(m, w.t) - w.body.x)
    return out


def test_a_mob_that_outlives_a_hit_slides_back_is_held_and_sets_out_to_our_side():
    """docs/game_rules.md D1, D2: 93 of 100 to our side, at their own speed."""
    came = 0
    for seed in range(1, 201):
        w, m = hit_one(seed=seed)
        w.run(0.55)
        x = w.x(m, w.t)
        assert x == pytest.approx(w.body.x + 169.0, abs=1e-6) and w.state().mobs[0].state == "hit"
        w.run(R.HELD_S + 0.5)
        assert abs(w.x(m, w.t) - x) == pytest.approx(0.5 * m.kind.v, abs=1e-6)          # (from its hold's very end, though it looks at the grid)
        came += w.x(m, w.t) < x
    assert 200 * 0.93 - 11 <= came <= 200 * 0.93 + 11                                    # (three sd)
    w, m = hit_one(mobs=Mobs(follow=False, hop=False))
    w.run(5.0)
    assert w.x(m, w.t) == pytest.approx(w.body.x + 169.0) and not m.follows


def test_it_walks_on_past_us_turns_only_from_80_px_off_and_comes_again_for_ever():
    """D2: on our floor it never gives up."""
    turns = []
    for seed in range(1, 21):
        w, m = hit_one(seed=seed)
        far = way_of(w, m)
        assert m.follows and m.phase == W.COME and min(far) < -R.TURN_PX + 1
        passed = next(i for i, x in enumerate(far) if x < 0)
        back = next(i for i in range(passed, 499) if far[i + 1] > far[i])
        turns.append((back - passed) / 50)
        assert far[back] <= -R.TURN_PX + m.kind.v / 50                                  # ... and 0.8 to 2.0 s after it has passed us, or when it is that far
        assert 0.78 <= turns[-1] <= max(2.0, R.TURN_PX / m.kind.v) + 0.04
    assert max(turns) - min(turns) > 0.6


def test_at_its_floors_end_it_turns_about_goes_back_a_little_and_looks_for_us_again():
    gone = []
    for seed in range(1, 11):
        w, m = hit_one(100.0, seed)
        m.lo = w.body.x + 40.0                                                           # we are 40 px beyond its floor's end
        far = way_of(w, m)
        assert 40 <= min(far) <= 40 + m.kind.v / 50 and m.follows
        end = next(i for i, x in enumerate(far) if x < 40 + m.kind.v / 50)
        gone += [(far[i] - 40) / m.kind.v for i in range(end + 1, 499) if far[i - 1] < far[i] >= far[i + 1] and far[i] > 45]       # how long it went back each time
    assert len(gone) > 30 and min(gone) >= R.BACK_S[0] - 0.03 and max(gone) <= R.BACK_S[1] + 0.03 and max(gone) - min(gone) > 0.4
    w, m = hit_one(100.0)
    m.lo = m.hi = m.x = w.body.x + 100.0                                                 # no room at all
    w.run(5.0)
    assert w.x(m, w.t) == w.body.x + 100.0


def test_it_gives_up_1_to_12_s_after_we_left_its_floor_unless_we_come_back():
    gave = []
    other = next(n for n in world().map.terrain.floors if n != world().start)
    for seed in range(1, 41):
        w, m = hit_one(seed=seed)
        w.run(2.0)
        assert m.follows
        stand_on(w, other)
        t = 2.0
        while m.follows and t < 20:
            t += 0.05
            w.run(t)
        gave.append(t - 2.0)
        assert m.phase == W.WALK and m.v == 0 and not w._comers                          # it stands first, then goes about as if never hit
    assert min(gave) >= 0.99 and max(gave) <= 12.1 and max(gave) - min(gave) > 6
    w, m = hit_one(seed=1)
    for t in range(1, 41):                                                               # back on it for half a second out of every one
        stand_on(w, other)
        w.run(t + 0.5)
        stand_on(w, w.start)
        w.run(t + 1.0)
    assert m.follows


def test_a_later_hit_begins_its_following_anew():
    w, m = hit_one(seed=2)
    w.run(1.5)
    star(w, m)
    assert m.phase == W.SLIDE and m.follows and w._comers.count(m) == 1
    w.run(1.5 + R.HELD_S + 0.5)
    assert m.phase == W.COME and abs(m.v) == m.kind.v


def newborn(dx, seed=1):
    """A world whose one mob was born at 5.0 s, standing `dx` px from us; -> it, 0.0 s old."""
    w = world(seed=seed)
    still(w, 5000.0)
    w.safe_until = 1e9
    w.run(5.0)
    w.mobs.clear()
    f = w.map.terrain.floors[w.node]
    w._birth((w.body.x + dx, f.y(w.body.x + dx), next(iter(w.kinds)), w.node), 5.0)
    m = next(iter(w.mobs.values()))
    m.v, m.phase, m.way, m.until, m.walk_until, m.hp = 0.0, W.WALK, 0, 1e9, 1e9, 9
    w.safe_until = 0.0
    return w, m


def test_a_mob_that_fades_in_touches_nobody_and_does_the_moment_it_is_there():
    """docs/game_rules.md E3: 0.82 s. The ones that were there when we came touch at once."""
    w, m = newborn(0.0)
    assert (m.born, m.solid) == (5.0, 5.0 + 0.82) and R.FADES_S == 0.82
    w.run(5.81)
    assert not told(w, "touch")
    w.run(5.9)
    (e,) = told(w, "touch")
    assert e.t == pytest.approx(5.82, abs=R.CONTACT_S)
    w = world()
    assert w.mobs and all(q.solid == 0.0 for q in w.mobs.values())


def test_a_star_is_aimed_at_a_fading_mob_and_does_nothing_until_it_is_there():
    """E3, on the footage: 45 of 52 mobs that still faded when the game took the key were hit, all by a star that came after the fade; the two whose star came before it were not."""
    w, m = newborn(150.0)
    w.key(5.6, "attack", True), w.key(5.65, "attack", False)
    w.run(5.6 + w.lag + 0.001)
    assert [e.mob for e in told(w, "target")] == [m.id] and w.t < m.solid
    w.run(7.0)
    assert len(told(w, "star")) == 2 and len(told(w, "hit")) == 1 and m.hp == 8
    w, m = newborn(150.0)
    w.key(5.0, "attack", True), w.key(5.05, "attack", False)
    w.run(7.0)
    assert len(told(w, "target")) == 1 and max(told(w, "target")[0].lands) < m.solid
    assert not told(w, "star") and not told(w, "hit") and m.hp == 9 and m.phase == W.WALK


def test_a_dead_mob_lies_touches_nobody_is_no_target_and_is_gone():
    for dx in (0.0, 150.0):                                             # on us; where a star would take it
        w = world()
        m = still(w, dx, casts=1)
        star(w, m)
        (e,) = told(w, "kill")
        assert (e.mob, e.exp, e.casts) == (m.id, m.kind.exp, 1) and w.exp == m.kind.exp
        w.key(0.1, "attack", True)
        w.run(m.kind.lies_s - 0.01)                                     # D4: as long as it dies
        assert w.state().mobs[0].state == "dying" and told(w, "cast") and not told(w, "touch") and not told(w, "target")
        w.run(m.kind.lies_s + 0.01)
        assert m.id not in w.mobs and 0.5 < m.kind.lies_s < 1.0


# ---- a mob's body on us -----------------------------------------------------------------------------------------------------
def test_a_mobs_hit_takes_hp_on_a_rope_and_does_not_throw_us_off():
    """docs/game_rules.md B2 (the user's OK, 2026-12-24)."""
    w = simple(world(), touch=40)
    r = w.map.terrain.ropes[0]
    y = (r.top + r.bottom) / 2
    w.body.put(ROPE, r.x, y, node=-1)
    w._touch(0.0, still(w))
    w.run(0.5)
    assert w.hp < w.hp_max and (w.us().place, w.us().y) == ("rope", y)


def test_a_touch_hits_as_often_as_calculated_throws_us_away_and_the_next_is_1_5_s_later():
    hits = expected = spread = 0.0
    for seed in range(200):
        w = world(seed=seed, fill=1)
        m = still(w, 5.0)
        a, s = w.sheet.against(m.kind.id), w.sheet.stats
        w.run(0.1)
        (e,) = told(w, "touch")
        hits, expected, spread = hits + e.hit, expected + a.touch, spread + a.touch * (1 - a.touch)
        least, most = (R.touch_damage(a.attack, s.defence, s.level, u) for u in (0.0, 1.0))
        assert e.t == pytest.approx(R.CONTACT_S) and (least <= e.damage <= most if e.hit else e.damage == 0) and w.hp == w.hp_max - e.damage
        assert (w.body.mode == AIR and w.body.vx < 0) if e.hit else w.body.mode == STAND
        if not e.hit:
            w.run(1.5)
            assert len(told(w, "touch")) == 1
            w.run(1.55)
            assert len(told(w, "touch")) == 2
    assert spread > 10 and abs(hits - expected) < 3 * math.sqrt(spread)
    w = simple(world(fill=1, mobs=Mobs(Factors(damage=3.0))), touch=40)
    w._touch(0.0, still(w))
    assert told(w, "touch")[0].damage == 120 and w.hp == w.hp_max - 120


def test_a_hit_drops_a_planned_take_off_and_a_jump_key_until_we_land_but_no_attack_key():
    """docs/game_rules.md B2 (tests/test_utility_combat.py's, until step 11)."""
    w = world(fill=1)
    m = still(w, 5000.0)
    simple(w, touch=5)
    w.run(1.0)
    w.key(1.0, "jump", True)                                            # its take-off is the lag away
    assert w._takeoff_at > 1.0
    w._touch(1.0, m)
    assert w._takeoff_at == -math.inf and w.body.mode == AIR and w.body.why == "thrown"
    w.key(1.02, "jump", False)
    w.key(1.10, "jump", True)                                           # in the flight, still down at the landing: lost
    w.key(1.12, "attack", True), w.key(1.17, "attack", False)           # ... an attack key works
    w.run(2.4)
    (c,), landed = told(w, "cast"), told(w, "landing")
    assert c.air and [e.after for e in landed] == ["thrown"] and w.body.mode == STAND
    w.key(2.4, "jump", False), w.key(2.45, "jump", True)                # landed, the swing over: a new press jumps
    w.run(2.6)
    assert w.body.mode == AIR and w.body.why == "jump"


@pytest.mark.parametrize("ours, its, dx, side", [
    (150.0, 0.0, 20.0, -1), (150.0, 0.0, -20.0, -1),            # we run on to it: back, whichever side of its middle we are on
    (0.0, 100.0, -20.0, 1), (0.0, 100.0, 10.0, 1),              # it walks into us: the way it goes
    (150.0, 100.0, 20.0, -1), (60.0, 100.0, 20.0, 1),           # both the same way: who is the faster
    (0.0, 0.0, 10.0, -1), (0.0, 0.0, -10.0, 1),                 # neither moves (the end of the time we are safe): away from its middle
    (15.0, 0.0, -10.0, 1), (25.0, 0.0, -10.0, -1)])             # ... and so under 20 px/s of difference
def test_a_hit_throws_us_against_our_motion_relative_to_the_mob(ours, its, dx, side):
    """docs/game_rules.md B2 (tools/sim/s7d_side.py)."""
    w = simple(world(fill=1), touch=5)
    m = still(w, dx)
    m.v = its
    put(w, w.node, w.body.x, 10.0, vx=ours)
    w._touch(w.t, m)
    assert told(w, "touch")[0].hit and w.body.vx * side > 0


def test_a_thrown_back_mobs_slide_counts_as_its_motion_and_a_held_one_stands():
    w, m = hit_one(20.0)
    w.sheet.touch = lambda kind, r: 5
    w.run(0.1)
    assert m.phase == W.SLIDE and m.v > 0                        # (it slides away from us, to the right)
    w._touch(w.t, m)
    assert w.body.vx > 0                                         # ... and we go its way
    w, m = hit_one(20.0)
    w.sheet.touch = lambda kind, r: 5
    w.run(0.4)
    assert w.state().mobs[0].state == "hit" and m.v == 0
    w._touch(w.t, m)
    assert w.body.vx < 0


@pytest.mark.parametrize("up, touched", [(49.5, True), (50.5, False), (0.0, True), ("top", True), ("over it", False)])
def test_our_body_reaches_50_px_over_our_feet_and_a_mobs_to_its_top(up, touched):
    """docs/game_rules.md B1: a mob whose feet are 50 px over ours is on us, a higher one is not; its top may be as low as our feet, no lower."""
    w = world(fill=1)
    m = still(w, 0.0)
    top = m.kind.top                                                    # (under 0: over its feet)
    m.phase, m.up = W.HELD, {"top": top, "over it": top - 0.5}.get(up, up)              # (hung so high over our floor, or under it)
    w.run(0.1)
    assert bool(told(w, "touch")) == touched


@pytest.mark.parametrize("casts, thrown", [(1, 1), (2, 2), (3, 2)])
def test_a_mob_our_stars_will_kill_touches_nobody_from_0_10_s_before_the_first_is_there(casts, thrown):
    """docs/game_rules.md B1. Of the casts under way it is the killing one that counts, and one that will live touches us between them all."""
    for at in (-0.12, -0.08, 0.05, 0.11):                               # from the last cast's first star; it lies at 0.12
        w = world(seed=1, fill=1)
        m = still(w, 150.0, casts=casts)
        w.now = w.now._replace(swing=0.2)
        w.safe_until = 1.0
        for i in range(thrown):
            w.key(1.0 + 0.21 * i, "attack", True), w.key(1.05 + 0.21 * i, "attack", False)
        w.run(1.0 + 0.21 * thrown)
        g = told(w, "target")
        assert len(g) == thrown
        w.run(g[-1].lands[0] + at)
        assert not told(w, "touch") and m.phase != W.DYING
        m.x, m.since, m.v, m.phase, m.until, w._near_at = w.body.x, w.t, 0.0, W.HELD, 1e9, 0.0
        w.run(w.t + 0.006)
        assert len(told(w, "touch")) == (at < -0.10 or casts > thrown), at


def test_a_mob_whose_stars_all_miss_still_touches():
    w = world(seed=1, fill=1)
    m = still(w, 150.0, casts=1)
    w.sheet.blows = lambda kind, star, r: ((None, False),) * 2
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(2.2)
    assert told(w, "target")[0].lands[1] < w.t and not told(w, "touch")
    m.x, m.since, w._near_at = w.body.x, w.t, 0.0
    w.run(w.t + 0.006)
    assert len(told(w, "touch")) == 1 and not told(w, "kill")


@pytest.mark.parametrize("hop", [False, True])
def test_no_touch_is_missed_between_two_looks(hop):
    """`_touches` says until when no mob can be on us: with it and without it (looking every CONTACT_S) the same run, but for the moment a landing is told and with it a touch's height."""
    def run(w):
        return [tuple(round(v, 5) if isinstance(v, float) else v for v in row(e if e.what != "touch" else e._replace(y=0.0))) for e in w.events
                if e.what not in ("landing", "target", "act", "cast", "release", "star")]
    n = 0
    for map_id, seed in ((HG2, 1), (ANT4, 2), (FLYERS, 3)):
        a, b = (world(map_id, seed=seed, fill=60, mobs=Mobs(hop=hop)) for _ in range(2))
        look = b._touches

        def every(t):
            look(t)
            b._near_at = 0.0
        b._touches = every
        for w in (a, b):
            hand(w, seed, 120.0)
        assert run(a) == run(b)
        n += len(told(a, "touch"))
    assert n > 30


@pytest.mark.parametrize("after", [0.001, 0.004, 0.006])
def test_a_graze_between_two_steps_of_the_grid_is_a_touch(after, monkeypatch):
    """A mob that walks half a pixel into us and turns there is on us for 10 ms or less: told, wherever the grid lies."""
    w = world(fill=1)
    monkeypatch.setitem(w.legs, "stand at an edge", 0.0)
    m = still(w)
    k = m.kind
    deep, v = 0.5, 100.0
    x0 = w.body.x - k.right                             # its x when it first reaches us, coming from the left
    t0 = 20 / 60 + after                                # ... and when
    m.x, m.since, m.v, m.way, m.lo, m.hi, m.until, m.walk_until = x0 - v * t0, 0.0, v, 1, x0 - 900.0, x0 + deep, t0 + deep / v, 1e9
    w._near_at = 0.0
    w.run(0.6)
    (e,) = told(w, "touch")
    assert t0 - 1e-9 <= e.t <= t0 + R.CONTACT_S + 1e-9 < 21 / 60


def test_our_hp_at_0_is_told_once():
    w = world(mobs=Mobs(Factors(damage=1000.0)))
    m = still(w, 0.0)
    while not told(w, "death"):
        w.run(w.t + 1.0)
        w.body.put(STAND, w.x(m, w.t), 0.0, node=w.node)
        w.body.y = w.map.terrain.floors[w.node].y(w.body.x)
        w._copy = None
    w.run(w.t + 20.0)
    assert w.hp == 0 and len(told(w, "death")) == 1


# ---- our throw --------------------------------------------------------------------------------------------------------------
def test_a_cast_takes_the_nearest_mob_at_the_key_plus_the_lag_pays_and_lands():
    w = world(seed=1)
    m = still(w, 150.0)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(1.0 + w.lag + R.MP_S[0] - 0.002)
    assert w.mp == w.mp_max
    w.run(3.0)
    (c,), (g,), (s, *_) = told(w, "cast"), told(w, "target"), told(w, "star")
    assert (c.t, c.facing, c.held, c.swing) == (1.0, 1, False, w.now.swing) and w.mp == w.mp_max - w.sheet.cost
    assert (g.cast, g.mob) == (c.cast, m.id) and g.t == pytest.approx(1.0 + w.lag) and g.distance == pytest.approx(150.0)
    assert s.t == g.lands[0] == pytest.approx(1.0 + w.lag + w.sheet.flight[0] * w.now.swing + w.sheet.flight[1] * 150.0)


def test_the_mp_of_a_cast_are_gone_at_any_moment_of_a_fifth_of_a_second():
    """docs/game_rules.md F1: 0 to 0.22 s after the game has taken the key, as likely early as late; the simulator of before had one time for all, 0.15 s after the key."""
    w, after = world(fill=0), []
    for n in range(300):
        t, was = 1.0 + n, w.mp
        w.key(t, "attack", True), w.key(t + 0.05, "attack", False)
        while w.mp >= was:
            w.run(w.t + 0.001)
        after.append(w.t - t - w.lag)
        w.mp = w.mp_max
    v = sorted(after)
    assert -0.001 <= v[0] < 0.01 and 0.21 < v[-1] < 0.222 and all(v[int(q * 300)] == pytest.approx(0.22 * q, abs=0.03) for q in (0.05, 0.25, 0.5, 0.75, 0.95))


@pytest.mark.parametrize("dx, up, close", [(60.0, 0.0, True), (87.0, 0.0, True), (88.0, 0.0, False), (-11.0, 0.0, True), (-12.0, 0.0, False), (60.0, 31.0, False), (60.0, 14.0, True)])
def test_a_cast_from_the_ground_at_a_mob_close_in_front_is_a_punch(dx, up, close):
    """docs/game_rules.md F3: a middle from 11 px behind us to 87 in front; no star, no MP, one number (F4). Its body has to reach our fist's height."""
    w = world(seed=1)
    m = still(w, dx, casts=9)
    w.sheet.punch, w.safe_until = (lambda kind, r: (3, False)), 1e9
    m.phase, m.up = (W.HELD, up) if up else (m.phase, 0.0)                                # (hung so high)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(3.0)
    c, s = told(w, "cast")[0], told(w, "star")
    assert c.swing == w.now.swing and (w.mp == w.mp_max, bool(told(w, "release"))) == ((True, False) if close else (False, True))
    if close:
        (g,), (h,) = told(w, "target"), told(w, "hit")
        assert g.lands == (pytest.approx(1.0 + w.lag + 0.4375 * w.now.swing),) and [(e.t, e.number, e.punch, e.mob) for e in s] == [(g.lands[0], 3, True, m.id)]
        assert h.t == g.lands[0] and m.hp == 6 and m.due == 0
    else:
        assert not any(e.punch for e in s)


def test_a_jump_shot_throws_however_near_the_mob_is_and_a_punch_kills_too():
    w = world(seed=1)
    m = still(w, 60.0, casts=1)
    w.safe_until = 1e9
    w.key(1.0, "jump", True), w.key(1.05, "jump", False), w.key(1.02 + 0.2, "attack", True), w.key(1.3, "attack", False)
    w.run(2.2)
    assert told(w, "cast")[0].air and w.mp < w.mp_max and told(w, "release")
    w.sheet.punch = lambda kind, r: (1, True)
    w.key(3.0, "attack", True)
    m.x, m.since, m.v, m.phase, m.until, m.follows, m.hp, m.due = w.body.x + 60.0, w.t, 0.0, W.WALK, 1e9, False, 1, 0
    w.run(4.0)
    (k,) = told(w, "kill")
    assert k.cast == 2 and k.exp == m.kind.exp and told(w, "star")[-1].critical and all(e.cast != 2 for e in told(w, "hit"))


def test_the_punchs_numbers_are_the_facts():
    from neuro.config import Config
    from neuro.track import facts as F
    r = F.base(Config())
    assert (R.PUNCH_PX, R.PUNCH_BACK_PX) == (r["game.punch_px"], r["game.punch_back_px"])


def test_a_mob_our_stars_will_kill_is_passed_over_by_the_next_cast():
    """docs/game_rules.md F3: of 109 casts with another mob in the band 94 went to it (K2, K3, M3). The damage is settled when the game takes the key (F2)."""
    for casts, first in ((1, False), (2, True)):
        w = world(seed=1)
        near = still(w, 150.0, casts=casts)
        w._birth((w.body.x + 300.0, w.map.terrain.floors[w.node].y(w.body.x + 300.0), near.kind.id, w.node), 0.0)
        far = w.mobs[w._next_id - 1]
        far.v, far.phase, far.way, far.until, far.walk_until, far.hp = 0.0, W.WALK, 0, 1e9, 1e9, 9
        w.now = w.now._replace(swing=0.2, band=(65.0, 400.0, 28.0, 12.25, 0.25))                         # (two casts before the first star is there)
        w.key(1.0, "attack", True), w.key(1.05, "attack", False)
        w.key(1.21, "attack", True), w.key(1.25, "attack", False)
        w.run(1.21 + w.lag + 0.01)
        assert near.hp == casts and near.due == min(casts, 1 + first)
        assert [e.mob for e in told(w, "target")] == [near.id, near.id if first else far.id]
        w.run(3.0)
        assert near.due == far.due == 0


def test_a_cast_at_a_mob_our_stars_will_kill_is_told_from_one_at_nothing():
    """`passed`, for the row "casts at nothing" (the user, 2026-12-28): a mob that still stands is a mob, though no star goes to it."""
    for dx, passed in ((150.0, [2]), (-150.0, []), (600.0, [])):        # in the band; behind us; past the reach
        w = world(seed=1)
        near = still(w, dx, casts=1)
        near.due = 1 if dx != 150.0 else 0                              # (the first cast does it, or it was done before)
        w.now = w.now._replace(swing=0.2)
        w.key(1.0, "attack", True), w.key(1.05, "attack", False)
        w.key(1.21, "attack", True), w.key(1.25, "attack", False)
        w.run(1.21 + w.lag + 0.01)
        assert len(told(w, "cast")) == 2 and len(told(w, "target")) == (dx == 150.0) and w.passed == passed, dx
    w = world(seed=1)
    still(w, 150.0).phase = W.DYING                                     # it lies there: nothing
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(1.2)
    assert w.passed == [] and not told(w, "target")


def test_a_held_attack_key_casts_at_each_swings_end_and_not_on_a_rope():
    w = world(fill=0)
    w.key(1.0, "attack", True)
    w.run(1.0 + 3.5 * w.now.swing)
    c = told(w, "cast")
    assert [e.held for e in c] == [False, True, True, True] and [e.t for e in c] == pytest.approx([1.0 + k * w.now.swing for k in range(4)])
    w = world(seed=1)                                                   # each is taken as late after it as a press (docs/game_rules.md F1) ...
    still(w, 150.0, casts=99)
    w.safe_until = 1e9
    w.mobs[next(iter(w.mobs))].follows = False
    w.key(1.0, "attack", True)
    w.run(3.0)
    c = {e.cast: e.t for e in told(w, "cast")}
    assert len(told(w, "target")) == 3 and all(e.t - c[e.cast] == pytest.approx(w.lag) for e in told(w, "target"))
    w = world(fill=0)                                                   # ... in the air too: the swing ends before we land
    w.key(1.0, "attack", True), w.key(1.0 + w.now.swing - 0.2, "jump", True)
    w.body.put(AIR, w.body.x, w.map.terrain.floors[w.start].y(w.body.x) - 900.0)
    w.run(1.0 + w.now.swing + 0.05)
    assert w.body.mode == AIR and [(e.t, e.held, e.air) for e in told(w, "cast")][1] == (pytest.approx(1.0 + w.now.swing), True, True)
    w = world(fill=0)
    r = w.map.terrain.ropes[0]
    w.body.put(ROPE, r.x, (r.top + r.bottom) / 2, node=-1)
    w.key(0.5, "attack", True)
    w.run(2.0)
    assert not told(w, "cast")
    w = world(fill=0)                                                   # ... and none at a swing's end that finds us on one
    w.key(1.0, "attack", True)
    x, y = w.body.x, w.body.y
    w.body.put(ROPE, r.x, (r.top + r.bottom) / 2, node=-1)
    w.run(3.0)
    assert len(told(w, "cast")) == 1
    w.body.put(STAND, x, y, node=w.start)
    w.run(3.1)
    assert len(told(w, "cast")) == 2 and told(w, "cast")[1].t == pytest.approx(3.0, abs=1 / 60 + 1e-6)


def test_with_too_few_mp_the_attack_key_does_nothing():
    """docs/game_rules.md F1: the game refuses the skill, no swing."""
    w = world(fill=0)
    w.mp = w.sheet.cost - 1
    w.key(1.0, "attack", True), w.key(1.1, "attack", False)
    assert w.us().action_until < 1.0 and not told(w, "cast") and not told(w, "act")
    w.mp = w.sheet.cost
    w.key(1.2, "attack", True)
    assert len(told(w, "cast")) == 1


def test_the_stars_run_out_stack_by_stack_and_then_the_key_does_nothing():
    """F1; the client's own share of stars that Claw Mastery brings back (15 % at level 11)."""
    w = World(Settings(HG2, Character("Neuralz", {"stars": [["Subi Throwing Stars", 5], ["Wolbi Throwing Stars", 4]]}), fill=0))
    seen = [w.us().stars]
    w.key(1.0, "attack", True)
    w.run(12.0)
    stars = [e.star for e in told(w, "release")]
    assert w.sheet.returns == 0 and len(told(w, "cast")) == 4 and seen + [w.us().stars] == [9, 1]                               # two a cast: one is left over
    assert stars == [w.sheet.stars[0].id] * 3 + [w.sheet.stars[1].id] and w.us().action_until == pytest.approx(1.0 + 4 * w.now.swing)
    assert world().us().stars is None
    w = World(Settings(LINE1, Character("recorded/Beeperz-2026-12-27", {"stars": [["Wolbi Throwing Stars", 1000]]}), fill=0))        # (Claw Mastery 11)
    w.mp = w.mp_max = 10 ** 6
    w.key(0.5, "attack", True)
    w.run(200.0)
    n = 2 * len(told(w, "cast"))
    assert w.sheet.returns == 0.15 and n > 500 and (1000 - w.us().stars) / n == pytest.approx(0.85, abs=0.04)


def test_a_walk_key_turns_us_but_not_in_a_swing():
    w = world(fill=0)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False), w.key(1.1, "left", True)
    w.run(1.0 + w.now.swing - 0.02)
    assert w.facing == 1
    w.run(1.0 + w.now.swing + 0.04)
    assert w.facing == -1


def test_a_throw_behind_a_jump_never_keeps_him_on_the_floor():
    """The jump acts at the game's 30 ms step, up to 15 ms later than the throw's key: of 576 live jumps with the attack 5 to 15 ms after them none stayed down. Nor is such a throw a punch."""
    for ms in range(30):
        for gap in (0, 1, 5, 8, 14, 20, 40):
            w, t = world(fill=1), 1.0 + ms / 1000
            still(w, 60.0)
            w.key(t, "jump", True), w.key(t + gap / 1000, "attack", True), w.key(t + 0.1, "attack", False), w.key(t + 0.1, "jump", False)
            w.run(t + 0.2)
            assert w.body.mode == AIR and len(told(w, "cast")) == 1, (ms, gap)
            w.run(t + 0.9)
            assert not any(e.punch for e in told(w, "star")), (ms, gap)
    w = world(fill=0)                                                           # (the other way round the swing holds him)
    w.key(1.0, "attack", True), w.key(1.005, "jump", True), w.key(1.1, "jump", False)
    w.run(1.2)
    assert w.body.mode == STAND


def thrown(before: list, phases=range(30)) -> int:
    """How many of the throws at 1.0 s, 1.001 s ... go to the left, he facing right until then. `before`: the walk keys, (ms after the throw's key, role, down)."""
    n = 0
    for ms in phases:
        w, t = world(fill=0), 1.0 + ms / 1000
        for at, role, down in sorted([*before, (0, "attack", True)], key=lambda k: (k[0], k[1] == "attack")):
            w.key(t + at / 1000, role, down)
        n += told(w, "cast")[0].facing == -1
    return n


def test_a_walk_key_turns_us_at_the_games_step_and_a_throw_before_it_goes_the_old_way():
    """A5: of the throws whose walk key was alone in force e ms before them e of 30 go the new way."""
    assert [thrown([(-e, "left", True)]) for e in (0, 10, 20, 30, 45)] == [0, 10, 20, 30, 30]
    assert thrown([(5, "left", True)]) == 0
    walked = [(-400, "right", True)]
    assert [thrown([*walked, (-e, "right", False), (-60, "left", True)]) for e in (0, 10, 30)] == [0, 10, 30]                        # both down until e ms before: from the old one's release
    assert [thrown([*walked, (-100, "jump", True), (-both, "left", True)]) for both in (8, 30, 60)] == [0, 0, 0]                     # both down in the air
    assert [thrown([(-60, "left", True), (-60 + long, "left", False)]) for long in (6, 30)] == [6, 30]                               # a tap let go before the throw
    w = world(fill=0)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False), w.key(1.2, "left", True)
    over = 1.0 + w.now.swing
    step = math.ceil(over / R.KEY_STEP_S - 1e-6) * R.KEY_STEP_S
    w.run(step - 0.001)
    assert w.facing == 1                                                                                                          # (pressed inside a swing: from its end)
    w.run(step + w.step)                                                                                                           # (told when the world next moves)
    assert w.facing == -1


def lip_hides(lip, xs, ys, x, y, mx, my, top) -> bool:
    """THE LIP written out a second time: the way from `hand` over our feet to the middle of its body, looked at every 2 px over the ground of our floor."""
    hand, theta, higher = lip
    if np.interp(x, xs, ys) - my <= higher:
        return False
    k = np.arange(1, n := max(2, int(abs(mx - x) / 2.0))) / n
    ground = np.interp(x + (mx - x) * k, xs, ys, left=np.nan, right=np.nan)
    v = y - hand + (my + top / 2.0 - (y - hand)) * k - ground
    v = v[~np.isnan(v)]
    return bool(len(v) and v.max() > theta)


def test_a_mob_up_a_slope_behind_its_edge_is_not_hit():
    """THE LIP (PLAN-damage D-5) against the same rule written out, on many places of Perion Street Corner's long floor and of Ant Tunnel IV: the same answer for every mob."""
    r, n = random.Random(5), [0, 0]
    for map_id in (PERION, ANT4):
        w = world(map_id)
        k = next(iter(w.kinds.values()))
        for _ in range(4000):
            node = w.start if map_id == PERION else r.choice(list(w.map.terrain.floors))
            floor = w.map.terrain.floors[node]
            if floor.right - floor.left < 100:
                continue
            x, x2, up = r.uniform(floor.left, floor.right), r.uniform(floor.left, floor.right), r.choice((0.0, r.uniform(0, 70)))
            if abs(x - x2) > 400:
                continue
            w.node = node
            w.body.put(STAND, x, floor.y(x) - up, node=node)
            m = W.Mob()
            m.kind, m.floor, m.lo, m.hi, m.x, m.since, m.v, m.until, m.phase, m.up = k, floor, floor.left, floor.right, x2, 0.0, 0.0, 1e9, W.WALK, 0.0
            old = lip_hides(w.now.lip, floor.xs, floor.ys, x, floor.y(x) - up, x2, floor.y(x2), k.top)
            assert w._behind_lip(m, 0.0) == old
            n[old] += 1
    assert min(n) > 20


def test_the_band_is_the_facts():
    """F3, PLAN-utility "2b-0, measured": against the same rule written out. The band's height is taken at the farthest x the body reaches inside it."""
    r, band, n = random.Random(6), world(HG2).now.band, [0, 0]
    x0, x1, up, half, widen = band
    for _ in range(4000):
        left, top, right = box = (r.uniform(-60, -10), r.uniform(-90, -20), r.uniform(10, 60))
        dx, feet, facing = r.uniform(-500, 500), r.uniform(-160, 160), r.choice((-1, 1))
        d = dx * facing
        lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
        h = half + widen * (min(hi, x1) - x0)
        old = not (hi < x0 or lo > x1) and feet + top <= -up + h and feet >= -up - h
        assert R.in_band(d, box, feet, facing, band) == old
        n[old] += 1
    assert min(n) > 200


def at(w, node, x, m, floor, x2, does="stand"):
    """Us standing at x on a floor, the mob at x2 on another, doing that since now."""
    f, g = w.map.terrain.floors[node], w.map.terrain.floors[floor]
    w.node = node
    w.body.put(STAND, x, f.y(x), node=node)
    w._copy = None
    m.node, m.floor, m.lo, m.hi, m.x, m.since = floor, g, g.left + 1, g.right - 1, x2, w.t
    m.does, m.began, m.facing = does, w.t, -1


@pytest.mark.parametrize("floor, high, x, side, dx, seen", [
    (58, 61, 1206.0, -1, 192.0, False), (58, 61, 1217.0, -1, 209.0, False), (58, 61, 1216.0, -1, 268.0, True), (58, 61, 1192.0, -1, 252.0, True), (58, 61, 1068.0, 1, 201.0, False),
    (86, 89, 1100.0, -1, 204.0, False), (86, 89, 1083.0, -1, 224.0, True), (86, 89, 1061.0, -1, 275.0, True)])
def test_a_mob_below_is_not_hit_through_the_edge_of_a_floor(floor, high, x, side, dx, seen):
    """docs/game_rules.md F3: our hand must see the top of its body. The bot on the hay of Henesys Hunting Ground II, a Stump on the grass 66 px under it (the live hunts 1, 2 and a)."""
    w = world(seed=1)
    m = still(w, 150.0)
    m.kind = w.kinds[6]
    at(w, high, x, m, floor, x + side * dx)
    w.facing = side
    w.key(0.1, "attack", True), w.key(0.15, "attack", False)
    w.run(1.5)
    assert [e.mob for e in told(w, "target")] == ([m.id] if seen else [])


def test_a_floor_over_the_line_from_below_hides_nobody():
    """Of 368 throws at a mob above, over a floor, as many hit as with a free way."""
    w = world(seed=1)
    m = still(w, 150.0)
    m.kind = w.kinds[9]
    at(w, 58, 960.0, m, 61, 1100.0)
    f = w.map.terrain.floors[61]
    assert w.body.y - 28 > f.y(1100.0) and f.left < 1100.0 < f.right
    w.key(0.1, "attack", True), w.key(0.15, "attack", False)
    w.run(1.5)
    assert [e.mob for e in told(w, "target")] == [m.id]
    w = world(LINE1, "Beeperz", seed=1)                 # ... nor one that rises over a hump of a floor on the way up (his recording of 2026-12-10, 263.27 s: hit)
    m = still(w, 150.0)
    m.kind = w.kinds[14]
    at(w, 244, 37.0, m, 275, 311.0)
    m.began = 0.1 + w.lag - 0.3
    w.key(0.1, "attack", True), w.key(0.15, "attack", False)
    w.run(1.5)
    assert [e.mob for e in told(w, "target")] == [m.id]


def test_a_mobs_body_in_the_band_is_the_one_of_the_picture_it_stands_in():
    """docs/game_rules.md F3 (v83: its present picture's body): a Bubbling is off the ground for 0.4 s of every step of its walk, 66 px up and 16 px over its feet."""
    for wait, does, hit in ((0.10, "walk", False), (0.35, "walk", True), (0.35, "stand", False)):          # from above: its top is in the band only when it is up ...
        w = world(LINE1, "Beeperz", seed=1)
        m = still(w, 150.0)
        m.kind = w.kinds[14]
        w.now = w.now._replace(band=(65.0, 400.0, 28.0, 0.0, 0.0))
        m.does, m.began, w.y = does, w.lag + 0.1 - wait, lambda m, t: w.body.y + 20.0
        w.key(0.1, "attack", True), w.key(0.15, "attack", False)
        w.run(1.5)
        assert bool(told(w, "target")) == hit, (wait, does)
    for wait, hit in ((0.10, True), (0.35, False)):                                                       # ... and from below its feet are not there then
        w = world(LINE1, "Beeperz", seed=1)
        m = still(w, 150.0)
        m.kind = w.kinds[14]
        w.now = w.now._replace(band=(65.0, 400.0, 28.0, 0.0, 0.0))
        m.does, m.began, w.y = "walk", w.lag + 0.1 - wait, lambda m, t: w.body.y - 20.0
        w.key(0.1, "attack", True), w.key(0.15, "attack", False)
        w.run(1.5)
        assert bool(told(w, "target")) == hit, wait
    assert R.in_band(150.0, (-20.0, -40.0, 20.0, 0.0), -30.0, 1, (65.0, 400.0, 28.0, 0.0, 0.0)) is False and R.in_band(150.0, (-20.0, -40.0, 20.0, 5.0), -30.0, 1, (65.0, 400.0, 28.0, 0.0, 0.0)) is True


@pytest.mark.parametrize("facing", [-1, 1])
def test_the_body_lies_as_the_mob_looks(facing):
    """A Red Snail's picture leans to the side it does not look at: 7 px before its feet, 34 behind, at the end of its step."""
    w = world(seed=1)
    m = still(w, 150.0)
    m.kind = w.kinds[5]
    m.does, m.began, m.facing = "walk", 0.1, facing
    assert w._body(m, 0.50) == ((-7.0, -34.0, 34.0, 0.0) if facing < 0 else (-34.0, -34.0, 7.0, 0.0)) and w._body(m, 0.11)[0] == (-16.0 if facing < 0 else -19.0)


# ---- the pet ----------------------------------------------------------------------------------------------------------------
def with_pet(changes=None, touch=None, **kw) -> World:
    w = World(Settings(LINE1, Character("Beeperz", changes or {}), fill=0, **kw))
    w.sheet = copy.copy(w.sheet)
    w.sheet.touch = lambda kind, r: touch
    return w


def touched(w, hp: int, seconds=1.4) -> list:
    """What he drinks after a touch that finds him with `hp`."""
    w.hp, w.safe_until, n, t = hp, 0.0, len(told(w, "drink")), w.t
    m = W.Mob()
    m.id, m.kind, m.x, m.v, m.until, m.since, m.lo, m.hi, m.ends = 1, next(iter(w.kinds.values())), w.body.x, 0.0, 1e9, 0.0, -1e9, 1e9, None
    w._touch(t, m)
    w.run(t + seconds)
    return told(w, "drink")[n:]


def test_the_pet_gives_one_potion_after_a_touch_hit_or_miss_that_finds_him_under_its_share():
    """docs/game_rules.md I: 188 of 188 touches under 60 %, 0 of 88 over it (the 52-minute hunt on The Murky Swamp II)."""
    w = with_pet(touch=None)                                                    # (MISSes)
    most = w.hp_max
    assert [len(touched(w, round(q * most))) for q in (0.59, 0.61, 0.95, 0.30, 0.20)] == [1, 0, 0, 1, 1]
    q = told(w, "drink")[0]
    assert (q.role, q.hp, q.got_hp) == ("pet:hp", 160, 160) and w.us().potions["hp"] == 197                                       # (he has the same Meat on his own key: one stack)
    w = with_pet(touch=172)
    (q,) = touched(w, round(0.70 * most))                                       # (over the share before the hit, under it after)
    assert q.t == pytest.approx(R.PET_HP_S) and w.hp == round(0.70 * most) - 172 + 160
    w = with_pet({"pet": {"hp": ["Meat", 70, 1]}}, touch=None)
    assert [len(touched(w, round(q * most))) for q in (0.69, 0.71, 0.5)] == [1, 0, 0]                                             # (its own stack, of one)
    assert not touched(with_pet({"pet": False}), 100) and not touched(with_pet({"pet": {"mp": ["Lemon", 50]}}), 100)
    w = with_pet(touch=10 ** 5)
    assert not touched(w, 700) and told(w, "death")                             # (a dead one is given nothing)


def test_the_pet_gives_mp_after_a_cast_that_leaves_him_under_its_share():
    w = with_pet()
    for mp, n in ((0.60, 0), (0.505, 1), (0.40, 1), (0.52, 0)):
        w.mp, t, was = round(mp * w.mp_max), w.t + 1.0, len(told(w, "drink"))
        w.key(t, "attack", True), w.key(t + 0.05, "attack", False)
        w.run(t + 2.0)
        got = told(w, "drink")[was:]
        assert [q.role for q in got] == ["pet:mp"] * n and all(q.mp == 150 and w.lag + 0.30 <= q.t - t <= w.lag + 0.63 for q in got)


def test_neuralz_has_no_pet():
    assert World(Settings(HG2, Character("Neuralz"))).sheet.pet == {} == World(Settings(LINE1, Character("Beeperz", {"pet": False}))).sheet.pet


# ---- potions and buffs ------------------------------------------------------------------------------------------------------
def test_a_potion_gives_its_points_half_a_second_later_up_to_the_most():
    w = world(LINE1, "recorded/Beeperz-2026-12-27", fill=0)             # (as he was with two MP potions on his bar)
    w.hp, w.mp = 300, w.mp_max - 50
    for role in ("hp", "mp:2"):
        w.key(1.0, role, True), w.key(1.05, role, False)
    w.run(1.49)
    assert (w.hp, w.mp) == (300, w.mp_max - 50)
    w.run(1.56)
    assert (w.hp, w.mp) == (300 + w.sheet.potions["hp"].hp, w.mp_max) and w.us().potions == {"hp": 199, "mp": 200, "mp:2": 199}
    assert [(e.role, e.hp, e.mp) for e in told(w, "drink")] == [("hp", 160, 0), ("mp:2", 0, 200)]
    w.potions["hp"] = 0
    w.key(2.0, "hp", True)
    w.run(3.0)
    assert w.hp == 460


def test_a_buff_holds_the_body_costs_its_mp_and_hp_and_makes_us_faster_until_it_is_over():
    """What the prototype lacked."""
    w = world(LINE1, "Beeperz", fill=0)
    slow, swing, q = w.now.walk, w.now.swing, w.sheet.buffs["Haste"]
    w.key(1.0, "buff:Haste", True), w.key(1.05, "buff:Haste", False)
    assert w.us().action == "Haste" and w.us().action_until == pytest.approx(1.0 + q.action_s)
    w.key(1.1, "attack", True), w.key(1.15, "attack", False)            # held by the action: no cast
    w.run(1.30)
    (e,) = told(w, "buff")
    assert 1.10 <= e.t <= 1.29 and e.until == pytest.approx(1.0 + q.time_s) and w.mp == w.mp_max - q.mp and not told(w, "cast")
    assert w.now.walk > slow and w.body.motion.walk == w.now.walk and w.us().buffs == {"Haste": e.until}
    w.key(2.0, "buff:Claw Booster", True)
    w.run(2.5)
    assert w.now.swing < swing and w.hp == w.hp_max - w.sheet.buffs["Claw Booster"].hp
    w.key(50.0, "buff:Haste", True), w.key(50.05, "buff:Haste", False)  # cast again: it only runs longer
    w.run(1.0 + q.time_s + 1.0)
    assert "Haste" in w.running
    w.run(50.0 + q.time_s - 0.01)
    assert "Haste" in w.running
    w.run(50.0 + q.time_s + 0.01)
    assert not w.running and w.now.walk == slow and w.body.motion.walk == slow and w.now.swing == swing
    assert [e.until is None for e in told(w, "buff")] == [False, False, False, True, True]


def test_a_buffs_key_in_the_air_in_a_swing_at_a_take_off_or_without_mp_does_nothing():
    for before in ((("jump", 0.9),), (("attack", 0.9),), (("jump", 0.99),)):
        w = world(LINE1, "Beeperz", fill=0)
        for role, t in before:
            w.key(t, role, True), w.key(t + 0.005, role, False)
        w.key(1.0, "buff:Haste", True)
        w.run(1.5)
        assert not told(w, "buff"), before
    w = world(LINE1, "Beeperz", fill=0)
    w.mp = w.sheet.buffs["Haste"].mp - 1
    w.key(1.0, "buff:Haste", True), w.key(1.1, "buff:Nothing", True)
    w.run(1.5)
    assert not told(w, "buff")


def test_a_buff_with_a_cooldown_waits_for_it():
    w = world(fill=0)
    name, q = next((k, v) for k, v in w.sheet.buffs.items() if v.cooldown_s)
    w.key(1.0, f"buff:{name}", True)
    w.key(1.0 + q.cooldown_s - 1, f"buff:{name}", True)
    w.key(1.0 + q.cooldown_s + 1, f"buff:{name}", True)
    w.run(1.0 + q.cooldown_s + 2)
    assert [round(e.t) for e in told(w, "buff") if e.until] == [1, round(2 + q.cooldown_s)]


def booster(hp, lost, after=0.05, **kw):
    """Beeperz with `hp` presses Claw Booster (30 HP, 30 MP) at 1.0; a mob takes `lost` of them `after` s later, before the step (0.10-0.29 s after the key)."""
    w = world(LINE1, "Beeperz", fill=1, **kw)
    m = still(w, 5000.0)
    w.sheet.touch, w.sheet.pet = lambda kind, r: lost, {}             # (and no potion of his pet's behind it)
    w.run(0.99)
    w.hp = hp
    w.key(1.0, "buff:Claw Booster", True), w.key(1.05, "buff:Claw Booster", False)
    w.run(1.0 + after)
    assert w.us().action == "Claw Booster" and not told(w, "buff")
    w._touch(w.t, m)
    return w, m


@pytest.mark.parametrize("again", [None, 0.05, 5.0])
def test_no_buff_begins_and_nothing_is_paid_after_a_death(again):
    """docs/game_rules.md I: he dies between the key and the step. (0.05 s: he has started again before it.)"""
    w, _ = booster(200, 200, again_s=again)
    (d,) = told(w, "death")
    mp = w.mp
    w.run(1.5)
    assert not told(w, "buff") and not w.running and w.mp == mp
    assert (w.hp, w.us().dead) == ((0, d.t) if again != 0.05 else (w.hp_max, math.inf))
    if again == 5.0:
        w.run(d.t + 6.0)
        assert told(w, "back") and not w.us().buffs and w.hp == w.hp_max and not told(w, "buff")


@pytest.mark.parametrize("left,comes", [(30, False), (12, False), (31, True)])
def test_a_buffs_cost_never_takes_the_last_hp(left, comes):
    """docs/game_rules.md I: after a hit he has no more than it costs (at 30 the cost took him to 0, at 12 to -18, and nobody told a death): nothing is paid, no buff comes, and the next touch is
    what kills him."""
    w, m = booster(200, 200 - left)
    mp = w.mp
    w.run(1.5)
    assert (w.hp, w.mp, bool(told(w, "buff")), "Claw Booster" in w.running) == ((1, mp - 30, True, True) if comes else (left, mp, False, False))
    was = w.hp
    w._touch(w.t, m)
    assert w.hp == 0 and len(told(w, "death")) == 1 and told(w, "touch")[-1].lost == was


def test_a_buff_that_did_not_come_can_be_cast_again():
    w, _ = booster(200, 180)
    w.run(1.9)
    w.hp = 300
    w.key(2.0, "buff:Claw Booster", True)
    w.run(2.5)
    (b,) = told(w, "buff")
    assert w.hp == 270 and b.until == pytest.approx(2.0 + w.sheet.buffs["Claw Booster"].time_s)


# ---- the floor taken away ---------------------------------------------------------------------------------------------------
def test_the_floor_is_taken_away_under_us_every_so_often_where_there_is_one_below():
    w = world(fill=0, start=58, drops=Drops(5.0))
    w.run(4.99)
    assert w.us().node == 58
    w.run(8.0)
    (e,) = told(w, "drop")
    assert e.node == 58 and e.t == pytest.approx(5.0, abs=1 / 59) and told(w, "landing")[0].after == "drop" and w.us().floor not in (0, 58)
    w = world(fill=0, start=58, drops=Drops(5.0, floors=[16]))
    w.run(8.0)
    assert not told(w, "drop") and w.us().node == 58
    w = world(fill=0, start=16, drops=Drops(5.0))                       # the lowest floor: nothing under it
    w.run(8.0)
    assert not told(w, "drop")


def test_the_floor_is_not_taken_away_in_a_swing():
    w = world(fill=0, start=58, drops=Drops(5.0))
    w.key(4.9, "attack", True), w.key(4.95, "attack", False)
    w.run(8.0)
    assert told(w, "drop")[0].t == pytest.approx(4.9 + w.now.swing, abs=1 / 59)


# ---- the two switches -------------------------------------------------------------------------------------------------------
def test_mobs_hop_only_with_the_switch_and_a_hop_ends_on_the_floor():
    """docs/game_rules.md C4."""
    for hop in (False, True):
        w = world(HG2, seed=2, mobs=Mobs(hop=hop))
        w.safe_until, high, n, low = 1e9, 0.0, 0, 0
        for i in range(1, 60 * 90):
            w.run(i / 60)
            for m in w.mobs.values():
                x, y = w.x(m, w.t), w.y(m, w.t)
                over = m.floor.y(x) - y
                n += over > 1
                low += 1 < over < 30
                high = max(high, over)
                assert over == pytest.approx(0) or m.phase == W.HOP and m.kind.hops
        assert (77 < high < 78.1 and n > 500 and low > 100) if hop else high == pytest.approx(0)
    assert not all(k.hops for k in w.kinds.values()) and any(k.hops for k in w.kinds.values())


def test_a_jumping_kind_hops_as_often_as_on_the_recordings_and_goes_on_as_they_do():
    """docs/game_rules.md C4: 0.09 a second standing or walking, 15 % at once again; on at its walking speed or straight up; then it stands or walks either way, a third each."""
    w = world(LINE1, seed=1)
    w.safe_until, hops, live, after = 1e9, {}, 0.0, Counter()
    landed = w._landed

    def noted(m, t):
        v = m.v
        landed(m, t)
        after["again" if m.phase == W.HOP else 0 if not m.v else 1] += 1
        assert m.phase != W.HOP or m.v == v
    w._landed = noted
    for i in range(1, 6000):
        w.run(i / 5)
        for m in w.mobs.values():
            w.x(m, w.t)
            if m.phase == W.HOP:
                hops[m.id, m.since] = m.v
                assert abs(m.v) in (0.0, m.kind.v)
            else:
                live += 0.2
    n = sum(after.values())
    assert n > 1500 and after["again"] / n == pytest.approx(0.15, abs=0.04)
    assert (n - after["again"]) / live == pytest.approx(0.09, abs=0.01)
    assert after[0] / (after[0] + after[1]) == pytest.approx(1 / 3, abs=0.05)
    assert 0.25 < sum(v == 0 for v in hops.values()) / len(hops) < 0.5                                         # (they stand a third of the time and more)


def test_one_that_follows_us_hops_too_and_goes_on_after_us():
    w = world(LINE1, seed=1)
    m = still(w, 300.0)
    m.lo, m.hi, w.safe_until = m.lo - 2000, m.hi + 2000, 1e9
    star(w, m)
    hops = 0
    for i in range(1, 6000):
        was = m.phase
        w.run(i / 50)
        w.x(m, w.t)
        hops += m.phase == W.HOP != was
        assert m.follows and m.phase in (W.SLIDE, W.HELD, W.COME, W.HOP) and (m.phase != W.HOP or abs(m.v) == m.kind.v)
    assert 4 <= hops <= 22 and abs(w.x(m, w.t) - w.body.x) < 700


def test_a_mob_hit_in_a_hop_hangs_while_it_is_held_then_falls_and_one_killed_there_stays():
    """Seen on K1 (NOTES.md, D)."""
    for casts in (9, 1):
        w = world(HG2, seed=2, mobs=Mobs(hop=True))
        w.safe_until = 1e9
        m = still(w, 200.0, casts=casts)
        m.phase, m.until, m.since = W.HOP, R.HOP_S, 0.0
        w.run(0.2)
        up = m.floor.y(w.x(m, 0.2)) - w.y(m, 0.2)
        assert up == pytest.approx(R.hop_height(0.2))
        star(w, m)
        w.run(0.7)
        assert m.floor.y(w.x(m, w.t)) - w.y(m, w.t) == pytest.approx(up)
        if casts == 9:
            w.run(0.2 + 0.62 + 0.1)
            assert 0 < m.floor.y(w.x(m, w.t)) - w.y(m, w.t) < up
            w.run(1.4)
            assert w.y(m, w.t) == pytest.approx(m.floor.y(w.x(m, w.t)))


def test_the_first_star_throws_back_and_the_second_kills_0_12_s_later():
    """docs/game_rules.md F2: counted from when the game takes the key."""
    for hand in (0.0, 0.045, 0.2):
        w = world(seed=1, delays=Delays(hand=hand))
        m = still(w, 150.0, casts=1)
        w.key(1.0, "attack", True), w.key(1.05, "attack", False)
        w.run(3.0)
        (g,), (k,) = told(w, "target"), told(w, "kill")
        assert k.t == g.lands[1] and [e.t for e in told(w, "star")] == list(g.lands) and [e.t for e in told(w, "hit")] == [g.lands[0]]
        assert g.t == pytest.approx(1.0 + hand) and g.lands == pytest.approx([g.t + v for v in R.star_lands(150.0, w.now.swing, w.sheet.flight)])
        assert g.lands[1] - g.lands[0] == pytest.approx(0.12) and m.hp == 0 and k.casts == 1


# ---- what its HP meter shows (F2) -------------------------------------------------------------------------------------------
def steps_of(w, m, until, every=0.002) -> list:
    """[(when, the HP its meter shows)]: its changes."""
    out, was = [], None
    while w.t < until and m.id in w.mobs:
        w.run(w.t + every)
        q = next((q for q in w.state().mobs if q.id == m.id), None)
        if q is not None and q.meter != was:
            out.append((w.t, q.meter))
            was = q.meter
    return out


def two_stars(w, one=2, two=3):
    """`simple`, but each star takes HP."""
    w.sheet.blows = lambda kind, star, r: ((one, False), (two, False))
    return w


@pytest.mark.parametrize("dx", [120.0, 230.0])
def test_a_mobs_meter_tells_a_whole_cast_at_once_whatever_the_distance(dx):
    """docs/game_rules.md F2: one step for both stars, 0.39 to 0.60 s after the game takes the key, near or far: far out it comes before the first star is there."""
    late = []
    for seed in range(1, 25):
        w = world(seed=seed)
        m = still(w, dx, casts=12)
        two_stars(w)
        w.key(1.0, "attack", True), w.key(1.05, "attack", False)
        w.run(1.3)
        assert w.state().mobs[0].meter is None
        steps, (g,) = steps_of(w, m, 3.0), told(w, "target")
        assert [left for _, left in steps] == [7]
        t = steps[0][0]
        assert w.state().mobs[0].hp == 7 and w.state().mobs[0].meter_at == pytest.approx(t, abs=0.003)
        late.append(t - g.t)
    assert 0.388 <= min(late) < 0.42 and 0.57 < max(late) <= 0.603


def test_a_cast_that_kills_shows_no_step_before_the_mob_falls():
    """1,418 of 1,430 deaths on seven recordings: its meter, if it had one, stays as it was."""
    w = world(seed=2)
    m = still(w, 230.0, casts=8)
    two_stars(w)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.key(2.5, "attack", True), w.key(2.55, "attack", False)
    w.run(1.2)
    assert [left for _, left in steps_of(w, m, 5.0)] == [3] and len(told(w, "kill")) == 1 and told(w, "kill")[0].casts == 2
    w = world(seed=2)
    m = still(w, 230.0, casts=5)
    two_stars(w)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(1.0)
    assert steps_of(w, m, 5.0) == [] and len(told(w, "kill")) == 1


def test_two_casts_in_the_air_at_one_mob_tell_each_its_own():
    """The second one's step is what is left after both; of a second that kills only the first is told."""
    for casts, shown in ((14, [9, 4]), (9, [4])):
        w = world(seed=3)
        m = still(w, 230.0, casts=casts)
        two_stars(w)
        w.now = w.now._replace(swing=0.3)
        w.key(1.0, "attack", True), w.key(1.05, "attack", False)
        w.key(1.31, "attack", True), w.key(1.35, "attack", False)
        w.run(1.31 + w.lag + 0.01)
        assert len(told(w, "target")) == 2 and not told(w, "star")
        assert [left for _, left in steps_of(w, m, 5.0)] == shown


def test_a_cast_whose_stars_all_miss_shows_no_meter():
    w = world(seed=1)
    m = still(w, 150.0, casts=9)
    w.sheet.blows = lambda kind, star, r: ((None, False), (None, False))
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    assert steps_of(w, m, 3.0) == [] and len(told(w, "star")) == 2


# ---- the same seed, the same run (gate (c)) ---------------------------------------------------------------------------------
def hand(w, seed, seconds, read=None):
    """Keys drawn by `seed` alone, whoever plays; `read`: the state read this many times a second."""
    r, down, t, n = random.Random(seed), set(), 0.0, 0
    roles = ["left", "right", "left", "right", "up", "down", "jump", "attack", "attack", "attack", "hp", "mp", *(f"buff:{b}" for b in w.sheet.buffs)]
    while True:
        t += r.expovariate(6.0)
        if t > seconds:
            break
        k = r.choice(roles)
        while read and (n + 1) / read <= t:
            n += 1
            w.run(n / read)
            w.state()
        w.key(t, k, k not in down)
        down ^= {k}
    while read and (n + 1) / read <= seconds:
        n += 1
        w.run(n / read)
        w.state()
    w.run(seconds)
    return w


def digest(w) -> str:
    return hashlib.sha256(json.dumps([row(e) for e in w.events]).encode()).hexdigest()


@functools.lru_cache(None)
def once(map_id, seed, on):
    return digest(hand(world(map_id, seed=seed, mobs=Mobs(hop=on)), seed, 60.0))


@pytest.mark.parametrize("on", [False, True])
@pytest.mark.parametrize("map_id", [HG2, LINE1, ANT4, FLYERS, SWAMP2])
def test_the_same_seed_gives_the_same_run_however_often_it_is_read(map_id, on):
    for seed in (1, 2):
        w = world(map_id, seed=99, mobs=Mobs(hop=on))
        for read in (None, 60, 30, 47.3):
            assert digest(hand(w.reset(seed), seed, 60.0, read)) == once(map_id, seed, on), read
    assert once(map_id, 1, on) != once(map_id, 2, on)


def test_two_worlds_side_by_side_do_not_touch_each_other():
    a, b = world(ANT4, seed=1), world(ANT4, seed=2, mobs=Mobs(Factors(speed=2.0)))
    for i in range(1, 60):
        a.run(float(i)), b.run(float(i))
    c = world(ANT4, seed=1)
    c.run(59.0)
    assert a.events == c.events != b.events


def test_the_same_seed_gives_the_same_run_in_another_process():
    code = "import sys; sys.path[:0] = ['tests']; import test_sim_world as T; print(T.once(T.HG2, 1, False), T.once(T.FLYERS, 2, True))"
    import os
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO, env={**os.environ, "PYTHONHASHSEED": "11"})
    assert r.stdout.split() == [once(HG2, 1, False), once(FLYERS, 2, True)], r.stderr


def test_what_is_read_between_two_steps_is_where_our_body_will_be():
    a, b = world(fill=0), world(fill=0)
    for w in (a, b):
        w.key(0.301, "right", True), w.key(0.402, "jump", True)
    a.run(0.7071)
    b.body.run(0.7071)
    q = a.us()
    assert q.place == "air" and (q.x, q.y) == pytest.approx((b.body.x, b.body.y)) and a.body.t < 0.7071


# ---- what a picture needs told (PLAN-simulator step 2) ----------------------------------------------------------------------
def test_everything_that_holds_our_body_is_told_when_it_begins():
    """A throw, a buff's action: what, how long, which way, which cast."""
    w = world(LINE1, "Beeperz", fill=0)
    w.key(0.5, "left", True), w.key(0.55, "left", False), w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.key(2.0, "buff:Haste", True)
    w.run(3.5)
    a, b = told(w, "act")
    assert (a.t, a.name, a.facing, a.cast) == (1.0, "throw", -1, 1) and a.until == pytest.approx(1.0 + w.now.swing)
    assert (b.t, b.name, b.cast) == (2.0, "Haste", 0) and b.until - b.t == pytest.approx(w.sheet.buffs["Haste"].action_s)


def test_the_stars_leave_our_hand_where_we_are_then_and_fly_to_their_moments():
    w = world(seed=1)
    m = still(w, 150.0, casts=9)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(3.0)
    (g,), (r,) = told(w, "target"), told(w, "release")
    assert (r.cast, r.mob, r.distance, r.lands, r.facing) == (g.cast, m.id, g.distance, g.lands, 1)
    assert r.t == pytest.approx(1.0 + w.lag + R.star_leaves(w.now.swing, w.sheet.flight)) and r.t < r.lands[0]
    assert (r.x, r.y) == (w.body.x, w.body.y)
    w.mobs, w.live = {}, 0
    w.key(4.0, "right", True), w.key(4.2, "attack", True), w.key(4.25, "attack", False)
    w.run(4.2 + w.lag + R.star_leaves(w.now.swing, w.sheet.flight) + w.step)
    r = told(w, "release")[-1]                                          # nobody there: to the band's end
    assert r.mob is None and r.distance == w.now.band[1] and r.x > told(w, "cast")[-1].x and len(r.lands) == len(g.lands)


def test_a_star_and_a_touch_say_where():
    w = world(seed=1)
    m = still(w, 150.0)
    w.key(1.0, "attack", True), w.key(1.05, "attack", False)
    w.run(1.9)
    s, s2 = told(w, "star")
    assert (s.x, s.y) == pytest.approx((w.body.x + 150.0, m.floor.y(w.body.x + 150.0))) and (s2.x - s.x, s2.y) == pytest.approx((W.KNOCK * R.STAR2_S, s.y))      # (it slides back)
    n = len(told(w, "touch"))
    m.x, m.since, m.v, m.phase, m.until, m.follows, w._near_at, w.safe_until = w.body.x, w.t, 0.0, W.WALK, 1e9, False, 0.0, 0.0
    w.run(1.95)
    e = told(w, "touch")[n]
    assert (e.x, e.y) == pytest.approx((w.body.x, w.body.y), abs=30)


def test_a_mob_tells_what_it_does_since_when_and_which_way_it_looks(monkeypatch):
    monkeypatch.setattr(R, "WRONG_WAY", 0.0)
    """`since` is the beginning of a walk however often it turns; a hit mob looks the way it did; a standing one the way it walked."""
    w, seen = world(LINE1, seed=3, mobs=Mobs(hop=True)), {}
    does = set()
    for i in range(1, 60 * 60):
        w.run(i / 60)
        for m in w.state().mobs:
            does.add(m.does)
            was = seen.get(m.id)
            if m.does in ("walk", "hop"):
                assert m.v == 0.0 or m.facing == (1 if m.v > 0 else -1)
            elif was:
                assert m.facing == was.facing
            if was and was.does == m.does:
                assert m.since == was.since
            elif was:
                assert w.t - 1 / 60 - 1e-6 <= m.since <= w.t + 1e-6
            seen[m.id] = m
    assert does == {"stand", "walk", "hop"}
    for dx in (150.0, -150.0):
        m = still(w, dx)
        w._comers = []
        m.facing = -1 if dx > 0 else 1                                  # looking at us: thrown back it does not turn
        at = w.t
        star(w, m)
        q = w.state().mobs[0]
        assert (q.does, q.since, q.facing) == ("hit", at, -1 if dx > 0 else 1)
        m.facing = -m.facing                                            # (looking away: coming it turns)
        w.run(at + 0.7)
        q = w.state().mobs[0]
        assert q.does == "walk" and at + R.HELD_S <= q.since < at + 0.7 and q.facing == (-1 if dx > 0 else 1)
    m.hp = 1
    star(w, m)
    assert (w.state().mobs[0].does, w.state().mobs[0].since) == ("die", w.t)


def test_our_body_tells_what_it_does_and_since_when():
    w, seen = world(LINE1, "Beeperz", fill=0), []
    keys = [(0.5, "right", True), (1.5, "right", False), (2.0, "down", True), (2.5, "down", False), (3.0, "jump", True), (3.1, "jump", False)]
    for i in range(1, 60 * 5):
        while keys and keys[0][0] <= i / 60:
            w.key(*keys.pop(0))
        w.run(i / 60)
        u = w.us()
        if not seen or seen[-1][0] != u.does:
            seen.append((u.does, u.since))
        else:
            assert u.since == seen[-1][1]
    assert [d for d, _ in seen] == ["stand", "walk", "stand", "prone", "stand", "air", "stand"]
    assert [s for _, s in seen] == pytest.approx([0.0, 0.5, 1.5, 2.0, 2.5, 3.0 + w.lag, 3.0 + w.lag + 0.563], abs=0.1)
    r = next(q for q in w.map.terrain.ropes)
    w.body.put(ROPE, r.x, (r.top + r.bottom) / 2, node=-1 - w.map.terrain.ropes.index(r))
    w._copy = None
    assert w.us().does == "rope"


def test_the_sheets_cooldowns_and_the_last_hit_on_us_are_told():
    w = world(HG2)
    w.key(1.0, "buff:Nimble Feet", True)
    w.run(2.0)
    assert w.us().ready == {"Nimble Feet": 1.0 + w.sheet.buffs["Nimble Feet"].cooldown_s} and w.us().hurt_at == -math.inf
    while not any(e.hit for e in told(w, "touch")):
        w.run(w.t + 1.0)
    assert w.us().hurt_at == [e.t for e in told(w, "touch") if e.hit][-1]


# ---- a death in the window (the user, 2026-12-26: "the character starts again on the first floor") ---------------------------
def dead(again):
    w = world(LINE1, "Beeperz", again_s=again)
    m = still(w, 0.0)
    w.hp = 1
    w.key(0.0, "right", True)
    w._touch_luck = Luck(1).of("x")
    w._touch_luck.random = lambda: 0.0
    w.run(0.2)
    assert told(w, "death") and w.hp == 0
    return w, m


def test_a_death_is_the_end_he_lies_there_with_no_buff_and_nothing_touches_him():
    """The user, 2026-12-26; the buffs: v83 (Character.java playerDead)."""
    w = world(LINE1, "Beeperz", fill=1)
    w.key(0.0, "buff:Haste", True)
    w.run(1.0)
    m, fast = still(w, 5000.0), w.now.walk
    assert "Haste" in w.running
    w.hp, w.sheet.touch = 1, lambda kind, r: 5
    w.key(1.0, "right", True)
    w._touch(w.t, m)
    (d,) = told(w, "death")
    assert w.us().dead == d.t and w.hp == 0 and not w.down and not w.running and w.now.walk < fast and told(w, "buff")[-1].until is None
    m.x, m.since, m.v, m.phase, m.until, m.follows, w._near_at = w.body.x, w.t, 0.0, W.WALK, 1e9, False, 0.0
    w.key(2.0, "attack", True)
    w.run(200.0)
    assert len(told(w, "touch")) == 1 and not told(w, "back") and w.hp == 0 and not told(w, "cast") and w.us().dead == d.t


def test_with_again_he_lies_there_and_starts_again_on_the_first_floor_with_everything_full():
    w, m = dead(5.0)
    (d,) = told(w, "death")
    assert w.us().dead == d.t and not w.down
    w.mp = 5
    m.x, m.since, m.v, m.phase, m.until, m.follows, w._near_at = w.body.x, w.t, 0.0, W.WALK, 1e9, False, 0.0              # a mob stands on him
    w.key(1.0, "attack", True), w.key(1.1, "buff:Haste", True), w.key(1.2, "hp", True), w.key(1.3, "right", True)      # no key does anything
    w.run(d.t + 4.9)
    assert len(told(w, "touch")) == 1 and not told(w, "act") and w.hp == 0 and set(w.potions.values()) == {200}
    w.key(w.t, "right", False)
    w.run(d.t + 5.1)
    (b,) = told(w, "back")
    u, f = w.us(), w.map.terrain.floors[w.start]
    assert b.t == pytest.approx(d.t + 5.0) and u.dead == math.inf and (u.hp, u.mp) == (u.hp_max, u.mp_max)
    assert (u.x, u.floor, u.place) == ((f.left + f.right) / 2, w.start, "stand")
    w.key(w.t + 0.1, "attack", True)
    assert told(w, "act")
    assert Settings.from_dict(w.settings.to_dict()) == w.settings and w.settings.again_s == 5.0


# ---- ... and what he had begun before it --------------------------------------------------------------------------------------
def alone(again, profile="Beeperz", map_id=LINE1, dx=5000.0, **kw):
    """Him and one mob, `dx` px away; nothing of a pet's."""
    w = world(map_id, profile, fill=1, again_s=again, **kw)
    m = still(w, dx)
    w.sheet.pet = {}
    return w, m


def killed(w, m, t):
    """At t it takes all the HP he has; -> when he starts again."""
    w.run(t)
    w.sheet.touch = lambda kind, r: w.hp
    w._touch(w.t, m)
    assert told(w, "death")[-1].t == w.t and w.hp == 0
    w.sheet.touch = lambda kind, r: None
    return w.t + w.settings.again_s


def test_recovery_ends_with_him():
    """docs/game_rules.md I: v83 stops its beat with the buff. Two of its six are given, none after he has started again within its 30 s; cast again it gives its own six and no more."""
    w, m = alone(5.0, "JenkinsJob2", HG2)
    tens = lambda t0: [round(e.t - t0, 2) for e in told(w, "recover") if e.hp == 12 and e.t > t0]
    w.hp = 100
    w.key(1.0, "buff:Recovery", True), w.key(1.1, "buff:Recovery", False)
    back = killed(w, m, 13.0)
    assert tens(1.0) == [5.0, 10.0]
    w.run(back + 0.1)
    w.hp = 100
    w.run(40.9)
    assert told(w, "back") and tens(back) == [] and w.hp == 120                              # (10 HP twice: he stands still)
    w._ready.clear()
    w.key(41.0, "buff:Recovery", True)
    w.run(80.0)
    assert tens(41.0) == [5.0, 10.0, 15.0, 20.0, 25.0, 30.0]


def test_recovery_cast_just_before_a_death_gives_nothing_after_a_quick_start():
    w, m = alone(0.05, "JenkinsJob2", HG2)
    w.key(1.0, "buff:Recovery", True), w.key(1.1, "buff:Recovery", False)
    back = killed(w, m, 1.5)
    assert told(w, "buff")
    w.run(back + 0.1)
    w.hp = 100
    w.run(10.0)
    assert w.hp == 100 and not told(w, "recover")


@pytest.mark.parametrize("role", ["hp", "mp"])
def test_a_potion_whose_key_came_before_a_death_gives_nothing_after_it(role):
    """I: the dead drink nothing, and the step comes 0.5 s after the key. One he asks for when he has started again gives all it has."""
    w, m = alone(0.05)
    w.key(1.0, role, True), w.key(1.05, role, False)
    back = killed(w, m, 1.3)
    w.run(back + 0.05)
    w.hp = w.mp = 20
    w.key(1.45, role, True)
    w.run(1.9)
    assert not told(w, "drink") and (w.hp, w.mp) == (20, 20)
    w.run(2.0)
    (d,) = told(w, "drink")
    q = w.sheet.potions[role]
    assert d.t == pytest.approx(1.45 + R.DRINK_S) and (w.hp, w.mp) == (20 + q.hp, 20 + q.mp)


def test_a_throw_the_game_had_taken_flies_on_and_takes_no_mp_after_a_death():
    """I: its star is in the air and does what was settled at its key; its MP step finds him dead since."""
    w, m = alone(0.05, dx=150.0)
    w._pays = lambda t, key_t: t + 0.2
    w.key(1.0, "attack", True), w.key(1.02, "attack", False)
    w.run(1.0 + w.lag + 0.05)
    (q,) = told(w, "target")
    back = killed(w, m, w.t)
    assert back < q.t + 0.2 < q.lands[0]
    w.run(q.lands[-1] + 0.05)
    assert w.mp == w.mp_max and [e.mob for e in told(w, "star")] == [m.id] * len(q.lands) and m.hp == m.hp_max - 1


@pytest.mark.parametrize("again", [None, 0.005])
def test_a_throw_whose_key_the_game_had_not_taken_is_none_after_a_death(again):
    """I: v83's server refuses a dead man's attack: no mob is hit and no MP are gone (nor a star, here)."""
    w, m = alone(again, dx=150.0)
    stars = w.stars_left()
    assert w.lag > 0.02
    w.key(1.0, "attack", True), w.key(1.005, "attack", False)
    w.run(1.01)
    w.sheet.touch = lambda kind, r: w.hp
    w._touch(w.t, m)
    mp = w.mp
    w.run(3.0)
    assert told(w, "cast") and told(w, "death") and bool(told(w, "back")) == (again is not None)
    assert not told(w, "target") and not told(w, "star") and w.stars_left() == stars and w.mp in (mp, w.mp_max) and m.hp == m.hp_max


@pytest.mark.parametrize("use", ["hp", "mp"])
def test_the_pet_does_not_look_for_what_came_before_a_death(use):
    """I: the look after the touch that killed him, and after a throw before it. (He has started again when it comes, and is under its share.)"""
    w = world(LINE1, "Beeperz", fill=1, again_s=0.05)
    m = still(w, 5000.0)
    assert set(w.sheet.pet) == {"hp", "mp"}
    if use == "mp":
        w.key(1.0, "attack", True), w.key(1.02, "attack", False)
    back = killed(w, m, 1.0 + w.lag + 0.05)
    w.run(back + 0.05)
    w.hp, w.mp = (20, w.mp_max) if use == "hp" else (w.hp_max, 20)
    had = w.hp, w.mp
    w.run(2.0)
    assert not told(w, "drink") and (w.hp, w.mp) == had


def test_he_stands_still_anew_when_he_starts_again_and_the_beat_of_the_mp_goes_on():
    """I: 10 HP every 10 s of standing still: of this stand, not of the one he died in."""
    w, m = alone(5.0)
    back = killed(w, m, 8.0)
    w.run(back + 0.01)
    w.hp = w.mp = 100
    w.run(back + 25.0)
    q = told(w, "recover")
    assert [round(e.t - back, 2) for e in q if e.hp] == [10.0, 20.0]
    first = alone(None)[0]
    first.mp = 0
    first.run(back + 25.0)
    beats = [e.t for e in told(first, "recover") if e.mp]
    assert [e.t for e in q if e.mp] == pytest.approx([t for t in beats if t > back])


# ---- what comes back by itself ----------------------------------------------------------------------------------------------
def test_3_mp_come_back_every_10_s_whatever_we_do():
    """docs/game_rules.md I: 1,701 beats of 10.02 s."""
    starts = set()
    for seed in range(1, 6):
        w = world(seed=seed, fill=0)
        w.mp = 100
        w.key(1.0, "right", True)
        w.run(60.0)
        e = [x for x in told(w, "recover") if x.mp]
        assert all(x.mp == 3 for x in e) and w.mp == 100 + 3 * len(e) and len(e) in (5, 6)
        assert [b.t - a.t for a, b in zip(e, e[1:])] == pytest.approx([10.02] * (len(e) - 1))
        starts.add(round(e[0].t, 1))
    assert len(starts) > 3 and max(starts) <= 10.1
    w = world(fill=0)
    w.mp = w.mp_max - 2
    w.run(25.0)
    assert [x.mp for x in told(w, "recover")] == [2] and w.mp == w.mp_max                    # never more than we hold


def test_10_hp_come_back_every_10_s_of_standing_still():
    """I: on the ground, neither walking nor throwing; nothing on a rope (0 in 1,505 s)."""
    def back(w):
        return [round(e.t, 2) for e in told(w, "recover") if e.hp]
    w = world(fill=0)
    w.hp = 100
    w.run(35.0)
    assert back(w) == [10.0, 20.0, 30.0] and w.hp == 130
    w = world(fill=0)
    w.hp = 100
    w.key(8.0, "right", True), w.key(8.5, "right", False)                                    # a walk begins it anew ...
    w.run(20.0)
    assert len(back(w)) == 1 and 18.5 <= back(w)[0] < 18.8
    w = world(fill=0)
    w.hp = 100
    w.key(9.0, "attack", True), w.key(9.1, "attack", False)                                  # ... and a throw, from its swing's end
    w.run(25.0)
    assert back(w) == [pytest.approx(9.0 + w.now.swing + 10.0, abs=0.01)]
    w = world(fill=0)
    w.hp = 100
    w.key(1.0, "right", True)                                                                # (walking on against the map's end he stands nowhere still)
    w.run(9.0)
    assert not back(w)
    r = w.map.terrain.ropes[0]
    w = world(fill=0)
    w.hp = 100
    w.body.put(ROPE, r.x, (r.top + r.bottom) / 2, node=-1)
    w.run(40.0)
    assert not back(w)


def test_a_hit_begins_the_standing_still_anew_and_the_dead_get_nothing_back():
    w = world(fill=1, seed=1)
    m = simple(w, touch=5) and still(w, 5000.0)
    w.sheet.touch = lambda kind, r: 5
    w.hp = 100
    w.run(8.0)
    w._touch(8.0, m)
    w.run(17.9)
    assert not [e for e in told(w, "recover") if e.hp]
    w.run(19.5)
    assert len([e for e in told(w, "recover") if e.hp]) == 1
    w = world(fill=0, again_s=30.0)
    w.hp, w.mp = 100, 0
    w._die(0.0)
    w.run(25.0)
    assert not told(w, "recover")


def test_the_skill_recovery_gives_72_hp_in_30_s():
    """The client's own text for level 3; every 5 s as in v83."""
    w = world(HG2, "JenkinsJob2", fill=0)
    assert w.sheet.buffs["Recovery"].heals == 12 and w.sheet.buffs["Nimble Feet"].heals == 0
    w.hp = 100
    w.key(1.0, "buff:Recovery", True), w.key(1.1, "buff:Recovery", False)
    w.key(1.6, "right", True)
    w.run(40.0)
    e = [x for x in told(w, "recover") if x.hp == 12]
    assert sum(x.hp for x in e) == 72
    assert [b.t - a.t for a, b in zip(e, e[1:])] == pytest.approx([5.0] * 5)


# ---- Dark Sight -------------------------------------------------------------------------------------------------------------
def test_dark_sight_hides_us_until_its_key_again_or_our_first_throw():
    """docs/game_rules.md L: its MP 0.17-0.31 s after the key, slower by its Speed, no touch, no end of its own."""
    w = world(LINE1, "Beeperz", fill=0)
    name, q = w.sheet.hide
    walk, mp = w.now.walk, w.mp
    assert name == "Dark Sight" and q.mp == 43
    w.key(1.0, "hide", True), w.key(1.05, "hide", False)
    w.run(1.16)
    assert not w.hidden and w.mp == mp
    w.run(1.32)
    (b,) = [e for e in told(w, "buff")]
    assert w.hidden and w.mp == mp - 43 and 1.17 <= b.t <= 1.31 and b.until == math.inf
    assert 0.85 * walk < w.now.walk < 0.92 * walk                                            # Speed 100 - 13, by the facts' own rule
    w._birth((w.body.x, w.body.y, next(iter(w.kinds)), w.node), 0.0)
    m = still(w, 0.0)
    w.sheet.touch = lambda kind, r: 5
    w.run(60.0)
    assert not told(w, "touch") and w.hidden
    w.key(60.0, "hide", True)                                                                # the toggle
    assert not w.hidden and w.now.walk == walk and told(w, "buff")[-1].until is None and w.mp >= mp - 43
    w.run(60.1)
    assert len(told(w, "touch")) == 1
    w.key(62.0, "hide", False), w.key(62.5, "hide", True)
    w.run(63.5)
    assert w.hidden
    w.key(64.0, "attack", True)                                                              # a throw ends it, and flies
    assert not w.hidden and told(w, "cast")


def test_dark_sight_on_a_rope_not_in_the_air_nor_without_its_mp():
    for where, mp, ok in (("rope", 500, True), ("air", 500, False), ("stand", 42, False), ("stand", 43, True)):
        w = world(LINE1, "Beeperz", fill=0)
        r = w.map.terrain.ropes[0]
        if where == "rope":
            w.body.put(ROPE, r.x, (r.top + r.bottom) / 2, node=-1)
        elif where == "air":
            w.body.put(AIR, w.body.x, w.body.y - 200.0)
        w.mp = mp
        w.key(0.01, "hide", True)
        w.run(0.4)
        assert w.hidden == ok, where
    w = world(HG2, "Neuralz", fill=0)                                                        # he has none
    assert w.sheet.hide is None
    w.key(0.1, "hide", True)
    w.run(1.0)
    assert not w.hidden


def test_dark_sight_and_a_throw_off_a_rope_pay_no_mp_he_does_not_have():
    """L: on a rope its key holds nobody. He jumps off and throws before its MP step: the one that comes second finds them gone, pays nothing, and it is no Dark Sight then; a throw flies."""
    first = set()
    for seed in range(1, 21):
        w = simple(world(LINE1, "Beeperz", fill=0, seed=seed))
        r, w.sheet.pet = w.map.terrain.ropes[0], {}
        w.body.put(ROPE, r.x, (r.top + r.bottom) / 2, node=-1)
        w.mp = 43
        w.key(0.01, "hide", True), w.key(0.02, "right", True), w.key(0.03, "jump", True)
        w.run(0.12)
        assert w.body.mode == AIR
        w.key(0.13, "attack", True), w.key(0.14, "attack", False)
        w.run(0.6)
        mp = w.mp - sum(e.mp for e in told(w, "recover"))
        assert told(w, "cast") and (mp, w.hidden, len(told(w, "buff"))) in ((0, True, 1), (43 - w.sheet.cost, False, 0)), seed
        first.add(w.hidden)
    assert first == {True, False}


# ---- points with a time of their own, kinds that cannot walk -----------------------------------------------------------------
PIG_BEACH, KING_CLANG = 10000021, 700010


def test_a_point_with_a_time_of_its_own_gives_its_mob_when_that_is_over():
    """docs/game_rules.md E1: death + its seconds, at the map's next look; beside the fill. Under 0: once only."""
    m = W.map_of(PIG_BEACH)
    assert [m.graph.spawn_time[i] for i in range(len(m.graph.spawn_time)) if m.graph.spawn_time[i]] and set(m.timed.values()) == {3600}
    late = []
    for seed in range(1, 9):
        w = world(PIG_BEACH, seed=seed, fill=5)
        w.safe_until = 1e9
        w.timed = {i: 60 for i in w.timed}
        (i,), own = w.timed, [q for q in w.mobs.values() if q.point is not None]
        assert len(own) == 1 and w.live == 5 and len(w.mobs) == 6 and own[0].kind.id == m.points[i][2]
        w.run(1.0)
        own[0].hp = 1
        star(w, own[0])
        assert w.live == 5 and told(w, "kill")
        w.run(1.0 + 59.9)
        assert not [q for q in w.mobs.values() if q.point is not None]
        w.run(1.0 + 60 + R.ROUND_S + 0.1)
        (new,) = [q for q in w.mobs.values() if q.point is not None]
        late.append(new.born - 61.0)
        assert (new.x, new.kind.id) == (pytest.approx(m.points[i][0], abs=200), m.points[i][2]) and w.live <= 5
    assert min(late) >= 0 and max(late) <= R.ROUND_S and max(late) - min(late) > 2
    w = world(PIG_BEACH, fill=5)
    w.timed = {i: -1 for i in w.timed}
    q = next(q for q in w.mobs.values() if q.point is not None)
    q.hp = 1
    star(w, q)
    w.run(200.0)
    assert not [q for q in w.mobs.values() if q.point is not None]
    assert not any(W.map_of(i).timed for i in (HG2, LINE1, ANT4))


def test_a_kind_with_no_picture_of_walking_stands_and_is_not_thrown_back():
    """C2, D1."""
    f = json.loads((W.ASSETS / "mobs" / str(KING_CLANG) / "mob.json").read_text(encoding="utf-8"))
    k = W.Kind(KING_CLANG, f, Factors(speed=2.0), True)
    k.pushed = 0
    assert k.v == 0 and W.Kind(6, json.loads((W.ASSETS / "mobs" / "6" / "mob.json").read_text(encoding="utf-8")), Factors(), True).v > 0
    w = world(seed=1)
    m = still(w, 150.0)
    x, m.kind, m.way, m.until, m.walk_until, w.safe_until = m.x, k, None, 0.0, 0.0, 1e9
    seen = set()
    for i in range(1, 900):
        w.run(i / 30)
        assert w.x(m, w.t) == x
        seen.add(w.state().mobs[0].does)
    assert seen == {"stand"}
    star(w, m)
    w.run(w.t + 0.3)
    assert w.x(m, w.t) == x and w.state().mobs[0].state == "hit" and not m.follows
    w.run(w.t + 3.0)
    assert w.x(m, w.t) == x and w.state().mobs[0].does == "stand"


# ---- a level-up -------------------------------------------------------------------------------------------------------------
def test_the_exp_to_the_next_level_is_meowdbs_table():
    """docs/meowdb.md 8."""
    seen = {1: 15, 5: 135, 6: 372, 14: 5460, 15: 7050, 34: 155540, 35: 174216, 50: 709716, 51: 748608, 55: 926689, 70: 2062925, 89: 5684790, 90: 11938059, 99: 9482161548}
    assert {k: R.exp_to_next(k) for k in seen} == seen


def test_a_level_up_fills_hp_and_mp_and_makes_us_the_character_of_that_level():
    """docs/game_rules.md G, I: REF at 3,509.9 s, 587 -> 1232 HP, 425 -> 1021 MP."""
    w = World(Settings(LINE1, Character("recorded/Beeperz-2026-12-27", {"level": 33}, exp=R.exp_to_next(33) - 20), seed=1))
    was = w.sheet.stats
    m = still(w, 150.0, casts=1)
    m.hp = 1
    w.sheet = w.first                                                                    # (`still` gave him a copy with other blows)
    assert (w.level, w.hp_max, w.mp_max) == (33, 1210, 1004)
    w.hp, w.mp = 587, 425
    star(w, m)
    (e,) = told(w, "level")
    assert e.level == w.level == w.us().level == 34 and (w.hp, w.hp_max, w.mp, w.mp_max) == (1232, 1232, 1021, 1021)
    assert w.into == m.kind.exp - 20 and w.exp == m.kind.exp and w.sheet.stats.luk == was.luk + 5 and w.sheet.stats.dex == was.dex
    assert w.now == w.sheet.now(w.running)
    w.reset(1)
    assert (w.level, w.hp_max, w.into) == (33, 1210, R.exp_to_next(33) - 20) and w.sheet is w.first


def test_a_big_kill_is_several_levels_and_points_given_by_hand_stay():
    w = World(Settings(LINE1, Character("recorded/Beeperz-2026-12-27", {"points": {"str": 4, "dex": 60, "int": 4, "luk": 122}}, exp=5), seed=1))
    w._gains(1.0, R.exp_to_next(34) + R.exp_to_next(35))
    assert [e.level for e in told(w, "level")] == [35, 36] and w.into == 5
    assert tuple(w.sheet.prof.points) == (4, 60, 4, 132)
    w = World(Settings(LINE1, Character("Beeperz", {"level": 100})))
    w._gains(1.0, 10 ** 12)
    assert w.level == 100 and not told(w, "level")


# ---- a hit too weak to throw it back ----------------------------------------------------------------------------------------
def test_a_hit_under_a_kinds_pushed_does_not_throw_it_back_but_it_follows():
    """docs/game_rules.md D1: JenkinsJob2's Dark Stumps (25), 0 of 29 against 115 of 119."""
    dark = next(iter(k for k in world(PERION, "JenkinsJob2").kinds.values() if k.id == 11))
    assert dark.pushed == 25
    for numbers, at in (((24, 24), None), ((25, 1), 0), ((24, 25), 1)):
        w = world(PERION, "JenkinsJob2", seed=1, mobs=Mobs(hop=False))
        m = still(w, 200.0, casts=999)
        m.kind, w.safe_until = dark, 1e9
        w.sheet.blows = lambda kind, star, r, numbers=numbers: tuple((n, False) for n in numbers)
        w.key(1.0, "attack", True), w.key(1.05, "attack", False)
        w.run(1.4)
        x = w.x(m, w.t)
        w.run(3.0)
        (h,), g = told(w, "hit"), told(w, "target")[0]
        assert h.t == g.lands[0] and m.hp == 999 - sum(numbers) and m.follows and m.phase == W.COME
        w2 = world(PERION, "JenkinsJob2", seed=1, mobs=Mobs(hop=False))
        m2 = still(w2, 200.0, casts=999)
        m2.kind, w2.safe_until = dark, 1e9
        w2.sheet.blows = w.sheet.blows
        w2.key(1.0, "attack", True), w2.key(1.05, "attack", False)
        held = []
        for i in range(400):
            w2.run(1.4 + i / 200)
            held += [w2.t] if w2.state().mobs[0].state == "hit" else []
        assert bool(held) == (at is not None) and (at is None or held[0] == pytest.approx(g.lands[at], abs=0.011))
        assert abs(w2.x(m2, w2.t) - x) > 20 or at is not None                                       # (it walks after us)


def test_a_weak_hit_in_a_hop_or_while_it_follows_changes_nothing_of_its_way():
    w = world(HG2, seed=2)
    m = still(w, 200.0, casts=99)
    w.safe_until, m.kind = 1e9, next(k for k in w.kinds.values() if k.hops)
    keep, m.kind.pushed = m.kind.pushed, 50
    m.phase, m.until, m.since = W.HOP, R.HOP_S, 0.0
    w.run(0.2)
    star(w, m)
    assert m.phase == W.HOP and m.follows and m.hit_at == w.t
    w.run(3.0)
    assert m.phase in (W.COME, W.HOP) and m.v
    was = (m.v, m.until, m.may_turn)
    star(w, m)
    assert (m.v, m.until, m.may_turn) == was
    m.kind.pushed = keep
