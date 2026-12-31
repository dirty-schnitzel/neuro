"""brain/utility/mover.py (PLAN-movement V10, step MV-3): a way as legs on the Motor's gestures, in tests/mover_world.py - a fake clock, the body model as
our body, a picture 67 ms old. Every link of the real maps: tools/nav/sim_links.py; the Combat goal's side: tests/test_utility_go.py; the climb to a
height for a rest: tests/test_utility_rest.py."""
import contextlib
import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from mover_world import World
from neuro.brain.utility.mover import TOL, Mover, Takes
from neuro.config import Config
from neuro.humanize import Humanizer
from neuro.nav.body import AIR, ROPE, STAND
from neuro.runtime.hunt_utility import Hands
from neuro.track.graph import Graph
from test_body import fh
from test_links import the_map
from test_utility import off, on

ROOT = Path(__file__).resolve().parents[1]
# a floor (1) at y 600 with a step (2) 65 px over it, a platform (3) 200 px up with a rope down to the floor (-1 at x 500), one more (4) beside it
FLOORS = (fh(1, 0, 600, 1000, 600), fh(2, 700, 535, 850, 535), fh(3, 300, 400, 800, 400), fh(4, 860, 400, 1000, 400))
G = Graph(the_map(*FLOORS, ropes=((500, 400, 575),)), edges=False)
LONG = Graph(the_map(fh(1, 0, 600, 1000, 600), fh(3, 300, 300, 800, 300), fh(5, 820, 300, 1000, 300), ropes=((500, 300, 575), (900, 300, 575), (640, 200, 520))), edges=False)


def went(w):
    return [(k["kind"], k["src"], k["dst"]) for k in w.moves]


def in_air(w):
    """Our own movement keys that the game took while we were in the air, but a gesture's: the jump key's up, up on a rope's jump, down's and up's end."""
    return [(round(t, 3), r, d) for t, r, d, mode in w.sent if mode == "air" and r in ("left", "right", "jump", "up", "down")]


# ---- each kind of link ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("src, x, dst, to, kinds", [
    (1, 600, 2, 780, {"jump"}), (1, 300, 3, 420, {"grab"}), (3, 700, 1, 650, {"drop", "jump", "fall"}), (3, 700, 4, 930, {"jump"}),
    (4, 900, 99, 700, {"drop", "jump", "fall"}), (2, 780, 1, 300, {"drop", "fall", "jump"})])
def test_every_way_ends_at_its_place_at_the_first_try_and_still(src, x, dst, to, kinds, seed):
    w = World(G, seed=seed).put(src, x).rest(0.3).go(dst, to).run()
    assert w.m.status == "done" and w.b.node == dst and abs(w.b.x - to) <= TOL + 2, (w.b.node, w.b.x, w.log)
    assert w.log == [] and all(k["ok"] for k in w.moves) and {k["kind"] for k in w.moves} & kinds
    w.advance(w.now + 0.5)
    assert w.b.vx == 0 and not w.motor.held()


@pytest.mark.parametrize("seed", range(4))
def test_down_a_rope_it_leaves_by_a_leap_and_never_with_down_held(seed):
    w = World(LONG, seed=seed).put(3, 520)
    w.b.node = 3
    w.rest(0.3)
    net = w.ways.net
    leap = next(k for k in net.links if k.kind == "leap" and k.src == -1 and k.dst == 1 and k.side == 1)
    down = next(k for k in net.links if k.kind == "down" and k.src == 3 and k.dst == -1)
    w.go(1, 700)
    w.m._force([(down, None), (leap, None)])
    w.run()
    assert went(w)[:2] == [("down", 3, -1), ("leap", -1, 1)] and w.log == [] and w.b.node == 1
    jump = next(e for e in w.downs("jump"))
    held = [r for r in ("down",) if [d for t, q, d, _ in w.sent if q == r and t <= jump[0]][-1]]
    assert held == []


def test_up_a_rope_and_out_at_its_top_the_walk_goes_on():
    w = World(G).put(1, 380).rest(0.3).go(3, 700)
    w.m._force([(next(k for k in w.ways.net.links if (k.kind, k.src, k.dst, k.side) == q), None) for q in (("grab", 1, -1, 1), ("top", -1, 3, 0))])
    w.run()
    assert went(w) == [("grab", 1, -1), ("top", -1, 3)] and w.log == []
    out = next(t for t, m in w.modes if m == STAND and t > w.moves[0]["t"] + 0.5)
    walk = [t for t, r, d, _ in w.sent if r == "right" and d and t > w.moves[0]["t"] + 0.3]
    assert walk and walk[0] < out + 0.1                                 # the walk key is down as we stand


# ---- the take-off -----------------------------------------------------------------------------------------------------------
def test_the_walk_key_stays_down_from_the_first_step_through_the_take_off():
    for seed in range(6):
        w = World(G, seed=seed).put(1, 100).rest(0.3).go(3, 420).run()
        k = w.moves[0]
        ups = [t for t, r, d, _ in w.sent if r == "right" and not d and t < k["key"]]
        assert k["kind"] == "grab" and ups == [] and abs(k["v"]) > 0.95 * w.reg["us.walk_speed"]


def test_the_take_offs_spread_as_the_users_and_the_up_key_goes_with_the_distance():
    walk, far, up = None, [], []
    for seed in range(60):
        w = World(G, seed=seed, humanize=True).put(1, 200 + seed).rest(0.1).go(3, 420).run(8.0)
        k = w.moves[0]
        assert k["kind"] == "grab" and k["ok"]
        link = w.ways.net.find("grab", 1, k["x"], 1, -1, slack=8.0)
        walk = w.reg["us.walk_speed"]
        far.append((link.hi - k["x"]) / walk)
        up.append(next(t for t, r, d, _ in w.sent if r == "up" and d) - next(t for t, r, d, _ in w.sent if r == "jump" and d))
    own = np.array(json.loads((ROOT / "styles" / "user.move.json").read_text(encoding="utf-8"))["takeoff"]["grab"])
    assert abs(np.median(far) - np.median(own[:, 0])) < 0.05 and np.std(far) > 0.7 * np.std(own[:, 0])
    assert np.corrcoef(far, up)[0, 1] > 0.15 and len({round(v, 4) for v in up}) == 60
    lag1 = np.corrcoef(far[:-1], far[1:])[0, 1]
    assert abs(lag1) < 0.35                                             # no memory of the try before


def test_a_take_off_the_forecast_calls_missed_or_unsure_is_never_played(monkeypatch):
    """Every draw at the window's very edge first: drawn again until one lands."""
    w = World(G, seed=3).put(1, 100).rest(0.2).go(3, 420)
    real, n = Mover._said, []

    def said(self, b, log):
        e = real(self, b, log)
        n.append(1)
        return e._replace(sure=False) if len(n) <= 3 else e
    monkeypatch.setattr(Mover, "_said", said)
    w.run()
    assert w.m.redraws >= 3 and w.moves[0]["ok"] and [k["kind"] for k in w.moves].count("grab") == 1


