"""The Feed goal (neuro/brain/utility/feed.py; PLAN-utility step 5c): the pet seen sad -> three foods in a lull, each one proven by the count on
the hotkey bar; a food whose count does not fall; no food; no `[pet]`; our tag not read; the sleep after it; its wiring into the brain, the hunt's
body and the Motor. No game, no GPU."""
import dataclasses
from types import SimpleNamespace

import pytest

from neuro import profile
from neuro.brain.utility import Utility
from neuro.brain.utility.feed import Feed
from neuro.brain.utility.tiers import Tap, Tiers
from neuro.config import Config
from neuro.motor import gestures as G
from neuro.runtime import hunt_utility
from neuro.runtime.hits import PetSlots
from neuro.track import facts as F
from test_motor_gestures import Rig
from test_utility import REF, US, a_mob, a_style, off, on
from test_utility_combat import Floor, KIND, combat_style
from neuro.brain.utility.situation import Look

CFG = Config().utility
FOOD, CAT = "pagedown", "Black Kitty"
END = CFG.pet_step_s + 0.2


def fed_character(pet=True, food=True):
    p = profile.load(REF)
    return dataclasses.replace(p, pet=dataclasses.replace(p.pet or profile.Pet(True), name=CAT if pet else None) if pet is not None else None,
                               items=p.items + ((profile.Item("Pet Food", FOOD, "pet"),) if food else ()))


class Play:
    """The goal in the tiers, the hunt's clock, the bar: `game(n)` = the foods that press number n takes off the count (1: as the game does)."""

    def __init__(self, left=20, game=lambda n: 1, hz=None, prof=None, lag=0.4, refuse=False):
        self.prof = prof or fed_character()
        f = F.base(Config())
        F.add_profile(f, self.prof)
        f.put(f"mob.{KIND}.body_box", [-30, -40, 30, 0], "px around the feet", "test")
        self.look = Look(f, self.prof, graph=Floor())
        self.goal = Feed(CFG, hz or off(), self.prof)
        self.tiers = Tiers([self.goal], a_style(), hz or off())
        self.left, self.game, self.lag, self.refuse = left, game, lag, refuse
        self.t, self.downs, self.due, self.taps, self.says, self.froms = 0.0, [], [], [], [], []

    def tick(self, mobs=(), **us):
        self.t += 1 / 30
        for d in [d for d in self.due if d[0] <= self.t]:
            self.due.remove(d)
            self.left -= d[1]
        slots = {} if self.left is None else {FOOD: {"kind": "item" if self.left else "empty", "id": 2120000 if self.left else None, "amount": self.left or None}}
        keys, self.downs = self.downs, []
        s = self.look.of(self.t, {**US, "slots": slots, **us}, list(mobs), keys, [], 10.0, 10.0, {}, None)
        acts = self.tiers.step(s)
        for a in acts:
            assert a == Tap("pet", 0, False, "feed")
            self.taps.append(self.t)
            if not self.refuse:
                self.downs.append({"t": self.t + 0.02, "key": FOOD, "down": True})
                if n := self.game(len(self.taps)):
                    self.due.append((self.t + 0.02 + self.lag, n))
        self.says += self.goal.events
        self.goal.events = []
        self.froms.append(self.goal.look_from)
        return acts

    def run(self, secs, **kw):
        end = self.t + secs
        while self.t < end:
            self.tick(**kw)
        return self

    def sad(self):
        self.goal.saw(self.t)
        return self


def test_a_pet_that_is_not_sad_gets_nothing():
    p = Play().run(30)
    assert p.taps == [] and p.says == [] and p.goal.look_from <= 0


def test_sad_seen_gives_three_foods_after_a_delay_and_the_count_proves_each():
    p = Play().run(1).sad()
    t = p.t
    p.run(30)
    assert len(p.taps) == 3 and p.left == 17
    assert p.taps[0] - t >= CFG.pet_delay_s[0]                       # not the moment it is seen
    assert all(b - a > p.lag + CFG.pet_gap_s[0] for a, b in zip(p.taps, p.taps[1:]))      # the next one only once the last is proven
    assert any("sad" in x for x in p.says) and any("fed 3" in x for x in p.says)


