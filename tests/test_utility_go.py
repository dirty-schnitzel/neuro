"""`go` and `linger` in the Combat goal (PLAN-movement V5-V7, step MV-1): when a place is gone to, when it is left for a
shot, the marks as a fence, staying; and the Door's part. The place itself: tests/test_utility_where.py; the way:
tests/test_utility_mover.py; the whole in a closed loop: tests/test_sim_brain.py."""
from types import SimpleNamespace

import numpy as np
import pytest

from neuro import profile
from neuro.brain.utility.combat import Combat, Step
from neuro.brain.utility.situation import Look, band_depth
from neuro.brain.utility.tiers import Go, Goal, Halt, Option, Play, Tiers, Walk
from neuro.brain.utility.where import Where
from neuro.config import Config
from neuro.runtime.hunt_utility import Door
from neuro.track import facts as F
from test_turn_sure import hands
from test_utility import US, a_mob, off, on
from test_utility_combat import COMBAT, KIND, Floor
from test_utility_where import APART, STEPS, spawn, world

import dataclasses
from neuro.brain.utility import style as styles

ALL = ((-1e4, -1e4, 1e4, 1e4), ())
STYLE = dataclasses.replace(styles.load("user"), choice={"combat": {"tau_s": 4.0, "kappa": 0.9667}})


class KEYS:
    """The Door's Hands, with nobody at the keys: a gesture handed over is on its way and never begun."""
    t = 0.0
    hold = cancel = drop = staticmethod(lambda *a, **k: None)
    planned = staticmethod(lambda: [])
    keys_of = staticmethod(lambda h: [])
    begun = staticmethod(lambda h: False)
    draft = staticmethod(lambda intent, key: SimpleNamespace(refused=False, t=key))
    when = staticmethod(lambda h: h.t)
    commit = staticmethod(lambda h, air: None)

    @classmethod
    def now(cls):
        return cls.t + 0.02


class Rig:
    """The Combat goal under the tiers on a small map, a look at a time; the keys go nowhere."""

    def __init__(self, floors=APART, area=None, spawns=(), who="Neuralz", ropes=()):
        self.cfg, self.floors = Config(), floors
        self.g = world(floors, spawns, ropes)
        self.reg = F.base(self.cfg)
        prof = profile.load(who)
        F.add_profile(self.reg, prof)
        self.reg.put(f"mob.{KIND}.body_box", [-20, -30, 20, 0], "", "test")
        self.reg.put(f"mob.{KIND}.exp", 10, "", "test")
        self.hz = off()
        self.c = Combat(STYLE, self.cfg, self.hz, self.reg, prof, 1.0)
        self.w = self.c.where = Where(STYLE, self.cfg, self.hz, self.reg, self.g, area, 1.0)
        self.look = Look(self.reg, prof, area, self.g)
        self.look.off_of, self.look.hand_of = self.c.ahead, self.c.gaps
        self.t, self.tiers, self.lines = 0.0, Tiers([self.c], STYLE, self.hz), []

    def tick(self, node, x, mobs=(), place="stand", view=ALL, dt=1 / 30, y=None, vx=0.0, events=(), keys=(), seen=True):
        self.t += dt
        y = self.floors[node][2] if y is None else y
        us = dict(US, x=float(x), y=float(y), place=place, node=node if place == "stand" else (node if node < 0 else 0),
                  from_node=node, vx=vx, vy=0.0, seen=seen)
        self.s = self.look.of(self.t, us, [a_mob(i, x=mx, node=nd, kind=KIND, y=float(self.floors[nd][2])) for i, nd, mx in mobs],
                              list(keys), list(events), 3.0, 3.0, None, None, view)
        self.w.model.look(self.s, list(keys))
        self.acts = self.tiers.step(self.s)
        self.lines += self.c.lines
        self.c.lines = []
        self.play()
        return self.acts

    def play(self):
        for a in self.gone():                                   # (the Door's part, the keys to nobody)
            KEYS.t = self.t
            a.way.step(a.s, KEYS)

    @property
    def names(self):
        return [o.name for o in self.c.opts]

    @property
    def does(self):
        return {o.data["do"] for o in self.c.opts}

    def gone(self):
        return [a for a in self.acts if isinstance(a, Go)]


def test_with_no_picture_told_nothing_of_where_is_on_offer():
    r = Rig()
    r.tick(1, 600, [(1, 2, 900)], view=None)
    assert "wait" in r.names and not r.does & {"go", "linger"}


def test_no_go_while_a_shot_is_on_offer():
    r = Rig()
    r.tick(1, 600, [(1, 1, 750), (2, 4, 900), (3, 4, 910), (4, 4, 920)])
    assert "shot" in r.does and "go" not in r.does and not r.gone()


def test_with_none_the_place_chosen_is_the_only_option_and_the_mover_is_stepped_every_look():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    assert r.does == {"go"}
    way = r.c.way
    assert way is not None and way.node in (2, 3, 4)
    for _ in range(5):
        r.tick(1, 60, [(1, 3, 1000)])
        assert [a.way for a in r.gone()] == [way]
    assert r.gone()[0].s is r.s
    assert r.tiers.log["goals"]["combat"]["terms"]["where"]["goal"] == r.w.P.name(r.w.goal)


def test_the_choice_of_a_place_has_weights_of_its_own():
    """The refit of the shots' tau and price moved where the bot goes as well - fitted and passed with other numbers -, and Line 1's kills with it (the simulator)."""
    assert styles.load("user").choice["where"] == {"tau_s": 4.0, "kappa": 0.9667}
    us = []
    for tau, own in ((4.0, None), (1.0, None), (1.0, {"tau_s": 4.0, "kappa": 0.9667})):
        r = Rig()
        r.w.style = dataclasses.replace(STYLE, choice={"combat": {"tau_s": tau, "kappa": 0.9667}, **({"where": own} if own else {})})
        r.tick(1, 60, [(1, 3, 1000), (2, 5, 900)])
        us.append([q["u"] for q in r.w.rows])
    assert us[0] == us[2] != us[1]


