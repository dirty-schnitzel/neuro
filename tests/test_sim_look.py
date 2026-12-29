"""What a player sees of the simulator's world (neuro/sim/look.py, PLAN-simulator step 3): the game's camera, the late picture, the numbers told later, the hidden name tag, our place by
the tracker."""
import math
import random
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from neuro.config import Config
from neuro.nav.body import AIR, STAND
from neuro.nav.camera import Camera
from neuro.sim import look as L
from neuro.sim import rules as R
from neuro.sim.events import row
from neuro.sim.look import Eye, Look
from neuro.sim.settings import Character, Delays, Settings
from neuro.sim.world import World
from test_sim_world import simple, star, still, told

REPO = Path(__file__).resolve().parents[1]
HG2, LINE1, PERION = 10001011, 10003061, 10004040
KEYS = {"left": "left", "right": "right", "up": "up", "down": "down", "jump": "shift", "attack": "space", "hp": "delete", "mp": "end"}


def world(map_id=HG2, **kw) -> World:
    return World(Settings(map_id, Character("Neuralz"), **kw))


def look(w, **kw) -> Look:
    return Look(Eye(w), KEYS, Config(), **kw)


def before(w, **kw) -> Look:
    """... of a bot whose reader takes the whole name tag or nothing (its config has no `hidden`: the hunts of before 2026-12-27)."""
    c = Config()
    del c.hidden
    return Look(Eye(w), KEYS, c, **kw)


class Hand:
    """Keys pressed at given moments, and the looks a player takes on the way."""

    def __init__(self, w, keys=(), **kw):
        self.k, self.keys, self.n, self.sent = look(w, **kw), list(keys), 0, []

    def on(self, until):
        e = self.k.eye
        while self.keys and self.keys[0][0] <= until:
            t, role, down = self.keys.pop(0)
            self._to(t)
            e.key(t, role, down)
            self.sent.append({"t": t, "key": KEYS[role], "down": down})
        self._to(until)

    def _to(self, t):
        while self.k.due <= t + 1e-9:
            self.k.eye.run(self.k.due)
            self.k.take()
        self.k.eye.run(t)

    def see(self) -> L.Seen:
        t = self.n / 30
        self.n += 1
        self.on(t)
        self.k.arrive(t)
        self.on(t + L.HANDS_S)
        now = [e for e in self.sent if e["t"] <= t - self.k.L]
        self.sent = [e for e in self.sent if e["t"] > t - self.k.L]
        return self.k.tell(t, now)


WALK = [(0.5, "right", True), (1.4, "jump", True), (1.5, "jump", False), (2.6, "right", False), (3.0, "left", True), (4.4, "left", False)]


# ---- the camera -------------------------------------------------------------------------------------------------------------
def test_the_camera_is_the_games_every_30_ms_however_the_world_is_cut():
    a, b, c = (Eye(world(seed=4)) for _ in range(3))
    ref = Camera(c.w.map.graph.bounds)
    ref.run(0.0, c.w.body.x, c.w.body.y)
    k = 0
    for t, role, down in WALK:
        a.key(t, role, down)
        for i in range(1, 38):                                                  # (many small steps on the way)
            b.run(b.t + (t - b.t) * i / 40)
        b.key(t, role, down)
        while (k + 1) * 0.030 <= t + 1e-9:
            k += 1
            c.w.run(k * 0.030)
            ref.run(k * 0.030, c.w.body_now().x, c.w.body_now().y)
        c.w.key(t, role, down)
        assert a.corner() == b.corner() == (ref.x, ref.y)
    assert a.corner()[0] != Eye(world(seed=4)).corner()[0]


def test_after_a_death_the_camera_is_at_the_first_floor_at_once():
    e = Eye(world(again_s=1.0, start=58))
    w = e.w
    e.run(1.0)
    was = e.corner()
    w.body.put(STAND, w.body.x, w.map.terrain.floors[16].y(w.body.x), node=16)
    w._copy = None
    e.run(6.0)
    assert e.corner()[1] > was[1] + 100
    w.hp = 1
    w._die(w._t)
    e.run(7.2)
    assert e.corner() == pytest.approx(was, abs=29)


def test_the_picture_is_the_games_cameras_the_floor_below_is_not_in_it():
    """docs/game_rules.md J. Until 2026-12-24 the simulator drew our feet at 385 px and showed the floor under ours, which the game shows on 2 % of the looks."""
    k = look(world(start=58, fill=0))
    k.eye.run(2.0)
    (x0, y0, x1, y1), (window, *_) = k.view()
    f = k.w.map.terrain.floors
    assert (x1 - x0, y1 - y0) == (1366.0, 700.0) and 490 <= k.w.body.y - y0 <= 548
    middle = lambda n: f[n].y((f[n].left + f[n].right) / 2) - 20                                    # noqa: E731
    assert middle(16) > y1 and y0 < middle(86) < y1
    assert window == (x0, y0, x0 + 215.0, y0 + 195.0)


