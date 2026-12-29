"""neuro/track/us.py (PLAN-tracker step 4b): our feet from our tag (or a piece of it in the tag list), placed by
the graph's one rule, and every stuck case nav/selfstate.py's docstring lists (the same cases as test_selfstate.py,
on Line 1 <Area 1>'s real graph: our feet = the tag's top - 1, SelfState's y = the tag's top)."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from neuro.config import Track
from neuro.track.graph import Graph
from neuro.track.us import Us

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "mcw"
TAG = (100, 300, 74, 17)                 # our tag on the screen: centre x 137, top 300 -> feet (137, 299) + camera


@pytest.fixture(scope="module")
def graph():
    return Graph.for_map(10003061, ASSETS, edges=False)     # Line 1 <Area 1>: hub 273 at y 198, ladder 778, cart 275


def at(t, x, y, tags=(), tag=TAG):
    """A frame whose camera puts our feet at map (x, y) (the tag's top - 1)."""
    C = (x - (TAG[0] + TAG[2] / 2), y - (TAG[1] - 1))
    return SimpleNamespace(t=t, scene_cam=C, tag=tag, tags=list(tags), slots={}, hp=None, mp=None, exp_points=None)


def run(us, frames, held=()):
    """frames = [(t, x, y)] with `held` keys down from the first -> the last state."""
    keys = [{"t": 0.0, "key": k, "down": True} for k in held] or None     # none held: our keys unknown (live)
    for i, (t, x, y) in enumerate(frames):
        us.update(at(t, x, y), keys if i == 0 else None)
    return us.state()


def keys_now(us, held):
    """Change the keys held to exactly `held` (as events)."""
    ev = [{"t": 0, "key": k, "down": False} for k in us.held - set(held)]
    ev += [{"t": 0, "key": k, "down": True} for k in set(held) - us.held]
    return ev


def test_standing_on_the_hub(graph):
    s = run(Us(graph), [(i * 0.04, 1000 + i * 5, 198.5) for i in range(5)])
    assert s["place"] == "stand" and s["node"] == 273 and s["src"] == "tag" and s["seen"]
    assert s["vx"] == pytest.approx(125, abs=1) and s["act"] == "walk"


def test_on_a_rope_and_in_the_air(graph):
    s = run(Us(graph), [(i * 0.04, 1269, -1 - i * 5) for i in range(5)])          # climbing rope x 1267
    assert s["place"] == "rope" and graph.rope_x[-1 - s["node"]] == 1267 and s["act"] == "climb"
    s = run(Us(graph), [(i * 0.04, 1000 + 5 * i, 149 + 3 * i * i) for i in range(5)])   # jumping
    assert s["place"] == "air" and s["act"] == "air"


def test_tag_lost_keeps_the_last_place_unseen(graph):
    us = Us(graph)
    run(us, [(0.0, 1004, 197.5)])
    us.update(at(0.04, 1004, 197.5, tag=None))
    s = us.state()
    assert not s["seen"] and s["cover"] == "unseen" and s["place"] == "stand" and s["x"] == 1004


def test_hanging_still_a_few_px_off_a_ladder_is_on_it(graph):
    """runs/v2 08:51: ladder 778 (15..176), read at x 787.7 -> "air" 21 s."""
    s = run(Us(graph), [(i * 0.04, 787.7, 89.3) for i in range(12)])
    assert s["place"] == "rope" and graph.rope_x[-1 - s["node"]] == 778


def test_a_jump_apex_next_to_a_ladder_stays_air(graph):
    us = Us(graph)
    for i, y in enumerate([119, 99, 91, 89, 91, 99, 119]):    # up and down again: never still for 0.25 s
        us.update(at(i * 0.04, 790, y))
        assert us.state()["place"] == "air", (i, y)


def test_walk_key_held_without_moving_next_to_a_ladder_is_hanging_on_it(graph):
    """runs/v2 09:21: under the top of ladder 778 (SelfState read it as standing on 65 via the minimap's floor; the
    exact tag there is 12 px under the floor), and at the floor's own height: walking does nothing -> on the ladder."""
    s = run(Us(graph), [(i * 0.04, 787.8, 25.4) for i in range(15)], held=("right",))
    assert s["place"] == "rope" and graph.rope_x[-1 - s["node"]] == 778
    us = Us(graph)
    us.update(at(0.0, 787.8, 13.0), [{"t": 0, "key": "right", "down": True}])
    assert us.state()["place"] == "stand"                    # not yet: 0.4 s of a walk key first
    for i in range(1, 15):
        us.update(at(i * 0.04, 787.8, 13.0))
    s = us.state()
    assert s["place"] == "rope" and graph.rope_x[-1 - s["node"]] == 778


def test_walking_on_a_platform_past_a_ladder_top_stays_ground(graph):
    s = run(Us(graph), [(i * 0.04, 760 + 5 * i, 12) for i in range(15)], held=("right",))
    assert s["place"] == "stand" and s["node"] == 65


def test_a_found_hang_holds_until_we_move_and_attacking_doesnt_count(graph):
    us = Us(graph)
    run(us, [(i * 0.04, 787.8, 13.0) for i in range(15)], held=("right",))
    assert us.state()["place"] == "rope"
    us.update(at(0.7, 787.8, 13.0), keys_now(us, {"up"}))     # a ladder move now: still on it
    assert us.state()["place"] == "rope"
    us.update(at(0.9, 800.0, 13.0), keys_now(us, set()))      # moved off it
    assert us.state()["place"] == "stand" and us.place.hang is None
    s = run(Us(graph), [(i * 0.04, 1621, 197) for i in range(15)], held=("c", "right"))   # attack + a walk key next
    assert s["place"] == "stand"                              # to a rope: frozen by the swing, no hang


def test_a_walk_key_right_after_the_attack_key_is_no_hang(graph):
    """runs/v2 10:44 t=792: the swing's tail holds us still, next to a ladder."""
    us = Us(graph)
    t = 0.0
    for i in range(10):
        us.update(at(t, 2084, 72), keys_now(us, {"c"}))
        t += 0.04
    for i in range(16):                                       # key up, 0.64 s of a walk key without moving
        us.update(at(t, 2084, 72), keys_now(us, {"left"}))
        t += 0.04
    s = us.state()
    assert s["place"] == "stand" and s["node"] == 79
    for i in range(25):                                       # still no move long after the swing: a real hang
        us.update(at(t, 2084, 72))
        t += 0.04
    assert us.state()["place"] == "rope"


def test_climbing_a_ladder_whose_tag_reads_10_px_off_stays_on_it(graph):
    """runs/v2 19:15: ladder x 778, the tag at x 788 - rope / air flips let go of `up`."""
    us = Us(graph)
    t, y = 0.0, 149.0
    for i in range(10):
        us.update(at(t, 788, y))
        t += 0.04
    assert us.state()["place"] == "rope"
    us.update(at(t, 788, y), keys_now(us, {"up"}))
    while y > 40:
        y -= 5
        t += 0.04
        us.update(at(t, 788, y))
        assert us.state()["place"] == "rope", y


def test_under_a_ladder_top_is_not_the_floor(graph):
    """runs/v2 19:13: y 26 (tag), the floor at 13: 12 px under it is not standing on it."""
    s = run(Us(graph), [(i * 0.04, 788, 25.4) for i in range(12)], held=("c",))
    assert s["place"] == "rope"


def test_leaping_off_a_ladder_leaves_it(graph):
    us = Us(graph)
    for i in range(10):
        us.update(at(i * 0.04, 788, 99))
    assert us.state()["place"] == "rope"
    us.update(at(0.4, 788, 99), [{"t": 0, "key": "left", "down": True}])
    for i in range(1, 10):
        us.update(at(0.4 + i * 0.04, 788 + 8 * i, 99 - i))
    assert us.state()["place"] == "air"


def test_standing_just_past_a_platforms_end_is_on_it(graph):
    """runs/v2 20261106_162027_12 t=798: dropped onto cart 275 (right end 382, y 260), read x 388 y 266 (tag)."""
    us = Us(graph)
    us.update(at(0.0, 388.1, 265.2))
    assert us.state()["place"] == "air"                       # not yet: could be passing through
    for i in range(1, 12):
        us.update(at(i * 0.05, 388.1, 265.2))
    s = us.state()
    assert s["place"] == "stand" and s["node"] == 275 and s["x"] == 382
    for i in range(12, 40):                                   # and it stays so
        us.update(at(i * 0.05, 388.1, 265.2))
        assert us.state()["place"] == "stand" and us.state()["node"] == 275


def test_falling_past_a_platforms_end_stays_air(graph):
    us = Us(graph)
    for i in range(10):
        us.update(at(i * 0.05, 388, 239 + i * 8))
        assert us.state()["place"] == "air"


def test_leaving_a_platforms_end_lets_go_of_it(graph):
    us = Us(graph)
    for i in range(12):
        us.update(at(i * 0.05, 388.1, 265.2))
    us.update(at(0.65, 396, 281))
    assert us.state()["place"] == "air" and us.place.ledge is None


def test_a_rope_is_grabbed_only_with_up_or_down(graph):
    """Step 4b try 3 (the user, 2026-11-26: "They are grabbed by pressing up or down"): our keys known, a fall straight
    down past ladder 778 (x 778, 15..176) or a jump across it without up / down is not on it - every frame; a jump
    across it at 150 px/s with up held, or a fall past it with down, grabs it whatever the speed; up pressed and let go
    within grab_s of the frame counts. (Try 2's speed test called both grabs air.)"""
    us = Us(graph)
    us.update(at(0.0, 778, 40), [])                           # keys known, none down
    for i in range(1, 8):                                     # falling at 300 px/s right at the ladder's x
        us.update(at(i / 60, 778, 40 + 5 * i), [])
        assert us.state()["place"] == "air", i
    us = Us(graph)
    us.update(at(0.0, 750, 90), [])
    for i in range(1, 16):                                    # a jump across it: 150 px/s sideways
        us.update(at(i / 60, 750 + 2.5 * i, 90), [])
        assert us.state()["place"] == "air", i
    us = Us(graph)
    us.update(at(0.0, 750, 90), [{"t": 0.0, "key": "up", "down": True}])
    for i in range(1, 12):                                    # the same jump with up held: on it at its x
        us.update(at(i / 60, 750 + 2.5 * i, 90), [])          # (the game stops us there)
    s = us.state()
    assert s["place"] == "rope" and graph.rope_x[-1 - s["node"]] == 778 and us.place.why == "rule"
    us = Us(graph)
    us.update(at(0.0, 778, 40), [{"t": 0.0, "key": "down", "down": True}])
    us.update(at(1 / 60, 778, 45), [])
    assert us.state()["place"] == "rope"                      # a fall past it with down: grabbed
    us = Us(graph)
    us.update(at(0.0, 760, 90), [])
    us.update(at(1 / 60, 765, 90), [{"t": 0.005, "key": "up", "down": True}, {"t": 0.01, "key": "up", "down": False}])
    us.update(at(2 / 60, 773, 90), [])                        # up tapped 0.023 s before: counts
    assert us.state()["place"] == "rope"


def test_staying_on_a_rope_needs_no_key(graph):
    """Grabbed with up, then up let go: hanging and climbing on it stay on it; leaving it sideways is air. Right after
    a grab from a jump our 0.2 s speed still carries the jump (try 2's 22 broken grabs): on it all the same."""
    us = Us(graph)
    us.update(at(0.0, 750, 90), [{"t": 0.0, "key": "up", "down": True}])
    for i in range(1, 12):                                    # a jump into ladder 778 with up held
        us.update(at(i / 60, 750 + 2.5 * i, 90), [])
    us.update(at(12 / 60, 777.5, 90), [{"t": 0.19, "key": "up", "down": False}])
    for i in range(13, 25):                                   # up let go: hanging there, the jump's speed fading
        us.update(at(i / 60, 777.5, 90), [])
        assert us.state()["place"] == "rope", (i, us.place.vx)
    us = Us(graph)
    us.update(at(0.0, 778, 100), [{"t": 0.0, "key": "up", "down": True}])
    assert us.state()["place"] == "rope"
    us.update(at(0.04, 778, 100), [{"t": 0.03, "key": "up", "down": False}])
    for i in range(2, 20):
        us.update(at(i * 0.04, 778, 100 - (i % 5)), [])
        assert us.state()["place"] == "rope", i
    for i in range(1, 6):
        us.update(at(0.8 + i * 0.04, 778 + 8 * i, 100 - i), [])
    assert us.state()["place"] == "air"


def test_our_keys_unknown_the_plain_rule(graph):
    """Live, until PLAN-tracker step 9 hands our keys in: no key and no speed test - at a rope's x between its ends
    is on it (the graph's rule)."""
    us = Us(graph)
    for i in range(8):                                        # falling at 300 px/s at the ladder's x
        us.update(at(i / 60, 778, 40 + 5 * i))
    assert us.state()["place"] == "rope" and not us.keys_known


def walking(us, v=50.0, until=0.1):
    """Our exact tag for `until` seconds at 60 looks a second, walking at v px/s, at (1000, 197.5) on the last look
    (t 0; its camera is `then`'s): our left edge is at screen x 100 + v t from there on."""
    n = int(round(until * 60))
    for i in range(-n, 1):
        us.update(at(i / 60, 1000 + v * i / 60, 197.5))
    return us


def then(us, t, *tags):
    """A later look without our exact tag, the camera where it was at t 0 -> our box (x, y) or None."""
    us.update(at(t, 1000, 197.5, tags=tags, tag=None))
    return None if us.box is None else us.box[:2]


def test_our_tag_from_the_list_by_an_edge_where_our_motion_puts_it(graph):
    """Our tag reader missed it: a list box of our width, or a piece of it (front scenery over part of it: "Jenk",
    "sJob"), by the edge that is where our own motion puts it."""
    us = walking(Us(graph))                                                      # 50 px/s: 1 px in 0.02 s
    assert then(us, 0.02, (101, 300, 74, 17)) == (101, 300) and us.tag.src == "list" and us.state()["x"] == 1001
    assert then(us, 0.06, (103, 300, 38, 17)) == (103, 300) and us.state()["x"] == 1003      # the left piece
    assert then(us, 0.10, (142, 300, 37, 17)) == (105, 300) and us.state()["x"] == 1005      # the right piece
    assert then(us, 0.12, (130, 300, 65, 17)) is None and not us.state()["seen"]     # another player standing there
    assert then(us, 2.1, (205, 300, 74, 17)) is None                             # 2 s after our own tag: no more


def test_a_wider_box_is_never_our_place(graph):
    """The user's captures K1-K4 of 2026-12-22: the pet's whole tag near our last place (a floor above us at 0.2 s,
    beside us, over ours) and our tag run together with another's; what lies in a wider box is not known."""
    for t, box in ((0.2, (105, 180, 84, 19)), (0.033, (96, 320, 84, 19)), (0.033, (100, 300, 84, 19)),
                   (0.033, (100, 300, 140, 19)), (0.033, (40, 300, 134, 17))):
        us = walking(Us(graph), v=0.0)
        assert then(us, t, box) is None, box
        assert us.state()["x"] == 1000 and not us.state()["seen"]


def test_a_piece_with_no_edge_of_ours_is_not_our_place(graph):
    """K1, K2: the middle of our tag between a ladder's two rails, and a piece of the pet's tag beside us: neither
    edge of the box is an edge of our tag. And a walk: the cut edge stands still while ours goes on."""
    assert then(walking(Us(graph), v=0.0), 0.05, (113, 300, 46, 17)) is None     # 13 and 15 px inside our edges
    assert then(walking(Us(graph), v=0.0), 0.05, (64, 300, 51, 17)) is None      # the pet's, its left part
    us = walking(Us(graph), v=150.0)                                             # our left edge at 115 by 0.1 s
    assert then(us, 0.1, (100, 300, 40, 17)) is None
    assert then(us, 0.1, (115, 300, 40, 17)) == (115, 300)


def test_the_list_needs_our_own_speed(graph):
    """One sighting tells no speed: where our edges are by now is not known, so no box can be told to be ours."""
    us = Us(graph)
    us.update(at(0.0, 1000, 197.5))
    assert then(us, 0.02, (100, 300, 74, 17)) is None


def test_where_our_hidden_tag_must_be(graph):
    """`near` (the players' tracker reads it): our tag not found, the box where it is by now, for ours_list_s."""
    us = walking(Us(graph), v=150.0)
    assert us.near is None                                                       # found: no need
    assert then(us, 0.1) is None and us.near == (pytest.approx(115), 300, 74, 17)
    assert then(us, 2.1) is None and us.near is None
    us = Us(graph)
    us.update(at(0.0, 1000, 197.5))
    assert then(us, 0.02) is None and us.near == (100, 300, 74, 17)              # no speed known: where it was


def pressed(us, *events, until=None, casts=()):
    """Our key events [(t, key, down)] a look of 1/30 s at a time, `casts` = [(t, until)] told once they began -> the side at the end."""
    end, k = until if until is not None else max(t for t, _, _ in events) + 0.05, 0
    for n in range(int(end * 30) + 2):
        t = n / 30
        now = [{"t": a, "key": key, "down": down} for a, key, down in events[k:] if a <= t]
        k += len(now)
        us.update(at(t, 1000, 197.5), now)
        for a, b in casts:
            if t - 1 / 30 < a <= t:
                us.cast(a, b)
    return us.state()["facing"]


@pytest.mark.parametrize("held, tapped, side", [("right", "left", 1), ("left", "right", -1)])
def test_a_walk_key_tapped_while_the_other_is_held_turns_nobody(graph, held, tapped, side):
    """The hunt of 2026-12-28, 50.20 s: right held, left down for 41 ms, 4.3 s of walking and four throws to the right (game_rules.md A5)."""
    tap = [(0.1, held, True), (0.88, tapped, True), (0.9215, tapped, False)]
    assert pressed(Us(graph), *tap) == side
    assert pressed(Us(graph), *tap[:2], until=0.90) == side                     # both down: the side he had
    assert pressed(Us(graph), *tap, (5.2, held, False), until=5.5) == side      # ... and once both are up


def test_a_roll_of_the_walk_keys_turns_at_the_old_ones_release(graph):
    roll = [(0.1, "right", True), (0.50, "left", True), (0.60, "right", False)]
    assert pressed(Us(graph), *roll[:2], until=0.57) == 1
    assert pressed(Us(graph), *roll) == -1
    assert pressed(Us(graph), *roll, (0.9, "left", False)) == -1


def test_both_walk_keys_let_go_leave_the_side_of_the_one_down_alone_last(graph):
    both = [(0.1, "left", True), (0.5, "right", True)]
    assert pressed(Us(graph), *both, (0.7, "left", False), (0.8, "right", False)) == 1
    assert pressed(Us(graph), *both, (0.7, "left", False), (0.7, "right", False)) == -1
    assert pressed(Us(graph), *both, (0.7, "right", False), (0.8, "left", False)) == -1


def test_a_walk_key_let_go_or_pressed_in_a_swing_turns_us_at_its_end(graph):
    swing = [(1.0, 1.6)]
    held = [(0.1, "right", True), (0.9, "left", True), (1.2, "right", False)]
    assert pressed(Us(graph), *held, until=1.5, casts=swing) == 1               # the left one alone down, but he swings
    assert pressed(Us(graph), *held, until=1.7, casts=swing) == -1
    assert pressed(Us(graph), *held, (1.4, "left", False), until=1.7, casts=swing) == 1         # up before the end: nothing


def test_a_walk_key_that_was_down_when_the_swing_began_keeps_its_side(graph):
    """A turn before the throw's key counts, though the throw is known only afterwards (its MP step)."""
    assert pressed(Us(graph), (0.1, "right", True), (0.3, "right", False), (0.90, "left", True), until=1.3, casts=[(1.0, 1.6)]) == -1


def test_facing_follows_the_walk_keys_and_no_other(graph):
    us = Us(graph)
    us.update(at(0.05, 1000, 197.5), [{"t": 0, "key": "left", "down": True}, {"t": 0.04, "key": "left", "down": False}])
    assert us.state()["facing"] == -1
    us.update(at(0.1, 1000, 197.5), [{"t": 0.05, "key": "q", "down": True}])
    assert us.state()["facing"] == -1
    us.update(at(0.2, 1000, 197.5), [{"t": 0.15, "key": "right", "down": True}])
    assert us.state()["facing"] == 1


def test_a_blind_frame_changes_nothing(graph):
    us = Us(graph)
    run(us, [(i * 0.04, 1000, 197.5) for i in range(3)])
    f = at(0.2, 900, 100)
    f.scene_cam = None
    us.update(f)
    s = us.state()
    assert s["cover"] == "blind" and not s["seen"] and s["x"] == 1000 and s["place"] == "stand"


def test_hp_mp_exp_held_while_unreadable(graph):
    us = Us(graph, Track())
    f = at(0.0, 1000, 197.5)
    f.hp, f.mp, f.exp_points = (500, 600), (100, 120), 1234
    us.update(f)
    us.update(at(0.1, 1000, 197.5))
    s = us.state()
    assert s["hp"] == [500, 600] and s["mp"] == [100, 120] and s["exp"] == 1234


def test_a_place_by_the_visible_part_of_our_tag_is_our_place(graph):
    """FrameFacts.tag_part (perception/ourselves.py): the tag not read whole, its place known from what is visible of it and of us."""
    us = Us(graph)
    run(us, [(i * 0.04, 1000 + i * 5, 198.5) for i in range(5)])
    f = at(0.2, 1025, 198.5, tag=None, tags=[(97, 300, 90, 19)])          # (a wider box beside it: another's)
    f.tag_part = (*TAG, 0.71, "tag")
    us.update(f)
    s = us.state()
    assert s["seen"] and s["src"] == "part" and s["x"] == 1025 and s["node"] == 273 and s["vx"] == pytest.approx(125, abs=1)
    assert us.near is None and us.box == (*TAG, None) and not us.exact
    us.update(at(0.24, 1030, 198.5))
    assert us.exact


def test_the_exact_tag_goes_before_its_visible_part(graph):
    us = Us(graph)
    f = at(0.0, 1004, 197.5)
    f.tag_part = (500, 300, 74, 17, 0.7, "body")
    us.update(f)
    assert us.state()["src"] == "tag" and us.state()["x"] == 1004