def test_the_choices_rows_are_in_the_log_when_it_is_made():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    w = r.tiers.log["goals"]["combat"]["terms"]["where"]
    assert w["rows"] and w["rows"][0]["tier"] == "seen" and {"found", "rate", "clock"} <= set(w)
    r.tick(1, 60, [(1, 3, 1000)])
    assert "rows" not in r.tiers.log["goals"]["combat"]["terms"]["where"]      # nothing was chosen again


def test_a_seen_mob_beyond_the_reach_on_our_floor_is_combats_approach():
    r = Rig()
    r.tick(1, 60, [(1, 1, 1000)])
    assert r.names == ["approach right"]


def test_a_go_is_left_for_a_shot_and_its_walk_key_is_handed_over():
    r = Rig()
    r.tick(1, 300, [(1, 1, 1100), (2, 3, 1100)])
    r = Rig()
    r.tick(1, 100, [(1, 3, 1000)])
    way = r.c.way
    way.keys = frozenset({"right"})                             # as its first look pressed it
    r.tick(1, 130, [(1, 3, 1000), (2, 1, 290)], vx=150.0)
    assert r.c.way is None and "go" not in r.does
    assert [a for a in r.acts if isinstance(a, Walk)][0].side == 1 and any(isinstance(a, Play) for a in r.acts)
    assert [a.way for a in r.acts if isinstance(a, Halt)] == [way]
    assert not r.gone()


def test_nothing_of_a_go_changes_in_the_air_or_with_its_jump_on_the_way():
    r = Rig()
    r.tick(1, 300, [(1, 4, 900)])
    way, goal = r.c.way, r.w.goal
    way.fly = SimpleNamespace(handle=object(), link=SimpleNamespace(kind="jump", src=1, dst=2))
    way.step = lambda s, h: "run"
    r.tick(1, 305, [(1, 4, 900), (2, 1, 450)])                  # a shot is there, the jump key is on its way
    assert r.c.way is way and r.gone()
    for k in range(20):
        r.tick(1, 305, [(2, 1, 450), (3, 5, 300)], place="air", y=560.0)
        assert r.c.way is way and r.w.goal == goal and r.gone() and "shot" not in r.does
    way.fly = None
    acts = r.tick(1, 340, [(2, 1, 480)])                        # landed: left on that look, before its next jump
    assert r.c.way is None and any(isinstance(a, Play) for a in acts)


def test_no_place_is_chosen_or_gone_to_while_a_jump_shot_lands():
    """A choice made before the shot is not acted on in its air: where to go is asked on the ground."""
    r = Rig()
    r.tick(1, 100, [(1, 3, 1000)])
    assert r.c.way is not None
    r.tick(1, 130, [(1, 3, 1000), (2, 1, 290)])
    n = r.c.stats["where: asked"]
    for _ in range(12):
        r.tick(1, 200, [(1, 3, 1000)], place="air", y=560.0)
        assert r.c.way is None and not r.gone() and r.c.stats["where: asked"] == n
    for _ in range(30):
        r.tick(1, 200, [(1, 3, 1000)])
    assert r.c.way is not None


def test_a_tick_that_does_not_see_us_keeps_the_way():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    way = r.c.way
    r.tick(1, 60, [(1, 3, 1000)], seen=False)
    assert r.c.way is way and r.gone()                          # (for how long our place is good without it the mover knows)
    r.tick(1, 60, [(1, 3, 1000)])
    assert r.c.way is way and r.gone()


def test_standing_where_our_tag_is_hidden_we_walk_back_out_the_way_we_came():
    """A shot's hop ended behind the scenery, no way under way: nothing was pressed for the 500 s left of the hunt (the simulator, Henesys Hunting Ground II)."""
    def walks(r, secs, **kw):
        out = []
        for _ in range(round(secs * 30)):
            r.tick(1, 500, seen=False, **kw)
            out += [(r.t, a.side) for a in r.acts if isinstance(a, Walk)]
        return out
    for vx, back, place in ((-150.0, 1, "stand"), (150.0, -1, "stand"), (-150.0, 1, "air")):      # (last seen in the air: still "air" to the tracker)
        r = Rig()
        for _ in range(20):
            r.tick(1, 500, vx=vx)
        r.c.walk, t0 = 0, r.t
        w = walks(r, 2.5, place=place, y=600.0)
        assert [q[1] for q in w] == [back] and 1.0 < w[0][0] - t0 < 2.2
        w = walks(r, 12.0, place=place, y=600.0)                                      # still not out: the other way, once in some seconds
        assert w and w[0][1] == -back and len(w) <= 4
        r.tick(1, 500, [(1, 1, 700)])                           # seen: as ever
        assert r.c.opts and r.does.isdisjoint({"out"})
    r = Rig()
    assert walks(r, 5.0) == []                                  # never seen yet: no walk of ours
    r = Rig(ropes=((500, 420, 580),))
    r.tick(-1, 500, place="rope", y=500.0)
    assert walks(r, 5.0, place="rope", y=500.0) == []


def test_a_mob_we_have_hit_keeps_us_on_its_ground():
    r = Rig()
    r.c.hurt.add(1)
    r.tick(1, 60, [(1, 1, 1150), (2, 5, 330), (3, 5, 340), (4, 5, 350)])
    assert r.w.stay and "go" not in r.does and r.names == ["approach right"]


def test_the_place_is_chosen_again_when_what_is_in_view_changes():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    n = r.c.stats["where: asked"]
    r.tick(1, 62, [(1, 3, 1000)])
    assert r.c.stats["where: asked"] == n
    r.tick(1, 64, [(1, 3, 1000), (2, 5, 900)])
    assert r.c.stats["where: asked"] == n + 1
    for _ in range(int(30 * r.cfg.utility.where_again_s) + 2):
        r.tick(1, 64, [(1, 3, 1000), (2, 5, 900)])
    assert r.c.stats["where: asked"] == n + 2


# ---- the marks -------------------------------------------------------------------------------------------------------
def test_on_the_marks_a_neighbours_mob_is_shot_from_home_and_never_gone_to():
    r = Rig(area=frozenset({1}))
    r.tick(1, 600, [(1, 2, 750)])                               # 60 px over us, within the band
    assert "shot" in r.does and "go" not in r.does
    r = Rig(area=frozenset({1}))
    r.tick(1, 100, [(1, 2, 1000)])                              # to be shot from the marked floor: along it
    assert r.names == ["go 1.3"] or (r.does == {"go"} and r.c.pick.node == 1)
    r = Rig(area=frozenset({1}))
    r.tick(1, 100, [(1, 6, 1000)])                              # only from an unmarked one: stay
    assert r.does == {"linger"} and not r.gone()


