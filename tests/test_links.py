"""neuro/nav/links.py (PLAN-movement V9, step MV-2): the map's links built by the body model's flight. One named test per fault that the
measurements found in the old net ("F again", K3's, K4's and N5's F), the flight against the body itself, prices, the table of
seconds, the rebuild on a worker; on the real maps a way between all grounds with spawn points for every character's facts."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from neuro.config import Body as Rules
from neuro.nav.body import AIR, ROPE, STAND, Body, KeyLog, Motion, Terrain, forecast
from neuro.nav.links import Hand, Net, Nets
from neuro.track.graph import Graph

sys.path.append(str(Path(__file__).resolve().parent))
from test_body import fh  # noqa: E402

R = Rules()
M = Motion(walk=150.0, climb=120.0, jump=548.5, gravity=1947.0)         # Neuralz's facts
HASTE = Motion(walk=162.5, climb=130.0, jump=554.0, gravity=1947.0)     # Beeperz's with Haste
AIR_S = 2 * M.jump / M.gravity
HAND = Hand({"jump": 0.12, "drop": 0.26, "fall": 0.05, "grab": 0.1, "hold": 0.1, "down": 0.1, "top": 0.05, "leap": 0.1, "off": 0.1})
MCW = Path(__file__).resolve().parents[1] / "assets" / "mcw"
FIVE = {"Line 1": 10003061, "Transfer Area": 10003062, "The Murky Swamp II": 10003111, "Ant Tunnel IV": 10005063,
        "Henesys Hunting Ground II": 10001011}
real = pytest.mark.skipif(not (MCW / "maps").exists(), reason="no assets/mcw")


def the_map(*floors, ropes=()):
    """Footholds [fh(...)] over a wide ground (99) at y 900, x -1000..2000, the map's outermost ends."""
    fhs = [*floors, fh(99, -1000, 900, 2000, 900)]
    return {"id": 1, "name": "made up", "footholds": {str(f["id"]): f for f in fhs},
            "ladderRopes": [{"x": x, "y1": a, "y2": b, "isLadder": False} for x, a, b in ropes], "mobs": [], "portals": [],
            "vrBounds": {"left": -1000, "top": -500, "right": 2000, "bottom": 1000}}


def net(*floors, ropes=(), motion=M, cfg=R):
    return Net(Terrain(Graph(the_map(*floors, ropes=ropes), edges=False), cfg), motion, HAND)


_KEPT = {}


def real_net(name, motion=M):
    k = name, motion
    if k not in _KEPT:
        _KEPT[k] = Net(Terrain(Graph.for_map(FIVE[name], MCW, edges=False), R), motion, HAND)
    return _KEPT[k]


def got(n, kind, src, dst, side=None):
    return [k for k in n.links if k.kind == kind and k.src == src and k.ground == n.ground.get(dst, dst) and side in (None, k.side)]


# ---------------------------------------------------------------------------------------------------- the faults of the old net
def test_a_jump_off_has_no_depth_limit():
    """K3's favourite way down is 218 px; the old net stops at 140."""
    n = net(fh(1, 0, 0, 300, 0), fh(2, 330, 218, 700, 218))
    k, = got(n, "jump", 1, 2, 1)
    assert (k.lo, k.hi) == (pytest.approx(300 - AIR_S * M.walk, abs=0.2), pytest.approx(300, abs=0.1))      # (from farther back: our own floor again)


def test_a_fall_lands_where_the_flight_says_and_the_stub_under_the_floors_end_stops_nothing():
    """The old net lands 8 px past the end; the client hangs a 25 px wall stub under every end, and the user flies through it."""
    stub = {**fh(8, 300, 0, 300, 25)}
    n = net(fh(1, 0, 0, 300, 0), stub, fh(2, 302, 60, 330, 60), fh(3, 250, 200, 800, 200))
    k, = [k for k in got(n, "fall", 1, 3, 1) if k.v[1] == 1.0]
    q = n.fly("fall", 1, 300.0, 1)
    secs = R.fall_cap / M.gravity + (200 - R.fall_cap ** 2 / 2 / M.gravity) / R.fall_cap
    assert q.node == 3 and q.x == pytest.approx(300 + secs * M.walk, abs=0.1) and k.at[-1] == pytest.approx(q.x, abs=0.1)
    slow, = got(n, "fall", 1, 2, 1)                                         # ... and one walked off slowly comes down on the step
    assert slow.v[1] < k.v[0] + 0.05 < 1.0 and n.fly("fall", 1, 300.0, 1, v=0.3).node == 2


