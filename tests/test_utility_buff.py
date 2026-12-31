"""The Buff goal (neuro/brain/utility/buff.py; PLAN-utility.md B9, step 3a): which buffs are kept up, the drawn moment
on or before the end, the lull, the urgent end, the pair, the hunt's start, the cast's HUD step and a cast that never
took; the Motor's role a buff and its body busy through the buff's own action; the simulator with a live Haste and Booster.
No game, no GPU, no thread."""
import dataclasses
from types import SimpleNamespace

import pytest

from neuro import profile
from neuro.brain.utility import Utility, style as style_mod
from neuro.brain.utility.buff import Buff
from neuro.brain.utility.tiers import Cast, Goal, Option, Tiers
from neuro.config import Config
from neuro.motor import gestures as G
from neuro.runtime.hunt_utility import Door
from neuro.track import facts as F
from test_motor_gestures import ROLES, Rig
from test_utility import JJ2_REF, REF, US, a_mob, a_style, off, on
from test_utility import G as AGoal
from test_utility_combat import KIND, Floor, combat_style, rig as combat_rig

HASTE, BOOSTER = "Haste", "Claw Booster"
BUFF = {"lead_s": [0.0, 10.0], "gap_s": [0.02, 0.10, 0.20], "first": 1.0}


def with_levels(character, **levels):
    p = profile.load(character)
    return dataclasses.replace(p, skills=tuple(dataclasses.replace(s, level=levels.get(s.name.replace(" ", "_"), s.level))
                                               for s in p.skills))


def rig(character=REF, hz=None, **buff):
    """(the Buff goal, a `look(t, until, mobs=..., us=..., expect=...)` -> the Situation, the registry)."""
    prof = character if not isinstance(character, str) else profile.load(character)
    _, look, f = combat_rig(graph=Floor())
    cfg = Config()
    f = F.base(cfg)
    F.add_profile(f, prof)
    f.put(f"mob.{KIND}.body_box", [-30, -40, 30, 0], "px around the feet", "test")
    f.put(f"mob.{KIND}.exp", 10, "", "test")
    from neuro.brain.utility.situation import Look
    lk = Look(f, prof, graph=Floor())
    b = Buff(a_style(buff={**BUFF, **buff}), cfg, hz or off(), f, prof)

    def see(t, until, mobs=(), keys=(), expect=None, **us):
        st = {**US, "x": 1000.0, "y": 300.0, "place": "stand", "node": 7, "from_node": 7, "facing": 1, "seen": True,
              "hp": [500, 500], "mp": [400, 400], **us}
        return lk.of(t, st, list(mobs), list(keys), [], 10.0, 10.0, until, expect)
    return b, see, f


def names(goal, s):
    return [o.name for o in goal.options(s)]


# ---- which buffs, and their facts ----------------------------------------------------------------------------------
def test_a_buff_with_a_cooldown_is_never_offered():
    for who in (JJ2_REF, "recorded/Neuralz-2026-12-19"):                # Nimble Feet and Recovery: cooldowns
        b, see, _ = rig(who)
        assert any(s.use == "buff" for s in b.profile.skills) and b.kept == ()
        for t in (0.0, 50.0, 400.0):
            assert names(b, see(t, {})) == []


def test_a_buff_of_an_unknown_level_or_without_a_key_is_not_kept_up():
    b, _, _ = rig(with_levels(REF, Haste=None))
    assert [k.name for k in b.kept] == [BOOSTER]


@pytest.mark.parametrize("level, secs, mp", [(1, 100.0, 15), (20, 300.0, None)])
def test_the_length_the_cost_and_the_action_are_the_facts(level, secs, mp):
    b, _, f = rig(with_levels(REF, Haste=level))
    k = b.kept[0]
    assert k.name == HASTE and k.role == "buff:Haste" and k.key == f["key.role.buff:Haste"] if "key.role.buff:Haste" in f \
        else k.key == "1"
    assert k.secs == secs == f["skill.Haste.time_s"] and k.mp == f["skill.Haste.mp"] and (mp is None or k.mp == mp)
    assert k.action_s == f["skill.Haste.action_s"] == pytest.approx(0.525, abs=0.002)     # alert2 at the weapon's own tier


