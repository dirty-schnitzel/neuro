"""OUR BODY MOVED BY ITS KEYS (PLAN-movement V8, step MV-2): the game's rules (config `Body`, each with its line in docs/game_rules.md)
with the character's own speeds (the facts registry: `motion_of`). No picture, no brain, no clock of its own.

    m = Terrain(graph, cfg)                     the map as a body meets it: floors, the walls that stop us, the map's sides, ropes
    log = KeyLog();  log.key(t, "jump", True)   every key of ours, on the keys' clock;  log.hold(t0, t1): a swing or a buff's action
    b = Body(m, log, motion_of(registry), lag)  `lag`: the seconds from a key to its effect. The body's time t is the EFFECT's time (the
                                                picture's, with the delay in `lag`): a key of time k acts at k + lag
    b.put(STAND, x, y, node=n);  b.run(t)       on to time t
    forecast(b)                                 where the flight under way ends (or, with log=log.plan([...]), the planned one's)
    f = Follow(m, log, motion, lag)             the model BESIDE THE TRACKER: f.look(t, (x, y) or None, place, node) -> a flag when the
                                                two part; f.where(): our place while our tag is hidden
    d = Delay(start);  d.jump(key_t, looks)     the key-to-picture delay measured by the run's own level jumps

THE THREE USES (V8): the forecast before a key; the expectation during a move; the flight for the link builder and the simulator.

HOW IT MOVES. Between two events nothing but constant accelerations acts, so every stretch is solved, not stepped: a landing, a catch, a
wall, a floor's end, the top of a jump and the speed's limit each cut the stretch at their exact moment. The result does not depend on how
often `run` is called; `step_s` only bounds a stretch.
  ground   the walk key's push up to the walk speed, the drag with none or in a swing (A1), along the foothold (A2); a floor that goes on
           within `same_px` is walked onto, a wall stops us, off an open end we fall with the walk's speed
  jump     at its key + lag, a short press counts; the side down `kick_s` after the key gives its kick (A3); a key in a swing is lost but
           for the swing's last moment, a key in the air is lost; one down long at a landing jumps again (A5)
  air      gravity to the fall's cap (A4), nothing steers. WE LAND where the feet come from above a surface to under it - a floor passed on
           the way up is not landed on, a slope that rises into our flight is
  drop     down + jump (A6): refused by a `forbidFallDown` foothold and with no floor within `drop_deep_px`
  ropes    (A7) in the air caught from the jump's top on, with up (or down) held and no swing; the pull onto it; the climb; out at its top
           the feet stand a moment; a leap needs a side and no down; a swing holds the climb
  a throw  by a mob's hit (B2): the owner calls it (`throw`), nothing in the keys tells it. Not off a rope
"""
from __future__ import annotations

import bisect
import math
import statistics
from collections import deque
from typing import NamedTuple

import numpy as np

from ..config import Body as Rules

STAND, AIR, ROPE = 0, 1, 3              # the tracker's own numbers (track/graph.py)
MOVES = ("left", "right", "up", "down", "jump")
# config `Body`'s fields that are the model's own and no rule of the game
OURS = ("step_s", "unsure_px", "spread_s", "climb_told", "flag_px", "flag_looks", "seat_looks", "seat_s", "blind_s", "hidden_s", "pull", "pull_v", "feet_px",
        "delay_n", "delay_rms_px", "delay_looks", "delay_most_s", "link_px", "link_edge_px")
INF = math.inf
EPS = 1e-9                              # s and px of rounding slack
OUT = 1e-6                              # px past a floor's end where a fall off it begins
CELL = 64                               # px: the width of the map's columns (which floors are over an x)


class Motion(NamedTuple):
    walk: float                         # px/s
    climb: float
    jump: float                         # px/s up at the take-off
    gravity: float                      # px/s^2


def motion_of(facts) -> Motion:
    """The character's, as it is now (a buff changes it): the registry's."""
    return Motion(*(float(facts[k]) for k in ("us.walk_speed", "us.climb_speed", "us.jump_speed", "game.gravity")))


