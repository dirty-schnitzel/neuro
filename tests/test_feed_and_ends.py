"""WHERE STEP 5b AND STEP 5c MEET (PLAN-utility): the pet's food (brain/utility/feed.py) at the hunt's ends (brain/utility/rest.py, runtime/hunt_utility.py). An end that has begun gives no food
and looks for no pet: a safe end, on its way and in its wait; the limit's last rest; a Lie Detector from its first look; the siren on the spot; the exit. A food on its way at that moment is
taken back or comes up, and is not given twice. No food left is no reason for an end; a brain set afresh keeps what the feeding knows. No game, no GPU."""
import dataclasses
import time
from types import SimpleNamespace

import pytest

import neuro.runtime.runner as runner
from neuro import profile
from neuro.brain.utility import Utility
from neuro.brain.utility.tiers import Tap
from neuro.config import Config
from neuro.motor import gestures as G
from neuro.perception.facts import FrameFacts
from neuro.runtime import hunt_utility
from neuro.runtime.door import Door
from test_hunt_limit import cfg_with, game, log  # noqa: F401 (a fixture)
from test_hunt_safe import WHY, end  # noqa: F401 (a fixture)
from test_hunt_utility import CHARACTER, _keys, _run, hunting  # noqa: F401 (a fixture)
from test_motor_gestures import Rig as Hand
from test_utility import on
from test_utility_feed import FOOD, fed_character
from test_utility_rest import Rig, Stand

CFG = Config().utility
MOB = [(1, 1, 700)]                         # in our box: no lull
SAD = [["hungry_0", 30, 10, True]]


Stand.step = lambda self, s, hands: None      # (what the Door asks of a way)
Stand.stop = lambda self, hands: None


class Fed(Rig):
    """The Rest goal's small map with a pet to feed; a food is eaten `lag` s after its key, which goes down with the tap (`hands`: a real Motor behind the real Door, on this clock)."""

    def __init__(self, foods=20, hands=False, lag=0.4, **kw):
        prof = fed_character()
        super().__init__(who=prof, **kw)
        self.foods, self.lag, self.due, self.sent = foods, lag, [], []
        self.hand = Hand(roles=G.roles_of(prof), period=0.05) if hands else None
        self.door = Door(self.hand.m, self.b.style, self.b.hz, self.cfg.utility, self.g) if hands else None
        self.n_ev = 0

    def tick(self, n=1, keys=(), dt=0.05, pots=41, **kw):
        for _ in range(n):
            t = self.t + dt
            if self.hand is not None:
                self.hand.run(t)
                new, self.n_ev = self.hand.events[self.n_ev:], len(self.hand.events)
                self.sent = [{"t": a, "key": k, "down": d == "down"} for a, k, d in new]
                self.hand.m.tick(t)
            for k in self.sent:
                if k["down"] and k["key"] == FOOD:
                    self.due.append(k["t"] + self.lag)
            self.foods, self.due = self.foods - sum(d <= t for d in self.due), [d for d in self.due if d > t]
            slots = {i.key: {"kind": "item" if pots else "empty", "id": 1 if pots else None, "amount": pots or None} for i in self.b.look.profile.items}
            slots[FOOD] = {"kind": "item" if self.foods else "empty", "id": 1 if self.foods else None, "amount": self.foods or None}
            sent, self.sent = self.sent, []
            super().tick(dt=dt, keys=[*keys, *sent], slots=slots, **kw)
            if self.door is not None:
                self.door.see(self.b.situation)
                self.door.do(self.acts, self.b.situation)
            else:
                self.sent = [{"t": self.t + 0.01, "key": FOOD, "down": True} for a in self.acts if isinstance(a, Tap) and a.role == "pet"]
        return self

    def sad(self):
        self.b.feed.saw(self.t)
        return self

    @property
    def given(self):
        """When a food was asked for."""
        return [t for t, a in self.keys if isinstance(a, Tap) and a.role == "pet"]

    def ends(self, how, **kw):
        """That end begins at the next look."""
        if how == "safe":
            self.c.stop_reason = WHY
        elif how == "limit":
            self.r.limit_at(self.t)
        else:
            assert self.b.flee(8.0)
        self.tick(**kw)
        assert self.r.last
        return self

    def hangs(self, **kw):
        self.go(**kw)
        self.asked[-1].status, self.y = "done", self.asked[-1].pos
        self.on()
        assert self.r.state == "still"
        return self