def test_the_action_is_the_weapons_own_tier_with_the_booster_running_too():
    f = F.base(Config())
    F.add_profile(f, profile.load(REF), active=(HASTE, BOOSTER))
    assert f["us.swing_s"] == 0.6 and f["skill.Claw Booster.action_s"] == pytest.approx(0.525, abs=0.002)
    assert f["skill.Claw Booster.hp"] == 30 and not f.get("skill.Haste.hp")


# ---- the moment ----------------------------------------------------------------------------------------------------
def test_the_moment_is_a_drawn_lead_before_the_end_at_every_length():
    for secs in (100.0, 300.0):                                         # Haste 1 and Haste 20: the end alone decides
        leads = []
        for seed in range(60):
            b, see, _ = rig(hz=on(seed))
            end = {HASTE: secs, BOOSTER: secs + 0.5}
            t = secs - 12.0
            while not b.options(see(t, end)):
                t += 0.05
                assert t < secs + 0.06
            leads.append(secs - t)
        assert min(leads) >= -0.06 and max(leads) <= 10.01
        assert max(leads) - min(leads) > 7 and len({round(x, 1) for x in leads}) > 25          # no fixed moment


def test_nothing_is_offered_while_the_buffs_are_fresh_or_the_tracker_says_nothing_of_them():
    b, see, _ = rig()
    assert names(b, see(10.0, {HASTE: 100.0, BOOSTER: 100.5})) == []
    b, see, _ = rig()
    assert names(b, see(10.0, None)) == []                              # no tracker of buffs: not "none runs"


def test_both_are_due_at_the_hunts_start_and_wait_for_the_first_lull():
    b, see, _ = rig()
    near = [a_mob(1, 1150.0, 300.0, kind=KIND)]
    s = see(0.0, {}, near)
    assert b.options(s) == [] and b.urge(s) == (0.0, False)             # due, not urgent: a mob in the box
    s = see(30.0, {}, near)
    assert b.options(s) == []                                           # the start's casts have no end to be late at
    s = see(30.1, {})
    assert names(b, s) == [HASTE, BOOSTER] and b.urge(s)[1] is False


# ---- the lull and the end ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("x, y, lull", [(1150.0, 300.0, False), (850.0, 300.0, False),      # in the box, either side
                                        (1030.0, 300.0, False),     # beside us, under the band: too close
                                        (1700.0, 300.0, True),      # beyond the reach
                                        (1150.0, 700.0, True)])     # another floor, out of the band
def test_never_with_a_mob_in_the_box_unless_urgent(x, y, lull):
    b, see, _ = rig()
    end = {HASTE: 100.0, BOOSTER: 100.5}
    mob = [a_mob(1, x, y, kind=KIND, node=7 if y == 300.0 else 8)]
    s = see(99.9, end, mob)
    assert bool(b.options(s)) is lull and b.urge(s)[1] is False
    s = see(100.0, {BOOSTER: 100.5}, mob)                               # Haste ran out: urgent, whoever stands there
    assert names(b, s) == [HASTE, BOOSTER] and b.urge(s)[1] is True


# ---- never beside a mob that can touch us during the cast (PLAN-movement MV-4d b) ----
@pytest.mark.parametrize("x, vx, waits", [
    (1030.0, 0.0, True), (1055.0, 0.0, True), (1070.0, 0.0, False),     # its body 0, 25, 40 px from us (the harm's edge: 30)
    (1150.0, -100.0, True), (1150.0, 100.0, False),                     # it walks in, 120 px in the 1.2 s of the two casts; it walks off
    (1400.0, -100.0, False)])                                           # too far to be here by then
def test_a_late_buff_waits_while_a_mob_can_touch_us_during_its_cast(x, vx, waits):
    b, see, _ = rig()
    b.cfg.buff_clear = True
    b.options(see(99.0, {HASTE: 100.0, BOOSTER: 100.5}))
    b.until = {HASTE: 100.0, BOOSTER: 100.5}
    mob = [a_mob(1, x, 300.0, kind=KIND, vx=vx)]
    s = see(101.0, {}, mob)
    assert names(b, s) == ([] if waits else [HASTE, BOOSTER])
    assert b.urge(s) == (0.0, False) if waits else b.urge(s)[1] is True
    assert names(b, see(101.1, {})) == [HASTE, BOOSTER]                 # it is gone: at once
    b.cfg.buff_clear = False
    assert names(b, see(101.2, {}, mob)) == [HASTE, BOOSTER]            # (off: whoever stands there, as before)