def test_a_take_off_is_planned_in_the_certain_part_of_its_window_alone():
    w = World(G).put(1, 100).rest(0.1).go(3, 420)
    k = w.ways.net.find("grab", 1, 440.0, 1, -1)
    lo, hi = k.sure
    assert k.lo <= lo < hi <= k.hi and hi - lo < k.hi - k.lo           # (15-25 px behind the flight's top nobody can tell)
    t = Takes(w.ways.takes, on(4))
    xs = [w.m._draw(k, lo, hi, t)[0] for _ in range(300)]
    assert min(xs) >= lo and max(xs) <= hi and np.std(xs) > 8


def test_past_its_window_it_goes_back_once_not_to_and_fro():
    w = World(G, seed=2).put(1, 480).rest(0.2).go(3, 420).run()         # beside the rope: too near for a running jump from the left
    turns = [r for t, r, d, _ in w.sent if d and r in ("left", "right") and t <= w.moves[0]["key"]]
    assert w.log == [] and w.m.status == "done" and len(turns) <= 2


# ---- keys in the air, choices in the air ----------------------------------------------------------------------------------
@pytest.mark.parametrize("graph, src, x, dst, to", [(G, 1, 300, 4, 930), (LONG, 1, 200, 5, 950), (G, 4, 950, 1, 100)])
def test_no_key_goes_down_in_the_air_but_the_gestures_own(graph, src, x, dst, to):
    for seed in range(4):
        w = World(graph, seed=seed).put(src, x).rest(0.2).go(dst, to).run()
        assert w.m.status == "done"
        odd = [e for e in in_air(w) if e[2] and e[1] != "up"]
        assert odd == [], (seed, odd)
        for t, r, d in in_air(w):
            if r == "up" and d:                                         # up: a rope's jump alone
                assert any(k["kind"] in ("grab", "leap") and 0 < t - k["key"] < 1.2 for k in w.moves)


def test_a_way_is_left_on_the_ground_or_a_rope_never_with_a_jump_on_its_way():
    w = World(G, seed=5).put(1, 300).rest(0.2).go(3, 700)
    seen = []
    while w.m.status == "run" and w.now < 20:
        w.look()
        seen.append((w.m.leavable(w.s.t, w.s.place), NAMES[w.b.mode], w.s.place, w.motor.busy("jump")))
    assert any(a and b == "stand" for a, b, *_ in seen) and any(a and b == "rope" for a, b, *_ in seen)
    assert not any(a and (p == "air" or j) for a, _, p, j in seen)


NAMES = {STAND: "stand", AIR: "air", ROPE: "rope"}


def test_stopped_before_its_jump_key_the_jump_is_taken_back():
    from neuro.runtime.hunt_utility import Hands
    w = World(G, seed=5).put(1, 100).rest(0.2).go(3, 420)
    while w.m.fly is None:
        w.look()
    w.m.stop(Hands(w.motor))
    w.m = None
    w.run(1.0)
    assert not w.downs("jump") and not w.downs("up") and w.motor.want == {"right"}


# ---- when it goes wrong --------------------------------------------------------------------------------------------------------
def test_a_jump_key_the_game_does_not_take_is_seen_and_made_again():
    w = World(G, seed=1).put(1, 100).rest(0.2)
    w.lose("jump")
    w.go(3, 420).run()
    assert w.m.status == "done" and len(w.log) == 1 and "no take-off" in w.log[0][3] and w.log[0][2].kind == "grab"
    first, second = [e[0] for e in w.downs("jump")][:2]
    assert second - first < 2.5


def test_a_walk_key_the_game_does_not_take_is_pressed_again():
    w = World(G, seed=1).put(1, 100).rest(0.3)
    w.model.delay.last.append(w.lag)                                    # (the delay is known: a flag counts)
    w.model.delay.n = 1
    w.lose("right")
    w.go(1, 700).run(12.0)
    assert w.m.status == "done" and len(w.downs("right")) == 2 and w.downs("right")[1][0] - w.downs("right")[0][0] < 1.0


def test_thrown_onto_another_floor_it_goes_on_from_there():
    w = World(G, seed=4).put(1, 150).rest(0.2).go(3, 600)
    thrown = []

    def meddle(q):
        if not thrown and q.b.mode == AIR:
            thrown.append(q.now)
            q.b.put(AIR, 780.0, 520.0, 0.0, 100.0)
    w.meddle = meddle
    w.run()
    assert thrown and w.m.status == "done" and w.b.node == 3
    assert w.log and w.log[0][2].kind == "grab" and "elsewhere" in w.log[0][3] or "missed" in w.log[0][3]


def test_a_link_that_failed_twice_stays_in_use_and_its_tracks_are_kept():
    w = World(G, seed=1).put(1, 100).rest(0.2)
    w.lose("jump", 3)
    w.go(3, 420).run(40.0)
    assert w.m.status == "done" and len(w.log) >= 2 and w.log[0][2].kind == "grab"        # (a lost press may be a double tap's second)
    bad = [k for k in w.moves if not k["ok"] and k["kind"] == "grab"]
    assert len(bad) >= 2 and all(len(k["track"]) > 5 and k["said"][1] == -1 for k in bad)
    for k in bad:                                                       # both tracks: the one foretold hangs on the rope at its end, the one seen stood
        assert k["foretold"][-1][3:] == [ROPE, -1] and k["track"][-1][3] == STAND


# ---- our tag hidden -----------------------------------------------------------------------------------------------------------
def test_hidden_for_under_a_second_it_goes_on_by_the_model():
    w = World(G, seed=2).put(1, 100).rest(0.4).go(2, 780)
    w.hide = [(1.6, 2.4)]
    w.run()
    assert w.m.status == "done" and w.b.node == 2 and w.now < 9.0


@pytest.mark.parametrize("why", ["long", "a hit"])
def test_hidden_for_longer_or_after_a_change_of_hp_no_take_off(why):
    for seed in range(4):
        w = World(G, seed=seed).put(1, 100).rest(0.4).go(3, 420)
        t0 = w.now + 0.5
        w.hide = [(t0, t0 + 6.0)]

        def meddle(q):
            if why == "a hit" and q.now > t0 + 0.1:
                q.hp = 280
        w.meddle = meddle
        w.run(5.5)
        limit = t0 + (1.0 if why == "long" else 0.1) + w.late + 0.1
        assert not [e for e in w.downs("jump") if e[0] > limit + 0.1], seed