def test_a_rope_is_caught_from_110_px():
    """The old net's reach is 85 px; the user catches from up to 112."""
    n = net(fh(1, 0, 300, 600, 300), fh(4, 440, 100, 560, 100), ropes=((500, 100, 290),), motion=HASTE)
    k, = got(n, "grab", 1, -1, 1)
    assert k.lo < 500 - 108 and n.fly("grab", 1, 391.0, 1).node == -1
    far, near = n.fly("grab", 1, 391.0, 1), n.fly("grab", 1, 440.0, 1)
    assert far.t > near.t + 0.1 and far.y > near.y + 40                     # caught late and low: the price must know it


def test_a_rope_behind_the_flight_at_its_top_is_no_place_to_plan_a_catch():
    n = net(fh(1, 0, 300, 600, 300), fh(4, 440, 100, 560, 100), ropes=((500, 100, 240),))
    k, = got(n, "grab", 1, -1, 1)
    top = M.jump / M.gravity * M.walk                                       # px flown to the jump's top
    assert k.hi == pytest.approx(500 - top + R.rope_behind_px, abs=0.1) and k.sure[1] == pytest.approx(500 - top + R.unsure_px[0], abs=0.1)
    assert k.sure[0] == k.lo and n.fly("grab", 1, k.hi + 2, 1).node != -1


def test_the_flight_is_followed_to_its_end_on_a_slope():
    """The old arc gives up after three rounds where a jump meets a slope: take-offs that land there have no link."""
    n = net(fh(1, 0, 300, 300, 300), fh(2, 310, 330, 420, 230, nxt=3), fh(3, 420, 230, 700, 320, prev=2))
    k, = got(n, "jump", 1, 2, 1)
    assert k.hi == pytest.approx(300, abs=0.1) and k.hi - k.lo > 40
    for x in np.arange(k.lo + 0.2, k.hi, 3):
        end = by_the_body(n, "jump", 1, float(x), 1)
        assert end.node == 2 and end.x == pytest.approx(float(np.interp(x, k.xs, k.at)), abs=1.5)


def test_a_landing_that_slides_off_the_floors_end_is_not_counted_on():
    """0.44 of the speed is left at a landing: 2.7 px of slide. Over a wall it stays."""
    slide = (R.land_keep * M.walk) ** 2 / (2 * R.walk_drag)
    n = net(fh(1, 0, 300, 600, 300), fh(2, 300, 240, 360, 240))
    k, = got(n, "jump", 1, 2, 1)
    assert k.hi - k.sure[1] == pytest.approx(slide, abs=0.15) and k.sure[0] == k.lo
    n = net(fh(1, 0, 300, 600, 300), fh(2, 300, 240, 360, 240), fh(7, 360, 200, 360, 240))
    k, = got(n, "jump", 1, 2, 1)
    assert k.sure == (k.lo, k.hi)


def test_two_floors_that_cross_on_paper_are_not_joined():
    n = net(fh(1, 0, 300, 600, 300), fh(2, 200, 340, 400, 260))
    assert n.ground[1] != n.ground[2] and not [k for k in n.links if k.kind == "walk"]


def test_a_rope_with_no_floor_at_its_top_is_gone_to_by_no_link():
    fl = fh(1, 0, 300, 600, 300)
    n = net(fl, ropes=((300, 100, 280),))
    assert n.fly("grab", 1, 250.0, 1).node == -1 and not [k for k in n.links if -1 in (k.src, k.dst)]
    assert got(net(fl, fh(4, 250, 100, 350, 100), ropes=((300, 100, 280),)), "grab", 1, -1)


@pytest.mark.parametrize("wide, some", [(8, False), (30, True)])
def test_no_window_under_10_px(wide, some):
    n = net(fh(1, 0, 300, 600, 300), fh(2, 300, 240, 300 + wide, 240))
    assert bool(got(n, "jump", 1, 2)) == some
    assert all(k.hi - k.lo >= 10 for k in n.links if k.kind in ("jump", "drop", "grab", "leap"))


