"""neuro/nav/body.py (PLAN-movement V8, step MV-2): our character moved by the keys under the game's rules - each rule of config
`Body` on a small made-up map, the forecast before a key, the model beside the tracker (flags, holes), the measured delay."""
import dataclasses
import math
from types import SimpleNamespace

import pytest

from neuro.config import Body as Rules
from neuro.nav.body import AIR, ROPE, STAND, Body, Delay, Follow, KeyLog, Motion, Terrain, forecast, motion_of
from neuro.track.graph import Graph

R = Rules()
M = Motion(walk=150.0, climb=120.0, jump=548.5, gravity=1947.0)          # Neuralz's facts
LAG = 0.05
APEX = M.jump ** 2 / (2 * M.gravity)                                     # 77.3 px
AIR_S = 2 * M.jump / M.gravity                                           # 0.563 s


def fh(i, x1, y1, x2, y2, prev=0, nxt=0, **kw):
    return {"id": i, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "prev": prev, "next": nxt, "piece": 0, "layerId": 0, "groupId": 0, **kw}


def the_map(*more, ropes=()):
    """The floor (1) at y 300, x 0..600; a step (2) 65 px over it, x 200..400; the ground (3) at y 420, x -400..1000, the
    map's outermost ends."""
    fhs = [fh(1, 0, 300, 600, 300), fh(2, 200, 235, 400, 235), fh(3, -400, 420, 1000, 420), *more]
    return {"id": 1, "name": "made up", "footholds": {str(f["id"]): f for f in fhs},
            "ladderRopes": [{"x": x, "y1": a, "y2": b, "isLadder": False} for x, a, b in ropes], "mobs": [], "portals": [],
            "vrBounds": {"left": -400, "top": -500, "right": 1000, "bottom": 500}}


ROPE_MAP = dict(more=(fh(4, 440, 100, 560, 100),), ropes=((500, 100, 240),))      # a rope 60 px over the floor, a floor at its top


def body(x=100.0, node=1, *, more=(), ropes=(), motion=M, cfg=R, lag=LAG):
    t = Terrain(Graph(the_map(*more, ropes=ropes), edges=False), cfg)
    b = Body(t, KeyLog(), motion, lag, cfg)
    if node:
        b.put(STAND, x, t.y(node, x), node=node)
    return b


def press(b, t, *keys, until=None):
    for k in keys:
        b.log.key(t, k, True)
        if until is not None:
            b.log.key(until, k, False)


def fly(b, most=3.0):
    """On until it has been in the air and is on something again (or `most` s) -> the highest y seen."""
    top, air, t0 = b.y, b.mode == AIR, b.t
    while b.t < t0 + most and not (air and b.mode != AIR):
        b.run(b.t + 0.002)
        air |= b.mode == AIR
        top = min(top, b.y)
    return top


# ---------------------------------------------------------------------------------------------------- walking (A1, A2)
def test_a_walk_key_pushes_from_key_plus_lag_up_to_the_walk_speed_and_the_drag_stops_us():
    b = body()
    press(b, 0.0, "right", until=0.5)
    b.run(LAG)
    assert (b.x, b.vx) == (100.0, 0.0)
    b.run(LAG + 0.05)
    assert b.vx == pytest.approx(R.walk_force * 0.05) and b.x == pytest.approx(100 + R.walk_force * 0.05 ** 2 / 2)
    b.run(LAG + 0.5)
    assert b.vx == M.walk
    x = b.x
    b.run(1.5)
    assert b.vx == 0.0 and b.x - x == pytest.approx(M.walk ** 2 / (2 * R.walk_drag), abs=0.05)       # 14 px


def test_a_tap_walks_for_as_long_as_it_was_held():
    b = body()
    press(b, 0.0, "left", until=0.03)
    b.run(LAG + 0.03)
    assert b.vx == pytest.approx(-R.walk_force * 0.03)