def test_with_the_model_only_logging_a_hidden_tag_is_no_place_and_no_forecast_is_acted_on():
    w = World(G, seed=2, acts=False).put(1, 100).rest(0.4).go(3, 420)
    w.hide = [(w.now + 0.4, w.now + 1.2)]
    while w.now < 2.0:
        w.look()
    assert not w.downs("jump")
    w.run()
    assert w.m.status == "done" and w.m.redraws == 0 and w.model.flags >= 0 and all("said" in k for k in w.moves)


# ---- same keys, never the same hand ---------------------------------------------------------------------------------------------
def test_with_humanizing_off_it_is_deterministic_and_with_it_on_nothing_is_replayed():
    runs = [[(round(t, 6), r, d) for t, r, d, _ in World(G, seed=s, humanize=False).put(1, 100).rest(0.2).go(4, 930).run().sent] for s in (1, 2)]
    assert runs[0] == runs[1] and len(runs[0]) > 6
    a, b = ([(round(t, 4), r, d) for t, r, d, _ in World(G, seed=s).put(1, 100).rest(0.2).go(4, 930).run().sent] for s in (1, 2))
    gaps = lambda v: {round(q[0] - p[0], 4) for p, q in zip(v, v[1:])}                 # noqa: E731
    assert len(gaps(a) & gaps(b)) <= 2


def test_a_drop_on_the_way_is_made_walking():
    """The user stands before 18-31 % of them; the old mover before 95."""
    stood = 0
    for seed in range(20):
        w = World(G, seed=seed).put(3, 780).rest(0.2).go(1, 320).run()
        k = next(k for k in w.moves if k["src"] == 3)
        stood += k["kind"] == "drop" and k["stood"]
        assert w.m.status == "done"
    assert stood <= 8


def test_the_first_side_is_the_side_it_then_walks_and_its_take_off_is_kept():
    for seed in range(8):
        w = World(G, seed=seed).put(1, 650).rest(0.2).go(3, 420)
        side = w.m.first_side(1, 650.0)
        aim = w.m.aim
        w.look().look().look()
        walked = [r for t, r, d, _ in w.sent if d and r in ("left", "right")]
        assert side in (-1, 1) and walked == ["left" if side < 0 else "right"] and w.m.aim is aim


# one floor of two nodes, joined at x 400, a step over each of them
SEAM = Graph(the_map(fh(1, 0, 600, 400, 600), fh(2, 400, 600, 800, 600), fh(3, 500, 535, 700, 535), fh(4, 100, 535, 300, 535)), edges=False)


@pytest.mark.parametrize("joined", [False, True])
@pytest.mark.parametrize("src, x, dst, to, side, seam", [(1, 100, 3, 600, 1, True), (2, 700, 4, 200, -1, True), (1, 100, 2, 700, 1, False), (2, 700, 1, 100, -1, False), (1, 398, 2, 402, 0, False)])
def test_the_first_side_over_a_seam_is_the_side_it_then_walks(src, x, dst, to, side, seam, joined):
    """A way over the seam of a floor of two joined nodes begins with a walk leg (`seam`): no take-off, so with `walk_on_joined` off the walk through the last kill does not
    begin there. A place on the other node of this very ground has no legs, and its side either way."""
    for seed in range(4):
        w = World(SEAM, seed=seed).put(src, x).rest(0.2)
        with switched(w, walk_on_joined=joined):
            legs, _ = w.ways.to(src, float(x), dst, float(to))
            assert [q.link.kind for q in legs][:1] == (["walk"] if seam else [])
            w.go(dst, to)
            got, aim = w.m.first_side(src, float(x)), w.m.aim
            assert got == (side if joined or not seam else 0)
            w.look().look().look()
            walked = [r for t, r, d, _ in w.sent if d and r in ("left", "right")]
            assert walked == {-1: ["left"], 0: [], 1: ["right"]}[side] and (aim is None or w.m.aim is aim)
            assert (aim is not None) == (seam and joined)
            assert w.run().m.status == "done" and abs(w.b.x - to) <= TOL + 2, (seed, w.log)


def test_no_way_there_is_given_up():
    g = Graph(the_map(fh(1, 0, 600, 1000, 600), fh(9, 1500, -300, 1700, -300)), edges=False)
    w = World(g).put(1, 300).go(9, 1600).run(2.0)
    assert w.m.status == "failed" and "no way" in w.m.reason


# ---- the seconds -----------------------------------------------------------------------------------------------------------------
def test_the_seconds_are_the_links_tables_with_the_keys_delay_once():
    w = World(G)
    P, t = w.ways.places, w.ways.table
    got = w.ways.secs(1, 300.0, 0.08)
    raw = t.secs(1, 300.0)[:len(P.px)]
    here = P.point_node == 1
    assert np.allclose(got[~here], raw[~here] + 0.08) and np.allclose(got[here], raw[here] + 0.08 * (raw[here] > 0))
    legs, secs = w.ways.to(1, 300.0, -1, 500.0)
    assert [k.link.kind for k in legs][-1] in ("grab", "hold") and 0.5 < secs < 4.0


def test_new_facts_are_built_beside_the_tick_and_the_way_goes_on():
    from neuro.nav.body import Motion
    w = World(G)
    was, m = w.ways.table, w.ways.net.motion
    w.ways.follow(m._replace(walk=m.walk * 1.2))
    assert w.ways.table is was
    w.ways.nets.wait()
    w.ways.follow(m._replace(walk=m.walk * 1.2))
    assert w.ways.table is not was and isinstance(w.ways.net.motion, Motion)
    w.ways.follow(m)
    assert w.ways.table is was


def test_the_mover_has_its_own_random_numbers_off_or_on():
    assert isinstance(on(3), Humanizer) and off().jitter == 0


# ---- a rope that hangs over another one's top (Line 1's -13 and -5) ---------------------------------------------------------
STACK = Graph(the_map(fh(1, 0, 600, 1000, 600), fh(2, 300, 400, 800, 400), fh(3, 300, 200, 800, 200), ropes=((500, 400, 575), (500, 200, 390))), edges=False)


@pytest.mark.parametrize("dst, to", [(2, 700), (2, 340), (3, 700)])
def test_where_the_next_rope_hangs_over_the_top_it_is_climbed_only_when_the_way_goes_there(dst, to):
    for seed in range(6):
        w = World(STACK, seed=seed).put(1, 300).rest(0.2).go(dst, to).run()
        assert w.m.status == "done" and w.b.node == dst and w.log == [], (seed, went(w), w.log)
        assert any(k[2] == -2 for k in went(w)) == (dst == 3) and len(w.moves) <= 4


def test_down_two_ropes_no_down_key_takes_the_next_rope_by_chance():
    for seed in range(6):
        w = World(STACK, seed=seed)
        net = w.ways.net
        down = next(k for k in net.links if k.kind == "down" and k.src == 3 and k.dst == -2)
        w.put(3, 480).rest(0.2).go(2, 700)
        w.m._force([(down, None)])
        w.run()
        assert w.m.status == "done" and w.b.node == 2 and w.log == [] and [k["kind"] for k in w.moves] == ["down", "leap"]