def test_off_the_marks_home_at_once_a_shot_on_the_way_beats_it_and_no_approach():
    r = Rig(area=frozenset({1}))
    r.tick(3, 600)
    assert r.does == {"go"} and r.c.pick.node == 1 and r.c.pick.tier == "back"
    r = Rig(area=frozenset({1}))
    r.tick(3, 100, [(1, 3, 1000)])                              # beyond the reach on the unmarked floor: not walked up to
    assert r.does == {"go"} and r.c.pick.node == 1
    r.tick(3, 100, [(1, 3, 1000), (2, 3, 260)])
    assert "shot" in r.does and "go" not in r.does and not any(o.data["do"] == "approach" for o in r.c.opts)


def test_past_the_leash_no_shot_holds_us_off_the_marks():
    r = Rig(area=frozenset({1}))
    lo, hi = r.cfg.utility.leash_s
    r.tick(3, 100, [(2, 3, 260)])
    assert "shot" in r.does
    for _ in range(int(hi) + 1):
        r.tick(3, 100, [(2, 3, 260)], dt=1.0)
    assert r.does == {"go"} and r.c.pick.node == 1
    assert any("leash" in x for x in r.lines)
    r.tick(1, 100, [(2, 1, 260)])                               # home: shots again
    assert "shot" in r.does


def test_the_leash_is_drawn_from_how_long_the_user_still_shot_after_a_fall():
    """MV-4b part 5: 36-44 s held the bot off the marks for 47 s, three times in 17 minutes; the user's last cast after a fall came 8.9-25.2 s after it."""
    import json
    own = json.loads((styles.STYLES / "user.brain.json").read_text(encoding="utf-8"))["combat"]
    own, left = own["leash"], own["leash_left"]
    assert len(own) >= 6 and 8.0 < min(own) and max(own) < 29.2
    drawn = set()
    for seed in range(12):
        r = Rig(area=frozenset({1}))
        r.c.hz = on(seed)
        r.tick(3, 100, [(2, 3, 260)])
        assert "shot" in r.does
        drawn.add(round(r.c.off["leash"], 3))
        while "shot" in r.does and r.t < 60.0:
            r.tick(3, 100, [(2, 3, 260)], dt=0.5)
        way = r.w.way_home(r.s)
        assert r.does == {"go"} and way > 0 and r.t - r.c.off["since"] == pytest.approx(r.c.off["leash"] - max(0.0, way - left), abs=0.6)
    assert len(drawn) == 12                                     # (never the same twice)
    r = Rig(area=frozenset({1}))
    r.cfg.utility.leash_own = False                             # the switch: the range of before
    r.tick(3, 100, [(2, 3, 260)])
    assert 36.0 <= r.c.off["leash"] <= 44.0


# (a step 60 px over the marked floor, x 500-700: a jump reaches 77 px)
LOW_STEP = {1: (0, 1200, 600), 2: (500, 700, 540)}


def kinds(r):
    return {o.data["shot"].name for o in r.c.opts if o.data["do"] == "shot"}


def test_on_the_marks_no_jump_shot_comes_down_on_an_unmarked_floor():
    hop = Rig(floors=LOW_STEP).reg["us.hop_px"]
    before, inside, clear = 500 - hop + 25, 600, 500 - 2 * hop - 40
    for x, moving, place in ((before, False, True), (inside, False, False), (clear, True, True)):
        r = Rig(floors=LOW_STEP, area=frozenset({1}))
        r.tick(1, x, [(1, 1, x + 200)])                         # to the right, the side faced
        assert ("jump-shot in place" in kinds(r)) == place, x
        assert "ground shot" in kinds(r)                        # (its feet stay on the floor)
        assert ("moving jump-shot" in kinds(r)) == moving, x
    r = Rig(floors=LOW_STEP, area=frozenset({1}))
    r.tick(1, 700 + hop - 25, [(1, 1, 700 + hop + 175)])         # the step is behind us: the backward one's hop
    assert "moving jump-shot" in kinds(r) and "backward jump-shot" not in kinds(r)


def test_a_marked_step_roam_and_the_way_home_take_every_jump_shot():
    hop = Rig(floors=LOW_STEP).reg["us.hop_px"]
    x = 500 - hop + 25
    for area, node in ((None, 1), (frozenset({1, 2}), 1), (frozenset({2}), 1)):       # (the last: we are off the marks)
        r = Rig(floors=LOW_STEP, area=area)
        r.tick(node, x, [(1, 1, x + 200)])
        assert {"moving jump-shot", "jump-shot in place"} <= kinds(r), area


# ---- the walk through the last kill ------------------------------------------------------------------------------------
def last_kill(others, x=600, first=260, on=True, casts=1, until=1.2, look=None, **kw):
    """One shot from the ground at a mob it kills (`casts` 1), the mobs `others` beside it -> (the Rig, [(s from the body's free
    moment, the side)] of its walk key's changes, the looks with the way under way)."""
    r = Rig(**kw)
    r.cfg.utility.walk_on = on
    r.reg.put(f"hits.{KIND}.Lucky Seven", casts, "", "test")
    r.tick(1, x, [(1, 1, x + first), *others])
    r.tick(1, x, [(1, 1, x + first), *others], keys=[{"t": r.t + 0.01, "key": "space", "down": True}])
    r.t0, r.free, walks, ways = r.t, r.s.free_at, [], []
    assert r.free > r.t + 0.5
    r.c.walk, r.c.approach = 0, None
    while r.t < r.t0 + until:
        seen = [m for m in ((1, 1, x + first), *others) if m[0] != 1 or r.t < r.t0 + 0.55]
        r.tick(1, x, seen, keys=[{"t": r.t + 0.01, "key": "space", "down": False}] if r.t < r.t0 + 0.05 else ())
        walks += [(r.s.now - r.free, a.side) for a in r.acts if isinstance(a, Walk)]
        ways += r.gone()
        if ways:
            break
    return r, walks, ways


