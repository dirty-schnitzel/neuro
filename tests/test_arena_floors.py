"""The brain on whole maps in the arena with several floors (tests/arena_floors.py), short runs: the gate's own are
tools/brain/where_arena.py's (PLAN-movement step MV-1)."""
import functools
import math

import pytest

import arena_floors as AF
from arena_floors import Floors, two_marks

HG2, LINE1, ANT4 = 10001011, 10003061, 10005063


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


@pytest.mark.parametrize("map_id", [HG2, LINE1])
def test_with_two_floors_marked_it_goes_to_no_other_and_comes_home_after_a_drop(map_id):
    """(Until a run comes home, twelve at most: in two of three every drop comes down on the other marked floor.)"""
    home = 0
    for seed in range(1, 13):
        r = marked(map_id, seed=seed).floors()
        assert r["stuck"] == 0 and r["wrong_n"] == 0 and r["late_home"] == [], seed
        home += r["drops"] >= 1 and any(x[1] is not None for x in r["away"])
        if home:
            break
    assert home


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


# ---- the world as measured (PLAN-movement MV-2) ------------------------------------------------------------------------
def still(f, node=None, dx=100.0):
    """One mob left, standing `dx` px from us; -> it."""
    m = f.mobs[0]
    f.mobs, f.cap = [m], 1
    b, p = f.sim.b, f.nav.platforms[f.node]
    m.update(node=f.node, x=b.x + dx, y=p.y_at(b.x + dx), home=b.x + dx, fly=False, dir=0, way=0, leg_until=1e9, left=9, hits=9)
    return m


@pytest.mark.parametrize("map_id, cap", [(HG2, 15), (LINE1, 16), (ANT4, 33)])
def test_the_map_fills_to_its_capacity_or_to_the_fill_given(map_id, cap):
    """docs/game_rules.md E2: the footholds without the walls; the census of the footage 13.6, 16.8 and 36.2 / 27.5. The fill is an input of a run."""
    assert len(Floors("Neuralz", map_id=map_id).mobs) == Floors("Neuralz", map_id=map_id).cap == cap
    f = Floors("Neuralz", map_id=map_id, cap=12)
    assert len(f.mobs) == 12


def test_a_round_on_a_full_map_waits_for_a_death_and_falls_within_a_second_of_it():
    f = Floors("Neuralz", map_id=HG2, seed=2)
    f.safe_until = 1e9
    f._world(20.0)
    assert f.last_round == 0.0 and f.next_round == float("inf")
    m = f.mobs[3]
    m["left"] = 1
    while m["state"] != "dying":                                        # (a star in 38 does nothing)
        f._land(m)
    f._world(21.1)
    assert 20.0 <= f.last_round <= 21.05 and sum(x["state"] != "dying" for x in f.mobs) == f.cap
    f.mobs[0]["left"] = 1
    while f.mobs[0]["state"] != "dying":
        f._land(f.mobs[0])
    t = f.last_round
    f._world(t + 7.05)
    assert f.last_round == t
    f._world(t + 7.10)                                                  # one died since: 7.083 s after the last
    assert f.last_round == pytest.approx(t + 7.083, abs=0.006)


def test_a_mob_takes_the_blows_its_kind_took_on_the_characters_recordings():
    f = Floors("Neuralz", map_id=HG2)
    n = {k: {f._hits(k) for _ in range(300)} for k in (3, 6, 13)}
    assert n[3] == {1} and n[6] == {1, 2} and n[13] == {2, 3}
    ref = Floors("recorded/Beeperz-2026-12-10", power=200, map_id=LINE1, active=("Haste", "Claw Booster"))
    v = [ref._hits(14) for _ in range(1000)]
    assert v.count(1) > 960                                             # (the reference kills Line 1's mob with one cast)
    kinds = {m["kind"] for m in Floors("Neuralz", map_id=ANT4).mobs}    # kinds no recording of Neuralz has: by their HP
    g = Floors("Neuralz", map_id=ANT4)
    assert kinds and all(g._hits(k) == math.ceil(g.reg[f"mob.{k}.hp"] / g.cast_power - 1e-9) for k in kinds if k not in g.blows)


def test_a_mob_that_outlives_a_hit_slides_back_is_held_and_comes_at_us():
    came = 0
    for seed in range(1, 21):
        f = Floors("Neuralz", map_id=HG2, seed=seed)
        m = still(f, dx=150.0)
        f.safe_until = 1e9
        x = m["x"]
        while m["state"] != "hit":
            f._land(m)
        f._world(0.55)
        assert m["x"] == pytest.approx(x + 19.0, abs=0.6)
        f._world(1.25)
        came += m["x"] < x + 19.0 - 5.0
    assert came >= 17


def test_a_mobs_hit_takes_hp_on_a_rope_and_does_not_throw_us_off():
    """docs/game_rules.md B2 (the user's OK, 2026-12-24)."""
    f = Floors("Neuralz", map_id=HG2)
    f.HIT_SHARE = 1.0
    r = f.body.map.ropes[0]
    y = (r.top + r.bottom) / 2
    f.body.put(3, r.x, y, node=-1)
    f._touch(0.0, still(f))
    f._world(0.5)
    assert f.hits_taken == 1 and f.hp < f.hp_max and not f.thrown and (f.sim.b.state, f.sim.b.y) == ("rope", y)


