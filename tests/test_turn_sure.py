"""A shot turns us before it is thrown, and a turn too short for the game's 30 ms step leaves us not sure of our side (config Motor.turn_alone, turn_unsure; docs/game_rules.md A5). The case both are for:
the hunt of 2026-12-29, 525.08-527.8 s: the left arrow down alone for 4 ms before a backward shot to the left, and three stars to the right."""
from pathlib import Path

import numpy as np
import pytest

from neuro.brain.utility import style as styles
from neuro.brain.utility.combat import Combat
from neuro.config import Config
from neuro.config import Motor as MotorCfg
from neuro.facing import Faces, side_at, step_of
from neuro.motor import gestures as G
from neuro.motor.library import Library, alone_of
from neuro.runtime.door import Door, Expected
from test_motor_gestures import JJ2, OWN, REF, Rig
from test_utility import a_mob, on
from test_utility_combat import BACK, MOVE, PLACE, key, rig as look_rig, see

STEP = MotorCfg().turn_step_s
STYLE = styles.load.__globals__["json"].loads((Path(__file__).parents[1] / "styles" / "yoav-thief-m2fit.json").read_text(encoding="utf-8"))
ON, OFF = dict(turn_alone=True, turn_unsure=True), dict(turn_alone=False, turn_unsure=False)


def hands(seed, on=True, facts=REF, **more):
    return Rig(facts=facts, humanize=True, seed=seed, style=STYLE, mcfg=MotorCfg(**{**(ON if on else OFF), **more}))


def alone_ms(rig, side, at):
    """How long `side` was down alone, no swing running, in the stretch before the throw at `at`, ms - by the keys that went out."""
    down, was, best, swing = set(), None, 0.0, -1.0
    ev = [e for e in rig.events if e[0] <= at + 1e-9 and e[1] in ("left", "right", "space")]
    for t, k, e in [*ev, (at, None, None)]:
        if was is not None:
            best = max(best, t - max(was, swing))
        if k == "space" and e == "down" and t < at - 1e-9 and t >= swing:
            swing = t + rig.m.facts["us.swing_s"]
        if k in ("left", "right"):
            (down.add if e == "down" else down.discard)(k)
        was = t if down == {side} else None
        best = 0.0 if down == {G.OTHER[side]} and t >= swing else best
    return 1000 * best


def throws(intent, on=True, first="right", n=250, anchor=None, **kw):
    """The ms the new side was alone before the throw, a seed each; and how many were refused."""
    out, no = [], 0
    for seed in range(n):
        rig = hands(seed, on, **kw)
        rig.m.hold({first})
        rig.run(1.0)
        h = rig.m.play(intent, anchor)
        rig.run(4.0)
        if h.refused:
            no += 1
            assert rig.m.want == {first} and not rig.downs("space")             # nothing of it went out, and the walk goes on
        else:
            out.append(alone_ms(rig, "left", h.casts[0]))
    return np.array(out), no


# ---- the game's rule, in neuro/facing.py -----------------------------------------------------------------------------------
def test_a_key_alone_for_less_than_a_step_leaves_us_not_sure():
    ch = [(0.0, 1), (1.0, 0), (1.02, -1), (1.04, 0), (2.0, -1)]
    assert [side_at(t, ch, step=STEP) for t in (0.5, 1.01, 1.025, 1.5, 2.02, 2.031)] == [1, 1, 0, 0, 0, -1]
    assert [side_at(t, ch) for t in (0.5, 1.01, 1.025, 1.5)] == [1, 1, -1, -1]                   # (the switch off: as it was)
    # the time in a swing does not count, and one before it and one after it are two
    ch = [(0.0, 1), (1.0, -1), (1.61, 0)]
    assert side_at(1.6, ch, [(1.01, 1.6)], step=STEP) == 0 and side_at(3.0, ch, [(1.01, 1.6)], step=STEP) == 0
    assert side_at(3.0, ch, [(1.01, 1.58)], step=STEP) == -1 and side_at(3.0, ch, [(0.9, 1.7)], step=STEP) == 1
    # a short tap of the side we face changes nothing
    assert side_at(3.0, [(0.0, 1), (1.0, 0), (2.0, 1), (2.01, 0)], step=STEP) == 1