# ---- the late picture -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("delay", [None, 0.0, 0.080])
def test_a_look_shows_the_world_as_it_was_when_its_picture_was_taken(delay):
    w, twin = (world(seed=3, delays=Delays(picture=delay)) for _ in range(2))
    h, d, keys = Hand(w, WALK), 0.040 if delay is None else delay, list(WALK)
    h.k.covers, h.k.wander = None, 0.0                                          # (every mob found, every picture at its beat: both have tests of their own)
    for n in range(140):
        s, t = h.see(), max(0.0, n / 30 - d)
        while keys and keys[0][0] <= t:
            twin.key(*keys.pop(0))
        twin.run(t)
        q = twin.state()
        assert s.arrival == n / 30 and s.at == (math.floor(q.us.x + 0.5), math.floor(q.us.y + 0.5))
        there = [m for m in q.mobs if L.in_view(math.floor(m.x + 0.5), math.floor(m.y + 0.5) - L.MIDDLE_PX, s.view) and (m.born == 0 or q.t - m.born >= L.BORN_S)]
        seen = [m for m in s.mobs if m.state != "offscreen"]
        assert [(m.id, m.node) for m in seen] == [(m.id, m.node) for m in there] and there
        assert all(a.x == int(a.x) and a.y == int(a.y) and abs(a.x - b.x) < 0.5 + 1e-6 and abs(a.y - b.y) < 0.5 + 1e-6 for a, b in zip(seen, there))                     # (whole px, as the tracker hands them on)
        assert w.t == pytest.approx(n / 30 + L.HANDS_S)                         # (what the world has done since is not told)


def test_the_pictures_moment_wanders_and_what_moves_is_seen_where_it_was_then():
    """THE WANDER: sd 10 ms, 0.95 of it left at the next look; what stands still does not move by it. (The fit is the Swamp hunts'; tools/sim/s7e_check.py holds it against Line 1's and Henesys'.)"""
    k = look(world(seed=3))
    v = [k._wanders() for _ in range(200000)]
    assert statistics.pstdev(v) == pytest.approx(0.010, rel=0.08) and abs(statistics.mean(v)) < 0.0005
    assert sum(a * b for a, b in zip(v, v[1:])) / sum(a * a for a in v) == pytest.approx(0.95, abs=0.005)
    read = {}
    for wander in (0.0, 0.010):
        for walks in (False, True):
            h, vx = Hand(world(LINE1, fill=16), [(0.2 + n, role, down) for n in range(0, 40, 4) for role, at, down in (("right", 0, True), ("right", 1.5, False), ("left", 2, True), ("left", 3.5, False))
                                                 for n in [n + at]] if walks else []), []
            h.k.wander, h.k._new, h.k.w.safe_until = wander, wander * math.sqrt(1 - 0.95 ** 2), 1e9
            for _ in range(1200):
                s = h.see()
                vx.append(abs(s.us["vx"]))
                assert all(m.x == int(m.x) and m.y == int(m.y) for m in s.mobs)
            read[wander, walks] = max(vx)
    assert max(read[0.0, False], read[0.010, False]) < 1e-6 and read[0.0, True] < 153.0 < 157.0 < read[0.010, True] < 185.0
    a = Look(Eye(world(seed=3)), KEYS, Config())
    us = SimpleNamespace(place="air", x=100.4, y=50.0, vx=150.0, vy=-300.0, node=0)
    assert a._where(us, 0.010) == pytest.approx((101.9, 47.0)) and a._where(us, 0.0) == (100.4, 50.0)
    f = a.floors[a.w.start]
    x, y = a._where(SimpleNamespace(place="stand", x=f.right - 0.5, y=f.y(f.right - 0.5), vx=150.0, vy=0.0, node=a.w.start), 0.020)
    assert (x, y) == (f.right, f.y(f.right))                                    # (never off its floor)


@pytest.mark.parametrize("delay, begins", [(None, 0.067), (0.0, 0.027), (0.080, 0.107)])
def test_a_look_is_dated_its_arrival_less_the_cards_lateness_as_the_bot_believes_it(delay, begins):
    h = Hand(world(delays=Delays(picture=delay)), WALK)
    seen = [h.see() for _ in range(100)]
    assert all(s.arrival - s.t == pytest.approx(begins, abs=0.012) for s in seen) and seen[0].t == pytest.approx(-begins)


def test_the_lateness_is_learned_from_our_own_jumps():
    """The picture 20 ms later than the bot was told when it began: L goes there, by the real card/lateness.py."""
    jumps = [(1.0 + 1.507 * i + d, "jump", not d) for i in range(24) for d in (0.0, 0.06)]                  # (anywhere in the game's step of 30 ms)
    w = world(delays=Delays(picture=0.060), fill=0)
    h = Hand(w, sorted(jumps))
    h.k.late.L = h.k.late.L0 = h.k.late.target = h.k.L = 0.067
    for _ in range(38 * 30):
        h.see()
    assert len(h.k.late.values) >= 20 and h.k.stop is None
    assert h.k.L == pytest.approx(0.087, abs=0.008)


# ---- told late --------------------------------------------------------------------------------------------------------------
def test_a_death_is_told_when_the_mob_falls():
    """It falls at the second star (docs/game_rules.md F2); the game's meter shows no step of the cast that kills."""
    w = world()
    k, m = look(w), still(w)
    m.hp, m.hp_max = 1, 3
    star(w, m)
    for t in (0.0, 0.17, 0.19):
        k.eye.run(t)
        k.take()
        a = k.pictures[-1][2][0]
        assert m.phase == 6 and (a.state, a.seen, a.hp) == ("dying", False, None), t


