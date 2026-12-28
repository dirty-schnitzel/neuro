"""The Motor's movement gestures (PLAN-movement V10, step MV-3): a jump at a told moment with the walk key held, the grab of a rope, the drop, the leap
off a rope, the held jump key of a run of hops, a gesture drafted and dropped before any key; and what the Motor expects of the body by the body
model's rules (neuro/nav/body.py). The small made-up style of test_motor_gestures.py, a fake clock."""
import pytest

from neuro.config import Body as Rules
from neuro.config import Motor as MotorCfg
from neuro.motor import gestures as G
from neuro.motor.motor import INF, Expect
from test_motor_gestures import REF, Rig

AIR = REF["us.air_s"]


class World(Rig):
    """The rig, its events as (when, the key, is it a key-up)."""

    @property
    def now(self):
        return self.t

    @property
    def sent(self):
        return [(t, k, e == "up") for t, k, e in self.events]


def keys(w, *roles):
    return [e for e in w.sent if e[1] in roles]


# ---- a jump at a moment --------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(6))
def test_a_jump_at_a_moment_goes_down_then_with_the_walk_key_left_alone(seed):
    w = World(seed=seed, humanize=True)
    w.m.hold({"right"})
    w.run(0.4)
    h = w.m.play(G.Jump("right", moving=True), ("at", 0.777))
    w.run(1.5)
    assert not h.refused and [round(t, 4) for t, k, up in keys(w, "shift") if not up] == [0.777]
    assert [up for _, _, up in keys(w, "right")] == [False]             # one press, never let go
    assert w.m.want == {"right"}


def test_a_jump_at_a_moment_waits_for_the_swings_end_and_the_error_it_is_known_with():
    w = World()
    s = w.m.play(G.GroundShot("right"))
    end = w.m.expect.swing_until
    w.run(end - 0.1)
    h = w.m.play(G.Jump("right", moving=True), ("at", end + 0.01))
    assert h.t >= end + MotorCfg().swing_end_s - 1e-9 and not s.refused
    late = w.m.play(G.Jump("right", moving=True), ("at", 0.0))          # a moment gone by: at once, never in the past
    assert late.t > w.now


def test_the_flights_own_seconds_are_the_landing_the_motor_expects():
    w = World()
    h = w.m.play(G.Jump("right", moving=True), ("at", 0.5), air=0.91)
    assert w.m.expect.air_until == pytest.approx(h.t + 0.91)
    w.run(0.6)
    w.m.confirm("takeoff", 0.52, air=0.3)                                # (the brain's own guess for a level floor)
    assert w.m.expect.air_until == pytest.approx(0.52 - w.m.period / 2 + 0.91)
    w.run(1.6)
    w.m.play(G.Jump("right", moving=True), ("at", 2.0))
    assert w.m.expect.air_until == pytest.approx(2.0 + AIR)


# ---- drafted, then played or dropped ---------------------------------------------------------------------------------------
def test_a_draft_presses_nothing_and_says_what_it_would_press():
    w = World()
    w.m.hold({"right"})
    w.run(0.3)
    before, n = w.m.expect.state(), len(w.sent)
    h = w.m.draft(G.Grab("right", up=0.12), ("at", 0.8))
    ev = w.m.keys_of(h)
    assert ("jump", True) in [(r, d) for _, r, d in ev] and [round(t, 4) for t, r, d in ev if r == "up"] == [0.92]
    assert w.m.expect.state() == before and w.m.want == {"right"} and all(k != "up" for k in w.m.plan)
    w.m.drop(h)
    w.run(1.5)
    assert len(w.sent) == n and w.m.want == {"right"} and h.cancelled
    h = w.m.commit(w.m.draft(G.Grab("right", up=0.12), ("at", 1.8)))
    w.run(3.0)
    assert [k for _, k, up in w.sent[n:] if not up] == ["shift", "up"] and w.m.want == {"right", "up"}


def test_the_keys_to_come_are_told_on_the_runs_clock():
    w = World()
    w.m.t0 = 0.0
    w.m.hold({"right"})
    w.m.play(G.Jump("right", moving=True), ("at", 0.5))
    got = w.m.planned()
    assert [r for _, r, d in got if d] == ["right", "jump"] and [t for t, r, d in got if r == "jump" and d] == [pytest.approx(0.5)]
    w.run(0.52)
    assert [(r, d) for _, r, d in w.m.planned()] == [("right", True), ("jump", True), ("jump", False)]       # sent, not handed out yet
    w.m.tick(0.51)
    assert [(r, d) for _, r, d in w.m.planned()] == [("jump", False)]