def test_two_walk_keys_down_push_nowhere():
    b = body()
    press(b, 0.0, "left", "right")
    b.run(1.0)
    assert (b.x, b.vx) == (100.0, 0.0)


def test_a_slope_is_walked_along_not_across():
    b = body(100.0, 5, more=(fh(5, 0, -100, 400, -340),))                    # 0.6 px up a px
    press(b, 0.0, "right")
    b.run(1.05)
    x = b.x
    b.run(2.05)
    assert b.x - x == pytest.approx(M.walk / math.hypot(1, 0.6), rel=0.01) and b.y == pytest.approx(b.map.y(5, b.x))


def test_the_same_result_whatever_the_steps():
    ends = []
    for h in (0.0011, 0.004, 0.033, 5.0):
        b = body()
        press(b, 0.0132, "right", until=0.31)
        press(b, 0.2071, "jump", until=0.26)
        while b.t < 2.0:
            b.run(min(2.0, b.t + h))
        ends.append((round(b.x, 6), round(b.y, 6), b.mode, b.node))
    assert len(set(ends)) == 1 and ends[0][2:] == (STAND, 1)


# ---------------------------------------------------------------------------------------------------- the jump (A3, A4)
def test_a_jump_key_takes_off_at_key_plus_lag_and_a_short_press_counts():
    b = body()
    press(b, 0.0, "jump", until=0.01)
    b.run(LAG - 0.001)
    assert b.mode == STAND
    top = fly(b)
    assert 300 - top == pytest.approx(APEX, abs=0.1) and b.t == pytest.approx(LAG + AIR_S, abs=0.003)
    assert (b.mode, b.node, b.y) == (STAND, 1, 300.0)


@pytest.mark.parametrize("first, vx", [(0.0, 120.0), (0.015, 120.0), (0.04, 0.0)])
def test_a_side_held_at_the_jump_adds_its_kick_and_one_pressed_after_it_does_nothing(first, vx):
    """docs/game_rules.md A3: 0.8 x the walk speed; the side counts that is down a moment after the jump key (`kick_s`)."""
    b = body()
    press(b, 0.0, "jump")
    press(b, first, "right")
    b.run(0.2)
    assert b.mode == AIR and b.vx == pytest.approx(vx)


def test_the_kick_is_capped_at_the_walk_speed_and_nothing_steers_in_the_air():
    b = body()
    press(b, 0.0, "right", until=0.4)
    press(b, 0.3, "jump", until=0.35)
    press(b, 0.42, "left")
    b.run(0.7)
    assert b.mode == AIR and b.vx == M.walk


def test_a_jump_up_lands_on_the_step_over_us():
    b = body(300.0)
    press(b, 0.0, "jump", until=0.05)
    fly(b)
    assert (b.mode, b.node, b.y) == (STAND, 2, 235.0)


def test_the_fall_is_capped():
    b = body(0, 0)
    b.put(AIR, 50.0, -900.0)
    b.run(0.6)
    assert b.vy == R.fall_cap


# ---------------------------------------------------------------------------------------------------- swings (F1, A3)
def test_a_swing_holds_the_feet_on_the_ground_never_a_flight():
    b = body()
    press(b, 0.0, "right")
    b.log.hold(0.2, 0.9)
    b.run(LAG + 0.2)
    assert b.vx == M.walk
    b.run(LAG + 0.2 + M.walk / R.walk_drag + 0.01)
    assert b.vx == 0.0                                                      # (the key is down all along)
    b.run(LAG + 0.95)
    assert b.vx > 0
    b = body()
    press(b, 0.0, "right", "jump")
    b.log.hold(0.01, 0.9)
    b.run(0.3)
    assert b.mode == AIR and b.vx == pytest.approx(120.0)


@pytest.mark.parametrize("before_end, taken", [(0.3, False), (0.03, False), (0.015, True)])
def test_a_jump_key_in_a_swing_is_lost_though_it_stays_down_but_in_the_swings_last_moment_it_counts(before_end, taken):
    b = body()
    b.log.hold(0.0, 0.7)
    press(b, 0.7 - before_end, "jump")
    b.run(0.7 + LAG + 0.05)
    assert (b.mode == AIR) == taken