def test_the_walk_to_the_next_place_begins_before_the_last_kills_swing_is_over():
    r, walks, ways = last_kill([(2, 3, 100)])                   # the next mob: up and to the left
    assert [side for _, side in walks] == [-1]                  # one key, and it is not let go when the body is free
    assert -r.cfg.utility.walk_on_s <= walks[0][0] < -r.cfg.utility.walk_on_s + 0.1
    assert ways and r.c.stats["walked on through a kill"] == 1
    assert r.c.pick.node in (2, 3) and r.c.walk == 0            # (the key is the way's now)


def test_switched_off_nothing_is_asked_before_the_body_is_free():
    r, walks, ways = last_kill([(2, 3, 100)], on=False)
    assert walks == [] and ways and r.c.stats["walked on through a kill"] == 0


def test_no_walk_on_while_a_shot_will_be_left():
    assert last_kill([(2, 3, 100)], casts=3, until=0.7)[1] == []           # the mob outlives the star
    assert last_kill([(2, 3, 100), (3, 1, 760)], until=0.7)[1] == []       # another one in the reach


def test_no_walk_on_into_a_mob_nor_near_the_floors_end():
    r, walks, _ = last_kill([(2, 3, 100)], until=0.7)
    assert walks
    walk = r.s.f.walk_speed
    end = r.cfg.utility.walk_on_edge_s * walk                   # (the floor begins at 0)
    for x, others, blocked in ((600, [], False), (end - 5, [], True), (end + 5, [], False),
                               (600, [(4, 1, 600 - walk * r.cfg.utility.walk_on_clear_s + 10)], True),
                               (600, [(4, 1, 600 - 2 * walk * r.cfg.utility.walk_on_clear_s)], False),
                               (600, [(4, 2, 600 - 100)], False)):      # (on another floor: in nobody's way)
        r.tick(1, x, others)
        assert r.c._walk_blocked(r.s, -1) == blocked, (x, others)
        assert not r.c._walk_blocked(r.s, 1)
    r, walks, _ = last_kill([(2, 3, 100)], x=int(end) - 10, until=0.7)
    assert not any(side < 0 for _, side in walks)


def test_the_walk_through_the_last_kill_waits_while_the_floor_under_us_is_not_known():
    """In the air off a rope with no floor below that the tracker can name, "the floor" is the rope's own number (the simulator, Ant Tunnel IV: KeyError -6, 4 of
    540 hunts): nothing is walked to until we know what we stand on."""
    r, walks, _ = last_kill([(2, 3, 100)], x=50, until=0.4, ropes=((600, 420, 580),))
    asked = r.c.stats["where: asked in a swing"]
    assert asked == 1 and r.c.next[2] == -1 and not walks       # (the place is chosen, the walk to it is held back: our floor ends close by)
    for _ in range(3):
        r.tick(-1, 600, [(2, 3, 100)], place="air", y=585.0)
        assert r.s.floor == -1 and r.s.now < r.free and not any(isinstance(a, Walk) for a in r.acts)
    assert r.c.stats["where: asked in a swing"] == asked
    r.tick(1, 600, [(2, 3, 100)])
    assert r.s.now < r.free and r.gone()                        # (on the ground again: the way itself)


def test_with_no_place_worth_going_to_nothing_is_walked_to():
    r, walks, ways = last_kill([], area=frozenset({1}), first=100)
    assert walks == [] and not ways


def test_the_brain_says_which_way_the_switch_stands():
    from neuro.brain.utility import Utility
    for on in (True, False):
        cfg = Config()
        cfg.utility.walk_on = on
        reg = F.base(cfg)
        prof = profile.load("Neuralz")
        F.add_profile(reg, prof)
        text = Utility(cfg, reg, prof, styles.load("user"), off(), 1, world(APART)).describe()
        assert f"the walk through the last kill: {'on' if on else 'OFF'}" in text
        assert "a mob behind us: shot at as often as the player does" in text and "the marks empty: we stand" in text        # (humanizing off here)


def test_the_brain_names_the_loops_switches_that_are_on():
    """(the clearing loop, docs/plans/movement/clear-loop.md; the user's live log begins with this line)"""
    from neuro.brain.utility import Utility

    def said(change):
        cfg = Config()
        change(cfg)
        reg, prof = F.base(cfg), profile.load("Neuralz")
        F.add_profile(reg, prof)
        return Utility(cfg, reg, prof, styles.load("user"), off(), 1, world(APART)).describe().split("switches on: ")[1]
    kept = "where_just_left, foresee_end, step_refit, rope_top_kept, buff_taken, approach_low, climb_told, refused_reseat, floor_end_held, turn_alone, turn_unsure"
    assert said(lambda c: None) == kept

    def two(c):
        for n in kept.split(", ")[1:]:
            setattr(c.body if n == "climb_told" else c.motor if n.startswith("turn_") else c.utility, n, 0)
        c.utility.step_true = True
    assert said(two) == "where_just_left, step_true"


# ---- staying ---------------------------------------------------------------------------------------------------------
def test_lingering_stands_lets_the_walk_key_go_and_is_not_stuck():
    r = Rig(area=frozenset({1}), spawns=[spawn(KIND, 600, 600, 1)])
    for _ in range(20):                                         # the first half second: our own floor is looked over
        r.tick(1, 600, [(9, 6, 100)])
    r.c.way, r.c.walk, r.c.opts, r.c.asked = None, 1, [], (-9.0, None)
    r.tick(1, 600, [(9, 6, 100)])
    assert r.does == {"linger"} and [a.side for a in r.acts if isinstance(a, Walk)] == [0]
    for _ in range(30):
        r.tick(1, 600, [(9, 6, 100)], dt=1.0)
        assert r.does == {"linger"} and not any(isinstance(a, Play) for a in r.acts)
    assert r.c.stats["stuck"] == 0


def test_in_roam_a_stand_with_mobs_known_is_stuck():
    """The marks can be empty; the whole map is not: 10 s of nothing there is a fault, however it came about."""
    r = Rig(spawns=[spawn(KIND, 600, 600, 1)])
    r.w.choose = lambda *a, **kw: None                          # (no way out, no place known: whatever the cause)
    for _ in range(15):
        r.tick(1, 600, [(9, 6, 100)], dt=1.0)
        assert r.does == {"linger"}
    assert r.c.stats["stuck"] == 1


