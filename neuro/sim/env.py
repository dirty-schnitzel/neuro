"""THE TRAINING SEAM: the simulator for a program that presses the keys and learns from what it sees. The interface only: no reward, no learner (docs/sim_env.md is its page).

    env = Env(Settings(map=10001011, character=Character("Neuralz")), worlds=4)
    obs = env.reset(seed=1)                         the worlds' seeds: 1, 2, 3, 4   -> float32, a row a world; what each number is: env.fields
    obs, events, done = env.step([{"right"}, {"right", "jump"}, {"attack"}, ()])    1/30 s with those keys down, a set a world; keys are ROLES (env.roles), never a keyboard's names
    env.why                                         why each world's episode ended: "time" (Settings.seconds), "death", "fell" (a fault of the engine), or None
    obs = env.reset(only=[2])                       that world again, on the next seed

A STEP is a look of the live bot, as players/brain.py has it: the observation is a picture that is PICTURE_S old when it arrives; the keys chosen on it go down or up HANDS_S after that and
stay so until the next step's. So a key is held for whole steps: a tap is a key in one step's set, 1/30 s; a key let go and pressed again needs a step without it. Of one step's keys the ones let
go come first, then the ones pressed, in env.roles' order (down before jump: a drop; jump before attack: the game takes them in their order, so he leaves the floor throwing).

THE OBSERVATION IS WHAT THE BOT'S TRACKER WOULD SEE, never what the engine knows. It is made by `Watcher`, which has no world: it is given look.py's `Seen`, which births look.py has not told
yet, and the player's own keys and buffs. What `Seen` holds beside that (mobs out of the picture, mobs fading in, our place before the name tag was ever read) is left out there.
`events` are the world's own (events.py): exact, at once, and of things nobody sees. They are for a reward and for logs. `teacher(i)`, the engine's whole state, is there only with
Env(teacher=True): an input for a teacher in training, never for the player."""
import math
from types import FunctionType
from typing import NamedTuple

import numpy as np

from ..config import Config
from ..track.graph import AIR, EPS, NONE, ROPE, STAND, Placed
from ..track.us import VEL_S
from ..track.us import Place as TrackPlace
from . import rules as R
from .look import BORN_S, HANDS_S, MIDDLE_PX, W, H, Eye, Look, Mob, in_view
from .settings import Settings
from .world import DYING, HELD, HOP, PLACE, SLIDE, Fell, World

FPS = 30.0
MOBS = 24                               # mobs in an observation (`mobs=`): the nearest; how many there were beside them is told
REMEMBERED_S = 4.0                      # a mob out of view is kept so long where it was last seen (config Track.offscreen_s)
NEAR_PX = 30.0                          # ... and forgotten before when all the places it can have reached, this many px more, are in the picture and it is not there
ABOUT_PX = 60.0                         # `Sight._about`: how far the picture may move before it looks again
HIGHEST_PX = R.hop_height(R.HOP_S / 2) + 1.0       # no mob that walks is higher over its floor
_new = tuple.__new__                    # (a NamedTuple made of a tuple: a third of the time)
FIRST = ("left", "right", "up", "down", "jump", "attack")


class Field(NamedTuple):
    """A number of the observation. `of`: where the Watcher has it from."""
    name: str
    unit: str
    low: float
    high: float
    of: str
    what: str


class Place(NamedTuple):
    """A floor or a rope of the map, as the client's file has it."""
    left: float
    top: float
    right: float
    bottom: float


