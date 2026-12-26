"""THE MAP'S LINKS, BUILT BY THE BODY MODEL'S FLIGHT (PLAN-movement V9, step MV-2): which ground a character gets to from which, from which
take-off points, and in how many seconds. For the utility brain; brain v2 and `goto` keep nav/navmap.py.

    n = Net(Terrain(graph), motion_of(registry), hand())      the net of this map for a character as it is now
    n.links, n.out[node]        the links (`Link`), all and by the node they leave
    n.fly(kind, node, x, side)  one take-off by the flight -> Flight: where it ends, and when
    n.find(...)                 the link a take-off belongs to;   n.price(link, x)   its seconds from there
    t = n.table(points)         the seconds from anywhere to each of the points [(node, x)] by the cheapest way;  t.secs(node, x);
                                t.way(node, x, i): the links to point i, each with its take-off
    ns = Nets(terrain, motion, hand, points)                  the net and its table of the facts in force: ns.follow(motion) each tick;
                                other facts (a buff, a level) are built beside the tick, ns.now = the table that serves

A GROUND: the nodes that a plain walk joins both ways (places.py's rule: an end on another's surface within `Body.same_px`, no wall there),
named by its lowest node. A LINK goes from a node to another ground or to a rope:
  jump   the jump key, side 0 straight up, -1 / +1 with the walk         drop   down + jump
  fall   off the floor's end                                             walk   over a seam within one ground
  grab   the jump key with up, caught on a rope from the air             hold / down   up / down standing at a rope
  top    out at a rope's top                                             off    off its lower end
  leap   the jump key on a rope, to its side: a floor, or with up another rope
ITS WINDOW: the take-off points from which the flight ends there - x on a floor, y on a rope - [lo, hi] at the full walk; `stand`: the same
link begun from a stand (it flies at `Body.kick` of the walk), with its own window. `sure`: the part of a window that can be told, and only
there a take-off is planned: no rope 15-25 px behind the flight's top (`Body.unsure_px`: caught or not), no landing that slides off the
floor's end. A fall has one point, the floor's end, and a window of SPEEDS (`v`, shares of the walk). Nothing under `link_px` is a link.

BY THE FLIGHT, so by construction: a jump off has no depth limit, a fall lands where the flight comes down, a rope is reached wherever the
flight passes within its reach from the top on, a slope is met where it is. Not made: a walk where two floors only cross on paper; a
drop the game refuses (`forbidFallDown`; no floor within `drop_deep_px`) or that `down` turns into a grab (beside a rope's top); a link to or
from a rope with no floor at its top.

THE FLIGHT here is body.Body's, solved for thousands of take-offs at once: the parabola and then the fall's cap against every foothold's
line, the walls, the ropes (tests/test_links.py holds the two equal).

THE PRICE of a link = the hand's constant for its kind (`Hand`: styles/<name>.move.json, fitted by tools/nav/replay_links.py) + the flight's
seconds from that take-off, for a rope with the pull on to it; walking and climbing at the character's own speeds. So a rope jumped at from
far is dearer twice: caught later and lower. The seconds run from the feet leaving to standing at the end as the picture shows it: THE DELAY
from a key to the picture is not in them (it is the run's own to measure: body.Delay) and belongs to a whole way ONCE - the walk and the
climb go on while the next key is under way.
"""
from __future__ import annotations

import copy
import json
import math
import pickle
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .body import AIR, OUT, ROPE, STAND, Motion, Terrain

STYLES = Path(__file__).resolve().parents[2] / "styles"
KINDS = ("jump", "drop", "fall", "walk", "grab", "hold", "down", "top", "off", "leap")
STEP = 4.0                              # px between two take-off points tried; a window's ends are then found to 0.1 px
IN = 0.01                               # px inside a floor's end where the first and the last are tried
ROWS = 1024                             # take-offs a block: small enough for the cache
ANY = -1                                # `v` of a kind that no speed changes
FAR = 1e6                               # px: more than any map is wide
SEAM_S = 1e-6                           # s: a walk over a seam in the table. Not 0: over it and back would tie with the way on, and `way` go to and fro
CHILD = "import sys; sys.path.insert(0, sys.argv[1]); from neuro.nav.links import _serve; _serve()"
INF = math.inf


class Hand(dict):
    """{kind: seconds} the hand's constant of a move, over the flight's own seconds and the key's delay. `down`'s holds the letting go of the
    down key, without which no leap ends the way down."""


def hand(name: str = "user") -> Hand:
    d = json.loads((STYLES / f"{name}.move.json").read_text(encoding="utf-8"))
    return Hand({k: float(v) for k, v in d["links"]["hand_s"].items()})


class Flight(NamedTuple):
    """Where take-offs end: one, or an array of each."""
    mode: object                        # STAND, ROPE; AIR: nowhere on this map
    node: object                        # the floor's or the rope's; 0
    x: object
    y: object                           # on a rope: where the pull on to it leaves us
    t: object                           # s from the feet leaving to the landing or the catch
    pull: object                        # s from the catch to hanging on the rope
    sure: object                        # False: it cannot be told (a rope 15-25 px behind the flight; a landing that slides off the floor's end)