def test_a_mobs_hp_is_what_its_meter_shows_not_what_each_star_leaves():
    """docs/game_rules.md F2. (Until 2026-12-27 each star was told by itself, and the bot took a mob between the two for one that lives.)"""
    w = world(seed=4)
    k, m = look(w), still(w, 150.0, casts=10)
    w.sheet.blows = lambda kind, star, r: ((2, False), (3, False))
    k.eye.key(0.5, "attack", True), k.eye.key(0.55, "attack", False)
    seen = {}
    while w.t < 2.0:
        k.eye.run(w.t + 0.01)
        q, view = w.state().mobs[0], k.view()
        seen.setdefault(k._mob(q, w.t, view).hp, w.t)
    assert list(seen) == [None, 0.5] and 0.5 + w.lag + 0.388 < seen[0.5] < 0.5 + w.lag + 0.615 and m.hp == 5


def test_one_step_in_140_of_a_mobs_meter_is_not_read_until_its_next():
    """(18 of 2,524 casts whose mob was told all through; 7b had 6.2 %, counted too high: docs/game_rules.md F2.)"""
    w = world(seed=4)
    k, m = look(w), still(w, 150.0, casts=99)
    said = {}
    for luck, at in ((0.99, 0.0), (0.001, 1.0), (0.5, 1.5), (0.99, 2.0)):         # (asked once a step, however long it is looked at)
        k.eye.run(at)
        if at != 1.5:
            m.tells.append((at, 90 - 30 * len(m.tells)))
        k.meter_luck.random = lambda luck=luck: luck
        said[at] = [k._mob(w.state().mobs[0], w.t, k.view()).hp for _ in range(3)]
    assert said == {0.0: [pytest.approx(90 / 99)] * 3, 1.0: [pytest.approx(90 / 99)] * 3, 1.5: [pytest.approx(90 / 99)] * 3, 2.0: [pytest.approx(30 / 99)] * 3}
    k, n = look(world(seed=4)), 0
    m = w.state().mobs[0]
    for i in range(40000):
        n += k._mob(m._replace(id=i, meter=50, meter_at=1.0), 2.0, k.view()).hp is None
    assert n / 40000 == pytest.approx(0.007, abs=0.0015)


def test_our_hp_falls_on_the_screen_0_42_s_after_the_hit():
    w = simple(world(), touch=40)
    k, m = look(w), still(w, dx=0.0)
    w._touches(0.0)
    took = w.hp_max - w.hp
    assert took > 0
    for t, told in ((0.0, w.hp_max), (0.41, w.hp_max), (0.43, w.hp_max - took)):
        w.safe_until = 9.0
        k.eye.run(t)
        k.take()
        assert k.pictures[-1][1]["hp"] == [told, w.hp_max] and w.hp == w.hp_max - took


def test_the_pets_potion_shows_in_the_same_picture_as_the_hit():
    """Of 277 drinks 270: the HP number falls by the hit less the potion."""
    w = simple(World(Settings(LINE1, Character("Beeperz"), fill=5)), touch=172)
    k, m = look(w), still(w, dx=0.0)
    m.spared, w.hp = 1e9, 800
    w._touches(0.0)
    assert L.HP_S == R.PET_HP_S and w.hp == 628
    said = []
    for n in range(1, 60):
        w.safe_until = 9.0
        k.eye.run(n / 60)
        k.take()
        said.append(k.pictures[-1][1]["hp"][0])
    assert sorted(set(said)) == [788, 800] and said[:25] == [800] * 25


def test_the_last_hit_takes_no_more_than_there_was():
    w = simple(world(), touch=40)
    k = look(w)
    still(w, dx=0.0)
    w.hp = 3
    w._touches(0.0)
    k.take()
    e = next(e for e in w.events if e.what == "touch")
    assert (w.hp, e.lost) == (0, 3) and e.damage > 3 and k.pictures[-1][1]["hp"][0] == 3


def test_a_new_mob_is_news_0_18_s_after_its_birth_once_and_only_in_view():
    w = world(seed=2)
    h, told, seen_at = Hand(w), [], {}
    while w.t < 40.0:
        if h.n % 45 == 0:                                                       # (a death now and then, so that new ones come)
            m = next(m for m in w.mobs.values() if m.phase != 6)
            m.hp = 1
            star(w, m)
        s = h.see()
        told += [(s.arrival, e) for e in s.news]
        seen_at |= {(s.arrival, m.id): m.seen for m in s.mobs}
    born = {e.mob: e.t for e in w.events if e.what == "birth" and e.t > 0}
    assert len(told) >= 5 and len({e["id"] for _, e in told}) == len(told)
    for t, e in told:
        assert e["ev"] == "mob_new" and 0.22 - 1e-9 <= t - born[e["id"]] < 0.22 + 1 / 30 + 1e-6 and seen_at[t, e["id"]]
    quiet = {i for i, t in born.items() if t < 38.0} - {e["id"] for _, e in told}
    assert quiet and all(not seen_at.get((math.ceil((born[i] + 0.22) * 30 - 1e-6) / 30, i), False) for i in quiet)