# ---------------------------------------------------------------------------------------------------- landing (A5)
def test_a_landing_keeps_a_part_of_the_sideways_speed():
    b = body()
    press(b, 0.0, "right", until=0.2)
    press(b, 0.15, "jump", until=0.2)
    while b.mode != AIR:
        b.run(b.t + 0.002)
    assert b.vx == M.walk
    while b.mode == AIR:
        b.run(b.t + 0.0005)
    assert b.vx == pytest.approx(R.land_keep * M.walk, abs=1.0)


@pytest.mark.parametrize("held, again", [(0.2, False), (0.45, True)])
def test_a_jump_key_down_at_a_landing_jumps_again_only_after_a_long_hold(held, again):
    b = body()
    press(b, 0.0, "jump", until=0.05)
    press(b, AIR_S - held, "jump")
    fly(b)
    b.run(b.t + 0.06)
    assert (b.mode == AIR) == again


def test_a_body_comes_down_on_a_rising_slope_it_flies_into():
    b = body(0, 0, more=(fh(5, 0, -100, 100, -300),))                        # 2 px up a px: steeper than our flight's rise
    b.put(AIR, 40.0, -185.0, vx=150.0, vy=-100.0)
    b.run(0.4)
    assert (b.mode, b.node) == (STAND, 5) and b.y == pytest.approx(b.map.y(5, b.x))


# ---------------------------------------------------------------------------------------------------- down (A6), off an end, walls (A9)
def test_down_and_jump_drops_through_with_a_small_hop_and_no_sideways_speed():
    b = body(100.0)
    press(b, 0.0, "right", until=0.3)
    press(b, 0.28, "down")
    press(b, 0.35, "jump", until=0.4)
    top = fly(b)
    assert 300 - top == pytest.approx(R.drop_hop_px, abs=0.2) and (b.mode, b.node, b.y) == (STAND, 3, 420.0)
    x = b.x
    b = body(100.0)
    press(b, 0.0, "right", until=0.3)
    press(b, 0.28, "down")
    press(b, 0.35, "jump", until=0.4)
    b.run(0.35 + LAG + 0.01)
    assert b.mode == AIR and b.vx == 0.0 and abs(b.x - x) < 0.01


@pytest.mark.parametrize("what", ["marked", "too deep", "nothing under"])
def test_a_drop_the_game_refuses(what):
    more, node, x = {"marked": ((fh(5, 0, 0, 200, 0, forbidFallDown=True),), 5, 100.0),
                     "too deep": ((fh(5, 700, -300, 900, -300),), 5, 800.0), "nothing under": ((), 3, 800.0)}[what]
    b = body(x, node, more=more)
    press(b, 0.0, "down")
    press(b, 0.1, "jump", until=0.15)
    b.run(1.0)
    assert (b.mode, b.node) == (STAND, node)


def test_off_an_open_end_the_fall_keeps_the_walk_and_a_stub_under_the_end_stops_nothing():
    b = body(560.0, more=(fh(6, 600, 300, 600, 325),))                      # the client's 25 px stub under the end
    press(b, 0.0, "right")
    fly(b)
    t = math.sqrt(2 * 120 / M.gravity)
    assert (b.mode, b.node) == (STAND, 3) and b.x == pytest.approx(600 + M.walk * t, abs=2.0)


def test_a_wall_that_rises_over_an_end_stops_the_walk_and_the_flight():
    b = body(560.0, more=(fh(6, 600, 200, 600, 300),))
    press(b, 0.0, "right")
    press(b, 0.4, "jump", until=0.45)
    b.run(2.0)
    assert (b.mode, b.node, b.x) == (STAND, 1, 600.0)