def _fields(roles, potions, buffs, floors, ropes, kinds, bounds, mobs) -> tuple:
    far_x, far_y = bounds["right"] - bounds["left"] + 2 * W, bounds["bottom"] - bounds["top"] + 2 * H
    f = lambda *a: Field(*a)                                                                                            # noqa: E731
    us = [f("seen", "0 / 1", 0, 1, "Seen.us", "our name tag was read in this picture; 0: our place is the last one read"),
          f("x", "px", bounds["left"] - W, bounds["right"] + W, "Seen.us", "our feet on the map"),
          f("y", "px", bounds["top"] - H, 5000, "Seen.us", "our feet on the map; grows downward"),
          f("vx", "px/s", -2000, 2000, "Seen.us", "our speed sideways, over the last 0.2 s of places"),
          f("vy", "px/s", -2000, 2000, "Seen.us", "our speed downward"),
          f("standing", "0 / 1", 0, 1, "Seen.us", "on a floor"),
          f("in_air", "0 / 1", 0, 1, "Seen.us", "in the air"),
          f("on_rope", "0 / 1", 0, 1, "Seen.us", "on a rope or ladder"),
          f("floor", "number", 0, floors, "Seen.us", "the floor stood on last: env.floors[floor - 1]; 0: none yet"),
          f("rope", "number", 0, ropes, "Seen.us", "the rope hung on: env.ropes[rope - 1]; 0: none"),
          f("floor_left", "px", -far_x, far_x, "Seen.us", "from our feet to that floor's left end"),
          f("floor_right", "px", -far_x, far_x, "Seen.us", "... and to its right end"),
          f("facing", "-1 / 1", -1, 1, "own keys", "the way we look, a belief: by our walk keys and swings (neuro/facing.py)"),
          f("hp", "HP", 0, 99999, "Seen.us", "a hit shows 0.42 s after it"),
          f("hp_max", "HP", 1, 99999, "Seen.us", ""),
          f("mp", "MP", 0, 99999, "Seen.us", ""),
          f("mp_max", "MP", 1, 99999, "Seen.us", ""),
          f("exp", "EXP", 0, 1e9, "Seen.us", "got since the start"),
          f("view_left", "px", -far_x, far_x, "Seen.view", "from our feet to the picture's left side; the picture is 1366 x 700"),
          f("view_top", "px", -far_y, far_y, "Seen.view", "... and to its top"),
          f("late", "s", 0, 1, "Seen.t", "how old the player believes the picture is, his hand's delay in it (the bot's own estimate)")]
    us += [f(f"potions {r}", "number", 0, 9999, "Seen.us", "left on that key") for r in potions]
    us += [f(f"buff {b}", "s", 0, 9999, "own buffs", "how long it still runs; 9999: always") for b in buffs]
    us += [f("hidden", "0 / 1", 0, 1, "Look.icon", "Dark Sight's icon is on the picture")] if "hide" in roles else []
    us += [f(f"key {r}", "0 / 1", 0, 1, "own keys", "down now") for r in roles]
    us += [f("mobs", "number", 0, 999, "Seen.mobs", "how many mobs the player knows of, also the ones that have no slot here")]
    mob = lambda k: [f(f"mob{k} there", "0 / 1", 0, 1, "Seen.mobs", "the slot is used; the mobs stand in the order of their distance"),           # noqa: E731
                     f(f"mob{k} number", "number", 0, 1e7, "Seen.mobs", "the player's own count: the same mob keeps it while it is known"),
                     f(f"mob{k} kind", "number", 0, kinds, "Seen.mobs", "env.kinds[kind - 1], the client's mob id"),
                     f(f"mob{k} dx", "px", -far_x, far_x, "Seen.mobs", "from our feet to its feet, + = right"),
                     f(f"mob{k} dy", "px", -far_y, far_y, "Seen.mobs", "... + = below us"),
                     f(f"mob{k} floor", "number", 0, floors, "Seen.mobs", "env.floors[floor - 1]"),
                     f(f"mob{k} unseen", "s", 0, REMEMBERED_S, "Seen.mobs", "0: it is in the picture; else so long ago it was, and dx, dy are of then"),
                     f(f"mob{k} hit", "0 / 1", 0, 1, "Seen.mobs", "it is being thrown back or held by a hit"),
                     f(f"mob{k} dying", "0 / 1", 0, 1, "Seen.mobs", "it falls"),
                     f(f"mob{k} hp_known", "0 / 1", 0, 1, "Seen.mobs", "we have hit it and its HP meter was read"),
                     f(f"mob{k} hp", "share", 0, 1, "Seen.mobs", "what the meter showed of its HP; 0 while not known")]
    return tuple(us + [q for k in range(mobs) for q in mob(k)])


MOB_FIELDS = 11


class Known:
    """A mob as the player remembers it: his own number for it, its Mob of the last picture it was in, when that was; `old`: an HP share that was there before he knew it."""
    __slots__ = ("number", "mob", "t", "old")

    def __init__(self, number, mob, t):
        self.number, self.mob, self.t, self.old = number, mob, t, mob.hp