# ---- in view ----------------------------------------------------------------------------------------------------------------
def test_a_mob_is_seen_in_the_picture_but_not_under_the_minimap_or_the_bar():
    w = world(fill=1)
    k, m = look(w), next(iter(w.mobs.values()))
    (x0, y0, x1, y1), _ = k.view()

    def state(x, y):
        q = w.state().mobs[0]._replace(x=x, y=y + 20)
        a = k._mob(q, 0.0, k.view())
        return a.state, a.seen
    assert m and state(x0 + 700, y0 + 300) == ("live", True) and state(x0, y0 + 195) == ("live", True) and state(x0 + 215, y0) == ("live", True)
    for x, y in ((x0 - 1, y0 + 300), (x1, y0 + 300), (x0 + 700, y0 - 1), (x0 + 700, y1), (x0 + 214, y0 + 194)):
        assert state(x, y) == ("offscreen", False)


def test_the_hotkeys_show_the_potions_left():
    w = world()
    w.potions = {"hp": 3, "mp": 0}
    k = look(w)
    k.take()
    assert k.pictures[0][1]["slots"] == {"delete": {"kind": "item", "id": 1, "amount": 3}, "end": {"kind": "empty", "id": None, "amount": None}}


# ---- the name tag -----------------------------------------------------------------------------------------------------------
def test_our_tag_is_hidden_where_the_recording_says_and_nowhere_on_a_map_without_one():
    k = before(world(), tag_luck=random.Random(5))
    (cx, cy), (n, u) = max(k.cells.items(), key=lambda kv: kv[1][1] / kv[1][0])
    us, hid = {"x": 60.0 * cx + 30, "y": 60.0 * cy + 30, "place": "stand"}, 0
    assert u / n >= 0.5
    for _ in range(200):
        k.cell, k.hidden = None, 0
        hid += k.tag_hidden(us)
    assert hid > 0.9 * 200 * min(1.0, 1.6 * u / n)
    k.cell, k.hidden = None, 0
    while not k.tag_hidden(us):
        k.cell = None
    assert all(k.tag_hidden(us) for _ in range(300))                            # (for as long as we are in it)
    (cx, cy), (n, u) = min(((c, v) for c, v in k.cells.items()), key=lambda kv: kv[1][1] / kv[1][0])
    us, runs = {"x": 60.0 * cx + 30, "y": 60.0 * cy + 30, "place": "stand"}, []
    for _ in range(400):                                                        # a cell that loses it now and then: for one of the recording's times
        k.cell, k.hidden, k.hides, i = None, 0, False, 0
        while k.tag_hidden(us):
            i += 1
        runs.append(i)
    longest = max(k.seconds) * 30
    assert 0.7 * 1.6 * u / n < sum(i > 1 for i in runs) / 400 < 1.5 * 1.6 * u / n and 0.6 * longest < max(runs) <= longest + 1
    g = before(world(LINE1))
    assert not any(g.tag_hidden({"x": 60.0 * i, "y": 0.0, "place": "air"}) for i in range(600))


def test_in_the_air_the_tag_is_lost_for_a_look_more_often():
    k = before(world(), tag_luck=random.Random(5))
    far = {"x": 1e6, "y": 0.0}
    n = {p: sum(k.tag_hidden({**far, "place": p}) for _ in range(40000)) / 40000 for p in ("air", "stand", "rope")}
    assert n["air"] == pytest.approx(0.010, rel=0.15) and n["stand"] == pytest.approx(0.0026, rel=0.25) and n["rope"] == pytest.approx(0.0026, rel=0.25)


def test_the_reader_of_now_loses_us_seldom_and_where_the_recordings_did():
    """tools/sim/s7b_tag.py: what is seen of the tag and of our body tells our place on 98.4 to 99.7 % of the looks of eight recordings on five maps; a hole is a tenth of a second long."""
    k = look(world(10003111), tag_luck=random.Random(5))                        # The Murky Swamp II
    assert k.cells and look(world(HG2)).cells and look(world(LINE1)).cells and not look(world(PERION)).cells
    (cx, cy), (visits, secs) = max(k.cells.items(), key=lambda kv: len(kv[1][1]) * (kv[1][0] >= 20))
    us, runs = {"x": 60.0 * cx + 30, "y": 60.0 * cy + 30, "place": "stand"}, []
    for _ in range(4000):
        k.cell, i = None, 0
        while k.tag_hidden(us):
            i += 1
        runs.append(i)
    long = [i for i in runs if i > 1]
    assert len(long) / 4000 == pytest.approx(len(secs) / visits, rel=0.25) and max(long) <= max(secs) * 30 + 2 and min(long) >= round(min(secs) * 30)
    far = {"x": 1e6, "y": 0.0}
    n = {p: sum(k.tag_hidden({**far, "place": p}) for _ in range(60000)) / 60000 for p in ("air", "stand", "rope")}
    assert 0.0005 < n["air"] < 0.002 and 0.0005 < n["stand"] < 0.002 and n["rope"] == pytest.approx(n["stand"], abs=0.0006)
    g = look(world(PERION), tag_luck=random.Random(5))                          # a map with no recording
    assert not any(g.tag_hidden({"x": 60.0 * i, "y": 0.0, "place": "air"}) for i in range(600))


def test_a_hidden_tag_leaves_us_where_we_were_seen_last():
    w = world()
    h = Hand(w, WALK)
    seen = []
    for n in range(80):
        h.k.hidden = 99 if n >= 30 else 0
        seen.append(h.see())
    a, b = seen[29], seen[60]
    assert a.at is not None and a.us["seen"] and b.at is None and not b.us["seen"]
    assert (b.us["x"], b.us["y"], b.us["place"], b.us["node"]) == (a.us["x"], a.us["y"], a.us["place"], a.us["node"]) and w.body.x > a.us["x"] + 20