# ---- the brain ----------------------------------------------------------------------------------------------------------------------
def test_with_no_end_it_is_fed_beside_the_play_and_in_an_ordinary_rests_way():
    r = Fed().tick(n=20).sad().tick(n=600)
    assert len(r.given) == 3 and r.foods == 17 and r.b.ending is None


@pytest.mark.parametrize("how", ["safe", "limit", "lie"])
def test_an_end_gives_no_food_on_the_way_nor_in_its_wait_and_looks_for_no_pet(how):
    r = Fed(hz=on(3)).tick(n=20).sad()
    r.ends(how)
    t = r.t
    r.tick(n=int(CFG.pet_delay_s[1] / 0.05) + 100, mobs=MOB)                       # on the way, past the food's delay
    r.tick(n=100)                                                                   # ... and in a lull
    assert r.given == [] and r.b.feed.look_from is None
    if r.r.state != "still":
        r.hangs()
    r.sad().on(n=100)
    assert [x for x in r.given if x > t] == [] and r.b.feed.look_from is None and r.r.last
    r.b.set_profile(r.b.look.profile)                                               # the character's file read again: still no look
    assert r.sad().on(n=20).given == [] and r.b.feed.look_from is None


@pytest.mark.parametrize("how", ["safe", "limit", "lie"])
def test_the_wait_for_a_lull_that_is_over_gives_no_food_in_an_end_either(how):
    """The feeding that has waited its minutes gives the foods whoever stands there: not in an end."""
    r = Fed().tick(n=20).sad().tick(n=20, mobs=MOB)
    r.b.feed.by = r.b.feed.at = r.t
    r.ends(how, mobs=MOB).tick(n=200, mobs=MOB)
    assert r.given == []


@pytest.mark.parametrize("how", ["safe", "limit", "lie"])
def test_foods_still_owed_when_an_end_begins_stay_owed(how):
    r = Fed().tick(n=20).sad()
    while not r.given:
        r.tick()
    r.ends(how).tick(n=300)
    assert len(r.given) == 1 and r.foods == 19 and any("not fed any more" in x for x in r.log)


@pytest.mark.parametrize("how", ["safe", "lie"])
def test_a_foods_key_that_is_down_when_an_end_begins_comes_up_and_it_is_not_given_twice(how):
    r = Fed(hands=True).tick(n=20).sad()
    for _ in range(400):
        r.tick()
        if FOOD in r.hand.m.held():
            break
    assert r.hand.m.held() == {FOOD}
    r.ends(how).tick(n=200)
    assert FOOD not in r.hand.m.held() and [d for _, k, d in r.hand.events if k == FOOD] == ["down", "up"] and r.foods == 19


@pytest.mark.parametrize("how", ["safe", "lie"])
def test_a_food_handed_to_the_motor_and_not_down_yet_is_taken_back(how):
    r = Fed(hands=True).tick(n=20).sad()
    jump = None
    while not r.given:
        if jump is None and r.b.feed.at - r.t < 0.12:
            jump = r.hand.m.play(G.JumpShot("right", False))                        # (a tap in a flight waits for its place in it)
        r.tick()
    assert not [e for e in r.hand.events if e[1] == FOOD] and r.b.feed.tap.handle is not None
    r.ends(how)
    assert [a["act"] for a in r.b.log["acts"]].count("take_back") == 1
    r.tick(n=200)
    assert not [e for e in r.hand.events if e[1] == FOOD] and r.foods == 20


@pytest.mark.parametrize("foods", [0, 2])
def test_no_pet_food_left_is_no_reason_for_an_end(foods):
    r = Fed(foods=foods).tick(n=20).sad().tick(n=2400)
    assert r.foods == 0 and len(r.given) == foods and any("NO PET FOOD LEFT" in x for x in r.log)
    assert r.stop is None and r.b.ending is None and r.b.reason is None and not r.r.last


