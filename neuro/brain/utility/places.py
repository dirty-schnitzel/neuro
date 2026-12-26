"""Grounds and places (PLAN-movement V2): the map cut into the stretches the brain chooses among (where.py). Built once
from the tracker's graph (track/graph.py), by geometry alone - no node, no map and no character is named here.

A GROUND: the graph's nodes that a plain walk joins BOTH ways. One foothold chain is one node; where a chain's end stands
on another chain's surface (within `navmap.SAME`, 4 px up or down) and no wall rises there, we walk from one onto the other
and back: one ground. A ramp whose low end stands higher over the next floor is no part of that floor's ground: a walk goes
past under it, up it is a jump (docs/game_rules.md A6). `seams` = where such walks pass: (from, to, x), each way - the
mover's walk links (nav/links.py). Why grounds: a hop along one slope is no change of floor, and a mob walks over a seam.
A PLACE: a stretch of one ground at most one reach long - a ground of length L is cut evenly into ceil(L / R) - because
from one such stretch the same mobs can be shot. `cut(reach)` makes them, again when the reach changes (a skill's level, the
character's file).
    lo, hi, ground          each place's x range and its ground's index
    px, py, point_node, point_place    THE STANDING POINTS: a point each twelfth of a reach on every node's surface, kept
                            `place_edge_px` off the ground's ends (a mover stops within a few px of where it is sent);
                            a short ground: its middle at least
    spawn_place, spawns     each spawn point's place (-1: none), and how many each place has
    at(node, x)             the place at x on that node's ground (None: a rope, no node)
    name(k)                 the place in the log: its ground's first node, and which stretch of it
"CAN BE SHOT FROM" (`shots`): a mob can be shot from a place when the star's band (situation.py), taken from some standing
point of it - standing there, to the side the mob is on - reaches the mob's body `off_deep_px` deep (Combat's own measure).
By the mob's x and y, NEVER by its node: a flying mob has no floor, and a neighbour's mob is shot from ours when the band
reaches it. THE LIP is not asked here - a point where Combat then finds no shot is passed over by where.py.
IN VIEW (`view`): the share of each place's standing points whose body-height point is in the picture and under none of the
windows drawn over it (the minimap).
"""
import math

import numpy as np

from ...nav.navmap import SAME
from .situation import band_depths

STEPS = 12                      # standing points a reach
BODY_PX = 30.0                  # a thing standing at a point shows this far above it


class Ground:
    def __init__(self, nodes: tuple, lo: float, hi: float):
        self.nodes, self.lo, self.hi = nodes, lo, hi

    @property
    def length(self) -> float:
        return self.hi - self.lo