def test_a_throw_on_a_walls_very_line_does_not_go_through_it():
    b = body(600.0, more=(fh(6, 600, 200, 600, 300),))                      # standing at the end the wall closes, thrown at it
    b.throw(1)
    b.run(0.1)
    assert (b.mode, b.x) == (AIR, 600.0)
    b.throw(1)                                                              # ... and again in the air, held at it
    b.run(1.0)
    assert (b.mode, b.node, b.x) == (STAND, 1, 600.0)
    b.put(AIR, 600.0, 290.0, vx=264.0, vy=-100.0)                           # ... and put there: the wall closes floor 1, to its left
    b.run(2.0)
    assert (b.mode, b.node, b.x) == (STAND, 1, 600.0)


def test_the_maps_sides_hold_a_flight():
    b = body(0, 0)
    b.put(AIR, 960.0, 300.0, vx=264.0, vy=-300.0)
    b.run(1.0)
    assert (b.mode, b.node) == (STAND, 3) and b.x == 1000 - R.side_px


def test_a_floor_that_goes_on_within_a_few_px_is_walked_onto():
    b = body(560.0, more=(fh(5, 600, 303, 800, 303),))
    press(b, 0.0, "right")
    b.run(1.0)
    assert (b.mode, b.node, b.y) == (STAND, 5, 303.0)


# ---------------------------------------------------------------------------------------------------- ropes (A7)
def hop_at_rope(dx, *, up=(0.0, None), swing=None, vx=0.0, y=300.0, vy=-548.5, rope=(500, 100, 240), dt=2.0):
    """A flight begun `dx` px left of the rope at speed vx, up held from..to."""
    b = body(0, 0, more=ROPE_MAP["more"], ropes=(rope,))
    b.put(AIR, rope[0] - dx, y, vx=vx, vy=vy)
    b.log.key(up[0] - LAG, "up", True)
    if up[1] is not None:
        b.log.key(up[1] - LAG, "up", False)
    if swing:
        b.log.hold(swing[0] - LAG, swing[1] - LAG)
    seen = []
    while b.t < dt and b.mode == AIR:
        b.run(b.t + 0.001)
        seen.append(b.t)
    return b


def test_a_rope_is_caught_from_the_jumps_top_on_never_while_rising():
    b = hop_at_rope(0.0)                                                    # straight under it, up held all the way
    assert (b.mode, b.node) == (ROPE, -1) and b.t == pytest.approx(M.jump / M.gravity, abs=0.01)
    assert hop_at_rope(0.0, up=(0.0, 0.25)).mode == STAND                   # let go before the top: no catch


@pytest.mark.parametrize("dx, vx, caught", [(24.0, 0.0, True), (25.0, 0.0, False),
                                            (66.0, 150.0, True), (67.0, 150.0, False),        # ahead at the top by 24 / 25 px ...
                                            (23.5, 150.0, True), (22.0, 150.0, False)])       # behind it by 19 / 20 px
def test_the_catch_reaches_further_ahead_than_behind(dx, vx, caught):
    b = hop_at_rope(dx, vx=vx, up=(0.0, 0.2825))                            # up held to just past the top
    assert (b.mode == ROPE) == caught, (b.x, b.mode)


def test_no_catch_in_a_swing_nor_without_up_nor_with_the_feet_under_its_end():
    assert hop_at_rope(0.0, swing=(0.1, 0.55)).mode == STAND
    assert hop_at_rope(0.0, up=(5.0, None)).mode == STAND
    assert hop_at_rope(0.0, rope=(500, 100, 300 - APEX - 1)).mode == STAND  # its end 1 px over our feet at the top
    assert hop_at_rope(0.0, rope=(500, 100, 300 - APEX + 1)).mode == ROPE


def climber(y=200.0, *keys, more=ROPE_MAP["more"]):
    b = body(0, 0, more=more, ropes=ROPE_MAP["ropes"])
    b.put(ROPE, 500.0, y, node=-1)
    for k in keys:
        b.log.key(-1.0, k, True)
    b.sync()
    return b