def test_a_floor_marked_no_drop_is_not_dropped_through():
    under = fh(2, 0, 400, 600, 400)
    assert got(net(fh(1, 0, 300, 600, 300), under), "drop", 1, 2)
    assert not [k for k in net(fh(1, 0, 300, 600, 300, forbidFallDown=1), under).links if k.kind == "drop" and k.src == 1]


def test_no_drop_beside_a_ropes_top():
    """Down held there takes the rope (docs/game_rules.md A7: within 22 px), so down + jump does not drop us."""
    n = net(fh(1, 0, 300, 600, 300), fh(2, 0, 400, 600, 400), ropes=((300, 300, 380),))
    a, b = sorted(got(n, "drop", 1, 2), key=lambda k: k.lo)
    assert a.hi == pytest.approx(300 - R.rope_ground_px, abs=0.1) and b.lo == pytest.approx(300 + R.rope_ground_px, abs=0.1)
    assert got(n, "down", 1, -1)


@pytest.mark.parametrize("deep, some", [(598, True), (602, False)])
def test_no_drop_onto_a_floor_over_600_px_below(deep, some):
    """docs/game_rules.md A6; the user, 2026-12-24: "No doesnt work"."""
    assert bool(got(net(fh(1, 0, 900 - deep, 600, 900 - deep)), "drop", 1, 99)) == some


@real
def test_the_old_nets_four_deep_drops_on_ant_tunnel_iv_are_gone():
    n = real_net("Ant Tunnel IV")
    drops = {(k.src, int(d)) for k in n.links if k.kind == "drop" for d in k.node}
    assert not drops & {(313, 363), (350, 148), (231, 16), (313, 89)} and (231, 194) in drops | {(231, 194)}
    y = n.map.y
    assert all(max(y(int(d), a) - y(k.src, x) for x, a, d in zip(k.xs, k.at, k.node)) <= R.drop_deep_px
               for k in n.links if k.kind == "drop")


@real
def test_no_drop_from_transfer_areas_railway_floor():
    assert not [k for k in real_net("Transfer Area").links if k.kind == "drop" and k.src == 161]


# ---------------------------------------------------------------------------------------------------- grounds
def test_floors_that_a_walk_joins_are_one_ground_and_a_ramp_over_the_floor_is_not():
    n = net(fh(1, 0, 300, 300, 300), fh(2, 300, 302, 600, 302), fh(3, 340, 289, 560, 200))
    assert n.ground[1] == n.ground[2] != n.ground[3]
    walks = {(k.src, k.dst, k.lo) for k in n.links if k.kind == "walk"}
    assert walks == {(1, 2, 300.0), (2, 1, 300.0)}
    assert got(n, "jump", 2, 3) and not [k for k in n.links if k.kind in ("jump", "fall") and k.ground == n.ground[k.src]]


@real
@pytest.mark.parametrize("name", FIVE)
def test_the_grounds_are_the_places_own(name):
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    n = real_net(name)
    p = Places(n.map.graph, Config().utility)
    assert {frozenset(g.nodes) for g in p.grounds} == {frozenset(k for k, v in n.ground.items() if v == g) for g in set(n.ground.values())}


# ---------------------------------------------------------------------------------------------------- the flight is the body's
def by_the_body(n, kind, src, x, side, v=1.0, lag=0.05):
    """The same take-off played by the keys on the body model -> its End, t = seconds from the feet leaving (standing at a rope: from the key).
    The body is set down a tenth of a millisecond before the jump key acts."""
    log, w = KeyLog(), n.motion.walk
    b = Body(n.map, log, n.motion, lag, n.map.cfg)
    walk = {1: "right", -1: "left"}.get(side)
    if kind == "fall":
        f = n.map.floors[src]
        b.put(AIR, (f.right + 1e-6) if side > 0 else (f.left - 1e-6), f.ys[-1] if side > 0 else f.ys[0], side * v * w, 0.0)
        return forecast(b, most=6.0)
    if src < 0:
        b.put(ROPE, n.map.ropes[-1 - src].x, x, node=src)
    else:
        b.put(STAND, x, n.map.y(src, x), side * v * w, node=src)
    if kind in ("hold", "down"):
        plan = [(0.0, "up" if kind == "hold" else "down", True)]
    else:
        plan = [(0.0, "jump", True), (0.03, "jump", False)]
        if kind == "drop":
            plan += [(-0.01, "down", True), (0.05, "down", False)]
        if walk:
            plan.append((0.0 if src > 0 else -0.01, walk, True))
        if kind in ("grab", "leap up"):
            plan.append((0.05, "up", True))
    b.log = log.plan(sorted(plan))
    b.sync(lag - 1e-4)
    end = forecast(b, most=6.0)
    return end._replace(t=end.t - lag)