@dataclass(eq=False)
class Link:
    kind: str
    side: int                           # -1 left, +1 right, 0
    src: int                            # the node it leaves
    dst: int                            # the node it ends on (from its window's middle)
    ground: int                         # ... that node's ground; a rope: itself
    lo: float                           # the window (x; on a rope y)
    hi: float
    sure: tuple                         # (lo, hi): where its end is certain
    v: tuple                            # (lowest, highest) speed at the take-off, shares of the walk
    stand: "Link | None"                # the same link begun from a stand, with its own window; None: none
    xs: np.ndarray                      # take-off points in the window (a fall: speeds) ...
    at: np.ndarray                      # ... where each ends (x; on a rope y) ...
    node: np.ndarray                    # ... on which node ...
    secs: np.ndarray                    # ... after how long, the pull with it, the hand's constant not
    slides: bool = False                # a fall at the full walk that comes down at its floor's very end and slides off it: no way counts on it

    @property
    def fast(self) -> bool:
        """It is taken at the full walk (or no speed matters)."""
        return self.v[1] == 1.0

    @property
    def counts(self) -> bool:
        """A way may count on it: taken at the full walk, and from somewhere in its window its end is certain."""
        return self.fast and not self.slides and (self.hi == self.lo or self.sure[1] > self.sure[0])

    def __repr__(self):
        return f"{self.kind} {self.src}>{self.dst} side {self.side} [{self.lo:.0f}, {self.hi:.0f}]"


class Leg(NamedTuple):
    link: Link
    x: float                            # its take-off (y on a rope)