def test_climbing_out_at_the_top_the_feet_stand_a_moment_and_a_jump_key_is_lost():
    b = climber(160.0, "up", "right")
    while b.mode == ROPE:
        b.run(b.t + 0.001)
    assert (b.mode, b.node, b.y) == (STAND, 4, 100.0) and b.t == pytest.approx(60 / M.climb, abs=0.003)
    t = b.t
    b.run(t + R.rope_stand_s - 0.002)
    assert b.x == 500.0
    b.run(t + R.rope_stand_s + 0.05)
    assert b.x > 500.5
    for after, taken in ((0.03, False), (0.09, True)):
        b = climber(160.0, "up")
        press(b, 0.5 + after - LAG, "jump")
        b.run(0.5 + after + 0.05)
        assert (b.mode == AIR) == taken, after


def test_a_leap_off_a_rope_needs_a_side_and_no_down():
    b = climber(200.0, "right")
    press(b, 0.0, "jump")
    b.run(LAG + 0.001)
    assert b.mode == AIR and b.vx == pytest.approx(R.leap_side * M.walk) and b.vy == pytest.approx(-R.leap_up * M.jump, abs=3.0)
    for keys in (("right", "down"), ()):
        b = climber(150.0, *keys)
        press(b, 0.0, "jump")
        b.run(0.2)
        assert b.mode == ROPE, keys


def test_a_cast_on_a_rope_holds_the_climb():
    b = climber(200.0, "up")
    b.log.hold(0.1 - LAG, 0.4 - LAG)
    b.run(0.4)
    assert b.y == pytest.approx(200 - 0.1 * M.climb, abs=0.1)
    b.run(0.5)
    assert b.y == pytest.approx(200 - 0.2 * M.climb, abs=0.1)


def test_down_goes_onto_a_rope_from_its_top_and_off_its_end():
    b = body(495.0, 4, more=ROPE_MAP["more"], ropes=ROPE_MAP["ropes"])
    press(b, 0.0, "down")
    b.run(0.2)
    assert (b.mode, b.node) == (ROPE, -1) and b.x == 500.0
    b.run(0.2 + 150 / M.climb)
    assert b.mode != ROPE
    fly(b)
    assert (b.mode, b.node) == (STAND, 1)


def test_up_standing_under_a_ropes_low_end_takes_it():
    b = body(490.0, more=ROPE_MAP["more"], ropes=((500, 100, 290),))
    press(b, 0.0, "up")
    b.run(0.1)
    assert (b.mode, b.node) == (ROPE, -1)


# ---------------------------------------------------------------------------------------------------- a mob's hit (B2)
@pytest.mark.parametrize("held, share", [(None, 1.0), ("left", R.throw_held), ("right", 1.0)])
def test_a_mobs_hit_throws_us(held, share):
    b = body(300.0)
    if held:
        b.log.key(-1.0, held, True)
        b.sync()
    b.throw(1)
    assert b.mode == AIR and b.vx == pytest.approx(R.throw_px_s * share)
    top = fly(b)
    assert 300 - top == pytest.approx(R.throw_up_px, abs=0.3)


def test_a_mobs_hit_does_not_throw_us_off_a_rope():
    """docs/game_rules.md B2 (the user's OK, 2026-12-24)."""
    b = climber(200.0)
    b.throw(1)
    b.run(0.3)
    assert (b.mode, b.y, b.vx) == (ROPE, 200.0, 0.0)


# ---------------------------------------------------------------------------------------------------- the forecast
def test_the_forecast_names_the_ground_the_flight_ends_on_and_changes_nothing():
    b = body(300.0)
    press(b, 0.0, "jump", until=0.05)
    b.run(LAG + 0.03)
    was = (b.x, b.y, b.t, b.mode)
    e = forecast(b)
    assert (e.place, e.node, e.y, e.sure) == (STAND, 2, 235.0, True) and (b.x, b.y, b.t, b.mode) == was
    fly(b)
    assert e.t == pytest.approx(b.t, abs=0.01) and e.x == pytest.approx(b.x, abs=0.1)