def test_out_at_a_ropes_top_but_for_the_users_share_of_leaps():
    """REF and K1: of the times they got onto the floor at a rope's top, one in forty by a leap; the table's cheapest is nearly always the leap."""
    n = {"top": 0, "leap": 0}
    for seed in range(50):
        w = World(G, seed=seed).put(1, 380).rest(0.1).go(3, 700).run()
        n[w.moves[1]["kind"]] += 1
    share = json.loads((ROOT / "styles" / "user.move.json").read_text(encoding="utf-8"))["takeoff"]["leap"]["at the top"]
    assert 0.0 < share < 0.1 and n["top"] + n["leap"] == 50 and n["leap"] <= 6


def turns_on_the_rope(w) -> int:
    """How often the climb changed its side, by the keys pressed."""
    v = [r for t, r, d, _ in w.sent if d and r in ("up", "down")]
    return sum(a != b for a, b in zip(v, v[1:]))


@pytest.mark.parametrize("seed", range(6))
def test_leaps_thrown_away_do_not_turn_the_climb_round(monkeypatch, seed):
    """Eight heights drawn and forecast as no good, one after another: the next is drawn on ahead, and the climb turns only at the window's end."""
    good, n = Mover._good, [0]
    monkeypatch.setattr(Mover, "_good", lambda self, k, e, key=None: good(self, k, e, key) and (k.kind != "leap" or n.__setitem__(0, n[0] + 1) or n[0] > 8))
    w = World(LONG, seed=seed).put(-1, 470.0).rest(0.3).go(1, 700)
    w.m._force([(next(k for k in w.ways.net.links if k.kind == "leap" and k.src == -1 and k.dst == 1 and k.side == 1), None)])
    w.run(20.0)
    assert w.m.status == "done" and n[0] > 8 and turns_on_the_rope(w) <= 2, turns_on_the_rope(w)


def test_from_a_rope_just_caught_the_leap_is_drawn_on_up_it_while_there_is_room():
    """K1: 8 turns between up and down an hour, never two running; the mover made 39, caught with up held and its leap drawn lower."""
    n = 0
    for seed in range(24):
        w = World(LONG, seed=seed).put(1, 380.0).rest(0.2).go(1, 700)
        w.m._force([(next(k for k in w.ways.net.links if (k.kind, k.src, k.dst, k.side) == q), None) for q in (("grab", 1, -1, 1), ("leap", -1, 1, 1))])
        w.run(20)
        assert w.m.status == "done" and went(w)[:2] == [("grab", 1, -1), ("leap", -1, 1)], (seed, went(w))
        n += turns_on_the_rope(w)
    assert n <= 2, n


@pytest.mark.parametrize("seed", range(4))
def test_a_way_that_takes_over_on_the_climb_and_leaps_at_once_lets_the_up_key_go(seed):
    """Another place is chosen on the climb (Combat: the old way is stopped, its keys are the next one's), and the height drawn for the leap off is the one we are at. The new
    way had asked for no key and knew of none: up stayed down through the leap and the walk after it, and up takes any rope's foot and any portal we walk past."""
    w = World(LONG, seed=seed).put(1, 380).rest(0.2).go(3, 480)
    while not (w.b.mode == ROPE and w.b.y < 500 - 25 * seed and w.m.fly is None and "up" in w.motor.held()):
        w.look()
    assert w.m.leavable(w.s.t, w.s.place)
    w.m.stop(Hands(w.motor))
    w.go(1, 900)
    k = next(q for q in w.ways.net.links if (q.kind, q.src, q.dst, q.side) == ("leap", -1, 1, 1))
    leap, own = w.m._leap, w.m.takes.leap

    def here(s, h, f, loose):
        w.m.takes.leap = lambda what: (f.y - k.lo) / (k.hi - k.lo) if what == "share" else own(what)
        leap(s, h, f, loose)
    w.m._leap = here
    held = []
    while w.m.status == "run":
        w.look()
        if w.b.mode == STAND:
            held.append("up" in w.motor.held())
    assert went(w)[0] == ("leap", -1, 1) and w.m.status == "done" and w.log == [] and held and not any(held), held.count(True)


def test_a_drop_that_took_the_rope_beside_it_is_over_at_once():
    """Pushed over a rope's top by a mob, down took the rope and not the floor: with no look in the air the move was "under way" for 1.5 s, and the climb hung
    about the height of its next leap, up and down (the simulator, Line 1)."""
    for seed in range(8):
        w = World(LONG, seed=seed, tracker=True).put(3, 440.0).rest(0.4).go(1, 700)
        w.m._force([(next(k for k in w.ways.net.links if k.kind == "drop" and k.src == 3 and k.dst == 1), 440.0)])
        while not w.m.moves and w.now < 6:
            w.look()
            if w.b.mode == STAND and w.m.fly is not None and w.now > w.m.fly.begins - 0.06:
                w.b.x, w.b.vx = 500.0, 0.0                          # (thrown there)
        on = next(t for t, m in w.modes if m == ROPE)
        r = w.m.moves[0]
        assert not r["ok"] and r["got"] == ["rope", -1] and r["over"] - on < 0.45, (seed, on, r)
        w.m._forced = False
        w.run(20)
        assert w.m.status == "done" and turns_on_the_rope(w) <= 1, (seed, turns_on_the_rope(w))


def test_a_place_as_good_from_its_point_on_toward_the_mob_is_not_walked_back_to():
    """The point 700, as good up to 800: dropped in at 760 we are there; from beyond it back to 800, not to 700."""
    for x0, to in ((760, (755, 765)), (900, (790, 812)), (600, (688, 712))):
        w = World(G).put(1, x0).rest(0.2)
        w.m = Mover(w.ways, w.model, 1, 700.0, w.hz, upto=800.0)
        w.run()
        assert w.m.status == "done" and to[0] <= w.b.x <= to[1], (x0, w.b.x)


def test_the_next_hunt_on_a_map_takes_the_links_already_built_and_another_map_or_character_does_not():
    from neuro.brain.utility.mover import Ways
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    from neuro.nav.body import Motion
    cfg, m = Config(), Motion(150.0, 120.0, 548.0, 1947.0)

    def ways(*floors, motion=m, reach=250.0):
        p = Places(Graph(the_map(*floors), edges=False), cfg.utility)
        p.cut(reach)
        return Ways(p, motion, cfg)
    a, b = ways(*FLOORS), ways(*FLOORS)
    assert b.table is a.table and b.map is a.map
    others = (ways(*FLOORS[:2]), ways(*FLOORS, motion=m._replace(walk=170.0)), ways(*FLOORS, reach=400.0))       # (the same map number, made-up maps have one)
    assert len({id(w.table) for w in (a, *others)}) == 4