# ---------------------------------------------------------------------------------------------------- the net
class Net:
    def __init__(self, terrain: Terrain, motion: Motion, hand: Hand):
        self.map, self.motion, self.hand, self.c = terrain, motion, hand, terrain.cfg
        self._arrays()
        self.ground, self.seams = self._grounds()
        self.links = self._walks() + self._floors_links() + self._falls() + self._ropes_links()
        self.out: dict = {}
        for k in self.links:
            self.out.setdefault(k.src, []).append(k)

    # ------------------------------------------------------------------ the map as arrays
    def _arrays(self):
        m = self.map
        rows = [(f.xs[i], f.xs[i + 1], f.ys[i], f.slope[i], f.id, f.left, f.right, f.forbid[i]) for f in m.floors.values() for i in range(len(f.slope))]
        a = np.array(rows, float).reshape(-1, 8)
        self.p, self.q, self.ys, self.m = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        self.of, self.fl, self.fr = a[:, 4].astype(np.int64), a[:, 5], a[:, 6]
        ids = list(m.floors)
        self._nth = np.zeros(max(ids, default=0) + 1, np.int64)     # a node -> its place among the floors, whose footholds lie in that order
        self._nth[ids] = np.arange(len(ids))
        self._row = self._nth[self.of] * FAR + self.p
        self._count = np.array([len(f.slope) for f in m.floors.values()], np.int64)
        self._last = np.cumsum(self._count) - 1
        on = {f.id: (f.left if f.open_left and not self.joined(f.id, -1) else -INF, f.right if f.open_right and not self.joined(f.id, 1) else INF)
              for f in m.floors.values()}
        self.stop_l, self.stop_r = (np.array([on[int(i)][s] for i in self.of]) for s in (0, 1))      # past these a slide falls off
        r = np.array([(v.x, v.top, v.bottom, v.node) for v in m.ropes], float).reshape(-1, 4)
        self.rx, self.rtop, self.rbot, self.rnode = r[:, 0], r[:, 1], r[:, 2], r[:, 3].astype(np.int64)

    def joined(self, node: int, side: int) -> int:
        """The floor that a walk off this end goes on over (0: none)."""
        f = self.map.floors[node]
        x, y = (f.right, f.ys[-1]) if side > 0 else (f.left, f.ys[0])
        x += side * OUT
        near = [(abs(q.y(x) - y), q.id) for q in self.map.over(x, x) if q.id != node and q.left <= x <= q.right]
        return min(near)[1] if near and min(near)[0] <= self.c.same_px else 0

    def _grounds(self) -> tuple:
        fl = self.map.floors
        root = {i: i for i in fl}

        def find(i):
            while root[i] != i:
                i = root[i]
            return i
        seams = []
        for f in fl.values():
            for x, y, free in ((f.left, f.ys[0], f.open_left), (f.right, f.ys[-1], f.open_right)):
                for q in self.map.over(x, x) if free else ():
                    if q.id != f.id and q.left <= x <= q.right and abs(q.y(x) - y) <= self.c.same_px:
                        seams += [(f.id, q.id, x), (q.id, f.id, x)]
                        a, b = find(f.id), find(q.id)
                        root[max(a, b)] = min(a, b)
        return {i: find(i) for i in fl}, sorted(set(seams))

    def y(self, src, x) -> np.ndarray:
        """The floors' height at x, arrays."""
        n = self._nth[src]
        k = np.clip(np.searchsorted(self._row, n * FAR + x, "right") - 1, self._last[n] - self._count[n] + 1, self._last[n])
        return self.ys[k] + self.m[k] * (x - self.p[k])

    def droppable(self, node: int, x: float) -> bool:
        """Does down + jump drop us here? (docs/game_rules.md A6)"""
        f = self.map.floors[node]
        return not f.forbid[f.piece(x)] and self.map.below(node, x, f.y(x))

    # ------------------------------------------------------------------ the flight
    def _air(self, x, y, vx, vy, skip=None, up=None) -> Flight:
        """Flights from (x, y) at (vx, vy), arrays; `skip`: the floor dropped through; `up`: up is held (ropes are caught)."""
        n = len(x)
        if n > ROWS:
            parts = [self._air(*(None if v is None else v[i:i + ROWS] for v in (x, y, vx, vy, skip, up))) for i in range(0, n, ROWS)]
            return Flight(*(np.concatenate(v) for v in zip(*parts)))
        g, cap = self.motion.gravity, self.c.fall_cap
        tc = np.maximum(cap - vy, 0.0) / g                          # from here on it falls at the cap
        yc = y + vy * tc + g * tc * tc / 2

        def height(t):
            return np.where(t <= tc, y + vy * t + g * t * t / 2, yc + cap * (t - tc))
        tw, xw = np.full(n, INF), np.zeros(n)                       # the first wall in the way, or the map's side
        way = np.sign(vx)
        with np.errstate(divide="ignore", invalid="ignore"):
            side = np.where(way > 0, self.map.right, self.map.left)
            t = np.where(way != 0, np.maximum((side - x) / vx, 0.0), INF)
            past = (side - x) * way <= 0
            tw, xw = t, np.where(past, x, side)
            for wx, top, bottom, stops in self.map.walls:
                t = np.where(way != 0, (wx - x) / vx, INF)
                h = height(np.maximum(t, 0.0))
                hit = (t > 0) & (top < h) & (h <= bottom) & (t < tw)
                tw, xw = np.where(hit, t, tw), np.where(hit, wx, xw)
        a, ka = self._land(x, vx, y, vy, tc, yc, skip, None, np.zeros(n), tw)
        b, kb = np.full(n, INF), np.zeros(n, np.int64)
        w = np.isfinite(tw) & (tw < a)
        if w.any():
            b[w], kb[w] = self._land(xw[w], np.zeros(w.sum()), y[w], vy[w], tc[w], yc[w], None if skip is None else skip[w], way[w], tw[w], np.full(w.sum(), INF))
        tl, k = np.minimum(a, b), np.where(a <= b, ka, kb)
        here = np.isfinite(tl)
        te = np.where(here, tl, 0.0)
        xe = np.where(te > tw, xw, x + vx * np.minimum(te, np.where(np.isfinite(tw), tw, te)))
        mode = np.where(here, STAND, AIR)
        node = np.where(here, self.of[k], 0) if len(self.of) else np.zeros(n, np.int64)
        ye = np.where(here, self.ys[k] + self.m[k] * (xe - self.p[k]), y) if len(self.of) else y
        pull, sure = np.zeros(n), np.ones(n, bool)
        if len(self.of):                                            # the speed kept slides us on: off an open end we are down again
            kept = self.c.land_keep * np.where(te > tw, 0.0, vx)
            on = xe + np.sign(kept) * kept * kept / (2 * self.c.walk_drag)
            sure = ~here | (self.stop_l[k] <= on) & (on <= self.stop_r[k])
        if up is not None and len(self.rx):
            tr, r, told = self._catch(x, vx, y, vy, tc, yc, tw, xw, tl)
            c = up & (tr <= tl) & np.isfinite(tr)
            vy_c = np.minimum(vy + g * np.where(c, tr, 0.0), cap)
            y_c = np.maximum(height(np.where(c, tr, 0.0)), self.rtop[r] + 1.0)
            x_c = np.where(tr > tw, xw, x + vx * np.where(c, tr, 0.0))
            p = np.abs(self.rx[r] - x_c) / self.c.rope_pull
            y_c = y_c + vy_c * p
            low = np.maximum(y_c - self.rbot[r], 0.0)
            mode, node = np.where(c, ROPE, mode), np.where(c, -1 - r, node)
            xe, ye, te = np.where(c, self.rx[r], xe), np.where(c, y_c - low, ye), np.where(c, tr, te)
            pull, sure = np.where(c, p + low / self.c.rope_pull, 0.0), (sure | c) & (told | ~up)
        return Flight(mode, node, xe, ye, te, pull, sure)

    def _land(self, x, vx, y, vy, tc, yc, skip, behind, t0, t1) -> tuple:
        """(when, the foothold's index): the first surface the feet come down to from t0 to t1. `behind`: the way of the wall that holds
        us - the floor that begins at it on its far side is not ours."""
        if not len(self.p):
            return np.full(len(x), INF), np.zeros(len(x), np.int64)
        X, V = x[:, None], vx[:, None]
        b = vy[:, None] - self.m * V
        c = y[:, None] - self.ys - self.m * (X - self.p)            # the feet under the surface's line at 0: + under it
        a = self.motion.gravity / 2
        T = tc[:, None]
        under = c + b * T + a * T * T                               # ... and where the cap is reached
        with np.errstate(invalid="ignore", divide="ignore"):
            q = np.sqrt(b * b - 4 * a * c)                          # (nan: it stays under the line all the way)
            t = np.where(b <= 0, (q - b) / (2 * a), -2 * c / (b + q))
            fall = self.c.fall_cap - self.m * V
            t = np.where(under < 0, np.where(fall > 0, T - under / fall, INF), t)
            at = X + V * t
            ok = (t >= t0[:, None]) & (t <= t1[:, None]) & (at >= self.p - 2e-4) & (at <= self.q + 2e-4) & (t > 1e-9)
        if skip is not None:
            ok &= self.of != skip[:, None]
        if behind is not None:
            ok &= np.where(behind[:, None] > 0, self.fl, self.fr) != X
        t = np.where(ok, t, INF)
        k = t.argmin(1)
        return t[np.arange(len(x)), k], k

    def _catch(self, x, vx, y, vy, tc, yc, tw, xw, tl) -> tuple:
        """(when, the rope's index, sure): the first rope the flight is caught on with up held (docs/game_rules.md A7)."""
        c, g, cap = self.c, self.motion.gravity, self.c.fall_cap
        top = np.maximum(-vy / g, 0.0)[:, None]                     # from the jump's top on
        hi, lo = self.rtop + c.rope_hand_px, self.rbot + c.rope_low_px
        Y, VY, TC, YC = y[:, None], vy[:, None], tc[:, None], yc[:, None]
        with np.errstate(invalid="ignore", divide="ignore"):
            q = np.sqrt(np.maximum(VY * VY - 2 * g * (Y - hi), 0.0))
            th = np.where(hi <= YC, (q - VY) / g, TC + (hi - YC) / cap)      # when the hand comes under the rope's upper end
            th = np.where(Y + VY * top + g * top * top / 2 >= hi, top, th)
            best, r, sure = np.full(len(x), INF), np.zeros(len(x), np.int64), np.ones(len(x), bool)
            for held in (False, True):                              # flying on, and stopped at a wall
                if held and not (tw < tl).any():
                    break
                X, V = (xw if held else x)[:, None], (0.0 * vx if held else vx)[:, None]
                begin = np.maximum(th, tw[:, None]) if held else th
                ahead = (self.rx - X) * np.where(V < 0, -1.0, 1.0)
                speed = np.abs(V)
                t = np.where(speed > 0, np.maximum(begin, (ahead - c.rope_ahead_px) / speed), np.where(np.abs(ahead) <= c.rope_ahead_px, begin, INF))
                at = np.where(t <= TC, Y + VY * t + g * t * t / 2, YC + cap * (t - TC))
                past = np.where(speed > 0, speed * t - ahead, 0.0)
                there = np.isfinite(t) & (at <= lo) & (t <= tl[:, None]) & ((t >= tw[:, None]) if held else (t <= tw[:, None]))
                t = np.where(there & (past <= c.rope_behind_px), t, INF)
                j = t.argmin(1)
                tj = t[np.arange(len(x)), j]
                sure &= ~(there & (past > c.unsure_px[0]) & (past <= c.unsure_px[1]) & (np.where(np.isfinite(t), t, 0.0) <= np.minimum(tj, best)[:, None])).any(1)
                r, best = np.where(tj < best, j, r), np.minimum(best, tj)
        return best, r, sure

    def _go(self, kind: str, src, x, side, v) -> Flight:
        """Take-offs of one kind: src (nodes), x (y on a rope), side and v (speed, shares of the walk) as arrays."""
        c, w, vj = self.c, self.motion.walk, self.motion.jump
        zero = np.zeros(len(x))
        if kind.startswith("leap"):
            up = np.full(len(x), True) if kind == "leap up" else None
            return self._air(self.rx[-1 - src], x, side * c.leap_side * w, zero - c.leap_up * vj, None, up)
        if kind == "off":
            return self._air(self.rx[-1 - src], self.rbot[-1 - src] + 1.0, zero, zero)
        y = self.y(src, x)
        if kind in ("hold", "down"):
            return self._stand_grab(x, y, kind == "hold")
        if kind == "drop":
            return self._air(x, y, zero, zero - math.sqrt(2 * self.motion.gravity * c.drop_hop_px), src)
        if kind == "fall":
            return self._air(x + side * OUT, y, side * v * w, zero, src)
        vx = side * np.minimum(v * w + c.kick * w, w)
        return self._air(x, y, vx, zero - vj, None, np.full(len(x), True) if kind == "grab" else None)

    def _stand_grab(self, x, y, up: bool) -> Flight:
        c, n = self.c, len(x)
        X, Y = x[:, None], y[:, None]
        h = Y - c.rope_up_px if up else Y + c.rope_hand_px
        ok = (np.abs(self.rx - X) <= c.rope_ground_px) & (self.rtop <= h) & (h <= self.rbot)
        if up:
            ok &= Y > self.rtop + 6
        got = ok.any(1) if len(self.rx) else np.zeros(n, bool)
        r = ok.argmax(1) if len(self.rx) else np.zeros(n, np.int64)
        if not got.any():
            return Flight(np.full(n, AIR), np.zeros(n, np.int64), x, y, np.zeros(n), np.zeros(n), np.ones(n, bool))
        at = np.maximum(y, self.rtop[r] + 1.0)
        low = np.maximum(at - self.rbot[r], 0.0)
        pull = (np.abs(self.rx[r] - x) + low) / c.rope_pull
        return Flight(np.where(got, ROPE, AIR), np.where(got, -1 - r, 0), np.where(got, self.rx[r], x), np.where(got, at - low, y), np.zeros(n),
                      np.where(got, pull, 0.0), np.ones(n, bool))

    def fly(self, kind: str, src: int, x: float, side: int = 0, v: float = 1.0) -> Flight:
        """One take-off: from node `src` at x (y on a rope), `v` its speed as a share of the walk. A `leap up` holds up."""
        q = self._go(kind, np.array([src], np.int64), np.array([float(x)]), np.array([side]), np.array([v if side else 0.0]))
        return Flight(int(q.mode[0]), int(q.node[0]), float(q.x[0]), float(q.y[0]), float(q.t[0]), float(q.pull[0]), bool(q.sure[0]))

    # ------------------------------------------------------------------ the links
    def _key(self, q: Flight, src) -> np.ndarray:
        """What a take-off ends on, as a link counts it: a ground's name, a rope, 0 = nothing new."""
        most = max(self.ground, default=0)
        name = np.zeros(most + 1, np.int64)
        for i, g in self.ground.items():
            name[i] = g
        good = np.append(self.rnode, 0) != 0                        # ropes that lead somewhere
        node = np.asarray(q.node)
        rope = node < 0
        key = np.where(rope, np.where(good[np.where(rope, -1 - node, -1)], node, 0), name[np.maximum(node, 0)])
        own = np.where(src > 0, name[np.maximum(src, 0)], src)
        return np.where(np.asarray(q.mode) == AIR, 0, np.where(key == own, 0, key))

    def _family(self, kind: str, side: int, v: float, src, x, only=None) -> list:
        """The windows of one kind of take-off over its sample points (sorted by src, x): [(src, key, lo, hi, first, last)], and the
        samples' own flights. `only`: a test of the key (a rope, a floor)."""
        sd, vv = np.full(len(x), side), np.full(len(x), v)

        def key_of(s, p, a, b):
            q = self._go(kind, s, p, a, b)
            k = self._key(q, s)
            if only is not None:
                k = np.where(only(k), k, 0)
            if kind == "drop":                                      # (beside a rope's top down takes the rope)
                ok = np.fromiter((self.droppable(int(i), float(z)) for i, z in zip(s, p)), bool, len(s))
                k = np.where(ok & (self._go("down", s, p, a, b).mode != ROPE), k, 0)
            return k, q
        key, q = key_of(src, x, sd, vv)
        new = np.flatnonzero((np.diff(key) != 0) | (np.diff(src) != 0)) + 1
        first, last = np.append(0, new), np.append(new, len(x)) - 1
        keep = key[first] != 0
        first, last = first[keep], last[keep]
        if not len(first):
            return [], q
        lo, hi = x[first].copy(), x[last].copy()
        for end, i, step in ((lo, first, -1), (hi, last, 1)):       # each end between the last sample inside and the first outside
            j = np.clip(i + step, 0, len(x) - 1)
            m = (j != i) & (src[j] == src[i])
            if not m.any():
                continue
            a, b, s, want = x[i[m]].copy(), x[j[m]].copy(), src[i[m]], key[i[m]]
            for _ in range(6):
                mid = (a + b) / 2
                k, _q = key_of(s, mid, np.full(len(s), side), np.full(len(s), v))
                a, b = np.where(k == want, mid, a), np.where(k == want, b, mid)
            end[m] = a
        return list(zip(src[first].tolist(), key[first].tolist(), lo.tolist(), hi.tolist(), first.tolist(), last.tolist())), q

    def _make(self, kind, side, v, src, x, only=None, speeds=(ANY, 1.0)) -> list:
        name = kind.split(" ")[0]
        wins, q = self._family(kind, side, v, src, x, only)
        wins = [w for w in wins if w[3] - w[2] >= self.c.link_px]
        if not wins:
            return []
        ex = np.array([z for w in wins for z in (w[2], w[3])])      # the flights at the windows' ends
        es = np.array([w[0] for w in wins for _ in (0, 1)], np.int64)
        e = self._go(kind, es, ex, np.full(len(ex), side), np.full(len(ex), v))
        out = []
        for n, (s, key, lo, hi, i, j) in enumerate(wins):
            inside = np.arange(i, j + 1)
            inside = inside[(x[inside] > lo) & (x[inside] < hi)]

            def col(f):
                a, b = np.asarray(getattr(e, f))[[2 * n, 2 * n + 1]], np.asarray(getattr(q, f))[inside]
                return np.concatenate([a[:1], b, a[1:]])
            xs = np.concatenate([[lo], x[inside], [hi]])
            node, sure = col("node"), col("sure")
            mid = len(xs) // 2
            out.append(Link(name, side, int(s), int(node[mid]), int(key), lo, hi, self._sure(kind, side, v, int(s), xs, sure), speeds, None, xs,
                            col("y") if key < 0 else col("x"), node, col("t") + col("pull")))
        return out

    def _sure(self, kind, side, v, src, xs, sure) -> tuple:
        """The longest stretch of the window whose end is certain."""
        if sure.all():
            return float(xs[0]), float(xs[-1])
        if not sure.any():
            return float(xs[0]), float(xs[0])
        e = np.flatnonzero(np.diff(np.concatenate([[0], sure.astype(int), [0]])))
        i, j = max(zip(e[::2], e[1::2] - 1), key=lambda w: xs[w[1]] - xs[w[0]])
        ends = []
        for a, b in ((i, i - 1), (j, j + 1)):
            z = float(xs[a])
            if 0 <= b < len(xs):
                out = float(xs[b])
                for _ in range(6):
                    mid = (z + out) / 2
                    z, out = (mid, out) if self.fly(kind, src, mid, side, v).sure else (z, mid)
            ends.append(z)
        return tuple(ends)

    def _walks(self) -> list:
        one = np.zeros(1)
        return [Link("walk", 0, a, b, self.ground[b], x, x, (x, x), (ANY, 1.0), None, np.array([x]), np.array([x]), np.array([b]), one)
                for a, b, x in self.seams]

    def _floors_links(self) -> list:
        fl = list(self.map.floors.values())
        if not fl:
            return []
        pts = [np.linspace(f.left + IN, f.right - IN, max(1, math.ceil((f.right - f.left) / STEP)) + 1) for f in fl]
        src, x = np.repeat([f.id for f in fl], [len(p) for p in pts]).astype(np.int64), np.concatenate(pts)
        floor, rope = (lambda k: k > 0), (lambda k: k < 0)
        out = self._make("drop", 0, 0.0, src, x, floor)
        kick = 1.0 - self.c.kick                                    # from this share of the walk on a jump flies at the full walk
        for kind, only in (("jump", floor), ("grab", rope)):
            if kind == "grab" and not len(self.rx):
                continue
            out += self._make(kind, 0, 0.0, src, x, only)
            for side in (-1, 1):
                run = self._make(kind, side, 1.0, src, x, only, (kick, 1.0))
                for k in self._make(kind, side, 0.0, src, x, only, (0.0, 0.0)):
                    with_ = [r for r in run if (r.src, r.ground) == (k.src, k.ground) and min(r.hi, k.hi) > max(r.lo, k.lo)]
                    if with_:                                       # the same link, begun from a stand
                        r = max(with_, key=lambda r: min(r.hi, k.hi) - max(r.lo, k.lo))
                        r.stand = k
                    else:
                        out.append(k)
                out += run
        if len(self.rx):
            for kind in ("hold", "down"):
                out += self._make(kind, 0, 0.0, src, x, rope)
        return out

    def _falls(self) -> list:
        """Off each open end: one link a stretch of speeds that comes down on one ground."""
        out = []
        ends = [(f.id, f.right if s > 0 else f.left, s) for f in self.map.floors.values() for s in (-1, 1)
                if (f.open_right if s > 0 else f.open_left) and not self.joined(f.id, s)]
        if not ends:
            return out
        v = np.linspace(0.1, 1.0, 19)
        src, x, side = (np.repeat([e[i] for e in ends], len(v)) for i in range(3))
        src = src.astype(np.int64)
        q = self._go("fall", src, x.astype(float), side, np.tile(v, len(ends)))
        key = self._key(q, src)
        for n, (s, at, sd) in enumerate(ends):
            j = np.arange(n * len(v), (n + 1) * len(v))
            cut = np.flatnonzero(np.diff(key[j])) + 1
            for a, b in zip(np.append(0, cut), np.append(cut, len(v))):
                i = j[a:b]
                if key[i[0]] == 0:
                    continue
                out.append(Link("fall", int(sd), int(s), int(q.node[i[-1]]), int(key[i[0]]), float(at), float(at), (float(at), float(at)),
                                (float(v[a]), float(v[b - 1])), None, v[a:b].copy(), q.x[i], q.node[i], q.t[i], not bool(q.sure[i[-1]])))
        return out

    def _ropes_links(self) -> list:
        out = []
        ok = [i for i in range(len(self.rx)) if self.rnode[i]]
        for i in ok:
            top, n = float(self.rtop[i]), int(self.rnode[i])
            out.append(Link("top", 0, -1 - i, n, self.ground[n], top, top, (top, top), (ANY, 1.0), None, np.array([top]), np.array([self.rx[i]]),
                            np.array([n]), np.zeros(1)))
            q = self.fly("off", -1 - i, float(self.rbot[i]))
            if q.mode == STAND and self.ground[q.node] != self.ground[n]:
                y = float(self.rbot[i])
                out.append(Link("off", 0, -1 - i, q.node, self.ground[q.node], y, y, (y, y), (ANY, 1.0), None, np.array([y]), np.array([q.x]),
                                np.array([q.node]), np.array([q.t])))
        if not ok:
            return out
        pts = [np.linspace(self.rtop[i] + 1.0, self.rbot[i], max(1, math.ceil((self.rbot[i] - self.rtop[i]) / STEP)) + 1) for i in ok]
        src, y = np.repeat([-1 - i for i in ok], [len(p) for p in pts]).astype(np.int64), np.concatenate(pts)
        for side in (-1, 1):
            out += self._make("leap", side, 1.0, src, y, lambda k: k > 0)
            out += self._make("leap up", side, 1.0, src, y, lambda k: k < 0)
        return out

    # ------------------------------------------------------------------ asked of it
    def find(self, kind: str, node: int, x: float, side: int = 0, to: int | None = None, v: float = 1.0, slack: float = 0.0) -> Link | None:
        """The link that this take-off belongs to (its window `slack` px wider); `to`: a node or rope it must end on."""
        want = None if to is None else self.ground.get(to, to)
        best = None
        for s in [n for n, g in self.ground.items() if g == self.ground[node]] if node > 0 else [node]:
            for k in self.out.get(s, ()):
                if k.kind != kind or k.side != side or want is not None and k.ground != want:
                    continue
                if kind == "fall":
                    if s == node and k.v[0] - 0.05 <= v <= k.v[1] + 0.05:
                        return k
                    continue
                lo, hi = self.window(k, v)
                off = max(lo - x, x - hi, 0.0)
                if off <= slack and (best is None or off < best[0]):
                    best = off, k
        return best and best[1]

    def window(self, k: Link, v: float = 1.0) -> tuple:
        """The link's take-off points at a speed of `v` of the walk: from a stand's window to the full walk's (from 0.2 on the flight is full)."""
        if k.stand is None or v >= 1.0 - self.c.kick:
            return k.lo, k.hi
        u = v / (1.0 - self.c.kick)
        return k.stand.lo + u * (k.lo - k.stand.lo), k.stand.hi + u * (k.hi - k.stand.hi)

    def price(self, k: Link, x: float | None = None) -> float:
        """Seconds of the link taken at x (y on a rope) at the full walk: from the feet leaving to standing (hanging) at its end."""
        s = float(k.secs[-1]) if x is None or k.kind == "fall" or len(k.xs) == 1 else float(np.interp(x, k.xs, k.secs))
        return self.hand.get(k.kind, 0.0) + s

    def table(self, points) -> "Table":
        return Table(self, points)