# ---- a rope's grab, the drop ---------------------------------------------------------------------------------------------------
def test_a_grab_holds_up_from_its_moment_until_it_is_let_go():
    w = World()
    w.m.hold({"left"})
    w.run(0.2)
    w.m.play(G.Grab("left", up=0.105), ("at", 0.5))
    w.run(1.4)
    w.m.hold({"up"})                                                     # on the rope: the walk key may go
    w.run(2.0)
    assert [(round(t, 3), up) for t, k, up in w.sent if k == "up"] == [(0.605, False)]
    w.m.hold(set())
    w.run(2.4)
    assert [up for _, k, up in w.sent if k == "up"] == [False, True] and not w.m.held()


def test_a_grab_taken_back_before_its_keys_leaves_up_alone():
    w = World()
    w.m.hold({"left"})
    w.run(0.2)
    h = w.m.play(G.Grab("left", up=0.105), ("at", 0.5))
    w.m.cancel(h)
    w.run(1.4)
    assert not keys(w, "shift", "up") and w.m.want == {"left"} and w.m.held() == {"left"}


def test_a_drop_has_down_under_its_jump_key_and_the_walk_key_stays():
    w = World()
    w.m.hold({"left"})
    w.run(0.2)
    h = w.m.play(G.Drop(down=-0.10, hold=0.30), ("at", 0.6))
    w.run(1.6)
    dn = [(round(t, 3), up) for t, k, up in w.sent if k == "down"]
    assert dn == [(0.5, False), (0.8, True)] and h.t == pytest.approx(0.6)
    assert [up for _, k, up in w.sent if k == "left"] == [False] and w.m.want == {"left"}


# ---- off a rope --------------------------------------------------------------------------------------------------------------------
def test_a_leap_lets_down_go_before_the_jump_key_and_presses_its_side():
    w = World()
    w.m.hold({"down"})
    w.run(0.5)
    w.m.play(G.Leap("right", lead=0.12, let_go=("down", -0.2)), ("at", 1.0))
    w.run(2.0)
    assert [(round(t, 3), k, up) for t, k, up in w.sent if k in ("down", "right") or (k == "shift" and not up)][1:] == [
        (0.8, "down", True), (0.88, "right", False), (1.0, "shift", False)]
    assert w.m.want == {"right"} and w.m.held() == {"right"}


def test_a_leap_to_another_rope_keeps_up_and_one_to_a_floor_lets_it_go():
    for let_go, held in ((None, {"right", "up"}), (("up", 0.07), {"right"})):
        w = World()
        w.m.hold({"up"})
        w.run(0.5)
        w.m.play(G.Leap("right", lead=0.12, let_go=let_go), ("at", 1.0))
        w.run(2.0)
        assert w.m.held() == held == w.m.want
        assert [round(t, 3) for t, k, up in w.sent if k == "up" and up] == ([] if let_go is None else [1.07])


def test_a_leap_with_its_side_down_already_presses_no_walk_key():
    w = World()
    w.m.hold({"up", "left"})
    w.run(0.5)
    n = len(w.sent)
    w.m.play(G.Leap("left", lead=0.12, let_go=("up", 0.05)), ("at", 1.0))
    w.run(2.0)
    assert not [e for e in w.sent[n:] if e[1] == "left"] and w.m.held() == {"left"}


# ---- the held jump key -------------------------------------------------------------------------------------------------------------
def test_a_run_of_hops_is_one_jump_key_held_until_its_last_hop_is_begun():
    w = World()
    w.m.hold({"right"})
    w.run(0.2)
    h = w.m.play(G.Hops("right", 3), ("at", 0.5))
    w.run(4.0)
    d, u = (t for t, k, _ in w.sent if k == "shift")
    assert d == pytest.approx(0.5) and 0.5 + 2 * AIR < u < 0.5 + 3 * AIR - 0.05
    assert w.m.expect.air_until == pytest.approx(0.5 + 3 * AIR) and h.takeoff == pytest.approx(0.5)


# ---- what the body does with our keys: the body model's rules -----------------------------------------------------------------------
def test_a_jump_key_still_down_at_a_landing_jumps_again_only_after_a_long_hold():
    r = Rules()
    e = Expect()
    e.jump(0.0, 0.2, 0.6, 0.0)
    assert e.air_until == 0.6
    assert e.jump(0.6 - r.rejump_s + 0.05, 0.9, 0.6, 0.0) is None and e.air_until == 0.6             # down 0.35 s: nothing
    assert e.jump(0.6 - r.rejump_s - 0.05, 0.9, 0.6, 0.0) == 0.6 and e.air_until == pytest.approx(1.2)