class Watcher:
    """look.Seen -> the numbers of `Env.fields`. It has no world and is handed none: what it does not get it cannot tell."""

    def __init__(self, roles, potions, buffs, always, floors: dict, spans, kinds: dict, speeds: dict, mobs: int, hide: bool):
        """`floors`: a floor's id -> its number; `spans`: their Places; `kinds`: the client's id -> its number; `speeds`: ... -> px/s."""
        self.roles, self.potions, self.buffs, self.always, self.floors, self.spans, self.kinds, self.speeds, self.slots, self.hide = roles, potions, buffs, always, floors, spans, kinds, speeds, mobs, hide
        self._down: dict = {}                                   # keys down -> their columns
        self.clear()

    def clear(self) -> None:
        self.known, self.count, self.floor, self.ever = {}, 0, 0, False

    def tell(self, seen, young, until: dict, icon: bool, down) -> list:
        """`young`: the mobs that fade in and are not told yet; `until`: our buffs that run -> until when; `icon`: Dark Sight's; `down`: our keys down now."""
        u, view = seen.us, seen.view
        (x0, y0, _, _), _ = view
        self.ever = self.ever or seen.at is not None
        if self.ever:
            x, y, place = u["x"], u["y"], u["place"]
        else:                                                   # (our tag was never read yet: we are somewhere in the picture)
            x, y, place = x0 + W / 2, y0 + H / 2, None
        rope = 0
        if place == "rope":
            rope = -u["node"]
        elif place == "stand":
            self.floor = self.floors.get(u["node"], self.floor)
        lo, hi = (self.spans[self.floor - 1].left - x, self.spans[self.floor - 1].right - x) if self.floor else (0.0, 0.0)
        out = [1.0 if u["seen"] else 0.0, x, y, *((u["vx"], u["vy"]) if self.ever else (0.0, 0.0)), place == "stand", place == "air", place == "rope", self.floor, rope, lo, hi, u["facing"],
               *u["hp"], *u["mp"], u["exp"], x0 - x, y0 - y, seen.arrival - seen.t]
        slots = u["slots"]
        out += [slots[r]["amount"] or 0 for r in self.potions]
        out += [9999.0 if b in self.always else max(0.0, until.get(b, -math.inf) - seen.t) for b in self.buffs]
        if self.hide:
            out.append(icon)
        if down not in self._down:
            self._down[down] = [r in down for r in self.roles]
        out += self._down[down]
        known, t = self.known, seen.arrival
        self._know(seen.mobs, young, t, view)
        out.append(len(known))
        near = []
        for k in known.values():
            m = k.mob
            dx, dy = m.x - x, m.y - y
            near.append((dx * dx + dy * dy, k.number, dx, dy, k))
        near.sort()
        kinds, floors = self.kinds, self.floors
        for _, number, dx, dy, k in near[:self.slots]:
            _, kind, _, _, node, state, _, hp, _, _ = k.mob
            if hp is None or hp == k.old:
                told, hp = 0.0, 0.0
            else:
                told = 1.0
            if k.t == t:
                out += (1.0, number, kinds[kind], dx, dy, floors.get(node, 0), 0.0, state == "hit", state == "dying", told, hp)
            else:
                out += (1.0, number, kinds[kind], dx, dy, floors.get(node, 0), t - k.t, 0.0, 0.0, told, hp)
        return out

    def _know(self, mobs, young, t: float, view) -> None:
        """The mobs in the picture, and the ones that were in it and have left it."""
        known, n = self.known, 0
        for m in mobs:
            i = m.id
            if m.state in ("offscreen", "hidden") or i in young:            # (what the engine knows of it is not looked at)
                continue
            n += 1
            k = known.get(i)
            if k is None:
                self.count += 1
                known[i] = Known(self.count, m, t)
            else:
                k.mob, k.t = m, t
        if n != len(known):
            for i in [i for i, k in known.items() if k.t != t and self._gone(k, t, view)]:
                del known[i]

    def _gone(self, k: Known, t: float, view) -> bool:
        m, ago = k.mob, t - k.t
        if m.state == "dying" or ago > REMEMBERED_S:
            return True
        reach, y = NEAR_PX + self.speeds[m.kind] * ago, m.y - MIDDLE_PX
        return in_view(m.x - reach, y, view) and in_view(m.x + reach, y, view)