@real
@pytest.mark.parametrize("name", FIVE)
@pytest.mark.parametrize("motion", [M, HASTE], ids=["plain", "haste"])
def test_the_flight_is_the_bodys_own(name, motion):
    """Any take-off on a real map: the same floor or rope, the same place, the same moment."""
    n, rng = real_net(name, motion), np.random.default_rng(3)
    ids = list(n.map.floors)
    wide = np.array([n.map.floors[i].right - n.map.floors[i].left for i in ids])
    seen = {}
    for _ in range(500):
        kind = ("jump", "jump", "grab", "grab", "drop", "fall", "leap", "leap up")[rng.integers(8)]
        side = int(rng.integers(-1, 2)) if kind in ("jump", "grab") else 0 if kind == "drop" else int(rng.choice((-1, 1)))
        v = float(rng.choice((0.0, 1.0))) if kind in ("jump", "grab") and side else float(rng.uniform(0.1, 1)) if kind == "fall" else 0.0
        if kind.startswith("leap"):
            src = -1 - int(rng.integers(len(n.map.ropes)))
            r = n.map.ropes[-1 - src]
            x = float(rng.uniform(r.top + 1, r.bottom))
        else:
            src = int(rng.choice(ids, p=wide / wide.sum()))
            f = n.map.floors[src]
            x = float(rng.uniform(f.left + 3, f.right - 3))
            if kind == "fall":
                if not (f.open_right if side > 0 else f.open_left) or n.joined(src, side):
                    continue
                x = f.right if side > 0 else f.left
            if kind == "drop" and (not n.droppable(src, x) or n.fly("down", src, x).mode == ROPE):
                continue
        a, b = n.fly(kind, src, x, side, v=v), by_the_body(n, kind, src, x, side, v)
        seen[kind] = seen.get(kind, 0) + 1
        what = f"{kind} {src} at {x:.2f} side {side} v {v:.2f}: {a} the body {b}"
        if b.place == AIR:
            assert a.mode == AIR, what
            continue
        if a.mode == STAND and (not a.sure or kind in ("grab", "leap up") and n.fly("hold", a.node, a.x).mode == ROPE):
            continue                                                        # it slides off the end, or takes the rope it lands beside
        assert (a.mode, a.node) == (b.place, b.node) or a.mode == b.place == STAND and abs(a.y - b.y) < 0.2 and abs(a.x - b.x) < 0.2, what
        slid = R.land_keep * R.leap_side * motion.walk * R.step_s           # (the forecast's last step goes on after the landing)
        assert abs(a.x - b.x) < slid + 0.05 or b.place == ROPE, what
        assert abs(a.t - b.t) < 0.01, what
        assert a.sure == b.sure or b.place != ROPE, what
    assert set(seen) == {"jump", "grab", "drop", "fall", "leap", "leap up"} and min(seen.values()) >= 15


@real
@pytest.mark.parametrize("name", FIVE)
def test_a_link_taken_inside_its_window_ends_where_it_says(name):
    """The body played from three points of each link's sure window."""
    n = real_net(name, HASTE)
    bad, count = [], 0
    for k in n.links:
        if k.kind not in ("jump", "grab", "leap", "drop", "hold", "down"):
            continue
        lo, hi = k.sure
        for u in (0.05, 0.5, 0.95):
            x = lo + u * (hi - lo)
            kind = "leap up" if k.kind == "leap" and k.dst < 0 else k.kind
            e = by_the_body(n, kind, k.src, float(x), k.side, v=k.v[1] if k.side else 0.0)
            count += 1
            if e.node != k.ground and n.ground.get(e.node) != k.ground:
                bad.append((k.kind, k.src, k.dst, k.side, round(x), e.node))
    assert count > 150 and len(bad) <= 0.01 * count, (count, bad[:12])