def test_faces_stays_right_when_its_old_changes_are_folded_away():
    f, g = Faces(1, STEP), Faces(1, STEP)
    g.key(0.0, "left", True), g.key(0.01, "left", False)
    assert g.at(5.0) == 0
    for k in range(60):
        for q in (f, g):
            q.key(1.0 + k, "up", True)
            q.key(1.0 + k, "right", True), q.key(1.005 + k, "right", False)
    assert f.at(100.0) == 1 and g.at(100.0) == 0                                # (never a whole step of either side)
    g.key(101.0, "right", True)
    assert g.at(101.02) == 0 and g.at(101.05) == 1


def test_the_moment_of_the_hunt_leaves_us_not_sure_and_the_switch_off_does_not():
    for step, want in ((STEP, 0), (0.0, -1)):
        f = Faces(0, step)
        for t, k, d in ((524.0, "right", True), (525.0811, "left", True), (525.0919, "right", False), (525.194, "left", False)):
            f.key(t, k, d)
        f.swing(525.0961, 525.6961)
        assert f.at(525.0961, begins=True) == want and f.at(526.0) == want


# ---- the Motor: the turn before the throw ----------------------------------------------------------------------------------
CASES = [(G.BackShot("left", off=(0.007, 0.135)), None), (G.BackShot("left"), None), (G.JumpShot("left"), None), (G.JumpShot("left", True), None), (G.GroundShot("left"), None),
         (G.HeldShot("left", 2), None), (G.JumpShot("left", off=(0.007, 0.06)), None), (G.JumpShot("left"), ("answer", None, OWN))]


@pytest.mark.parametrize("intent, anchor", CASES)
def test_no_shot_is_thrown_before_its_arrow_was_alone_for_a_step(intent, anchor):
    v, no = throws(intent, anchor=anchor)
    assert no == 0 and len(v) == 250 and v.min() >= 1000 * (STEP + MotorCfg().turn_wire_s) - 1e-3


def test_with_the_switch_off_they_are():
    v, _ = throws(CASES[0][0], on=False)
    assert np.mean(v < 30) > 0.3
    v, _ = throws(CASES[2][0], on=False)
    assert np.mean(v < 30) > 0.01


def test_a_window_that_leaves_no_turn_is_refused_and_the_keys_stay_as_they_were():
    """349.48 s of the same hunt: the tap that walks us least, 15 ms after the jump key, asked with an attack key 7 to 23 ms after it."""
    want = dict(lead=(-0.0149, -0.0149, 0.0225, 0.66), off=(0.007, 0.0226))
    v, no = throws(G.JumpShot("left", **want), n=60)
    assert no == 60
    v, no = throws(G.JumpShot("left", **want), on=False, n=60)
    assert no == 0 and np.mean(v < 30) > 0.9
    v, no = throws(G.JumpShot("left", lead=want["lead"], off=(0.007, 0.2)), n=60)           # ... and with a window that holds one it is thrown
    assert no == 0 and v.min() >= 30
    v, no = throws(G.BackShot("left", off=(0.007, 0.09)), n=60)                             # (every backward shot of theirs that soon turns too late: 87 to 90 ms, 4 and 0 ms alone)
    assert no == 60


def test_a_ground_shots_tap_is_not_lost_in_the_swing_before_it():
    """402.97 s: the arrow pressed and let go inside the swing, and the star to the other side."""
    worst = {True: [], False: []}
    for on_ in worst:
        for seed in range(150):
            rig = hands(seed, on_)
            rig.m.play(G.Turn("right"))
            rig.run(1.0)
            rig.m.play(G.GroundShot("right"))
            rig.run(rig.m.expect.free_at - 0.2)
            h = rig.m.play(G.GroundShot("left"), ("free", 0.02))
            rig.run(rig.t + 3.0)
            assert not h.refused
            worst[on_].append(alone_ms(rig, "left", h.casts[0]))
    assert min(worst[True]) >= 38 - 1e-3 and min(worst[False]) < 30


def test_an_arrow_that_went_down_just_now_is_waited_for():
    """No press of the gesture's own: the walk key is down already, for a moment only."""
    for seed in range(100):
        rig = hands(seed)
        rig.m.play(G.Turn("right"))
        rig.run(1.0)
        rig.m.hold({"left"})
        while not rig.downs("left"):
            rig.run(rig.t + 0.002)
        h = rig.m.play(G.JumpShot("left", True), ("free", 0.0))
        rig.run(rig.t + 2.0)
        assert not h.refused and alone_ms(rig, "left", h.casts[0]) >= 38 - 1e-3 and len(rig.downs("left")) == 1