def test_a_late_buff_waits_no_longer_than_the_longest_lead():
    b, see, _ = rig()
    b.cfg.buff_clear = True
    mob, longest = [a_mob(1, 1030.0, 300.0, kind=KIND)], BUFF["lead_s"][1]
    b.options(see(99.0, {HASTE: 100.0, BOOSTER: 100.5}))
    assert names(b, see(100.0 + longest - 0.1, {}, mob)) == []
    s = see(100.0 + longest + 0.1, {}, mob)
    assert names(b, s) == [HASTE, BOOSTER] and b.urge(s)[1] is True


def test_the_shots_go_on_while_a_late_buff_waits_in_the_air_too():
    b, see, _ = rig()
    b.cfg.buff_clear = True
    b.options(see(99.0, {HASTE: 100.0, BOOSTER: 100.5}))
    s = see(101.0, {}, [a_mob(1, 1030.0, 300.0, kind=KIND)], place="air", y=280.0)
    assert b.options(s) == [] and b.late and b.urge(s) == (0.0, False)


def test_the_urgent_urge_beats_every_shot_and_the_lulls_beats_a_walk():
    b, see, f = rig()
    f.put(f"mob.{KIND}.exp", 5000, "", "test")                          # one cast worth 500 s of rho
    b.until[HASTE] = 100.0
    s = see(100.0, {BOOSTER: 100.5}, [a_mob(1, 1150.0, 300.0, kind=KIND)])
    o = b.options(s)[0]
    assert o.gain - s.rho * o.secs + b.urge(s)[0] > 5000
    b, see, f = rig()
    f.put(f"mob.{KIND}.exp", 5000, "", "test")
    s = see(97.0, {HASTE: 100.0, BOOSTER: 100.5}, [a_mob(1, 1700.0, 300.0, kind=KIND)])
    o = b.options(s)[0]
    assert o.gain - s.rho * o.secs + b.urge(s)[0] > 5000 + 0.3 * s.rho  # over the approach by the largest margin


def test_not_in_the_air_nor_on_a_rope_nor_unseen_nor_without_the_mp_or_the_hp():
    for us in ({"place": "air"}, {"place": "rope"}, {"seen": False}):
        b, see, _ = rig()
        assert names(b, see(0.0, {}, **us)) == []
    b, see, _ = rig()
    assert names(b, see(0.0, {}, mp=[20, 400])) == [HASTE]              # the Booster costs 30
    b, see, _ = rig()
    assert names(b, see(0.0, {}, hp=[130, 500])) == [HASTE]             # ... and 30 HP: at 0.26 the potion goes first
    b, see, _ = rig()
    assert names(b, see(0.0, {}, hp=[160, 500])) == [HASTE, BOOSTER]    # 0.32 -> 0.26: the potion mends that after it


def test_the_booster_and_the_potion_never_wait_for_each_other():
    """The arena, 2026-12-22 (the reference, seed 2, 1095.15 s): 176 of 532 HP, over the potion's line; the Booster was
    refused because its 30 HP would have crossed the critical line, and ran out for 42 s."""
    b, see, _ = rig()
    b.until[BOOSTER] = 100.0
    for hp in range(500, 30, -10):
        s = see(100.0, {HASTE: 190.0}, hp=[hp, 500])
        assert names(b, s) == [BOOSTER] or hp / 500 < Config().utility.hp_critical


# ---- tier 1: the body ----------------------------------------------------------------------------------------------
class Busy(AGoal):
    """A foreground goal in a run: it always has a decision due and never yields while `y` is False."""
    def __init__(self):
        super().__init__("busy", V=50.0, yields=False)
        self.taken = 0

    def take(self, s, option, acts):
        self.taken += 1


def test_a_goal_that_lost_the_body_starts_nothing_more_before_its_yield():
    """Combat hands its next shot over 0.2 s BEFORE the body is free: a run never came to a yield point, so an urgent
    buff would have waited for the run's end. A change that is due holds the active goal's next action back."""
    a, b = Busy(), AGoal("buff", V=0.0)
    b.V = None
    t = Tiers([a, b], a_style(), off())
    from test_utility import sit
    t.step(sit(0.0))
    t.step(sit(1.0))
    assert t.active == "busy" and a.taken == 2
    b.V, b.u, b.urgent = 0.0, 100.0, True
    t.step(sit(1.1))
    assert t.active == "busy" and a.taken == 2                          # its cast in hand ends; no new one
    a.y = True
    t.step(sit(1.2))
    assert t.active == "buff" and a.taken == 2


