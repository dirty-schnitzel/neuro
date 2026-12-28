"""A RUN OF THE BOT IN THE SIMULATOR IN ONE CALL, for the gates' tools and the tests (PLAN-simulator step 11). Here and not in neuro/sim, which knows no character and no map by name.

    r = hunt("the reference", 10003061, seed=3, marks=two_marks(10003061), drops=60.0).run(600.0)          -> run.Run
    r = one_floor("JenkinsJob2", seed=3).run(600.0);  r.report()                                            Combat's references: touches a kill on one floor

CHARACTERS  the four of the plans' gates by their short names; any other name is a profile's. THE FINAL STATE (PLAN-motor E7): the reference's character at the caps, Speed 140 and Jump 120 with Haste.
ONE FLOOR   Combat alone: Perion Street Corner's long floor marked, its spawn points the only ones of the map and every one's mob back at every round. Not the game's: nothing to compare with a hunt,
            and nothing that a run's settings can say (`OneFloor`)."""
import copy
import functools
from collections import Counter
from dataclasses import replace

import numpy as np

from neuro.brain.utility.mover import Ways
from neuro.brain.utility.places import Places
from neuro.config import Config
from neuro.nav.body import Motion
from neuro.profile import JUMP_CAP, SPEED_CAP
from neuro.sim.run import Run
from neuro.sim.settings import Character, Drops, Player, Settings
from neuro.sim.sheet import Sheet
from neuro.sim.world import WALK, World, map_of

BOTH = ("Haste", "Claw Booster")
REFERENCE = "recorded/Beeperz-2026-12-10"
CAPS = {"incSpeed": SPEED_CAP, "incJump": JUMP_CAP}
NEAR_S = 8.0                                    # `two_marks`: at most this far apart
PERION, LONG_FLOOR = 10004040, 54


@functools.lru_cache(1)
def final_state() -> Character:
    """The reference with boots that bring his Speed and Jump to the caps while Haste runs."""
    s = Sheet(REFERENCE, None, BOTH)
    reg, worn = s._registry(BOTH), [n for n, _ in s.base.gear]
    more = {"incSpeed": CAPS["incSpeed"] - int(reg["us.speed"]), "incJump": CAPS["incJump"] - int(reg["us.jump"])}
    boots = next(n for n in worn if "Boots" in n)
    return Character(REFERENCE, {"gear": {"worn": [{"name": n, **more} if n == boots else n for n in worn]}}, list(BOTH))


def final_profile():
    """... as a profile (neuro/profile.py)."""
    c = final_state()
    return Sheet(c.profile, c.changes, c.buffs).prof


CHARACTERS = {"Neuralz": lambda: Character("Neuralz"), "JenkinsJob2": lambda: Character("recorded/JenkinsJob2-2026-12-10"),
              "the reference": lambda: Character(REFERENCE, buffs=list(BOTH)), "the final state": final_state}


def character(who) -> Character:
    return who if isinstance(who, Character) else replace(CHARACTERS[who]()) if who in CHARACTERS else Character(who)


@functools.lru_cache(None)
def two_marks(map_id: int, reach: float = 250.0) -> frozenset:
    """Platform mode's marks for the gate: of the grounds a reach long and more with spawn points and at most NEAR_S apart each way, middle to middle, the two with the most points - by the map's
    own geometry."""
    p = Places(map_of(map_id).graph, Config().utility)
    p.cut(reach)
    n = Counter(p.ground_of(int(x)) for x in p.g.spawn_node)
    big = [k for k, g in enumerate(p.grounds) if n[k] and g.length >= reach]
    ways, mid = Ways(p, Motion(125.0, 125.0, 555.0, 2000.0), Config()), {}
    for k in big:
        x = (p.grounds[k].lo + p.grounds[k].hi) / 2
        mid[k] = min(np.flatnonzero(p.ground[p.point_place] == k), key=lambda i: abs(p.px[i] - x))
    secs = {a: ways.secs(int(p.point_node[mid[a]]), float(p.px[mid[a]])) for a in big}
    a, b = max(((a, b) for a in big for b in big if a < b and max(secs[a][mid[b]], secs[b][mid[a]]) <= NEAR_S), key=lambda ab: (n[ab[0]] + n[ab[1]], ab))
    return frozenset({p.grounds[a].nodes[0], p.grounds[b].nodes[0]})