def test_not_sure_the_next_shot_presses_its_arrow():
    """The moment's keys in the Motor: the shot in place that followed pressed none and flew right."""
    for unsure, arrows in ((True, 1), (False, 0)):
        for side in ("left", "right"):
            rig = hands(3, turn_unsure=unsure, on=False)
            rig.m.expect.side = "right"
            for d, u in ((0.0811, 0.194),):
                rig.m.expect.face([-1.0, 0.0919, None, None, "right"]), rig.m.expect.face([d, u, None, None, "left"])
            rig.m.expect.attack(0.0961, 0.18, 0.6, False)
            rig.run(1.0)
            assert rig.m.expect.facing(rig.t) == (0 if unsure else "left") and Expected(rig.m).unsure == (-1 if unsure else 0)
            h = rig.m.play(G.JumpShot(side))
            rig.run(3.0)
            assert not h.refused and len(rig.downs(side)) == (1 if unsure or side == "right" else 0)
            assert rig.m.expect.facing(3.0) == side and Expected(rig.m).unsure == 0


# ---- the brain -------------------------------------------------------------------------------------------------------------
class Told:
    """The Motor's word on our side."""
    swing_until = air_until = -np.inf
    walking, pending = 0, ()

    def __init__(self, facing=0, unsure=0):
        self.facing, self.unsure = facing, unsure


def brain(lib_seed=1):
    lib = Library(STYLE, seed=lib_seed)
    c, look, f = look_rig(hands=lib)
    return c, look, f


def test_not_sure_a_shot_to_either_side_is_judged_as_one_that_turns():
    c, look, f = brain()
    mobs = [a_mob(1, 1150.0), a_mob(2, 850.0)]
    sure = {(o.data["side"], o.data["shot"].name): o for side in (-1, 1) for o in c.options(see(look, 1.0, mobs, expect=Told(-side), x=1000.0)) if o.data["do"] == "shot" and o.data["side"] == side}
    s = see(look, 1.0, mobs, expect=Told(0, -1), x=1000.0)
    assert s.facing == 0 and s.unsure == -1
    got = {(o.data["side"], o.data["shot"].name): o for o in c.options(s) if o.data["do"] == "shot"}
    assert {k[0] for k in got} == {-1, 1} and got.keys() == sure.keys()
    for k, o in got.items():
        assert o.data["turn"] and (o.gain, o.secs) == (sure[k].gain, sure[k].secs)
        assert all(o.data[q] == sure[k].data[q] for q in ("x", "x_end", "off", "lead", "touch"))
    assert len({round(o.data["side_habit"], 6) for o in got.values()}) == 1             # (neither side is believed)


def test_the_turn_mark_holds_while_we_are_not_sure():
    """One turn, then a cast: the arrow pressed again to the side it was pressed to is no other turn, the other side's is."""
    c, look, f = brain()
    mobs = [a_mob(1, 1150.0), a_mob(2, 850.0)]
    c.turned = {1, 2}
    for leans in (-1, 1):
        got = {o.data["side"] for o in c.options(see(look, 1.0, mobs, expect=Told(0, leans), x=1000.0)) if o.data["do"] == "shot"}
        assert got == {leans}


def test_the_brain_asks_no_attack_key_too_early_for_its_own_turn():
    """The span of a turning shot in place begins where its own tap has turned us, a backward one's is made of the player's own that turn us in time."""
    n = 0
    for x in range(1070, 1300, 5):
        for on_ in (False, True):
            c, look, f = brain()
            c.turn_s = 0.038 if on_ else 0.0
            s = see(look, 1.0, [a_mob(1, 1000.0)], expect=Told(1), x=float(x))
            tap = c.tap(s, c._survivors(s, {}))
            for o in c.options(s):
                if o.data["do"] == "shot" and o.data["shot"].name == PLACE and on_:
                    assert o.data["turn"] and o.data["off"][0] >= tap.least - 1e-9
                    n += tap.least > 0.007
    assert n
    c, look, f = brain()
    pool = c.hands.pool("back_shot", 0.75)
    c.turn_s = 0.038
    at, q, _, count, _ = c._offsets(see(look, 1.0).f)
    row = at[True, 0, None]
    kept = {round(i["off"], 9) for i in pool.items if alone_of(i) >= 0.038}
    assert count[row] and {round(v, 9) for v in q[row, :count[row]]} <= kept and min(alone_of(i) for i in pool.items) < 0.038