def test_a_late_buff_holds_the_next_shot_back_from_the_air_and_is_cast_on_the_ground():
    """The arena, 2026-12-22 (the reference, seed 3, 1092.65 s): a run of jump-shots hands each next shot over in the air;
    the buff, not offered there, came 3.2 s after its end."""
    b, see, _ = rig()
    mob = [a_mob(1, 1150.0, 300.0, kind=KIND)]
    b.until[HASTE] = 100.0
    a = Busy()
    a.V = 5.0                                                           # (a shot is worth no more than its mob's EXP)
    t = Tiers([a, b], a_style(), off())
    t.step(see(99.0, {HASTE: 100.0, BOOSTER: 100.5}, mob, place="air"))
    assert a.taken == 1
    t.step(see(100.1, {BOOSTER: 100.5}, mob, place="air"))
    assert t.active == "busy" and a.taken == 1 and b.on is None         # held back; nothing pressed in the air
    a.y = True
    t.step(see(100.2, {BOOSTER: 100.5}, mob, place="air"))
    assert t.active == "buff" and b.on is None                          # (the body is ours; still in the air)
    t.step(see(100.3, {BOOSTER: 100.5}, mob))
    assert b.on is not None and b.on["buff"].name == HASTE


# ---- the cast: the pair, the step, a cast that never took -----------------------------------------------------------
def take(b, s):
    acts = []
    opts = b.options(s)
    b.take(s, opts[0], acts)
    return acts[0]


def test_a_pair_is_cast_together_the_second_after_the_firsts_step():
    b, see, _ = rig()
    end = {HASTE: 100.0, BOOSTER: 100.5}
    s = see(95.0, end)
    assert names(b, s) == [HASTE, BOOSTER]                              # the lead's median, 5 s; the Booster with it
    p = take(b, s)
    assert isinstance(p, Cast) and p.role == "buff:Haste" and p.gap is None      # the body free: a reaction
    s = see(95.2, end, keys=[{"t": 95.19, "key": "1", "down": True}])
    assert b.options(s) == [] and not b.at_yield(s) and not p.over
    end = {HASTE: 195.19, BOOSTER: 100.5}                               # its HUD step
    s = see(95.4, end, expect=SimpleNamespace(swing_until=95.71, air_until=0.0, facing=1))
    assert names(b, s) == [BOOSTER] and p.over and b.at_yield(s)
    q = take(b, s)
    assert q.role == "buff:Claw Booster" and q.gap == 0.10              # the user's gap after the body is free
    s = see(96.0, {HASTE: 195.19, BOOSTER: 195.8}, keys=[{"t": 95.8, "key": "2", "down": True}])
    assert b.options(s) == [] and b.at_yield(s) and b.urge(s) == (0.0, False)
    assert [e.split(" cast:")[0] for e in b.events] == [HASTE, BOOSTER]
    assert "4.8 s before its end" in b.events[0] and "1 tap" in b.events[0]


def test_an_urgent_pair_is_finished_although_the_second_still_runs():
    b, see, _ = rig()
    mob = [a_mob(1, 1150.0, 300.0, kind=KIND)]
    s = see(100.0, {BOOSTER: 100.8}, mob)
    b.until[HASTE] = 100.0
    take(b, s)
    s = see(100.3, {HASTE: 200.1, BOOSTER: 100.8}, mob, keys=[{"t": 100.1, "key": "1", "down": True}])
    assert names(b, s) == [BOOSTER] and b.urge(s)[1] is True


def test_two_buffs_of_other_lengths_are_not_forced_together():
    b, see, _ = rig()
    assert names(b, see(95.0, {HASTE: 100.0, BOOSTER: 200.0})) == [HASTE]


def test_a_cast_that_never_took_is_asked_again_and_then_put_off():
    b, see, _ = rig()
    t, asked = 0.0, []
    while t < 30.0:
        s = see(t, {}, mp=[20, 400], keys=[{"t": t, "key": "1", "down": True}] if asked and asked[-1] == t - 0.05 else ())
        if b.options(s):
            take(b, s)
            asked.append(t)
        t = round(t + 0.05, 2)
    gaps = [round(y - x, 2) for x, y in zip(asked, asked[1:])]
    assert 0.6 < gaps[0] < 1.2 and 0.6 < gaps[1] < 1.2                  # the step awaited, then the style's gap
    assert all(g > 10 for g in gaps[2:]) and len(asked) <= 6            # three running: put off, the hunt goes on
    assert any("no HUD step" in e for e in b.events)