def test_the_delay_and_the_gaps_are_drawn():
    waits, gaps = set(), set()
    for seed in range(12):
        p = Play(hz=on(seed)).run(1).sad()
        t = p.t
        p.run(40)
        assert len(p.taps) == 3
        waits.add(round(p.taps[0] - t, 2))
        gaps.add(round(p.taps[1] - p.taps[0], 2))
        assert CFG.pet_delay_s[0] <= p.taps[0] - t <= CFG.pet_delay_s[1] + 0.1
    assert len(waits) > 8 and len(gaps) > 6


def test_more_sightings_while_it_is_fed_change_nothing():
    p = Play().run(1).sad()
    for _ in range(20):
        p.run(1).sad()
        if len(p.taps) == 3 and p.left == 17:
            break
    p.sad().run(20)                                                    # (the look handed over as the last food was eaten)
    assert len(p.taps) == 3


def test_a_tap_with_no_fall_of_the_count_is_tried_twice_more_then_said():
    p = Play(game=lambda n: 0).run(1).sad().run(60)
    assert len(p.taps) == 3 and p.left == 20                          # one and two more tries, not three foods of three
    assert all(b - a >= CFG.pet_step_s for a, b in zip(p.taps, p.taps[1:]))
    assert sum("does not fall" in x for x in p.says) == 1
    assert p.goal.look_from > p.t + CFG.pet_again_s - 65               # no look at once again: it would only try the same
    p.run(CFG.pet_again_s)
    assert p.goal.look_from <= p.t


def test_one_tap_lost_between_two_that_work_is_made_up():
    p = Play(game=lambda n: 0 if n == 2 else 1).run(1).sad().run(60)
    assert len(p.taps) == 4 and p.left == 17 and any("fed 3" in x for x in p.says)


def test_a_count_that_falls_late_counts_and_no_food_is_wasted():
    p = Play(lag=CFG.pet_step_s + 0.35).run(1).sad().run(60)           # each fall comes after its wait is over, before or after the next try
    assert p.left in (16, 17) and any("fed" in x for x in p.says) and not any("does not fall" in x for x in p.says)


def test_a_tap_whose_key_never_goes_down_is_a_try_like_another():
    p = Play(refuse=True).run(1).sad().run(60)
    assert len(p.taps) == 3 and sum("does not fall" in x for x in p.says) == 1


def test_no_food_is_said_once_nothing_is_pressed_and_nothing_is_looked_for():
    p = Play(left=0).run(5)
    assert [x for x in p.says if "NO PET FOOD" in x] == p.says and len(p.says) == 1
    assert p.goal.look_from is None
    p.sad().run(60)
    assert p.taps == [] and len(p.says) == 1
    p.left = 50                                                       # the user puts some on the key
    p.run(1)
    assert p.goal.look_from is not None and p.goal.look_from <= p.t
    p.sad().run(30)
    assert len(p.taps) == 3


def test_the_last_food_is_given_then_said():
    p = Play(left=2).run(1).sad().run(60)
    assert len(p.taps) == 2 and p.left == 0
    assert any("fed 2" in x for x in p.says) and sum("NO PET FOOD" in x for x in p.says) == 1


def test_a_bar_that_is_not_read_gives_no_food():
    p = Play(left=None).run(1).sad().run(30)                          # (nothing could prove it)
    assert p.taps == [] and not any("NO PET FOOD" in x for x in p.says)


def test_it_waits_for_a_lull():
    p = Play().run(1).sad()
    near = [a_mob(1, 1060.0, kind=KIND)]
    p.run(40, mobs=near)
    assert p.taps == []
    p.run(20)
    assert len(p.taps) == 3


CROWD = [a_mob(1, 1060.0, kind=KIND)]                                 # a mob in the box all the time: never a lull


