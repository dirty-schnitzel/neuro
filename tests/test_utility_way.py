"""brain/utility/way.py (PLAN-movement step MV-1; deleted in MV-3): the links a `go` may use, the seconds from where we
are, and one go under way on the old mover - in the movement simulator."""
import dataclasses
import random
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from neuro.brain.utility.places import Places
from neuro.brain.utility.way import WINDOW, Roads, Way
from neuro.config import Config, Nav
from neuro.humanize import Humanizer
from neuro.nav.selfstate import SelfState
from neuro.nav.sim import Sim, SimDriver
from neuro.track.graph import NONE, Graph, build_edges

MCW = Path(__file__).resolve().parents[1] / "assets" / "mcw"
LINE1, SWAMP, ANT4, HG2 = 10003061, 10003111, 10005063, 10001011
FLOORS = {HG2: (168, 132, 86, 58, 16)}
CFG = Config().utility
_made = {}


def roads(map_id) -> Roads:
    if map_id not in _made:
        g = Graph.for_map(map_id, MCW, edges=False)
        p = Places(g, CFG)
        p.cut(400.0)
        _made[map_id] = Roads(p, Nav())
    return _made[map_id]


# ---- the links a way may use -----------------------------------------------------------------------------------------
@pytest.mark.parametrize("map_id", [LINE1, SWAMP, ANT4, HG2])
def test_no_fall_no_narrow_window_no_rope_without_a_floor_at_its_top(map_id):
    r = roads(map_id)
    g = r.places.g
    kinds = Counter(k.kind for k in r.nav.links)
    assert kinds["fall"] == 0 and kinds["drop"] and kinds["jump"]
    blind = {-1 - i for i, t in enumerate(g.rope_top_node) if t == NONE}
    for k in r.nav.links:
        assert not {k.src, k.dst} & blind
        if k.kind in ("jump", "drop", "grab", "leap"):
            assert k.hi - k.lo >= WINDOW
        if k.kind == "walk":
            assert r.places.ground_of(k.src) == r.places.ground_of(k.dst)
    assert bool(blind) == (map_id == HG2)
    every = build_edges(g, Nav()).nav.links
    assert {(k.kind, k.src, k.dst) for k in r.nav.links if k.kind in ("exit", "descend", "let_go")} == \
        {(k.kind, k.src, k.dst) for k in every if k.kind in ("exit", "descend", "let_go") and not {k.src, k.dst} & blind}


def test_no_drop_through_a_floor_the_client_forbids():
    """docs/game_rules.md A2 (the user, 2026-12-23): down + jump does nothing on a `forbidFallDown` floor."""
    r = roads(LINE1)
    g = r.places.g
    no = {int(n) for n in g.seg_node[g.seg_forbid]}
    assert no and any(k.kind == "drop" and k.src in no for k in build_edges(g, Nav()).nav.links)
    assert not any(k.kind == "drop" and k.src in no for k in r.nav.links)


@pytest.mark.parametrize("map_id", [LINE1, SWAMP, ANT4, HG2])
def test_every_ground_with_spawn_points_reaches_every_other(map_id):
    r = roads(map_id)
    p = r.places
    k = sorted({int(p.ground[i]) for i in p.spawn_place if i >= 0})
    for a in k:
        node = p.grounds[a].nodes[0]
        x = p.g.platforms[node].clamp((p.grounds[a].lo + p.grounds[a].hi) / 2)
        secs = r.secs(node, x)
        for b in k:
            mine = np.isin(p.ground[p.point_place], [b])
            assert np.isfinite(secs[mine]).any(), f"no way from {node} to the ground of {p.grounds[b].nodes}"


# ---- the seconds -----------------------------------------------------------------------------------------------------
def test_the_seconds_are_the_old_movers_own_route_and_the_walk_to_the_point():
    """`secs` in one search = NavMap.route's seconds to each point, never more (route keeps one place a node on its way)."""
    r = roads(HG2)
    p, rng = r.places, random.Random(3)
    for node, x in ((16, 500.0), (86, 300.0), (168, 700.0)):
        secs = r.secs(node, x)
        for i in rng.sample(range(len(p.px)), 40):
            got = r.nav.route(node, x, int(p.point_node[i]), float(p.px[i]), with_cost=True)
            if got is None:
                assert secs[i] == np.inf
                continue
            want = got[1] + (abs(p.px[i] - x) / 125.0 if p.point_node[i] == node else 0.0)
            assert secs[i] <= want + 0.01 and secs[i] >= want - 1.5
    assert secs[(p.point_node == 168)].min() < 0.2


def test_the_seconds_from_a_rope_start_at_its_height():
    r = roads(HG2)
    rope = next(k.src for k in r.nav.links if k.kind == "exit")
    top, bottom = r.nav.rope(rope).top, r.nav.rope(rope).bottom
    up = next(k.dst for k in r.nav.links if k.kind == "exit" and k.src == rope)
    at = r.places.point_node == up
    assert r.secs(rope, top + 10)[at].min() < r.secs(rope, bottom - 10)[at].min()