def on_the_card(character=REF, L=0.2):
    """The rig through the capture card: the state is a frame's, the decision is made L later (`Situation.now`)."""
    b, see, f = rig(character)

    def late(*a, **kw):
        s = see(*a, **kw)
        s.late = L
        return s
    return b, late, f


def test_on_the_card_a_key_not_seen_yet_is_no_key_that_never_went_down():
    """The key goes down after `now`; the frames that hold it come L later. Its taps are over (the handle: the clock's
    own time) before the state has reached its key-down."""
    b, see, _ = on_the_card(L=0.2)
    p = take(b, see(0.0, {}))
    p.handle = SimpleNamespace(refused=False, cancelled=False, done=True)
    b.options(see(0.30, {}))                                            # the key at 0.35: 0.2 + a reaction
    assert b.on is not None and not b.events
    b.options(see(0.40, {}, keys=[{"t": 0.35, "key": "1", "down": True}]))
    assert b.on is not None and b.on["taps"] == 1


def test_on_the_card_the_moment_the_end_and_the_pairs_gap_are_nows():
    b, see, _ = on_the_card(L=0.2)
    end = {HASTE: 100.0, BOOSTER: 100.5}
    assert names(b, see(94.75, end)) == []                              # the lead's median 5 s: now 94.95
    assert names(b, see(94.85, end)) == [HASTE, BOOSTER]                # now 95.05
    b, see, _ = on_the_card(L=0.2)
    near = [a_mob(1, 1150.0, 300.0, kind=KIND)]
    s = see(99.85, end, near)
    assert names(b, s) == [HASTE, BOOSTER] and b.urge(s)[1] is True     # its end is over by the time a key goes
    b, see, _ = on_the_card(L=0.2)
    p = take(b, see(95.0, end, expect=SimpleNamespace(swing_until=95.1, air_until=0.0, facing=1)))
    assert p.gap is None                                                # free at 95.1, now 95.2: a reaction, no anchor


def test_the_users_own_cast_moves_the_end():
    b, see, _ = rig()
    b.options(see(10.0, {HASTE: 100.0, BOOSTER: 100.5}))
    b.options(see(80.0, {HASTE: 179.0, BOOSTER: 179.5}))
    assert names(b, see(97.0, {HASTE: 179.0, BOOSTER: 179.5})) == []


# ---- a buff's MP step is no cast's ---------------------------------------------------------------------------------
def test_a_buffs_mp_step_is_not_the_attack_skills():
    _, see, _ = rig()
    see(1.0, {}, mp=[400, 400])
    see(1.03, {}, mp=[400, 400], keys=[{"t": 1.02, "key": "1", "down": True}])
    assert see(1.2, {}, mp=[385, 400]).mp_buff == 15                    # Haste's 15 would pass for Lucky Seven's 16
    assert see(1.23, {}, mp=[370, 400]).mp_buff == 0                    # once a key
    assert see(1.3, {}, mp=[354, 400]).mp_buff == 0


def test_combat_does_not_judge_a_buffs_step():
    c, look, f = combat_rig(REF)
    st = {**US, "x": 1000.0, "y": 300.0, "place": "stand", "node": 7, "from_node": 7, "facing": 1, "seen": True}
    c.waiting = [[1.0, 1.6, False, None]]
    see = lambda t, mp, keys=(): c.options(look.of(t, {**st, "mp": [mp, 400]}, [], list(keys), [], 10.0, 10.0))    # noqa: E731
    see(1.0, 400)
    see(1.1, 400, [{"t": 1.08, "key": "2", "down": True}])
    see(1.2, 370)
    assert c.bad_cost == 0 and len(c.waiting) == 1 and not c.lines


# ---- the Motor and the Door ----------------------------------------------------------------------------------------
TWO = {**ROLES, "buff:Claw Booster": "2"}
FACTS = {"us.swing_s": 0.60, "us.air_s": 0.569, "us.takeoff_lag_s": 0.0, "us.cast_lag_s": 0.15,
         "skill.Haste.action_s": 0.525, "skill.Claw Booster.action_s": 0.525}