def test_the_steps_end_is_foretold_by_a_moment_that_turns_us():
    cfg = Config()
    cfg.motor.turn_alone = True
    c, look, f = look_rig()
    c.st = {**c.st, "changes": {"step": [(-0.045, 0.02, 0.105), (-0.02, 0.09, 0.12), (-0.03, 0.15, 0.03), (0.05, 0.07, None), (0.0, 0.039, 0.1), (0.03, 0.12, None), (0.05, 0.08, None)]}}
    c.turn_s = 0.038
    c.set_profile(c.profile)
    assert c.sure == [(-0.02, 0.09, 0.12), (0.0, 0.039, 0.1), (0.03, 0.12, None)] and c._moment() == c.sure[1]
    c.hz = on(1)
    for _ in range(200):
        change, whole, hold = c._moment()
        assert min(whole, change + hold) - max(change, 0.0) >= 0.038


def test_a_moving_shot_refused_leaves_no_walk_in_the_brains_mind():
    c, look, f = brain()
    c.turn_s = 0.038
    from neuro.brain.utility.tiers import Play, Walk

    class No:
        refused, cancelled = True, False
    c.last, c.walk = Play("jump_shot", 1, True, None, 1, "combat"), 1
    c.last.handle = No()
    acts = []
    s = see(look, 1.0, expect=Told(1))
    c.options(s)
    c.go_on(s, acts)
    assert c.walk == 0 and [a.side for a in acts if isinstance(a, Walk)] == [0]


@pytest.mark.parametrize("walk", [1, 0])
def test_a_backward_shot_refused_ends_the_walk_it_was_made_from(walk):
    """Walking away from the mob, the gesture is to let that key go: refused, it lets go of nothing, and we walked on with a key the brain knew nothing of. Standing, there is nothing to end."""
    from neuro.brain.utility.tiers import Walk
    c, look, f = look_rig()
    rig = hands(0)
    door = Door(rig.m, STYLE, c.hz)
    if walk:
        door.do([Walk(1)], None)
    rig.run(1.0)
    c.walk = walk
    s = see(look, 1.0, [a_mob(1, 850.0)], expect=Told(1), x=1000.0)
    o = next(o for o in c.options(s) if o.name == "backward jump-shot left")
    o.data["off"] = (0.007, 0.09)                                       # (no backward shot of theirs turns that soon)
    acts, ends = [], []
    c.take(s, o, acts)
    door.do(acts, s)
    assert door.refused == 1 and [a.what for a in acts] == ["back_shot"] and rig.m.want == ({"right"} if walk else set())
    for k in range(1, 4):
        s, acts = see(look, 1.0 + k / 30, [a_mob(1, 850.0)], expect=Told(1), x=1000.0), []
        c.options(s)
        c.go_on(s, acts)
        door.do(acts, s)
        rig.run(1.0 + k / 30)
        ends += [a.side for a in acts]
    rig.run(2.0)
    assert c.walk == 0 and rig.m.want == set() and not rig.m.held()     # nothing is down that the brain does not know of
    assert ends == ([0] if walk else [])                                # told once


def test_the_switches_are_on_read_where_they_are_needed_and_named_in_the_hunts_log():
    from neuro.sim.run import Run
    from neuro.sim.settings import Character, Player, Settings
    c = Config()
    assert c.motor.turn_alone and c.motor.turn_unsure and step_of(c) == STEP and step_of(object()) == 0.0
    c.motor.turn_unsure = False
    assert step_of(c) == 0.0
    for tune, named in (({}, True), ({"motor.turn_alone": False, "motor.turn_unsure": False}, False)):
        b = Run(Settings(10003111, Character("Beeperz"), player=Player("brain", {"tune": tune}))).brain
        assert (b.combat.turn_s > 0) is named and all((n in b.loop) is named for n in ON)