def test_a_landing_at_a_steps_far_end_is_no_landing():
    """The speed kept and the walk key still down carry us off it (Henesys Hunting Ground II, off rope -7 onto the step 147: 13 of 60 leaps)."""
    from types import SimpleNamespace
    w = World(G).go(2, 780)
    k = next(k for k in w.ways.net.links if k.kind == "jump" and k.dst == 2 and k.side == 1)
    end = lambda x: SimpleNamespace(place=STAND, node=2, x=x, y=535.0, t=1.0, sure=True)              # noqa: E731
    assert w.m._good(k, end(800.0)) and not w.m._good(k, end(846.0)) and w.m._good(k, end(703.0))     # (the near end: we go away from it)
    for _ in range(4):
        w.m._again(k)
    assert w.m._good(k, end(846.0))                                     # no better one drawn: rather that than never


def test_our_tag_lost_for_good_on_a_rope_it_climbs_out():
    """MV-1's live hunt hung 67 s on a ladder that hides our tag, the walk key down: a walk key moves nothing there."""
    w = World(G, seed=2)
    w.put(-1, 500.0).rest(0.2).go(3, 700)
    w.hide = [(0.0, 60.0)]
    w.m.keys = frozenset({"right"})
    w.motor.hold({"right"})
    w.model.reset()
    w.run(6.0)
    assert w.b.node == 3 and w.b.mode == STAND


@pytest.mark.parametrize("told", [False, True])
def test_a_walk_key_down_at_a_pause_is_up_for_the_model_after_it(told):
    """The Motor lets go of every key and the brain is not stepped: its key-ups are lost, or `told` after the pause with their own, earlier times. With the key down in
    its log the model walked off from us while we stood, flagged a lost key, was seated on us and walked off again, on and on."""
    w = World(G).put(1, 200).rest(0.3).go(1, 950)
    while w.b.x < 600:
        w.look()
    assert "right" in w.model.log.at(w.now)
    w.motor.release_all()
    if not told:
        w.motor.tick(None)
    w.advance(w.now + 3.0)
    w.n = int(w.now * w.fps) + 1
    w.model.reset()
    assert w.model.log.at(w.now) == {}
    w.rest(1.0)
    assert w.b.vx == 0 and w.model.said == 0 and abs(w.model.follow.where().x - w.b.x) <= 3.0
    w.go(1, 950).run()                                                  # the same key again: down for the model too
    assert w.m.status == "done" and abs(w.b.x - 950) <= 15 and w.model.said == 0


# a rope whose foot hangs 4 px over the floor: up takes it standing, and the tracker calls us standing for the first px of the climb and the last
FOOT = Graph(the_map(fh(1, 0, 600, 1000, 600), fh(3, 300, 400, 800, 400), ropes=((500, 400, 596),)), edges=False)


def test_whoever_takes_over_from_a_way_never_finds_us_hanging_where_the_tracker_sees_us_stand():
    """Taken hold of at its foot, up let go a look later: the body hung 3 px over the floor, three casts threw nothing - "out of stars" (the simulator, Ant
    Tunnel IV). A shot takes over at any look the way may be left; its keys come up; 0.6 s later we stand."""
    bad = []
    for seed in range(120):
        w = World(FOOT, seed=seed, tracker=True, lag=0.045 + 0.02 * (seed % 3 - 1)).put(1, 380.0 + 2 * seed).rest(0.2).go(3, 700)
        hold = next(k for k in w.ways.net.links if k.kind == "hold")
        w.m._force([(hold, None)])
        at = w.now + 0.03 * (seed % 60)
        while w.m.status == "run" and w.now < 9:
            w.look()
            if w.now > at and w.s.place == "stand" and w.m.leavable(w.s.t, "stand"):
                break
        w.motor.hold(set())
        w.m = None
        w.run(0.6)
        if w.b.mode != STAND:
            bad.append((seed, w.b.mode, round(w.b.y, 1)))
    assert bad == []


def test_standing_at_a_ropes_top_that_the_tracker_calls_the_rope_we_step_aside():
    """We stand on the floor right at its top and the tracker holds on to the rope until we have moved: up was tapped again and again, eleven exits "failed: no
    take-off" and `stuck` (the simulator, Henesys Hunting Ground II, 3 marked hunts of 20 - the floor had been taken away under us as we came out)."""
    for seed in range(12):
        w, free = World(FOOT, seed=seed, tracker=True).put(3, 500.0).rest(0.2), []
        told = w._told

        def stuck(s, keys):
            told(s, keys)
            if abs(s.x - 500) > 6:
                free.append(s.t)
            if not free:
                s.place, s.node, s.floor = "rope", -1, 3
        w._told = stuck
        w.go(3, 503).run(6.0)               # (right at the exit: no walk key follows it)
        assert free and w.m.status == "done" and w.b.mode == STAND and w.b.node == 3, (seed, w.log)
        assert len(w.log) <= 2 and w.now < 5.0, (seed, w.now, w.log)


def test_a_rope_taken_at_its_foot_is_climbed_at_the_first_try():
    for seed in range(20):
        w = World(FOOT, seed=seed, tracker=True).put(1, 380.0 + 12 * seed).rest(0.2).go(3, 700)
        w.m._force([(next(k for k in w.ways.net.links if k.kind == "hold"), None)])
        w.run(12.0)
        assert w.m.status == "done" and w.log == [], (seed, w.log)


# ---- the wait under a rope's top (PLAN-movement MV-4b part 4) ---------------------------------------------------------------------------
TALL = Graph(the_map(fh(1, 0, 700, 1000, 700), fh(3, 300, 300, 800, 300), fh(6, 560, 560, 760, 560), ropes=((500, 300, 675),)), edges=False)


def with_bodies(w, where, state="live"):
    """Mobs in every look: `where(t)` -> [(x, speed)] on the floor at y 300, 30 px to each side."""
    real = w.situation

    def situation(t):
        s = real(t)
        v = where(t)
        s.mob_x, s.speed = np.array([x for x, _ in v], float), lambda i: v[i][1]
        s.mob_y, s.mob_half, s.mob_node = np.full(len(v), 300.0), np.full(len(v), 30.0), np.full(len(v), 3)
        s.mob_seen, s.mob_live, s.ground = np.full(len(v), state != "hidden"), np.full(len(v), state != "dying"), TALL
        return s
    w.situation = situation
    return w