def test_each_buff_has_its_own_role():
    with pytest.raises(TypeError):
        G.BuffCast()
    r = Rig(facts=FACTS, roles=TWO)
    r.m.play(G.BuffCast("buff:Claw Booster", 1))
    r.run(1.0)
    assert len(r.downs("2")) == 1 and not r.downs("1")


def test_the_body_is_busy_through_the_buffs_own_action():
    r = Rig(facts=FACTS, roles=TWO)
    r.m.play(G.BuffCast("buff:Haste", 1))
    d = r.m.expect.swing_until - 0.525
    r.m.play(G.BuffCast("buff:Claw Booster", 1), ("free", 0.10))
    r.m.play(G.GroundShot("right"), ("free", 0.10))
    r.run(3.0)
    one, two = r.downs("1")[0], r.downs("2")[0]
    assert one == pytest.approx(d) and two == pytest.approx(one + 0.625, abs=1e-6)
    assert r.downs("space")[0] >= two + 0.525


def test_a_buff_never_goes_down_inside_a_swing():
    r = Rig(facts=FACTS, roles=TWO)
    r.m.play(G.GroundShot())
    r.m.play(G.BuffCast("buff:Haste", 1))
    r.run(3.0)
    assert r.downs("1")[0] >= r.downs("space")[0] + 0.60


def test_the_taps_stop_at_the_buffs_step():
    r = Rig(facts=FACTS, roles=TWO)
    door = Door(r.m, a_style(), off())
    s = SimpleNamespace(seen=False, mp=None, t=0.0)
    p = Cast("buff:Haste", goal="buff")
    door.do([p], s)
    assert len(p.handle.presses) >= 2
    r.run(0.10)
    n = len(r.downs("1"))
    p.over = True
    door.see(s)
    r.run(3.0)
    assert n == 1 and len(r.downs("1")) == n and len(r.ups("1")) == n and not r.m.held()


# ---- the tap the game took (config `buff_taken`) ----------------------------------------------------------------------
def cast_seen(looks, step, on=True):
    """Haste is asked for at 10.0; `looks`: [(t, the place told, a tap's key-down handed out with it or None)]; `step`: (when told, the key-down the tracker dates the cast by). -> the Cast."""
    b, see, _ = rig()
    b.cfg.buff_taken = on
    end = {HASTE: 11.0, BOOSTER: 200.0}
    p = take(b, see(10.0, end))
    for t, place, tap in looks:
        b.options(see(t, end, place=place, keys=[] if tap is None else [{"t": tap, "key": "1", "down": True}]))
    b.options(see(step[0], {**end, HASTE: step[1] + b.kept[0].secs}))
    assert p.over
    return p


THROWN = [(10.10, "stand", None), (10.13, "air", 10.12), (10.27, "air", 10.26), (10.43, "stand", None), (10.47, "stand", 10.45)]


def test_a_cast_is_dated_by_the_tap_made_standing_whatever_tap_the_tracker_names():
    """The Swamp, seed 451 at 799 s, and a live hunt at 768 s: a mob threw us into the air at the first tap. The tracker names the first tap that fits the MP step."""
    assert cast_seen(THROWN, (10.60, 10.12)).taken == pytest.approx(10.45)
    assert cast_seen(THROWN, (10.60, 10.45)).taken == pytest.approx(10.45)


def test_with_no_doubt_it_is_the_tap_the_tracker_names():
    still = [(10.10, "stand", None), (10.13, "stand", 10.12), (10.30, "stand", 10.28)]
    assert cast_seen(still, (10.40, 10.12)).taken == pytest.approx(10.12)
    assert cast_seen(still, (10.40, 10.28)).taken == pytest.approx(10.28)


def test_a_tap_at_a_landing_is_not_counted_on_when_a_later_one_was_made():
    looks = [(10.10, "air", None), (10.13, "stand", 10.12), (10.30, "stand", 10.28)]
    assert cast_seen(looks, (10.40, 10.12)).taken == pytest.approx(10.28)
    assert cast_seen(looks[:2], (10.40, 10.12)).taken == pytest.approx(10.12)       # (the only one: it was that one)


def test_the_switch_off_dates_nothing():
    assert cast_seen(THROWN, (10.60, 10.12), on=False).taken is None


