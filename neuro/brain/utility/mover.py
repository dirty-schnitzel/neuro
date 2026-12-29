"""THE MOVER (PLAN-movement V10, step MV-3): a way to a place made as legs - the walk to a take-off, the link's gesture, a climb, an exit, the walk on -
on the links of nav/links.py, each a gesture of the Motor. For the utility brain; brain v2 and `goto` keep brain/moves.py and brain/travel.py.

    ways = Ways(places, motion, cfg)        the links and seconds of the facts in force (links.Nets: other facts are built beside the tick)
    ways.secs(node, pos, delay)             seconds from there to each of the places' standing points;  ways.to(...): the legs to any place, their seconds
    m = Mover(ways, model, node, pos, hz)   one way: pos = x on a floor, on a rope the height of our feet; it ends there still, no key down
    m.step(s, hands)                        one look (hunt_utility.Hands: the Motor by role) -> "run" / "done" / "failed" (`reason`)
    m.leavable(t, place)  m.stop(hands)     can it be left now;  a gesture that has pressed nothing yet is taken back
    m.first_side(node, x)                   the side its first walk goes, the take-off drawn for it kept: the walk through the last kill begins so
                                            (0: we are there, or no way; config `walk_on_joined` off: 0 too where the way goes on over a seam of our own ground)
    m.news()  m.moves                       the moves that failed or landed elsewhere, by their link;  every move made, with what was foretold

A LOOK. The body model (model.py) gives our body with every key sent and planned; run on to THE FRONT - the moment a key pressed now takes effect -
it is where the mover acts from, so the picture's age and the keys' delay cost nothing. On the ground: the next link, its take-off point, the walk key
toward it - down from the first step through the take-off, no stop is added -, and when the take-off is less than two looks away the gesture.
WHICH LINK. The way names the next ground or rope (links.Table.way); of the links that lead there from our ground the one that costs least from where we
are and as we move: the walk to it, a turn, its price, the way on from its landing. A jump straight up only when no jump to a side leads there.
THE TAKE-OFF IS DRAWN inside the part of the link's window whose end is certain (`sure`), `EDGE_S` of walk off its ends but for a rope, from the user's own (the style file's
`takeoff`): a rope by the seconds of walk before the window's last good point with ITS OWN up key (the two are one instance: PLAN-movement E on K4), every other
kind by its share of the window. Each draw is independent of the ones before. A drop: anywhere on the stretch that costs nothing - from here toward
where the way goes on -, so it is made walking. What a draw leaves behind us is drawn again; with nothing left ahead it goes back once, far enough.
THE FORECAST RUNS ON THE DRAWN INSTANCE BEFORE THE KEY (`_said`: the body model, the very keys that are to be pressed): a miss, another floor or "unsure" is
never played - drawn again. Until the first key is out it is asked again on every look. No miss is played on purpose.
ON A ROPE: up (or down) held and nothing else; out at the top with the next walk key already down; a leap at a height drawn like a take-off on ahead of the climb, the down key let
go before it as the user does. A way that ends on a rope: the climb key comes up so that we hang at the height asked.
UNDER A ROPE'S TOP (MV-4b; `_under_top`, `at_exit`; config `rope_wait_px`): a body over the exit touches us from 42-53 px under it on. So the climb stops, no
key down, at a height drawn from the user's own stops (the style's `exit`: 78 / 91 / 134 px under the top), while a mob we see on the floor there, walked on at
its speed and turned at its floor's ends, will have its body near the rope at some moment between our feet's passing CLEAR_PX under the top and the exit
+ AFTER_S - as we would climb on from where we are. Asked on every look; under GO_PX it goes on whatever comes. Caught higher than that stop we hang where
we are. The waits of one climb add up; THE LONGEST WAIT is drawn from the user's own (times config `rope_cap`). Combat's choice of a place goes on
meanwhile as at any yield point; a way that ENDS on a rope (a rest) never waits here.
HOW THE LONGEST WAIT ENDS, the body still there (MV-4c; `_ended`; config `rope_through`): A LEAP OFF only for EXP that outweighs what is above - Combat is asked
(`off_for`; Where.leap_for has the value) for the floors the links know, allowed (`allowed`: the marks) and with nobody where it lands; the way then goes to the place
it leaped for. ELSE ON UP, THROUGH THE BODY, and the hit is taken: from then on the way cannot be left until we are out. Not while that hit could bring our HP under the
critical line (`may_pass`): then the wait goes on, and both are asked again on every look. NO ROUND TRIPS (`Ways.kept`): after a leap off a rope the seconds waited on it
still count until we cast, so that the next climb there begins no new wait; and one leap for EXP that led to no cast is not followed by a second. `rope_through` off:
whenever there is such a floor a leap off to the one that costs least, then up again; with none it stays.
IN THE AIR nothing is pressed but the gesture's own keys. WHEN THE FRONT HAS LANDED the next walk key goes down (the user's next action comes within 0.05 s);
the next take-off waits until the picture shows where we are.
WHEN IT GOES WRONG - no take-off, a landing on another ground, a flag of the model: the way is asked again from where we are seen. The link stays in use; the
move is kept with its forecast and its track (stop rule M6), and told (`news`).
HUNG JUST UNDER A ROPE'S TOP (MV-4e; `_hung`, `_up_again`): up let go a moment too soon, and our feet stay up to 3 px under the floor; the tracker calls that standing and no walk
key moves us there. Still beside a rope's top, two things tell it: our feet lower than the picture shows them on a floor (`Ways.shown`, read off our own walks: the card shows
them 1 px higher than the screen), or a walk key by which the model has gone on and the picture not. Up is pressed again until we are out, CLIMBS times at most.
    BEFORE A SHOT TAKES THE WAY (config `rope_top_kept`; `out`, asked before the look's choice): a way chosen in the last looks of a climb knows nothing of the up key the one
    before it was to hold past the exit (OUT_S) and may let go too soon; then a shot on offer took the body before the above was asked, and its jump keys did nothing. So hung there
    the way cannot be left, and up comes first. A picture taken after up was let go that still shows our feet under the floor says so (`_let_go`), whatever our speed of the last 0.2 s
    still tells: every rope ends 1-3 px under its floor. An exit that is one is not touched: up held, or our feet on the floor.
REFUSED AGAIN AND AGAIN (config `refused_reseat`; `_again`): a forecast that says no is asked again with another draw, with no end: a model that is wrong and does not know it refuses every
take-off, and we walk to and fro. No move has failed, so nothing else counts it. After so many running, whoever's way they were of and none of them begun, our body is taken from the picture again
(`Model.forget`), and a line says so (`Ways.told`, Combat's to take), once until a take-off is begun.
OFF ITS END AGAIN (config `floor_end_held`; `_ends`): down by the model and not yet by the picture the walk key goes on toward the next take-off, which waits for the picture. Where the floor ends within
`floor_end_s` of walk it carries us off first; that is no move of ours, nothing counts it, and the way back up may be the same rope, for ever. So a ground walked off with a jump still ahead is kept in mind until
we cast (`Ways.fell`), and the next time the other walk key goes down in the flight already, and stays until the picture shows us down; the take-off is made from there.
HIDDEN (our tag not seen): for up to 1 s with no change of HP the model's place is ours; a rope is then jumped at only from the middle of its window. After
that no take-off: the keys stay as they are, or - with none down - it walks on, until we are seen.
With `Model.acts` False nothing of this is acted on: the picture's place, the start delay, no draw thrown away - and everything is logged the same.
"""
import json
import math
from collections import Counter, deque
from types import SimpleNamespace

import numpy as np

from ...motor import gestures as G
from ...nav.body import AIR, ROPE, STAND, Terrain, forecast
from ...nav.links import STYLES, Leg, Nets, hand

TOL = 10.0                      # px: a floor's place is reached within this
NEAR_PX = 6.0                   # ... a height on a rope
HORIZON = 1.7                   # looks: a gesture whose first key is due sooner is handed to the Motor on this one
EDGE_S = 0.03                   # s of walk inside a window's certain part: a frame's walk, the picture's error, the delay's
END_S = 0.06                    # ... and off a floor's open end ahead of a landing: the speed kept and the walk key still down carry us on
OUT_S = 0.1                     # s: up is held this long after we are out at a rope's top by the model: a moment too soon, and we hang on under it
TOP_PX = 4.0                    # px: this near its top, or over it, an exit that changes nothing found us standing there already ...
ASIDE_S = 0.25                  # s: ... and we step aside for this long
HUNG_PX = 0.75                  # px: feet this far under the floor at a rope's top, still, hang (one stood on is read to half a pixel) ...
STUCK_PX = 3.0                  # ... and so does a body this far behind the model's walk
CLEAR_PX = 52.0                 # px under a rope's top: from here on a body over the exit touches us (42-53 px in 25 touches)
GO_PX = 55.0                    # ... and from here on the climb goes on
AFTER_S = 0.3                   # s after the exit in which a body there still touches us
EXIT_PX = 40.0                  # px: a mob's feet this near the height of the top are on the floor we come out on
AGAIN_S = 0.12                  # s: the up key, pressed again after a wait, is down this long at the least
HOLD_S = 0.3                    # s: a rope taken standing is seen as one this long after it at the latest
STEP_S = 1 / 120                # s: how finely the moment of a take-off is looked for
RUN_PX = 5.0                    # a running jump needs this much walk before it (from 0.2 of the walk speed on it flies in full)
DETOUR_S = 1.0                  # ... and off our own ground and back again is a way only when it saves this much, s
END_PX = 20.0                   # turning round this far before a floor's end keeps us on it
TURN_S = 0.25                   # what turning round costs, s
STAND_S = 0.35                  # ... and a stop for a jump straight up
DRAWS = 40
SAME_PX = 5.0                   # px: floors this near each other's height are one landing
DROP_S = 0.5                    # s of walk: a drop is made anywhere this far ahead at the least (the user's: 8 / 54 / 142 px from the last kill, K4)
STOOD_S = 0.42                  # ... and this far, from a stand: the last half second before it then holds no more than a glimpse of standing
LEAD_S = 0.35                   # the longest a leap's side key is down before its jump key
CLIMBS = 3                      # climbs at most to one height: no up and down
SIDE = {-1: "left", 1: "right"}
NAMES = {STAND: "stand", AIR: "air", ROPE: "rope"}
INF = math.inf


