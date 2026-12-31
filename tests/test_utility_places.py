"""brain/utility/places.py (PLAN-movement V2, step MV-1): grounds, places, "can be shot from", what is in view - by
geometry alone, on the maps the plan measured and on a small made-up one."""
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from neuro import profile
from neuro.brain.utility.places import Places
from neuro.brain.utility.situation import OurFacts, band_depths
from neuro.config import Config
from neuro.track import facts as F
from neuro.track.graph import Graph

ROOT = Path(__file__).resolve().parents[1]
MCW = ROOT / "assets" / "mcw"
LINE1, TRANSFER, SWAMP, ANT4, HG2 = 10003061, 10003062, 10003111, 10005063, 10001011
CFG = Config().utility


def graph(map_id):
    return Graph.for_map(map_id, MCW, edges=False)


def fh(i, x1, y1, x2, y2, prev=0, nxt=0, **kw):
    return {"id": i, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "prev": prev, "next": nxt, **kw}


def made(footholds, ropes=(), mobs=()):
    """A small map of our own."""
    return Graph({"id": 1, "footholds": {str(f["id"]): f for f in footholds}, "mobs": list(mobs),
                  "ladderRopes": list(ropes)}, edges=False)


def facts_of(name, active=()):
    reg = F.base(Config())
    F.add_profile(reg, profile.load(name), active=active)
    return OurFacts.of(reg)


def grounds(places) -> set:
    return {g.nodes for g in places.grounds if len(g.nodes) > 1}


# ---- the grounds ------------------------------------------------------------------------------------------------------
def test_floors_a_walk_joins_both_ways_are_one_ground():
    """The Swamp's 47 + 83, 96 + 100 and 17 + 60, Ant Tunnel IV's 331 on 330: an end that stands on the other's
    surface (0-3 px)."""
    assert grounds(Places(graph(SWAMP), CFG)) == {(47, 83), (96, 100), (17, 60)}
    assert grounds(Places(graph(ANT4), CFG)) == {(330, 331)}


def test_a_ramp_whose_low_end_stands_over_the_floor_is_not_joined():
    """Up it is a jump (Transfer Area's 279 and 280, 12-13 px; its 277 on 259, 18 px)."""
    assert grounds(Places(graph(TRANSFER), CFG)) == set()
    for m in (LINE1, HG2):
        p = Places(graph(m), CFG)
        assert grounds(p) == set() and len(p.grounds) == len(p.g.platforms)


def test_a_wall_at_the_seam_keeps_two_grounds():
    a, b = fh(1, 0, 100, 200, 100), fh(2, 200, 100, 400, 100)
    assert grounds(Places(made([a, b]), CFG)) == {(1, 2)}
    assert grounds(Places(made([a, b, fh(3, 200, 100, 200, 20)]), CFG)) == set()


def test_every_node_has_its_ground_and_a_rope_has_none():
    p = Places(graph(SWAMP), CFG)
    assert p.ground_of(47) == p.ground_of(83) != p.ground_of(60)
    assert p.ground_of(-1) is None and p.ground_of(999999) is None


def test_the_seams_are_walked_both_ways():
    """What the way between two nodes of one ground is made of: at the seam's x, each way."""
    p = Places(graph(SWAMP), CFG)
    assert {(a, b) for a, b, _ in p.seams} >= {(47, 83), (83, 47), (96, 100), (100, 96), (17, 60), (60, 17)}


# ---- the places -------------------------------------------------------------------------------------------------------
def test_a_ground_is_cut_evenly_into_stretches_of_a_reach_at_most():
    p = Places(graph(HG2), CFG)
    for reach in (200.0, 250.0, 400.0):
        p.cut(reach)
        for k, g in enumerate(p.grounds):
            mine = np.flatnonzero(p.ground == k)
            n = int(np.ceil(g.length / reach))
            assert len(mine) == max(1, n)
            w = p.hi[mine] - p.lo[mine]
            assert np.allclose(w, w[0]) and w[0] <= reach + 1e-6
            assert p.lo[mine][0] == g.lo and p.hi[mine][-1] == g.hi


def test_a_place_is_named_by_its_ground_and_found_by_its_x():
    p = Places(graph(SWAMP), CFG)
    p.cut(400.0)
    k = p.at(47, 400.0)
    assert k == p.at(47, 400.0) and p.lo[k] <= 400.0 <= p.hi[k] and p.grounds[p.ground[k]].nodes == (47, 83)
    assert p.at(83, 300.0) == p.at(47, 300.0)                   # the two nodes of one ground share its places
    assert p.at(-1, 0.0) is None and p.name(k).startswith("47")
    assert p.at(47, 1e6) == p.at(47, 520.0)                     # past its end: the last one


def test_the_standing_points_lie_on_the_floor_and_off_its_open_ends():
    p = Places(graph(HG2), CFG)
    p.cut(250.0)
    for k in range(len(p.lo)):
        i = np.flatnonzero(p.point_place == k)
        assert len(i)
        g = p.grounds[p.ground[k]]
        assert (p.px[i] >= g.lo).all() and (p.px[i] <= g.hi).all()
        assert np.allclose(p.g.surface_y(p.point_node[i], p.px[i]), p.py[i])
        if g.length > 4 * CFG.place_edge_px:
            assert p.px[i].min() >= g.lo + CFG.place_edge_px - 1e-6 and p.px[i].max() <= g.hi - CFG.place_edge_px + 1e-6