def test_lingering_is_left_the_moment_a_mob_is_there():
    r = Rig(area=frozenset({1}), spawns=[spawn(KIND, 600, 600, 1)])
    for _ in range(3):
        r.tick(1, 600)
    r.tick(1, 600, [(9, 1, 760)])
    assert any(isinstance(a, Play) for a in r.acts)


def test_in_roam_with_nothing_in_view_a_believed_place_is_gone_to():
    pts = [spawn(KIND, 400, 360, 5), spawn(KIND, 700, 360, 5)]
    r = Rig(STEPS, spawns=pts)
    low = ((-100.0, 450.0, 1300.0, 900.0), ())
    for _ in range(20):
        r.tick(1, 500, view=low)
    assert r.does == {"go"} and r.c.pick.tier == "believed" and r.c.pick.node == 5


# ---- the end of a go -------------------------------------------------------------------------------------------------
def test_a_place_reached_with_no_shot_at_its_mob_is_not_sent_to_again_at_once():
    r = Rig({1: (0, 1200, 600), 4: (0, 1200, 420)})
    r.tick(1, 100, [(1, 1, 1000)])
    r.c.pick = r.c.pick._replace(x=100.0) if hasattr(r.c.pick, "_replace") else dataclasses.replace(r.c.pick, x=100.0)
    r.w.no_shot(r.s)
    assert not r.w.barren                                       # nothing the band reaches from here: it only walked off
    r.tick(1, 850, [(1, 1, 1000)])
    r.w.no_shot(r.s)
    assert {m for m, _ in r.w.barren} == {1}


LOW = {1: (121, 221, 550), 2: (0, 1250, 600)}      # a small step 50 px over a long floor: the star reaches that deep only far out


def test_from_a_step_a_mob_below_is_gone_for_where_the_star_reaches_that_deep_and_no_nearer():
    """The simulator, Henesys Hunting Ground II: 43 px nearer the mob than the point it had chosen the way was "there" - as good as the point, it was
    held -, no shot was on offer, and the same way was taken again on every look: `stuck`."""
    r = Rig(LOW, area=frozenset({1}))
    for _ in range(12):
        r.tick(1, 205, [(1, 2, 385)])
    assert r.c.where.goal is not None and r.c.way is not None and r.c.way.status == "run" and r.c.way.pos < 182
    assert r.c.way.side == -1                                   # (walked back out, not stood at)


def test_every_place_that_ends_a_way_early_has_the_shot_the_way_was_for():
    n = 0
    for x in range(390, 560, 5):
        for floor, y in ((2, 600.0), (1, 550.0)):
            r = Rig(LOW if floor == 2 else {1: (0, 1250, 550), 2: (0, 1250, 600)}, area=frozenset({1}))
            r.tick(1, 130, [(1, floor, x)])
            w = r.c.way
            if w is None or w.node != 1 or w.upto == w.pos:
                continue
            for at in np.linspace(w.pos, w.upto + 9.0 * np.sign(w.upto - w.pos), 9):       # (as near as the mover may leave us)
                d = x - at
                side = 1 if d >= 0 else -1
                n += 1
                assert band_depth(r.s.f.band, side * d - 20, side * d + 20, y - 30 - 550.0, y - 550.0) >= r.cfg.utility.off_deep_px, (x, floor, at)
    assert n > 50


def test_a_mob_come_for_and_not_to_be_shot_at_where_the_way_ended_is_not_come_for_again_at_once():
    r = Rig(LOW, area=frozenset({1}))
    r.tick(1, 205, [(1, 2, 385)])
    k = r.w.goal
    assert r.w.goal_for == {1}
    r.w.no_shot(r.s)
    assert (1, k) in r.w.barren


def test_a_link_that_failed_is_told_and_counted():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    k = SimpleNamespace(kind="jump", src=1, dst=2, lo=1.0, hi=2.0)
    r.c.way._news += [(k, "failed: no take-off"), (k, "elsewhere: on 3")]
    r.tick(1, 60, [(1, 3, 1000)])
    assert sum("jump 1>2" in x for x in r.lines) == 2 and r.c.links["jump 1>2"] == 2
    assert r.c.stats["links that failed twice"] == 1


def test_a_pause_forgets_the_wait_under_a_ropes_top():
    r = Rig()
    r.tick(3, 100)
    r.w.ways.hang = {"rope": -1, "on": True, "through": False}
    r.c.reset()
    assert r.w.ways.hang is None


def test_a_pause_forgets_the_way():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    r.c.reset()
    assert r.c.way is None and r.c.pick is None
    r.tick(1, 60, [(1, 3, 1000)])
    assert r.c.way is not None


def test_another_goal_takes_the_body_from_a_go_on_the_ground_with_every_key_up():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    r.c.way.keys = frozenset({"up"})
    assert r.c.at_yield(r.s)
    acts = []
    r.c.stop(r.s, acts)
    assert r.c.way is None and [a.side for a in acts if isinstance(a, Walk)][-1] == 0
    r.tick(1, 60, [(1, 3, 1000)])
    r.c.way.fly = SimpleNamespace(handle=object(), link=SimpleNamespace(kind="jump", src=1, dst=2))
    assert not r.c.at_yield(r.s)


# ---- the Door ----------------------------------------------------------------------------------------------------------
def test_the_door_steps_and_leaves_the_way_with_the_motor_by_role():
    calls = []
    motor = SimpleNamespace(roles={"jump": "J"}, lib=None, t0=100.0, _lag=0.005, clock=lambda: 103.0, hold=lambda k, at=None: calls.append(("hold", frozenset(k), at)),
                            draft=lambda i, a: calls.append(("draft", i, a)) or "h", cancel=lambda h: calls.append(("cancel", h)))

    class Way:
        def step(self, s, h):
            assert h.now() == pytest.approx(3.005)              # the time a key pressed now is sent at, on the run's clock
            h.hold({"left", "jump"}, at=3.5)
            h.draft("a jump", 4.0)
            self.at = s

        def stop(self, h):
            h.cancel("h")

    way, s = Way(), SimpleNamespace(t=3.0)
    Door(motor, STYLE, off()).do([Go(way, s), Halt(way)], s)
    assert way.at is s and calls == [("hold", frozenset({"left", "J"}), pytest.approx(103.495)), ("draft", "a jump", ("at", pytest.approx(103.995))), ("cancel", "h")]