def load_takes(name: str = "user") -> dict:
    d = json.loads((STYLES / f"{name}.move.json").read_text(encoding="utf-8"))
    return {**d["takeoff"], "exit": d["exit"]}


def bodies(s, y: float, slow: float) -> list:
    """The living mobs seen now with their feet at the height y: [(x, half its body, its speed (0: it stands), its floor's ends)]."""
    out, xs = [], getattr(s, "mob_x", ())
    g = getattr(s, "ground", None)
    for i in range(len(xs)):
        if not (s.mob_seen[i] and s.mob_live[i]) or abs(float(s.mob_y[i]) - y) >= EXIT_PX:
            continue
        x, v, lo, hi = float(xs[i]), s.speed(i), -INF, INF
        if abs(v) < slow:
            v = 0.0
        else:
            k = None if g is None else g.index.get(int(s.mob_node[i]))
            lo, hi = (float(g.left[k]), float(g.right[k])) if k is not None and k < len(g.left) else (x - 1e6, x + 1e6)
        out.append((x, float(s.mob_half[i]), v, lo, hi))
    return out


def near(mobs, x: float, a: float, b: float, px: float) -> bool:
    """Will one of `mobs` (`bodies`) have its body within `px` of x at some time from a to b s from now?"""
    n = max(1, math.ceil((b - a) / 0.1))
    for mx, half, v, lo, hi in mobs:
        for k in range(n + 1) if v else (0,):
            q = walked(mx, v, lo, hi, a + (b - a) * k / n) if v else mx
            if abs(q - x) - half <= px:
                return True
    return False


def at_exit(mobs, x: float, under: float, climb: float, ahead: float, px: float) -> bool:
    """UNDER A ROPE'S TOP (the module's text): is one there as we come out? Our feet are `under` px under the top `ahead` s from now, climbing on."""
    return near(mobs, x, ahead + max(0.0, under - CLEAR_PX) / climb, ahead + under / climb + AFTER_S, px)


def walked(x: float, v: float, lo: float, hi: float, t: float) -> float:
    """Where a mob walking at v (px/s) from x is t s later, turned at its floor's ends lo, hi."""
    n = hi - lo
    if n < 1.0:
        return x
    p = (min(max(x, lo), hi) - lo + v * t) % (2.0 * n)
    return lo + (p if p <= n else 2.0 * n - p)