def test_a_planned_key_is_forecast_without_touching_the_real_ones():
    b = body(440.0, more=ROPE_MAP["more"], ropes=ROPE_MAP["ropes"])
    press(b, 0.0, "right")
    b.run(0.02)
    plan = b.log.plan([(0.05, "jump", True), (0.1, "jump", False), (0.15, "up", True)])
    e = forecast(b, log=plan)
    assert (e.place, e.node) == (ROPE, -1) and len(b.log.ev) == 1
    miss = forecast(b, log=b.log.plan([(0.05, "jump", True), (0.1, "jump", False), (0.1, "up", True), (0.2, "up", False)]))
    assert miss.place == STAND


def test_a_catch_with_the_rope_already_behind_us_is_unsure():
    for dx, sure in ((60.0, True), (26.0, False)):                          # at the top: 18 px ahead of us, 16 behind
        b = body(0, 0, more=ROPE_MAP["more"], ropes=ROPE_MAP["ropes"])
        b.put(AIR, 500 - dx, 300.0, vx=150.0, vy=-548.5)
        b.log.key(-1.0, "up", True)
        b.sync()
        assert forecast(b).sure == sure, dx


# ---------------------------------------------------------------------------------------------------- beside the tracker
def test_a_doubt_ends_with_the_flight_it_was_of():
    """Hung on a rope nobody could tell we would catch, every leap foretold after it was "unsure": the mover threw them all away and climbed up and
    down that rope for 104 s (the simulator, Henesys Hunting Ground II). The same standing, after such a rope was missed."""
    seen = set()
    for dx in range(10, 45):
        q = hop_at_rope(float(dx), vx=150.0)
        if not q.doubt or q.mode == AIR:
            continue
        seen.add(q.mode)
        q.run(q.t + 1.0)
        t = q.t - q.lag + 0.1
        e = forecast(q, q.log.plan([(t - 0.08, "up", False), (t - 0.05, "left", True), (t, "jump", True), (t + 0.1, "jump", False)]))
        assert e.sure and e.place == STAND, (dx, q.mode)
    assert seen == {STAND, ROPE}


def film(b, dt=1 / 30, seconds=2.0, hide=(), off=0.0):
    """The looks of a body's run: (t, (x, y) or None, place, node)."""
    out = []
    while b.t < seconds - 1e-9:
        b.run(b.t + dt)
        hidden = any(p <= b.t <= q for p, q in hide)
        out.append((b.t, None if hidden else (round(b.x), round(b.y) + off), b.mode, b.node))
    return out


def follow(looks, log, b, **kw):
    f = Follow(b.map, log, M, LAG, R, **kw)
    return f, [f.look(*k) for k in looks]


def walk_and_jump(b):
    press(b, 0.3, "right", until=1.5)
    press(b, 0.9, "jump", until=1.0)
    return b


def test_the_model_beside_the_tracker_flags_nothing_when_all_is_as_the_keys_say():
    b = walk_and_jump(body())
    f, got = follow(film(b), b.log, b)
    assert not any(g.flag for g in got) and max(g.gap for g in got if g.gap is not None) < 4.0


@pytest.mark.parametrize("lost, at, within", [("jump", 0.9, 0.25), ("right", 0.3, 0.30)])
def test_a_key_the_game_did_not_take_is_flagged(lost, at, within):
    b, full = body(), walk_and_jump(body()).log
    for t, k, d in full.ev:                                                 # the game's body never sees that press
        if k != lost:
            b.log.key(t, k, d)
    f, got = follow(film(b), full, b)
    flags = [k[0] for k, g in zip(film_times(got), got) if g.flag]
    assert flags and at + LAG < flags[0] <= at + LAG + within


def film_times(got):
    return [(g.t,) for g in got]