class Sight(Look):
    """look.Look, cheaper: the mobs out of the picture, which Look gives as "offscreen", are not put into `Seen`; our own place is found by the tracker's rule for one point (`Alone`). All else is
    Look's to the bit, its luck too (tests/test_sim_env.py)."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.track = Alone(self.w.map.graph, self.track.cfg)
        self.aimed, self.near, self.of = [], [], None           # the mobs a cast was given; the ones that can be in the picture, and for which mobs and corner that was found

    def _events(self) -> None:
        for e in self.w.events[self._read:]:
            if e.what == "target" and e.mob not in self.aimed:
                self.aimed = sorted((*self.aimed, e.mob))
        super()._events()

    def _about(self, x0: float, y0: float) -> list:
        """The mobs whose floors reach into the picture or within ABOUT_PX of it: found anew when a mob came or went, or the picture has moved so far."""
        w, of = self.w, self.of
        if of is None or of[0] != w._next_id + w.crossed or of[1] != len(w.mobs) or abs(of[2] - x0) > ABOUT_PX or abs(of[3] - y0) > ABOUT_PX:         # (or walked over to another floor)
            self.of = w._next_id + w.crossed, len(w.mobs), x0, y0
            a, b, c, d = x0 - ABOUT_PX, y0 + MIDDLE_PX - ABOUT_PX, x0 + W + ABOUT_PX, y0 + H + MIDDLE_PX + HIGHEST_PX + ABOUT_PX
            self.near = [m for m in w.mobs.values() if m.hi >= a and m.lo < c and (m.kind.flies or m.floor.low >= b and m.floor.high < d)]
        return self.near

    def take(self) -> None:
        w = self.w
        if self._read != len(w.events):
            self._events()
        view, mobs, hps, t = self.view(), [], {}, w.t
        off = self._wanders()
        for i in self.aimed:                                    # (the meters' luck is drawn at their steps, wherever the mob is: Look's draws)
            m = w.mobs.get(i)
            if m is None:
                self.aimed = [j for j in self.aimed if j != i]
            elif m.tells:
                left, at = w._meter(m, t)
                if left is not None:
                    hps[i] = self._meter(_new(Shown, (i, left, at, m.hp_max)))
        (x0, y0, x1, y1), windows = view
        near = self._about(x0, y0)
        y0, y1 = y0 + MIDDLE_PX, y1 + MIDDLE_PX                 # (of feet)
        (left, top, right, low), (_, _, _, low2), (_, high3, _, _) = windows            # (most mobs stand where no window can be: between the upper two and the hotkeys, right of the minimap)
        low, low2, high3 = low + MIDDLE_PX, low2 + MIDDLE_PX, high3 + MIDDLE_PX
        for m in near:
            if t < m.born + BORN_S - 1e-9 and m.born > 0:
                continue
            if t < m.until:                                     # (World.x and World.y, for a mob that goes on as it does: most of what a picture costs)
                x = m.x + m.v * (t - m.since)
                x = m.lo if x < m.lo else m.hi if x > m.hi else x
            else:
                x = w.x(m, t)
            told = (x + m.v * off + 0.5) // 1.0                 # (as Look tells it: with the picture's wander, in whole px)
            if told < x0 or told >= x1:
                continue
            f, phase = m.floor, m.phase
            y = w.y(m, t) if m.up or phase == HOP or m.kind.flies else f.ys[0] + f.slope[0] * (x - f.xs[0]) if len(f.xs) == 2 else f.y(x)
            x, y = told, (y + 0.5) // 1.0
            if y0 <= y < y1 and (low <= y < high3 or x >= right and low2 <= y < high3 or in_view(x, y - MIDDLE_PX, view)):
                i = m.id
                state = "dying" if phase == DYING else "hit" if phase == SLIDE or phase == HELD else "live"
                mobs.append(_new(Mob, (i, m.kind.id, x, y, m.node, state, phase != DYING, hps.get(i), True, 0.0)))          # (its speed is no field of ours: two looks give it)
        b = w.body_now()
        us = _new(Us, (b.x, b.y, PLACE[b.mode], b.node, w.node, w.facing, b.vx, b.vy, w.hp, w.hp_max, w.mp, w.mp_max, w.exp, w.potions))
        if self.covers is not None:
            mobs = self.covers.of(mobs, b.x, b.y)
        self.pictures.append((self.n, self._us(_new(Now, (t, us)), off), mobs, view))
        self.n += 1

    def arrive(self, t: float) -> None:
        """(Nobody here asks for the news: whom `births` still holds is not told yet.)"""
        self._now, self._news = self.pictures.popleft(), []
        if self.births and self.births[0][0] <= t:
            self.births = [x for x in self.births if x[0] > t]
        self.late.step()
        self.L = self.late.L


class Shown(NamedTuple):
    """What Look._meter reads of a mob."""
    id: int
    meter: int
    meter_at: float
    hp_max: int


class Us(NamedTuple):
    """What Look._us reads of us."""
    x: float
    y: float
    place: str
    node: int
    floor: int
    facing: int
    vx: float
    vy: float
    hp: int
    hp_max: int
    mp: int
    mp_max: int
    exp: int
    potions: dict


class Now(NamedTuple):
    """What Look._us reads of a world's state."""
    t: float
    us: Us


