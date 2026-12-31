"""Where a rest is safe (PLAN-utility B10, step 5; measurement 8): a map's resting places, from its floors, ropes, spawn points and its
mobs' body boxes - for any map and any character, once at the hunt's start (`places`, ~0.05 s). No picture, no memory of the hunt.

OUR BODY is a line from our feet to `rest_body_px` over them, with no width. Our feet's height is out at an x where some mob's body box
(the facts `mob.<kind>.walk_box`, `.hop_box`), `rest_margin_px` added, can cross that line:
  who stands where   a kind stands on every floor that holds a spawn point of it and on the floors joined level to it (an end within 3 px
              of the other's surface). A HOPPING kind also gets up to a floor at most `rest_hop_px` over its own, and off an open end down
              onto what is under it. A kind that cannot move stays at its spawn points.
  walked through     over the ground within the box's half width of x: from the box's top down to its foot.
  hopped through     `rest_hop_px` more upwards (docs/game_rules.md C4), from take-offs `rest_drift_px` / 2 further aside; and past an
              open end `rest_drift_px`, from that hop's top down to the next floor.
  flown through      everything: a flying kind has no limit we have seen, so a map that has one has no resting place.
THE PLACES (`Place`): "safe" = an unbroken piece of a rope, `rest_rope_px` or longer, that nothing of this reaches; or `rest_floor_px` or
more of a floor nobody stands on. "hop" = a rope with no safe piece: its pieces that only a hopping body reaches (0.22 touches a minute
measured; the rest 2.9). The way there is not judged here (rest.py asks the mover): a rope nobody can get to is on the list too.
"""
from collections import defaultdict
from typing import NamedTuple

import numpy as np

LEVEL = 3                       # px: an end this near another floor's surface is joined level to it
STEP = 5                        # px: a floor is looked at this finely
BOX = (30, 60, 0)               # the body of a kind whose files give none


class Place(NamedTuple):
    kind: str                   # "safe" / "hop"
    node: int                   # the rope (< 0) or the floor
    lo: float                   # a rope: the heights of our feet, y down; a floor: x
    hi: float
    x: float | None = None      # the rope's x ...
    top: float | None = None    # ... and its upper end


def places(graph, facts, cfg) -> list:
    """The map's resting places: the ropes, then the floors. `graph`: track/graph.Graph (no edges needed); `facts`: the registry with the
    map's kinds in it; `cfg`: config.Utility."""
    return _Map(graph, facts, cfg).places()


def cut(lo: float, hi: float, out) -> list:
    """The pieces of [lo, hi] outside the intervals `out`."""
    pieces, at = [], lo
    for a, b in sorted(out):
        if b < at:
            continue
        if a > hi:
            break
        if a > at:
            pieces.append((at, min(a, hi)))
        at = max(at, b)
    if at < hi:
        pieces.append((at, hi))
    return pieces