# ---- our place by the tracker -----------------------------------------------------------------------------------------------
def test_our_place_is_the_trackers_from_whole_pixels_and_our_keys():
    w = world(fill=0)
    h, places, facing = Hand(w, WALK), Counter(), []
    for n in range(150):
        s = h.see()
        places[s.us["place"]] += 1
        facing.append(s.us["facing"])
        assert s.us["x"] == round(s.us["x"]) and s.us["y"] == round(s.us["y"])
        if n > 5 and s.us["place"] == "stand":
            assert s.us["node"] == w.start == s.us["from_node"]
    assert 14 <= places["air"] <= 22 and places["stand"] == 150 - places["air"]                    # (one jump)
    first = facing.index(-1)
    assert facing[0] == 1 and (first / 30 - 3.0) == pytest.approx(0.067, abs=0.04)                  # the key's own word, as late as the picture


def test_the_side_we_face_is_the_trackers_belief_from_our_keys():
    """A walk key pressed inside a swing turns us at its end; the tracker says so then, as late as its picture."""
    h = Hand(world(fill=0), [(1.0, "attack", True), (1.05, "attack", False), (1.2, "left", True)])
    seen, truth = [], []
    for _ in range(60):
        seen.append(h.see().us["facing"])
        truth.append(h.k.w.facing)
    a, b = seen.index(-1) / 30, truth.index(-1) / 30
    assert b > 1.6 and b <= a < b + 0.11 and set(seen[:48]) == {1}


# ---- it only looks ----------------------------------------------------------------------------------------------------------
def test_looking_changes_nothing_in_the_world():
    a, b = world(seed=5), world(seed=5)
    h = Hand(a, WALK)
    for _ in range(330):
        h.see()
    for t, role, down in WALK:
        b.key(t, role, down)
    b.run(a.t)
    assert [row(e) for e in a.events] == [row(e) for e in b.events] and (a.body.x, a.body.y) == (b.body.x, b.body.y) and a.body.mode != AIR


def test_the_same_seed_hides_the_same_looks():
    def play(seed):
        h = Hand(world(seed=seed), [(0.2, "right", True)])
        return [(s.at, s.us["seen"], s.us["x"]) for s in (h.see() for _ in range(400))]
    assert play(7) == play(7)


def test_it_loads_no_brain_no_motor_and_nothing_of_a_picture():
    """(track/facts.py takes numbers from brain/moves.py and reach.py: no player.)"""
    code = ("import sys\nfrom neuro.sim.look import Eye, Look\nfrom neuro.sim.settings import Settings, Character\nfrom neuro.sim.world import World\nfrom neuro.config import Config\n"
            "k = Look(Eye(World(Settings(10001011, Character('Neuralz')))), {'jump': 'shift'}, Config())\nk.take()\nk.arrive(0.0)\nk.tell(0.0, [])\nprint('LOADED', *sys.modules)")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 0, r.stderr
    got = set(r.stdout.split("LOADED")[-1].split())
    assert not {"cv2", "torch", "PySide6", "serial"} & got
    assert not [m for m in got if m.startswith(("neuro.brain.utility", "neuro.brain.v", "neuro.motor", "neuro.runtime", "neuro.keyboard", "neuro.leonardo", "neuro.forward", "neuro.sim.draw", "neuro.sim.app"))]
    assert {m for m in got if m.startswith("neuro.card")} == {"neuro.card", "neuro.card.lateness"}


def test_dark_sights_icon_comes_after_its_mp_and_goes_with_it():
    w = World(Settings(10003061, Character("Beeperz"), fill=0))
    k = look(w)
    w.key(1.0, "hide", True), w.key(1.1, "hide", False)
    w.run(3.0)
    w.key(3.0, "hide", True)
    k.eye.run(4.0)
    k.take()
    on = next(e.t for e in w.events if e.what == "buff")
    assert [k.icon(t + k.D) for t in (0.9, on + L.ICON_S - 0.01, on + L.ICON_S + 0.01, 2.99, 3.01)] == [False, False, True, True, False]


# ---- a mob that is there and not told (data/mob_holes.json) ------------------------------------------------------------------
SWAMP2 = 10003111


def swamp(**kw) -> World:
    """... with the mobs hidden that data/mob_holes.json says."""
    return world(SWAMP2, **kw)


def told_mobs(k, x, y, looks, us=(1e6, 1e6), other=None, seen=True, kind=18) -> list:
    """What is told of one mob standing at x, y for so many looks: its Mob, or None."""
    m = L.Mob(7, kind, x, y, 60, "live", seen, None)
    more = [] if other is None else [L.Mob(8, 18, x + other, y, 60, "live", True, None)]
    return [next((q for q in k.covers.of([m, *more], *us) if q.id not in (8,) and q.x == x), None) for _ in range(looks)]


def lost(v) -> float:
    return sum(m is None or not m.seen for m in v) / len(v)


def of_data(q) -> float:
    """The share lost where holes begin so often and last so long."""
    n = sum(max(1, round(30 * s)) for s, _ in q[1])
    return n / (q[0] + n)