def test_a_throw_by_a_mob_is_flagged():
    b = body(300.0)
    looks = film(b, seconds=1.0)
    b.throw(1)
    looks += film(b, seconds=2.0)
    f, got = follow(looks, b.log, b)
    flags = [g.t for g in got if g.flag]
    assert flags and 1.0 < flags[0] <= 1.2


def told_late(key, climb_told, off=0.007):
    """A drop (`down`) or a run off an open end with up tapped in the flight (`up`), down to the ground 120 px lower. The delay the model believes is 14 ms and its early copy runs 28 ms ahead: 14 ms ahead of
    what has been told. The key is let go of `off` s after a look, and the brain hears of it on the next one. The pictures' moment wanders: before the landing they show us 20 ms further on, so the middle copy
    goes astray and is set on the early one, with its keys. -> (the model, the log as told, our true body)"""
    dt, late = 1 / 30, 0.014
    b = body(300.0 if key == "down" else 585.0, lag=0.014)
    let = 0.6 + off
    if key == "down":
        press(b, 0.4, "down", until=let)
        press(b, 0.45, "jump", until=0.5)
    else:
        press(b, 0.2, "right", until=1.4)
        press(b, 0.45, "up", until=let)
    log, told = KeyLog(), 0.0
    f = Follow(b.map, log, M, late, dataclasses.replace(R, climb_told=climb_told))
    for n in range(1, 46):
        t = n * dt
        b.run(t + (0.020 if b.vy > 500.0 else 0.0))
        for e in b.log.ev:
            if told < e[0] <= t:
                log.key(*e)
        told = t
        f.look(t, (round(b.x), round(b.y) + R.feet_px), b.mode, b.node)
    return f, log, b


@pytest.mark.parametrize("key", ["up", "down"])
def test_a_climb_key_let_go_of_and_told_a_look_late_does_not_stay_down_in_the_forecasts(key):
    """Three simulated hunts paced 30 to 94 s: the mover threw every take-off away, foretold as a drop (docs/plans/movement/clear-loop.md, the round's pacing)."""
    f, log, b = told_late(key, False)
    assert b.mode == STAND and b.node == 3 and key not in log.at(f.copies[1].kt) and key in f.copies[1].held       # (the fault, the switch off)
    f, log, b = told_late(key, True)
    assert key not in f.copies[1].held and not {"up", "down"} & f.copies[1].held.keys()


def test_with_the_climb_key_let_go_of_a_jump_is_foretold_as_a_jump():
    def jump(climb_told):
        f, log, b = told_late("down", climb_told)
        t = f.t + 0.05
        return forecast(f.copies[1].clone(log.plan([(t, "jump", True), (t + 0.08, "jump", False)])))
    wrong, right = jump(False), jump(True)
    assert right.place == STAND and right.t - 1.5 > AIR_S                      # up and down again
    assert wrong.t < right.t - 0.3                                             # (down held: no floor to drop to, it stays where it is)


@pytest.mark.parametrize("key", ["up", "down"])
def test_a_climb_key_that_is_down_stays_down_in_the_model(key):
    b = body(300.0)
    press(b, 0.4, key, until=9.0)
    f = Follow(b.map, b.log, M, 0.014, dataclasses.replace(R, climb_told=True))
    for k in film(b, seconds=1.0):
        f.look(*k)
    assert key in f.copies[1].held


def test_our_tag_hidden_the_model_says_where_we_are_for_a_second_and_after_a_hit_it_does_not():
    b = walk_and_jump(body())
    looks = film(b, hide=((0.5, 1.45),))
    f = Follow(b.map, b.log, M, LAG, R)
    c = walk_and_jump(body())
    for k in looks:
        f.look(*k)
        c.run(k[0])
        if 0.6 < k[0] < 1.4:
            w = f.where()
            assert w is not None and abs(w.x - c.x) < 4 and abs(w.y - c.y) < 6 and w.place == c.mode, k[0]
    b = walk_and_jump(body())
    looks = film(b, hide=((0.5, 1.9),))
    f = Follow(b.map, b.log, M, LAG, R)
    for k in looks:
        f.look(*k)
        if k[0] > 0.5 + R.hidden_s + 0.05 and k[0] < 1.9:
            assert f.where() is None                                        # over a second: not known
    b = walk_and_jump(body())
    f = Follow(b.map, b.log, M, LAG, R)
    for k in film(b, hide=((0.5, 1.45),)):
        f.look(*k)
        if k[0] >= 1.0:
            f.hurt()                                                        # our HP changed inside the hole
        if 1.0 <= k[0] < 1.4:
            assert f.where() is None


