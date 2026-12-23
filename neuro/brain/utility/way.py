"""The old mover under the utility brain (PLAN-movement step MV-1): SCAFFOLDING, deleted in MV-3 with the body model's links
(nav/links.py) and the new mover in its place. `brain/moves.py`, `brain/travel.py` and `nav/navmap.py` are used as they are.

THE LINKS A WAY MAY USE (`Roads`): navmap's own over the tracker's graph, less - by kind and geometry, never by a name -
    every FALL (walking off a floor's end: navmap lands it 8 px out, a real flight goes on: 14 of 44 name the wrong floor on
        the first live map);
    a jump, drop, grab or leap whose take-off WINDOW is under `WINDOW` px (one sample wide: a hole of the arc search);
    every move to or from a ROPE WITH NO FLOOR AT ITS TOP (it leads nowhere);
    a drop through a floor the client marks `forbidFallDown` (the game refuses it: docs/game_rules.md A2);
    navmap's own WALK links (two floors that cross on paper) - in their place the seams of the places' grounds (places.py),
        walked both ways.
They are built from the facts registry's walk, climb and jump, on a thread when those change (a buff, a level) - the old
links serve until the new are ready - and kept by those values.
THE SECONDS (`secs`): from where we are to every standing point of the places, one search: navmap's own prices (the walk or
climb to a take-off point + a fixed price a move: graph.ROUTE_COST), every way into a node kept, so that the last walk is
priced from where each lands.
ONE GO UNDER WAY (`Way`): `travel.Travel` to a node and an x on it, pressing the walk, up, down and jump keys through a
driver's `hold` and `tap` (the Motor's: hunt_utility.Door). A move that stands still short of its run-up (`STILL_S`) runs from
where it is, once; a RUNNING TAKE-OFF jumps at a told speed of config `run_up_px_s` (`_Travel`; moves.py's own 90 is told only
0.1 s after a short run-up is over: back and forth before the jump); a last walk the old mover ends "close enough" (`CLOSE`) is there; one that fails or lands elsewhere plans again from where it is and BANS NOTHING (Travel's blacklist is kept empty); `news` tells each such move by its link, for the log. `leavable`: it can
be left now for something else - on the ground or a rope, with no jump of its own under way.
"""
import heapq
import threading
from functools import partial

import numpy as np

from ...config import Utility
from ...nav.navmap import Link, NavMap
from ...track.graph import ROUTE_COST
from ..moves import JUMP_TAP, Grab, Jump, Wish
from ..travel import Travel

WINDOW = 10.0                   # px
TOL = 10.0                      # a go is there within this of its x (Travel's own)
CLOSE = TOL + 12.0              # ... and where moves.walk_to calls the last walk "close enough", up to this far short
WINDOWED = ("jump", "drop", "grab", "leap")
FLYING = ("air", "crouch")      # moves.Move phases with a jump of ours pressed and not landed
STILL_S = 0.45                  # moves.walk_to settles 0.35 s at most between two taps
JUMP_S = 0.3                    # a jump key asked for this lately may not show in the picture yet