def test_a_jump_key_in_a_swing_is_lost_but_for_its_last_moment_and_never_waits_for_its_end():
    r = Rules()
    e = Expect()
    e.attack(0.0, 0.1, 0.6, False)
    assert e.jump(0.4, 0.9, 0.5, 0.0) is None and e.air_until == -INF
    assert e.jump(0.6 - r.swing_late_s / 2, 0.9, 0.5, 0.0) == pytest.approx(0.6 - r.swing_late_s / 2)


def test_on_a_rope_an_attack_key_casts_nothing_and_a_buff_holds_the_climb():
    e = Expect()
    e.rope = True
    assert e.attack(0.0, 0.1, 0.6, True) == [] and e.swing_until == -INF
    e.act(0.0, 0.8)
    assert e.swing_until == 0.8
    e.rope = False
    assert e.attack(1.0, 1.1, 0.6, True) == [1.0]


# ---- keys at a moment ----------------------------------------------------------------------------------------------------------------
def test_held_keys_can_change_at_a_told_moment():
    w = World()
    w.m.hold({"up"})
    w.run(0.3)
    w.m.hold({"right"}, at=0.9)
    w.run(0.85)
    assert w.m.held() == {"up"} and w.m.want == {"right"}
    w.m.hold({"right"})                                                  # asked again meanwhile: nothing changes
    w.run(1.2)
    got = [(round(t, 3), k, up) for t, k, up in w.sent][1:]
    assert sorted(got) == [(0.9, "right", False), (0.9, "up", True)]


def test_a_change_told_ahead_can_be_taken_back():
    w = World()
    w.m.hold({"right"})
    w.run(0.3)
    w.m.hold(set(), at=0.9)
    w.run(0.5)
    w.m.hold({"right"})
    w.run(1.5)
    assert w.m.held() == {"right"} and len(w.sent) == 1


def test_a_leap_taken_back_before_its_keys_climbs_on():
    w = World()
    w.m.hold({"down"})
    w.run(0.5)
    h = w.m.play(G.Leap("right", lead=0.12, let_go=("down", -0.2)), ("at", 1.0))
    assert not w.m.begun(h)
    w.m.cancel(h)
    w.run(2.0)
    assert w.m.held() == {"down"} and len(w.sent) == 1


def test_a_leap_at_another_rope_from_a_climb_down_presses_up_in_its_flight():
    w = World()
    w.m.hold({"down"})
    w.run(0.5)
    h = w.m.play(G.Leap("right", lead=0.12, let_go=("down", -0.2), up=0.1), ("at", 1.0))
    w.run(0.85)
    assert w.m.begun(h)
    w.run(2.0)
    assert [round(t, 3) for t, k, up in w.sent if k == "up"] == [1.1] and w.m.held() == {"right", "up"} == w.m.want


def test_a_climb_key_still_to_come_is_pressed_all_the_same_when_the_leap_that_ends_it_is_handed_over():
    """The rope's top is near: the climb and its leap are asked on one look (the simulator, Line 1: the leap was made with no climb before it)."""
    w = World(humanize=True, seed=3)
    w.m.hold({"up"})
    w.m.play(G.Leap("right", lead=0.02, let_go=("up", 0.05)), ("at", 0.12))
    w.run(1.0)
    assert [(k, up) for _, k, up in w.sent if k == "up"] == [("up", False), ("up", True)] and w.m.held() == {"right"}


# ---- the side we face (PLAN-movement MV-3, the live hunt of 2026-12-26: 13 of 465 throws the wrong way on a key never sent, more on one the game ignored) ----
def faces(w, side):
    return w.m.expect.facing(w.now) == side and w.m.expect.facing(INF) == side


def test_a_walk_key_taken_back_before_it_went_down_turned_nobody():
    w = World()
    w.m.play(G.Turn("left"))
    w.run(1.0)
    w.m.hold({"right"}, at=w.now + 0.3)
    assert w.m.expect.facing(INF) == "right" and w.m.expect.facing(w.now) == "left"
    w.run(w.now + 0.1)
    w.m.hold(set())
    w.run(w.now + 1.0)
    assert not keys(w, "right") and faces(w, "left")