def settings(who, map_id: int, seed: int = 1, marks=None, drops: float | None = None, fill: int | None = None, start: int | None = None, live_buffs: bool = False, **options) -> Settings:
    """`marks`: the floors of platform mode; `drops`: every so many seconds the floor is taken away under us (on a marked ground, or on any); `start`: the floor we start on, None: the (marked) one
    with the most spawn points; `live_buffs`: he casts them himself; `options`: players/brain.py's."""
    c, g = character(who), map_of(map_id).graph
    floors = None
    if marks is not None:
        options["marks"] = sorted(marks)
        if start is None:
            start = Counter(int(n) for n in g.spawn_node if int(n) in marks).most_common(1)[0][0]
        if drops is not None:
            p = Places(g, Config().utility)
            p.cut(Sheet(c.profile, c.changes, c.buffs).reach)
            floors = sorted({int(n) for m in marks for n in p.grounds[p.ground_of(m)].nodes})
    if live_buffs:
        c, options["buffs"] = replace(c, buffs=[]), True
    return Settings(map_id, c, fill=fill, start=start, seed=seed, drops=Drops(drops, floors), player=Player("brain", options))


def hunt(who, map_id: int, **kw) -> Run:
    return Run(settings(who, map_id, **kw))


class OneFloor(World):
    """The map with the spawn points of the floor we start on alone."""

    def reset(self, seed: int) -> World:
        self.map = copy.copy(self.map)
        self.map.points = [p for p in self.map.points if p[3] == self.start]
        self.fill = len(self.map.points)
        return super().reset(seed)


class Others(World):
    """ANOTHER HUNTER OFF THE MARKS, for platform mode's tests: a full map alone gives no births. So many mobs a minute die by a hand that is not ours, off the marked floors and out of our picture.
    (No rule of the game's, and nothing of it counts as ours.)"""
    a_minute, home, view, theirs = 0.0, None, None, None

    def _others(self, t: float) -> None:
        r = self.theirs
        self._later(t + r.uniform(0.5, 1.5) * 60.0 / self.a_minute, self._others)
        (x0, y0, x1, y1), _ = self.view()
        far = [m for m in self.mobs.values() if m.phase == WALK and not self.home(m.node) and not (x0 <= self.x(m, t) < x1 and y0 <= self.y(m, t) < y1)]
        if far:
            gains, self._gains = self._gains, lambda t, exp: None
            self._kill(r.choice(far), t, 0)
            self._gains = gains
            self.events.pop()


def with_others(s: Settings, a_minute: float, world=Others) -> Run:
    r = Run(s, world(s))
    w = r.world
    w.a_minute, w.home, w.view, w.theirs = a_minute, r.brain.combat.where.home, r.picture, w.luck.of("others", "kills")
    w._others(0.0)
    return r


def one_floor(who, seed: int = 1, world=OneFloor, **options) -> Run:
    """`world`: a class of its own (a test's). The brain is not told the picture's edges: without them it goes nowhere, so what plays is Combat."""
    s = settings(who, PERION, seed=seed, marks={LONG_FLOOR}, **options)
    r = Run(s, world(s))
    step = r.brain.step
    r.brain.step = lambda t, us, mobs, keys, news, until, expect, view: step(t, us, mobs, keys, news, until, expect)
    return r


__all__ = ["CHARACTERS", "character", "final_profile", "final_state", "two_marks", "settings", "hunt", "OneFloor", "one_floor", "Others", "with_others"]