def test_the_way_begun_in_the_last_kills_swing_is_the_way_then_taken():
    r, walks, ways = last_kill([(2, 3, 100)])
    ahead = r.c.way
    assert ways and ahead is ways[0].way and ahead is not None and [side for _, side in walks] == [-1]
    assert r.c.early is None and (ahead.aim is None or ahead.side in (0, -1))


def test_a_way_given_up_lets_its_keys_go():
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    r.c.way.keys, r.c.way.status, r.c.way.reason = frozenset({"up"}), "failed", "no way"
    r.w.choose = lambda *a, **kw: None
    r.tick(1, 60)
    assert r.c.way is None and [a.side for a in r.acts if isinstance(a, Walk)] == [0]


class Played(Rig):
    """... with the Door and the real Motor at the keys."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.hand = hands(0)
        self.door = Door(self.hand.m, STYLE, self.hz)

    def play(self):
        self.hand.run(self.t)
        self.door.do(self.acts, self.s)


@pytest.mark.parametrize("before", ["our own walk", "the way before it", "standing"])
def test_a_way_that_fails_on_its_first_look_leaves_no_walk_key_down(before):
    """The walk key is handed over with the body: a way that found no way on its first look had pressed nothing and knew of no key, and we walked on, off the floor's end if need be, with a key nobody owned."""
    r = Played()
    if before == "the way before it":
        for _ in range(3):
            r.tick(1, 60, [(1, 3, 1000)])
        assert r.c.way.side == 1 and r.c.walk == 0
    elif before == "our own walk":
        r.tick(1, 60)
        r.c.walk = 1
        r.door.do([Walk(1)], r.s)
    want = set() if before == "standing" else {"right"}
    assert r.hand.m.want == want
    r.w.ways.to = lambda *a: (None, float("inf"))
    r.c.asked, failed, ends = (-np.inf, None), 0, []
    for k in range(60):
        r.tick(1, 62 + k, [(2, 4, 1100)])
        failed += any("given up: no way" in e for e in r.c.events)
        r.c.events.clear()
        ends += [a.side for a in r.acts if isinstance(a, Walk)]
        if r.c.way is None and failed:
            assert r.hand.m.want == set() and r.c.walk == 0      # on the very look that finds it failed, with no other way taken
    r.hand.run(r.t + 0.5)
    assert failed and r.c.way is None and r.does == {"linger"} and not r.hand.m.held()
    assert set(ends) <= {0} and len(ends) <= failed and (before != "standing" or not r.hand.events)


@pytest.mark.parametrize("why", ["a buff is due", "our tag is hidden"])
def test_a_walk_key_nobody_owns_comes_up_too_when_combat_loses_the_body_on_that_look(why):
    """The way has failed and the walk key from before it is still down: Combat lets go of it as it goes on, but on this very look it does not go on, and we walked
    through the whole buff, or for as long as our tag was hidden, off the floor's end if need be."""
    class Due(Goal):
        name, on = "buff", False

        def options(self, s):
            return [Option("haste", 0.0, 0.6)] if self.on else []

        def urge(self, s):
            return 1e9, True

    r, buff = Played(), Due()
    r.tiers = Tiers([r.c, buff], STYLE, r.hz)
    r.tick(1, 60)
    r.c.walk = 1
    r.door.do([Walk(1)], r.s)
    r.w.ways.to = lambda *a: (None, float("inf"))
    r.c.asked = (-np.inf, None)
    r.tick(1, 62, [(2, 4, 1100)])
    assert r.c.way.status == "failed" and r.hand.m.want == {"right"}
    r.w.choose = lambda *a, **kw: None
    buff.on, ends = why == "a buff is due", []
    for k in range(4):
        r.tick(1, 62, [(2, 4, 1100)], seen=buff.on)
        ends += [a.side for a in r.acts if isinstance(a, Walk)]
        assert r.tiers.active == ("buff" if buff.on else None) and r.hand.m.want == set()
    r.hand.run(r.t + 0.5)
    assert not r.hand.m.held() and ends == [0]                  # told once


# ---- a mob behind us, the walk or the hop going the other way (PLAN-movement MV-4) ----------------------------------------
def walking(L=1.0, hz=None, live=True, **kw):
    r = Rig(**kw)
    r.c.likeness, r.c.live = L, live
    if hz is not None:
        r.hz = r.c.hz = hz
    r.tick(1, 600)
    r.c.walk = 1
    return r


def share(r, n, mob, **kw):
    """How many of `n` mobs, each met anew behind us on our way to the right, have a shot on offer."""
    got = 0
    for k in range(n):
        r.c.walk, r.c.way, r.c.asked, r.c.approach, r.c.step = 1, None, (r.t + 9.0, None), None, None
        r.tick(1, 600, [(100 + k, *mob)], vx=150.0, **kw)
        got += "shot" in r.does
    return got / n


def test_a_mob_behind_us_on_the_way_is_shot_at_as_often_as_the_player_does():
    st = STYLE.combat["behind"]
    assert 0.6 < st["own floor"] < 0.75 and 0.35 < st["another floor"] < 0.5 and 0.02 < st["backward"] < 0.1
    assert share(walking(hz=on(5)), 600, (1, 400)) == pytest.approx(st["own floor"], abs=0.06)
    assert share(walking(hz=on(5)), 600, (2, 400)) == pytest.approx(st["another floor"], abs=0.06)
    assert share(walking(hz=on(5), L=0.0), 50, (2, 400)) == 1.0                              # the dial's other end: every shot
    assert share(walking(hz=on(5), L=0.5), 600, (2, 400)) == pytest.approx(0.5 + 0.5 * st["another floor"], abs=0.06)
    assert share(walking(hz=on(5), live=False), 50, (2, 400)) == 1.0                         # open loop: what is on offer, whoever plays


