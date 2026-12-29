"""Where to go (PLAN-movement V1, V3-V6): seen first, believed only when none is in view. The Combat goal asks (`choose`) at a
decision with no shot on offer; its options `go` and `linger` act on the answer (combat.py). Places: places.py; the ways and
their seconds: mover.py. Every number here is a fact of the character (the registry), a rule of the game (config, with its
source), measured by this run, or the player's (the style file's `where`, in seconds) - none is a map's or a character's.

WHAT THE BOT MAY KNOW: the picture, and what the run remembers of it (`observe`, every tick).
    known       every live mob's last sighting: its kind, x, y and floor, when. A walker's x is trusted `where_walk_s` (3 s), its
                ground for good: after that it is spread evenly over its ground's places out of view that were not looked at since.
                Forgotten when it is seen dying, or its place - after those seconds every place of its ground, together or
                one after another - has been in the picture `where_look_s` without it.
                With config `where_forget_old` also when not seen for `where_rounds` rounds: a ground wider than the picture, or with
                a place always covered, may never be looked at whole, and one mob lost and seen again under new ids would be
                remembered once for each. Rounds of `respawn_s`, not THE CLOCK's: it waits while nothing dies, ids break all the
                same. A FLYING KIND HAS NO GROUND: it is placed
                by its x and y - which places can shoot it - and left nowhere (its ids break: nothing rests on them).
    away        a place goes OUT of view when none of its points was in the picture for `where_gone_s`, and is BACK when
                `where_back_share` of them have been for `where_look_s`, or we have stood on it that long (a window over it: no
                better look is to be had): an ARRIVAL, where found and expected are compared.
    THE CLOCK   (`Clock`) births come in rounds, `respawn_s` (7.083 s) after the last birth seen; with no death known since the
                last round it waits, and the round comes 0-1 s after the next death. Every birth seen sets it again.
THE BELIEF: the mobs expected at a place out of view = c x [left + r x free x rounds], at most its spawn points, or the walkers seen there
    a moment ago (`believed`).
    left = the walkers last seen there; free = its spawn points with no mob of THEIR kind known within `block_px`; rounds = the
    rounds by the clock since it was last seen (a place never seen: `where_unseen_rounds`), the one due before we are there
    included; r = the births seen per free spawn point in view per round, over the last `where_rounds` rounds; c = this run's
    ratio of mobs found to mobs expected over its arrivals, with a memory of `where_memory_s`, 1 at the start. r starts at
    `where_rate`, weighing `where_rate_n` points, so a few empty rounds never make it nothing. A flying kind: the place's own
    mean of the flyers found on arriving. The belief ranks places; it does not predict one.
    stood       when we last stood on each ground, our tag read, over the whole run: THE GROUND JUST LEFT, below.
THE CANDIDATES (`choose`): (a) THE SEEN TIER: every place of the area from which a live mob in view can be shot - by its x and
    y - that will outlive our stars in flight; and the place we are going to, while the mob it was chosen for is remembered
    there (our own walk moves the picture: two mobs at its two edges would send us back and forth) and we do not stand at its
    point yet. (b) THE BELIEVED TIER, only when there is none: every place believed to hold something. At likeness 0 there is one tier: both compete, the believed ones at their calibrated weight.
    The marks (`area`) fence the candidates and nothing else: only places of the marked nodes' grounds are gone to; a way may
    cross others, and a neighbour's mob is counted from a marked place that can shoot it.
    NEVER LEFT: while a mob we have hit lives and a point of our ground can still shoot it - one to walk to: not where we stand
    with no shot on offer, nor a place that just gave none - only our ground's places are candidates (`stay`).
    With nothing to go for, off the marks or on a rope: the nearest place of the area (tier "back").
    GIVEN UP: a place whose way was given up (`give_up`) is no candidate for `where_barren_s`, whatever the cause.
THE GROUND JUST LEFT (config `where_just_left`; the style's `where.left`: `rounds`, `habit_s`): a mob seen only on a floor we have just come from - shot empty, or
    left with mobs on it, thrown off too: any ground stood on counts - would hide every place out of view, and send us straight back to it. So the
    list is OPENED - (a) and (b) in one, a seen place by its seen mobs, any other by its belief, with the same V and habit - when all of these hold: we are on no rope;
    every place (a) names lies on a ground that is not ours and that we stood on less than `rounds` respawn rounds ago; none of the mobs it is named for was ever hit
    by us. In an opened list, and nowhere else, a place on such a ground - seen or believed - weighs `habit_s` seconds of travel more (it is negative). On a rope no list
    is opened.
    THE GROUND WE STOOD ON LAST is ours until we have stood on another: in the air it is not just left. (As we land the tracker still tells the next floor down as the
    floor under us; thrown off, we have left it once we stand elsewhere.)
    STAYING: on the marks, the place chosen out of an opened list for what is believed there is weighed against staying, as one of (b) is (STAYING); one with a mob in view is gone to.
    ON THE WAY: the grounds that counted as just left when a place was chosen out of an opened list for what is BELIEVED there go on counting so until we stand on its
    ground, another place is chosen - a leap's too - or its way is given up (`held`), on its rope too: else the mob behind us would turn us round the moment the rounds are over.
    THE PLACE KEPT for a mob the picture has lost is no exception: its ground is judged by where we have stood SINCE, not when it was chosen. Thrown off a ground with our
    goal on it, the mob remembered there opens the list as one in view would - else a mob would bind us more once it is out of sight -; the margin still speaks for the goal.
THE VALUE: Gain = the EXP of the mobs counted (the registry's, replaced by the run's own EXP steps); Time = the way's seconds
    to the nearest point that shoots one (a believed place: its middle) + the hands' delay + the clearing (each mob's casts x the
    cycle); V = Gain - price x Time, price = min(rho, the largest Gain / Time among them): the best place is worth 0 and every
    other less (while rho is under that rate - a slow stretch - a little more; a shot on offer beats going whatever these say:
    Combat asks only when there is none).
THE HABIT, in seconds of travel: log habit = -(the way's seconds) + seen x [a live mob in view there] + number x log2(how
    many) + onward x [it lies on the side we last moved to, cast to cast] + fresh x [we cast from it within `fresh_s`] - the
    player's choice among the floors, fitted (style.py). A believed number under 1 pulls down as one over 1 pulls up.
THE CHOICE: the highest u = V / tau + L x kappa x log habit; the places within a drawn margin of it (seconds, at what a second
    of travel weighs in u) are drawn among evenly, and the place chosen is KEPT until another beats it by that margin at a
    later decision - and with it the point of it that is walked to. Not a draw in proportion to exp(u): a fitted choice's spread is what the fit does not know. L = 0: no margin.
A LEAP OFF A ROPE (`leap_for`; mover.py, HOW THE LONGEST WAIT ENDS): what a floor under us is worth against the place we climb to, both by THE VALUE above. Below: the best
    place of the ground a leap lands on from which live mobs IN VIEW can be shot - never a believed one -; its Time = the leap, the walk on, the hands, the clearing and the
    way back up to where we hang. Above: the place's own Gain and Time, and one touch at the player's price of a touch (seconds).
STAYING (`linger`): worth the EXP of the births believed on the place we stand on within its length (one round). In roam any
    place believed to hold something is gone to before it; on the marks it is weighed against going like any place.
`rows` = the last choice's candidates, best first, for the log; `terms` = c, r, the clock, the goal. With the rule of the ground just left: `terms`' "opened" = None, or
what opened the last choice's list ("seen on": the grounds the seen mobs are shot from, "left": all that counted as just left); each row of an opened list has its own tier
and "left", the term's seconds; and a line says so whenever an opened list changes the place we go to (not when it keeps it, nor when we stay).
"""
import math
from collections import deque
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from ...nav.body import motion_of
from .model import Model
from .mover import TOL, Ways
from .places import Places