def test_a_mob_behind_the_grass_is_told_as_seldom_as_on_the_recordings():
    k = look(swamp())
    cells, us, mob, other = k.covers.kinds[18]                                  # a Jr. Necki
    assert of_data(cells[3, 2]) > 0.6 and of_data(other) < 0.06 < of_data(mob)
    at = lambda cell: (60.0 * cell[0] + 30, 60.0 * cell[1] + 30)                # noqa: E731
    for cell in ((3, 2), (4, 2), (-1, 2)):
        assert lost(told_mobs(k, *at(cell), 40000)) == pytest.approx(of_data(cells[cell]), abs=0.07), cell
    far = 60.0 * 100, -5000.0                                                   # nothing covers it there
    assert lost(told_mobs(k, *far, 60000)) == pytest.approx(of_data(other), abs=0.03)
    assert lost(told_mobs(k, *far, 30000, us=(far[0] + 20, far[1] - 50))) == pytest.approx(of_data(us), abs=0.04)
    assert lost(told_mobs(k, *far, 30000, other=30.0)) == pytest.approx(of_data(mob), abs=0.04)
    assert lost(told_mobs(k, *far, 30000, other=40.0)) == pytest.approx(of_data(other), abs=0.03)
    big = k.covers.kinds[29]                                                    # a Ligator is hidden more seldom
    assert of_data(big[3]) < of_data(other) / 2 and lost(told_mobs(k, *far, 60000, kind=29)) == pytest.approx(of_data(big[3]), abs=0.01)
    assert k.covers.where(L.Mob(7, 999, *far, 60, "live", True, None), 1e6, 1e6, []) is k.covers.kinds[0][3]
    w = world(SWAMP2)
    w.COVERS = False                                                            # (a world that asks for none)
    assert look(w).covers is None
    for m in (HG2, LINE1, PERION):                                              # no recording that says so: every mob of the picture is told
        assert look(world(m)).covers is None


def test_a_mob_not_found_is_remembered_where_it_was_or_forgotten_and_then_a_new_one():
    k = look(swamp())
    c = k.covers
    cells = {(3, 2): [100, [[0.5, None]]], (5, 2): [100, [[0.5, 0.2]]]}
    c.kinds = {18: (cells, [1, []], [1, []], [1, []])}
    r = random.Random(3)
    for cell, forgot in ((3, False), (5, True)):
        c.names.clear(), c.now.clear()
        x, out = 60.0 * cell + 1, []
        for i in range(3000):
            x = 60.0 * cell + 1 + i % 58                                        # (it walks to and fro in the cell)
            out.append((x, c.of([L.Mob(7, 18, x, 140.0, 60, "live", True, 0.5)], 1e6, 1e6)))
        runs, names = [], [7]
        for i, (x, v) in enumerate(out):
            if v and v[0].seen:
                assert v[0].x == x and v[0].state == "live"
                if v[0].id != names[-1]:
                    names.append(v[0].id)
                was = v[0]
            else:
                if i and out[i - 1][1] and out[i - 1][1][0].seen:
                    runs.append(0)
                if v:
                    assert v[0] == was._replace(state="hidden", seen=False)
                    assert not forgot or runs[-1] % 15 < 6
                if runs:
                    runs[-1] += 1
        assert len(runs) > 10 and all(n % 15 == 0 for n in runs[:-1])           # half a second each (or two on end)
        assert (len(names) > 10 and min(names[1:]) >= L.NEW_NAME and len(set(names)) == len(names)) if forgot else names == [7]
    cells[3, 2], n = [1, []], c.n                                             # out of the picture and in again, into a hole at once: remembered where it is now
    c.of([L.Mob(9, 18, 181.0, 140.0, 60, "live", True, None)], 1e6, 1e6)
    c.of([], 1e6, 1e6)
    cells[3, 2] = [1, [[0.5, None]]]
    (m,) = c.of([L.Mob(9, 18, 235.0, 140.0, 60, "live", True, None)], 1e6, 1e6)
    assert (m.x, m.state, c.n) == (235.0, "hidden", n + 3)
    dying = c.of([L.Mob(7, 18, 300.0, 140.0, 60, "dying", False, 0.0)], 1e6, 1e6)
    assert dying[0].state == "dying" and dying[0].id == c.names[7] >= names[-1]            # (its last name, though it may not have been told under it yet)


def a_fall(c, i, kind=29, x=181.0, looks=30) -> list:
    """What is told of a mob's fall, look by look: its state, or None."""
    out = []
    for _ in range(looks):
        v = c.of([L.Mob(i, kind, x, 140.0, 60, "dying", False, 0.0)], 1e6, 1e6)
        out.append(v[0].state if v else None)
    return out


def test_a_mob_that_falls_while_it_is_covered_stays_covered_until_the_hole_ends():
    """Live 31 of 43 Jr. Neckis of the grass that fell unseen were never told again, 17 of 25 on the hunt it was checked on."""
    stands = lambda i, kind: L.Mob(i, kind, 181.0, 140.0, 60, "live", True, 0.5)                                                    # noqa: E731
    for hole, then in (([0.5, None], ["hidden"] * 10 + ["dying"] * 20), ([2.0, None], ["hidden"] * 30), ([2.0, 0.2], ["hidden"] * 1 + [None] * 29), ([0.5, 0.2], ["hidden"] + [None] * 9 + ["dying"] * 20)):
        c = look(swamp()).covers
        c.kinds, c.lost_falls = {29: ({}, [1, []], [1, []], [10 ** 9, []])}, {}
        assert c.of([stands(7, 29)], 1e6, 1e6)[0].state == "live"
        c.kinds[29] = ({}, [1, []], [1, []], [1, [hole]])
        for _ in range(5):                                                      # (it is in the hole for five looks before it falls)
            c.of([stands(7, 29)], 1e6, 1e6)
        assert a_fall(c, 7) == then, hole
    c = look(swamp()).covers
    c.kinds, c.lost_falls = {29: ({}, [1, []], [1, []], [10 ** 9, []])}, {}
    c.of([stands(8, 29)], 1e6, 1e6)
    assert a_fall(c, 8) == ["dying"] * 30                                       # (told until then: so is its fall)