def test_no_hp_potion_left_with_pet_food_on_the_bar_is_one():
    r = Fed().tick(n=20)
    r.tick(n=60, pots=0)
    assert r.b.ending == "the last HP potion is used: no HP potion is left" and r.foods == 20


def test_a_brain_set_afresh_keeps_what_the_feeding_knows():
    r = Fed().tick(n=20).sad()
    while len(r.given) < 2:
        r.tick()
    r.b.reset()                                                                     # the second food's count has not fallen yet
    r.tick(n=300)
    assert len(r.given) == 3 and r.foods == 17
    until = r.b.feed.look_from
    assert until > r.t + CFG.pet_sleep_s - 60
    r.b.reset()
    assert r.sad().tick(n=300).b.feed.look_from == until and len(r.given) == 3      # ... and it sleeps on
    r.ends("safe")
    r.b.reset()
    assert r.sad().tick(n=300).b.feed.look_from is None and len(r.given) == 3       # ... and an end stays one


# ---- this PC's loop -------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def pet(monkeypatch, hunting):  # noqa: F811
    """The loop's stand-in Perceiver with a pet that always looks sad: `pet.froms` = (when, from when on the next look is wanted), `pet.lie` = when a Lie Detector is announced."""
    p = SimpleNamespace(froms=[], lie=None, lag=0.4, t0=time.perf_counter())
    base = profile.load(CHARACTER)
    prof = dataclasses.replace(base, pet=dataclasses.replace(base.pet or profile.Pet(True), name="Black Kitty"), items=base.items + (profile.Item("Pet Food", FOOD, "pet"),))
    monkeypatch.setattr(profile, "load", lambda name, *a, **kw: prof)
    monkeypatch.setattr(hunt_utility.pet, "give", lambda *a, **kw: None)

    class Sees(hunting):
        pet_from = None

        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.foods, self.lie_detector = [], SimpleNamespace(is_game=lambda: False)

        def state(self):
            us = super().state()
            us["slots"][FOOD] = {"kind": "item", "id": 1, "amount": 20 - sum(self.t - d >= p.lag for d in self.foods)}
            return us

        def observe(self, frame, t, cursor=None, keys=None):
            p.froms.append((time.perf_counter() - p.t0, self.pet_from))
            obs = super().observe(frame, t, cursor, keys)
            self.foods += [k["t"] for k in keys if k["down"] and k["key"] == FOOD]
            self.facts = FrameFacts(t=t)
            self.facts.pet = SAD
            obs.lie_detector = p.lie is not None and time.perf_counter() - p.t0 >= p.lie
            return obs
    monkeypatch.setattr(hunt_utility, "Perceiver", Sees)
    return p


def quick(at, **kw):
    """The foods due from `at` s after the hunt's first look."""
    return cfg_with(pet_delay_s=(at, at), pet_gap_s=(0.02, 0.02), pet_step_s=0.6, exit_siren_s=(1.2, 1.2), **kw)


def foods(out):
    return [k["t"] for k in _keys(out) if k["key"] == FOOD and k["down"]]


def test_in_the_loop_a_sad_pet_is_fed(tmp_path, monkeypatch, pet, game):  # noqa: F811
    _, kb, out = _run(tmp_path, monkeypatch, 3.0, cfg=quick(0.1), screen=game.screen)
    assert len(foods(out)) == 3 and not kb.held and "is fed 3 foods" in log(out)


def test_in_a_safe_end_its_wait_and_its_exit_no_food_and_no_look_for_the_pet(tmp_path, monkeypatch, pet, game, end):  # noqa: F811
    step, began = Utility.step, []

    def stepped(self, *a, **kw):                # (the fixture's safe end has no reason of the brain's own)
        self.reason = WHY if end.now() >= end.begins else None
        if self.reason and not began:
            began.append(len(pet.froms))
        return step(self, *a, **kw)
    monkeypatch.setattr(Utility, "step", stepped)
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=quick(0.6), screen=game.screen)
    assert "-> the game is exited" in log(out) and game.keys == ["esc", "up", "enter", "enter"] and not kb.held
    assert foods(out) == []
    before, late = pet.froms[began[0] - 1][1], [f for _, f in pet.froms[began[0]:]]
    assert before is not None and len(late) > 20 and set(late) == {None}            # (from the very next look on)