class _Lists:
    """What Place.update asks of numpy: it makes arrays of one number each, for `Graph.place`; `One.place` reads them as they are."""
    array = staticmethod(lambda v: v)


class Alone(TrackPlace):
    """track/us.py's Place with its two sums on arrays done for the one point it always has: a third of the time, the same numbers. Its `update` is the tracker's own code."""
    update = FunctionType(TrackPlace.update.__code__, {**TrackPlace.update.__globals__, "np": _Lists}, "update", TrackPlace.update.__defaults__)

    def __init__(self, graph, cfg):
        super().__init__(graph, cfg)
        self.g = One.of(graph)

    def _velocity(self, t):
        pts = [p for p in self.hist if t - p[0] <= VEL_S]
        n = len(pts)
        if n < 2 or pts[-1][0] - pts[0][0] < 0.05:
            return 0.0, 0.0
        if n > 7:                                               # (from 8 on numpy adds in another order)
            return super()._velocity(t)
        s = 0.0                                                 # (not `sum`: Python's own rounds better than numpy's)
        for p in pts:
            s += p[0]
        mean = s / n
        den = vx = vy = 0.0
        for a, x, y in pts:
            a -= mean
            den, vx, vy = den + a * a, vx + a * x, vy + a * y
        den = den or 1e-9
        return vx / den, vy / den


class One:
    """A map's graph, with `place` for one climbing thing (track/graph.py Graph.place, its rule and its table; the rest is the graph's own)."""
    _of: dict = {}

    @classmethod
    def of(cls, graph) -> "One":
        q = cls._of.get(id(graph))
        if q is None or q.graph is not graph:
            q = cls._of[id(graph)] = cls(graph)
        return q

    def __init__(self, graph):
        self.graph, self._rows, self._most = graph, {}, len(graph._T) - 1
        self._ropes = [(float(x), float(lo), float(hi)) for x, lo, hi in zip(graph.rope_x, graph._rlo, graph._rhi)]

    def __getattr__(self, name):
        return getattr(self.graph, name)

    def _row(self, r: int) -> tuple:
        """Of the table's row: its surfaces (number, y at the whole x, slope, node, how near, its rise a px), the nothing under them all last; are two so near each other; is a rope near."""
        v, n = self.graph._T[r].tolist(), self.graph._K1
        out = self._rows[r] = [(k, v[k], v[n + k], int(v[2 * n + k]), v[3 * n + k], v[4 * n + k]) for k in range(n) if v[k] != math.inf], v[-2], v[-1]
        return out

    def place(self, xs, ys, dx, dy, last, last_from, climb) -> Placed:
        g, x, y = self.graph, float(xs[0]), float(ys[0])
        i = int(x - g._roff)
        r = min(max(i, 0), self._most)
        surfaces, close, rope = self._rows.get(r) or self._row(r)
        part, on, under, near, first = x - g._roff - i, None, None, math.inf, math.inf
        for q in surfaces:                                      # the nearest within its tolerance; the first at or under the feet
            d = y - (part * q[2] + q[1])
            ad = -d if d < 0 else d
            if ad < near and ad <= q[4]:
                on, near, off = q, ad, d
            if d <= EPS and ad < first:
                under, first, deep = q, ad, d
        if on is not None:
            if close:                                           # (of two the last frame's node)
                for q in surfaces:
                    d = y - (part * q[2] + q[1])
                    if q[3] == last[0] and abs(d) <= q[4]:
                        on, off = q, d
                        break
            if abs(dy[0]) <= g._step + math.ceil(on[5] * abs(dx[0]) - EPS):
                node = (on[3],)
                return Placed((STAND,), node, node, (off,))
        if climb[0] and rope:
            ropes = [(abs(x - rx), j) for j, (rx, lo, hi) in enumerate(self._ropes) if abs(x - rx) <= g._rtol and lo <= y <= hi]
            if ropes:
                j = min(ropes)[1]
                return Placed((ROPE,), (-1 - j,), (-1 - j,), (x - self._ropes[j][0],))
        return Placed((AIR,), (under[3],), last_from, (math.nan if under[3] == NONE else deep,))