def test_the_fall_of_a_small_kind_is_lost_now_and_then_for_good_and_of_no_other():
    """Jr. Necki 28 of 253 falls (13 of 112 on the hunt it was checked on), about 20 % in the grass and 7.5 % elsewhere; all other kinds 9 of some 2,120. The kind and its shares are data/mob_holes.json's."""
    c = look(swamp()).covers
    assert set(c.lost_falls) == {18}
    grass, bare = 181.0, 60.0 * 500
    assert (3, 2) in c.kinds[18][0]
    c.kinds = {k: ({q: [10 ** 9, []] for q in v[0]}, [1, []], [1, []], [10 ** 9, []]) for k, v in c.kinds.items()}                          # (no holes but the falls')
    i, lost = 0, {}
    for kind, x in ((18, grass), (18, bare), (29, grass)):
        gone = []
        for _ in range(4000):
            i += 1
            c.of([L.Mob(i, kind, x, 140.0, 60, "live", True, 0.5)], 1e6, 1e6)
            v = a_fall(c, i, kind, x, 3)
            assert "dying" not in v or v == ["dying"] * 3
            gone.append("dying" not in v)
        lost[kind, x] = sum(gone) / 4000
    assert lost[18, grass] == pytest.approx(0.20, abs=0.02) and lost[18, bare] == pytest.approx(0.075, abs=0.013) and lost[29, grass] == 0.0


def test_on_the_swamp_a_look_changes_nothing_in_the_world_and_hides_the_same_again():
    def seen(seed):
        w = swamp(seed=seed)
        w.safe_until = 1e9
        k, out = look(w), []
        for n in range(1800):
            while k.due <= n / 30:
                k.eye.run(k.due)
                k.take()
            out.append([(m.id, m.state) for m in k.pictures[-1][2]])
        return out, [row(e) for e in w.events]
    (a, ev), (b, _), (c, _) = seen(1), seen(1), seen(2)
    w = world(SWAMP2, seed=1)
    w.safe_until = 1e9
    w.run(1800 / 30)
    assert a == b != c and [q for q in ev if q[1] < 59.5] == [q for q in (row(e) for e in w.events) if q[1] < 59.5] and any(s == "hidden" for q in a for _, s in q)


# ---- how fast a mob goes, as the tracker says it ------------------------------------------------------------------------------
def by_the_tracker(sights) -> list:
    """The real tracker (track/mobs.py) shown one mob at those places: [(t, x or None: something is over it)] -> its vx at each."""
    import test_track_mobs as TM
    from neuro.track.graph import Graph
    from test_track_graph import fh, mk
    g = Graph(mk([fh(1, -9000, 500, 9000, 500)]), edges=False)
    trk, out, cam = TM.MobTracker(g, {1: TM.a_kind()}, TM.Track(), keep=True), [], None
    for t, x in sights:
        cam = int(x) - 600 if x is not None else cam
        trk.update(TM.facts(t, [] if x is None else [TM.mob(x - cam)], C=(cam, 0)), TM.ev(False, True))
        (m,) = trk.mobs()
        assert m.seen == (x is not None)
        out.append(m.vx)
    return out


def by_look(sights) -> list:
    k, out, last = L.Walked(Config().track), [], None
    for t, x in sights:
        last = last if x is None else x
        (m,) = k.tell([L.Mob(7, 29, last, 500.0, 60, "live" if x is not None else "hidden", x is not None, None)], t)
        out.append(m.vx)
    return out