def test_an_arrow_that_another_press_replaced_is_not_down_for_good():
    """A held arrow's press still to come that a gesture's own press takes the place of, or that comes back with a gesture taken back: left in the belief, it said "both down" from then on
    (the simulator, seed 2065: a moving shot refused for 3 s; the leak is older than the repair)."""
    from neuro.motor.motor import INF
    left = {True: 0, False: 0}
    for on_ in left:
        for seed in range(60):
            rig = hands(seed, on_)
            for k, side in enumerate(("right", "left") * 4):
                rig.m.hold({side}, at=rig.t + 0.5)                       # (the mover's: at a told moment)
                h = rig.m.play(G.JumpShot(side, True))
                if k % 3 == 2:
                    rig.m.cancel(h)
                rig.run(rig.t + 1.2)
                rig.m.hold(set())
                rig.run(rig.t + 0.8)
            stale = [e for e in rig.m.expect.faces if e[1] == INF]
            left[on_] += len(stale)
            assert not on_ or rig.m.expect.facing(rig.t) == side
    assert left[True] == 0 < left[False]


# ---- what a review found (2026-12-29; its scripts: work\movement-plan\clear\rv_face\) ----------------------------------------
@pytest.mark.parametrize("held", [None, "left", "right"])
def test_a_backward_shot_is_made_whatever_arrow_is_held(held):
    """Walking up to its mob the gesture lets that arrow go and presses it again in the air: it was taken for down all along, and refused every time."""
    for seed in range(80):
        rig = hands(seed)
        rig.m.hold({"right"})
        rig.run(0.5)
        rig.m.hold(set())
        rig.run(1.0)
        if held:
            rig.m.hold({held})
            rig.run(2.0)
        h = rig.m.play(G.BackShot("left"))
        rig.run(rig.t + 3.0)
        assert not h.refused and alone_ms(rig, "left", h.casts[0]) >= 38 - 1e-3 and not rig.m.held()


def the_plan(m):
    """All of the Motor's that a draft could touch: the presses with their key events still to come, the held set, the belief."""
    c = m.keys
    return ({k: [(e[0], e[1], e[2] is not None and c.pending(e[2]), e[3] is not None and c.pending(e[3])) for e in v] for k, v in m.plan.items()}, set(m.want), m.expect.state()[:5],
            [(e[0], e[1], e[-1]) for e in m.expect.faces], list(m.expect.swings), m.expect.side)


def test_a_refusal_leaves_everything_as_it_was():
    """Any gesture asked at any moment: refused, or drafted and dropped, it changes nothing that was planned."""
    import random
    seen = {"refused": 0, "its arrow a tap still down": 0, "dropped": 0}
    for seed in range(150):
        r, rig = random.Random(seed), hands(seed)
        m = rig.m
        for _ in range(25):
            s = r.choice(("left", "right"))
            what = r.random()
            if what < 0.25:
                m.hold({s} if r.random() < 0.7 else set())
            elif what < 0.45:
                m.play(G.Turn(s))
            else:
                lo = r.uniform(0.007, 0.1)
                intent = r.choice((G.JumpShot(s, True, off=(lo, lo + 0.01)), G.JumpShot(s, off=(0.007, 0.0226), lead=(-0.0149, -0.0149, 0.0225, 0.66)), G.BackShot(s, (0.007, 0.09)), G.JumpShot(s, True)))
                ends = r.random() < 0.3
                was, tapped = the_plan(m), any(rig.t < e[1] < np.inf for e in m.plan.get(s, ()))
                h = m.draft(intent, ("change", rig.t + 0.2, 0.05, 0.07, 0.1) if ends else ("free", None) if r.random() < 0.5 else None)
                if h.refused:
                    seen["refused"] += 1
                    seen["its arrow a tap still down"] += tapped and bool(intent.moving)
                elif r.random() < 0.5:
                    m.drop(h)
                    seen["dropped"] += 1
                else:
                    m.commit(h)
                    was = None
                assert was is None or the_plan(m) == was, (seed, intent)
            rig.run(rig.t + r.choice((0.01, 1 / 30, 0.1, 0.4)))
        m.hold(set())
        rig.run(max(rig.t, m.expect.free_at) + 4.0)                 # (one shot placed behind the other)
        assert not m.held()
    assert min(seen.values()) >= 20, seen