class Roads:
    def __init__(self, places, nav):
        """`places`: places.Places; `nav`: config.Nav with the registry's values (track/facts.nav_of)."""
        self.places, self._kept, self._want, self._thread = places, {}, None, None
        self._swap(nav, self._build(nav))

    # ---- the links ---------------------------------------------------------------------------------------------------
    @staticmethod
    def _key(nav) -> tuple:
        return tuple(sorted((k, v) for k, v in vars(nav).items() if isinstance(v, (int, float))))

    def _build(self, nav) -> tuple:
        g, p = self.places.g, self.places
        nm = NavMap(dict(g.platforms), list(g.ropes), list(g.walls), [], nav)
        blind = {nm.rope_id(i) for i, r in enumerate(nm.ropes) if nm._top_platform(r) is None}
        no_drop = {int(n) for n in g.seg_node[g.seg_forbid]}
        nm.links = [k for k in nm._find_links()
                    if k.kind not in ("fall", "walk") and not (k.src in blind or k.dst in blind)
                    and not (k.kind in WINDOWED and k.hi - k.lo < WINDOW) and not (k.kind == "drop" and k.src in no_drop)]
        nm.links += [Link("walk", a, b, x, x) for a, b, x in p.seams]
        out = {}
        for k in nm.links:
            out.setdefault(k.src, []).append((k, ROUTE_COST[k.kind]))
        return nm, out, {}

    def _swap(self, nav, built) -> None:
        self._kept[self._key(nav)] = built
        self.nav, self._out, self._land = built

    def follow(self, nav) -> None:
        """The links of these values: at once when they were built before, else built on a thread and taken at a later call."""
        key = self._key(nav)
        if key == self._key(self.nav.cfg):
            return
        if key in self._kept:
            self._swap(nav, self._kept[key])
        elif not self.building:
            def work():
                self._kept[key] = self._build(nav)
            self._thread = threading.Thread(target=work, name="roads", daemon=True)
            self._thread.start()

    @property
    def building(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def wait(self) -> None:
        if self._thread is not None:
            self._thread.join()

    # ---- the seconds -------------------------------------------------------------------------------------------------
    def secs(self, node: int, pos: float) -> np.ndarray:
        """Seconds from `node` at `pos` (x on a floor, y on a rope) to each of the places' standing points (inf: no way)."""
        cfg, p = self.nav.cfg, self.places
        best, into, done = {node: 0.0}, {node: [(0.0, pos)]}, set()
        heap, n = [(0.0, 0, node, pos)], 0
        while heap:
            c, _, u, at = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            v = cfg.climb_speed if u < 0 else cfg.walk_speed
            for k, price in self._out.get(u, ()):
                t = k.lo if at < k.lo else k.hi if at > k.hi else at
                nc = c + abs(t - at) / v + price
                key = (k, round(t))
                land = self._land.get(key)
                if land is None:
                    land = self._land[key] = self.nav.landing(k, t)
                into.setdefault(k.dst, []).append((nc, land))
                if nc < best.get(k.dst, np.inf):
                    best[k.dst] = nc
                    n += 1
                    heapq.heappush(heap, (nc, n, k.dst, land))
        out = np.full(len(p.px), np.inf)
        for nd, ways in into.items():
            if nd < 0:
                continue
            i = p.points_of(nd)
            w = np.array(ways)
            out[i] = (w[:, 0][:, None] + np.abs(p.px[i][None, :] - w[:, 1][:, None]) / cfg.walk_speed).min(axis=0)
        return out


class _Travel(Travel):
    """Travel, but each of its running take-offs has the run-up below (`moves.py` and brain v2's Travel stay as they are)."""

    def __init__(self, *a, run_up: float, **k):
        super().__init__(*a, **k)
        self.run_up = run_up

    def _next(self, now, s):
        super()._next(now, s)
        if isinstance(self.move, (Jump, Grab)):
            self.move.run_up = partial(_run_up, self.move, self.run_up)


def _run_up(m, told: float, now, s, d) -> Wish:
    """`moves.Move.run_up`, its jump at a told speed of `told` px/s: inside the window, at the drawn take-off point or past it."""
    if m.phase == "run":
        far = m.w_hi if m.dir > 0 else m.w_lo
        lead = abs(s.vx) * 0.06                           # (run_up's own: our reaction + the frame's age)
        if (s.x - far) * m.dir <= 0 and (s.x - m.x_t) * m.dir >= -lead and s.vx * m.dir >= told:
            m.go("air", now)
            return Wish(d, [("jump", JUMP_TAP, 0.0)])
        if (s.x - far) * m.dir <= 0:
            return Wish(d)
    return type(m).run_up(m, now, s, d)                   # the approach; past the window's far end: back and again


class _Never(dict):
    """Travel's count of a link's failures, always at its first: nothing is ever banned."""

    def get(self, k, default=None):
        return 0


class _Keys:
    """The driver, with the time of the last jump key asked for."""

    def __init__(self, driver, way, now):
        self.d, self.way, self.now = driver, way, now
        if hasattr(driver, "cancel_taps"):
            self.cancel_taps = lambda: driver.cancel_taps(way.jump_key)     # never another's tap (a potion's)

    def hold(self, keys):
        self.way.held = frozenset(keys)
        self.d.hold(keys)

    def tap(self, key, secs, after=0.0):
        if key == self.way.jump_key:
            self.way.jump_t = self.now + after
        return self.d.tap(key, secs, after)


class Way:
    def __init__(self, nav, node: int, x: float, hz, jump_key: str = "jump", run_up: float = Utility.run_up_px_s):
        self.nav, self.node, self.x, self.jump_key = nav, int(node), float(x), jump_key
        self.travel = _Travel(nav, self.node, self.x, hz, {"jump": jump_key}, tol=TOL, run_up=run_up)
        self.travel.fails = _Never()
        self.jump_t = -np.inf
        self.held = frozenset()                 # the keys it keeps down now
        self._told, self.still_t, self._ran = 0, None, None
        self._last = None                       # the link of the move under way

    @property
    def status(self) -> str:
        return self.travel.status

    @property
    def side(self) -> int:
        """The side of the walk key it keeps down (0: none)."""
        return ("right" in self.held) - ("left" in self.held)

    @property
    def reason(self):
        return self.travel.reason

    @property
    def move(self) -> str | None:
        """The move under way, for the log: its kind, and a link's two nodes."""
        m = self.travel.move
        return None if m is None else m.kind if m.link is None else f"{m.kind} {m.link.src}>{m.link.dst}"

    def step(self, now: float, s, driver) -> str:
        """One look: `s` = our nav.selfstate.SelfState."""
        tr = self.travel
        self._last = None if tr.move is None else tr.move.link
        n, walks = len(tr.events), len(tr.log)
        tr.step(now, s, _Keys(driver, self, now))
        m = tr.move
        if (tr.status == "run" and tr.log[walks:] and tr.log[-1][:2] == ("walk_to", True) and s.platform == self.node
                and abs(s.x - self.x) <= CLOSE):        # Travel would walk to the same x again, until it is "stuck"
            tr.status, tr.move = "done", None
            driver.hold(set())
            return tr.status
        if m is None or m.phase != "approach" or self.held or abs(s.vx) > 5 or s.state != "ground":
            self.still_t = None
        elif self.still_t is None:
            self.still_t = now
        elif now - self.still_t > STILL_S:      # moves.walk_to's "close enough", short of its run-up: it waits for its timeout
            self.still_t, self._last = None, m.link
            if getattr(m, "x_s", None) is not None and getattr(m, "dir", 0) and self._ran is not m:
                self._ran = m                   # ... so it is close enough: the run starts from here, once
                m.go("run", now)
                return tr.status
            tr._event(now, "failed", f"{m.kind} stood still short of its run-up")
            tr._replan(now, s)
        for k, e in enumerate(tr.events[n:], n):        # the move an event is of: the one under way when it ended
            tr.events[k] = (*e, self._last)
        return tr.status

    def leavable(self, now: float, place: str) -> bool:
        """`place`: where we are now (stand / rope / air). The first look after a landing is one: before the next move."""
        m = self.travel.move
        if place == "air":
            return False
        if m is not None and m.left_ground:
            return True                         # its jump is over
        return (m is None or m.phase not in FLYING) and now - self.jump_t > JUMP_S

    def news(self) -> list:
        """[(the link or None, what happened)] of the moves that failed or landed elsewhere since the last call."""
        new, self._told = self.travel.events[self._told:], len(self.travel.events)
        return [(e[3] if len(e) > 3 else None, f"{e[1]}: {e[2]}") for e in new if e[1] in ("failed", "elsewhere", "stuck")]