def test_a_gesture_dropped_or_a_pause_leaves_the_side_the_sent_keys_gave():
    w = World()
    w.m.play(G.Turn("left"))
    w.run(1.0)
    w.m.play(G.GroundShot("left"))
    h = w.m.play(G.Jump("right", moving=True), ("at", w.now + 2.0))
    w.m.cancel(h)
    w.m.hold(set())
    assert w.m.expect.facing(INF) == "left"
    w.m.hold({"right"}, at=w.now + 0.5)
    w.m.release_all()
    w.run(w.now + 1.5)
    assert not keys(w, "right") and faces(w, "left")


def test_a_walk_key_down_only_inside_a_swing_turns_nobody_and_one_still_down_at_its_end_does():
    """docs/game_rules.md A5: direction and stance are frozen until the attack animation is over."""
    for more, side in ((-0.1, "left"), (0.1, "right")):
        w = World()
        w.m.play(G.Turn("left"))
        w.run(1.0)
        w.m.play(G.GroundShot("left"))
        end = w.m.expect.swing_until
        w.run(end - 0.35)
        w.m.hold({"right"})
        w.run(end + more - 0.02)
        w.m.hold(set())
        w.run(end + 1.0)
        assert len(keys(w, "right")) == 2 and faces(w, side), more


@pytest.mark.parametrize("held, tapped", [("right", "left"), ("left", "right")])
def test_a_walk_key_tapped_while_the_other_is_held_turns_nobody(held, tapped):
    """The hunt of 2026-12-28, 50.20 s: right held, left down for 41 ms, then four throws judged on the wrong side."""
    w = World()
    w.m.hold({held})
    w.run(1.0)
    w.m.hold({held, tapped})
    w.run(1.0 + 0.01)
    assert w.m.held() == {held, tapped} and w.m.expect.facing(w.now) == held
    w.run(1.041)
    w.m.hold({held})
    w.run(1.2)
    assert len(keys(w, tapped)) == 2 and faces(w, held)
    w.run(5.0)
    w.m.hold(set())
    w.run(5.5)
    assert w.m.held() == set() and faces(w, held)


def test_a_roll_of_the_walk_keys_turns_at_the_old_ones_release():
    e = Expect()
    old, new = [0.0, 0.6, None, None, "right"], [0.5, INF, None, None, "left"]
    e.face(old)
    e.face(new)
    assert [e.facing(t) for t in (0.4, 0.55, 0.61, INF)] == ["right", "right", "left", "left"]
    new[1] = 0.7
    assert e.facing(INF) == "left"
    new[1] = 0.6                                                         # (both let go at once)
    assert e.facing(INF) == "right"


def test_a_walk_key_let_go_in_a_swing_turns_us_at_its_end():
    e = Expect()
    e.face([0.0, 1.2, None, None, "right"])
    e.face([0.9, INF, None, None, "left"])
    e.attack(1.0, 1.05, 0.6, False)
    assert [e.facing(t) for t in (0.95, 1.3, 1.59, 1.61, INF)] == ["right", "right", "right", "left", "left"]
    e.faces[-1][1] = 1.4                                                 # up before the swing is over: he never turned
    assert e.facing(INF) == "right"


def test_a_tap_beside_a_held_key_taken_back_or_never_sent_leaves_its_side():
    w = World()
    w.m.hold({"right"})
    w.run(1.0)
    w.m.hold({"right", "left"}, at=1.5)
    assert w.m.expect.facing(INF) == "right"
    w.run(1.2)
    w.m.hold({"right"})
    w.run(2.0)
    assert not keys(w, "left") and faces(w, "right")
    w.m.hold({"left"}, at=2.5)
    assert w.m.expect.facing(INF) == "left"
    w.m.keys.focused = lambda: False                                                    # the focus is lost before the turn: every key up, nothing more goes out
    w.run(2.2)
    w.m.keys.focused = lambda: True
    w.run(3.0)
    assert not keys(w, "left") and w.m.held() == set() and faces(w, "right")


def test_a_key_held_through_many_taps_of_the_other_is_not_forgotten():
    w = World()
    w.m.hold({"right"})
    w.run(0.5)
    for _ in range(12):
        w.m.hold({"right", "left"})
        w.run(w.now + 0.05)
        w.m.hold({"right"})
        w.run(w.now + 0.05)
    assert len(keys(w, "left")) == 24 and faces(w, "right")


def test_the_side_outlives_many_presses_that_turned_nobody():
    w = World()
    w.m.play(G.Turn("left"))
    w.run(1.0)
    for _ in range(20):
        w.m.hold({"right"}, at=w.now + 0.3)
        w.run(w.now + 0.05)
        w.m.hold(set())
        w.run(w.now + 0.05)
    assert faces(w, "left")