def climb(where=lambda t: [], seed=0, state="live", secs=14.0, allowed=None, set_up=None, meddle=None, rope_wait_px=20.0, **cfg):
    """Up the 375 px rope of TALL and out onto its floor. -> (the world, [(t, how far our feet were under the top)] on the rope)."""
    w = with_bodies(World(TALL, seed=seed).put(1, 380), where, state).rest(0.2)
    keep, w.ways.cfg = w.ways.cfg, dataclasses.replace(w.ways.cfg, rope_wait_px=rope_wait_px, **cfg)      # (the worlds share their links; the wait is off in config)
    w.ways.waits.clear()
    w.ways.forget()
    w.go(3, 700)
    w.m.allowed = allowed
    if set_up is not None:
        set_up(w.m)
    seen = []

    def look(q):
        if q.m is not None:
            seen.append((q.b.mode, q.m.waiting))
            if meddle is not None:
                meddle(q)
    w.meddle = look
    w.run(secs)
    w.ways.cfg = keep
    assert not any(waits for mode, waits in seen if mode != ROPE)       # (leaping off, the wait is over)
    return w, [(t, y - 300.0) for t, x, y, m, *_ in w.track if m == ROPE]


def still(up):
    """[(how long, how far under the top)] of the stands on the rope of 0.15 s and more."""
    out, a = [], 0
    for k in range(1, len(up) + 1):
        if k == len(up) or abs(up[k][1] - up[a][1]) > 0.5:
            if up[k - 1][0] - up[a][0] >= 0.15:
                out.append((up[k - 1][0] - up[a][0], up[a][1]))
            a = k
    return out


@pytest.mark.parametrize("seed", range(3))
def test_a_body_over_the_exit_is_waited_for_under_the_top_with_no_key_down(seed):
    free, up = climb(seed=seed)
    assert free.m.status == "done" and still(up) == []                  # nobody there: straight out
    out = next(t for t, m in free.modes if m == STAND and t > up[-1][0] - 0.05)
    gone = out + 0.8                                                    # it walks off the rope then, at 100 px/s
    w, up = climb(lambda t: [(500.0 + max(0.0, t - gone) * 100.0, 100.0 if t > gone else 0.0)], seed=seed)
    (secs, under), *more = still(up)
    assert w.m.status == "done" and w.b.node == 3 and not more and 60.0 < under < 160.0 and secs > 0.5
    a = next(t for t, u in up if u <= under + 0.5)
    assert not [e for e in w.sent if a + 0.05 < e[0] < a + secs - 0.1 and e[2]]                 # hanging: nothing pressed
    assert next(t for t, u in up if u < 52.0) > gone - 0.1              # out only behind it


def test_the_body_is_judged_where_it_will_be_as_we_come_out():
    free, up = climb()
    here = next(t for t, u in up if u < 100.0)
    out = up[-1][0]
    came = lambda t: [(500.0 - 90.0 * (out - t), 90.0)]                 # over the rope just as we would come out  # noqa: E731
    assert still(climb(came)[1])
    leaves = lambda t: [(500.0 + 160.0 * (t - here), 160.0)]            # over it now, away by then  # noqa: E731
    assert not still(climb(leaves)[1])
    for state in ("hidden", "dying"):                                   # not seen yet, or dead: no reason to wait
        assert not still(climb(lambda t: [(500.0, 0.0)], state=state)[1])
    assert not still(climb(lambda t: [(500.0 + 30.0 + 25.0, 0.0)])[1])  # it stands clear of the rope
    assert Config().utility.rope_wait_px == 0.0                                 # the switch: off since 2026-12-31 (the user)
    assert not still(climb(lambda t: [(500.0, 0.0)], rope_wait_px=0.0)[1])


def test_at_the_cap_we_leap_off_and_come_again_and_never_go_on_up_into_it():       # (rope_through off; on: tests/test_utility_rope_end.py)
    for seed in range(3):
        w, up = climb(lambda t: [(500.0, 0.0)], seed=seed, secs=20.0, rope_through=False)       # it never leaves
        assert min(u for _, u in up) > 53.0
        kinds = [k["kind"] for k in w.moves]
        assert kinds.count("leap") >= 1 and all(k["ok"] for k in w.moves) and kinds.count("grab") >= 2, kinds
        assert any("leaped off" in x for x in w.ways.waits) and not any("free" in x for x in w.ways.waits)
        w.ways.waits.clear()
    first = next(k for k in w.moves if k["kind"] == "leap")
    assert first["dst"] in (1, 6)


def test_the_longest_wait_is_the_users_times_the_configs():
    def waited(cap):
        w, up = climb(lambda t: [(500.0, 0.0)], seed=1, secs=20.0, rope_cap=cap)
        return next(float(x.split()[1]) for x in w.ways.waits if "through" in x)
    assert waited(2.0) == pytest.approx(2.0 * waited(1.0), abs=0.15)


def test_with_no_landing_allowed_it_stays():
    w, up = climb(lambda t: [(500.0, 0.0)], secs=12.0, allowed=lambda node: node == 3, rope_through=False)          # the marks: only the floor at the top
    assert [k["kind"] for k in w.moves] == ["grab"] and w.m.status == "run" and w.m.waiting
    assert len(still(up)) == 1 and w.b.mode == ROPE and not w.motor.held()


def test_past_the_last_height_it_goes_on():
    """Under 55 px of the top a stop would hold us where the bodies reach: it is out then, whatever comes."""
    free, up = climb()
    at = next(t for t, u in up if u < 50.0) + free.late
    w, up = climb(lambda t: [(500.0, 0.0)] if t > at else [])
    assert w.m.status == "done" and still(up) == []


def test_the_stops_and_the_waits_are_the_users_own():
    own = json.loads((ROOT / "styles" / "user.move.json").read_text(encoding="utf-8"))["exit"]
    assert np.percentile(own["under"], 50) == pytest.approx(91, abs=4) and np.percentile(own["wait"], 50) == pytest.approx(1.65, abs=0.2)
    t = Takes({"exit": own}, on(5))
    v = [t.exit() for _ in range(300)]
    assert min(u for u, _ in v) > 60 and np.std([u for u, _ in v]) > 10 and len({round(s, 4) for _, s in v}) > 200


# ---- hung just under a rope's top (PLAN-movement MV-4e) ------------------------------------------------------------------------
@pytest.mark.parametrize("under", [1.0, 2.3, 2.5])
@pytest.mark.parametrize("goal", [9, 14, 40])
def test_hung_2_px_under_a_ropes_top_he_gets_off_it(goal, under):
    """The tracker calls it standing (config Track.stand_tol 3 px), the mover walks and nothing moves. The way on is `goal` px along the floor. At 9 px the way was "done" and we still
    hung; at 14 and 40 the walk key was tapped for under 0.4 s each time, so the tracker's own "a walk key that moves nothing = on the rope" (track/us.py STUCK_S) never came."""
    for seed in range(4):
        w = World(LONG, seed=seed, L=0.067, tracker=True)
        w.put(-1, 300.0 + under).rest(0.3)                              # (the top: y 300)
        assert w.b.mode == ROPE and (w.s.place == "stand" or under == 2.5)
        w.go(3, 500.0 + goal).run(12.0)
        assert w.m.status == "done" and w.b.mode == STAND and w.b.node == 3 and w.now < 3.0, (seed, w.now, w.log)