# ---------------------------------------------------------------------------------------------------- the keys
class KeyLog:
    """Our movement keys and the swings, on the keys' clock, in time order."""

    def __init__(self):
        self.ev: list = []                                          # (t, key, down)
        self.by: dict = {k: [] for k in MOVES}                      # key -> [(t, down)]
        self.holds: list = []                                       # (from, until) of every swing and buff action

    def key(self, t: float, key: str, down: bool) -> None:
        if key in self.by:
            bisect.insort(self.ev, (t, key, down), key=lambda e: e[0])
            bisect.insort(self.by[key], (t, down), key=lambda e: e[0])

    def hold(self, t0: float, t1: float) -> None:
        bisect.insort(self.holds, (t0, t1))

    def at(self, t: float) -> dict:
        """key -> since when it is down, of the keys down at t."""
        out = {}
        for k, v in self.by.items():
            i = bisect.bisect_right(v, t, key=lambda e: e[0]) - 1
            if i >= 0 and v[i][1]:
                while i and v[i - 1][1]:                            # (a key-down told twice: the first)
                    i -= 1
                out[k] = v[i][0]
        return out

    def swing(self, t: float) -> float | None:
        """The end of the swing running at t; None."""
        h = self.holds
        if not h or h[-1][1] <= t and (len(h) < 2 or h[-2][1] <= t) and (len(h) < 3 or h[-3][1] <= t) and (len(h) < 4 or h[-4][1] <= t) and h[-1][0] <= t:
            return None                                             # (nearly always: they are all over)
        i = bisect.bisect_right(self.holds, (t, INF))
        return max((b for a, b in self.holds[max(0, i - 4):i] if a <= t < b), default=None)

    def next(self, t: float) -> float:
        """The next moment after t at which a key or a swing changes."""
        if (not self.ev or self.ev[-1][0] <= t) and (not self.holds or self.holds[-1][0] <= t):
            return self.swing(t) or INF
        i = bisect.bisect_right(self.ev, t, key=lambda e: e[0])
        j = bisect.bisect_right(self.holds, (t, INF))
        return min(self.ev[i][0] if i < len(self.ev) else INF, self.holds[j][0] if j < len(self.holds) else INF, self.swing(t) or INF)

    def plan(self, keys=(), holds=(), tail: float = 5.0) -> "KeyLog":
        """A copy of the last `tail` seconds with planned keys (t, key, down) and swings: for a forecast."""
        q = KeyLog()
        t0 = min([e[0] for e in (self.ev[-1:] + list(keys))], default=0.0) - tail
        q.ev = self.ev[bisect.bisect_left(self.ev, t0, key=lambda e: e[0]):]
        q.by = {k: v[max(0, bisect.bisect_left(v, t0, key=lambda e: e[0]) - 1):] for k, v in self.by.items()}
        q.holds = self.holds[-8:]
        for e in keys:
            q.key(*e)
        for h in holds:
            q.hold(*h)
        return q


# ---------------------------------------------------------------------------------------------------- the map
class Floor:
    __slots__ = ("id", "left", "right", "xs", "ys", "slope", "open_left", "open_right", "forbid", "high", "low")

    def __init__(self, i, xs, ys, open_left, open_right, forbid):
        self.id, self.xs, self.ys, self.left, self.right = i, xs, ys, xs[0], xs[-1]
        self.slope = [(b - a) / (q - p) for p, q, a, b in zip(xs, xs[1:], ys, ys[1:])]
        self.open_left, self.open_right, self.forbid = open_left, open_right, forbid
        self.high, self.low = min(ys) - 1.0, max(ys) + 1.0          # (a flight that stays over or under all of it does not meet it)

    def piece(self, x: float, way: int = 1) -> int:
        """The foothold at x; at a corner the one on the side `way`."""
        i = bisect.bisect_right(self.xs, x) if way >= 0 else bisect.bisect_left(self.xs, x)
        return min(max(i - 1, 0), len(self.xs) - 2)

    def y(self, x: float) -> float:
        x = min(max(x, self.left), self.right)
        k = self.piece(x)
        return self.ys[k] + self.slope[k] * (x - self.xs[k])


class RopeOf(NamedTuple):
    x: float
    top: float
    bottom: float
    node: int                           # the floor its top leads out to; 0: none