def told(r, door, p, taken):
    p.over, p.taken = True, taken
    door.see(SimpleNamespace(seen=False, mp=None, t=0.0))


def test_the_motors_action_ends_by_the_tap_taken_and_never_earlier():
    for late in (0.0, 0.326, -0.2):
        r = Rig(facts=FACTS, roles=TWO)
        door = Door(r.m, a_style(), off())
        p = Cast("buff:Haste", goal="buff")
        door.do([p], SimpleNamespace(seen=False, mp=None, t=0.0))
        first = p.handle.presses[0][0]
        r.run(first + 0.45)
        told(r, door, p, first + late)
        assert r.m.expect.swing_until == pytest.approx(first + max(late, 0.0) + 0.525)
        if late > 0:                                                    # what is asked for next waits for it
            h = r.m.play(G.JumpShot("right"), ("free", None))
            assert h.takeoff >= first + late + 0.525 - 1e-6


def test_a_shot_handed_over_for_the_end_believed_before_is_taken_back_while_none_of_its_keys_is_out():
    from neuro.brain.utility.tiers import Play
    for begun in (False, True):
        r = Rig(facts=FACTS, roles=TWO)
        door = Door(r.m, a_style(), off())
        s = SimpleNamespace(seen=False, mp=None, t=0.0)
        r.m.hold({"right"})                                             # (we face its side: no turn before it)
        r.run(0.3)
        r.m.hold(set())
        r.run(1.0)
        p, shot = Cast("buff:Haste", goal="buff"), Play("jump_shot", 1, anchor="free", goal="combat")
        door.do([p], s)
        first = p.handle.presses[0][0]
        r.run(first + 0.40)
        door.do([shot], s)
        r.run(shot.handle.first + 0.001 if begun else first + 0.45)
        told(r, door, p, first + 0.326)
        r.run(4.0)
        assert shot.handle.cancelled is not begun and len(r.downs("shift")) == int(begun)
        if not begun:
            assert r.m.expect.swing_until == pytest.approx(first + 0.326 + 0.525) and r.m.expect.air_until < first


def test_the_dashboard_names_the_cast():
    from neuro.dash.view import act_text
    assert act_text(Cast("buff:Haste", 0.1, "buff").as_dict()) == "buff Haste"


# ---- the style and the wiring --------------------------------------------------------------------------------------
def test_the_style_names_what_the_buff_part_lacks():
    assert a_style().buff is None
    for bad in ({"gap_s": [0.1], "first": 1.0}, {"lead_s": [0, 10], "gap_s": [], "first": 1.0},
                {"lead_s": [10, 0], "gap_s": [0.1], "first": 1.0}):
        with pytest.raises(style_mod.StyleError):
            a_style(buff=bad)
    assert style_mod.load("user").buff["lead_s"] == (0.0, 10.0)


def test_the_utility_has_the_goal_when_the_style_has_the_part():
    prof = profile.load(REF)
    for part, has in ((None, False), (BUFF, True)):
        f = F.base(Config())
        F.add_profile(f, prof)
        st = combat_style() if part is None else a_style(buff=part)
        u = Utility(Config(), f, prof, st, off(), 10004040)
        assert (u.buff is not None) is has and ("buff" in u.tiers.by_name) is has
    assert "Haste" in u.describe()


# ---- the simulator -------------------------------------------------------------------------------------------------
def test_in_the_simulator_it_keeps_both_buffs_up():
    import sim_bot as bot
    a = bot.one_floor(REF, live_buffs=True, seed=1).run(330.0)
    r = a.report()["buffs"]
    assert set(r["up"]) == {HASTE, BOOSTER}
    assert all(v["share"] >= 0.95 for v in r["up"].values()), r
    assert r["with_a_mob_in_the_box"] == 0 and r["late_max"] < 1.5
    # every cast it asked for came. (Not each was known for its own: the goal gives a key 0.5 s to go down, and one behind a landing takes as long - "its key never went down", "a cast nobody
    # asked for", here at 293 s; the picture's lateness tips it over: PLAN-simulator step 11, for PLAN-utility)
    assert r["asked"] == sum(v["casts"] for v in r["up"].values()) and r["unconfirmed"] <= 1
    # (the run's last look can fall inside a chord: within a second of it every key but the walk's has come up)
    assert a.reg["us.walk_speed"] > 0 and any(not a.run(330.0 + k / 30).motor.held() - {"left", "right"} for k in range(30))