@pytest.mark.parametrize("under", [1.0, 1.6, 2.3, 2.9])
@pytest.mark.parametrize("goal", [9, 14, 40])
def test_hung_the_same_through_the_card_whose_picture_shows_our_feet_a_pixel_higher(goal, under):
    """What it is on a floor, the mover knows from its own walk before."""
    w = World(LONG, seed=1, L=0.067, tracker=True, feet=0.0).put(3, 600.0).rest(0.2)
    w.ways.shown.clear()
    w.go(3, 700.0).run()
    assert set(w.ways.shown) == {0.0}
    w.put(-1, 300.0 + under).rest(0.4)
    at = w.now
    w.go(3, 500.0 + goal).run(12.0)
    w.ways.shown.clear()                                                # (the world's ways are kept for the next test)
    assert w.m.status == "done" and w.b.mode == STAND and w.now < at + 2.7, (w.now - at, w.log)


@pytest.mark.parametrize("goal", [14, 40])
def test_hung_too_near_the_floor_to_be_read_the_walk_key_that_moves_nothing_tells_it(goal):
    w = World(LONG, seed=1, L=0.067, tracker=True).put(-1, 300.4).rest(0.3)
    assert w.s.y == 301.0                                               # (as stood on)
    w.go(3, 500.0 + goal).run(12.0)
    assert w.m.status == "done" and w.b.mode == STAND and w.now < 3.0, (w.now, w.log)


def test_hung_there_the_way_is_not_left_and_a_lost_up_key_is_pressed_again():
    w = World(LONG, seed=0, L=0.067, tracker=True)
    w.put(-1, 302.3).rest(0.3)
    w.lose("up")
    w.go(3, 509.0)
    while w.m.status == "run" and w.now < 5:
        w.look()
        assert w.b.mode == STAND or not w.m.leavable(w.s.t, w.s.place)
    assert w.m.status == "done" and w.b.mode == STAND and len(w.downs("up")) == 2


# the rope ends 2 px under its floor, as every rope of the maps does (1.1-3 px on 61 ropes of five maps)
UNDER = Graph(the_map(fh(1, 0, 600, 1000, 600), fh(3, 300, 300, 800, 300), ropes=((500, 302, 575),)), edges=False)


def out_to_a_shot(kept, seed, after=None, goal=505.0, **kw):
    """Up a rope and out, as Combat plays it: `after` looks after the way out has begun (None: never) the mob the way is for has walked, and a new way is taken when the old one may be
    left; on the first look that tells us standing with the way free to be left a shot is on offer, and it is left for it. The host believes the picture 0.092 s old, it is 0.067: the
    model's body is a pixel or two ahead of ours. -> (the world, the body's true state at that look, that look's number)"""
    w = World(UNDER, seed=seed, **{"L": 0.092, "tracker": True, **kw})
    keep, w.ways.cfg = w.ways.cfg, dataclasses.replace(w.ways.cfg, rope_top_kept=kept)      # (the worlds share their links)
    w.put(-1, 400.0 + 1.3 * seed).rest(0.3).go(3, 440.0)
    old, n, got = w.m, 0, []

    def ask(m):
        step = m.step

        def look(s, h):
            nonlocal n
            m.out(s)
            if m is old and (n or m.fly is not None and m.fly.link.kind == "top"):
                n += 1
                if after is not None and n > after and s.place == "rope" and m.leavable(s.t, s.place):
                    m.stop(h)
                    w.go(3, goal)
                    ask(w.m)
                    return w.m.step(s, h)
            if s.place == "stand" and m.leavable(s.t, s.place):
                got.append((w.b.mode, w.n))
                m.stop(h)
                w.motor.hold(set())
                return m.status
            return step(s, h)
        m.step = look
    ask(old)
    while w.now < 6.0 and not got:
        w.look()
    w.rest(0.3)
    w.ways.cfg = keep
    return w, *got[0]


CASES = [(seed, after, goal) for after, goal in ((None, 0.0), (0, 505.0), (0, 560.0), (1, 560.0)) for seed in range(20)]


def test_no_shot_is_taken_from_just_under_a_ropes_top():
    """The Swamp, seed 37 at 436.2 s: the mob walked, its point went from x 193 to 257 two looks before the rope's top; the new way knew nothing of the up key the old one was to hold past
    the exit and let go of it, our feet 1.4 px under the top. Read as standing, two jump-shots from there did not take off, and the hunt stopped."""
    before = [out_to_a_shot(False, *case)[1] for case in CASES]
    assert 4 <= before.count(ROPE) < 20 and all(m == STAND for (_, after, _), m in zip(CASES, before) if after is None)
    for case, was in zip(CASES, before):
        w, mode, look = out_to_a_shot(True, *case)
        assert mode == STAND and w.b.mode == STAND and (was != ROPE or look < 75), (case, look)


def test_an_exit_that_is_one_stays_as_it_was_to_the_last_key():
    """Its choice comes on the same look, its keys at the same moments, whoever's way it was."""
    same = 0
    for case in CASES:
        (a, mode, n), (b, _, m) = (out_to_a_shot(kept, *case) for kept in (False, True))
        if mode == STAND:
            assert n == m and a.sent == b.sent and a.track == b.track, case
            same += 1
    assert same > 60


@pytest.mark.parametrize("who", ["Neuralz", "JenkinsJob2"])
def test_hung_there_it_is_told_although_our_speed_still_says_we_climb(who):
    """The tracker's speed is that of the last 0.2 s: at first it still climbs. The picture taken after up was let go, our feet under the floor in it, says enough."""
    def climbing(m, **k):
        real = Mover._hung
        m.setattr(Mover, "_hung", lambda self, s: real(self, SimpleNamespace(**{**vars(s), "vy": -120.0, **k})))
    with pytest.MonkeyPatch.context() as m:
        climbing(m)
        assert all(out_to_a_shot(True, *case, who=who)[1] == STAND for case in CASES)


