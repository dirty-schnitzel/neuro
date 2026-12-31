"""THE WORLD: a map, us, its mobs and the game's rules, on a clock of its own. No picture, no brain, no records: it tells events (events.py) and answers what is where.

    w = World(Settings(map=10001011, character=Character("Neuralz"), fill=13, seed=3))
    w.key(t, "attack", True)        a key of ours at t: the world goes on to t first. Roles, never keys: left right up down jump attack hp mp mp:2 buff:<name> hide
    w.run(until)                    on to a time
    w.state()                       what is where at that time (State)
    w.events                        everything that happened, in order; the reader may clear the list
    w.reset(seed)                   the same settings from the start again

HOW IT RUNS
  the grid   every `step` (1/60 s): our body goes on, a mob that follows us turns, a held attack key casts off a rope. Everything else - a cast, a star's
             arrival, a potion, a buff's begin and end, a round - is at its own moment (`_later`).
  a throw    its key acts `lag` after the hand (us.takeoff_lag_s): then it is given its mob, and its stars fly.
  a touch    looked for every rules.CONTACT_S while a mob is near, whatever the grid: a graze is shorter than a step of it.
  our body   neuro/nav/body.py as it is.
  a mob      A PLACE IS A FORMULA OF ITS PRESENT LEG (where, since when, how fast, until when): `x(m, t)` is asked when somebody needs it.
  a buff     what we are with it comes from the character's sheet; the world keeps until when it runs.
SAME SEED, SAME SETTINGS, SAME KEYS: THE SAME RUN, to the last event, however often it is read: the world itself only ever moves at the grid, its own moments (the looks for a touch among them) and our keys. What is
read between them is answered by a copy of our body (`body_now`), and each thing that draws has a stream of its own (luck.py).
OUR ATTACK is a kind of shot: which mob (`_take`), when it arrives (rules.star_lands), what it does (`_star`). A claw's punch is the other one there is (`_in_reach`, `_punch`).

What a star and a touch do is the character's sheet's, calculated (PLAN-simulator step 4). Each rule names its section of docs/game_rules.md, which has its source."""
import bisect
import functools
import heapq
import itertools
import json
import math
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import numpy as np

from ..nav.body import AIR, ROPE, STAND, Body, KeyLog, Motion, Terrain
from ..track.graph import Graph
from . import events as E
from . import rules as R
from .luck import Luck
from .settings import Settings
from .sheet import DATA, Now, Sheet

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "mcw"
INF = math.inf
EPS = 1e-9                              # s: two moments this near are one
WALK, HOP, FLY, SLIDE, HELD, COME, DYING = range(7)            # what a mob does (`Mob.phase`)
DOES = {WALK: "stand", HOP: "hop", FLY: "fly", SLIDE: "hit", HELD: "hit", COME: "walk", DYING: "die"}      # ... as it is told (a WALK that moves: "walk")
WALKS_PX_S = 20.0                       # px/s: our feet faster than this with a walk key down: we walk
PLACE = {STAND: "stand", AIR: "air", ROPE: "rope"}
KNOCK = R.KNOCK_PX / R.KNOCK_S          # px/s
END_PX = 1e-6                           # a walk that ends this near its floor's end ends there: the lengths are multiples of 0.1 s, so one out and back is common
SLACK_PX = 24.0                         # `_touches`: no touch is foretold nearer than this
RISE = 900.0                            # px/s: faster than this our heights do not close in (config Body.fall_cap 670, walks on slopes) ...
#                                         ... and a hop's own speed more where mobs hop


class Fell(RuntimeError):
    """Our body left the map downward: a fault of the map's geometry or of the body."""


# ---- what does not change in a run ------------------------------------------------------------------------------------------
PICTURE = {"die": "die1", "hit": "hit1", "hop": "jump", "walk": "move", "fly": "fly"}         # what a mob does (`Mob.does`) -> the client's animation of it


def picture(ends: dict, does: str, began: float, born: float, i: int, t: float) -> tuple:
    """Which picture a mob stands in at t: (the animation, its number). `ends`: animation -> when each of its pictures ends, s from its beginning; it goes round. `i`: the mob's id (a
    standing mob of a full map is not at its first picture)."""
    a = PICTURE.get(does, "stand")
    a = a if a in ends else next(b for b in ("stand", "move", "fly") if b in ends)
    e, u = ends[a], t - began + (i * 0.37 % 1.0 if began == born else 0.0)
    return a, min(bisect.bisect_right(e, u % e[-1]), len(e) - 1)


class Kind:
    """A kind of mob on this map, with the settings' factors."""
    __slots__ = ("id", "v", "box", "left", "top", "right", "flies", "hops", "exp", "damage_x", "hp_x", "pushed", "lies_s", "ends", "bodies")

    def __init__(self, i: int, m: dict, f, hop: bool):
        info, frames = m.get("info") or {}, m.get("frames") or {}
        first = (frames.get("stand") or frames.get("move") or frames.get("fly") or [{}])[0]
        (left, top), (right, _) = first.get("lt") or (-30, -50), first.get("rb") or (30, 0)
        self.id, self.flies = i, bool(frames.get("fly"))
        self.hops = hop and bool(frames.get("jump")) and not self.flies
        self.left, self.top, self.right = self.box = float(left), float(top), float(right)      # its body round its feet
        self.v, self.hp_x = R.mob_speed(info, self.flies) * f.speed if self.flies or frames.get("move") else 0.0, f.hp          # (C2: one with no picture of walking stands)
        self.exp, self.damage_x = round(int(info.get("exp") or 0) * f.exp), f.damage
        self.pushed = int(info.get("pushed") or 0)      # D1: a hit of less does not throw it back
        self.ends, self.bodies = {}, {}                 # animation -> when its pictures end, and the body in each: (left, top, right, bottom) round its feet when it looks left
        for a in ("stand", "move", "fly", "jump", "hit1"):
            if frames.get(a):
                self.ends[a] = list(itertools.accumulate(int(q.get("delay") or 100) / 1000 for q in frames[a]))
                self.bodies[a] = [(*map(float, q["lt"]), *map(float, q["rb"])) if q.get("lt") and q.get("rb") else (*self.box, 0.0) for q in frames[a]]
        self.lies_s = sum(int(q.get("delay") or 0) for q in frames.get("die1") or [{"delay": 500}]) / 1000      # D4: its body is there as long as it dies