class Player:
    """One world, the eye on it, and the hand that presses there."""

    def __init__(self, env: "Env", settings: Settings):
        self.env, self.world = env, World(settings)
        self.watcher = Watcher(*env.watch(self.world))
        self.why, self.look = "not begun", None

    def begin(self, seed: int) -> list:
        env, w = self.env, self.world.reset(seed)
        self.look = Sight(Eye(w), env.names, env.cfg, fps=FPS)
        self.n, self.down, self.sent, self.why, self.read, self.heard, self.until, self.told = 0, frozenset(), [], None, 0, 0, {}, []
        self.watcher.clear()
        self.row = self._see()
        return self.row

    def _to(self, t: float) -> None:
        """The world on to t, and the pictures that will be shown later taken on the way."""
        look, eye = self.look, self.look.eye
        while (due := look.due) <= t + 1e-9:
            eye.run(due)
            look.take()
        eye.run(t)

    def step(self, keys) -> list:
        """-> what the world told meanwhile."""
        if self.why is not None:
            if self.look is None:
                raise RuntimeError("no episode yet: reset first")
            return []
        w, env = self.world, self.env
        try:
            if keys != self.down:
                t = self.n / FPS + env.hands
                self._to(t)
                for role in env.roles:
                    if role in self.down and role not in keys:
                        self._press(t, role, False)
                for role in env.roles:
                    if role in keys and role not in self.down:
                        self._press(t, role, True)
                self.down = keys
            self.n += 1
            self.row = self._see()
        except Fell:
            self.why = "fell"
        new = []
        if len(w.events) != self.read:
            new, self.read = w.events[self.read:], len(w.events)
        if self.why is None and (w.dead != math.inf or self.n / FPS >= w.settings.seconds - 1e-9):
            self.why = "death" if w.dead != math.inf and w.settings.again_s is None else "time" if self.n / FPS >= w.settings.seconds - 1e-9 else None
        return new

    def _press(self, t: float, role: str, down: bool) -> None:
        self.look.eye.key(t, role, down)
        self.sent.append({"t": t, "key": role, "down": down})

    def _own(self) -> None:
        """Our own buffs, as the tracker has them: from the key they were cast with, as long as the character's file says; they are known when the picture shows their MP gone."""
        ev = self.world.events
        for e in ev[self.heard:]:
            if e.what == "buff" and e.name in self.world.sheet.buffs:
                self.told.append((e.t + self.look.D, e.name, e.until))
        self.heard = len(ev)

    def _see(self) -> list:
        t, look = self.n / FPS, self.look
        self._to(t)
        look.arrive(t)
        if self.heard != len(self.world.events):
            self._own()
        keys = []
        if self.sent:
            until = t - look.L
            keys, self.sent = [e for e in self.sent if e["t"] <= until], [e for e in self.sent if e["t"] > until]
        seen = look.tell(t, keys)
        while self.told and self.told[0][0] <= t:
            _, name, until = self.told.pop(0)
            self.until[name] = -math.inf if until is None else until
        return self.watcher.tell(seen, {e["id"] for _, e in look.births} if look.births else (), self.until, look.icon(t) if look.icons else False, self.down)