class Takes:
    """Draws of the user's take-offs (styles/<name>.move.json `takeoff`; fitted by tools/nav/replay_links.py `takes`): one instance, never the last one again,
    each of its numbers moved a little. Humanizing off: the middle one."""

    def __init__(self, d: dict, hz):
        self.d, self.hz, self._last, self._sd = d, hz, {}, {}

    def _one(self, name: str, v: list):
        if self.hz.jitter <= 0:
            return v[len(v) // 2]
        r = self.hz.rng
        i = r.randrange(len(v))
        if i == self._last.get(name) and len(v) > 1:
            i = (i + 1) % len(v)
        self._last[name] = i
        if name not in self._sd:
            q = np.percentile(np.array(v, float).reshape(len(v), -1), (25, 75), axis=0)
            self._sd[name] = 0.25 * (q[1] - q[0]) / 1.349
        sd = self._sd[name]
        got = v[i]
        return [x + r.gauss(0.0, float(e)) for x, e in zip(got, sd)] if isinstance(got, list) else got + r.gauss(0.0, float(sd[0]))

    def rope(self) -> tuple:
        """(seconds of walk before the window's last good point, the up key s after the jump key)"""
        for _ in range(DRAWS):
            back, up = self._one("grab", self.d["grab"])
            if up >= 0.0:
                break
        return back, max(up, 0.0)

    def share(self, name: str) -> float:
        return self._one(name, self.d[name])

    def drop(self) -> tuple:
        """(the share of the stretch, the down key s from the jump key, how long it is down)"""
        for _ in range(DRAWS):
            u, dn, held = self._one("drop", self.d["drop"])
            if -LEAD_S <= dn <= -0.03:
                break
        dn = min(max(dn, -LEAD_S), -0.03)
        return u, dn, max(held, 0.08 - dn)

    def exit(self) -> tuple:
        """(how far under a rope's top the feet stop, px, the longest wait there, s)"""
        for _ in range(DRAWS):
            under = self._one("under", self.d["exit"]["under"])
            if under > GO_PX + 5.0:
                break
        return max(under, GO_PX + 5.0), max(0.2, self._one("wait", self.d["exit"]["wait"]))

    def leap(self, what: str) -> float:
        return self._one("leap " + what, self.d["leap"][what])


# ---------------------------------------------------------------------------------------------------- the ways of a map
_built: dict = {}                               # (the facts, the map) -> its table: the next hunt on the map begins with it (1-2 s to build)


class Ways:
    def __init__(self, places, motion, cfg):
        """`places`: places.Places, cut; `motion`: body.Motion of the character now; `cfg`: config.Config."""
        self.places, self.hand, self.takes = places, hand(), load_takes()
        self.map, self.cfg = Terrain(places.g, cfg.body), cfg.utility
        self.hang = None                        # the wait under a rope's top (kept here: another place's way goes on with it): `Mover._under_top`
        self.kept: dict = {}                    # a rope -> [the longest wait drawn, the seconds waited] there when a leap off it ended the wait, no cast since
        self.leapt: set = set()                 # the ropes left by a leap for EXP, no cast since
        self.shown: deque = deque(maxlen=9)     # how far under a level floor the picture shows our feet, px, on the last walks
        self.waits: list = []                   # ... the ones that are over, a line each (Combat's to take: `go_on`)
        self._over: dict = {}
        self.refused, self.refused_told = 0, False              # take-offs refused by their forecasts since one was begun, whoever's way it was; has the log been told of it
        self.told: list = []                    # lines for the log (Combat's to take: `go_on`)
        self.fell: set = set()                  # the grounds walked off with the take-off still ahead, no cast since
        self._make(motion)

    def _make(self, motion) -> None:
        P = self.places
        self.n = len(P.px)
        ropes = [(-1 - i, (r.top + r.bottom) / 2) for i, r in enumerate(self.map.ropes) if r.node]
        self._rope = {node: self.n + i for i, (node, _) in enumerate(ropes)}
        self.points = [(int(n), float(x)) for n, x in zip(P.point_node, P.px)] + ropes
        key = (motion, tuple(self.points), tuple((f.id, *f.xs, *f.ys) for f in self.map.floors.values()), tuple(self.map.ropes), repr(self.map.cfg))
        built = _built.get(key)
        if built is not None:
            self.map = built.net.map
        self.nets = Nets(self.map, motion, self.hand, self.points, built)
        _built[key] = self.nets.now
        while len(_built) > 6:
            _built.pop(next(iter(_built)))
        self._of = (None, {})

    def cast(self) -> None:
        """A cast of ours: the leaps before it led to something."""
        self.kept.clear()
        self.leapt.clear()
        self.fell.clear()

    def forget(self) -> None:
        """A pause: a wait under a rope's top is not gone on with."""
        self.hang = None
        self.refused, self.refused_told = 0, False
        self.cast()

    def recut(self) -> None:
        """The places were cut anew (another reach)."""
        self._make(self.net.motion)

    @property
    def table(self):
        return self.nets.now

    @property
    def net(self):
        return self.nets.now.net

    def follow(self, motion) -> None:
        self.nets.follow(motion)

    def nodes(self, ground: int) -> list:
        """The nodes of a ground."""
        net, by = self._of
        if net is not self.net:
            net, by = self.net, {}
            for n, g in net.ground.items():
                by.setdefault(g, []).append(n)
            self._of = net, by
        return by.get(ground, [ground])

    def over_top(self, rope: int) -> int:
        """The rope that up takes the moment we stand at this one's top (0: none): it hangs down to our hands there."""
        got = self._over.get(rope)
        if got is None:
            r, c, got = self.map.ropes[-1 - rope], self.map.cfg, 0
            if r.node:
                y = self.map.y(r.node, r.x)
                got = next((-1 - i for i, q in enumerate(self.map.ropes) if i != -1 - rope and abs(q.x - r.x) <= c.rope_ground_px
                            and q.top <= y - c.rope_up_px <= q.bottom and y > q.top + 6), 0)
            self._over[rope] = got
        return got

    def secs(self, node: int, pos: float, delay: float = 0.0) -> np.ndarray:
        """Seconds from `node` at `pos` to each of the places' standing points (inf: no way), the keys' delay in them once."""
        v = self.table.secs(int(node), float(pos))[:self.n]
        return np.where(v > 1e-6, v + delay, v)

    def _point(self, node: int, pos: float) -> int | None:
        if node < 0:
            return self._rope.get(node)
        i = self.places.points_of(node)
        return int(i[np.argmin(np.abs(self.places.px[i] - pos))])

    def _along(self, node: int, a: float, b: float) -> float:
        m = self.net.motion
        return abs(b - a) / (m.climb if node < 0 else m.walk)

    def rest(self, node: int, x: float, goal: int, pos: float) -> float:
        """Seconds from (node, x) to `pos` on the node `goal`."""
        i = self._point(goal, pos)
        if i is None:
            return INF
        s = float(self.table.secs(int(node), float(x))[i]) + self._along(goal, self.points[i][1], pos)
        return min(s, self._along(goal, x, pos)) if node == goal else s

    def to(self, node: int, x: float, goal: int, pos: float) -> tuple:
        """(the legs to `pos` on the node `goal`, their seconds); (None, inf): no way."""
        i = self._point(goal, pos)
        s = self.rest(node, x, goal, pos)
        if i is None or not math.isfinite(s):
            return None, INF
        ground = self.net.ground
        if node == goal or node > 0 and ground.get(node) == ground.get(goal):
            walk = self._along(goal, x, pos)
            if walk <= s + DETOUR_S:            # (through a rope on the way it would save hundredths: nobody does)
                return [], walk
        return self.table.way(int(node), float(x), i), s

    def lands(self, node: int, x: float, side: int) -> int | None:
        """The floor a jump from here comes down on; None: nowhere."""
        q = self.net.fly("jump", int(node), float(x), side)
        return int(q.node) if q.mode == STAND else None


# ---------------------------------------------------------------------------------------------------- one way
class Fly:
    """A move under way: from its hand-over until the picture shows where it ended."""

    def __init__(self, link, src, x, said, key, first, handle, lag, v=0.0, redraws=0):
        self.link, self.src, self.x, self.said, self.key, self.first, self.handle, self.lag = link, src, x, said, key, first, handle, lag
        self.v, self.redraws = v, redraws
        self.told = None                        # (our body, its keys) as the forecast began: its own track, should the move fail
        self.aired, self.was, self.since = False, None, 0.0     # seen in the air; where the last look saw us, since when

    @property
    def begins(self) -> float:
        """When its key takes effect in the picture."""
        return self.key + self.lag


class Mover:
    def __init__(self, ways, model, node: int, pos: float, hz, still: bool = False, moves: list | None = None, upto: float | None = None):
        self.ways, self.model, self.node, self.pos, self.hz, self.still = ways, model, int(node), float(pos), hz, still
        self.upto = self.pos if upto is None else float(upto)   # from `pos` to here every point of that floor is as good
        self.x = self.pos                       # (a floor's: Combat asks whether it is the same place)
        self.takes = Takes(ways.takes, hz)
        self.status, self.reason = "run", None
        self.keys = None                        # the keys we asked to be down (None: nothing asked yet)
        self.legs = self.start = self.table = None              # the legs from the ground or rope `start` on; the table they are of
        self.aim = None                         # the next take-off, drawn
        self.fly: Fly | None = None
        self.let = None                         # the last key's release is on its way: when it acts (picture's clock)
        self.climbs, self.wait, self.pause = 0, -INF, -INF
        self.hangs = False                      # by the model we are on a rope, whatever the picture says
        self.ups = 0                            # up pressed again, hung under a rope's top
        self.up_until = -INF                    # up stays down until then: out at a rope's top for certain
        self.redraws, self.tries = 0, 0         # draws thrown away; ... in a row
        self.hard: Counter = Counter()          # a link whose draws were thrown away again and again: dearer
        self.moves: list = [] if moves is None else moves
        self._news: list = []
        self._told = None                       # the last forecast's body and keys
        self._slow: deque = deque(maxlen=40)    # the last looks that saw us stand: (when, x)
        self.last_side = 1                      # the side last walked to
        self.t = self.now = self.lag = 0.0      # this look: the picture's time, the time a key pressed now is sent at, the key's delay
        self.seen, self.at = True, (0, None)    # ... and where it showed us
        self._forced = False
        self.allowed = None                     # a node -> may a leap off a rope that is no part of the way land there (None: anywhere)
        self._off = False                       # the leap off after such a wait is on its way
        self.off_for = None                     # (the look, [(floor, x, seconds)] of the leaps, the rope, our height) -> (which, its where.Pick): worth it; None: none is
        self.may_pass = None                    # (the look, the height of the top) -> may we take the hit of a body there (None: yes)
        self._to = self.turned = None           # the place such a leap goes for: before its keys are handed over; ... and since (Combat's to take)
        self._leaps: dict = {}                  # a rope -> do we leap off it onto the floor at its top

    # ---- what others ask -------------------------------------------------------------------------------------------------
    @property
    def held(self) -> frozenset:
        return frozenset(self.keys or ())

    @property
    def side(self) -> int:
        """The side of the walk key it keeps down (0: none)."""
        return ("right" in self.held) - ("left" in self.held)

    @property
    def move(self) -> str | None:
        """The move under way or next, for the log."""
        k = self.fly.link if self.fly is not None else self.aim.link if self.aim is not None else self.legs[0].link if self.legs else None
        return "the walk" if k is None else f"{k.kind} {k.src}>{k.dst}"

    @property
    def waiting(self) -> bool:
        """We hang under a rope's top until a body there is gone."""
        return self.ways.hang is not None and self.ways.hang["on"]

    def leavable(self, now: float, place: str) -> bool:
        if place == "stand" and (self.hangs or self.fly is not None and self.fly.link.kind in ("top", "hold", "down")):
            return False                        # (the tracker calls us standing from a few px under a rope's top on: we still hang there)
        if self.hangs and self.ways.hang is not None and self.ways.hang["through"]:
            return False                        # (through the body: not taken back)
        return place != "air" and (self.fly is None or self.fly.handle is None)

    def news(self) -> list:
        out, self._news = self._news, []
        return out

    def stop(self, h) -> None:
        """Left: a gesture none of whose keys is out is taken back."""
        if self.fly is not None and self.fly.handle is not None and not h.begun(self.fly.handle):
            h.cancel(self.fly.handle)
        self.fly = None

    def first_side(self, node: int, x: float) -> int:
        """(the module's text); 0: it is right here, or no way."""
        f = SimpleNamespace(node=int(node), x=float(x), vx=0.0)
        if not self._route(f.node, f.x, self.ways.net.ground[f.node]) or self.ways.cfg.walk_on_joined and not self._legs(f.node, f.x):     # (`_legs`: over a seam to the take-off)
            self.status = "run"
            return 0
        if not self.legs:
            lo, hi = min(self.pos, self.upto), max(self.pos, self.upto)
            return 0 if lo - TOL <= x <= hi + TOL else 1 if lo > x else -1
        self.aim = self._aim(f)
        return 0 if self.aim is None else -self.aim.side if self.aim.back is not None else self.aim.side

    def _force(self, legs) -> None:
        """(a tool's: these links next)"""
        self.legs = [Leg(k, k.lo if x is None else x) for k, x in legs]
        k = self.legs[0].link
        self.start, self.table, self._forced = self.ways.net.ground.get(k.src, k.src), self.ways.table, True

    # ---- one look ------------------------------------------------------------------------------------------------------------
    def step(self, s, h) -> str:
        if self.status != "run":
            return self.status
        m = self.model
        self.t, self.lag, self.now = s.t, m.lag, h.now()
        self.seen, self.at = bool(s.seen), (s.node, s.x)
        if s.seen and s.place == "stand":
            self._slow.append((s.t, s.x))
            if abs(s.vx) > 50.0:
                q = self.ways.map.floors.get(int(s.node))
                if q is not None and not q.slope[q.piece(s.x)]:
                    self.ways.shown.append(s.y - q.y(s.x))
        if m.flag and m.acts:
            self._flagged(s, h)
        if self.now < self.pause:
            return self.status
        f = self._front(s, h)
        self.hangs = f is not None and f.mode == ROPE
        if f is not None and f.mode == STAND:
            self.ways.hang = None
        if f is None:
            self._blind(s, h)
            return self.status
        if self.fly is not None:
            self._watch(s, h, f)
            if self.now < self.pause:           # (a step aside, just begun)
                return self.status
            q = self.fly
            if q is not None and f.mode == AIR and self.t > q.begins and self.legs and self._ends(q.said, self.legs[0].link):     # (the flight is what it is: the key is for the landing)
                self._walk(h, -self.legs[0].link.side)
        if self.fly is None and f.mode == STAND and self.ups < CLIMBS and self._hung(s):
            return self._up_again(s, h)
        if self.fly is None or (self.now + self.lag > self.fly.said.t and self.t > self.fly.begins):
            loose = self.fly is not None        # down by the model, not yet by the picture: walk and climb, no take-off
            if f.mode == STAND:
                self._ground(s, h, f, loose)
            elif f.mode == ROPE:
                self._rope(s, h, f, loose)
        return self.status

    def _front(self, s, h):
        """Our body where a key pressed now takes effect."""
        m = self.model
        b = m.at(s, m.plan(h.planned(), s))
        if b is not None:
            b.run(max(b.t, self.now + 0.002 + self.lag))
        return b

    def _hold(self, h, keys, at: float | None = None) -> None:
        keys = frozenset(SIDE.get(k, k) for k in keys)
        if self.now < self.up_until:
            keys |= {"up"}
        if keys != self.keys:
            self.keys = keys
            h.hold(keys, at)

    def _flagged(self, s, h) -> None:
        """The model and the picture have parted: from where we are seen, at the next yield point."""
        if self.fly is not None:
            if self.fly.handle is None or h.begun(self.fly.handle):
                return                          # (what became of it, `_watch` sees)
            h.cancel(self.fly.handle)
            self.fly = None
        if not self._forced:
            self.legs = None
        self.aim = self.let = None
        if s.seen and s.place == "stand" and self.side and abs(s.vx) < 20.0 and s.t >= s.swing_until + 0.1:
            self._hold(h, ())                   # the walk key is down and we stand: the game has not taken it. Up, and again
            self.pause = self.now + 2.5 * s.period

    def _blind(self, s, h) -> None:
        """Nobody knows where we are."""
        q = self.fly
        if q is not None:
            if q.handle is not None and not h.begun(q.handle):
                h.cancel(q.handle)
                self.fly = self.legs = None
            elif s.t > q.said.t + 1.0:
                self.fly = self.legs = None     # (seen again, the way is asked anew: nothing is told of a move nobody saw)
        self.aim = self.let = None
        if self.model.hidden > self.model.c.hidden_s and self.fly is None:      # out of it: on a rope up (a walk key moves nothing there), else on
            if s.place == "rope" and not self.held & {"up", "down"}:
                self._hold(h, ("up",))
            elif s.place != "rope" and not self.keys:
                self._hold(h, (self.last_side,))

    # ---- the way ----------------------------------------------------------------------------------------------------------------
    def _route(self, node: int, pos: float, start) -> bool:
        legs, _ = self.ways.to(node, pos, self.node, self.pos)
        if legs is None:
            self.status, self.reason = "failed", f"no way from {node} to {self.node}"
            return False
        self.legs, self.start, self.table, self.aim, self._forced = legs, start, self.ways.table, None, False
        return True

    def _legs(self, node: int, pos: float) -> bool:
        """The legs from here, asked again when we are not where they begin or the facts have changed."""
        start = self.ways.net.ground.get(node, node)
        k = self.legs[0].link if self.legs else None
        if k is not None and self.fly is None and not self._forced and node > 0 and start != self.start and k.src > 0 and k.side and k.kind in ("jump", "grab"):
            self.ways.fell.add(self.start)      # (the module's text, OFF ITS END AGAIN)
        done = not self.legs and self.ways.net.ground.get(self.node, self.node) != start       # (none left, and this is not the place)
        if done or self.start != start or self.table is not self.ways.table:
            if not self._route(node, pos, start):
                return False
        while self.legs and self.legs[0].link.kind == "walk":       # (within the ground: the next take-off is walked to)
            self.legs = self.legs[1:]
        if self.legs and node < 0:
            k = self.legs[0].link
            hangs = self.ways.over_top(node) if k.kind == "top" else 0
            if k.kind == "off" or hangs and not (len(self.legs) > 1 and self.legs[1].link.dst == hangs):
                by = [q for q in self.ways.net.out.get(node, ()) if q.kind == "leap" and q.ground == k.ground]
                if by:                          # (a ladder is left by a jump, never climbed to its foot; at that top up would take the next rope)
                    self.legs = [Leg(by[0], by[0].lo), *self.legs[1:]]
            elif k.kind == "leap" and not self._forced:
                top = next((q for q in self.ways.net.out.get(node, ()) if q.kind == "top" and q.ground == k.ground), None)
                if top is not None and not self.ways.over_top(node):        # out at the top, but for the user's share of leaps
                    if node not in self._leaps:
                        self._leaps[node] = self.hz.jitter > 0 and self.hz.rng.random() < self.ways.takes["leap"]["at the top"]
                    if not self._leaps[node]:
                        self.legs = [Leg(top, top.lo), *self.legs[1:]]
        return True

    # ---- the next take-off -------------------------------------------------------------------------------------------------------
    def _safe(self, k) -> tuple:
        """The part of the window a take-off is drawn in: its certain part, `EDGE_S` off its ends - a jump at a rope the whole of it: how widely those spread is
        the user's own, and the forecast tells each of them."""
        lo, hi = k.sure
        if k.kind == "grab" and k.side:
            return lo, hi
        e = min(EDGE_S * (self.ways.net.motion.climb if k.src < 0 else self.ways.net.motion.walk), 0.25 * (hi - lo))
        return lo + e, hi - e

    def _aim(self, f):
        """The link to take and where (the module's text, WHICH LINK, THE TAKE-OFF IS DRAWN). None: none can be."""
        net, want = self.ways.net, self.legs[0].link
        if self._forced:
            ks = [want]
        else:
            ks = [k for n in self.ways.nodes(net.ground.get(f.node, f.node)) for k in net.out.get(n, ()) if k.ground == want.ground and k.kind != "walk" and k.counts]
        got = [c for c in (self._cost(f, k) for k in ks) if c is not None]
        best = min(got, key=lambda c: c.secs, default=None)
        if best is None:
            return None
        k = best.link
        if k.kind == "fall":
            best.x, best.inst = k.lo, None
        else:
            best.x, best.inst = self._draw(k, best.lo, best.hi)
        if best.back is not None:
            best.back = best.x - best.side * (RUN_PX + (self.hz.between(8.0, 30.0) if self.hz.jitter > 0 else 15.0))
            q = self.ways.map.floors[f.node]    # (on a small step: not over its other end)
            best.back = min(max(best.back, min(q.left + END_PX, best.x)), max(q.right - END_PX, best.x))
        return best

    def _cost(self, f, k):
        """What this link costs from the front `f`, the stretch of its window that is ahead of us, the side we walk to it."""
        net, w, F = self.ways.net, self.ways.net.motion.walk, self.model.c.walk_force
        x0, v, lo, hi = f.x, f.vx, *self._safe(k)
        extra, back = 3.0 * self.hard[id(k)], None
        if k.kind == "fall":
            d = k.side
            far = (k.lo - x0) * d
            u = v * d
            end = min(w, math.sqrt(max(0.0, math.copysign(u * u, u) + 2 * F * max(far, 0.0)))) / w
            if not k.v[0] - 0.03 <= end <= k.v[1] + 0.03:
                if k.v[1] < 1.0:
                    return None
                extra, back = extra + TURN_S + 0.3, 0.0
            a = b = m = k.lo
            walk = abs(k.lo - x0)
        elif k.side and k.kind in ("jump", "grab"):
            d = k.side
            need = RUN_PX + (v * v / (2 * F) if v * d < 0 else 0.0)
            a, b = (max(lo, x0 + need), hi) if d > 0 else (lo, min(hi, x0 - need))
            if b - a < min(8.0, 0.3 * (hi - lo)):              # nothing of it ahead of us: back, and again
                a, b, back = lo, hi, 0.0
                walk = max(0.0, (x0 - (lo + hi) / 2) * d) * 2 + 2 * RUN_PX
                extra += 2 * TURN_S
                m = (lo + hi) / 2
            else:
                walk = max(0.0, (a - x0) if d > 0 else (x0 - b))
                m = min(max(x0 + d * (walk + 0.25 * (b - a)), a), b)
                extra += TURN_S if v * d < -20.0 else 0.0
        else:                                   # straight up, a drop, a rope taken standing: from either side
            if k.kind in ("jump", "grab"):
                extra += STAND_S + 0.5          # (the user's: 15 jumps up of 331)
            a, b = lo, hi
            if k.kind == "drop":
                a, b = self._stretch(f, k, lo, hi)
            near = min(max(x0, min(a, b)), max(a, b))
            walk, m = abs(near - x0), near
            d = (1 if near > x0 else -1) if walk > 1.0 else (1 if b > a else -1) if k.kind == "drop" else 1 if (lo + hi) / 2 > x0 else -1
        at = float(np.interp(m, k.xs, k.at)) if len(k.xs) > 1 and k.kind != "fall" else float(k.at[-1])
        rest = self.ways.rest(k.dst, at, self.node, self.pos)
        if not math.isfinite(rest):
            return None
        return SimpleNamespace(link=k, side=d, lo=a, hi=b, back=back, secs=walk / w + net.price(k, None if k.kind == "fall" else m) + rest + extra, x=None, inst=None)

    def _stretch(self, f, k, lo: float, hi: float) -> tuple:
        """(from, to): where on its window a drop costs nothing, the end that is reached first ahead - from here toward where the way goes on from its landing."""
        x0, w = f.x, self.ways.net.motion.walk
        last = self.node > 0 and self.ways.net.ground.get(self.node) == k.ground
        nxt = self.pos if last else self.legs[1].x if len(self.legs) > 1 and self.legs[1].link.src > 0 else x0
        if last and min(self.pos, self.upto) - TOL <= x0 <= max(self.pos, self.upto) + TOL:
            nxt = self.upto                     # about here: on toward the mob, not away from it and back
        d = 1 if nxt > x0 + 2 else -1 if nxt < x0 - 2 else (1 if f.vx > 0 else -1 if f.vx < 0 else 1 if (lo + hi) / 2 > x0 else -1)
        # from a stand, where walking on costs nothing: far enough that it is made walking
        first = STOOD_S * w if abs(f.vx) < 20.0 and abs(nxt - x0) >= STOOD_S * w else 2.0
        a, b = x0 + d * first, x0 + d * min(max(abs(nxt - x0), DROP_S * w), 2.0 * w)
        a, b = min(max(a, lo), hi), min(max(b, lo), hi)
        if abs(b - a) < 0.1 * w:                # a window that begins or ends about here
            b = min(max(a + (1 if a <= (lo + hi) / 2 else -1) * 0.2 * w, lo), hi)
        return a, b

    def _draw(self, k, lo: float, hi: float, takes=None) -> tuple:
        """(the take-off point inside lo..hi, what else the instance says)."""
        t, w, d = takes or self.takes, self.ways.net.motion.walk, k.side
        inst = None
        for _ in range(DRAWS):
            if k.kind == "grab":
                back, inst = t.rope()
                x = k.hi - back * w if d > 0 else k.lo + back * w if d < 0 else self._between(lo, hi)
            elif k.kind == "drop":
                u, *inst = t.drop()
                x = lo + min(max(u, 0.0), 1.0) * (hi - lo)
            elif k.kind == "jump" and d:
                u = t.share("jump up" if self.ways.map.y(k.dst, float(k.at[len(k.at) // 2])) < self.ways.map.y(k.src, (k.lo + k.hi) / 2) - 4 else "jump off or across")
                x = k.lo + u * (k.hi - k.lo) if d > 0 else k.hi - u * (k.hi - k.lo)
            else:
                x = self._between(lo, hi)
            if min(lo, hi) <= x <= max(lo, hi):
                return x, inst
            if self.hz.jitter <= 0:
                break
        return self._between(lo, hi), inst

    def _between(self, lo: float, hi: float) -> float:
        lo, hi = min(lo, hi), max(lo, hi)
        return self.hz.rng.uniform(lo, hi) if self.hz.jitter > 0 else (lo + hi) / 2

    # ---- on the ground -------------------------------------------------------------------------------------------------------------
    def _ground(self, s, h, f, loose: bool, again: int = 0) -> None:
        if not self._legs(f.node, f.x):
            return
        if not self.legs:
            return self._arrive(s, h, f)
        self.let = None
        if self.aim is None:
            self.aim = self._aim(f)
            if self.aim is None:
                self.legs = None
                return self._hold(h, ())
        a = self.aim
        if a.back is not None:                  # past it: back until behind it, then round
            if (f.x - a.back) * a.side > f.vx * f.vx / (2 * self.model.c.walk_force) and not self._at_end(f, -a.side):
                return self._walk(h, -a.side)
            a.back = None
        far = (a.x - f.x) * a.side
        if far < -2.0 and a.link.kind != "fall":
            self.aim = None                     # (gone by: another one)
            return self._ground(s, h, f, loose, again + 1) if again < 2 else None
        if not a.link.side and a.link.kind in ("jump", "grab"):
            return self._straight(s, h, f, a, loose)
        if loose and self._ends(f, a.link):
            return self._walk(h, -a.link.side)
        self._walk(h, a.side)
        w = self.ways.net.motion.walk
        if not loose and far < (HORIZON * s.period + LEAD_S + 0.1) * w:
            self._take(s, h, a)

    def _ends(self, f, k) -> bool:
        """(the module's text, OFF ITS END AGAIN) `f`: where we come down, or stand; `k`: the link we would walk to there."""
        c, net = self.ways.cfg, self.ways.net
        if not c.floor_end_held or f.node <= 0 or net.ground.get(f.node, f.node) not in self.ways.fell or not k.side or k.kind not in ("jump", "grab"):
            return False
        q = self.ways.map.floors[f.node]
        end, free = (q.right, q.open_right) if k.side > 0 else (q.left, q.open_left)
        return free and (end - f.x) * k.side < c.floor_end_s * net.motion.walk and not net.joined(f.node, k.side)

    def _walk(self, h, side: int) -> None:
        self.last_side = side
        self._hold(h, (side,))

    def _at_end(self, f, side: int) -> bool:
        q = self.ways.map.floors[f.node]
        return f.x <= q.left + 8.0 if side < 0 else f.x >= q.right - 8.0

    def _take(self, s, h, a) -> None:
        """The take-off is near: when is it, what does the model say of it, and - in time - the gesture."""
        m, k, due = self.model, a.link, self.now + HORIZON * s.period
        ahead = h.planned()
        b = m.at(s, m.plan(ahead, s))
        b.run(max(b.t, self.now + 0.002 + self.lag))
        T = self._reach(b, a.x, a.side, k.kind == "fall")
        if T is None:
            return
        key = T - self.lag
        if k.kind == "fall":
            if key > due:
                return
            e = self._off_the_end(m.at(s, m.plan(ahead, s)), T)
            return self._go(s, k, a, e, key, key, None) if self._good(k, e) or not m.acts else self._again(k)
        if k.kind in ("hold", "down"):
            if key > due:
                return
            role = "up" if k.kind == "hold" else "down"
            log = m.plan(ahead, s, [(key, role, True)])
            e = self._said(m.at(s, log), log)
            if not self._good(k, e) and m.acts:
                return self._again(k)
            self._hold(h, (a.side, role), at=key)
            return self._go(s, k, a, e, key, key, None)
        if not self.seen and k.kind == "grab":
            lo, hi = self._safe(k)
            if not lo + 0.2 * (hi - lo) <= a.x <= hi - 0.2 * (hi - lo):
                self.aim = None                 # (from the model's place: the middle of the window alone)
                return
        if k.kind == "drop":
            dn, held = a.inst
            if key + dn > due:
                return
            if key + dn < self.now + 0.004:     # the down key is late: a little further on
                dn = min(self.now + 0.004 - key, -0.03)
                key = max(key, self.now + 0.004 - dn)
            intent = G.Drop(down=dn, hold=max(held, 0.06 - dn))
        else:
            if key > due:
                return
            side, dn = SIDE.get(k.side), 0.0
            intent = G.Grab(side, up=a.inst, moving=bool(side)) if k.kind == "grab" else G.Jump(side, moving=bool(side), step=None if side else False)
        d = h.draft(intent, key)
        if d.refused:
            return
        log = m.plan(ahead, s, h.keys_of(d))
        e = self._said(m.at(s, log), log)
        key = h.when(d)
        if not self._good(k, e, key) and m.acts:
            h.drop(d)
            return self._again(k)
        h.commit(d, max(0.02, e.t - key - self.lag))
        if k.kind == "grab":
            self.keys = self.keys | {"up"}
        self._go(s, k, a, e, key, key + dn, d)

    def _reach(self, b, x: float, side: int, off: bool) -> float | None:
        """When our body, walking on as its keys say, is at x (`off`: leaves the floor), by the picture's clock."""
        end = b.t + LEAD_S + 0.3
        x0, t0 = b.x, b.t
        if not off and (x - x0) * side <= 0:
            return t0
        while b.t < end:
            b.run(b.t + STEP_S)
            if off:
                if b.mode == AIR:
                    return b.t
            elif b.mode != STAND:
                return None
            elif (b.x - x) * side >= 0:
                return t0 + (b.t - t0) * abs(x - x0) / max(abs(b.x - x0), 1e-9)
            x0, t0 = (x0, t0) if off else (b.x, b.t)
        return None

    def _said(self, b, log):
        """THE FORECAST: where the flight these keys begin ends."""
        self._told = b.clone(log)
        return forecast(b, log)

    @staticmethod
    def _off_the_end(b, T: float):
        """... and of a walk off the floor's end at T."""
        b.run(max(b.t, T + 1e-4))
        end = b.t + 3.0
        while b.mode == AIR and b.t < end:
            b.run(b.t + STEP_S)
        return SimpleNamespace(place=b.mode, node=b.node, x=b.x, y=b.y, t=b.t, sure=True)

    def _good(self, k, e, key: float | None = None) -> bool:
        """The forecast ends where the link does, for certain; `key`: by the flight this very key begins - not one the body makes later, walking on."""
        if not e.sure or key is not None and e.t - key - self.lag > float(np.max(k.secs)) + 0.12:
            return False
        if k.ground < 0:
            return e.node == k.ground
        if e.place != STAND or self.ways.net.ground.get(e.node) != k.ground:
            return False
        # (a link that has no better landing is taken all the same, after some draws)
        return not k.side or self.hard[id(k)] > 0 or not self._at_the_end(e, k.side)

    def _at_the_end(self, e, side: int) -> bool:
        """Down so near its floor's open end that it would carry us off it."""
        q = self.ways.map.floors[e.node]
        end, free = (q.right, q.open_right) if side > 0 else (q.left, q.open_left)
        return free and (end - e.x) * side < END_S * self.ways.net.motion.walk and not self.ways.net.joined(e.node, side)

    def _again(self, k) -> None:
        """The forecast says no: another draw, and after some of them another link."""
        self.redraws += 1
        self.tries += 1
        if self.tries >= 4:
            self.hard[id(k)] += 1
            self.tries = 0
        self.aim = None
        w, n = self.ways, self.ways.cfg.refused_reseat
        w.refused += 1
        if n and w.refused >= n:                # (the module's text, REFUSED AGAIN AND AGAIN)
            w.refused = 0
            self.model.forget()
            if not w.refused_told:
                w.refused_told = True
                w.told.append(f"go: {k.kind} {k.src}>{k.dst} refused by its forecast, {n} take-offs running and none begun (on {self.at[0]} at x {0 if self.at[1] is None else self.at[1]:.0f}, the way to {self.node}): "
                              "our body is taken from the picture again")

    def _go(self, s, k, a, e, key: float, first: float, handle) -> None:
        self.tries, self._off = 0, False
        if k.kind == "leap":
            self._leaves(k)
        b = self.model.at(s, self.model.log)
        self.fly = Fly(k, k.src if k.src < 0 or b is None else b.node, a.x, e, key, first, handle, self.lag, 0.0 if b is None else b.vx, self.redraws)
        self.fly.told, self._told = self._told, None
        self.aim, self.legs, self.start = None, self.legs[1:] if self.legs else None, k.ground

    def _straight(self, s, h, f, a, loose: bool) -> None:
        """A jump straight up: under it, and still."""
        k = a.link
        lo, hi = self._safe(k)
        end = f.x + math.copysign(f.vx * f.vx / (2 * self.model.c.walk_drag), f.vx)
        if not lo <= end <= hi:
            return self._walk(h, 1 if a.x > end else -1)
        self._hold(h, ())
        if loose or abs(f.vx) > 1.0:
            return
        m, key = self.model, self.now + 0.004
        d = h.draft(G.Grab(None, up=a.inst, moving=False) if k.kind == "grab" else G.Jump(None, moving=False), key)
        if d.refused:
            return
        log = m.plan(h.planned(), s, h.keys_of(d))
        e = self._said(m.at(s, log), log)
        key = h.when(d)
        if not self._good(k, e, key) and m.acts:
            h.drop(d)
            return self._again(k)
        h.commit(d, max(0.02, e.t - key - self.lag))
        if k.kind == "grab":
            self.keys = self.keys | {"up"}
        self._go(s, k, a, e, key, key, d)

    # ---- in the air, and its end ---------------------------------------------------------------------------------------------------------
    def _watch(self, s, h, f) -> None:
        q, m = self.fly, self.model
        if q.handle is not None and not h.begun(q.handle):          # no key of it is out: is it still right?
            if m.acts and q.first - self.now > 0.008:
                log = m.plan(h.planned(), s)
                e = self._said(m.at(s, log), log)
                if self._good(q.link, e, q.key):
                    q.said = e
                else:
                    h.cancel(q.handle)
                    if q.link.kind == "grab":
                        self.keys = self.keys - {"up"}
                    self.legs, self.start, self.fly = None if not self._forced else [Leg(q.link, q.x), *(self.legs or [])], q.link.src, None
                    self.start = self.ways.net.ground.get(q.link.src, q.link.src)
                    self._again(q.link)
            return
        self.ways.refused, self.ways.refused_told = 0, False
        t0 = q.begins
        if s.t < t0 + 0.5 * s.period:
            return
        here = None                             # where it ended: (place, node)
        if s.seen:
            q.aired = q.aired or s.place == "air"
            now = s.place, int(s.node)
            if s.place != "air" and (q.aired or q.link.kind in ("top", "hold", "down") or s.place == "rope" and int(s.node) != q.src       # (one taken standing: no look in the air)
                                       or s.t > q.said.t and now == (NAMES[q.said.place], q.said.node) != ("stand", q.src)):       # (a fall of a few px)
                if q.link.kind == "top" and (s.place == "rope" and int(s.node) == q.link.src or s.t < q.said.t + OUT_S):
                    here = None                 # (the tracker calls it a rope up to 0.13 s longer, or a floor some px too soon)
                elif q.link.kind in ("hold", "down") and s.place == "stand" and s.t < q.said.t + HOLD_S:
                    here = None                 # (taken standing: the floor beside the rope's end, for the first px of the climb)
                elif s.place == "rope" and int(s.node) != q.link.dst and (now != q.was or s.t - q.since < 0.2):
                    here = None                 # (a flight past a rope with up or down held reads as on it for some looks)
                elif now == q.was or now == (NAMES[q.said.place], q.said.node):
                    here = now
            if now != q.was:
                q.was, q.since = now, s.t
        elif m.acts and f.mode != AIR and s.t > q.said.t + 0.05:
            here = NAMES[f.mode], int(f.node)
        if here is None:
            if s.seen and not q.aired and s.place == ("stand" if q.link.src > 0 else "rope") and s.t > t0 + (0.15 if q.link.kind != "top" else 1.0):
                self._end(s, q, None, "failed: no take-off")
                if q.link.kind == "top" and s.y is not None and s.y <= self.ways.map.ropes[-1 - q.src].top + TOP_PX:
                    self._aside(h, q)
            elif s.t > q.said.t + 1.5:
                self._end(s, q, None, "failed: not seen to end")
            return
        self._over(s, q, here)

    def out(self, s) -> None:
        """Out at a rope's top by `_watch`'s own rule, asked before the choice of this look: its end told there comes after it, and the way could be left a look later."""
        q = self.fly
        if q is not None and q.link.kind == "top" and s.seen and s.place == "stand" and s.t >= q.said.t + OUT_S and (s.place, int(s.node)) in (q.was, (NAMES[q.said.place], q.said.node)):
            self._over(s, q, (s.place, int(s.node)))
        if self.ways.cfg.rope_top_kept and self.status == "run" and self.fly is None and self.ups < CLIMBS and self._let_go(s) and self._hung(s):
            self.hangs = True                   # (BEFORE A SHOT TAKES THE WAY: `leavable` says no, `step` presses up)

    def _over(self, s, q, here) -> None:
        """The move ended there."""
        net, node = self.ways.net, here[1]
        got = net.ground.get(node, node)
        if got != q.link.ground and node > 0 and q.link.dst > 0 and s.seen:     # two floors that cross here, within a slope's drawn height: which of them
            a, x = self.ways.map.floors[q.link.dst], s.x                        # the picture names says nothing (nav/body.py, the same rule)
            if a.left <= x <= a.right and abs(a.y(x) - self.ways.map.y(node, x)) <= SAME_PX:
                got = q.link.ground
        src = net.ground.get(q.link.src, q.link.src)
        self._end(s, q, here, None if got == q.link.ground else f"failed: missed, on {node} again" if got == src else f"elsewhere: on {node}")

    def _aside(self, h, q) -> None:
        """At a rope's very top, and climbing on changes nothing: we stand on the floor beside it, and the picture will not say so until we have moved. One step to the
        side with more floor (if we do hang there, the walk key does nothing)."""
        r = self.ways.map.ropes[-1 - q.src]
        g = self.ways.map.floors[q.link.dst]
        self._hold(h, (1 if g.right - r.x > r.x - g.left else -1,))
        self.pause = self.now + ASIDE_S

    def _end(self, s, q, here, why: str | None) -> None:
        k = q.link
        r = {"kind": k.kind, "src": int(q.src), "dst": int(k.dst), "side": k.side, "x": round(float(q.x), 1), "v": round(float(q.v), 1), "t": round(q.first, 3), "key": round(q.key, 3),
             "said": [NAMES[q.said.place], int(q.said.node), round(q.said.x, 1), round(q.said.y, 1), round(q.said.t, 3)], "sure": bool(q.said.sure),
             "good": self._good(k, q.said), "got": None if here is None else [here[0], here[1]], "ok": why is None, "over": round(s.t, 3), "stood": self._stood(q.begins), "redraws": q.redraws}
        if why is not None:
            r["why"] = why
            r["track"] = [[round(t, 3), round(x, 1), round(y, 1), p, n] for t, x, y, p, n in self.model.looks if t >= q.first - 0.3]
            r["foretold"] = self._track_of(q)
            self._news.append((k, why))
            self.legs = self.aim = None
        self.moves.append(r)
        self.fly = None

    @staticmethod
    def _track_of(q) -> list:
        """The track the forecast had, look by look, to lay beside the one that was seen."""
        if q.told is None:
            return []
        b, out = q.told, []
        while b.t < q.said.t + 0.1 and len(out) < 90:
            b.run(b.t + 1 / 30)
            out.append([round(b.t, 3), round(b.x, 1), round(b.y, 1), b.mode, b.node])
        return out

    def _stood(self, t: float) -> bool:
        """Did we stand still for 0.1 s or more in the last 0.5 s before it?"""
        v = [(a, x) for a, x in self._slow if t - 0.5 <= a <= t - 0.02]
        return sum(b - a for (a, x), (b, y) in zip(v, v[1:]) if abs(y - x) < 0.7) >= 0.099

    def _hung(self, s) -> bool:
        """(the module's text, HUNG JUST UNDER A ROPE'S TOP)"""
        kept = self.ways.cfg.rope_top_kept
        if not self.model.acts or not s.seen or s.place != "stand" or abs(s.vx) >= 20.0 or abs(s.vy) >= 20.0 and not (kept and self._let_go(s)):
            return False
        T, v, q = self.ways.map, sorted(self.ways.shown), self.model.last
        shown = v[len(v) // 2] if v else self.model.c.feet_px
        least = -TOP_PX if q is not None and abs(q.dx or 0.0) >= STUCK_PX else HUNG_PX
        return any(r.node and abs(s.x - r.x) <= TOL and least < s.y - shown - T.y(r.node, s.x) <= TOP_PX + (max(0.0, r.top - T.y(r.node, r.x)) if kept else 0.0) for r in T.ropes)

    def _let_go(self, s) -> bool:
        """Was up our last climb key, and let go of before this picture was taken?"""
        up, down = (self.model.log.by.get(k) or [(-INF, False)] for k in ("up", "down"))
        return not up[-1][1] and not down[-1][1] and down[-1][0] < up[-1][0] <= s.t - self.model.lag

    def _up_again(self, s, h) -> str:
        """Up, until the picture has had the time to show us out; still there with it down: the game did not take it, so it comes up first."""
        self.hangs, self.aim, self.let = True, None, None
        if "up" in self.held:
            self.up_until, self.pause = -INF, self.now + AGAIN_S
        else:
            self.ups += 1
            self.up_until = self.now + OUT_S
            self.pause = self.up_until + self.lag + self.now - s.t
        self._hold(h, ())
        return self.status

    # ---- the last walk ---------------------------------------------------------------------------------------------------------------------------
    def _arrive(self, s, h, f) -> None:
        """Along the last floor, the walk key let go so that the slide ends there."""
        drag = self.model.c.walk_drag
        end = f.x + math.copysign(f.vx * f.vx / (2 * drag), f.vx)
        if self.let is not None and f.t < self.let + 0.01:
            return
        self.let = None
        lo, hi = min(self.pos, self.upto), max(self.pos, self.upto)
        if lo - 0.5 * TOL <= end <= hi + 0.5 * TOL:
            self._hold(h, ())
            if self.fly is None and s.seen and s.place == "stand" and abs(s.vx) < 20.0 and lo - TOL <= s.x <= hi + TOL:
                self.status = "done"
            return
        side = 1 if lo > end else -1
        to = lo if side > 0 else hi
        self._walk(h, side)
        m = self.model
        b = m.at(s, m.plan(h.planned(), s))
        if b is None or abs(to - f.x) > (HORIZON * s.period + 0.3) * m.follow.motion.walk:
            return
        b.run(max(b.t, self.now + 0.002 + self.lag))
        stop = b.t + HORIZON * s.period + 0.05
        while b.t < stop and b.mode == STAND:
            if (b.x + math.copysign(b.vx * b.vx / (2 * drag), b.vx) - to) * side >= 0 and b.vx * side > 0:
                self.let = b.t
                return self._hold(h, (), at=b.t - self.lag)
            b.run(b.t + STEP_S / 2)

    # ---- on a rope ----------------------------------------------------------------------------------------------------------------------------------------
    def _under_top(self, s, h, f, k, climb: float) -> bool:
        """(the module's text, UNDER A ROPE'S TOP) -> True: this look is the wait's."""
        c, r, w = self.ways.cfg, self.ways.map.ropes[-1 - f.node], self.ways.hang
        if not c.rope_wait_px:
            return False
        if w is None or w["rope"] != f.node:
            under, cap = self.takes.exit()
            w = self.ways.hang = {"rope": f.node, "under": under, "cap": c.rope_cap * cap, "on": False, "since": 0.0, "had": 0.0, "go": -INF, "least": 0.0,
                                  "through": False, "last": 0.0}
            if f.node in self.ways.kept:
                w["cap"], w["had"] = self.ways.kept.pop(f.node)
        if w["through"]:
            return False
        u, ahead = f.y - r.top, f.t - s.t
        soon = max(0.0, u - w["under"]) / climb             # until our feet are at the stop
        if not w["on"] and (u <= GO_PX or soon > HORIZON * s.period or self.now < w["go"]):
            return False
        there = at_exit(bodies(s, r.top, c.touch_slow), r.x, u - soon * climb, climb, ahead + soon, c.rope_wait_px)
        if not w["on"]:
            if not there or w["had"] >= w["cap"] and c.rope_through and self._ended(s, h, f, climb, w, 0.0):
                return False
            w.update(on=True, since=self.now + soon, last=self.now + soon, least=self.hz.between(0.2, 0.45) if self.hz.jitter > 0 else 0.3)
            self._hold(h, (), at=max(self.now, f.t + soon - self.lag) if soon else None)
            return True
        had = self.now - w["since"]
        if there or had < w["least"]:
            if there and w["had"] + had >= w["cap"] and self._ended(s, h, f, climb, w, had):
                return False
            self._hold(h, ())
            w["last"] = self.now
            return True
        self._waited(w, had, "it is free")
        w.update(on=False, had=w["had"] + had, go=self.now + AGAIN_S)
        return False

    def _waited(self, w, had: float, how: str) -> None:
        self.ways.waits.append(f"waited {had:.1f} s under the top of rope {w['rope']}: {how}")

    def _ended(self, s, h, f, climb: float, w, had: float) -> bool:
        """The longest wait is over and the body is still there (the module's text) -> is the wait over: a leap off or on up."""
        if not self.ways.cfg.rope_through:
            best = min(((c + self.ways.rest(k.dst, x, self.node, self.pos), k, y) for k, y, x, c in self._landings(s, f, climb)), key=lambda q: q[0], default=(INF,))
            if best[0] < INF:
                self._off_by(*best[1:])
                self._waited(w, had, "leaped off")
            return best[0] < INF
        if self.off_for is not None and f.node not in self.ways.leapt:
            by = self._landings(s, f, climb)
            got = self.off_for(s, [(k.dst, x, c) for k, _, x, c in by], f.node, f.y) if by else None
            if got is not None:
                self._to, w["last"] = got[1], self.now
                self._off_by(*by[got[0]][:2])
                return True
        if self.may_pass is not None and not self.may_pass(s, self.ways.map.ropes[-1 - f.node].top):
            return False
        w.update(on=False, had=w["had"] + had, through=True)
        self._waited(w, had, "goes through" + (f" ({w['had']:.1f} s on it in all)" if w["had"] > had + 0.05 else ""))
        return True

    def _leaves(self, k) -> None:
        """A leap off a rope is handed over: the wait under its top is over, and what of it is kept (the module's text, NO ROUND TRIPS)."""
        w, to, self.ways.hang, self._to = self.ways.hang, self._to, None, None
        if not self.ways.cfg.rope_through or w is None or w["rope"] != k.src:
            return
        had = max(0.0, w["last"] - w["since"]) if w["on"] else 0.0       # (the last look that hung there: the way down to the leap is no wait)
        if w["had"] + had > 0.0:
            self.ways.kept[k.src] = w["cap"], w["had"] + had
        if to is not None:
            self.ways.leapt.add(k.src)
            self.node, self.pos, self.x, self.upto, self.turned = to.node, to.x, to.x, to.x if to.upto is None else to.upto, to
            self._waited(w, had, f"leaped off for {to.gain:.0f} EXP")

    def _landings(self, s, f, climb: float) -> list:
        """[(the link, the height of the leap, where it lands, its seconds from now)]: the leaps to a floor below, never from higher than we hang."""
        net, out = self.ways.net, []
        for k in net.out.get(f.node, ()):
            if k.kind != "leap" or k.ground <= 0 or not k.counts or self.allowed is not None and not self.allowed(k.dst):
                continue
            lo, hi = self._safe(k)
            y = min(max(f.y, lo), hi)
            if y < f.y - 2.0:
                continue
            x, t = float(np.interp(y, k.xs, k.at)), f.t - s.t + (y - f.y) / climb + float(np.interp(y, k.xs, k.secs))
            if near(bodies(s, self.ways.map.y(k.dst, x), self.ways.cfg.touch_slow), x, t, t, self.ways.cfg.touch_land_px):
                continue
            out.append((k, y, x, (y - f.y) / climb + net.price(k, y) + 3.0 * self.hard[id(k)]))
        return out

    def _off_by(self, k, y: float) -> None:
        self.legs, self._forced, self._off, self.aim = [Leg(k, y)], True, True, self._leap_aim(k, y)

    def _rope(self, s, h, f, loose: bool) -> None:
        if self._off and self.fly is None and self.aim is None:      # (its forecast said no: hang on, ask again)
            self._off = self._forced = False
            self.legs = self._to = None
        if not self._legs(f.node, f.y):
            return
        if not self.legs:
            return self._settle(s, h, f, loose)
        self.let = None
        k, m, climb = self.legs[0].link, self.model, self.ways.net.motion.climb
        if k.kind == "top" and self._under_top(s, h, f, k, climb):
            return
        k = self.legs[0].link                   # (the wait may have ended in a leap off)
        if k.kind == "top":
            out = f.t + max(0.0, f.y - self.ways.map.ropes[-1 - f.node].top) / climb
            if out - f.t > HORIZON * s.period + 0.15 or loose:
                return self._hold(h, ("up",))
            if self.aim is None:                # out in a moment: the next walk key first
                self.aim = SimpleNamespace(link=k, x=f.y, side=0, early=self.hz.between(0.0, 0.12) if self.hz.jitter > 0 else 0.06, next=self._next(k, f))
            a = self.aim
            keys = ("up", a.next) if a.next and out - self.lag - a.early <= self.now + HORIZON * s.period else ("up",)
            self._hold(h, keys, at=max(self.now, out - self.lag - a.early) if len(keys) > 1 else None)
            if out - f.t <= HORIZON * s.period:
                log = m.plan(h.planned(), s)
                b = m.at(s, log)
                while b.mode == ROPE and b.t < out + 0.3:
                    b.run(b.t + STEP_S)
                while b.t < out + 0.05 and len(self.legs) > 1 and self.legs[1].link.dst == self.ways.over_top(f.node):
                    b.run(b.t + STEP_S)         # (up held: straight on to the rope over it)
                e = SimpleNamespace(place=b.mode, node=b.node, x=b.x, y=b.y, t=b.t, sure=True)
                if b.mode == ROPE and b.node != f.node:
                    self.legs = self.legs[1:]
                    k = next((q for q in self.ways.net.out.get(k.dst, ()) if q.kind == "hold" and q.dst == b.node), self.legs[0].link)
                self.up_until = out - self.lag + OUT_S
                self._go(s, k, a, e, out - self.lag, out - self.lag, None)
            return
        if k.kind == "off":
            self._hold(h, ("down",))
            r = self.ways.map.ropes[-1 - f.node]
            out = f.t + max(0.0, r.bottom + 1 - f.y) / climb
            if not loose and out - f.t <= HORIZON * s.period:
                self._hold(h, (), at=out - self.lag + 0.03)          # (held on, it would take the next rope under it)
                log = m.plan(h.planned(), s)
                e = self._off_the_end(m.at(s, log), out + 0.05)
                self._go(s, k, SimpleNamespace(x=r.bottom), e, out - self.lag, out - self.lag, None)
            return
        self._leap(s, h, f, loose)

    def _next(self, k, f) -> int:
        """The side of the walk after this exit (0: none)."""
        x = self.ways.map.ropes[-1 - k.src].x
        rest = [g for g in self.legs[1:] if g.link.kind != "walk"]
        if not rest:
            return 0 if self.node < 0 or abs(self.pos - x) <= TOL else 1 if self.pos > x else -1
        if rest[0].link.src < 0:
            return 0
        keep = self.legs
        self.legs = rest
        try:
            a = self._aim(SimpleNamespace(node=k.dst, x=x, vx=0.0))
        finally:
            self.legs = keep
        return 0 if a is None else -a.side if a.back is not None else a.side

    def _leap_aim(self, k, y: float) -> SimpleNamespace:
        return SimpleNamespace(link=k, x=y, side=k.side, lead=min(max(self.takes.leap("side_s"), 0.02), LEAD_S), wait=max(-self.takes.leap("down_s"), 0.03),
                               up=max(self.takes.leap("up_s"), 0.02), again=self.takes.rope()[1])

    def _leap(self, s, h, f, loose: bool) -> None:
        net, m, climb = self.ways.net, self.model, self.ways.net.motion.climb
        want = self.legs[0].link
        if self.aim is None:
            ks = [want] if self._forced else [k for k in net.out.get(f.node, ()) if k.kind == "leap" and k.ground == want.ground and k.counts]
            best = None
            for k in ks:
                lo, hi = self._safe(k)
                y = min(max(f.y, lo), hi)
                c = abs(y - f.y) / climb + net.price(k, y) + 3.0 * self.hard[id(k)] + self.ways.rest(k.dst, float(np.interp(y, k.xs, k.at)), self.node, self.pos)
                if best is None or c < best[0]:
                    best = c, k
            if best is None:
                self.legs = None
                return
            k = best[1]
            lo, hi = self._safe(k)
            if self.held & {"up", "down"}:      # on ahead: the climb turns only where there is no room (the user: 0 to 14 times an hour)
                a, b = (lo, min(hi, f.y)) if "up" in self.held else (max(lo, f.y), hi)
                lo, hi = (a, b) if b - a > TURN_S * climb else (lo, hi)
            y = k.lo + min(max(self.takes.leap("share"), 0.0), 1.0) * (k.hi - k.lo)
            if self.hz.jitter > 0:
                for _ in range(DRAWS):
                    if lo <= y <= hi:
                        break
                    y = k.lo + self.takes.leap("share") * (k.hi - k.lo)
            self.aim = self._leap_aim(k, min(max(y, lo), hi))
        a, k = self.aim, self.aim.link
        down = a.x > f.y + 2.0
        climbing = "down" if down else "up" if a.x < f.y - 2.0 or "up" in self.held else "down" if "down" in self.held else None
        if loose and abs(a.x - f.y) < 0.1 * climb and climbing:     # there before the picture is: we hang and wait for it, no hovering about the height
            return self._hold(h, ())
        self._hold(h, (climbing,) if climbing else ())      # (none: a new way at its height already, the climb key of the way before it still down)
        if loose:
            return
        b = m.at(s, m.plan(h.planned(), s))
        b.run(max(b.t, self.now + 0.002 + self.lag))
        T, sign = b.t, 1 if down else -1
        while climbing and b.mode == ROPE and (a.x - b.y) * sign > 0:
            if b.t > T + HORIZON * s.period + LEAD_S + 0.1:
                return
            b.run(b.t + STEP_S)
        at = b.t - self.lag                     # our feet are at the height drawn
        key = at + (a.wait if climbing == "down" else 0.0)
        if min(at if climbing == "down" else key, key - a.lead) > self.now + HORIZON * s.period:
            return
        key = max(key, self.now + 0.03)
        lead = max(0.02, min(a.lead, key - self.now - 0.004))
        go = ("down", min(at, key - 0.02) - key) if climbing == "down" else ("up", a.up) if climbing == "up" and k.dst > 0 else None
        d = h.draft(G.Leap(SIDE[k.side], lead=lead, let_go=go, up=a.again if k.dst < 0 and climbing != "up" else None), key)
        if d.refused:
            return
        log = m.plan(h.planned(), s, h.keys_of(d))
        e = self._said(m.at(s, log), log)
        key = h.when(d)
        if not self._good(k, e, key) and m.acts:
            h.drop(d)
            return self._again(k)
        h.commit(d, max(0.02, e.t - key - self.lag))
        self.keys = frozenset({SIDE[k.side]} | ({"up"} if k.dst < 0 else set()))
        self._go(s, k, a, e, key, key - max(lead, -go[1] if go and go[1] < 0 else 0.0), d)

    def _settle(self, s, h, f, loose: bool) -> None:
        """The way ends on this rope: hang at the height asked, no key down."""
        here = s.seen and s.place == "rope" and int(s.node) == self.node
        if self.let is not None:                # the climb key's release is on its way
            if s.t < self.let + 1.5 * s.period or not here:
                return
            self.let, self.wait = None, self.now + (self.hz.between(0.12, 0.35) if self.hz.jitter > 0 else 0.2)
        off = self.pos - f.y
        climbing = "up" if "up" in self.held else "down" if "down" in self.held else None
        if climbing is None or loose:
            if climbing is None:
                self._hold(h, ())
            if here and abs(s.y - self.model.c.feet_px - self.pos) <= NEAR_PX and abs(off) <= NEAR_PX and climbing is None:
                self.status = "done"
                return
            if loose or self.now < self.wait or not here:
                return
            if self.climbs >= CLIMBS:
                self.status, self.reason = "failed", "the height was not met"
                return
        side = 1 if off > 0 else -1
        role = "down" if side > 0 else "up"
        if climbing != role:
            if climbing is not None and abs(off) <= NEAR_PX:
                self.let = f.t
                return self._hold(h, ())
            self.climbs += 1
            self._hold(h, (role,))
        else:
            self._hold(h, (role,))              # (the walk key that brought us goes)
        m = self.model
        b = m.at(s, m.plan(h.planned(), s))
        b.run(max(b.t, self.now + 0.002 + self.lag))
        end = b.t + HORIZON * s.period
        while b.t < end and b.mode == ROPE:
            if (self.pos - b.y) * side <= 0:
                self.let = b.t
                return self._hold(h, (), at=b.t - self.lag)
            b.run(b.t + STEP_S / 2)