class Map:
    """The client's map file as the world needs it; the same for every run on it."""

    def __init__(self, map_id: int):
        m = json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8"))
        g = self.graph = Graph(m, edges=False)
        self.terrain = Terrain(g)
        floors = self.terrain.floors
        self.points = [(float(x), float(y), int(k), int(n)) for x, y, k, n in zip(g.spawn_x, g.spawn_y, g.spawn_kind, g.spawn_node) if int(n) in floors]
        self.timed = {i: s for i, s in enumerate(int(s) for s, n in zip(g.spawn_time, g.spawn_node) if int(n) in floors) if s}      # point -> its own seconds; under 0: once only
        fh = m["footholds"]
        fh = list(fh.values()) if isinstance(fh, dict) else fh
        g.bounds = g.bounds or R.edges(fh)
        self.capacity = R.capacity(fh, float(m.get("mobRate") or 1.0))
        n = Counter(int(n) for n in g.spawn_node)
        self.start = n.most_common(1)[0][0] if n else max(floors, key=lambda i: floors[i].right - floors[i].left)
        self.files = {k: json.loads((ASSETS / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8")) for k in {p[2] for p in self.points}}
        self.ground = {i: (np.array(f.xs, float), np.array(f.ys, float)) for i, f in floors.items()}
        self.joints = R.one_way({int(i): f for i, f in m["footholds"].items()} if isinstance(m["footholds"], dict) else {int(f["id"]): f for f in fh}, g.chains)          # C3
        self.grounds = np.array([(a, c, b, d) for f in floors.values() for a, b, c, d in zip(f.xs, f.xs[1:], f.ys, f.ys[1:]) if b > a], float).reshape(-1, 4).T         # every stretch of every floor: x1, y1, x2, y2


map_of = functools.lru_cache(16)(Map)
sheet_of = functools.lru_cache(16)(lambda name, buffs: Sheet(name, None, buffs))


@functools.lru_cache(None)
def _legs() -> dict:
    """The mobs' own rhythm, measured (data/mob_legs.json): how long they walk and stand (rules.drawn_length), what follows."""
    d = json.loads((DATA / "mob_legs.json").read_text(encoding="utf-8"))
    return {**{k: ([-v for v in d[k][1]], d[k][0]) for k in ("walk", "stand")}, "stand after a walk": d["stand after a walk"], "stand at an edge": d["stand at an edge"]}


class Mob:
    """x, since: where its present leg began; v: its speed on it (px/s, + = right); until: when it ends; phase: what it does.
    way: its walk's direction (None: it has not decided yet), walk_until: how long the walk lasts, also past a floor's end or a hit; heading: the way it went before it was hit, 0: it stood;
    hop_at: when it hops next.
    point: the spawn point with a time of its own it is from. follows: we hit it, it comes at us (`_follow`); turn_at: when it must look where we are; towards: it walked to our side when it last looked; may_turn: from when on it may turn after us
    (None: it has not set out yet); back: until when it goes back from its floor's end, 0: it does not; left: since when we are off its floor (None: we are on it), gives_up: after how long it gives up then.
    hp: what it has left of hp_max (under 0: it falls at its cast's last star), due: what the stars in the air will take, was: before the last cast that hit it, struck: the casts that hit it,
    by: the last of them, thrown: that one has thrown it back. tells: what its HP meter will show and since when, a cast each (`_tell`). spared: from when on it touches nobody, our stars being about to kill it (`_due`).
    ends: when its present leg ends, if that is beyond a one-way joint of its floors (`_till`: `until` is then the joint's moment), else None; wide: it has just come over one, and lo .. hi reach back to there.
    up: px over its floor where it was hit in a hop, fell: when it was let go from there. solid: when it has faded in. does, began, facing: what is told of it (`_note`)."""
    __slots__ = ("id", "kind", "point", "node", "floor", "lo", "hi", "wide", "x", "since", "v", "until", "ends", "phase", "way", "walk_until", "heading", "follows", "turn_at", "towards", "may_turn", "back", "left", "gives_up",
                 "hp", "hp_max", "due", "was", "struck", "by", "thrown", "tells", "spared", "drift", "home_y", "still_y", "up", "fell", "born", "solid", "hit_at", "died", "walks", "hopping", "hop_at", "stars", "comes", "does", "began", "facing")


# ---- what is read -----------------------------------------------------------------------------------------------------------
class Us(NamedTuple):
    x: float
    y: float
    vx: float
    vy: float
    place: str                          # "stand", "air", "rope"
    node: int                           # what we stand on (its id) or hang on (-1 - the rope's number); 0 in the air
    floor: int                          # the floor stood on last
    facing: int
    hp: int
    hp_max: int
    mp: int
    mp_max: int
    exp: int
    action: str                         # "throw" or a buff's name: what the body did last ...
    action_from: float                  # ... and from when to when it held us
    action_until: float
    buffs: dict                         # name -> until when it runs (inf: always)
    potions: dict                       # "hp", "mp", "mp:2" ... (the potion keys) -> how many are left
    does: str                           # "stand", "walk", "prone", "air", "rope" ...
    since: float                        # ... since when
    hurt_at: float                      # the last hit on us; -inf: none
    ready: dict                         # a buff in its cooldown -> when that is over
    dead: float                         # since when we lie there; inf: we live
    stars: int | None                   # how many are left; None: they never end (how many he carries is not said)
    level: int
    into: int                           # his EXP into this level


class MobNow(NamedTuple):
    id: int
    kind: int
    x: float
    y: float
    node: int                           # its floor
    v: float                            # px/s sideways, + = right
    state: str                          # "live", "hit", "dying"
    up: float                           # px over its floor (a hop)
    hp: int                             # what it has left, of ...
    hp_max: int
    was: int                            # its HP before the last cast that hit it
    born: float
    hit_at: float                       # its last hit; -inf: none
    died: float                         # inf: it lives
    does: str                           # "stand", "walk", "fly", "hop", "hit", "die" ...
    since: float                        # ... since when: a walk's turns do not begin it anew
    facing: int                         # the way it looks: the way it last walked (-1 until it has: as the client stores its pictures)
    meter: int | None = None            # the HP its meter shows (F2: a whole cast at once, and not at its star); None: it has none yet
    meter_at: float = -INF              # ... since when


class State(NamedTuple):
    t: float
    us: Us
    mobs: list


class Ours(Body):
    """Our body in the game: nav/body.py's, and what the footage shows beyond it. (The bot's own model of its body stays nav/body.py: where the two part, a move of the bot can go wrong.)"""
    __slots__ = ()

    def _air(self, h: float) -> float:
        way = self._side(self.held)
        if way and way != self.wall and -R.AIR_PX_S < self.vx < R.AIR_PX_S:             # (A4: a flight with speed is not steered; nor one into the wall it is at)
            self.vx = way * R.AIR_PX_S
        return super()._air(h)

    def clone(self, log=None) -> "Ours":
        q = super().clone(log)
        q.__class__ = Ours
        return q


# ---- the world --------------------------------------------------------------------------------------------------------------
class World:
    FADES_S, UNDER_PX, KEY_STEP_S, DROP_LATE_S, BODY = R.FADES_S, R.UNDER_PX, R.KEY_STEP_S, R.DROP_LATE_S, Ours             # (a tape of recorded keys, players/tape.py, has its own step)

    def __init__(self, settings: Settings, luck=Luck, sheet: Sheet | None = None):
        """`luck`: what makes the streams of a seed (luck.Luck, or a stand-in with its `of`). `sheet`: the character ready made (players/tape.py, exam.py), instead of the settings'."""
        s, c = settings, settings.character
        self.settings, self._make_luck, self.step = s, luck, s.step
        self.map = m = map_of(s.map)
        self._own = sheet is None                       # (a character given ready made stays as he is)
        self.first = sheet or self._sheet()             # who he is at the start
        self.kinds = {k: self._kind(k, f) for k, f in m.files.items()}
        self.timed = self._timed()
        self.fill = s.fill if s.fill is not None else round(m.capacity * s.spawning.capacity)
        self.start = m.start if s.start is None else s.start
        if self.start not in m.terrain.floors:
            raise ValueError(f"start = {self.start}: no floor of map {s.map}")
        self.lag = self.first.key_lag if s.delays.hand is None else s.delays.hand
        self._rise = RISE + (R.HOP_PX_S if any(k.hops for k in self.kinds.values()) else 0.0)
        self.legs, self.joints, self.crossed = _legs(), self._joints(), 0
        self.reset(s.seed)

    def _kind(self, k: int, file: dict) -> Kind:
        return Kind(k, file, self.settings.mobs.of(k), self.settings.mobs.hop)

    def _timed(self) -> dict:
        return self.map.timed

    def _joints(self) -> dict:
        return self.map.joints

    def reset(self, seed: int) -> "World":
        self.seed, self.luck = seed, self._make_luck(seed)
        self._points_luck, self._wait_luck, self._touch_luck, self._buff_luck, self._stars_luck, self._meter_luck, self._mp_luck, self._pet_luck = (self.luck.of(k) for k in ("points", "wait", "touch", "buff", "stars", "meter", "mp", "pet"))
        self.t = self._t = 0.0                          # `t`: run to; `_t`: the last moment the world itself moved at
        self._grid, self._looked, self._todo, self._n = 0, 0, [], 0
        self.log, self.events = KeyLog(), []
        self.sheet, self.level, self.into = self.first, self.first.stats.level, self.settings.character.exp           # `into`: the EXP he has into his level
        self.running: dict = {}                         # buff -> until when (Dark Sight, while it hides us: for ever)
        self.hidden, self._hiding = False, False        # Dark Sight: on; its key pressed
        self._ready: dict = {}                          # buff -> when its cooldown is over
        self._renew()
        self.body = b = self.BODY(self.map.terrain, self.log, self._motion, self.lag)
        f = self.map.terrain.floors[self.start]
        x = (f.left + f.right) / 2
        b.put(STAND, x, f.y(x), node=self.start)
        self._copy, self._flight = None, ""
        self.node, self.down, self.facing = self.start, set(), 1
        self.action, self.action_from, self.swing_until, self._takeoff_at, self._jumps_at = "", -INF, -INF, -INF, -INF
        self.hp_max, self.mp_max, self.exp = self.sheet.hp, self.sheet.mp, 0
        self.hp, self.mp, self.potions = self.hp_max, self.mp_max, {role: q.many for role, q in self.sheet.potions.items()}
        self.fed = {use: q.many for use, q in self.sheet.pet.items()}           # what the pet has left of its own (one it shares with a key of his: `potions`)
        self.stack, self.thrown = 0, 0                  # which stack of stars, and how many of it are gone
        self.safe_until, self._near_at = 0.0, 0.0
        self._does, self._since, self.hurt_at, self.dead, self._hands = "stand", 0.0, -INF, INF, []
        self._died = -INF                               # his last death (`dead`: only while he lies there): nothing he began before it gives or takes anything of him after it (I)
        self.passed: list = []                          # the casts that found nobody but a mob the stars in the air will kill
        self.mobs: dict = {}
        self.live, self._next_id, self._casts = 0, 1, 0
        self._comers, self._come_at, self._ours = [], 0.0, self.start           # the mobs that follow us, when the first of them has to look for us, and the floor we stood on when they did
        self._died_since, self._waiting = 0, False
        self._next_drop = INF if self.settings.drops.seconds is None else self.settings.drops.seconds
        self._still = 0.0                               # since when we stand still and do nothing; None: we do not
        self._recovers()
        self._round(0.0, R.FIRST_LATE_S)
        return self

    # ---- time -----------------------------------------------------------------------------------------------------------
    def _later(self, t: float, what, *a) -> None:
        self._n += 1
        heapq.heappush(self._todo, (t, self._n, what, a))

    def run(self, until: float) -> None:
        todo, end = self._todo, until + EPS
        while True:
            t = (self._grid + 1) * self.step
            due = bool(todo) and todo[0][0] < t
            if due:
                t = todo[0][0]
            soon = self.safe_until if self.safe_until > self._near_at else self._near_at
            if soon < t:                                # a mob can be on us before that: we look for it
                k = max(self._looked + 1, math.ceil(max(soon, self._t) / R.CONTACT_S - 1e-6))
                if k * R.CONTACT_S < t:
                    t = k * R.CONTACT_S
                    if t > end:
                        break
                    self._looked = k
                    if t > self._t:
                        self._move(t)
                    self._touches(t)
                    continue
            if due:
                if t > end:
                    break
                _, _, what, a = heapq.heappop(todo)
                if t > self._t:
                    self._move(t)
                what(self._t, *a)                       # (what is due by now is done now)
                continue
            if t > end:
                break
            self._grid += 1
            self._move(t)
            if self._hands and t >= self._hands[0][0]:
                self._let_go()
            if self._comers and (t >= self._come_at or self.node != self._ours):
                self._come(t)
            if t >= self._next_drop:
                self._drop(t)
            if "attack" in self.down:
                self._cast_held(t)
        if until > self.t:
            self.t = until

    def _move(self, t: float) -> None:
        """Our facing and our body on to t."""
        b = self.body
        if self.down:
            self._face(t)
        flew, vy = b.mode == AIR, b.vy
        if flew:
            self._flight = b.why
        b.run(t)
        self._t, self._copy = t, None
        if b.mode == STAND:
            self.node = b.node
            if flew:
                self.events.append(E.Landing(t, b.node, b.x, b.y, self._flight))
        elif flew and b.mode == AIR and b.vy < vy - 1.0:                        # (only a landing with the jump key still down turns a fall round)
            self.events.append(E.Landing(t, None, b.x, b.y, self._flight))
        self._mark(t)
        if b.y > 5000:
            raise Fell(f"fell out of the map at {t:.2f} s")

    def _face(self, t: float) -> None:
        """At each of the game's steps we face the side of the walk key that is down alone, unless a swing runs (A5)."""
        way = ("right" in self.down) - ("left" in self.down)
        if way and way != self.facing:
            at = math.floor(t / R.KEY_STEP_S + 1e-6) * R.KEY_STEP_S         # (the last one there was)
            if at > self._t + 1e-6 and at >= self.swing_until - 1e-6:
                self.facing = way

    def _mark(self, t: float) -> None:
        does = self._doing(self.body)
        if does != self._does:
            self._does, self._since = does, t
            self._rests(t)

    def _doing(self, b: Body) -> str:
        if b.mode != STAND:
            return PLACE[b.mode]
        if abs(b.vx) > WALKS_PX_S and ("right" in self.down) != ("left" in self.down):
            return "walk"
        return "prone" if "down" in self.down else "stand"

    # ---- our keys -------------------------------------------------------------------------------------------------------
    def key(self, t: float, role: str, down: bool) -> None:
        """A key-down or key-up of ours at t. A role the character does not have does nothing."""
        self.run(t)
        if t > self._t:
            self._move(t)
        t = self._t
        self.t = max(self.t, t)
        if self.dead != INF and down:                   # (nothing he presses does anything until he starts again)
            return
        works = self._works(t, role)
        self.log.key(works - self.lag, role, down)
        if len(self.log.ev) > 400:
            self._trim(t - 5.0)
        if not down:
            self.down.discard(role)
            return self._mark(t)
        self.down.add(role)
        self._mark(t)
        use = role.split(":")[0]
        if role == "jump":
            if self._free(t) or self.body.mode == ROPE:
                self._takeoff_at = works
                self._jumps_at = -INF if "down" in self.down else works        # (a drop with a throw behind its key: not seen, the throw holds him)
        elif role == "attack":
            if t >= self.swing_until and self.body.mode != ROPE:
                self._cast(t, False)
        elif use == "buff":
            self._buff(t, role[len("buff:"):])
        elif use == "hide" and self.sheet.hide is not None:
            self._hide(t)
        elif self.potions.get(role, 0) > 0:
            self.potions[role] -= 1
            self._later(t + R.DRINK_S, self._drink, role, t)

    def _works(self, t: float, role: str) -> float:
        """When a movement key of t takes effect on our body: at the game's step nearest to its own delay (K), and never before what the same key did last."""
        at = t + self.lag
        if self.KEY_STEP_S and role in self.log.by:
            at = max(t, math.ceil((at - self.KEY_STEP_S / 2) / self.KEY_STEP_S - 1e-6) * self.KEY_STEP_S)
        if role in self.log.by:
            if role == "jump" and "jump" not in self.down and "down" in self.down and self.body.mode == STAND:          # (a drop's key-down)
                at += self.DROP_LATE_S
            if self.log.by[role]:
                at = max(at, self.log.by[role][-1][0] + self.lag + 0.001)
        return at

    def _free(self, t: float) -> bool:
        """Standing with no swing running and no take-off under way."""
        return self.body.mode == STAND and t >= self._takeoff_at and t >= self.swing_until

    def _leaving(self, t: float) -> bool:
        """Is a jump key that came before now still to take effect at t? The game takes his keys in their order (A3): no swing whose key came after it holds him on the floor, and none is a punch."""
        return self.KEY_STEP_S and t < self._jumps_at

    def _trim(self, t0: float) -> None:
        """The key log's old end is let go: the body looks back a swing at most, and needs each key's last state."""
        q = self.log
        q.ev = q.ev[bisect.bisect_left(q.ev, t0, key=lambda e: e[0]):]
        q.by = {k: v[max(0, bisect.bisect_left(v, t0, key=lambda e: e[0]) - 2):] for k, v in q.by.items()}
        q.holds = q.holds[-8:]

    def _drink(self, t: float, role: str, key_t: float) -> None:
        if self._died >= key_t:
            return
        q = self.sheet.potions[role]
        hp, mp = min(q.hp, self.hp_max - self.hp), min(q.mp, self.mp_max - self.mp)
        self.hp, self.mp = self.hp + hp, self.mp + mp
        self.events.append(E.Drink(t, role, q.hp, q.mp, hp, mp))

    def _pet_looks(self, t: float, use: str, since: float) -> None:
        """Is he under the share his pet keeps him over? Then it gives him one potion (I). `since`: the touch or the throw that makes it look."""
        q = self.sheet.pet.get(use)
        now, most = (self.hp, self.hp_max) if use == "hp" else (self.mp, self.mp_max)
        if q is None or self._died >= since or now >= q.under * most:
            return
        stack, at = (self.fed, use) if q.role is None else (self.potions, q.role)
        if stack[at] > 0:
            stack[at] -= 1
            hp, mp = min(q.hp, self.hp_max - self.hp), min(q.mp, self.mp_max - self.mp)
            self.hp, self.mp = self.hp + hp, self.mp + mp
            self.events.append(E.Drink(t, f"pet:{use}", q.hp, q.mp, hp, mp))

    # ---- what comes back by itself (I) ----------------------------------------------------------------------------------
    def _recovers(self) -> None:
        """From the start on: the beat of the MP, whose place in time nobody knows, and our first stand."""
        self._later(R.MP_BACK_S * self.luck.of("mp back").random(), self._mp_back)
        self._later(R.HP_BACK_S, self._hp_back, 0.0)

    def _mp_back(self, t: float) -> None:
        self._gives(t, 0, R.MP_BACK)
        self._later(t + R.MP_BACK_S, self._mp_back)

    def _rests(self, t: float) -> None:
        """Do we stand still and do nothing? Then HP begin to come back."""
        was, self._still = self._still, t if self._does == "stand" and t >= self.swing_until - EPS else None
        if was is not None and self._still is not None:
            self._still = was
        elif self._still is not None:
            self._later(t + R.HP_BACK_S, self._hp_back, t)

    def _hp_back(self, t: float, since: float) -> None:
        if self._still == since:
            self._gives(t, R.HP_BACK, 0)
            self._later(t + R.HP_BACK_S, self._hp_back, since)

    def _heals(self, t: float, hp: int, key_t: float, until: float) -> None:
        """Recovery runs, until its end or his."""
        if self._died < key_t and t <= until + EPS:
            self._gives(t, hp, 0)
            self._later(t + R.RECOVERY_S, self._heals, hp, key_t, until)

    def _gives(self, t: float, hp: int, mp: int) -> None:
        if self.dead == INF and self.hp > 0:
            hp, mp = min(hp, self.hp_max - self.hp), min(mp, self.mp_max - self.mp)
            if hp > 0 or mp > 0:
                self.hp, self.mp = self.hp + hp, self.mp + mp
                self.events.append(E.Recover(t, hp, mp))

    def _hold(self, t: float, seconds: float, action: str, cast: int = 0) -> None:
        """The body is held from t by a swing or a buff's action."""
        self.action, self.action_from, self.swing_until = action, t, t + seconds
        self.log.hold(self._jumps_at - self.lag + 0.001 if self._leaving(t + self.lag) else t, t + seconds)
        self._later(t + seconds, self._cast_held)
        self._later(t + seconds, self._rests)
        self._still = None
        self.events.append(E.Act(t, action, t + seconds, self.facing, cast))

    # ---- a throw --------------------------------------------------------------------------------------------------------
    def _cast_held(self, t: float) -> None:
        """The attack key still down at a swing's end casts again as if it were pressed then, on the ground or in the air (F1); on a rope only when we have left it."""
        if "attack" in self.down and self.sheet.holds and self.body.mode != ROPE and -INF < self.swing_until <= t:
            self._cast(t, True)

    def _cast(self, t: float, held: bool) -> None:
        swing = self.now.swing
        if not self._can(t):
            return
        if self.hidden:                                 # (it ends at our first throw)
            self._shown(t)
        self._casts += 1
        self._hold(t, swing, "throw", self._casts)
        self.events.append(E.Cast(t, self._casts, held, self.facing, self.body.x, self.body.y, swing, self.body.mode != STAND, self.node))
        self._later(self._taken(t, held), self._take, self._casts, t, self.facing, swing)

    def _can(self, t: float) -> bool:
        """With too few MP or stars left the game takes no attack key at all: not even a swing (F1)."""
        return self.mp >= self.sheet.cost and self.stars_left() >= self.sheet.throws

    def stars_left(self) -> float:
        """In all his stacks; inf: one of them never ends."""
        q = self.sheet.stars[self.stack:]
        return INF if any(s.many is None for s in q) else sum(s.many for s in q) - self.thrown

    def _taken(self, t: float, held: bool) -> float:
        """When the game takes the attack key of t. (A swing ends as late in the game as it began: a held key's next cast is no nearer to its hand than a press.)"""
        return t + self.lag

    def _pays(self, t: float, key_t: float) -> float:
        """When the MP of a cast taken at t (its key at key_t) are gone."""
        return t + self._mp_luck.uniform(*R.MP_S)

    def _pay(self, t: float, key_t: float) -> None:
        if self._died < key_t and self.mp >= self.sheet.cost:                   # (Dark Sight's key on a rope just before the throw: its step can take them first; I)
            self.mp -= self.sheet.cost

    def _stars_gone(self, n: int) -> None:
        """The stacks are thrown in their order, the next when one is empty. Claw Mastery brings a star back now and then."""
        stacks = self.sheet.stars
        if stacks[self.stack].many is None:
            return
        self.thrown += sum(self._stars_luck.random() >= self.sheet.returns for _ in range(n))
        while self.stack < len(stacks) - 1 and stacks[self.stack].many is not None and self.thrown >= stacks[self.stack].many:
            self.stack, self.thrown = self.stack + 1, self.thrown - stacks[self.stack].many

    def _take(self, t: float, cast: int, key_t: float, facing: int, swing: float) -> None:
        """The game takes the attack key (F3): the nearest mob in the star's band that no edge of a floor hides and that will still live when the stars in the air are there. What this
        cast does to it is settled now (F2). From the ground with a mob close in front it is a punch. A dead man's key it does not take (I); what it has taken flies on after his death."""
        if self._died >= key_t:
            return
        close = self._in_reach(t, facing) if self.body.mode == STAND and not self._leaving(t) else None
        if close is not None:
            return self._punch(t, cast, facing, swing, close)
        star = self.sheet.stars[self.stack]
        self._later(self._pays(t, key_t), self._pay, key_t)
        if "mp" in self.sheet.pet:
            self._later(t + self._pet_luck.uniform(*R.PET_MP_S), self._pet_looks, "mp", key_t)
        self._stars_gone(self.sheet.throws)
        b, best, far = self.body, None, INF
        for m in self.mobs.values():
            if m.phase == DYING or self._doomed(m):
                continue
            d = (self.x(m, t) - b.x) * facing
            if abs(d) < far:
                body, y = self._body(m, t), self.y(m, t)
                if R.in_band(d, body, y - b.y, facing, self.now.band) and not self._behind_lip(m, t) and not self._behind_floor(m, t, y + body[1]):
                    best, far = m, abs(d)
        far = far if best else self.now.band[1]
        leaves, lands = self._flies(t, key_t, far, swing)
        self._hands.append((leaves, cast, facing, best and best.id, far, lands, star.id))
        if best is None:
            if any(m.phase != DYING and self._doomed(m) and R.in_band((self.x(m, t) - b.x) * facing, self._body(m, t), self.y(m, t) - b.y, facing, self.now.band) and not self._behind_lip(m, t)
                   and not self._behind_floor(m, t, self.y(m, t) + self._body(m, t)[1]) for m in self.mobs.values()):
                self.passed.append(cast)
            return
        self.events.append(E.Target(t, cast, best.id, far, lands))
        self._later(lands[0], self._star, best, cast, star, lands, self._due(best, star, lands), 1)
        self._tell(best, t)

    def _in_reach(self, t: float, facing: int) -> Mob | None:
        """The mob our fist reaches: the nearest."""
        b, best, far = self.body, None, INF
        low, high = R.PUNCH_HAND
        for m in self.mobs.values():
            if m.phase != DYING and not self._doomed(m):
                d = (self.x(m, t) - b.x) * facing
                if -R.PUNCH_BACK_PX <= d <= R.PUNCH_PX and abs(d) < far:
                    y = self.y(m, t) - b.y
                    if y + m.kind.top <= high and y >= low:
                        best, far = m, abs(d)
        return best

    def _punch(self, t: float, cast: int, facing: int, swing: float, m: Mob) -> None:
        """One blow of the claw itself: no star and no MP."""
        lands = (t + R.PUNCH_SWING * swing,)
        blow = self.sheet.punch(m.kind.id, m.stars)
        if lands[0] >= m.solid:
            m.due += blow[0] or 0
        self._tell(m, t)
        self.events.append(E.Target(t, cast, m.id, abs(self.x(m, t) - self.body.x), lands))
        self._later(lands[0], self._star, m, cast, None, lands, (blow,), 1)

    def _doomed(self, m: Mob) -> bool:
        """Its HP are gone by the casts under way."""
        return m.hp <= m.due

    def _due(self, m: Mob, star, lands: tuple) -> tuple:
        """What a cast will do to m, drawn: each star's (number, critical)."""
        blows = self.sheet.blows(m.kind.id, star, m.stars)
        m.due += sum(n or 0 for (n, _), at in zip(blows, lands) if at >= m.solid)
        self._spare(m, lands)
        return blows

    def _tell(self, m: Mob, t: float) -> None:
        """A cast taken at t at m is settled: its HP meter will show it, in one step, unless it kills (F2)."""
        at, left = t + self._meter_luck.uniform(*R.METER_S), m.hp - m.due
        if 0 < left < (m.tells[-1][1] if m.tells else m.hp_max):
            m.tells.append((at, left))

    def _spare(self, m: Mob, lands: tuple) -> None:
        """A mob whose HP are gone by the stars in the air touches nobody any more when the first of the cast that kills it is all but there (B1)."""
        if self._doomed(m):
            m.spared = min(m.spared, lands[0] - R.DOOMED_S)

    def _flies(self, t: float, key_t: float, far: float, swing: float) -> tuple:
        """-> when the stars of a cast taken at t (its key at key_t) leave our hand, and when each is `far` px away."""
        flight = self.sheet.flight
        return t + R.star_leaves(swing, flight), tuple(t + v for v in R.star_lands(far, swing, flight))

    def _let_go(self) -> None:
        """The stars leave our hand: only told (the picture's)."""
        t, cast, facing, mob, far, lands, star = self._hands.pop(0)
        self.events.append(E.Release(t, cast, self.body.x, self.body.y, facing, mob, far, lands, star))

    def _behind_lip(self, m: Mob, t: float) -> bool:
        """A mob up a slope behind its edge (F3): the line from our hand to its middle runs too deep under the ground of our floor."""
        if self.now.lip is None or m.kind.flies:
            return False
        hand, deep, higher = self.now.lip
        b, y = self.body, self.y(m, t)
        if self.map.terrain.floors[self.node].y(b.x) - y <= higher:
            return False
        ax, ay, bx, by = b.x, b.y - hand, self.x(m, t), y + m.kind.top / 2.0
        n = max(2, int(abs(bx - ax) / 2.0))             # every 2 px, as measured
        k = np.arange(1, n) / n
        under = ay + (by - ay) * k - np.interp(ax + (bx - ax) * k, *self.map.ground[self.node], left=np.nan, right=np.nan)
        under = under[~np.isnan(under)]
        return bool(len(under) and under.max() > deep)

    def _body(self, m: Mob, t: float) -> tuple:
        """Its body in the picture it stands in at t (F3): (left, top, right, bottom) round its feet."""
        a, i = picture(m.kind.ends, m.does, m.began, m.born, m.id, t)
        left, top, right, low = m.kind.bodies[a][i]
        return (left, top, right, low) if m.facing < 0 else (-right, top, -left, low)

    def _behind_floor(self, m: Mob, t: float, top: float) -> bool:
        """A mob below us that the edge of a floor hides (F3): the way from our hand down to the top of its body goes through some floor."""
        b = self.body
        ax, ay, bx = b.x, b.y - self.now.band[2], self.x(m, t)
        if top <= ay or abs(bx - ax) < 1.0:
            return False
        (x1, y1, x2, y2), fall = self.map.grounds, (top - ay) / (bx - ax)
        lo, hi = np.maximum(x1, min(ax, bx)), np.minimum(x2, max(ax, bx))
        slope = (y2 - y1) / (x2 - x1)
        under = lambda x: ay + fall * (x - ax) - (y1 + slope * (x - x1))                                                    # noqa: E731    (over 0: the way is under that ground)
        first, then = (lo, hi) if bx > ax else (hi, lo)
        return bool(np.any((lo < hi) & (under(first) <= 0.0) & (under(then) > 0.0)))

    def _star(self, t: float, m: Mob, cast: int, star, lands: tuple, blows, nr: int) -> None:
        """The star `nr` of a cast is at its mob (F4), or our fist (`star` None): each does its own damage; the first that hits throws it back; it falls at the last one's when its HP are gone,
        also when the first was enough."""
        if m.phase == DYING:
            return
        last = nr == len(lands)
        if not last:
            self._later(lands[nr], self._star, m, cast, star, lands, blows, nr + 1)
        if t < m.solid:                                 # (E3: aimed at, but a mob that still fades in cannot be hit)
            return
        number, critical = blows[nr - 1]
        self.events.append(E.Star(t, cast, m.id, nr, number is None, self.x(m, t), self.y(m, t), number, critical, star is None))
        if number is not None:
            first = m.by != cast
            if first:
                m.by, m.was, m.struck, m.thrown = cast, m.hp, m.struck + 1, False
            m.hp, m.due = m.hp - number, m.due - number
            lives = lands[-1] > t or m.hp > sum(n or 0 for n, _ in blows[nr:])
            if first and lives:
                self.events.append(E.Hit(t, cast, m.id, m.kind.id, max(0, m.hp)))
            if lives and not m.thrown:                  # (once a cast)
                if number >= m.kind.pushed:
                    m.thrown = True
                    self._knock(m, t)
                elif first:
                    self._roused(m, t)
        if last and m.hp <= 0:
            self._kill(m, t, cast)

    def _knock(self, m: Mob, t: float) -> None:
        """D1, D2: back, held, and then it follows us."""
        x, up, y = self.x(m, t), self._up(m, t), self.y(m, t)
        if m.phase in (WALK, HOP, COME):
            m.heading = (m.v > 0) - (m.v < 0)
        if m.kind.flies or not m.kind.v:                # it only hangs, or stands, where it is
            m.drift, m.still_y, m.up = m.v if m.phase == FLY else m.drift, y, up
            m.v, m.phase, m.until = 0.0, HELD, t + R.HELD_S
        else:
            m.up = up
            m.v, m.phase, m.until = (-1 if self.body.x > x else 1) * KNOCK, SLIDE, t + R.KNOCK_S
        m.x, m.since, m.hit_at = x, t, t
        m.until = self._till(m, t, m.until)
        self._after_us(m, t)
        self._note(m, t)

    def _roused(self, m: Mob, t: float) -> None:
        """Hit by less than throws it back (D1): it goes on, but after us."""
        x, m.hit_at = self.x(m, t), t
        if self.settings.mobs.follow and m.kind.v and not m.kind.flies and not m.follows:
            self._after_us(m, t)
            if m.phase == WALK:
                m.x, m.since, m.v, m.phase, m.until, m.turn_at = x, t, 0.0, COME, INF, t
                self._note(m, t)
            else:                                       # in a hop: when it has landed
                m.turn_at = m.until
            self._come_at = min(self._come_at, m.turn_at)

    def _after_us(self, m: Mob, t: float) -> None:
        """It will follow us when its hold is over. (How a flying kind does: NOT FOUND, D2.)"""
        if self.settings.mobs.follow and m.kind.v and not m.kind.flies:
            m.follows, m.may_turn, m.turn_at = True, None, t + R.HELD_S
            self._come_at = min(self._come_at, m.turn_at)
            if m not in self._comers:
                self._comers.append(m)

    def _kill(self, m: Mob, t: float, cast: int) -> None:
        x, m.still_y, m.up = self.x(m, t), self.y(m, t), self._up(m, t)
        m.x, m.since, m.v, m.until, m.phase, m.died = x, t, 0.0, INF, DYING, t
        self._note(m, t)
        self.events.append(E.Kill(t, cast, m.id, m.kind.id, m.kind.exp, m.struck))
        self._gains(t, m.kind.exp)
        self._later(t + m.kind.lies_s, self._gone, m.id)
        if m.point is not None:                         # its point's own time, and then the next look at the map
            if self.timed[m.point] > 0:
                self._later(t + self.timed[m.point] + self.settings.spawning.round_s * self._wait_luck.random(), self._timed_birth, m.point)
            return
        self.live, self._died_since = self.live - 1, self._died_since + 1
        if self._waiting:                               # the full map's round waited for this death
            self._waiting = False
            self._later(t + R.WAIT_S * self._wait_luck.random(), self._round)

    def _gains(self, t: float, exp: int) -> None:
        """EXP, and the levels they are worth (G): the character of one level more, his points given by the user's rule, his HP and MP full (I)."""
        self.exp, self.into = self.exp + exp, self.into + exp
        while self._own and self.level < R.LEVEL_MOST and self.into >= R.exp_to_next(self.level):
            self.into -= R.exp_to_next(self.level)
            self.level += 1
            self.sheet = s = self._sheet(self.level)
            self.hp_max, self.mp_max = self.hp, self.mp = s.hp, s.mp
            self._renew()
            self.events.append(E.Level(t, self.level))

    def _sheet(self, level: int | None = None) -> Sheet:
        """The settings' character; of another level than he starts at: the points somebody gave him by hand stay, and what a level brings goes into LUK."""
        c = self.settings.character
        if level is None:
            return Sheet(c.profile, c.changes, c.buffs) if c.changes else sheet_of(c.profile, tuple(c.buffs))
        more = {**c.changes, "level": level}
        if "points" in more:
            more["points"] = {**more["points"], "luk": more["points"]["luk"] + R.points_to_give(level) - R.points_to_give(self.first.stats.level)}
        return Sheet(c.profile, more, c.buffs)

    def _gone(self, t: float, i: int) -> None:
        del self.mobs[i]

    # ---- buffs ----------------------------------------------------------------------------------------------------------
    def _buff(self, t: float, name: str) -> None:
        q = self.sheet.buffs.get(name)
        if q is None or not self._free(t) or not self._has(q) or t < self._ready.get(name, 0.0):
            return
        self._ready[name] = t + q.cooldown_s
        self._hold(t, q.action_s, name)
        self._later(t + self._buff_luck.uniform(*R.BUFF_LAG_S), self._buffed, name, t)

    def _has(self, q) -> bool:
        """What a buff or Dark Sight costs, and an HP more."""
        return self.mp >= q.mp and self.hp > q.hp

    def _buffed(self, t: float, name: str, key_t: float) -> None:
        """Its MP and HP step, and with it the buff: it runs from its key. The game asks again here (I): when he has died since the key, or a hit has left him too little, nothing is paid and
        no buff comes; its cooldown runs on."""
        q = self.sheet.buffs[name]
        if self._died >= key_t or not self._has(q):
            return
        until = key_t + q.time_s
        self.mp, self.hp, self.running[name] = self.mp - q.mp, self.hp - q.hp, until
        self._renew()
        self._later(until, self._buff_over, name)
        if q.heals:
            self._later(until - q.time_s + R.RECOVERY_S, self._heals, q.heals, key_t, until)
        self.events.append(E.Buff(t, name, until))

    # ---- Dark Sight (L) -------------------------------------------------------------------------------------------------
    def _hide(self, t: float) -> None:
        """A toggle: off at once; on when its MP are gone, standing or on a rope."""
        name, q = self.sheet.hide
        if self.hidden:
            return self._shown(t)
        if not self._has(q) or t < self.swing_until or self.body.mode == AIR or self._hiding:
            return
        self._hiding = True
        if self.body.mode == STAND:
            self._hold(t, q.action_s, name)
        else:
            self.events.append(E.Act(t, name, t, self.facing, 0))
        self._later(t + self._buff_luck.uniform(*R.HIDE_LAG_S), self._hidden, t)

    def _hidden(self, t: float, key_t: float) -> None:
        """Its MP step, asked again as a buff's."""
        name, q = self.sheet.hide
        self._hiding = False
        if self._died < key_t and self._has(q):
            self.mp, self.hidden, self.running[name] = self.mp - q.mp, True, INF
            self._renew()
            self.events.append(E.Buff(t, name, INF))

    def _shown(self, t: float) -> None:
        name = self.sheet.hide[0]
        self.hidden = False
        del self.running[name]
        self._renew()                                   # (and the mobs are looked at again)
        self.events.append(E.Buff(t, name, None))

    def _buff_over(self, t: float, name: str) -> None:
        if self.running.get(name, INF) <= t:            # (cast again meanwhile: not yet)
            del self.running[name]
            self._renew()
            self.events.append(E.Buff(t, name, None))

    def _renew(self) -> None:
        """What we are with the buffs that run."""
        self.now = n = self.sheet.now(self.running)
        self._motion = Motion(n.walk, n.climb, n.jump, n.gravity)
        c = self.map.terrain.cfg
        self._fastest = max(c.throw_px_s, c.leap_side * n.walk)                 # px/s sideways
        self._near_at = 0.0
        if hasattr(self, "body"):
            self.body.motion = self._motion

    # ---- the mobs: spawning ---------------------------------------------------------------------------------------------
    def _round(self, t: float, late: float = 0.0) -> None:
        """New mobs on points drawn at random among the free ones, up to the fill; then the next round (E2). When we come the points with a time of their own have theirs too (E4)."""
        order = [i for i in range(len(self.map.points)) if i not in self.timed]
        self._points_luck.shuffle(order)
        if t == 0:
            for i in self.timed:
                self._timed_birth(t, i)
        for i in order:
            if self.live >= self.fill:
                break
            if not self._blocked(self.map.points[i], t):
                self._birth(self.map.points[i], t)
        self._died_since = 0
        s = self.settings.spawning.round_s + late
        self._later(t + self.settings.spawning.round_s - R.FULL_LOOK_S, self._round_or_wait, t + s)

    def _round_or_wait(self, t: float, when: float) -> None:
        if self.live >= self.fill and not self._died_since:
            self._waiting = True
        else:
            self._later(when, self._round)

    def _blocked(self, point: tuple, t: float) -> bool:
        x, y, kind, _ = point
        far = self.settings.spawning.block_px
        return any(m.kind.id == kind and abs(self.x(m, t) - x) <= far and abs(self.y(m, t) - y) <= far for m in self.mobs.values())

    def _timed_birth(self, t: float, i: int) -> None:
        """A point with its own time (E1): beside the fill, and by itself."""
        self._birth(self.map.points[i], t)
        self.mobs[self._next_id - 1].point = i
        self.live -= 1

    def _birth(self, point: tuple, t: float) -> None:
        x, y, kind, node = point
        m, k = Mob(), self.kinds[kind]
        m.id, m.kind, m.node, m.floor = self._next_id, k, node, self.map.terrain.floors[node]
        m.walks, m.hopping, m.stars, m.comes = (self.luck.of("mob", m.id, what) for what in ("walk", "hop", "star", "come"))
        m.hp = m.hp_max = m.was = self.sheet.mob_hp(kind, k.hp_x)
        m.struck = m.by = m.due = 0
        m.thrown, m.spared, m.tells = False, INF, []
        m.ends, m.wide = None, False
        if k.flies:
            m.lo, m.hi = x - R.FLY_PX, x + R.FLY_PX
        else:
            self._room(m, node)
        m.x, m.since, m.v, m.until, m.phase = min(max(x, m.lo), m.hi), t, 0.0, t, FLY if k.flies else WALK
        m.way, m.walk_until, m.heading, m.drift, m.hop_at = None, 0.0, 0, 0.0, INF
        m.point = None
        m.follows, m.turn_at, m.towards, m.may_turn, m.back, m.left, m.gives_up = False, INF, False, None, 0.0, None, 0.0
        m.home_y, m.still_y, m.up, m.fell = y, y, 0.0, None
        m.born, m.solid, m.hit_at, m.died = t, t + self.FADES_S if t > 0 else t, -INF, INF           # (the ones that were there when we came are)
        m.does, m.began, m.facing = DOES[m.phase], t, -1
        self.mobs[m.id] = m
        self.live += 1
        self._next_id += 1
        self._near_at = t
        self.events.append(E.Birth(t, m.id, kind, m.x, self.y(m, t), node))

    def _room(self, m: Mob, node: int) -> None:
        """It belongs to that floor, and walks there from 20 px inside its one end to 20 px inside the other; an end with a one-way joint is none (C3)."""
        m.node, m.floor = node, self.map.terrain.floors[node]
        a, b = m.floor.left, m.floor.right
        m.lo, m.hi, m.wide = (a + R.FLOOR_END_PX, b - R.FLOOR_END_PX, False) if b - a > R.FLOOR_LEAST_PX else ((a + b) / 2, (a + b) / 2, False)
        if node in self.joints:
            m.lo, m.hi = -INF if -1 in self.joints[node] else m.lo, INF if 1 in self.joints[node] else m.hi

    # ---- the mobs: where one is -----------------------------------------------------------------------------------------
    def x(self, m: Mob, t: float) -> float:
        """Mob m's x at t, not before its last event."""
        while m.until <= t:
            self._next_leg(m, m.until)
        x = m.x + m.v * (t - m.since)
        return m.lo if x < m.lo else m.hi if x > m.hi else x

    def y(self, m: Mob, t: float) -> float:
        if m.kind.flies:
            return m.still_y if m.phase in (HELD, DYING) else m.home_y + R.BOB_PX * math.sin(t + m.id)
        x, f = self.x(m, t), m.floor
        y = f.ys[0] + f.slope[0] * (x - f.xs[0]) if len(f.xs) == 2 else f.y(x)
        return y - self._up(m, t) if m.up or m.phase == HOP else y

    def _up(self, m: Mob, t: float) -> float:
        """px over its floor: in a hop, hung where a hit held or killed it, or falling from there."""
        if m.phase == HOP:
            return R.hop_height(t - m.since)
        if not m.up or m.phase in (SLIDE, HELD, DYING):
            return m.up
        up = m.up - R.HOP_FALL * (t - m.fell) ** 2 / 2
        if up <= 0:
            m.up = up = 0.0
        return up

    def _next_leg(self, m: Mob, t: float) -> None:
        """Its present leg ends at t: what it does then."""
        if m.ends is not None:
            return self._over(m, t)
        x = m.x + m.v * (t - m.since)
        m.x, m.since, was = m.lo if x < m.lo else m.hi if x > m.hi else x, t, m.phase
        if m.wide:
            self._inside(m)
        if was == WALK:
            if m.way is None:
                self._leg(m, t, m.walks.choice((-1, 0, 1)))
            elif t >= m.hop_at:
                m.phase, m.until = HOP, self._till(m, t, t + R.HOP_S)           # (on at its walking speed; a standing one straight up)
            elif m.way and (t < m.walk_until or (m.x >= m.hi - END_PX if m.way > 0 else m.x <= m.lo + END_PX)):                 # its floor's end (C3)
                self._leg(m, t, 0 if m.walks.random() < self.legs["stand at an edge"] else -m.way)
            else:
                self._decide(m, t)
        elif was == HOP:
            self._landed(m, t)
        elif was == FLY:
            self._drift(m, t)
        elif was == SLIDE:
            m.phase, m.v, m.until = HELD, 0.0, t + R.HELD_S - R.KNOCK_S
        elif was == HELD:
            m.fell = t
            if m.kind.flies:                            # on with the drift it had
                m.phase, m.v, m.until = FLY, m.drift, max(m.walk_until, t)
            elif m.follows:                             # (its way: at the next grid step, `_come`)
                m.phase, m.v, m.until, m.turn_at = COME, 0.0, INF, t
            elif m.way is not None and m.walk_until > t:                        # one that does not come goes on with its walk
                self._go(m, t)
            else:
                m.phase, m.until, m.walk_until = WALK, t, t
        elif was == COME and t >= m.hop_at:
            m.phase, m.until = HOP, self._till(m, t, t + R.HOP_S)
        elif was == COME:                               # its floor's end: about, and it looks for us again when it has gone back some way
            m.back, m.towards, m.turn_at = t + m.comes.uniform(*R.BACK_S), False, t
            self._set_out(m, t, -1 if m.v > 0 else 1)
        if m.until > t:                                 # (one with no room to walk: the next leg follows at once)
            self._note(m, t)

    # ---- ... and over a joint that leads one way (C3): an event of its own in the middle of whatever moves it
    def _till(self, m: Mob, t: float, until: float) -> float:
        """The leg it is on (x, since, v) goes on to `until`: -> when it has to be looked at next, the joint's moment when that comes first."""
        m.ends = None
        if m.node in self.joints and m.v:
            q = self.joints[m.node].get(1 if m.v > 0 else -1)
            at = m.since + (q[0] - m.x) / m.v if q else until
            if at < until:
                m.ends = until
                return max(at, t)
        return until

    def _over(self, m: Mob, t: float) -> None:
        """Over the joint: the next floor is its own from now on, and it goes on as it did."""
        until = m.ends
        self._room(m, self.joints[m.node][1 if m.v > 0 else -1][1])
        self.crossed += 1
        if m.phase in (WALK, COME):
            end = m.hi if m.v > 0 else m.lo
            until = min(until, m.since + (end - m.x) / m.v)
        m.until, m.turn_at = self._till(m, t, until), min(m.turn_at, t)
        m.lo, m.hi, m.wide = min(m.lo, m.x), max(m.hi, m.x), True       # (the leg began on the other side)

    def _inside(self, m: Mob) -> None:
        """A new leg from m.x: its floor's own ends count again, once it is between them."""
        x = m.x
        self._room(m, m.node)
        if not m.lo <= x <= m.hi:
            m.lo, m.hi, m.wide = min(m.lo, x), max(m.hi, x), True

    def _note(self, m: Mob, t: float) -> None:
        """What it does now, for who looks, and for the picture it stands in (`_body`)."""
        does = "walk" if m.phase == WALK and m.v else DOES[m.phase]
        if does != m.does:
            m.does, m.began = does, t
        if m.v and does in ("walk", "hop", "fly"):
            m.facing = 1 if m.v > 0 else -1

    def _landed(self, m: Mob, t: float) -> None:
        """The end of a hop (C4): up again at once, after us again, or it decides anew what it does."""
        if m.hopping.random() < R.HOP_AGAIN:
            m.phase, m.until = HOP, self._till(m, t, t + R.HOP_S)
        elif m.follows:
            m.phase, m.turn_at = COME, t
            self._set_out(m, t, 1 if m.v > 0 else -1)
        else:
            self._leg(m, t, m.walks.choice((-1, 0, 1)))

    def _hops_at(self, m: Mob, t: float) -> float:
        """When a jumping kind will hop next if nothing else comes first: as likely in any moment as in any other."""
        m.hop_at = t + m.hopping.expovariate(R.HOP_EACH_S) if m.kind.hops else INF
        return m.hop_at

    def _decide(self, m: Mob, t: float) -> None:
        """A walk or a stand is over (C2): after a stand it walks, after a walk it stands or turns."""
        r = m.walks
        self._leg(m, t, r.choice((-1, 1)) if not m.way else 0 if r.random() < self.legs["stand after a walk"] else -m.way)

    def _leg(self, m: Mob, t: float, way: int) -> None:
        m.way, m.walk_until = way, t + R.drawn_length(self.legs["walk" if way else "stand"], m.walks.random())
        self._go(m, t)

    def _go(self, m: Mob, t: float) -> None:
        """Its walk from now: to its end or the floor's."""
        m.phase, m.since, m.v = WALK, t, m.way * m.kind.v
        m.until = self._till(m, t, min(self._hops_at(m, t), m.walk_until, t + ((m.hi if m.v > 0 else m.lo) - m.x) / m.v if m.v else INF))

    def _drift(self, m: Mob, t: float) -> None:
        r = m.walks
        m.v = r.choice((-1, 0, 1)) * m.kind.v
        m.walk_until = m.until = t + r.uniform(*R.FLY_S)

    # ---- the mobs: at us ------------------------------------------------------------------------------------------------
    def _come(self, t: float) -> None:
        """The mobs that follow us: each looks for us when something can have changed for it, or when we stand on another floor."""
        moved, self._ours = self._ours != self.node, self.node
        for m in self._comers:
            if m.follows and (moved or t >= m.turn_at or t >= m.until):
                x = self.x(m, t)
                if m.phase == COME:
                    self._follow(m, t, x)
                else:                                   # held yet, or in a hop
                    m.turn_at = m.until
        self._comers = [m for m in self._comers if m.follows and m.phase != DYING]
        self._come_at = min((min(m.turn_at, m.until) for m in self._comers), default=INF)

    def _follow(self, m: Mob, t: float, x: float) -> None:
        """D2: to our side at its own speed and on past us, and some time later about; for ever on our floor, for a while when we have left it. And the first moment its way can change."""
        d, r = self.body.x - x, m.comes
        side = 1 if d > 0 else -1
        if m.may_turn is None:                          # its hold has just ended: it set out then
            way = -side if r.random() < R.WRONG_WAY else side
            m.towards, m.back, m.left, m.may_turn, m.gives_up = way == side, 0.0, None, t + r.uniform(*R.TURN_S), r.uniform(*R.GIVES_UP_S)
            self._set_out(m, m.since, way)
        if self.node == m.node:
            m.left = None
        elif m.left is None:
            m.left = t
        elif t >= m.left + m.gives_up:
            m.follows, m.x, m.since = False, x, t
            self._leg(m, t, 0)
            return self._note(m, t)
        closes = m.kind.v + self._fastest               # px/s: no faster do we pass each other
        soon, far = abs(d) / closes, abs(d)
        if m.v * side > 0:
            m.towards = True
        else:
            if m.towards:                               # it has passed us
                m.towards, m.may_turn = False, t + r.uniform(*R.TURN_S)
            if t >= m.back if m.back else t >= m.may_turn and far >= R.TURN_PX:
                m.x, m.towards = x, True
                self._set_out(m, t, side)
            else:
                soon = min(soon, m.back - t if m.back else max(m.may_turn - t, (R.TURN_PX - far) / closes))
        if t >= m.back:
            m.back = 0.0
        if m.left is not None:
            soon = min(soon, m.left + m.gives_up - t)
        m.turn_at = t + max(0.0, soon)

    def _set_out(self, m: Mob, t: float, way: int) -> None:
        """It walks that way after us from now, to its floor's end."""
        m.since, m.v = t, way * m.kind.v
        if m.wide:
            self._inside(m)
        m.until = self._till(m, t, min(self._hops_at(m, t), t + ((m.hi if way > 0 else m.lo) - m.x) / m.v if m.v and m.hi - m.lo > END_PX else INF))
        self._note(m, t)

    def _touches(self, t: float) -> None:
        """A living mob's body on us (B1), one that has faded in and that no star is about to kill; and until when none can be (`_near_at`): the nearest one's way at the greatest speeds there are."""
        b, us, rise, under = self.body, self._fastest, self._rise, self.UNDER_PX
        bx, by, soon = b.x, b.y, INF
        if self.hidden:                                 # (until `_shown`)
            self._near_at = INF
            return
        for m in self.mobs.values():
            if m.phase == DYING or t >= m.spared:
                continue
            if t < m.solid:
                if m.solid - t < soon:
                    soon = m.solid - t
                continue
            k = m.kind
            d = bx - self.x(m, t)
            gap = k.left - d if d < k.left else d - k.right if d > k.right else 0.0
            wait = (gap - SLACK_PX) / (us + (k.v if k.v > KNOCK else KNOCK))
            if wait < 1.0:                              # (farther off its height does not matter)
                y = self.y(m, t) - by
                if gap == 0.0 and -under <= y <= -k.top:
                    self._near_at = t
                    self._touch(t, m)
                    return
                gap = -under - y if y < -under else y + k.top if y > -k.top else 0.0
                wait = max(wait, (gap - SLACK_PX) / rise)
            if wait < soon:
                soon = wait
        self._near_at = t + max(0.0, soon)

    def _touch(self, t: float, m: Mob) -> None:
        self.safe_until = t + R.TOUCH_S
        damage, was = self.sheet.touch(m.kind.id, self._touch_luck), self.hp
        hit = damage is not None
        damage = max(1, round(damage * m.kind.damage_x)) if hit and m.kind.damage_x else 0
        self.hp = max(0, was - damage)
        self.events.append(E.Touch(t, m.id, m.kind.id, hit, damage, self.body.x, self.body.y, was - self.hp))
        if "hp" in self.sheet.pet:
            self._later(t + R.PET_HP_S, self._pet_looks, "hp", t)
        if not hit:
            return
        self.hurt_at = t
        if was and not self.hp:
            self.events.append(E.Death(t))
            if self._die(t):
                return
        if self.body.mode != ROPE:                      # B2: it throws us; off a rope nobody
            self.body.throw(self._thrown_to(m, t))
            self._takeoff_at, self._copy = -INF, None

    def _thrown_to(self, m: Mob, t: float) -> int:
        x = self.x(m, t)
        return R.thrown_to(self.body.vx, m.v, x - self.body.x)

    # ---- a death --------------------------------------------------------------------------------------------------------
    def _die(self, t: float) -> bool:
        """He lets every key go, loses his buffs and lies there; nothing touches him. The run is over (run.py), or he starts again after Settings.again_s."""
        self.dead, self._died, self.safe_until, self.hidden = t, t, INF, False
        for role in sorted(self.down):
            self.log.key(self._works(t, role) - self.lag, role, False)
        self.down.clear()
        for name in self.running:
            self.events.append(E.Buff(t, name, None))
        self.running.clear()
        self._renew()
        if self.settings.again_s is not None:
            self._later(t + self.settings.again_s, self._again)
        return True

    def _again(self, t: float) -> None:
        f = self.map.terrain.floors[self.start]
        x = (f.left + f.right) / 2
        self.body.put(STAND, x, f.y(x), node=self.start)
        self.node, self._copy, self._takeoff_at, self.dead, self.safe_until = self.start, None, -INF, INF, t + R.AGAIN_SAFE_S
        self.hp, self.mp = self.hp_max, self.mp_max
        self._does, self._still = "", None              # (he stands still from now, not since before)
        self._mark(t)
        self.events.append(E.Back(t))

    def again(self) -> None:
        """Back on the first floor with everything full, now: for a window whose body `Fell`."""
        self._again(self._t)

    def _meter(self, m: Mob, t: float) -> tuple:
        """What m's HP meter shows at t, and since when."""
        return next(((left, at) for at, left in reversed(m.tells) if at <= t), (None, -INF))

    # ---- the floor taken away -------------------------------------------------------------------------------------------
    def _drop(self, t: float) -> None:
        q, b, floors = self.settings.drops, self.body, self.map.terrain.floors
        if not self._free(t) or q.floors is not None and self.node not in q.floors:
            return
        if any(f.left <= b.x <= f.right and f.y(b.x) > b.y + 4 for f in floors.values()):       # (there is one under it)
            b.put(AIR, b.x, b.y)
            b.through, b.why, self._copy, self._next_drop = self.node, "drop", None, t + q.seconds
            self.events.append(E.Drop(t, self.node))

    # ---- what is read ---------------------------------------------------------------------------------------------------
    def body_now(self) -> Body:
        """Our body at `t`: read it, never move it."""
        if self.t - self._t <= EPS:
            return self.body
        if self._copy is None:
            self._copy = self.body.clone()
        if self._copy.t < self.t:
            self._copy.run(self.t)
        return self._copy

    def free(self) -> bool:
        """At `t`: would a jump key now take us off the floor, a buff's key cast?"""
        return self.body_now().mode == STAND and self.t >= self._takeoff_at and self.t >= self.swing_until

    def us(self) -> Us:
        b = self.body_now()
        does = self._doing(b)
        return Us(b.x, b.y, b.vx, b.vy, PLACE[b.mode], b.node, self.node, self.facing, self.hp, self.hp_max, self.mp, self.mp_max, self.exp,
                  self.action, self.action_from, self.swing_until, {**dict.fromkeys(self.sheet.always, INF), **self.running}, dict(self.potions),
                  does, self._since if does == self._does else self.t, self.hurt_at, {k: v for k, v in self._ready.items() if v > self.t}, self.dead,
                  None if (n := self.stars_left()) == INF else int(n), self.level, self.into)

    def state(self) -> State:
        t = self.t
        mobs = [MobNow(m.id, m.kind.id, self.x(m, t), self.y(m, t), m.node, m.v, "dying" if m.phase == DYING else "hit" if m.phase in (SLIDE, HELD) else "live", self._up(m, t),
                       max(0, m.hp), m.hp_max, m.was, m.born, m.hit_at, m.died, m.does, m.began, m.facing, *self._meter(m, t)) for m in self.mobs.values()]
        return State(t, self.us(), mobs)


__all__ = ["World", "State", "Us", "MobNow", "Fell", "Map", "Kind", "Mob", "Now", "map_of"]