def test_a_mob_passed_stays_passed_while_it_is_behind_and_is_not_gone_to():
    r = walking()                                               # (humanizing off: the likelier answer - on another floor, past it)
    for _ in range(60):
        r.c.walk = 1 if r.c.way is None else 0
        r.tick(1, 600, [(7, 2, 400), (8, 4, 1100)], vx=150.0)
        assert "shot" not in r.does and 7 not in r.w.goal_for
    assert r.c.stats["a mob behind: passed"] == 1 and r.c.passing(r.t) == {7}
    r.c.way, r.c.walk = None, -1                                # we turn round for whatever reason: it is ahead of us
    r.tick(1, 600, [(7, 2, 400), (8, 4, 1100)], vx=-150.0)
    assert "shot" in r.does


def test_what_is_ahead_of_us_hit_already_or_met_standing_is_never_passed():
    r = walking()
    r.tick(1, 600, [(7, 2, 400), (8, 1, 800)], vx=150.0)        # a shot ahead as well: all of them are weighed as ever
    assert {o.data["side"] for o in r.c.opts if o.data["do"] == "shot"} == {-1, 1}
    r = walking()
    r.c.hurt.add(7)
    r.tick(1, 600, [(7, 2, 400)], vx=150.0)
    assert "shot" in r.does
    r = Rig()
    r.tick(1, 600)
    r.tick(1, 600, [(7, 2, 400)])
    assert "shot" in r.does and not r.c.passing(r.t)


def test_a_mob_passed_is_gone_to_all_the_same_when_there_is_no_other():
    r = walking(area=frozenset({1}))
    for _ in range(3):
        r.tick(1, 600, [(7, 2, 400)], vx=150.0)
        r.c.walk = 1 if r.c.way is None else 0
    assert r.c.passing(r.t) == {7} and [m.i for m in r.c._counted(r.s, r.w.in_view(r.s))] == [0]


def test_a_backward_shot_that_is_the_only_one_is_a_rare_thing_standing_too():
    st, r = STYLE.combat["behind"], walking(hz=on(4))
    r.c.shots = [x for x in r.c.shots if x.back]
    for walk in (0, 1):
        got = 0
        for k in range(600):
            r.c.walk, r.c.way, r.c.asked, r.c.approach, r.c.step = walk, None, (r.t + 9.0, None), None, None
            r.tick(1, 600, [(1000 * (walk + 1) + k, 1, 400)], vx=150.0 * walk)
            got += "shot" in r.does
        assert got / 600 == pytest.approx(st["backward"], abs=0.03)


def stepped(on_, of, n=600, mob=(2, 400)):
    """The share of `n` mobs behind us with a shot on offer while a step away is under way: `of` is asked which mob it is from, by the one behind."""
    r = walking(hz=on(5))
    r.cfg.utility.step_true, got = on_, 0
    for k in range(n):
        r.c.walk, r.c.way, r.c.asked, r.c.approach = 1, None, (r.t + 9.0, None), None
        r.c.step = Step(1, 60.0, float("inf"), r.t, frozenset(), 560.0, True, of(100 + k))
        r.tick(1, 600, [(100 + k, *mob)], vx=150.0)
        got += "shot" in r.does
    return got / n


def test_the_shot_back_at_the_mob_stepped_from_is_never_declined():
    """31 of 66 steps that found no shot at the place promised one had it declined by this rule: they were made to shoot back (the clearing loop's round 5)."""
    st = STYLE.combat["behind"]
    assert stepped(True, lambda mid: mid) == 1.0
    assert stepped(True, lambda mid: 1) == pytest.approx(st["another floor"], abs=0.06)          # any other mob behind us: as ever
    assert stepped(True, lambda mid: None) == pytest.approx(st["another floor"], abs=0.06)       # a jump over a mob: as ever
    assert stepped(False, lambda mid: mid) == pytest.approx(st["another floor"], abs=0.06)       # off


def test_a_way_given_up_at_once_is_not_asked_for_again_on_every_look():
    """Live, The Murky Swamp II, 2026-12-26: seconds to a place and no way there - chosen again on every look, 12 s on one spot. Whatever the cause, a place whose way was
    given up is left out for a while: another one is gone to, and with none we stay, a shot on offer as ever."""
    r = Rig()
    r.tick(1, 60, [(1, 3, 1000)])
    first, to, asked = r.w.goal, r.w.ways.to, []
    dead = {int(n) for n in r.w.P.point_node[r.w.P.point_place == first]}

    def none_there(node, x, goal, pos):
        asked.append(goal)
        return (None, float("inf")) if goal in dead else to(node, x, goal, pos)
    r = Rig()
    r.w.ways.to = none_there
    for _ in range(60):
        r.tick(1, 60, [(1, 3, 1000)])
    assert sum(g in dead for g in asked) <= 2 and r.c.way is not None and r.c.way.node not in dead      # (the way itself, and the walk on through a kill)
    assert any("given up" in e for e in r.c.events)
    dead |= set(r.floors)
    r = Rig()
    r.w.ways.to = none_there
    asked.clear()
    for _ in range(90):
        r.tick(1, 60, [(1, 3, 1000)])
    assert len(asked) <= len(r.w.P) and r.c.way is None and r.does == {"linger"}
    r.tick(1, 60, [(1, 3, 1000), (2, 1, 210)])
    assert any(isinstance(a, Play) for a in r.acts)
    for _ in range(int(30 * r.cfg.utility.where_barren_s)):
        r.tick(1, 60, [(1, 3, 1000)])
    n = len(asked)
    assert n > 1                                                # ... and after that while it is asked for again


# ---- what we see coming: a rope's top (MV-4f) ------------------------------------------------------------------------------
def out_at_the_top(mobs=((1, 4, 700),), then=None, climbed=((1, 4, 700),), top=420.0, **cfg):
    """Up a rope to floor 4, a look at a time; `climbed`: the mobs in view from the rope, `mobs`: on the first look on the floor, `then`: on the third and after. -> (the rig, the shots played, the last
    look on the rope)"""
    r = Rig(ropes=((500, 420, 580),))
    for k, v in cfg.items():
        setattr(r.c.cfg, k, v)
    for k in range(6):
        r.tick(-1, 500, climbed, place="rope", y=460.0 - 6 * k)
    on = r.t
    r.tick(4 if top == 420.0 else 1, 500, mobs, y=top)
    out, played = on, [a for a in r.acts if isinstance(a, Play)]
    for k in range(6):
        r.tick(4 if top == 420.0 else 1, 500, mobs if then is None or k < 1 else then)
        played += [a for a in r.acts if isinstance(a, Play)]
    return r, played, out