class Places:
    def __init__(self, graph, cfg):
        """`graph`: track/graph.Graph; `cfg`: config.Utility."""
        self.g, self.cfg = graph, cfg
        plats = graph.platforms
        self.seams = self._find_seams(graph)
        root = {n: n for n in plats}

        def find(n):
            while root[n] != n:
                n = root[n]
            return n

        for a, b, _ in self.seams:
            ra, rb = find(a), find(b)
            if ra != rb:
                root[max(ra, rb)] = min(ra, rb)
        members = {}
        for n in sorted(plats):
            members.setdefault(find(n), []).append(n)
        self.grounds = [Ground(tuple(ns), float(min(plats[n].left for n in ns)), float(max(plats[n].right for n in ns)))
                        for ns in members.values()]
        self._ground = {n: k for k, g in enumerate(self.grounds) for n in g.nodes}
        self.reach = None

    @staticmethod
    def _find_seams(graph) -> list:
        """[(from, to, x)]: a chain's end on another's surface, no wall there (navmap's `open_left` / `open_right`)."""
        ps, out = graph.platforms, set()
        if not ps:
            return []
        ids = np.array(list(ps), np.int64)
        left, right = np.array([ps[n].left for n in ids]), np.array([ps[n].right for n in ids])
        for a in ps.values():
            for x, free in ((a.left, a.open_left), (a.right, a.open_right)):
                if not free:
                    continue
                for n in ids[(left <= x) & (x <= right)].tolist():
                    if n != a.id and abs(ps[n].y_at(x) - a.y_at(x)) <= SAME:
                        out.update({(a.id, n, float(x)), (n, a.id, float(x))})
        return sorted(out)

    def ground_of(self, node) -> int | None:
        """The index of a node's ground (None: a rope, no node of the map)."""
        return self._ground.get(int(node)) if node is not None else None

    # ---- the cut ---------------------------------------------------------------------------------------------------
    def cut(self, reach: float) -> None:
        if reach == self.reach:
            return
        self.reach, edge = float(reach), self.cfg.place_edge_px
        lo, hi, of, self._first, self._n = [], [], [], [], []
        px, node, place = [], [], []
        for k, g in enumerate(self.grounds):
            n = max(1, math.ceil(g.length / reach - 1e-9))
            w = g.length / n
            self._first.append(len(lo))
            self._n.append(n)
            for i in range(n):
                of.append(k)
                lo.append(g.lo + i * w)
                hi.append(g.hi if i == n - 1 else g.lo + (i + 1) * w)
            m = min(edge, g.length / 3)             # a small step: its middle third
            for nd in g.nodes:
                p = self.g.platforms[nd]
                a, b = max(p.left, g.lo + m), min(p.right, g.hi - m)
                if b < a:
                    a = b = min(max((p.left + p.right) / 2, p.left), p.right)
                xs = np.linspace(a, b, max(1, math.ceil((b - a) / (reach / STEPS))) + 1) if b > a else np.array([a])
                px.append(xs)
                node.append(np.full(len(xs), nd, np.int64))
                place.append(self._first[k] + np.clip(((xs - g.lo) / max(w, 1e-9)).astype(np.int64), 0, n - 1))
        self.lo, self.hi, self.ground = np.array(lo), np.array(hi), np.array(of, np.int64)
        self._cut = {nd: (self._first[k], self._n[k] - 1, g.lo, max(g.length / self._n[k], 1e-9)) for k, g in enumerate(self.grounds) for nd in g.nodes}
        cat = lambda v, t: np.concatenate(v) if v else np.zeros(0, t)       # noqa: E731
        self.px, self.point_node, self.point_place = cat(px, float), cat(node, np.int64), cat(place, np.int64)
        self.py = np.asarray(self.g.surface_y(self.point_node, self.px), float)
        self.points = np.maximum(np.bincount(self.point_place, minlength=len(lo)), 1)
        self._of_node = {int(n): np.flatnonzero(self.point_node == n) for n in np.unique(self.point_node)}
        at = [self.at(int(n), float(x)) for n, x in zip(self.g.spawn_node, self.g.spawn_x)]
        self.spawn_place = np.array([-1 if k is None else k for k in at], np.int64)
        self.spawns = np.bincount(self.spawn_place[self.spawn_place >= 0], minlength=len(lo))

    def __len__(self) -> int:
        return len(self.lo)

    def at(self, node, x: float) -> int | None:
        c = self._cut.get(node)                 # (asked for every mob on every look)
        if c is None:
            return None
        first, last, lo, w = c
        i = int((x - lo) / w)
        return first + (0 if i < 0 else last if i > last else i)

    def of_ground(self, k: int) -> range:
        """The places of the ground k."""
        return range(self._first[k], self._first[k] + self._n[k])

    def points_of(self, node: int) -> np.ndarray:
        """The standing points on a node."""
        return self._of_node[int(node)]

    def name(self, k: int) -> str:
        g = int(self.ground[k])
        return f"{self.grounds[g].nodes[0]}.{k - self._first[g] + 1}"

    # ---- what the brain asks -----------------------------------------------------------------------------------------
    def shots(self, f, x, y, body) -> np.ndarray:
        """(standing points, mobs) bool: from which points each mob can be shot. `f`: OurFacts; `x`, `y`: the mobs' feet;
        `body`: a row a mob - its body's left edge, top and right edge around its feet (`Situation.mob_body`)."""
        return self.shots_from(f, self.px, self.py, x, y, body)

    def shots_from(self, f, px, py, x, y, body) -> np.ndarray:
        """... from any places (px, py): where our feet are."""
        left, top, right = np.asarray(body, float).T
        d = np.asarray(x, float)[None, :] - px[:, None]
        dy = np.asarray(y, float)[None, :] - py[:, None]
        plus = d >= 0
        lo = np.where(plus, d + left, -d - right)
        hi = np.where(plus, d + right, -d - left)
        return band_depths(f.band, lo, hi, dy + top, dy) >= self.cfg.off_deep_px

    def view(self, rect, holes=()) -> np.ndarray:
        """The share of each place in the picture. `rect`: (x0, y0, x1, y1) of the picture on the map; `holes`: the windows
        drawn over it, the same way."""
        return np.bincount(self.point_place, self.seen_points(self.px, self.py, rect, holes), len(self.lo)) / self.points

    @staticmethod
    def seen_points(x, y, rect, holes=()) -> np.ndarray:
        y = y - BODY_PX
        ok = (x >= rect[0]) & (x < rect[2]) & (y >= rect[1]) & (y < rect[3])
        for h in holes:
            ok &= ~((x >= h[0]) & (x < h[2]) & (y >= h[1]) & (y < h[3]))
        return ok
