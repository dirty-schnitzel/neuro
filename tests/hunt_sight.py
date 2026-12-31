"""The Perceiver's stand-in for the tests that play the real hunt loop of this PC (runtime/hunt_utility.py: the real brain, the real Motor and its thread): what the loop
reads of a Perceiver - the registry with the character's facts, the tracker's parts, us. No game, no GPU, no map. Used by test_hunt_utility.py (`Sight` alone) and by
the tests of the programs around the loop: test_runner.py's `FakeSight`."""
import time
from types import SimpleNamespace

from neuro import profile
from neuro.perception.perceiver import Observation
from neuro.track import facts as F

CHARACTER = "JenkinsJob2"
HP_KEY = profile.load(CHARACTER).roles()["hp_potion"]


class Sight:
    """The Perceiver's stand-in: the registry with the character's facts, us (the HUD's HP by `script`, a potion's
    +`heal` `lag` s after each key-down of the profile's HP key that the Motor says it sent), no mobs."""
    script = staticmethod(lambda t: 510)            # the HP the game would show with no potion, by time
    lost = staticmethod(lambda n: False)
    left = 20                                       # HP potions on the key
    heal, lag = 60, 0.25
    dead_at = None                                  # the tracker's shadow stops at this tick
    mobs = ()                                       # the tracker's mob records

    def __init__(self, cfg, self_tag, kit, lie_detector=None, locator=None):
        self.lie, self.n, self.parts, self.facts = lie_detector, 0, {}, None
        self.registry = F.base(cfg)
        prof = profile.load(CHARACTER)
        F.add_profile(self.registry, prof)
        self.profile_watch = SimpleNamespace(profile=prof)
        self.mob_tracker = SimpleNamespace(records=list(type(self).mobs))
        for m in type(self).mobs:
            self.registry.put(f"mob.{m.kind}.body_box", [-30, -40, 30, 0], "px around the feet", "test")
        self.us = SimpleNamespace(state=self.state)
        self.our_events, self.buffs, self.shadow_error = [], None, None
        self.downs, self.keys, self.t, self.next = [], [], 0.0, 0.0
        Sight.last = self

    def state(self):
        hp = type(self).script(self.t) + type(self).heal * sum(1 for d in self.downs if self.t - d >= type(self).lag)
        left = max(0, type(self).left - len(self.downs))
        return {"x": 100.0, "y": 50.0, "seen": True, "place": "stand", "node": 1, "from_node": 1, "facing": 1,
                "act": "stand", "hp": [max(0, min(510, hp)), 510], "mp": [300, 414], "exp": 1000,
                "slots": {HP_KEY: {"kind": "item" if left else "empty", "id": 2000000 if left else None,
                                   "amount": left or None}}}

    def observe(self, frame, t, cursor=None, keys=None):
        while time.perf_counter() < self.next:       # ~200 ticks a second (time.sleep is patched away in these tests)
            pass
        self.next = time.perf_counter() + 0.005
        self.n, self.t = self.n + 1, t
        self.keys += keys or []
        self.downs += [k["t"] for k in keys or [] if k["down"] and k["key"] == HP_KEY]
        if type(self).dead_at is not None and self.n >= type(self).dead_at:
            self.mob_tracker, self.shadow_error = None, "t 1.00: KeyError: 'x'"
        found = not type(self).lost(self.n)
        return Observation(t=t, me=(683.0, 400.0), lie_detector=False,
                           scene_cam=(0.0, 0.0) if found else None, cam=(0.0, 0.0) if found else None,
                           exp_points=1000)