def test_the_first_shot_at_a_ropes_top_is_timed_from_the_exit():
    r, (p, *_), out = out_at_the_top()
    assert (p.anchor, p.side) == ("top", 1) and p.answers == STYLE.combat["answers"]["top"] and p.ref == pytest.approx(out)
    assert p.as_dict()["anchor"] == "top" and r.c.stats["seen coming: top"] == 1 and r.c.exit is None
    _, played, _ = out_at_the_top(answer_top=False)
    assert played[0].anchor is None and played[0].answers is None                       # THE SWITCH off: a reaction, as before


def test_a_look_more_on_the_spot_and_the_first_shot_is_still_timed_from_the_exit():
    r, _, out = out_at_the_top(mobs=())
    r.c.exit, r.c.again_t, acts = (r.t - 0.1, frozenset({1})), -1e9, []
    r.tick(4, 500, [(1, 4, 700)])
    r.c.exit, r.c.kept = (r.t - 0.1, frozenset({1})), None
    r.c.take(r.s, Option("linger", data={"do": "linger"}), acts)
    assert r.c.exit is not None
    r.c.take(r.s, next(o for o in r.c.opts if o.name == "jump-shot in place right"), acts)
    assert [a.anchor for a in acts if isinstance(a, Play)] == ["top"] and r.c.exit is None


@pytest.mark.parametrize("case", [
    {"climbed": ()},                                                                        # it was not there while we climbed
    {"mobs": (), "then": ((1, 4, 700),)}, {"mobs": ((1, 4, 1190),), "then": ((1, 4, 700),)},      # no shot was on offer when the way could be left
    {"top": 600.0, "mobs": ((1, 1, 700),), "climbed": ((1, 1, 700),)}])                     # we got off at the rope's lower end
def test_what_comes_on_offer_later_or_was_not_in_view_is_a_surprise(case):
    r, played, _ = out_at_the_top(**case)
    assert played and all(p.anchor is None and p.answers is None for p in played) and r.c.exit is None


def test_the_brain_without_a_style_part_or_a_map_has_no_where():
    from neuro.brain.utility import Utility
    cfg, reg = Config(), F.base(Config())
    prof = profile.load("Neuralz")
    F.add_profile(reg, prof)
    g = world(APART)
    assert Utility(cfg, reg, prof, STYLE, off(), 1, g).combat.where is not None
    assert Utility(cfg, reg, prof, dataclasses.replace(STYLE, where=None), off(), 1, g).combat.where is None
    assert Utility(cfg, reg, prof, STYLE, off(), 1, None).combat.where is None
    assert np.isfinite(COMBAT["touch_s"]) and Floor and pytest


# ---- a mob too low for the band, with the picture told (config `approach_low`) -------------------------------------------
def test_an_approach_to_a_mob_too_low_for_the_band_never_beats_a_place():
    """`Combat._low` is asked only where `Where` has none: with one it is gone to, and with the switch off or on a step away on offer the approach to a mob beyond the reach stays."""
    for on in (False, True):
        r = Rig()
        r.c.cfg.approach_low, asked = on, []
        r.c._low = lambda s, side, asked=asked: asked.append(side)
        r.tick(1, 60, [(1, 3, 1000)])
        assert r.does == {"go"} and not asked
        r.tick(1, 60, [(1, 1, 60 + r.s.f.reach + 200)])
        r.c._steps = lambda s, shots: [Option("step away left", 1.0, 1.0, data={"do": "step", "side": -1, "px": 30.0})]
        r.c.take = lambda *a: None
        r.c.way = r.c.pick = r.c.approach = None
        r.c.walk = 0
        assert {o.data["do"] for o in r.c.options(r.s)} == {"step", "approach"}
        r.tick(1, 60, [(1, 1, 100)], dt=1.0)                                # (a mob near, a step away on offer: where.py was not asked)
        asked.clear()
        r.c.options(r.s)
        assert not asked
    r = Rig()
    r.c.cfg.approach_low, asked = True, []
    r.c._low = lambda s, side: asked.append(side)
    r.w.choose = lambda *a, **k: None
    r.tick(1, 60, [(1, 3, 1000)])
    assert asked == [-1, 1] and r.does == {"linger"}
    asked.clear()
    r.tick(1, 60, [(1, 3, 1000)], place="air", y=560.0)                 # in the air nothing is chosen: "no place" is no answer of where.py's there ...
    r.tick(1, 60, [(1, 3, 1000)])                                       # ... nor on the looks after it until it is asked again
    assert not asked
    r.t += 1.0
    r.tick(1, 60, [(1, 3, 1000)])
    assert asked == [-1, 1]


@pytest.mark.parametrize("refit", [False, True])
@pytest.mark.parametrize("dx", [-60, -8, 8, 60])
def test_with_the_picture_told_there_is_no_waiting_beside_a_mob_too_close_for_a_shot(dx, refit):
    """The habit of a step is 0.04 since the clearing loop (config `step_refit`): beside `wait` a step would lose, and in the one-floor test, which hides the picture, it does (2.97 s). With a picture only
    ways off are on offer: a step, a jump over it, another place."""
    r = Rig()
    r.cfg.utility.step_refit = refit
    r.c._shots = lambda *a, **k: []                                 # (no shot on offer)
    for _ in range(3):
        r.tick(1, 600, [(7, 1, 600 + dx)])
        assert r.does and set(r.does) <= {"step", "cross", "go"}, r.does


def test_a_line_of_the_movers_about_refused_take_offs_is_in_the_log_once():
    """(config `refused_reseat`; the mover's side: tests/test_utility_mover.py)"""
    r = Rig()
    r.tick(1, 100.0)
    r.w.ways.told.append("go: jump 1>2 refused by its forecast")
    r.tick(1, 100.0)
    r.tick(1, 100.0)
    assert [x for x in r.lines if "refused" in x] == ["go: jump 1>2 refused by its forecast"] and r.w.ways.told == []
    assert r.c.stats["take-offs refused again and again"] == 1