@pytest.mark.parametrize("what", ["an error", "the tracker", "the brain's stop"])
def test_in_the_siren_on_the_spot_and_the_exit_no_food(tmp_path, monkeypatch, pet, game, what):  # noqa: F811
    """The food is with the Motor, its key not down yet, when the end comes."""
    real, asked = hunt_utility.HuntBody.look, []

    def look(body, *a, **kw):
        going = real(body, *a, **kw)
        if not asked and any(isinstance(x, Tap) and x.role == "pet" for x in given):
            asked.append(1)
            assert not foods_down(body)
            if what == "an error":
                raise RuntimeError("a test")
            if what == "the tracker":
                body.perceiver.mob_tracker = None
            else:
                body.brain._stop = lambda *a: "a test: it must stop"
        return going
    given, step = [], Utility.step

    def stepped(self, *a, **kw):
        acts, stop = step(self, *a, **kw)
        given.extend(acts)
        return acts, stop

    def foods_down(body):
        return [k for k in body.owed if k[1] == FOOD]
    monkeypatch.setattr(Utility, "step", stepped)
    monkeypatch.setattr(hunt_utility.HuntBody, "look", look)
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=quick(0.3), screen=game.screen)
    assert asked and "the siren for" in log(out) and game.keys == ["esc", "up", "enter", "enter"] and foods(out) == [] and not kb.held


def test_at_a_lie_detector_no_food_from_its_first_look(tmp_path, monkeypatch, pet, game):  # noqa: F811
    pet.lie = 0.5
    monkeypatch.setattr(Utility, "flee", lambda b, secs: setattr(b, "fleeing", secs) or True)
    monkeypatch.setattr(Utility, "still", property(lambda b: False))
    rest = SimpleNamespace(flee_s=0.0, last=True, name="rest", limit_at=lambda t: None, planned=None, wants_icon=False, state="way", hanging=False)
    init = Utility.__init__

    def made(self, *a, **kw):
        init(self, *a, **kw)
        self.rest = None
    step = Utility.step

    def stepped(self, *a, **kw):
        if self.fleeing is not None and self.rest is None:
            self.rest = SimpleNamespace(**vars(rest))
        return step(self, *a, **kw)
    monkeypatch.setattr(Utility, "__init__", made)
    monkeypatch.setattr(Utility, "step", stepped)
    monkeypatch.setattr(runner, "_on_lie", lambda rig, say, what: None)
    _, kb, out = _run(tmp_path, monkeypatch, 20.0, cfg=quick(0.6, lie_go_s=(1.5, 1.5)), screen=game.screen)
    assert "STOPPED: lie detector" in log(out) and "its seconds are over" in log(out) and foods(out) == [] and game.keys == [] and not kb.held
    late = [f for t, f in pet.froms if t >= pet.lie + 0.3]
    assert len(late) > 20 and set(late) == {None}


# ---- the card's looks after the end ---------------------------------------------------------------------------------------------------
def test_the_looks_after_a_card_hunts_end_look_for_no_pet(tmp_path, monkeypatch):
    from test_card_hunt import hunt_ticks, in_hunt, serve
    seen = []

    def act(c, k):
        per = c.hunts[-1].per
        if k == 1:
            real = per.observe
            per.observe = lambda *a, **kw: (seen.append((c.hunts[-1].status, per.pet_from)), real(*a, **kw))[1]
        if k <= 20:
            per.pet_from = 5.0
        if k == 20:
            c.hands.keys.inject("f8")
    serve(tmp_path, monkeypatch, in_hunt(act), seconds=2.0)
    after = [f for status, f in seen if status is not None]
    assert hunt_ticks(tmp_path)[1][-1]["mode"] == "AFTER" and len(after) > 3 and set(after) == {None}
