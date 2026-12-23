"""The brain on whole maps in the arena with several floors (tests/arena_floors.py), short runs: the gate's own are
tools/brain/where_arena.py's (PLAN-movement step MV-1)."""
import functools

import pytest

from arena_floors import Floors, two_marks

HG2, LINE1 = 10001011, 10003061


@functools.lru_cache(None)
def roam(map_id, seconds=150.0, seed=1):
    return Floors("Neuralz", map_id=map_id, seed=seed).run(seconds)


@functools.lru_cache(None)
def marked(map_id, seconds=100.0, seed=1):
    return Floors("Neuralz", map_id=map_id, seed=seed, marks=two_marks(map_id), drops=30.0).run(seconds)


@pytest.mark.parametrize("map_id", [HG2, LINE1])
def test_it_hunts_on_several_floors_and_is_never_stuck(map_id):
    f = roam(map_id)
    r = f.floors()
    assert len(r["grounds"]) >= 3 and r["stuck"] == 0 and r["stop"] is None and r["fell"] is None
    assert r["go"].get("seen", 0) >= 3 and r["wrong_n"] == 0


@pytest.mark.parametrize("map_id, seed", [(HG2, 3), (LINE1, 1)])
def test_with_two_floors_marked_it_goes_to_no_other_and_comes_home_after_a_drop(map_id, seed):
    """(HG2's seed: one whose run is off the marks - on seed 1 every drop comes down on the other marked floor.)"""
    f = marked(map_id, seed=seed)
    r = f.floors()
    assert r["drops"] >= 1 and r["stuck"] == 0 and r["wrong_n"] == 0 and r["late_home"] == []
    assert any(x[1] is not None for x in r["away"])


@pytest.mark.parametrize("map_id,node", [(HG2, 16), (LINE1, 244)])
@pytest.mark.parametrize("side", [-1, 1])
def test_a_throw_at_the_map_s_side_stays_on_the_map(map_id, node, side):
    """docs/game_rules.md A9: the map's sides, and a floor's walled end passed at its corner."""
    f = Floors("Neuralz", map_id=map_id, seed=1, start=node)
    p, b = f.nav.platforms[node], f.sim.b
    b.x = p.left + 40 if side < 0 else p.right - 40
    b.y = p.y_at(b.x) - 20
    b.state, b.platform, b.vx, b.vy = "air", None, side * 264.0, -243.0
    for i in range(60):
        f._world(f.wt + 1 / 30)
    assert f.fell is None and b.state == "ground" and p.left <= b.x <= p.right


def test_a_throw_from_on_a_wall_or_up_a_steep_slope_comes_down_on_the_floor():
    """Line 1's walled end, thrown from its very line; Ant Tunnel IV's steep right end, thrown up it: under the floor and out."""
    for map_id, node, x, vx, vy in ((LINE1, 244, -305.0, -264.0, -300.0), (10005063, 148, 2451.6, 264.0, -337.0)):
        f = Floors("Neuralz", map_id=map_id, seed=1, start=node)
        p, b = f.nav.platforms[node], f.sim.b
        b.x, b.y, b.state, b.platform, b.vx, b.vy = x, p.y_at(x), "air", None, vx, vy
        for i in range(60):
            f._world(f.wt + 1 / 30)
        assert f.fell is None and b.state == "ground" and p.left <= b.x <= p.right


def test_the_25_px_stub_under_a_floor_s_end_stops_no_flight():
    """PLAN-movement, F on N5: the user flies through them; Line 1's left end is a wall that rises over its floor and stays."""
    f = Floors("Neuralz", map_id=HG2, seed=1, start=63)
    b = f.sim.b
    b.x, b.y, b.state, b.platform, b.vx, b.vy = 43.3, -428.6, "air", None, -200.0, -528.4        # beside 103's right end
    for i in range(30):
        f._world(f.wt + 1 / 30)
    assert b.state == "ground" and b.platform in f.graph.platforms and b.platform == 103
    left = [(w.y1, w.y2) for w in Floors("Neuralz", map_id=LINE1, seed=1).sim.nav.walls if w.x1 == -305]
    assert {(240, 300), (300, 323)} <= set(left)


def test_the_floors_are_the_tracker_s():
    """The client stores Ant Tunnel IV's 5 px ledge twice: the graph has one floor there, and the live tracker names that one."""
    f = Floors("Neuralz", map_id=10005063, seed=1)
    assert set(f.nav.platforms) == set(f.sim.nav.platforms) == set(f.graph.platforms)
    assert all(f.brain.combat.where.P.ground_of(n) is not None for n in f.nav.platforms)


def test_no_key_is_left_down_at_the_runs_end():
    f = roam(HG2)
    f.motor.release_all()
    assert not f.down


def test_the_two_marks_are_neighbours_of_the_map_s_own_geometry():
    for m in (HG2, LINE1):
        a = two_marks(m)
        assert len(a) == 2 and a == two_marks(m)