class _Map:
    def __init__(self, graph, facts, cfg):
        self.g, self.f, self.c = graph, facts, cfg
        self.line = {int(i): graph.outline(i)[:2] for i in graph.ids if i > 0}
        self.on = defaultdict(set)              # floor -> the kinds that can stand on it
        self.fixed, self.flown = [], False      # [(kind, x, y)] of the kinds that cannot move; is anything flying here
        self.ends = defaultdict(list)           # floor -> [(an open end's x, its side, the y a body falls to there)]
        if self.line and len(graph.spawn_kind):
            self._stand()

    def _fact(self, kind: int, name: str):
        return self.f.get(f"mob.{kind}.{name}")

    def _box(self, kind: int) -> tuple:
        return self._fact(kind, "walk_box") or BOX

    def _y(self, floor: int, x: float) -> float:
        return float(np.interp(x, *self.line[floor]))

    def _under(self, x: float, y: float, but: int):
        """(the first floor under (x, y) other than `but`, its y there), or None."""
        got = [(self._y(f, x), f) for f, (lx, _) in self.line.items() if f != but and lx[0] <= x <= lx[-1]]
        got = [v for v in got if v[0] > y + 1]
        return min(got)[::-1] if got else None

    def _stand(self) -> None:
        g = self.g
        for k, x, y, n in zip(g.spawn_kind.tolist(), g.spawn_x.tolist(), g.spawn_y.tolist(), g.spawn_node.tolist()):
            if self._fact(k, "fly"):
                self.flown = True
            elif self._fact(k, "walks") is False and not self._fact(k, "jump"):
                self.fixed.append((k, x, y))
            elif n > 0:
                self.on[n].add(k)
        level, hops = self._ways()
        todo = [(f, k) for f, ks in self.on.items() for k in ks]
        while todo:
            f, k = todo.pop()
            for b in level[f] | hops[f] if self._fact(k, "jump") else level[f]:
                if k not in self.on[b]:
                    self.on[b].add(k)
                    todo.append((b, k))

    def _ways(self) -> tuple:
        """({floor: the floors joined level to it}, {floor: the ones a hop from it, or off its open ends, gets to})."""
        g, hop, drift = self.g, self.c.rest_hop_px, self.c.rest_drift_px
        level, hops = defaultdict(set), defaultdict(set)
        for a, (ax, ay) in self.line.items():
            for b, (bx, by) in self.line.items():
                if a == b:
                    continue
                for x, y in ((ax[0], ay[0]), (ax[-1], ay[-1])):
                    if bx[0] - 2 <= x <= bx[-1] + 2 and abs(self._y(b, x) - y) <= LEVEL:
                        level[a].add(b)
                        level[b].add(a)
                lo, hi = max(ax[0], bx[0] - 30), min(ax[-1], bx[-1] + 30)
                if lo > hi:
                    continue
                xs = np.append(np.arange(lo, hi + 1, 10), hi)
                rise = np.interp(xs, ax, ay) - np.interp(xs, bx, by)
                if ((rise > 1) & (rise <= hop)).any():
                    hops[a].add(b)
            k = g.index[a]
            for x, y, side, is_open in ((ax[0], ay[0], -1, g.open_left[k]), (ax[-1], ay[-1], 1, g.open_right[k])):
                under = [u for u in (self._under(x + side * d, y, a) for d in (3, drift / 2, drift)) if u] if is_open else []
                if under:
                    hops[a] |= {f for f, _ in under}
                    self.ends[a].append((float(x), side, max(v for _, v in under)))
        return level, hops

    def _span(self, floor: int, lo: float, hi: float):
        """The floor's (highest, lowest) y within [lo, hi], or None: it has nothing there."""
        lx, ly = self.line[floor]
        lo, hi = max(lo, lx[0]), min(hi, lx[-1])
        if lo > hi:
            return None
        v = [self._y(floor, lo), self._y(floor, hi), *ly[(lx > lo) & (lx < hi)].tolist()]
        return min(v), max(v)

    def out(self, x: float) -> tuple:
        """(the heights of our feet at x that a walking body reaches, the ones a hopping body reaches), y intervals."""
        c = self.c
        m, body, hop, drift = c.rest_margin_px, c.rest_body_px, c.rest_hop_px, c.rest_drift_px
        walk, hopped = [], []
        for f, ks in self.on.items():
            for k in ks:
                half, top, foot = self._box(k)
                s = self._span(f, x - half, x + half)
                if s:
                    walk.append((s[0] - top - m, s[1] - foot + body + m))
                if not self._fact(k, "jump"):
                    continue
                half, top, foot = self._fact(k, "hop_box") or (half, top, foot)
                s = self._span(f, x - half - drift / 2, x + half + drift / 2)
                if s:
                    hopped.append((s[0] - hop - top - m, s[1] - foot + body + m))
                hopped += [(self._y(f, end) - hop - top - m, fall + body + m) for end, side, fall in self.ends[f]
                           if -half <= (x - end) * side <= drift + half]
        for k, at, y in self.fixed:
            half, top, foot = self._box(k)
            if abs(x - at) <= half:
                walk.append((y - top - m, y - foot + body + m))
        return walk, hopped

    def places(self) -> list:
        if self.flown or not self.line:
            return []
        g, c, found = self.g, self.c, []
        for r in range(len(g.rope_x)):
            x, top, foot = float(g.rope_x[r]), float(g.rope_top[r]), float(g.rope_bottom[r])
            walk, hopped = self.out(x)
            for kind, out in (("safe", walk + hopped), ("hop", walk)):
                long = [(a, b) for a, b in cut(top, foot, out) if b - a >= c.rest_rope_px]
                if long:
                    found += [Place(kind, -1 - r, float(a), float(b), x, top) for a, b in long]
                    break
        for f, (lx, _) in self.line.items():
            if self.on.get(f):
                continue
            xs = np.arange(lx[0], lx[-1] + 0.1, STEP)
            ok = [not any(a <= y <= b for part in self.out(x) for a, b in part) for x, y in zip(xs, np.interp(xs, *self.line[f]))]
            at = np.flatnonzero(np.diff(np.concatenate([[0], np.array(ok, int), [0]])))
            found += [Place("safe", f, float(xs[a]), float(xs[b - 1])) for a, b in zip(at[::2], at[1::2]) if xs[b - 1] - xs[a] >= c.rest_floor_px]
        return found