class Terrain:
    """The map as a body meets it: the tracker's own nodes (track/graph.Graph), and THE WALLS THAT RISE OVER A FLOOR'S END, each with all the
    pieces it is stacked of - the client's 25 px stubs that hang under a floor's end stop nothing (the user flies through them:
    PLAN-movement, F on N5)."""

    def __init__(self, graph, cfg: Rules | None = None):
        self.cfg, self.graph = cfg or Rules(), graph
        self.floors = {}
        for k in range(graph.n_chains):
            i = int(graph.ids[k])
            o = graph.outline(i)
            self.floors[i] = Floor(i, o[3], o[4], bool(graph.open_left[k]), bool(graph.open_right[k]),
                                   [bool(v) for v in graph.seg_forbid[graph.seg_lo[k]:graph.seg_hi[k]]])
        self.ropes = [RopeOf(float(x), float(a), float(b), int(n)) for x, a, b, n in
                      zip(graph.rope_x, graph.rope_top, graph.rope_bottom, graph.rope_top_node)]
        self.walls = self._walls(graph.walls)
        self._wx = [w[0] for w in self.walls]
        xs = [v for f in self.floors.values() for v in (f.left, f.right)] + [float(w.x1) for w in graph.walls]
        lo, hi = (min(xs), max(xs)) if xs else (0.0, 0.0)
        self.left, self.right = lo + self.cfg.side_px, hi - self.cfg.side_px
        self._x0 = lo
        self._cells = [[] for _ in range(int((hi - lo) // CELL) + 1)]
        for f in self.floors.values():
            for c in range(int((f.left - lo) // CELL), int((f.right - lo) // CELL) + 1):
                self._cells[c].append(f)

    def _walls(self, walls) -> list:
        """-> [(x, top, bottom, the way it stops a body that is on its very line: +1 right, -1 left; 0: it closes floors on both sides)]"""
        ends = [(f.left, f.ys[0], -1) for f in self.floors.values()] + [(f.right, f.ys[-1], 1) for f in self.floors.values()]
        out, stack = [], None
        for w in sorted((float(w.x1), float(w.y1), float(w.y2)) for w in walls):
            if stack is not None and w[0] == stack[0] and w[1] <= stack[2]:
                stack[2] = max(stack[2], w[2])
            else:
                stack = list(w)
                out.append(stack)
        by = [(s, {way for x, y, way in ends if abs(s[0] - x) <= 2 and s[1] < y - 2 <= s[2]}) for s in out]
        return [(*s, sum(ways)) for s, ways in by if ways]

    def y(self, node: int, x: float) -> float:
        return self.floors[node].y(x)

    def over(self, a: float, b: float) -> list:
        """The floors that may lie over x in [a, b]."""
        i, j = int((a - self._x0) // CELL), int((b - self._x0) // CELL)
        n = len(self._cells)
        if i == j:
            return self._cells[i] if 0 <= i < n else []
        out = []
        for c in range(max(i, 0), min(j, n - 1) + 1):
            out += [f for f in self._cells[c] if f not in out]
        return out

    def below(self, node: int, x: float, y: float) -> bool:
        """Is there a floor under us that down + jump drops to? (A6)"""
        return any(f.id != node and f.left <= x <= f.right and y + 4 < f.y(x) <= y + self.cfg.drop_deep_px for f in self.over(x, x))


# ---------------------------------------------------------------------------------------------------- the body
def _root(a: float, b: float, c: float) -> float:
    """The moment the quadratic a t^2 + b t + c comes from under 0 to over it (a >= 0); inf: never from now on."""
    if a <= 0:
        return -c / b if b > 0 else INF
    q = b * b - 4 * a * c
    if q < 0:
        return INF
    s = math.sqrt(q)
    return (-b + s) / (2 * a) if b <= 0 else -2 * c / (b + s)       # (the same root, without the cancellation)


class Body:
    __slots__ = ("map", "log", "motion", "lag", "c", "mode", "x", "y", "vx", "vy", "node", "t", "held", "kt", "through", "tout", "wall", "doubt", "why")

    def __init__(self, terrain: Terrain, log: KeyLog, motion: Motion, lag: float, cfg: Rules | None = None):
        self.map, self.log, self.motion, self.lag, self.c = terrain, log, motion, float(lag), cfg or terrain.cfg
        self.t, self.held, self.kt = 0.0, {}, -INF
        self.put(AIR, 0.0, 0.0)

    def put(self, mode: int, x: float, y: float, vx: float = 0.0, vy: float = 0.0, node: int = 0) -> None:
        """Set where it is; its time and its keys stay."""
        self.mode, self.x, self.y, self.vx, self.vy, self.node = mode, float(x), float(y), float(vx), float(vy), node
        self.through, self.tout, self.wall, self.doubt, self.why = 0, -INF, 0, False, "put"

    def sync(self, t: float | None = None) -> None:
        """Its keys = the ones down now (at t); the presses until now are not acted on."""
        if t is not None:
            self.t = float(t)
        self.kt = self.t - self.lag + EPS
        self.held = self.log.at(self.kt)

    def clone(self, log: KeyLog | None = None) -> "Body":
        q = Body.__new__(Body)
        for a in Body.__slots__:
            setattr(q, a, getattr(self, a))
        q.held = dict(self.held)
        if log is not None:
            q.log = log
        return q

    # ------------------------------------------------------------------ time
    def run(self, until: float) -> None:
        idle = 0
        while True:
            self._keys()
            left = until - self.t
            if left <= EPS:
                self.t = max(self.t, until)
                return
            if self.mode == STAND and not self.vx and (not self.held or self.held.keys() == {"jump"}) and self.log.next(self.kt) + self.lag > until + EPS:
                self.t = until                                      # (standing with no key to come: nothing moves)
                self._keys()
                return
            # (on the ground with neither up nor down a stretch is solved whole: only a rope beside a walk is looked for step by step)
            most = 1.0 if self.mode == STAND and "up" not in self.held and "down" not in self.held else self.c.step_s
            h = min(left, most, max(self.log.next(self.kt) + self.lag - self.t, 0.0) or left)
            used = (self._ground if self.mode == STAND else self._rope if self.mode == ROPE else self._air)(h)
            idle = 0 if used > 0 else idle + 1
            self.t += used if idle < 50 else min(h, 1e-4)           # (two events that undo each other at one moment: time goes on)

    def _keys(self) -> None:
        """The key events due by now."""
        due = self.t - self.lag + EPS
        ev = self.log.ev
        if not ev or ev[-1][0] <= self.kt:
            self.kt = max(self.kt, due)
            return
        i = bisect.bisect_right(ev, self.kt, key=lambda e: e[0])
        while i < len(ev) and ev[i][0] <= due:
            t, k, down = ev[i]
            if down:
                self.held.setdefault(k, t)
                if k == "jump":
                    self._press(t)
            else:
                self.held.pop(k, None)
            i += 1
        self.kt = max(self.kt, due)

    @property
    def pinned(self) -> bool:
        return self.log.swing(self.kt) is not None

    @staticmethod
    def _side(held) -> int:
        return ("right" in held) - ("left" in held)

    # ------------------------------------------------------------------ the jump key
    def _press(self, t: float) -> None:
        """A jump key-down of time t takes effect."""
        c = self.c
        if self.mode == AIR:
            return
        side = self._side(self.log.at(t + c.kick_s))                # the keys down at the jump's moment
        if self.mode == ROPE:
            if side and "down" not in self.held:
                self.why = "leap"
                self._fly(side * c.leap_side * self.motion.walk, -c.leap_up * self.motion.jump)
            return
        end = self.log.swing(t)
        if end is not None and end - t > c.swing_late_s or self.t - self.tout <= c.rope_top_s:
            return
        if "down" not in self.held:
            self._take_off(side)
        elif not self._floor.forbid[self._floor.piece(self.x)] and self.map.below(self.node, self.x, self.y):
            self.why, node = "drop", self.node
            self._fly(0.0, -math.sqrt(2 * self.motion.gravity * c.drop_hop_px))
            self.through = node

    def _take_off(self, side: int) -> None:
        w, v = self.motion.walk, self.vx
        self.why = "jump"
        self._fly(max(-w, min(w, v + self.c.kick * w * side)) if side else v, -self.motion.jump)

    def _fly(self, vx: float, vy: float) -> None:
        """Into the air from where we are."""
        if self.mode == STAND:                                      # beside the wall that closes our floor's end
            f = self._floor
            self.wall = 1 if self.x >= f.right and not f.open_right else -1 if self.x <= f.left and not f.open_left else 0
        elif self.mode == ROPE:
            self.wall = 0
        self.mode, self.vx, self.vy, self.node, self.through, self.doubt = AIR, float(vx), float(vy), 0, 0, False

    def throw(self, side: int) -> None:
        """A mob's hit throws us to `side` (B2)."""
        if self.mode == ROPE:
            return
        c = self.c
        against = "left" if side > 0 else "right"
        self.why = "thrown"
        self._fly(side * c.throw_px_s * (c.throw_held if against in self.held else 1.0), -math.sqrt(2 * self.motion.gravity * c.throw_up_px))

    # ------------------------------------------------------------------ on the ground
    @property
    def _floor(self) -> Floor:
        return self.map.floors[self.node]

    def _ground(self, h: float) -> float:
        c, f = self.c, self._floor
        pinned = self.pinned
        if not pinned and ("up" in self.held or "down" in self.held) and self._grab_standing():
            return 0.0
        d = 0 if pinned else self._side(self.held)
        still = self.tout + c.rope_stand_s - self.t
        if still > EPS:
            d, h = 0, min(h, still)
        v, w = self.vx, self.motion.walk
        if d and v * d < 0:
            a, limit = d * c.walk_force, 0.0
        elif d and v * d < w:
            a, limit = d * c.walk_force, d * w
        elif d and v * d > w:
            a, limit = -d * c.walk_drag, d * w
        elif d:
            a, limit = 0.0, v
        elif v:
            a, limit = -math.copysign(c.walk_drag, v), 0.0
        else:
            return h
        if a and (limit - v) / a <= h:
            h, v1 = (limit - v) / a, limit
        else:
            v1 = v + a * h
        s = (v + v1) / 2 * h                                        # along the foothold
        way = 1 if (s or v or a) > 0 else -1
        end, is_open = (f.right, f.open_right) if way > 0 else (f.left, f.open_left)
        if self.x == end:
            return self._end(way, end, is_open, h)
        k = f.piece(self.x, way)
        level = 1.0 / math.hypot(1.0, f.slope[k])
        corner = f.xs[k + 1] if way > 0 else f.xs[k]
        room = abs(corner - self.x) / level
        if abs(s) >= room:
            q = math.sqrt(max(0.0, v * v + 2 * a * way * room))
            h = min(h, 2 * room / (abs(v) + q)) if abs(v) + q else h
            self.x, self.vx, self.y = corner, way * q, f.y(corner)
            return h
        self.x, self.vx = self.x + s * level, v1
        self.y = f.ys[k] + f.slope[k] * (self.x - f.xs[k])
        return h

    def _end(self, way: int, end: float, is_open: bool, h: float) -> float:
        """At our floor's end, walking on: the next floor, a wall, the fall."""
        x, y = end + way * OUT, self.y
        near = [(abs(q.y(x) - y), q.id) for q in self.map.over(x, x) if q.id != self.node and q.left <= x <= q.right]
        if near and min(near)[0] <= self.c.same_px:
            self.node, self.x = min(near)[1], x
            self.y = self._floor.y(x)
            return 0.0
        if not is_open:
            self.vx = 0.0
            return h
        self.why, v = "off the end", self.vx
        self._fly(v, 0.0)
        self.x = x
        return 0.0

    def _grab_standing(self) -> bool:
        c, up = self.c, "up" in self.held
        for i, r in enumerate(self.map.ropes):
            if abs(r.x - self.x) > c.rope_ground_px:
                continue
            y = self.y - c.rope_up_px if up else self.y + c.rope_hand_px
            if r.top <= y <= r.bottom and not (up and self.y <= r.top + 6):         # (at its top up does nothing)
                self._catch(i, 0.0)
                return True
        return False

    def _catch(self, i: int, vy: float) -> None:
        self.why, self.mode, self.node, self.vx, self.vy, self.wall, self.through = "catch", ROPE, -1 - i, 0.0, vy, 0, 0
        self.y = max(self.y, self.map.ropes[i].top + 1.0)

    # ------------------------------------------------------------------ on a rope
    def _rope(self, h: float) -> float:
        c, r = self.c, self.map.ropes[-1 - self.node]
        dx = r.x - self.x
        if dx:                                                      # still being pulled onto it: the fall goes on
            t = abs(dx) / c.rope_pull
            self.y += self.vy * min(h, t)
            if t <= h:
                self.x, self.vy = r.x, 0.0
                return t
            self.x += math.copysign(c.rope_pull * h, dx)
            return h
        v = 0 if self.pinned else ("down" in self.held) - ("up" in self.held)
        self.vy = v * self.motion.climb
        if self.y > r.bottom and v <= 0:                            # caught from under its end: pulled up to it
            t = (self.y - r.bottom) / c.rope_pull
            self.y = r.bottom if t <= h else self.y - c.rope_pull * h
            return min(t, h)
        if not v:
            return h
        end = r.top if v < 0 else r.bottom + 1.0
        t = max(0.0, (end - self.y) / self.vy)
        if t > h:
            self.y += self.vy * h
            return h
        self.y = end
        if v > 0:
            self.why = "off the rope's end"
            self._fly(0.0, 0.0)
        elif r.node:
            self.mode, self.node, self.vx, self.vy, self.tout, self.why = STAND, r.node, 0.0, 0.0, self.t + t, "out at the top"
            self.y = self._floor.y(self.x)
        else:
            return h
        return t

    # ------------------------------------------------------------------ in the air
    def _air(self, h: float) -> float:
        g, cap = self.motion.gravity, self.c.fall_cap
        vy0 = self.vy
        a, vy1 = g, None
        if vy0 < 0 and -vy0 / g <= h:
            h, vy1 = -vy0 / g, 0.0
        elif vy0 >= cap:
            a = 0.0
        elif (cap - vy0) / g <= h:
            h, vy1 = (cap - vy0) / g, cap
        what, i = None, 0
        for kind, (t, k) in (("wall", self._wall(h, a)), ("land", self._land(h, a)), ("rope", self._rope_ahead(h, a))):
            if t <= h:                                              # (at one moment: a rope before a floor before a wall)
                h, what, i = t, kind, k
                vy1 = None
        x0, y0 = self.x, self.y
        self.x, self.y = x0 + self.vx * h, y0 + vy0 * h + a * h * h / 2
        self.vy = vy0 + a * h if vy1 is None else vy1
        if self.wall and self.vx * self.wall < 0:
            self.wall = 0
        if what == "wall":
            self.x, self.wall, self.vx = i, 1 if self.vx > 0 else -1, 0.0
        elif what == "land":
            self._landed(i)
        elif what == "rope":
            self._catch(i, self.vy)
        return h

    def _landed(self, node: int) -> None:
        self.mode, self.node, self.through, self.wall, self.why = STAND, node, 0, 0, "landed"
        self.vx, self.vy, self.y = self.vx * self.c.land_keep, 0.0, self._floor.y(self.x)
        down = self.held.get("jump")
        if down is not None and self.kt - down >= self.c.rejump_s and not self.pinned and "down" not in self.held:
            self._take_off(self._side(self.held))

    def _wall(self, h: float, a: float) -> tuple:
        """-> (when, its x): the first wall or side of the map in our way."""
        v = self.vx
        if not v:
            return INF, 0
        m, way = self.map, 1 if v > 0 else -1
        out = INF, 0
        side = m.right if v > 0 else m.left
        if (side - self.x) * way <= 0:
            return 0.0, self.x                                      # (past the side already: no further)
        if (side - self.x) / v <= h:
            out = (side - self.x) / v, side
        x1 = self.x + v * h
        i, j = bisect.bisect_left(m._wx, min(self.x, x1)), bisect.bisect_right(m._wx, max(self.x, x1))
        for x, top, bottom, stops in m.walls[i:j]:
            if x == self.x and way != (self.wall or stops):         # on its very line: it stops us one way only
                continue
            t = (x - self.x) / v
            if top < self.y + self.vy * t + a * t * t / 2 <= bottom and t < out[0]:
                out = t, x
        return out

    def _land(self, h: float, a: float) -> tuple:
        """-> (when, the floor): the first surface our feet come down to."""
        x, y, vx, vy = self.x, self.y, self.vx, self.vy
        x1, y1 = x + vx * h, y + vy * h + a * h * h / 2             # (the speed keeps its sign within a stretch: y runs from y to y1)
        lo, hi = (x, x1) if x <= x1 else (x1, x)
        up, down = (y, y1) if y <= y1 else (y1, y)
        best = INF, 0
        for f in self.map.over(lo, hi):
            if f.high > down or f.low < up or f.id == self.through or f.right < lo or f.left > hi:
                continue
            if self.wall and x == (f.left if self.wall > 0 else f.right):       # the floor behind the wall that holds us
                continue
            for k in range(f.piece(lo), f.piece(hi, -1) + 1) if vx else (f.piece(x),):
                p, q, m = f.xs[k], f.xs[k + 1], f.slope[k]
                if vx:
                    t0, t1 = (p - x) / vx, (q - x) / vx
                    if vx < 0:
                        t0, t1 = t1, t0
                else:
                    t0, t1 = -INF, INF
                t = _root(a / 2, vy - m * vx, y - f.ys[k] - m * (x - p))
                if max(t0, 0.0) - 1e-6 <= t <= min(t1, h) + EPS and t < best[0]:
                    best = max(t, 0.0), f.id
        return best

    def _rope_ahead(self, h: float, a: float) -> tuple:
        """-> (when, the rope's number): the first catch in this stretch. Notes a rope passed where nobody can tell (`doubt`)."""
        c, held = self.c, self.held
        up, down = "up" in held, "down" in held
        if self.vy < 0 or not (up or down) or self.through and down or self.pinned:
            return INF, 0
        x, y, vx, vy = self.x, self.y, self.vx, self.vy
        best = INF, 0
        for i, r in enumerate(self.map.ropes):
            ahead = (r.x - x) * (1 if vx >= 0 else -1)
            if ahead < -c.unsure_px[1] or ahead - abs(vx) * h > c.rope_ahead_px or (not vx and -ahead > c.rope_ahead_px):
                continue
            hi, lo = (r.top + c.rope_hand_px, r.bottom + c.rope_low_px) if up else (r.top - c.rope_hand_px, r.bottom - c.rope_hand_px)
            if y > lo:
                continue
            t = 0.0 if y >= hi else _root(a / 2, vy, y - hi)
            if vx:
                t = max(t, (ahead - c.rope_ahead_px) / abs(vx))
            if t > h or y + vy * t + a * t * t / 2 > lo + EPS:
                continue
            behind = abs(vx) * t - ahead if vx else 0.0
            if behind > c.unsure_px[0]:
                self.doubt = self.doubt or behind <= c.unsure_px[1]
                if behind > c.rope_behind_px + EPS:
                    continue
            if t < best[0]:
                best = t, i
        return best


# ---------------------------------------------------------------------------------------------------- the forecast
class End(NamedTuple):
    place: int                          # STAND, ROPE; AIR: still flying after `most` seconds
    node: int
    x: float
    y: float
    t: float
    sure: bool                          # False: a rope 15-25 px behind us was in it, caught or not (config `unsure_px`)


def forecast(b: Body, log: KeyLog | None = None, most: float = 3.0) -> End:
    """Where the flight under way ends, or with `log` = b.log.plan([...]) the next one the planned keys begin; `b` is not changed."""
    q = b.clone(log)
    last = max((e[0] for e in q.log.ev[-1:]), default=-INF) + q.lag
    t0, air = q.t, q.mode == AIR
    doubt = air and q.doubt                                         # (of the flight under way; how the last one ended is seen)
    while q.t < t0 + most:
        q.run(q.t + q.c.step_s)
        air = air or q.mode == AIR
        doubt |= air and q.doubt
        if q.mode != AIR and (air or q.t > last + 0.1):
            break
    return End(q.mode, q.node, q.x, q.y, q.t, not doubt)


# ---------------------------------------------------------------------------------------------------- beside the tracker
class Seen(NamedTuple):
    t: float
    gap: float | None                   # px between the tracker's feet and the nearest copy; None: not compared
    dx: float | None                    # ... its parts, the tracker's less the copy's
    dy: float | None
    flag: bool


class Place(NamedTuple):
    x: float
    y: float
    place: int
    node: int
    vx: float
    vy: float


class Follow:
    """The model beside the tracker, one `look` a tick. Three copies of the body run, the keys taken `spread_s` earlier and later in two of them
    (the game polls its keys once a frame, the delay is known to some ms): THE GAP is the nearest copy's, and each look draws the copies a
    little to the picture. A FLAG: a gap over `flag_px` on `flag_looks` looks running - a key was lost, a jump ignored, a mob threw us: an
    event, not a certainty (1 to 2.6 false ones a minute). After it, and after a hole longer than `blind_s` that the model did not come
    through, the body is taken from the picture again by `seat_looks` looks all in one place.
    A KEY TOLD LATE (config `climb_told`, off): our keys are told look by look. Where the delay is shorter than `spread_s` (the card's pictures: 10 to 25 ms) the earlier copy's clock is ahead of what has been
    told, and a key told once its clock is past it is never read: let go of, it stays down in that copy - and in every copy that is set on it (`_as`). A walk key that is wrong parts from the picture at once; up and
    down move nothing on a floor, and every jump is then foretold as another move (up to 110 s of pacing). So before each look the middle copy, where the forecasts start, lets go of up and down if the log has."""

    def __init__(self, terrain: Terrain, log: KeyLog, motion: Motion, lag: float, cfg: Rules | None = None):
        self.map, self.log, self.c = terrain, log, cfg or terrain.cfg
        self.motion, self.lag = motion, float(lag)
        self.copies: list = []                                      # empty: not seated
        self.old: deque = deque(maxlen=self.c.seat_looks)           # the last looks that saw us
        self.over = 0
        self.hidden = None                                          # when our tag was last seen, while it is hidden
        self.hit = False                                            # our HP changed inside this hole
        self.stood = 0                                              # the floor stood on last
        self.t = -INF
        self.climb_told = getattr(self.c, "climb_told", False)      # (A KEY TOLD LATE; an old hunt's own config, played again by sim/exam.py, has no such switch)

    def set(self, lag: float | None = None, motion: Motion | None = None) -> None:
        """A new delay, or other facts (a buff)."""
        self.lag, self.motion = self.lag if lag is None else float(lag), motion or self.motion
        for b, off in zip(self.copies, self._offs):
            b.lag, b.motion = self.lag + off, self.motion

    @property
    def _offs(self) -> tuple:
        return -self.c.spread_s, 0.0, self.c.spread_s

    def forget(self) -> None:
        """Nothing is known of where we are but the last looks: the body is taken from them again."""
        self.copies, self.over = [], 0

    def hurt(self) -> None:
        """Our HP number changed: inside a hole the model is no longer our place (a hit throws us; the number comes 0.4 s after it)."""
        self.hit = self.hidden is not None

    def where(self) -> Place | None:
        """Our place by the model: while our tag is seen, and hidden for up to `hidden_s` with no change of HP."""
        if not self.copies or self.hidden is not None and (self.hit or self.t - self.hidden > self.c.hidden_s):
            return None
        b = self.copies[1]
        return Place(b.x, b.y, b.mode, b.node, b.vx, b.vy)

    def look(self, t: float, at, place: int = AIR, node: int = 0) -> Seen:
        """One look of time t: `at` = our feet (x, y) as the tag reader gives them, None: not seen."""
        c = self.c
        last, self.t = self.t, t
        if self.climb_told:
            for b in self.copies[1:2]:
                down = b.log.at(b.kt) if "up" in b.held or "down" in b.held else b.held
                for k in ("up", "down"):
                    if k in b.held and k not in down:
                        del b.held[k]
        for b in self.copies:
            b.run(t)
        if at is None:
            if self.hidden is None:
                self.hidden, self.hit = last if last > -INF else t, False
            self.old.clear()
            if t - self.hidden > c.hidden_s:
                self.copies = []
            return Seen(t, None, None, None, False)
        hole = 0.0 if self.hidden is None else t - self.hidden
        self.hidden, self.hit = None, False
        x, y = float(at[0]), float(at[1]) - c.feet_px
        if place == STAND:
            self.stood = node
        self.old.append((t, x, y, place, node))
        out = Seen(t, None, None, None, False)
        if self.copies:
            gaps = [self._gap(b, x, y, place) for b in self.copies]
            near = min(range(len(gaps)), key=lambda i: gaps[i][0])
            gap = gaps[near]
            out = Seen(t, *gap, False)
            if gap[0] > c.flag_px and hole > c.blind_s:             # lost in the hole: no flag
                self.copies, self.over = [], 0
            elif gap[0] > c.flag_px:
                self.over += 1
                if self.over >= c.flag_looks:
                    self.copies, self.over = [], 0
                    while len(self.old) > c.flag_looks:             # (only what was seen since the break)
                        self.old.popleft()
                    return out._replace(flag=True)
            else:
                self.over = 0
                self.copies = [b if g[0] <= c.flag_px else self._as(self.copies[near], b.lag) for b, g in zip(self.copies, gaps)]
                gaps = [g if g[0] <= c.flag_px else gap for g in gaps]
            for b, g in zip(self.copies, gaps):
                self._draw(b, g, y, place, node)
        if not self.copies:
            self._seat(t)
        return out

    def _as(self, b: Body, lag: float) -> Body:
        """A copy gone astray is set on the nearest one - with the keys that one has taken: a press it still waits for is not lost."""
        q = b.clone()
        q.lag = lag
        return q

    @staticmethod
    def _gap(b: Body, x: float, y: float, place: int) -> tuple:
        dx, dy = x - b.x, y - b.y
        if b.mode == STAND == place and abs(dy) <= 5:               # both stand: a slope's drawn height is 3-5 px off
            dy = 0.0
        return max(abs(dx), abs(dy)), dx, dy

    def _draw(self, b: Body, gap: tuple, y: float, place: int, node: int) -> None:
        """The copy drawn to the picture."""
        c, (_, dx, dy) = self.c, gap
        b.x += c.pull * dx
        if b.mode == AIR:
            b.y += c.pull * dy
            b.vx += c.pull_v * dx
            if (place == STAND and b.vy > 60 and len(self.old) > 1 and self.old[-2][3] == STAND and abs(dy) < 6
                    and node in self.map.floors):                   # down already
                self._stand(b, node, b.vx * c.land_keep)
        elif b.mode == ROPE:
            b.y += c.pull * dy
            b.x = self.map.ropes[-1 - b.node].x if place == ROPE else b.x
            if place == STAND and abs(dy) < 6 and node in self.map.floors:
                self._stand(b, node, 0.0)
        elif place == ROPE and node < 0:
            b.put(ROPE, self.map.ropes[-1 - node].x, y, node=node)
        else:
            if place == STAND and node != b.node and abs(dy) <= 5 and node in self.map.floors:
                b.node = node
            self._stand(b, b.node, b.vx)

    def _stand(self, b: Body, node: int, vx: float) -> None:
        f = self.map.floors[node]
        out = b.tout
        b.put(STAND, min(max(b.x, f.left), f.right), 0.0, vx, node=node)
        b.y, b.tout = f.y(b.x), out

    def _seat(self, t: float) -> None:
        """The body taken from the last looks, when they are all in one place."""
        c, v = self.c, list(self.old)
        if len(v) < c.seat_looks or v[-1][0] - v[0][0] > c.seat_s or len({k[3] for k in v}) > 1:
            return
        place, node = v[-1][3:]
        if place == STAND and node not in self.map.floors or place == ROPE and not node < 0:
            return
        tt, xx, yy = (np.array([k[i] for k in v]) for i in range(3))
        tc = tt - tt.mean()
        vx, vy = (float((tc * q).sum() / (tc * tc).sum()) for q in (xx, yy))
        w = self.motion.walk
        for off in self._offs:
            b = Body(self.map, self.log, self.motion, self.lag + off, c)
            b.sync(t)
            if place == STAND:
                b.put(STAND, xx[-1], yy[-1], max(-w, min(w, vx)), node=node)
                self._stand(b, node, b.vx)
            elif place == ROPE:
                b.put(ROPE, self.map.ropes[-1 - node].x, yy[-1], node=node)
            else:
                b.put(AIR, xx[-1], yy[-1], vx, min(c.fall_cap, vy + self.motion.gravity * float(tc[-1])))
                for k, down in reversed(self.log.by["jump"][-8:]):
                    if down and k <= b.kt and k > b.kt - 0.4 and "down" in self.log.at(k):
                        b.through = self.stood                      # dropping through the floor we stood on
            self.copies.append(b)
        self.over = 0


# ---------------------------------------------------------------------------------------------------- the delay
class Delay:
    """The delay from a key to its effect in the picture, measured by the run itself: a LEVEL JUMP (down again on the floor it left) shows the
    moment its feet left the floor - where the parabola through its looks crosses the floor - and the jump key's own time is known. The
    value is the median of the last `delay_n`, the start value until there is one."""

    def __init__(self, start: float, cfg: Rules | None = None):
        self.c, self.start = cfg or Rules(), float(start)
        self.last: deque = deque(maxlen=self.c.delay_n)
        self.n = 0

    @property
    def value(self) -> float:
        return statistics.median(self.last) if self.last else self.start

    def jump(self, key_t: float, looks) -> float | None:
        """The jump key went down at key_t; `looks` = (t, x, y, place, node) of the looks that saw us, from just before it until we are down.
        -> its delay (counted in `value`); None: no level jump, or not seen well enough."""
        c = self.c
        i = next((i for i, k in enumerate(looks) if k[0] > key_t and k[3] == AIR), None)
        if not i or looks[i - 1][3] != STAND or looks[i][0] - key_t > c.delay_most_s:
            return None
        j = next((j for j in range(i, len(looks)) if looks[j][3] != AIR), None)
        if j is None or looks[j][3] != STAND or looks[j][4] != looks[i - 1][4] or abs(looks[j][2] - looks[i - 1][2]) > 2:
            return None
        t, y = (np.array([k[q] for k in looks[i:j]]) for q in (0, 2))
        steps = np.diff([k[0] for k in looks[:j + 1]])
        if len(t) < 6 or len(t) < c.delay_looks * (looks[j][0] - looks[i][0]) / float(np.median(steps)):
            return None
        q, floor = np.polyfit(t - t[0], y, 2), looks[i - 1][2]
        rms = float(np.sqrt(np.mean((np.polyval(q, t - t[0]) - y) ** 2)))
        a, b, k = q[0], q[1], q[2] - floor
        if a <= 0 or b * b - 4 * a * k <= 0 or rms >= c.delay_rms_px:
            return None
        got = float(t[0] + (-b - math.sqrt(b * b - 4 * a * k)) / (2 * a) - key_t)
        if not -0.02 < got < c.delay_most_s:
            return None
        self.last.append(got)
        self.n += 1
        return got