def test_a_refused_moving_shot_leaves_no_arrow_down_for_good():
    """A tap to the right, the left arrow held again behind it, and a moving shot to the right that finds the tap down: its key-up was taken away and never given back."""
    for seed in range(200):
        rig = hands(seed)
        rig.m.hold({"left"})
        rig.run(1.0)
        rig.m.play(G.Turn("right"))
        rig.run(1.0 + 1 / 30)
        rig.m.hold({"left"})
        while not rig.downs("right") or rig.t < 1.05:
            rig.run(rig.t + 0.005)
        rig.m.play(G.JumpShot("right", True))
        rig.run(rig.t + 0.1)
        rig.m.hold(set())
        rig.run(rig.t + 6.0)
        assert not rig.m.held()


@pytest.mark.parametrize("intent", [G.JumpShot("right", True), G.JumpShot("right"), G.GroundShot("right")])
def test_a_shot_waits_for_the_old_arrows_planned_key_up(intent):
    """The walk just turned round, both arrows down for a moment longer than the shot's own attack key would wait: it was refused, and we walked on off the floor's end (the simulator, seed 21, 984 s)."""
    late = 0
    for seed in range(300):
        rig = hands(seed)
        rig.m.hold({"left"})
        rig.run(1.0)
        rig.m.hold({"right"})
        h = rig.m.play(intent)
        rig.run(4.0)
        assert not h.refused and alone_ms(rig, "right", h.casts[0]) >= 38 - 1e-3
        late += rig.ups("left")[-1] > rig.downs("right")[0] + 0.1
    assert late > 5


def test_a_style_with_no_backward_shot_says_so():
    st = {**STYLE, "gestures": {k: v for k, v in STYLE["gestures"].items() if k != "back_shot"}}
    h = Rig(style=st, mcfg=MotorCfg(**ON)).m.play(G.BackShot("left"))
    assert h.refused and "holds no back_shot" in h.why


def test_an_arrow_that_is_up_again_when_the_shot_goes_out_is_pressed_anew():
    """At a rope's top a leftover tap of the shot's own arrow was still down where the gesture was first placed and up long before its throw: no press of its own, and twenty draws alike (the simulator, Line 1,
    seed 2002, 303.50 s)."""
    for seed in range(60):
        rig = hands(seed)
        m = rig.m
        m.hold({"right"})
        rig.run(1.0)
        m._press("left", 1.0, 1.04)
        m._release("right", 1.06)
        rig.run(1.03)
        h = m.play(G.JumpShot("left", off=(0.007, 0.0976)), ("answer", 0.95, OWN))
        rig.run(3.0)
        assert not h.refused and alone_ms(rig, "left", h.casts[0]) >= 38 - 1e-3


# ---- everything let go of (a pause, a lost camera) with a shot still to come -------------------------------------------------
def the_games_side(rig):
    """The side the game faces, by the keys that were written: an attack key-down begins a swing when none runs."""
    f = Faces(0, STEP)
    for t, k, e in rig.events:
        if k == "space" and e == "down" and (not f.swings or t >= f.swings[-1][1]):
            f.swing(t, t + rig.m.facts["us.swing_s"])
        f.key(t, k, e == "down")
    return {1: "right", -1: "left", 0: 0}[f.at(rig.t)]


@pytest.mark.parametrize("held", [False, True])
def test_a_swing_that_was_only_planned_puts_off_no_turn_once_all_is_let_go(held):
    """A swing runs and the next is on its way - a shot handed over early, or the attack key held on - when every key is let go: that next swing never comes, so an arrow tapped in its time
    turns us, and the next shot that way presses none. The swing that runs does come to its end: an arrow tapped in it turns nobody."""
    for seed in range(40):
        for inside in (False, True):
            rig = hands(seed)
            m, swing = rig.m, rig.m.facts["us.swing_s"]
            m.play(G.Turn("right"))
            rig.run(1.0)
            h = m.play(G.HeldShot("right", 3) if held else G.GroundShot("right"))
            end = h.casts[0] + swing
            rig.run(end - 0.15)
            ghost = h.casts[1] if held else m.play(G.GroundShot("right"), ("free", 0.02)).casts[0]
            m.release_all()
            assert end - 1e-6 <= ghost < end + 0.1
            if not inside:
                rig.run(end + 0.1)
            m.press_key("left", 0.08)
            rig.run(end + 2 * swing)
            tap = rig.downs("left")[0], rig.ups("left")[0]
            assert rig.downs("space")[-1] < end - 0.15
            assert tap[1] < end if inside else ghost < tap[0] and tap[1] < ghost + swing
            assert m.expect.facing(rig.t) == the_games_side(rig) == ("right" if inside else "left"), (seed, inside)