def test_new_facts_give_new_links_without_stopping_the_tick():
    g = Graph.for_map(HG2, MCW, edges=False)
    p = Places(g, CFG)
    p.cut(250.0)
    r = Roads(p, Nav())
    was = r.nav
    r.follow(Nav())
    assert r.nav is was and not r.building                      # the same facts: nothing is built
    r.follow(Nav(walk_speed=150.0))
    assert r.nav is was                                         # ... the old links serve until the new are ready
    r.wait()
    r.follow(Nav(walk_speed=150.0))
    assert r.nav is not was and r.nav.cfg.walk_speed == 150.0
    r.follow(Nav())
    assert r.nav is was                                         # a buff's end: kept, not built again


# ---- one go under way ------------------------------------------------------------------------------------------------
def drive(r, sim, node, x, seed, limit=40.0, meddle=None):
    rng, drv = random.Random(seed), SimDriver()
    way = Way(r.nav, node, x, Humanizer(seed=seed))
    t, nxt, hist, yields = 0.0, 0.0, [], []
    while t < limit:
        b = sim.step(drv.keys(t), 0.005)
        hist.append((t, b.x, b.y, b.state, b.platform, b.rope, b.vx, b.vy))
        t += 0.005
        if t >= nxt:
            h = [e for e in hist if e[0] <= t - 0.06][-1:] or hist[:1]
            _, bx, y, st, pl, rp, vx, vy = h[0]
            hist = hist[-100:]
            if meddle is not None:
                meddle(t, way, sim)
            if way.step(t, SelfState(t, bx + rng.gauss(0, 1), y, "tag", st, pl, rp, vx, vy), drv) != "run":
                break
            yields.append((way.leavable(t, {"ground": "stand"}.get(st, st)), b.state))
            nxt = t + rng.uniform(0.028, 0.04)
    return way, yields


@pytest.mark.parametrize("a, b", [(16, 58), (58, 86), (86, 132), (132, 168), (168, 132), (132, 86), (86, 58), (58, 16),
                                  (16, 168), (168, 16)])
def test_a_go_gets_to_every_long_floor(a, b):
    r = roads(HG2)
    done = 0
    for seed in range(4):
        rng = random.Random(100 * a + b + seed)
        p, q = r.nav.platforms[a], r.nav.platforms[b]
        x = q.left + 60 + rng.random() * (q.right - q.left - 120)
        sim = Sim(r.nav, a, p.left + 60 + rng.random() * (p.right - p.left - 120))
        way, _ = drive(r, sim, b, x, seed)
        done += way.status == "done" and sim.b.platform == b and abs(sim.b.x - x) <= 30
    assert done >= 3, f"{a} -> {b}: {done} of 4"


def test_a_go_is_left_on_the_ground_or_a_rope_never_in_the_air_or_with_a_jump_on_its_way():
    r = roads(HG2)
    way, yields = drive(r, Sim(r.nav, 16, 600.0), 168, 600.0, 5)
    assert way.status == "done"
    assert any(y and st == "ground" for y, st in yields) and any(y and st == "rope" for y, st in yields)
    in_air = [y for y, st in yields if st == "air"]
    assert in_air and sum(in_air) <= 0.25 * len(in_air)         # (the picture is 0.06 s old: a landing or take-off's edge)


def test_a_move_that_lands_elsewhere_plans_again_and_bans_nothing():
    """Thrown onto another floor three times on its way: it goes on from there, with every link still in use; each such move
    is told by its link."""
    r = roads(HG2)
    thrown = []

    def meddle(t, way, sim):
        if len(thrown) < 3 and t > 1.5 * (len(thrown) + 1) and sim.b.state == "air":
            q = r.nav.platforms[58 if len(thrown) % 2 else 86]
            sim.b.x, sim.b.y = (q.left + q.right) / 2, q.y_at((q.left + q.right) / 2) - 2.0
            thrown.append(t)
    way, _ = drive(r, Sim(r.nav, 16, 300.0), 168, 600.0, 7, limit=60.0, meddle=meddle)
    assert len(thrown) == 3 and way.status == "done"
    assert not way.travel.avoid and all(n < 2 for n in way.travel.fails.values())
    assert not any(e[1] == "blacklisted" for e in way.travel.events)
    news = way.news()
    assert news and all(k is None or k.kind for k, _ in news) and way.news() == []