HOP_GRID = 4.0                  # px: a jump's landing is worked out this finely, once
ROWS = 8                        # candidates in the log
LOOKS_S = 0.09                  # what is in the picture is read again this often: the waits on it are half a second and more
FACTS_S = 0.5                   # ... and the registry's walk, climb and jump
THROW_PX = 30.0                 # a mob's half body and a little: nearer than the punch zone + this no way ends
AS_GOOD_PX = 5.0                # px: how finely the walk on from a point is tried
NEWBORN_S = 1.5                 # a birth is told this long after its first sighting at most (the fade-in, 0.82 s, and the
                                # tracker's word): the points free BEFORE a round are counted without its own mobs
INF = float("inf")


class Counted(NamedTuple):
    """A mob Combat counts: its index in the Situation, the casts it needs after our stars in flight, have we hit it."""
    i: int
    casts: int
    hit: bool


@dataclass
class Pick:
    """The place to go to."""
    place: int
    node: int
    x: float
    tier: str                       # seen / believed / back; idle: a change of platform with nothing to go for (`change`)
    own: bool                       # on the ground we stand on
    secs: float
    gain: float
    V: float
    name: str = ""
    clear: float = 0.0              # the clearing's seconds
    upto: float | None = None       # from the point on toward the mob nearest it, as far as every place has the shot too (None: only the point)


class Clock:
    """The map's respawn rounds as this run sees them (the module's text)."""

    def __init__(self, round_s: float):
        self.round_s, self.last, self.due = round_s, None, INF
        self.n = self.deaths = 0
        self.guess = False              # the last round is one foretold, no birth of it seen yet

    def _round(self, t: float) -> None:
        self.n, self.last, self.due, self.deaths = self.n + 1, t, t + self.round_s, 0

    def birth(self, t: float) -> bool:
        """-> whether it is a new round's first."""
        if self.last is None or t - self.last > self.round_s / 2:
            self._round(t)
            self.guess = False
            return True
        if self.guess:                      # the round foretold: anchored where it came
            self.last, self.due, self.guess = t, t + self.round_s, False
        return False

    def death(self, t: float) -> None:
        if self.last is None:
            self.last, self.due = t, t + self.round_s
        self.deaths += 1
        if t > self.due and self.deaths == 1:
            self.due = t + 0.5              # it waited: 0-1 s after this death

    def tick(self, t: float) -> bool:
        """-> whether a round came."""
        if self.deaths and t >= self.due:
            self._round(self.due)
            self.guess = True
            return True
        return False

    def waiting(self, t: float) -> bool:
        return not self.deaths and t >= self.due

    def by(self, t: float) -> int:
        """The rounds counted by the moment t."""
        return self.n + (1 if self.deaths and t >= self.due else 0)


class Mob:
    """A live mob's last sighting."""
    __slots__ = ("kind", "x", "y", "node", "t", "place", "fly", "t0")

    def __init__(self, kind, fly, t):
        self.kind, self.fly, self.t0 = kind, fly, t     # t0: first seen