@pytest.mark.parametrize("fps", [30, 60])
def test_a_mobs_speed_is_the_trackers_to_the_digit(fps):
    """From the first sighting on: a walk, a stand, a turn, a throw-back, covered for a look, for half a second and for two."""
    x, v, places, r = 100.0, 0.0, [], random.Random(4)
    for n in range(20 * fps):
        if n % (fps // 2) == 0:
            v = r.choice((0.0, 112.0, -112.0, 95.0))
        x += v / fps
        s = n / fps
        covered = 3.0 < s < 3.05 or 6.0 <= s < 6.5 or 11.0 <= s < 13.0
        places.append((n / fps, None if covered else float(round(x))))
    a, b = by_the_tracker(places), by_look(places)
    assert a == b and max(a) > 100 and min(a) < -100 and a[0] == a[1 if fps == 60 else 0] == 0.0
    i = next(i for i, (t, x) in enumerate(places) if t >= 11.0)
    assert len(set(a[i - 1:i + fps])) == 1 != len(set(a[:fps]))                       # (held while it is covered)


def test_the_brain_is_told_that_speed_of_the_late_picture_and_never_the_worlds():
    w = world(LINE1, seed=3)
    w.safe_until = 1e9
    k, seen, told = look(w), {}, 0
    for n in range(900):
        while k.due <= n / 30:
            k.eye.run(k.due)
            k.take()
        k.arrive(n / 30)
        t = max(0.0, n / 30 - k.D)                                              # (when its picture was taken)
        for m in k.tell(n / 30, []).mobs:
            if m.state in ("live", "hit", "dying"):
                seen.setdefault(m.id, []).append((t, m.x, m.vx))
    for q in seen.values():
        told += len(q) > 30
        assert [v for _, _, v in q] == pytest.approx(by_look([(t, x) for t, x, _ in q]), abs=1e-6)
    assert told > 5
    m = next(m for m in w.mobs.values() if m.phase != 6)
    assert L.Walked(Config().track).tell([L.Mob(1, 14, 0.0, 0.0, 1, "live", True, None)], 0.0)[0].vx == 0.0


def test_the_windows_over_the_picture_are_the_ones_the_bot_is_told_of():
    """runtime/hunt_utility.py `picture_of`: the minimap, the game's own at the right, the hotkeys."""
    from neuro.perception import hud
    assert L.WINDOWS == (hud.UI_RECTS[0], hud.UI_RECTS[1], hud.QUICKSLOT_RECT)
    k = look(world())
    x, y = k.eye.corner()
    (x0, y0, _, _), windows = k.view()
    assert (x0, y0) == (x, y) and windows == tuple((x + a, y + b, x + c, y + d) for a, b, c, d in L.WINDOWS)
    seen = lambda a, b: L.in_view(x + a, y + b, k.view())                       # noqa: E731
    assert not seen(1200, 100) and not seen(1000, 650) and not seen(100, 100) and seen(1200, 200) and seen(1000, 600) and seen(1100, 650) and seen(900, 650)


# ---- the mobs out of the picture ---------------------------------------------------------------------------------------------
def test_a_mob_out_of_the_picture_is_held_as_long_as_the_tracker_does_and_comes_back_as_another():
    """config Track.offscreen_s, by the real tracker beside it: when it lets the mob go, and that it is a new one then."""
    import test_track_mobs as TM
    for away in (3.9, 4.2):
        trk, k = TM.a_tracker(), L.Remembered(Config().track.offscreen_s)
        cam, ids, held = lambda t: 0 if t < 1.0 or t >= 1.0 + away else 3000, [[], []], [[], []]                            # noqa: E731
        for n in range(int(30 * (2.0 + away))):
            t = n / 30
            out = cam(t) > 0
            trk.update(TM.facts(t, [] if out else [TM.mob(600)], C=(cam(t), 0)), TM.ev(False, True))
            mine = k.of([L.Mob(7, 1, 600.0 + 50 * out, 500.0, 1, "offscreen" if out else "live", not out, None)], t)
            for j, v in enumerate((trk.mobs(), mine)):
                held[j].append(len(v))
                ids[j] += [m.id for m in v if m.id not in ids[j]]
                assert all(m.x == 600 and m.state == ("offscreen" if out else "live") for m in v), (j, t)       # (where it was told last)
        assert held[0] == held[1] and len(ids[0]) == len(ids[1]) == (1 if away < 4 else 2), away


def test_only_what_was_seen_is_told():
    w = world(LINE1, seed=2)
    w.safe_until = 1e9
    k, ever = look(w), set()
    for n in range(1500):
        while k.due <= n / 30:
            k.eye.run(k.due)
            k.take()
        told = k.pictures[-1][2]
        ever |= {m.id for m in told if m.state != "offscreen"}
        assert {m.id for m in told} <= ever
    assert 5 < len({i for i in ever if i < L.NEW_NAME}) < w._next_id - 1


def test_a_new_mob_is_told_and_is_news_when_the_tracker_finds_it_fading_in():
    w = world(seed=4)
    w.safe_until = 1e9
    k, first, news = look(w), {}, {}
    k.covers = None
    for n in range(3000):
        while k.due <= n / 30:
            k.eye.run(k.due)
            k.take()
        k.arrive(n / 30)
        s = k.tell(n / 30, [])
        for m in s.mobs:
            first.setdefault(m.id, n / 30 - k.D)
        for e in s.news:
            news[e["id"]] = n / 30 - k.D
        if n % 90 == 0:
            q = [m for m in w.mobs.values() if m.phase != 6]
            w._kill(q[0], w._t, 0)
    born = {e.mob: e.t for e in told(w, "birth") if e.t > 0}
    at = [first[i] - born[i] for i in news]
    assert len(at) > 5 and all(L.BORN_S - 1e-6 <= a <= L.BORN_S + 1 / 30 + 1e-6 for a in at) and all(abs(news[i] - first[i]) < 1e-6 for i in news)


@pytest.mark.parametrize("own", [False, True])
def test_a_hunts_own_judge_of_before_is_handed_what_it_asks_for(own, monkeypatch):
    """neuro/card/lateness.py is the hunt's own (run.py, OWN): exam.py lets an old hunt play with one that knows of no buff's key."""
    got = []

    class Before(L.Lateness):
        def __init__(self, c, L0, jump, swing_s=lambda: 0.75):
            super().__init__(c, L0, jump, swing_s)
            got.append(self)
    if own:
        monkeypatch.setattr(L, "Lateness", Before)
    k = Look(Eye(world()), {**KEYS, "buff:Haste": "1", "buff:Claw Booster": "2"}, Config())
    assert k.late.buffs == (frozenset() if own else {"1", "2"}) and len(got) == own