def test_the_brain_sees_the_picture_late_and_its_clock_is_the_arrival_less_the_cards_delay():
    f = Floors("Neuralz", map_id=HG2, seed=3)
    f.film = []
    was, xs = f._move, []

    def move(t):
        was(t)
        xs.append((t, f.sim.b.x, f.sim.b.y))
    f._move = move
    f.run(12.0)
    seen = [(i / 30, r["obs"]) for i, r in enumerate(f.film) if r["obs"]["me_map"]]
    for arrival, o in seen[30:]:                                        # each look shows the world 40 ms before it came
        t, x, y = min(xs, key=lambda q: abs(q[0] - (arrival - 0.040)))
        assert abs(o["me_map"][0] - x) <= 1.5 and abs(o["me_map"][1] - y) <= 4.0
        assert arrival - o["t"] == pytest.approx(f.L, abs=0.03)
    assert f.late_stop is None and all(r["timings"]["u"]["fg"] in (None, "combat", "potion.hp", "potion.mp") for r in f.film)


def test_the_picture_is_the_games_cameras_the_floor_below_is_not_in_it():
    """docs/game_rules.md J. Until 2026-12-24 the arena drew our feet at 385 px and showed the floor under ours, which the game shows on 2 % of the looks."""
    f = Floors("Neuralz", map_id=HG2, start=58)
    f.cap, f.mobs = 0, []
    f._world(2.0)
    (x0, y0, x1, y1), _ = f.picture()
    assert (x1 - x0, y1 - y0) == (1366.0, 700.0) and 490 <= f.sim.b.y - y0 <= 548
    ground, above = f.nav.platforms[16], f.nav.platforms[86]
    assert ground.y_at((ground.left + ground.right) / 2) - 20 > y1 and y0 < above.y_at((above.left + above.right) / 2) - 20 < y1


def test_our_tag_is_hidden_where_the_recording_says_and_nowhere_on_a_map_without_one():
    f = Floors("Neuralz", map_id=HG2)
    cell, (n, u) = max(f.cells.items(), key=lambda kv: kv[1][1] / kv[1][0])
    us, k = {"x": 60.0 * cell[0] + 30, "y": 60.0 * cell[1] + 30, "place": "stand"}, 0
    for _ in range(200):
        f.hole_cell = None
        f.hidden = 0
        k += f._tag_hidden(us)
    assert k > 40
    g = Floors("Neuralz", map_id=LINE1)
    assert not any(g._tag_hidden(dict(us, x=60.0 * i)) for i in range(300))


def test_a_death_and_our_hp_are_told_late():
    f = Floors("Neuralz", map_id=HG2)
    m = still(f)
    m["left"] = 1
    f.wt = 5.0
    while m["state"] != "dying":
        f._land(m)
    assert f._view()[1][0].state == "hit"
    f.wt = 5.0 + f.DEAD_LOOK_S + 0.01
    assert f._view()[1][0].state == "dying"
    f.HIT_SHARE = 1.0
    f._touch(f.wt, m)
    assert f._view()[0]["hp"][0] == f.hp_max > f.hp
    f.wt += f.HP_S + 0.01
    assert f._view()[0]["hp"][0] == f.hp


def test_the_25_px_stub_under_a_floor_s_end_stops_no_flight():
    """PLAN-movement, F on N5: the user flies through them; Line 1's left end is a wall that rises over its floor and stays."""
    f = Floors("Neuralz", map_id=HG2, seed=1, start=63)
    b = f.sim.b
    b.x, b.y, b.state, b.platform, b.vx, b.vy = 43.3, -428.6, "air", None, -200.0, -528.4        # beside 103's right end
    for i in range(30):
        f._world(f.wt + 1 / 30)
    assert b.state == "ground" and b.platform in f.graph.platforms and b.platform == 103
    left = [w for w in Floors("Neuralz", map_id=LINE1, seed=1).body.map.walls if w[0] == -305]
    assert any(top <= 240 and bottom >= 323 for _, top, bottom, _ in left)


def test_the_floors_are_the_tracker_s():
    """The client stores Ant Tunnel IV's 5 px ledge twice: the graph has one floor there, and the live tracker names that one."""
    f = Floors("Neuralz", map_id=10005063, seed=1)
    assert set(f.nav.platforms) == set(f.sim.nav.platforms) == set(f.graph.platforms)
    assert all(f.brain.combat.where.P.ground_of(n) is not None for n in f.nav.platforms)


def test_no_key_is_left_down_at_the_runs_end():
    assert roam(HG2).let_go() == []


def test_the_two_marks_are_neighbours_of_the_map_s_own_geometry():
    for m in (HG2, LINE1):
        a = two_marks(m)
        assert len(a) == 2 and a == two_marks(m)