class Env:
    def __init__(self, settings: Settings, worlds: int = 1, mobs: int = MOBS, hands: float = HANDS_S, teacher: bool = False):
        """`worlds`: so many of these settings beside each other, each with luck of its own. `mobs`: slots for mobs in an observation. `hands`: s from a picture's arrival to the keys chosen on it.
        (Settings.player is not read: the caller is the player.)"""
        if not 0 <= hands < 1 / FPS:
            raise ValueError(f"hands = {hands}: from 0 to under a step, {1 / FPS:.4f} s")
        self.settings, self.hands, self.cfg, self._teacher, self._mobs = settings, hands, Config(), teacher, mobs
        first = World(settings)
        m, sheet = first.map, first.sheet
        self.buffs = tuple(sheet.buffs)
        self.potions = tuple(sheet.potions)
        self.roles = (*FIRST, *self.potions, *(f"buff:{b}" for b in self.buffs), *(("hide",) if sheet.hide is not None else ()))
        self.names = {r: r for r in self.roles}                 # (look.py asks for a role's key; here it is the role itself)
        self._ids = sorted(m.terrain.floors)
        fl = [m.terrain.floors[i] for i in self._ids]
        self.floors = tuple(Place(float(f.left), float(min(f.ys)), float(f.right), float(max(f.ys))) for f in fl)
        g = m.graph
        self.ropes = tuple(Place(float(x), float(a), float(x), float(b)) for x, a, b in zip(g.rope_x, g.rope_top, g.rope_bottom))
        self.kinds = tuple(sorted(first.kinds))
        self.fields = _fields(self.roles, self.potions, self.buffs, len(self.floors), len(self.ropes), len(self.kinds), g.bounds, mobs)
        self.players = [Player(self, settings) for _ in range(worlds)]
        self.obs = np.zeros((worlds, len(self.fields)), np.float32)
        self._long = [0] * worlds                               # how much of each row is written
        self._seed, self._sets = settings.seed, {}

    def watch(self, w: World) -> tuple:
        """What a Watcher is told once: the character's keys and the map's own numbers."""
        s = w.sheet
        return (self.roles, self.potions, self.buffs, frozenset(s.always), {i: n for n, i in enumerate(self._ids, 1)}, self.floors, {k: n for n, k in enumerate(self.kinds, 1)},
                {k: q.v for k, q in w.kinds.items()}, self._mobs, s.hide is not None)

    @property
    def worlds(self) -> int:
        return len(self.players)

    @property
    def why(self) -> tuple:
        return tuple(p.why for p in self.players)

    def index(self, name: str) -> int:
        """The column of a field."""
        return next(i for i, f in enumerate(self.fields) if f.name == name)

    def reset(self, seed: int | None = None, only=None) -> np.ndarray:
        """A new episode in every world, or in the worlds `only`. `seed`: the first one's, the others get the next ones; None: on from the last seed given out (at first the settings')."""
        self._seed = self._seed if seed is None else seed
        for i in range(self.worlds) if only is None else only:
            self._write(i, self.players[i].begin(self._seed))
            self._seed += 1
        return self.obs.copy()

    def step(self, keys) -> tuple:
        """`keys`: for each world the roles that are down for this step. -> (the observations, each world's events of this step, which worlds have ended). A world that has ended stands still until
        `reset(only=)`."""
        if len(keys) != len(self.players):
            raise ValueError(f"{len(keys)} sets of keys for {len(self.players)} worlds")
        events = []
        for i, (p, k) in enumerate(zip(self.players, keys)):
            events.append(p.step(self._set(k)))
            self._write(i, p.row)
        return self.obs.copy(), events, np.array([p.why is not None for p in self.players])

    def _set(self, keys) -> frozenset:
        k = keys if type(keys) is frozenset else frozenset((keys,) if isinstance(keys, str) else keys)
        if k not in self._sets:
            if k - set(self.roles):
                raise ValueError(f"no such role: {', '.join(map(str, sorted(k - set(self.roles), key=str)))}; there are {', '.join(self.roles)}")
            self._sets[k] = k
        return k

    def _write(self, i: int, row: list) -> None:
        out, n = self.obs[i], len(row)
        out[:n] = row
        if n < self._long[i]:                                   # (a slot that is not used any more)
            out[n:self._long[i]] = 0.0
        self._long[i] = n

    def teacher(self, i: int = 0):
        """The engine's whole state of a world now (world.State): what nobody sees. For a teacher's input in training only."""
        if not self._teacher:
            raise PermissionError("the engine's state is no part of the observation; Env(teacher=True) gives it to a teacher")
        return self.players[i].world.state()


__all__ = ["Env", "Field", "Place", "Watcher", "FPS", "MOBS"]