def test_on_a_crowded_map_the_wait_for_a_lull_has_an_end():
    p = Play().run(1).sad()
    t, (lo, hi) = p.t, CFG.pet_wait_s
    assert 120 <= lo < hi <= 240                                      # (about three minutes: the user, 2026-12-29)
    p.run(lo - 1, mobs=CROWD)
    assert p.taps == []
    p.run(hi - lo + 20, mobs=CROWD)
    assert len(p.taps) == 3 and p.left == 17 and lo <= p.taps[0] - t <= hi + 0.1
    assert all(p.lag + CFG.pet_gap_s[0] < b - a < p.lag + CFG.pet_gap_s[1] + 0.2 for a, b in zip(p.taps, p.taps[1:]))      # their gaps as they are
    assert sum("no lull" in x for x in p.says) == 1


def test_the_end_of_the_wait_is_drawn():
    ends = set()
    for seed in range(8):
        p = Play(hz=on(seed)).run(1).sad()
        t = p.t
        p.run(CFG.pet_wait_s[1] + 20, mobs=CROWD)
        assert len(p.taps) == 3 and CFG.pet_wait_s[0] <= p.taps[0] - t <= CFG.pet_wait_s[1] + 0.1
        ends.add(round(p.taps[0] - t, 1))
    assert len(ends) > 6


def test_foods_still_owed_when_the_lull_ends_come_by_the_same_end():
    p = Play().run(1).sad()
    t = p.t
    while len(p.taps) < 1:
        p.tick()
    p.run(CFG.pet_wait_s[0] - (p.t - t) - 1, mobs=CROWD)
    assert len(p.taps) == 1                                           # (the lull was over after the first)
    p.run(CFG.pet_wait_s[1] - CFG.pet_wait_s[0] + 20, mobs=CROWD)
    assert len(p.taps) == 3 and p.taps[1] - t >= CFG.pet_wait_s[0]


def test_the_waits_end_does_not_press_with_our_tag_not_read():
    p = Play().run(1).sad().run(CFG.pet_wait_s[1] + 20, seen=False)
    assert p.taps == []


def test_our_tag_not_read_nothing_is_pressed():
    p = Play().run(1).sad().run(40, seen=False)
    assert p.taps == []
    assert len(p.run(20).taps) == 3


def test_after_a_proven_feeding_it_sleeps():
    p = Play().run(1).sad().run(30)
    fed = p.goal.look_from
    assert CFG.pet_sleep_s == 35 * 60 and fed == pytest.approx(p.taps[-1] + p.lag + CFG.pet_sleep_s, abs=0.2)
    p.sad().run(60)                                                   # (nobody looks: a sighting now is none)
    assert len(p.taps) == 3
    p.t = fed + 1
    p.sad().run(30)
    assert len(p.taps) == 6


def test_a_pause_in_the_middle_goes_on_with_what_is_left():
    p = Play().run(1).sad()
    while len(p.taps) < 2:
        p.tick()
    p.goal.reset()
    p.run(30)
    assert p.left == 17 and len(p.taps) == 3


@pytest.mark.parametrize("press", [1, 2, 3])
@pytest.mark.parametrize("after", [0.0, 0.03, 0.2, 0.39, 0.6])
def test_a_brain_started_afresh_gives_no_food_twice(press, after):
    """The count falls 0.4 s after the key: a restart in between must not forget the food on its way."""
    p = Play().run(1).sad()
    while len(p.taps) < press:
        p.tick()
    p.run(after)
    p.goal.reset()
    p.run(30)
    assert p.left == 17 and len(p.taps) == 3 and any("fed 3" in x for x in p.says)


def test_a_restart_with_the_key_never_down_asks_again():
    """The Motor let go of everything before the food's key went out: the food is still owed."""
    p = Play().run(1).sad()
    while len(p.taps) < 2:
        p.tick()
    p.downs, p.due = [], []                                            # the second press never reached the game
    p.goal.reset()
    p.run(30)
    assert p.left == 17 and len(p.taps) == 4