class Where:
    def __init__(self, style, cfg, hz, registry, graph, area=None, likeness: float = 1.0):
        self.style, self.st, self.cfg, self.hz, self.registry = style, style.where, cfg.utility, hz, registry
        self.L = likeness
        self.P = Places(graph, self.cfg)
        self.P.cut(float(registry["us.throw_px"]))
        self.ways = Ways(self.P, motion_of(registry), cfg)              # the links of the map for our facts, their seconds
        self.model = Model(self.ways.map, registry, self.cfg.body_acts)         # our body beside the tracker (the brain runs it)
        self.home_grounds = None if not area else {self.P.ground_of(n) for n in area} - {None}
        self.just_left = self.st.get("left") if self.cfg.where_just_left else None      # (the rule's two numbers; None: there is no such rule)
        self.stood: dict = {}               # ground -> when we last stood on it
        self.last_on = None                 # the ground we stood on last
        self.struck: set = set()            # the mobs we have hit, while they are remembered
        self.held = frozenset()             # the grounds that counted as just left when the goal was chosen for what is believed there
        self.opened = None                  # what opened the last choice's list, for the log
        g = graph
        self.sp_kind, self.sp_x = np.asarray(g.spawn_kind, np.int64), np.asarray(g.spawn_x, float)
        self.sp_y = np.asarray(g.spawn_y, float)
        self.sp_fly = np.array([self.flies(int(k)) for k in self.sp_kind], bool)
        self.known: dict = {}
        self.dying: dict = {}               # id -> (when, its kind) seen dying: each death counted once
        self.clock = Clock(self.cfg.respawn_s)
        self.rounds: deque = deque(maxlen=self.cfg.where_rounds)        # [births seen, free points in view] of each round
        self.births = self.deaths = self.unpaid = 0
        self.exp: dict = {}                 # kind -> the EXP steps one of it paid in this run, the last ones
        self.found, self.expected, self.ce_t = 2.0, 2.0, None           # c's two sums (2 mobs of 2: 1 at the start)
        self.arrivals: deque = deque(maxlen=999)                        # (when, the place, expected, found)
        self.goal = None                    # the place chosen last ...
        self.goal_for: set = set()          # ... and the mobs it was chosen for
        self.goal_x = None                  # ... and its point gone to
        self._leap_ids = frozenset()        # the mobs of `leap_for`'s last answer
        self.margin_s = self.margin_u = 0.0
        self.stay = False
        self.rows: list = []
        self.lines: list = []
        self.dir, self.cast_x = 0, None     # the side we last moved to, cast to cast
        self.barren: dict = {}              # (mob id, place) -> when we stood there and had no shot at it
        self.gave_up: dict = {}             # place -> when the way to it was given up
        self.t = self.t0 = None
        self.view_t = self.facts_t = -INF
        self.mark_birth = None
        self.dry_said = False
        self._new_places()

    def _new_places(self) -> None:
        n = len(self.P)
        self._hops = (None, {})                     # (the links they were flown with, {(floor, x, side): it lands on the marks})
        self.home_places = np.ones(n, bool) if self.home_grounds is None else np.isin(self.P.ground, list(self.home_grounds))
        self.home_points = self.home_places[self.P.point_place]
        self.away = np.ones(n, bool)
        self.out_n = np.full(n, -self.cfg.where_unseen_rounds, np.int64)        # the clock's count when last in view
        self.any_t, self.full_t = np.full(n, -INF), np.full(n, np.nan)
        self.looked = np.full(n, -INF)      # each place's last look: in the picture, `where_look_s` long
        self.before = np.full(n, np.nan)    # what was expected when a place away came into the picture again
        self.cast_t = np.full(n, -INF)
        self.fly_sum, self.fly_n = np.zeros(n), np.zeros(n)
        self.share = np.zeros(n)
        self.goal, self.goal_for, self.barren, self.gave_up, self.held = None, set(), {}, {}, frozenset()
        for m in self.known.values():
            m.place = None if m.fly else self.P.at(m.node, m.x)
        P = self.P                          # one index a point order for the places' minima
        self._order = np.argsort(P.point_place, kind="stable")
        self._starts = np.searchsorted(P.point_place[self._order], np.arange(n))

    # ---- facts --------------------------------------------------------------------------------------------------------
    def flies(self, kind: int) -> bool:
        return bool(self.registry.get(f"mob.{kind}.fly"))

    def pays(self, kind: int) -> float:
        v = self.exp.get(kind)
        return float(self.registry.get(f"mob.{kind}.exp") or 0.0) if v is None else float(np.median(v))

    def home(self, node) -> bool:
        """Is this node on the marked grounds (no marks: every floor is)."""
        k = self.P.ground_of(node)
        return k is not None and (self.home_grounds is None or k in self.home_grounds)

    def way_home(self, s) -> float:
        """Off the marks: the seconds of the shortest way to a marked place from the floor under us (none known: 0)."""
        if self.home_grounds is None or s.x is None or s.floor is None:
            return 0.0
        pts = self.ways.secs(int(s.floor), float(s.x), self.model.lag)[self.home_points]
        least = float(pts.min()) if len(pts) else INF
        return least if least < INF else 0.0

    def hop_leaves(self, node, x: float, side: int) -> bool:
        """On the marks: would a jump from x of this floor - a hop to `side`, 0: straight up - come down on a floor that is not
        marked? Judged from `hop_off_s` of walk before x to as much past it: where the jump key really finds us."""
        if self.home_grounds is None or not self.home(node):
            return False
        ways, net = self.ways, self.ways.net
        if self._hops[0] is not net:                      # (new links: another jump)
            self._hops = (net, {})
        f, out = ways.map.floors[int(node)], self._hops[1]
        off = self.cfg.hop_off_s * net.motion.walk
        for d in (-off, 0.0, off):
            key = (int(node), round((x + d) / HOP_GRID), side)
            on = out.get(key)
            if on is None:
                to = ways.lands(int(node), min(max(key[1] * HOP_GRID, f.left), f.right), side)
                on = out[key] = to is None or self.home(to)
            if not on:
                return True
        return False

    # ---- the memory ---------------------------------------------------------------------------------------------------
    def observe(self, s) -> None:
        """One tick: what the picture shows goes into the memory."""
        c, P, t = self.cfg, self.P, s.t
        if s.f.reach and s.f.reach != P.reach:
            P.cut(s.f.reach)
            self.ways.recut()
            self._new_places()
        if self.t0 is None:
            self.t0 = self.mark_birth = t
        self.t = t
        if t - self.facts_t >= FACTS_S:
            self.facts_t = t
            self.ways.follow(motion_of(self.registry))
        if s.seen and s.place == "stand":
            k = P.ground_of(s.floor)
            if k is not None:
                self.stood[k], self.last_on = t, k
                if self.goal is not None and int(P.ground[self.goal]) == k:     # there: what held the list open is over
                    self.held = frozenset()
        rect = s.view
        looks = rect is not None and t - self.view_t >= LOOKS_S
        if looks:
            self.view_t = t
            self.share = P.view(*rect)
            come = (self.share > 0) & self.away & np.isnan(self.before)
            if come.any():                  # it comes into the picture: what was expected there, before anything is seen
                self.before[come] = self.raw(t)[0][come]
        for i, mid in enumerate(s.mob_id.tolist()):
            if not s.mob_live[i]:
                if mid not in self.dying:
                    self.dying[mid] = (t, int(s.mob_kind[i]))
                    self.known.pop(mid, None)
                    self.deaths += 1
                    self.clock.death(t)
                continue
            if s.mob_seen[i]:
                m = self.known.get(mid)
                if m is None:
                    kind = int(s.mob_kind[i])
                    m = self.known[mid] = Mob(kind, self.flies(kind), t)
                m.x, m.y, m.node, m.t = float(s.mob_x[i]), float(s.mob_y[i]), int(s.mob_node[i]), t
                m.place = None if m.fly else P.at(m.node, m.x)
        if len(self.dying) > 256:
            self.dying = {k: v for k, v in self.dying.items() if t - v[0] < 60.0}
        for e in s.events:
            ev = e.get("ev")
            if ev == "mob_new" and e.get("how") == "faded in":
                self._birth(t, e, rect)
            elif ev == "mob_died" and e.get("credit") == "theirs":
                self.unpaid += 1
            elif ev == "exp" and e.get("d", 0) > 0 and len(e.get("of") or ()) == 1:
                it = self.dying.get(e["of"][0])
                if it is not None:
                    self.exp.setdefault(it[1], deque(maxlen=9)).append(float(e["d"]))
        if self.clock.tick(t):
            self._round(t, rect)
        if s.casts and s.x is not None:
            k = P.at(s.floor, s.x)
            if k is not None:
                self.cast_t[k] = t
            if self.cast_x is not None and s.x != self.cast_x:
                self.dir = 1 if s.x > self.cast_x else -1
            self.cast_x = s.x
        if looks:
            stood = P.at(s.floor, s.x) if s.x is not None and s.place != "rope" else None
            self._view(t, stood)
        self._dry(t)

    def _birth(self, t, e, rect) -> None:
        self.births += 1
        if self.clock.birth(t):
            self._round(t, rect)
        if self.rounds:
            self.rounds[-1][0] += 1
        m = self.known.get(e.get("id"))
        if m is not None and self.home_grounds is not None and (m.fly or self.home(m.node)):
            self.mark_birth, self.dry_said = t, False

    def _round(self, t, rect) -> None:
        inside = self.P.seen_points(self.sp_x, self.sp_y, *rect) if rect is not None else np.zeros(len(self.sp_x), bool)
        self.rounds.append([0, int((self.free(t, t - NEWBORN_S) & inside).sum())])

    def _view(self, t, stood=None) -> None:
        """Which places go out of view and which come back (the module's text)."""
        c, share = self.cfg, self.share
        some, full = share > 0, share >= c.where_back_share
        if stood is not None:
            some[stood] = full[stood] = True
        self.any_t[some] = t
        self.full_t = np.where(full, np.where(np.isnan(self.full_t), t, self.full_t), np.nan)
        self.looked[t - self.full_t >= c.where_look_s] = t
        for k in np.flatnonzero(self.away & (t - self.full_t >= c.where_look_s)).tolist():
            self._arrive(t, k)
        gone = ~self.away & (t - self.any_t > c.where_gone_s)
        self.before[self.away & (t - self.any_t > c.where_gone_s)] = np.nan
        if gone.any():
            self.away[gone], self.out_n[gone] = True, self.clock.n
        for mid, m in list(self.known.items()):         # its place in the picture without it: it is not there any more
            if t - m.t < c.where_look_s:
                continue
            if m.fly:
                gone_now = t - m.t > c.where_gone_s
            elif m.place is None:
                gone_now = True
            elif t - m.t <= c.where_walk_s:
                gone_now = t - self.full_t[m.place] >= c.where_look_s
            else:                                       # anywhere on its ground: each place of it looked at since
                gone_now = (self.looked[list(self.P.of_ground(int(self.P.ground[m.place])))] >= m.t + c.where_look_s).all()
                gone_now = gone_now or c.where_forget_old and t - m.t > c.where_rounds * c.respawn_s
            if gone_now:
                del self.known[mid]

    def _arrive(self, t, k) -> None:
        here = [m for m in self.known.values() if t - m.t <= self.cfg.where_look_s]
        found = sum(1 for m in here if m.place == k)
        e = self.before[k]
        if e == e and self.out_n[k] >= 0:           # (a place never seen before says nothing of the rounds)
            d = 1.0 if self.ce_t is None else math.exp(-(t - self.ce_t) / self.cfg.where_memory_s)
            self.found, self.expected, self.ce_t = self.found * d + found, self.expected * d + float(e), t
            self.arrivals.append((round(t, 2), self.P.name(k), round(float(e), 3), found))
        if self.sp_fly.any():
            fly = [m for m in here if m.fly]
            self.fly_sum[k] += 0 if not fly else self._can(fly)[k].sum()
            self.fly_n[k] += 1
        self.away[k], self.before[k] = False, np.nan

    def _can(self, mobs) -> np.ndarray:
        """(places, mobs) bool: from which places each of these known mobs can be shot."""
        b = np.array([self.registry.get(f"mob.{m.kind}.body_box") or (0, 0, 0, 0) for m in mobs], float)
        pts = self.P.shots(self.f, np.array([m.x for m in mobs]), np.array([m.y for m in mobs]), b[:, :3])
        return self._any(pts)

    @property
    def f(self):
        from .situation import OurFacts
        return OurFacts.of(self.registry)

    def _any(self, pts) -> np.ndarray:
        """A row a point -> a row a place: does any of its points."""
        return np.logical_or.reduceat(pts[self._order], self._starts, axis=0)

    def _least(self, v) -> np.ndarray:
        """The least of a number a point, for each place."""
        return np.minimum.reduceat(v[self._order], self._starts)

    def _dry(self, t) -> None:
        if self.home_grounds is None or self.dry_said:
            return
        n = self.cfg.where_rounds
        if t - self.mark_birth > n * self.cfg.respawn_s:
            self.dry_said = True
            self.lines.append(f"the marks are dry: no birth seen on them for {t - self.mark_birth:.0f} s ({n} rounds)")

    # ---- the belief ---------------------------------------------------------------------------------------------------
    @property
    def c(self) -> float:
        return min(5.0, self.found / self.expected) if self.expected > 0 else 1.0

    @property
    def r(self) -> float:
        n = self.cfg.where_rate_n
        return (sum(b for b, _ in self.rounds) + n * self.cfg.where_rate) / (sum(f for _, f in self.rounds) + n)

    def left(self, t) -> np.ndarray:
        """The walkers last seen at each place (the module's text)."""
        return sum(self._left(t))

    def _left(self, t) -> tuple:
        """... the ones whose x is still trusted, and the ones somewhere on their ground."""
        out, spread = np.zeros(len(self.P)), np.zeros(len(self.P))
        for m in self.known.values():
            if m.place is None:
                continue
            if t - m.t <= self.cfg.where_walk_s:
                out[m.place] += 1.0
            else:
                ks = [k for k in self.P.of_ground(int(self.P.ground[m.place]))
                      if self.away[k] and self.looked[k] < m.t + self.cfg.where_look_s]
                for k in ks:
                    spread[k] += 1.0 / len(ks)
        return out, spread

    def free(self, t, before: float = INF) -> np.ndarray:
        """Each spawn point: no mob of its own kind known (first seen before `before`) within `block_px` of it."""
        ms = [(m.kind, m.x, m.y) for m in self.known.values() if m.t0 <= before]
        if not ms:
            return np.ones(len(self.sp_x), bool)
        kind, x, y = np.array(ms).T
        px = self.cfg.block_px
        return ~((self.sp_kind[:, None] == kind) & (np.abs(self.sp_x[:, None] - x) <= px)
                 & (np.abs(self.sp_y[:, None] - y) <= px)).any(axis=1)

    def raw(self, t, way=0.0) -> tuple:
        """(the walkers expected at each place out of view, before c; their EXP; their casts' worth of kinds as {kind: a number a
        place}). `way`: the seconds until we are there."""
        P, n = self.P, len(self.P)
        by = self.clock.by(t) if isinstance(way, float) else np.where(
            (self.clock.deaths > 0) & (t + np.where(np.isfinite(way), way, 0.0) >= self.clock.due), self.clock.n + 1, self.clock.n)
        rounds = np.maximum(by - self.out_n, 0)
        sure, spread = self._left(t)
        left = sure + spread
        births = np.zeros(n)
        pay = np.zeros(n)
        ok = self.free(t) & ~self.sp_fly & (P.spawn_place >= 0)
        if ok.any():
            at = P.spawn_place[ok]
            births = np.bincount(at, minlength=n) * self.r * rounds
            exp = np.array([self.pays(int(k)) for k in self.sp_kind[ok]])
            pay = np.bincount(at, exp, n) * self.r * rounds
        gain = pay.copy()
        for m in self.known.values():               # (the kinds of the ones left, by their share)
            if m.place is not None:
                gain[m.place] += self.pays(m.kind)
        count = left + births
        cap = np.maximum(P.spawns.astype(float), sure)
        cut = np.where(count > cap, cap / np.maximum(count, 1e-9), 1.0)
        return count * cut, gain * cut

    def believed(self, t, way=0.0) -> np.ndarray:
        """The mobs believed at each place out of view (0: in view), flyers included."""
        return self._believed(t, way)[0]

    def _believed(self, t, way=0.0) -> tuple:
        n, gain = self.raw(t, way)
        cap = np.maximum(self.P.spawns.astype(float), n)
        n2 = np.minimum(self.c * n, cap)
        gain = gain * np.where(n > 0, n2 / np.maximum(n, 1e-9), 0.0)
        if self.sp_fly.any():
            at = self.P.spawn_place[self.sp_fly & (self.P.spawn_place >= 0)]
            start = np.bincount(at, minlength=len(self.P)) * self.cfg.where_rate * self.cfg.where_unseen_rounds
            mean = (self.fly_sum + start) / (self.fly_n + 1)
            kinds = self.sp_kind[self.sp_fly]
            n2 = n2 + mean
            gain = gain + mean * float(np.mean([self.pays(int(k)) for k in kinds]))
        return np.where(self.away, n2, 0.0), np.where(self.away, gain, 0.0)

    # ---- the choice ---------------------------------------------------------------------------------------------------
    def in_view(self, s) -> np.ndarray:
        """The live mobs in view now (indices): seen, or missed for a frame or two (`where_seen_s`)."""
        lo = s.t - self.cfg.where_seen_s
        return np.array([i for i in np.flatnonzero(s.mob_live).tolist()
                         if s.mob_seen[i] or getattr(self.known.get(int(s.mob_id[i])), "t", -INF) >= lo], np.int64)

    def no_shot(self, s) -> None:
        """We stand where a mob can be shot from by the band alone, and no shot is on offer (the lip, the punch zone, the turn
        mark): it is not counted from this place for a while."""
        P, k = self.P, self.P.at(s.floor, s.x)
        near = (P.point_node == s.floor) & (np.abs(P.px - s.x) <= P.reach / 12)
        i = self.in_view(s)
        if k is not None and k == self.goal:    # the ones it was chosen for, seen still or lost: we are there, and the place holds us for them no longer
            self.barren.update({(m, k): s.t for m in self.goal_for})
        if k is None or not near.any() or not len(i):
            return
        can = P.shots(s.f, s.mob_x[i], s.mob_y[i], s.mob_body[i])[near].any(axis=0)
        for j in i[can].tolist():
            self.barren[(int(s.mob_id[j]), k)] = s.t

    def give_up(self, place: int, t: float) -> None:
        """The way to this place was given up, whatever the cause: it is no candidate for a while. (Asked for again at once it would be chosen again, and given
        up again, on every look.) No link is left out: the next way to it may take the same one."""
        self.gave_up[place] = t
        if place == self.goal:
            self.held = frozenset()

    def _just_left(self, t, here, seen, struck: bool) -> frozenset:
        """THE GROUND JUST LEFT (the module's text): the grounds that count so, when the seen places (`seen`: the mobs of each) open the list; else none."""
        if self.just_left is None or struck or self.L <= 0.0 or not seen.any():
            return frozenset()
        held = self.held if self.goal is not None else frozenset()
        left = held if here is None else held | {g for g, at in self.stood.items() if t - at < self.just_left["rounds"] * self.cfg.respawn_s}
        left -= {here, self.last_on}            # (here None: a rope, it opens nothing)
        return left if set(self.P.ground[seen > 0].tolist()) <= left else frozenset()

    def choose(self, s, mobs, cycle: float, delay: float, casts_of=None) -> Pick | None:
        """`mobs`: [Counted] the live mobs of the picture that will outlive our stars; `cycle`: s from one cast to the next;
        `delay`: the hands' after the body is free; `casts_of(kind)`: a kind's casts a kill (None: 2). None: nothing to go
        for - stay."""
        P, st, t = self.P, self.st, s.t
        self.rows, self.stay, self.opened = [], False, None
        if s.view is None or s.x is None:
            return None
        rope = s.place == "rope"
        node, pos = (s.node, s.y) if rope else (s.floor, s.x if s.x_cast is None else s.x_cast)
        here = None if rope else P.ground_of(node)
        if not rope and here is None:
            return None
        secs = self.ways.secs(int(node), float(pos), self.model.lag)
        allowed = self.home_places[P.point_place] & np.isfinite(secs)
        self.gave_up = {k: v for k, v in self.gave_up.items() if t - v < self.cfg.where_barren_s}
        if self.gave_up:
            allowed &= ~np.isin(P.point_place, list(self.gave_up))
        n = len(P)
        seen, gain, clear = np.zeros(n), np.zeros(n), np.zeros(n)
        way, pts, can, was = np.full(n, INF), None, None, self.goal
        far_off = np.ones(len(P.px), bool)      # no shot from where we stand, nor from as near as the mover may leave us
        if here is not None:
            far_off = (P.point_node != node) | (np.minimum(np.abs(P.px - pos), np.abs(P.px - s.x)) > TOL + 2.0)
        if mobs:
            i = np.array([m.i for m in mobs])
            can = P.shots(s.f, s.mob_x[i], s.mob_y[i], s.mob_body[i])
            can &= (far_off & np.isfinite(secs))[:, None]
            self.barren = {k: v for k, v in self.barren.items() if t - v < self.cfg.where_barren_s}
            for j, m in enumerate(mobs):
                for (mid, k) in self.barren:
                    if mid == int(s.mob_id[m.i]):
                        can[P.point_place == k, j] = False
            if here is not None:                    # NEVER LEFT: before the fence, a mob hit is ours wherever we stand
                mine = P.ground[P.point_place] == here
                if any(m.hit and can[mine, j].any() for j, m in enumerate(mobs)) and (self.home_grounds is None or self.home(node)):
                    self.stay = True
                    allowed = allowed & mine
            can &= allowed[:, None]
            self.struck = {k for k in self.struck if k in self.known} | {int(s.mob_id[m.i]) for m in mobs if m.hit}
            if can.any():
                at = self._any(can)
                exp = np.array([self.pays(int(s.mob_kind[m.i])) for m in mobs])
                seen, gain = at.sum(axis=1).astype(float), at @ exp
                clear = at @ (np.array([m.casts for m in mobs], float) * cycle)
                pts = np.where(can.any(axis=1), secs, INF)
        lost = self._kept_for(s, allowed & far_off)           # the place we are going to: the mobs it was chosen for, out of the picture
        if lost is not None:
            at_goal, ids, more = lost
            pts = np.where(at_goal, secs, INF if pts is None else pts)
            seen[self.goal] += len(ids)
            gain[self.goal] += sum(self.pays(self.known[m].kind) for m in ids)
            clear[self.goal] += more * cycle
        if pts is not None:
            way = self._least(pts)
        tier = "seen"
        believed = np.zeros(n)
        left = self._just_left(t, here, seen, any(m.hit and can[:, j].any() for j, m in enumerate(mobs))
                               or lost is not None and not self.struck.isdisjoint(lost[1]))
        one = self.L <= 0.0 or bool(left)           # the dial's other end, or a list opened by the ground just left: one tier
        if not seen.any():
            self.goal_for = set()
        if not seen.any() or one:
            mid = np.abs(P.px - (P.lo + P.hi)[P.point_place] / 2) + np.where(allowed, 0.0, INF)
            to = self._middle(mid)                  # a believed place: its middle point
            far = np.where(to >= 0, secs[to], INF)
            b, bg = self._believed(t, far)
            b = np.where(np.isfinite(far) & self.home_places, b, 0.0)
            if self.stay:
                b[:] = 0.0
            believed, bg = b, np.where(b > 0, bg, 0.0)
            per = 2.0 if casts_of is None else 0.0
            if casts_of is not None:
                kinds = self.sp_kind.tolist() or [m.kind for m in self.known.values()]
                per = float(np.mean([casts_of(int(k)) or 2.0 for k in kinds])) if kinds else 2.0
            if left:                                # (a seen place by its seen mobs alone)
                believed, bg = np.where(seen > 0, 0.0, believed), np.where(seen > 0, 0.0, bg)
            only = believed > 0 if not one else (believed > 0) & (seen == 0)
            way = np.where(only, far, way)
            gain, clear = gain + bg, clear + believed * per * cycle
            if not seen.any():
                tier = "believed"
        else:
            to = None
        cand = np.flatnonzero(((seen > 0) | (believed > 0)) & np.isfinite(way))
        away_from_home = self.home_grounds is not None and not rope and not self.home(node)
        if not len(cand):
            if self.stay or not (rope or away_from_home):
                self.goal = None
                return None
            tier, cand = "back", np.flatnonzero(np.isfinite(self._least(np.where(allowed, secs, INF))))
            if not len(cand):
                return None
            way = self._least(np.where(allowed, secs, INF))
            pts = np.where(allowed, secs, INF)
        secs_c = way[cand] + delay + clear[cand]
        rate = float((gain[cand] / secs_c).max())
        price = min(s.rho, rate) if rate > 0 else s.rho
        V = gain[cand] - price * secs_c
        h = st["habit_s"]
        count = np.where(seen[cand] > 0, seen[cand], np.maximum(believed[cand], 2.0 ** -4)) if tier != "back" else np.ones(len(cand))
        x0 = s.x
        side = np.sign((P.lo[cand] + P.hi[cand]) / 2 - x0)
        habit = (-way[cand] + h["seen"] * (seen[cand] > 0) + h["number"] * np.log2(np.maximum(count, 1e-9))
                 + h["onward"] * (side * self.dir > 0) + h["fresh"] * (t - self.cast_t[cand] < st["fresh_s"]))
        less = None
        if left:
            less = self.just_left["habit_s"] * np.isin(P.ground[cand], list(left))
            habit = habit + less
        by = "where" if "where" in self.style.choice else "combat"          # (its own weights: a refit of the shots' does not move it)
        tau, kappa = self.style.tau(by, s.rho), self.L * self.style.kappa(by)
        u = V / tau + kappa * habit
        # ---- staying, on the marks: weighed like a place (in roam any believed place is gone to)
        if tier == "believed" and self.home_grounds is not None and not rope and not away_from_home:
            g, length = self.linger(s)
            if g - price * length > V.max():
                self._log(cand, tier, seen, believed, gain, way, clear, V, habit, u)
                self.goal = None
                return None
        # ---- the margin: the place chosen is kept, else one of the best is drawn
        self.margin_u = self.margin_s * (price / tau + kappa) if self.L > 0 else 0.0
        top = float(u.max())
        k = int(np.argmax(u))
        kept = np.flatnonzero(cand == self.goal) if self.goal is not None else ()
        if len(kept) and u[kept[0]] >= top - self.margin_u:
            k = int(kept[0])
        else:
            self.margin_s = self.hz.between(*st["margin_s"]) if self.L > 0 else 0.0
            self.margin_u = self.margin_s * (price / tau + kappa)
            near = np.flatnonzero(u >= top - self.margin_u)
            if self.hz.jitter > 0 and len(near) > 1:
                k = int(near[self.hz.rng.randrange(len(near))])
        if left:
            name = lambda gs: [P.name(int(np.argmax(P.ground == g))).split(".")[0] for g in sorted(gs)]        # noqa: E731
            self.opened = {"seen on": name(set(P.ground[seen > 0].tolist())), "left": name(left)}
            if seen[cand[k]] == 0 and self.home_grounds is not None and not rope and not away_from_home:    # (staying, as above)
                g, length = self.linger(s)
                if g - price * length > V.max():
                    self._log(cand, tier, seen, believed, gain, way, clear, V, habit, u, less)
                    self.goal = None
                    return None
        place = self.goal = int(cand[k])
        if left:
            if place != was:
                self.lines.append(f"where: mobs only on the ground just left ({', '.join(self.opened['seen on'])}): the places out of view count too -> "
                                  f"{P.name(place)}, {'seen' if seen[place] > 0 else 'believed'}")
        if left and seen[place] == 0:
            self.held = left
        elif place != was:
            self.held = frozenset()
        here_now = {int(s.mob_id[m.i]) for j, m in enumerate(mobs) if can is not None and can[P.point_place == place, j].any()}
        self.goal_for = here_now | (set() if lost is None or place != was else set(lost[1]))
        upto = None
        if seen[place] > 0 or tier == "back":
            q = np.flatnonzero((P.point_place == place) & np.isfinite(pts))
            p = int(q[np.argmin(pts[q])])
            if place == was and self.goal_x is not None:        # THE POINT IS KEPT as the place is: the one nearest the last, unless another is
                old = int(q[np.argmin(np.abs(P.px[q] - self.goal_x))])                  # nearer by the margin - no turning round on a hair
                p = old if pts[old] <= pts[p] + self.margin_s else p
            if can is not None and can[p].any():
                i = np.array([mobs[j].i for j in np.flatnonzero(can[p])])
                upto = self._as_good(s, p, int(i[np.argmin(np.abs(s.mob_x[i] - P.px[p]))]))
        else:
            p = int(to[place])
        self.goal_x = float(P.px[p])
        self._log(cand, tier, seen, believed, gain, way, clear, V, habit, u, less)
        if left and seen[place] == 0:
            tier = "believed"
        return Pick(place, int(P.point_node[p]), float(P.px[p]), tier, here is not None and int(P.ground[place]) == here,
                    float(way[place]), float(gain[place]), float(V[k]), P.name(place), float(clear[place]), upto)

    def leap_for(self, s, mobs, cycle: float, delay: float, leaps, rope: int, y: float, above: Pick, touch_s: float) -> tuple | None:
        """The module's text, A LEAP OFF A ROPE. `leaps`: [(the floor, x where it lands, its seconds)]; `rope`, `y`: where we hang; `above`: the place we climb to.
        -> (which leap, the Pick it goes for); None: what is above outweighs them."""
        P, got = self.P, []
        if mobs:
            i = np.array([m.i for m in mobs])
            can = P.shots(s.f, s.mob_x[i], s.mob_y[i], s.mob_body[i]) & self.home_points[:, None]
            for (mid, k), t in self.barren.items():
                if s.t - t < self.cfg.where_barren_s:
                    can[np.ix_(P.point_place == k, s.mob_id[i] == mid)] = False
            exp, casts = np.array([self.pays(int(s.mob_kind[j])) for j in i]), np.array([m.casts for m in mobs], float)
            for n, (node, x, secs) in enumerate(leaps):
                on = can & (P.ground[P.point_place] == P.ground_of(node))[:, None]
                if not on.any():
                    continue
                go = np.where(on.any(axis=1), self.ways.secs(int(node), float(x), self.model.lag), INF)
                at, way = self._any(on), self._least(go)
                for k in np.flatnonzero(np.isfinite(way)).tolist():
                    p = int(np.argmin(np.where(P.point_place == k, go, INF)))
                    clear = float(at[k] @ casts) * cycle
                    time = secs + float(way[k]) + delay + clear + self.ways.rest(int(P.point_node[p]), float(P.px[p]), rope, y)
                    if math.isfinite(time):
                        got.append((float(at[k] @ exp), time, n, k, p, secs + float(way[k]), clear, frozenset(s.mob_id[i][at[k]].tolist())))
        if not got:
            return None
        time = above.secs + delay + above.clear
        price = min(s.rho, max(g / max(t, 1e-6) for g, t in [(above.gain, time), *(q[:2] for q in got)]))
        gain, t, n, k, p, secs, clear, ids = max(got, key=lambda q: q[0] - price * q[1])
        if gain - price * t <= above.gain - price * (time + touch_s):
            return None
        self._leap_ids = ids
        return n, Pick(k, int(P.point_node[p]), float(P.px[p]), "seen", False, secs, gain, gain - price * t, P.name(k), clear)

    def turned(self, p: Pick) -> None:
        """The leap for it is made: it is the place chosen."""
        self.goal, self.goal_for, self.goal_x, self.held = p.place, set(self._leap_ids), p.x, frozenset()

    def _as_good(self, s, p: int, i: int) -> float | None:
        """How far from the point p toward mob i a way may end as well: the shot by the band at every step of it (it reaches less far down and up the nearer
        we are: not simply all the way), on its floor, and no nearer than the punch zone."""
        P, f, x0, mx = self.P, s.f, float(self.P.px[p]), float(s.mob_x[i])
        side = 1 if mx > x0 else -1
        n = int((abs(mx - x0) - max(f.band[0], f.punch_px or 0.0) - THROW_PX) / AS_GOOD_PX)
        if n < 1:
            return None
        x = x0 + side * AS_GOOD_PX * np.arange(1, n + 1)
        ok = P.shots_from(f, x, P.g.surface_y(np.full(n, P.point_node[p]), x), s.mob_x[i:i + 1], s.mob_y[i:i + 1], s.mob_body[i:i + 1])[:, 0]
        n = n if ok.all() else int(ok.argmin())
        far = -1.0 if n < 1 else abs(float(x[n - 1]) - x0) - TOL        # (the mover may leave us that much further on)
        return None if far <= 0 else x0 + side * far

    def _middle(self, off) -> np.ndarray:
        """The point nearest its place's middle, for each place (-1: none allowed)."""
        v = off[self._order]
        least = np.minimum.reduceat(v, self._starts)
        out = np.full(len(self.P), -1, np.int64)
        hit = np.flatnonzero(np.isfinite(v) & (v <= least[self.P.point_place[self._order]]))
        out[self.P.point_place[self._order[hit]]] = self._order[hit]
        return out

    def _kept_for(self, s, allowed) -> tuple | None:
        """(the points of the place we are going to that shoot them, the mobs it was chosen for that the picture has lost and
        the memory has not, the casts they need)."""
        if self.goal is None or not self.goal_for:
            return None
        shown = {int(s.mob_id[i]) for i in self.in_view(s)}
        ids = [m for m in self.goal_for if m in self.known and m not in shown and s.t - self.barren.get((m, self.goal), -INF) >= self.cfg.where_barren_s]
        if not ids:
            return None
        ms = [self.known[m] for m in ids]
        b = np.array([self.registry.get(f"mob.{m.kind}.body_box") or (0, 0, 0, 0) for m in ms], float)
        P = self.P
        can = P.shots(s.f, np.array([m.x for m in ms]), np.array([m.y for m in ms]), b[:, :3])
        can &= (allowed & (P.point_place == self.goal))[:, None]
        hit = can.any(axis=0)
        ids = [m for m, ok in zip(ids, hit.tolist()) if ok]
        return (can.any(axis=1), ids, 2.0 * len(ids)) if ids else None

    def change(self, s) -> Pick | None:
        """Platform mode with nothing to go for: the nearest point of another marked ground (idle.py). None: there is no other, or we are off the marks."""
        P, here = self.P, self.P.ground_of(s.floor)
        if self.home_grounds is None or here not in self.home_grounds:
            return None
        secs = self.ways.secs(int(s.floor), float(s.x), self.model.lag)
        ok = self.home_places[P.point_place] & (P.ground[P.point_place] != here) & ~np.isin(P.point_place, [k for k, t in self.gave_up.items() if s.t - t < self.cfg.where_barren_s])
        p = int(np.argmin(np.where(ok, secs, INF)))
        if not ok[p] or not np.isfinite(secs[p]):
            return None
        k = int(P.point_place[p])
        return Pick(k, int(P.point_node[p]), float(P.px[p]), "idle", False, float(secs[p]), 0.0, 0.0, P.name(k))

    def linger(self, s) -> tuple:
        """(the EXP of the births believed within its length on the place we stand on, that length, s)."""
        length = self.cfg.round_s
        k = None if s.x is None or s.place == "rope" else self.P.at(s.floor, s.x)
        if k is None:
            return 0.0, length
        ok = self.free(s.t) & (self.P.spawn_place == k)
        return self.r * sum(self.pays(int(x)) for x in self.sp_kind[ok]) * length / self.cfg.respawn_s, length

    # ---- the log ------------------------------------------------------------------------------------------------------
    def _log(self, cand, tier, seen, believed, gain, way, clear, V, habit, u, less=None) -> None:
        q = lambda v: round(float(v), 3)            # noqa: E731
        self.rows = [{"place": self.P.name(int(cand[k])), "tier": tier, "seen": int(seen[cand[k]]), "believed": q(believed[cand[k]]),
                      "gain": q(gain[cand[k]]), "way": q(way[cand[k]]), "clear": q(clear[cand[k]]), "V": q(V[k]),
                      "habit": q(habit[k]), "u": q(u[k])} for k in np.argsort(-u, kind="stable")[:ROWS].tolist()]
        if less is not None:                    # a list the ground just left opened: each place its own tier, and what the term took off
            for row, k in zip(self.rows, np.argsort(-u, kind="stable").tolist()):
                row.update(tier="seen" if seen[cand[k]] > 0 else "believed", left=q(less[k]) or 0.0)

    def terms(self) -> dict:
        c, t = self.clock, self.t or 0.0
        return {"found": round(self.c, 3), "rate": round(self.r, 4),
                "clock": [c.n, None if c.due == INF else round(c.due - t, 2), c.waiting(t)],
                "goal": None if self.goal is None else self.P.name(self.goal), "stay": self.stay, "margin": round(self.margin_s, 3),
                "known": len(self.known), "deaths": self.deaths, "births": self.births, "unpaid": self.unpaid,
                **({} if self.just_left is None else {"opened": self.opened})}