# ---------------------------------------------------------------------------------------------------- the prices and the table
def test_a_price_is_the_hands_constant_and_the_flight():
    n = net(fh(1, 0, 300, 600, 300), fh(2, 200, 240, 400, 240))
    k, = got(n, "jump", 1, 2, 0)
    up = (M.jump + math.sqrt(M.jump ** 2 - 2 * M.gravity * 60)) / M.gravity
    assert n.price(k, 300.0) == pytest.approx(HAND["jump"] + up, abs=1e-3)
    d, = got(n, "drop", 2, 1)
    assert n.price(d, 300.0) > HAND["drop"] + math.sqrt(2 * 60 / M.gravity)


def test_the_table_is_the_walk_on_one_floor_and_the_cheapest_way_between_floors():
    n = net(fh(1, 0, 300, 600, 300), fh(2, 200, 240, 400, 240))
    t = n.table([(1, 100.0), (1, 500.0), (2, 300.0)])
    s = t.secs(1, 100.0)
    assert s[0] == 0.0 and s[1] == pytest.approx(400 / M.walk, abs=1e-3)
    k, = got(n, "jump", 1, 2, 0)
    a, = got(n, "jump", 1, 2, 1)
    straight = min((abs(x - 100) + abs(q - 300)) / M.walk + n.price(j, x) for j in (k, a) for x, q in ((x, float(np.interp(x, j.xs, j.at)))
                   for x in np.linspace(*j.sure, 200)))
    assert straight - 1e-6 <= s[2] <= straight + 0.15
    assert t.secs(2, 300.0)[0] == pytest.approx(min(200 / M.walk + n.price(got(n, "drop", 2, 1)[0], 300.0), t.secs(2, 300.0)[0]), abs=0.05)


def test_the_way_is_the_tables_own_link_by_link():
    n = net(fh(1, 0, 300, 600, 300), fh(2, 200, 240, 400, 240), fh(4, 440, 100, 560, 100), ropes=((500, 100, 240),))
    t = n.table([(4, 520.0), (99, 0.0)])
    way = t.way(1, 100.0, 0)
    assert [(leg.link.kind, leg.link.dst) for leg in way] == [("grab", -1), ("top", 4)]
    g = way[0].link
    assert g.sure[0] <= way[0].x <= g.sure[1]
    total = abs(way[0].x - 100) / M.walk + n.price(g, way[0].x) + (n.fly("grab", 1, way[0].x, g.side).y - 100) / M.climb + HAND["top"] + 20 / M.walk
    assert t.secs(1, 100.0)[0] == pytest.approx(total, abs=0.01)
    assert t.way(1, 100.0, 1)[-1].link.dst == 99 and t.way(4, 520.0, 0) == []


def walked(t, node, x, point) -> float:
    """The seconds of the way the table gives, leg by leg: the walks and climbs to its take-offs, its links at their prices from there, the last walk."""
    n, at, s = node, x, 0.0
    for k, off in t.way(node, x, point):
        assert k.src == n, (k, n)
        s += abs(float(t._along(n, off)) - float(t._along(n, at)))
        if k.kind == "walk":
            n, at = k.dst, float(k.at[0])
            continue
        q = t.net._go("leap up" if k.kind == "leap" and k.dst < 0 else k.kind, np.array([n]), np.array([off]), np.array([k.side]), np.ones(1)) if k.kind not in ("top", "off") else None
        s += t.net.price(k) if q is None else float(q.t[0] + q.pull[0]) + t.net.hand.get(k.kind, 0.0)
        n, at = (k.dst, float(k.at[0])) if q is None else (int(q.node[0]), float(q.y[0] if q.node[0] < 0 else q.x[0]))
    assert n == t.points[point][0]
    return s + abs(float(t._along(n, t.points[point][1])) - float(t._along(n, at)))