def test_the_spawn_points_are_their_places():
    p = Places(graph(HG2), CFG)
    p.cut(250.0)
    assert len(p.spawn_place) == 47 and (p.spawn_place >= 0).all()
    for i, k in enumerate(p.spawn_place):
        assert p.ground[k] == p.ground_of(int(p.g.spawn_node[i])) and p.lo[k] <= p.g.spawn_x[i] <= p.hi[k]
    assert np.array_equal(p.spawns, np.bincount(p.spawn_place, minlength=len(p.lo)))


# ---- what can be shot from where --------------------------------------------------------------------------------------
BODY = np.array([[-20.0, -30.0, 20.0]])


def test_a_mob_can_be_shot_from_where_the_star_reaches_it_by_its_x_and_y():
    f = facts_of("Neuralz")
    p = Places(made([fh(1, 0, 500, 1000, 500), fh(2, 300, 430, 420, 430), fh(3, 0, 100, 1000, 100)]), CFG)
    p.cut(f.reach)
    ok = p.shots(f, np.array([360.0]), np.array([430.0]), BODY)[:, 0]
    low, step, top = p.point_node == 1, p.point_node == 2, p.point_node == 3
    assert ok[low].any() and not ok[top].any()                 # from the floor below, not from the one far above
    x = p.px[low & ok]
    assert (np.abs(x - 360.0) >= 65.0 - 20.0).all() and (np.abs(x - 360.0) <= f.reach + 20.0).all()
    want = np.zeros(int(low.sum()), bool)                       # the star's band itself, from each point to the side
    for n, (px, py) in enumerate(zip(p.px[low], p.py[low])):    # the mob is on
        d = 360.0 - px
        lo, hi = (d - 20, d + 20) if d >= 0 else (-d - 20, -d + 20)
        want[n] = band_depths(f.band, np.array([lo]), np.array([hi]), 430 - py - 30.0, 430 - py)[0] >= CFG.off_deep_px
    assert np.array_equal(ok[low], want)
    assert not ok[step].any()                                  # it stands on us: too near for the star from the step


def test_the_ground_of_the_node_a_flyer_hangs_over_says_nothing():
    """A flyer 150 px over the lower floor and level with the upper: shot from the upper, whatever node it is given."""
    f = facts_of("Beeperz", ("Haste",))
    p = Places(made([fh(1, 0, 500, 1000, 500), fh(2, 0, 330, 300, 330)]), CFG)
    p.cut(f.reach)
    ok = p.shots(f, np.array([500.0]), np.array([340.0]), BODY)[:, 0]
    assert ok[p.point_node == 2].any() and not ok[(p.point_node == 1) & (np.abs(p.px - 500) < 200)].any()


@pytest.mark.parametrize("who", ["Neuralz", "recorded/JenkinsJob2-2026-12-10", "recorded/Beeperz-2026-12-10"])
def test_the_places_are_in_the_characters_own_units(who):
    """The same world in units of the reach: the same cuts, and the same points shoot the same mob."""
    f = facts_of(who)
    r = f.reach
    band = tuple(np.array(f.band, float) * [1, 1, 0, 0, 0] + [0, 0, 0.0, 1e4, 0])       # heights apart: x alone
    ff = SimpleNamespace(band=band, reach=r, lip=None)
    cfg = SimpleNamespace(**{**vars(CFG), "place_edge_px": 0.1 * r})
    p = Places(made([fh(1, 0, 500, int(7.5 * r), 500)]), cfg)
    p.cut(r)
    ok = p.shots(ff, np.array([3.7 * r]), np.array([500.0]), np.array([[0.0, -30.0, 0.0]]))[:, 0]
    assert len(p.lo) == 8
    far = np.abs(p.px / r - 3.7)
    assert ok[(far < 0.95) & (far > 0.4)].all() and not ok[far > 1.05].any()


# ---- what is in the picture -------------------------------------------------------------------------------------------
def test_a_place_is_in_view_by_the_share_of_its_points_in_the_picture():
    p = Places(made([fh(1, 0, 500, 1000, 500), fh(2, 0, 100, 1000, 100)]), CFG)
    p.cut(250.0)
    v = p.view((0.0, 200.0, 510.0, 900.0), ())
    low, top = p.ground == p.ground_of(1), p.ground == p.ground_of(2)
    assert np.allclose(v[low][:2], 1.0) and v[low][3] == 0 and (v[top] == 0).all()
    hidden = p.view((0.0, 200.0, 510.0, 900.0), ((0.0, 400.0, 250.0, 600.0),))         # the minimap's window over it
    assert hidden[low][0] < 0.2 and hidden[low][1] > 0.8


def test_a_mob_stands_in_one_place_and_a_flyer_in_none():
    p = Places(graph(HG2), CFG)
    p.cut(250.0)
    assert p.at(16, float(p.grounds[p.ground_of(16)].lo)) is not None
    assert p.at(0, 300.0) is None