def test_the_pet_taken_out_of_the_file_in_the_middle_ends_the_feeding_and_put_back_it_looks_again():
    p = Play().run(1).sad()
    while len(p.taps) < 1:
        p.tick()
    p.goal.set_profile(fed_character(pet=None))
    p.run(30)
    assert len(p.taps) == 1 and p.goal.look_from is None
    p.goal.set_profile(p.prof)
    assert p.goal.look_from <= p.t
    assert len(p.sad().run(30).taps) == 4


@pytest.mark.parametrize("prof", [fed_character(pet=None), fed_character(pet=False), fed_character(food=False)], ids=["no [pet]", "no name", "no food key"])
def test_without_a_named_pet_or_a_food_key_there_is_no_goal(prof):
    b = Utility(Config(), registry(prof), prof, combat_style(), off(), 1, None)
    assert b.feed is None and "feed" not in b.tiers.by_name


def registry(prof):
    f = F.base(Config())
    F.add_profile(f, prof)
    return f


def test_the_brain_has_the_goal_beside_the_body_and_an_edit_takes_it_away():
    prof = fed_character()
    b = Utility(Config(), registry(prof), prof, combat_style(), off(), 1, None)
    assert b.feed.background and b.tiers.by_name["feed"] is b.feed and CAT in b.describe()
    b.set_profile(fed_character(pet=None))
    assert b.feed.look_from is None
    b.set_profile(prof)
    assert b.feed.look_from is not None


# ---- the hand, the hunt's body --------------------------------------------------------------------------------------
def test_the_motor_presses_the_foods_key_as_a_potions():
    prof = fed_character()
    roles = G.roles_of(prof)
    assert roles["pet"] == FOOD and G.family("pet") == "pot"
    r = Rig(roles=roles)
    assert not r.m.play(G.Tap("pet")).refused
    r.run(2.0)
    assert len(r.downs(FOOD)) == 1 and r.m.held() == set()


def test_the_foods_key_comes_up_when_the_motor_lets_go_of_everything():
    r = Rig(roles=G.roles_of(fed_character()))
    h = r.m.play(G.Tap("pet"))
    r.run(h.first + 0.005)
    assert r.m.held() == {FOOD}
    r.m.release_all()
    r.run(2.0)
    assert r.m.held() == set() and len(r.downs(FOOD)) == len(r.ups(FOOD)) == 1


def test_a_food_eaten_is_no_potion_the_pet_drank():
    prof = fed_character()
    prof = dataclasses.replace(prof, pet=dataclasses.replace(prof.pet, drinks=("hp", "mp")))
    w = PetSlots(prof, registry(prof))
    slot = lambda n: {FOOD: SimpleNamespace(kind="item", id=2120000, amount=n)}             # noqa: E731
    assert w.on
    w.update(0.0, slot(20), [])
    assert w.update(10.0, slot(19), []) == []                          # (by the user's own hand: no key of ours)


def body(brain, per, say):
    b = object.__new__(hunt_utility.HuntBody)
    b.brain, b.perceiver, b.say = brain, per, say
    return b


@pytest.mark.parametrize("pet, sad", [([["hungry_0", 30, 10, True]], True), ([["hungry_0", 300, 10, False]], False), ([["stand0_0", 30, 10, True]], False),
                                      ([], False), (None, False)])
def test_the_hunts_body_hands_the_look_to_the_goal_and_the_goals_wish_to_the_perceiver(pet, sad):
    saw = []
    feed = SimpleNamespace(saw=saw.append, look_from=12.5)
    per = SimpleNamespace(facts=SimpleNamespace(pet=pet), pet_from=None)
    body(SimpleNamespace(feed=feed), per, print)._pet(7.0)
    assert saw == ([7.0] if sad else []) and per.pet_from == 12.5
    body(SimpleNamespace(feed=None), per, print)._pet(8.0)             # a character with no pet: nothing is looked for
    assert per.pet_from == 12.5 and len(saw) == sad