@real
@pytest.mark.parametrize("name", FIVE)
def test_every_place_with_seconds_has_a_way_and_its_legs_add_up_to_them(name):
    """Where two floors of one ground overlap a walk over the seam costs nothing either way: the way went to and fro between them, 64 legs, and was none - while its
    seconds were told, so the place was chosen again on every look and the bot stood (live, The Murky Swamp II, 2026-12-26: 47 > 43 for 12 s)."""
    n = real_net(name, characters()["Beeperz"])
    pts = [(f.id, (f.left + f.right) / 2) for f in n.map.floors.values()] + [(-1 - i, (r.top + r.bottom) / 2) for i, r in enumerate(n.map.ropes) if r.node]
    t, none, off = n.table(pts), [], []
    for f in n.map.floors.values():
        for x in (f.left + 1.0, (f.left + f.right) / 2, f.right - 1.0):
            s = t.secs(f.id, x)
            for p in np.flatnonzero(np.isfinite(s)):
                if t.way(f.id, x, p) is None:
                    none.append((f.id, round(x), pts[p][0]))
                elif abs(walked(t, f.id, x, p) - s[p]) > 1e-3:
                    off.append((f.id, round(x), pts[p][0], round(walked(t, f.id, x, p), 3), round(float(s[p]), 3)))
    assert not none and not off, (len(none), none[:5], len(off), off[:5])


def test_no_way_is_infinite():
    n = net(fh(1, 0, 0, 300, 0), fh(2, 0, 700, 300, 700))
    assert np.isinf(n.table([(1, 100.0)]).secs(2, 100.0)[0]) and n.table([(1, 100.0)]).way(2, 100.0, 0) is None


def nets():
    fl = (fh(1, 0, 300, 600, 300), fh(2, 200, 240, 400, 240), fh(4, 440, 100, 560, 100))
    return Nets(Terrain(Graph(the_map(*fl, ropes=((500, 100, 240),)), edges=False), R), M, HAND, [(1, 100.0), (2, 300.0), (4, 500.0)])


def test_other_facts_build_a_new_table_in_a_child_process_and_the_old_one_serves_until_then():
    ns = nets()
    old = ns.now
    ns.follow(HASTE)
    assert ns.now is old and ns.building
    ns.wait()
    ns.follow(HASTE)
    assert ns.failed is None and ns.now.net.motion == HASTE and ns.now.net.map is ns.map
    here = ns._build(HASTE)                                                 # the child's is the one we would have built
    assert np.array_equal(ns.now.D, here.D) and [repr(k) for k in ns.now.net.links] == [repr(k) for k in here.net.links]
    assert [repr(x) for x in ns.now.way(1, 100.0, 2)] == [repr(x) for x in here.way(1, 100.0, 2)] and len(here.way(1, 100.0, 2)) == 2
    assert ns.now.net.out[1] and all(any(k is q for q in ns.now.net.links) for k in ns.now.links)
    ns.follow(M)
    assert ns.now is old and not ns.building                                # kept: no second build


def test_a_child_that_fails_is_told_and_the_worker_builds_the_table_itself(monkeypatch):
    import neuro.nav.links as L
    monkeypatch.setattr(L, "CHILD", "import sys; sys.stdin.buffer.read(); sys.exit(3)")
    ns = nets()
    ns.follow(HASTE)
    ns.wait()
    ns.follow(HASTE)
    assert ns.now.net.motion == HASTE and "EOFError" in ns.failed


# ---------------------------------------------------------------------------------------------------- every character
def characters() -> dict:
    """V9's four, by the facts registry: Neuralz, JenkinsJob2, Beeperz with Haste and without, the final state."""
    from neuro import profile
    from neuro.config import Config
    from neuro.nav.body import motion_of
    from neuro.sim.bot import final_profile
    from neuro.track import facts as F
    out = {}
    for name, prof, active in (("Neuralz", profile.load("Neuralz"), ()), ("JenkinsJob2", profile.load("JenkinsJob2"), ()),
                               ("Beeperz", profile.load("Beeperz"), ()), ("Beeperz, Haste", profile.load("Beeperz"), ("Haste",)),
                               ("the final state", final_profile(), ("Haste", "Claw Booster"))):
        f = F.base(Config())
        F.add_profile(f, prof, active=active)
        out[name] = motion_of(f)
    return out