# ---------------------------------------------------------------------------------------------------- the delay
def hop_looks(true_lag, key_t, phase, noise=0.0, seed=0):
    import random
    rng, b = random.Random(seed), body(300.0, 3, lag=true_lag)
    b.log.key(key_t, "jump", True)
    b.log.key(key_t + 0.06, "jump", False)
    out, t = [], key_t - 0.1 + phase
    while t < key_t + 1.0:
        b.run(t)
        out.append((t, b.x, float(round(b.y + rng.uniform(-noise, noise))), b.mode, b.node))
        t += 1 / 30
    return out


def test_the_delay_is_measured_from_our_own_level_jumps():
    d = Delay(0.045, R)
    assert d.value == 0.045                                                 # the start value, until a jump is seen
    for i in range(30):
        got = d.jump(0.5, hop_looks(0.093, 0.5, i / 30 / 30, 0.4, i))
        assert got == pytest.approx(0.093, abs=0.012)
    assert d.value == pytest.approx(0.093, abs=0.003) and d.n == 30
    for i in range(14):                                                     # a real step of 16 ms, noticed
        d.jump(0.5, hop_looks(0.109, 0.5, i / 14 / 30, 0.4, i))
    assert d.value > 0.101


def test_a_jump_that_ends_elsewhere_or_is_hidden_measures_nothing():
    d = Delay(0.045, R)
    looks = hop_looks(0.09, 0.5, 0.0)
    up = [(t, x, y, m, 2 if t > 0.9 else n) for t, x, y, m, n in looks]       # it came down on another floor
    assert d.jump(0.5, up) is None
    assert d.jump(0.5, [k for k in looks if not 0.6 < k[0] < 1.0]) is None      # most of the flight not seen
    assert d.value == 0.045 and d.n == 0


# ---------------------------------------------------------------------------------------------------- whose numbers
def test_the_characters_speeds_come_from_its_facts():
    from neuro import profile
    from neuro.track import facts as F
    reg = F.base()
    F.add_profile(reg, profile.load("Neuralz"))
    assert motion_of(reg) == Motion(reg["us.walk_speed"], reg["us.climb_speed"], reg["us.jump_speed"], reg["game.gravity"])
    b = body(motion=motion_of(reg)._replace(walk=200.0))
    press(b, 0.0, "right")
    b.run(1.0)
    assert b.vx == 200.0


def test_every_rule_has_its_line_in_the_game_rules():
    """Each number of config `Body` that is the game's is written in docs/game_rules.md, on a line that names its config field."""
    from pathlib import Path
    from neuro.nav.body import OURS
    text = (Path(__file__).resolve().parents[1] / "docs" / "game_rules.md").read_text(encoding="utf-8")
    missing = [k for k in vars(R) if k not in OURS and f"`Body.{k}`" not in text]
    assert not missing


def test_the_map_as_the_body_meets_it():
    t = Terrain(Graph(the_map(fh(6, 600, 300, 600, 325), fh(7, 0, 200, 0, 300), ropes=ROPE_MAP["ropes"]), edges=False), R)
    assert [w[0] for w in t.walls] == [0]                                    # the stub under an end is no wall
    assert t.y(1, 50.0) == 300.0 and (t.left, t.right) == (-400 + R.side_px, 1000 - R.side_px)
    assert SimpleNamespace(**dict(zip("x top bottom node".split(), t.ropes[0]))).x == 500