def test_a_link_that_failed_twice_is_used_again():
    r = roads(HG2)
    way = Way(r.nav, 132, 600.0, Humanizer(seed=1))
    s, d = SelfState(0, 600.0, r.nav.platforms[86].y_at(600.0), "tag", "ground", 86), SimDriver()
    way.step(0.0, s, d)
    k = way.travel.move.link
    for i in range(4):
        way.travel.move.status, way.travel.move.reason = "failed", "test"
        way.step(0.1 * (i + 1), s, d)
    assert way.status == "run" and way.travel.move.link == k and not way.travel.avoid
    assert [x[0] for x in way.news()] == [k] * 4


def test_a_move_that_stands_still_short_of_its_run_up_runs_from_there_and_then_plans_again():
    """moves.run_up calls 6-18 px short "close enough" and neither walks nor runs: until its timeout, 2-3 s."""
    r = roads(HG2)
    way = Way(r.nav, 16, 170.0, Humanizer(seed=1))
    d = SimDriver()
    s = lambda t, x: SelfState(t, x, r.nav.platforms[34].y_at(x), "tag", "ground", 34)            # noqa: E731
    way.step(0.0, s(0.0, 47.5), d)
    m = way.travel.move
    m.phase, m.nudges, m.x_t, m.x_s = "approach", 2, 47.5, 47.5 + 14.0
    m.dir = 1 if m.dir == 0 else m.dir
    t = 0.0
    while m.phase == "approach" and t < 3.0:
        t += 1 / 30
        way.step(t, s(t, 47.5), d)
    assert t < 0.7 and way.travel.move is m and m.phase == "run" and not way.news()
    m.phase = "approach"
    while way.travel.move is m and t < 3.0:
        t += 1 / 30
        way.step(t, s(t, 47.5), d)
    assert t < 1.5 and way.status == "run" and any("stood still" in what for _, what in way.news())


def test_a_last_walk_the_old_mover_ends_short_of_its_x_is_there():
    """moves.walk_to is done up to 22 px short ("close enough"), Travel within 10 only: it walked again until its 3 s ran out."""
    r = roads(HG2)
    way = Way(r.nav, 16, 170.0, Humanizer(seed=1))
    d, t = SimDriver(), 0.0
    while way.status == "run" and t < 4.0:
        t += 1 / 30
        way.step(t, SelfState(t, 155.0, r.nav.platforms[16].y_at(155.0), "tag", "ground", 16), d)
    assert way.status == "done" and t < 2.0 and not d.want


def test_a_seam_is_walked():
    r = roads(SWAMP)
    sim = Sim(r.nav, 83, 100.0)
    way, _ = drive(r, sim, 47, 450.0, 2)
    assert way.status == "done" and sim.b.platform == 47
    assert [m[0] for m in way.travel.log] == ["walk", "walk_to"]


@pytest.mark.parametrize("walk", [125.0, 152.0])
@pytest.mark.parametrize("kind", ["jump", "grab"])
def test_a_running_take_off_jumps_at_a_told_40_px_a_second_whatever_the_walk_speed(walk, kind):
    """The told speed is 0.1 s old: at a told 90 px/s a run-up of 20-40 px was over, and the move went back to run again."""
    r = roads(HG2)
    k = next(k for k in r.nav.links if k.kind == kind and k.dir > 0)
    y = r.nav.platforms[k.src].y_at
    nav = dataclasses.replace(r.nav.cfg, walk_speed=walk)
    for told, x_off, jumps in ((39.0, 0.0, False), (41.0, 0.0, True), (41.0, -12.0, False), (89.0, 0.0, True)):
        way = Way(r.nav, k.dst if k.dst >= 0 else k.src, 0.0, Humanizer(seed=1), run_up=CFG.run_up_px_s)
        tr = way.travel
        tr.route = [k]
        tr._next(0.0, SelfState(0.0, k.lo, y(k.lo), "tag", "ground", k.src))
        m = tr.move
        m.nav.cfg, was = nav, m.nav.cfg
        try:
            m.x_t, m.w_lo, m.w_hi, m.phase = (k.lo + k.hi) / 2, k.lo, k.hi, "run"
            x = m.x_t + x_off
            wish = m.step(0.1, SelfState(0.1, x, y(x), "tag", "ground", k.src, None, told, 0.0))
        finally:
            m.nav.cfg = was
        assert ([t[0] for t in wish.taps] == ["jump"]) == jumps == (m.phase == "air"), (told, x_off)
        assert wish.hold == {"right"}


def test_the_old_movers_own_run_up_is_not_changed():
    """brain v2 and `goto` run on moves.py and travel.py as they are."""
    from neuro.brain.travel import Travel
    r = roads(HG2)
    k = next(k for k in r.nav.links if k.kind == "jump" and k.dir > 0)
    s = SelfState(0.0, k.lo, r.nav.platforms[k.src].y_at(k.lo), "tag", "ground", k.src)
    tr = Travel(r.nav, k.dst, None, Humanizer(seed=1))
    tr.route = [k]
    tr._next(0.0, s)
    assert "run_up" not in vars(tr.move)