@real
@pytest.mark.parametrize("name", FIVE)
def test_a_way_between_all_grounds_with_spawn_points_for_every_character(name):
    who = characters()
    assert len({m for m in who.values()}) >= 3 and who["the final state"].walk == pytest.approx(200, abs=1)
    for w, m in who.items():
        n = real_net(name, m)
        g = n.map.graph
        nodes = sorted({n.ground[int(i)] for i in g.spawn_node if int(i) in n.ground})
        pts = [(i, (n.map.floors[i].left + n.map.floors[i].right) / 2) for i in nodes]
        t = n.table(pts)
        s = np.array([t.secs(*p) for p in pts])
        assert np.isfinite(s).all(), (w, [(a[0], b[0]) for i, a in enumerate(pts) for j, b in enumerate(pts) if not np.isfinite(s[i, j])])


def test_no_way_counts_on_a_link_with_no_certain_part():
    """Off a rope's low end a leap just reaches the last 2 px of the floor beside it, and from every height there it slides on off them: the mover drew height after
    height, climbing up and down, and none was good (Henesys Hunting Ground II, the leap -1 > 61, a window of 15 px)."""
    def made(right):
        g = the_map(fh(1, 0, 500, 900, 500), fh(2, 310, 400, right, 400), fh(4, 250, 100, 350, 100), ropes=((300, 100, 380),))
        return Net(Terrain(Graph(g, edges=False), R), M._replace(walk=200.0), HAND)
    n = made(396)
    k = next(k for k in n.links if k.kind == "leap" and k.dst == 2)
    assert k.hi > k.lo + 5 and k.sure[0] == k.sure[1] and not k.counts and all(q is not k for q in n.table([(2, 320.0)]).links)
    k = next(k for k in made(420).links if k.kind == "leap" and k.dst == 2)
    assert k.counts


def test_a_flight_that_comes_down_nowhere_is_caught_on_no_rope():
    """Up held, off a rope over a gap with no floor under it: no landing and no catch are no catch at the end of time (its seconds, inf, spread over the whole
    table: no way anywhere on that map)."""
    g = Graph({"id": 1, "name": "made up", "footholds": {str(f["id"]): f for f in (fh(1, 0, 600, 900, 600), fh(2, 0, 300, 900, 300), fh(3, 960, 600, 1600, 600), fh(4, 960, 300, 1600, 300))},
               "ladderRopes": [{"x": x, "y1": 300, "y2": 560, "isLadder": False} for x in (500, 1000)], "mobs": [], "portals": [],
               "vrBounds": {"left": 0, "top": -500, "right": 1600, "bottom": 900}}, edges=False)
    n = Net(Terrain(g, R), M, HAND)
    assert all(np.isfinite(k.secs).all() and np.isfinite(k.at).all() for k in n.links)
    assert np.isfinite(n.table([(1, 100.0), (3, 1500.0), (-1, 430.0)]).secs(1, 880.0)).all()


def test_a_fall_that_slides_off_where_it_lands_is_marked_and_no_way_counts_on_it():
    """Off 1's right end the full walk comes down on 2's last pixels and slides on: 2 is not where it ends (Transfer Area, 50 > 66, at 200 px/s)."""
    fast = M._replace(walk=200.0)
    fall = 200.0 * math.sqrt(2 * 60 / M.gravity)
    n = Net(Terrain(Graph(the_map(fh(1, 0, 300, 400, 300), fh(2, 300, 360, round(400 + fall) + 2, 360)), edges=False), R), fast, HAND)
    k = next(k for k in n.links if k.kind == "fall" and k.src == 1 and k.dst == 2 and k.side == 1)
    assert k.slides and all(q is not k for q in n.table([(2, 350.0)]).links)
    m = Net(Terrain(Graph(the_map(fh(1, 0, 300, 400, 300), fh(2, 300, 360, 600, 360)), edges=False), R), fast, HAND)
    assert not next(k for k in m.links if k.kind == "fall" and k.src == 1 and k.dst == 2 and k.side == 1).slides