def test_out_at_a_ropes_top_the_way_can_be_left_a_look_sooner_when_it_is_asked_before_the_choice():
    """MV-4f: the end of the climb was told by the mover's own step, which comes after the look's choice: by the same rule (OUT_S after the exit, the picture showing the floor) `out` tells it before."""
    for seed in range(6):
        when = []
        for ask in (False, True):
            w = World(LONG, seed=seed, L=0.067, tracker=True).put(-1, 400.0).rest(0.3).go(3, 700.0)
            step, free = w.m.step, []

            def look(s, h, m=w.m):                      # (the choice of the look: may the way be left?)
                q = m.fly
                if q is not None and q.link.kind == "top" and not free:
                    if ask:
                        m.out(s)
                    if m.leavable(s.t, s.place) and s.place == "stand":
                        free.append((s.t, q.said.t))
                elif not free and s.place == "stand" and m.moves:
                    free.append((s.t, m.moves[0]["said"][4]))
                return step(s, h)
            w.m.step = look
            w.run(6.0)
            assert w.m.status == "done" and [k["kind"] for k in w.moves] == ["top"] and w.moves[0]["ok"] and free[0][0] >= free[0][1] + 0.099
            when.append(free[0][0])
        assert when[1] == pytest.approx(when[0] - 1 / 30, abs=0.001), seed


@pytest.mark.parametrize("to", [500, 509, 514, 540, 700])
def test_standing_at_a_ropes_top_no_up_key_is_pressed(to):
    """We stand there: nothing of the above is asked for, at an exit made well either."""
    for seed in range(4):
        w = World(LONG, seed=seed, L=0.067, tracker=True).put(3, 500.0).rest(0.3).go(3, to).run(5.0)
        assert w.m.status == "done" and w.downs("up") == [] and w.now < 1.0 + (to - 500) / 100, (seed, w.now)
        w = World(LONG, seed=seed, L=0.067, tracker=True).put(-1, 400.0).rest(0.3).go(3, to).run(8.0)
        out = next(t for t, m in w.modes if m == STAND)
        assert w.m.status == "done" and w.b.mode == STAND and len(w.downs("up")) == 1, (seed, w.log)
        assert to > 510 or w.now < out + 0.4, (seed, w.now, out)


# ---- refused again and again (config `refused_reseat`), off a floor's end again (config `floor_end_held`): the hunts that paced, docs/plans/movement/clear-loop.md ----
@contextlib.contextmanager
def switched(w, **k):
    """(the worlds share their links)"""
    keep, w.ways.cfg = w.ways.cfg, dataclasses.replace(w.ways.cfg, **k)
    try:
        yield w
    finally:
        w.ways.cfg = keep
        w.ways.told.clear()
        w.ways.forget()


def a_key_stuck(w, key="down"):
    """The model holds a climb key down that is up, and does not see it (`climb_told` off): every jump is foretold as a drop."""
    w.model.follow.climb_told = False
    for b in w.model.follow.copies:
        b.held[key] = w.now
    return w


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("anew", [None, 0.7])
def test_take_offs_refused_again_and_again_the_body_is_taken_from_the_picture_again(seed, anew):
    """`anew`: Combat makes a new way to the same goal so often, s (its mob walks): the count goes on."""
    def play(n):
        w = World(G, seed=seed).put(1, 600).rest(0.5)
        with switched(w, refused_reseat=n):
            a_key_stuck(w).go(2, 780)
            end = w.now + 12.0
            while w.now < end and w.m.status == "run":
                at = w.now
                w.run(anew or 12.0)
                if anew and w.m.status == "run" and w.m.fly is None and w.now > at + anew - 0.1:
                    w.go(2, 780)
            return w, list(w.ways.told)
    w, told = play(0)
    assert w.m.status == "run" and w.m.moves == [] and told == []                    # (the fault: to and fro for ever)
    w, told = play(12)
    assert w.m.status == "done" and w.b.node == 2 and w.now < 10.0
    assert len(told) == 1 and "jump 1>2" in told[0] and "12" in told[0] and "on 1 at x" in told[0]


def test_it_is_told_once_a_case_not_each_time_it_acts(monkeypatch):
    """A cause the picture cannot mend: the net acts again after as many refused, and says so once; a take-off begun ends the case."""
    good, no = Mover._good, [True]
    monkeypatch.setattr(Mover, "_good", lambda self, k, e, key=None: not no[0] and good(self, k, e, key))
    w = World(G, seed=1).put(1, 600).rest(0.5)
    seats, forget = [], type(w.model).forget
    monkeypatch.setattr(type(w.model), "forget", lambda self: (seats.append(w.now), forget(self)))
    with switched(w, refused_reseat=12):
        w.go(2, 780).run(15.0)
        assert w.m.status == "run" and len(seats) >= 2 and len(w.ways.told) == 1
        no[0] = False
        w.run()
        assert w.m.status == "done" and w.ways.refused == 0 and len(w.ways.told) == 1
        w.go(1, 600).run()
        no[0] = True
        w.go(2, 780).run(15.0)
        assert len(w.ways.told) == 2                                                # (another case)


def test_a_pause_begins_the_count_anew():
    w = World(G)
    w.ways.refused, w.ways.refused_told = 7, True
    w.ways.forget()
    assert w.ways.refused == 0 and not w.ways.refused_told


# a rope up through a platform whose end is 60 px from it, the next rope beyond that end: a leap comes down about 20 px from the end (the Swamp: rope -4 at x 1177, floor 37)
END = Graph(the_map(fh(1, 0, 600, 1000, 600), fh(3, 560, 300, 800, 300), fh(4, 300, 100, 545, 100), ropes=((620, 302, 575), (498, 102, 345))), edges=False)


def the_circle(seed, held, secs=20.0):
    w = World(END, seed=seed).put(1, 400).rest(0.3)
    with switched(w, floor_end_held=held):
        w.go(4, 400)
        w.m._leaps = {-1: True}                                          # (out by a leap, not over the rope's top)
        w.run(secs)
        return w, set(w.ways.fell)


@pytest.mark.parametrize("seed", range(3))
def test_a_floors_end_walked_off_once_is_not_walked_off_again(seed):
    w, _ = the_circle(seed, False)
    assert w.m.status == "run" and went(w)[:6] == [("grab", 1, -1), ("leap", -1, 3)] * 3 and all(k["ok"] for k in w.moves)      # (no move of it failed: nothing counts it)
    w, fell = the_circle(seed, True)
    assert w.m.status == "done" and w.b.node == 4 and went(w).count(("leap", -1, 3)) == 2 and fell == {3}, (w.now, went(w))


def test_the_first_time_goes_as_it_always_did_and_a_cast_forgets_it():
    for seed in range(3):
        (a, _), (b, _) = (the_circle(seed, held, 6.0) for held in (False, True))
        n = next((i for i, (x, y) in enumerate(zip(a.sent, b.sent)) if x != y), min(len(a.sent), len(b.sent)))
        assert a.sent[n - 1][0] > a.moves[1]["over"]                               # (the same keys to past the first leap's landing)
    a.ways.fell.add(3)
    a.ways.cast()
    assert a.ways.fell == set()


def test_the_nets_are_on():
    """(since 2026-12-29: the exam of the clearing loop)"""
    u = Config().utility
    assert (u.refused_reseat, u.floor_end_held, u.rope_top_kept, Config().body.climb_told) == (12, True, True, True)