# ---------------------------------------------------------------------------------------------------- the seconds between places
class Table:
    """The seconds from anywhere on the map to each of `points` [(node, x)] (the key's delay not in them), by the cheapest way: walking and climbing at the character's
    speeds, the links at their prices, taken off `edge_px` inside their window at least - at its two ends, its middle, or at any point or
    other take-off in between. One relaxation for all points at once."""

    def __init__(self, net: Net, points):
        self.net, self.points = net, [(int(n), float(x)) for n, x in points]
        links = [k for k in net.links if k.counts and k.kind != "walk"]
        spots = {}                                                  # node -> its vertices' places
        for n, x in self.points:
            spots.setdefault(n, []).append(x)
        self._inner = []
        for k in links:
            lo, hi = k.sure
            m = min(net.c.link_edge_px, 0.4 * (hi - lo))
            lo, hi = lo + m, hi - m
            self._inner.append((lo, hi))
            spots.setdefault(k.src, []).extend((lo, (lo + hi) / 2, hi) if hi > lo else (lo,))
        for a, b, x in net.seams:
            spots.setdefault(a, []).append(x)
        node, at, self._line = [], [], {}
        for n in sorted(spots):
            v = np.unique(np.round(spots[n], 3))
            self._line[n] = (len(node), len(node) + len(v))
            node += [n] * len(v)
            at += v.tolist()
        self.node, self.at = np.array(node, np.int64), np.array(at)
        self.s = np.empty(len(at))                                  # its place in seconds along its floor or rope
        for n, (i, j) in self._line.items():
            self.s[i:j] = self._along(n, self.at[i:j])
        self._edges(links)
        self._relax()

    def _along(self, node: int, x) -> np.ndarray:
        if node < 0:
            return np.asarray(x, float) / self.net.motion.climb
        f = self.net.map.floors[node]
        return np.interp(x, f.xs, np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(f.xs), np.diff(f.ys)))])) / self.net.motion.walk

    def _near(self, node, x) -> tuple:
        """The vertices on either side of places on their floors -> (left, seconds to it, right, seconds to it); inf: none there."""
        l, dl, r, dr = np.zeros(len(x), np.int64), np.full(len(x), INF), np.zeros(len(x), np.int64), np.full(len(x), INF)
        for n in np.unique(node):
            if int(n) not in self._line:
                continue
            i, j = self._line[int(n)]
            w = np.flatnonzero(node == n)
            s = self._along(int(n), x[w])
            k = i + np.searchsorted(self.s[i:j], s, "right")        # the first one past it
            a, b = k > i, k < j
            l[w[a]], dl[w[a]] = k[a] - 1, s[a] - self.s[k[a] - 1]
            r[w[b]], dr[w[b]] = k[b], self.s[k[b]] - s[b]
        return l, dl, r, dr

    def _edges(self, links):
        u, of, cost, node, at = [], [], [], [], []
        self.links = links + [k for k in self.net.links if k.kind == "walk"]
        flights: dict = {}
        for i, k in enumerate(links):
            a, b = self._line[k.src]
            lo, hi = self._inner[i]
            w = np.arange(a, b)[(self.at[a:b] >= lo - 2e-3) & (self.at[a:b] <= hi + 2e-3)]
            if k.kind in ("top", "off"):
                u.append(w), of.append(np.full(len(w), i)), node.append(np.full(len(w), k.dst)), at.append(np.full(len(w), k.at[0]))
                cost.append(np.full(len(w), self.net.price(k)))
            else:
                kind = "leap up" if k.kind == "leap" and k.dst < 0 else k.kind
                flights.setdefault((kind, k.side), []).append((i, w))
        for (kind, side), v in flights.items():
            w, i = np.concatenate([q[1] for q in v]), np.concatenate([np.full(len(q[1]), q[0]) for q in v])
            q = self.net._go(kind, self.node[w], self.at[w], np.full(len(w), side), np.ones(len(w)))
            ok = self.net._key(q, self.node[w]) == np.array([links[j].ground for j in i])
            u.append(w[ok]), of.append(i[ok]), node.append(q.node[ok]), at.append(np.where(q.node < 0, q.y, q.x)[ok])
            cost.append((q.t + q.pull)[ok] + self.net.hand.get(kind.split(" ")[0], 0.0))
        for j, k in enumerate(self.links[len(links):], len(links)):
            a, b = self._line[k.src]
            w = a + int(np.argmin(np.abs(self.at[a:b] - k.lo)))
            u.append([w]), of.append([j]), node.append([k.dst]), at.append([k.lo]), cost.append([SEAM_S])
        cat = lambda v, t: np.concatenate([np.asarray(z, t) for z in v]) if v else np.zeros(0, t)      # noqa: E731
        u, of, node, at, cost = cat(u, np.int64), cat(of, np.int64), cat(node, np.int64), cat(at, float), cat(cost, float)
        o = np.argsort(u, kind="stable")
        self.u, self.of, self.to, self.land, self.cost = u[o], of[o], node[o], at[o], cost[o]
        self.ends = self._near(self.to, self.land)

    def _relax(self):
        P, V = len(self.points), len(self.at)
        D = np.full((V, P), INF)
        for p, (n, x) in enumerate(self.points):
            i, j = self._line[n]
            D[i + int(np.argmin(np.abs(self.at[i:j] - x))), p] = 0.0
        s = self.s[:, None]
        lines = list(self._line.values())
        l, dl, r, dr = self.ends
        first = np.flatnonzero(np.diff(self.u, prepend=-1)) if len(self.u) else np.zeros(0, np.int64)
        for _ in range(64):                                         # (a way has fewer links than this)
            for i, j in lines:                                      # walk and climb: both ways along each floor and rope
                if j - i > 1:
                    d, z = D[i:j], s[i:j]
                    np.minimum(d, np.minimum.accumulate(d - z, axis=0) + z, out=d)
                    np.minimum(d, (np.minimum.accumulate((d + z)[::-1], axis=0)[::-1]) - z, out=d)
            if not len(first):
                break
            c = np.minimum(D[l] + dl[:, None], D[r] + dr[:, None]) + self.cost[:, None]
            c = np.minimum.reduceat(c, first, axis=0)
            w = self.u[first]
            if not (c < D[w] - 1e-9).any():
                break
            D[w] = np.minimum(D[w], c)
        self.D = D

    def secs(self, node: int, x: float) -> np.ndarray:
        """From node at x (y on a rope) to each point; inf: no way."""
        l, dl, r, dr = self._near(np.array([node]), np.array([float(x)]))
        return np.minimum(self.D[l[0]] + dl[0], self.D[r[0]] + dr[0])

    def way(self, node: int, x: float, point: int) -> list | None:
        """The links to a point, each with its take-off; []: a walk; None: no way."""
        n, x = int(node), float(x)
        goal = self.points[point]
        l, dl, r, dr = self.ends
        rest = np.minimum(self.D[l, point] + dl, self.D[r, point] + dr) + self.cost if len(self.u) else np.zeros(0)
        out = []
        while len(out) < 64:
            here = float(self._along(n, np.array([x]))[0])
            walk = abs(float(self._along(n, np.array([goal[1]]))[0]) - here) if n == goal[0] else INF
            e = np.flatnonzero(self.node[self.u] == n)
            c = np.abs(self.s[self.u[e]] - here) + rest[e]
            best = int(c.argmin()) if len(e) else -1
            if best < 0 or walk <= c[best] + 1e-9:
                return out if np.isfinite(walk) else None
            if not np.isfinite(c[best]):
                return None
            i = e[best]
            out.append(Leg(self.links[self.of[i]], float(self.at[self.u[i]])))
            n, x = int(self.to[i]), float(self.land[i])
        return None


# ---------------------------------------------------------------------------------------------------- the facts in force
class Nets:
    """The table of the facts in force, one kept for every state of them (a buff on, a buff off). A new state is built while the old table serves:
    a worker thread has it built BY A CHILD PROCESS and reads it in small pieces. A thread alone would share the GIL with the tick, whose
    p99 went from 39 to 62 ms beside it (tools/nav/replay_links.py `tick`). Should the child fail, the worker builds it itself."""

    def __init__(self, terrain: Terrain, motion: Motion, hand: Hand, points, first: Table | None = None):
        """`first`: the table of `motion`, when it is built already."""
        self.map, self.hand, self.points = terrain, hand, list(points)
        self._kept: dict = {}
        self._thread: threading.Thread | None = None
        self.failed: str | None = None                              # why the last child did not do it
        self.now = self._kept[motion] = first or self._build(motion)

    def _build(self, motion: Motion) -> Table:
        return Net(self.map, motion, self.hand).table(self.points)

    def follow(self, motion: Motion) -> None:
        """Each tick: the table of these facts when it is built, else it is asked for and the last one serves on."""
        if motion == self.now.net.motion:
            return
        t = self._kept.get(motion)
        if t is not None:
            self.now = t
        elif not self.building:
            self._thread = threading.Thread(target=self._work, args=(motion,), name="links", daemon=True)
            self._thread.start()

    def _work(self, motion: Motion) -> None:
        try:
            t = _from_child(self.map, motion, self.hand, self.points)
            self.failed = None
        except (OSError, EOFError, pickle.PickleError) as e:
            self.failed = f"{type(e).__name__}: {e}"
            t = self._build(motion)
        self._kept[motion] = t

    @property
    def building(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def wait(self) -> None:
        if self._thread is not None:
            self._thread.join()


def _from_child(terrain: Terrain, motion: Motion, hand: Hand, points) -> Table:
    bare = copy.copy(terrain)
    bare.graph = None                                               # (it holds a lock, and nothing here asks it)
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if sys.platform == "win32" else 0
    with subprocess.Popen([sys.executable, "-c", CHILD, str(STYLES.parent)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=flags) as p:
        with p.stdin:
            pickle.dump((bare, motion, hand, points), p.stdin, pickle.HIGHEST_PROTOCOL)
        net, table = Net.__new__(Net), Table.__new__(Table)
        links = []
        for part in iter(lambda: pickle.load(p.stdout), None):      # (a piece takes a fraction of a ms: the GIL is let go between them)
            kind, d = part
            if kind == "links":
                links += d
            else:
                (net if kind == "net" else table).__dict__.update(d)
    net.map, net.links, table.net = terrain, links, net
    net.out = {}
    for k in links:
        net.out.setdefault(k.src, []).append(k)
    table.links = [links[i] for i in table.links]
    return table


def _serve() -> None:
    """The child: the map, the facts and the points from stdin, the table to stdout."""
    terrain, motion, hand, points = pickle.load(sys.stdin.buffer)
    t = Net(terrain, motion, hand).table(points)
    at = {id(k): i for i, k in enumerate(t.net.links)}

    def say(*part):
        pickle.dump(part[0] if part == (None,) else part, sys.stdout.buffer, pickle.HIGHEST_PROTOCOL)
    for name, v in t.net.__dict__.items():
        if name not in ("map", "links", "out"):
            say("net", {name: v})
    for i in range(0, len(t.net.links), 8):
        say("links", t.net.links[i:i + 8])
    for name, v in t.__dict__.items():
        if name != "net":
            say("table", {name: [at[id(k)] for k in v] if name == "links" else v})
    say(None)
    sys.stdout.buffer.flush()
