"""Rest (PLAN-utility B10, step 5): a FOREGROUND goal - after a stretch of play the bot hangs on a rope, or stands on a floor, where no
mob reaches it, and leaves the mobs alone; and the hunt's last rest, when its limit has come. A WAIT is not a rest: nothing to shoot, a mob
expected - Combat's `linger` owns it, and never hangs.

WHEN (`Bank`). The hunt's time outside rests, waits too, fills a bank at a share p of config `rest_share`, drawn again every `rest_share_s`. The next
rest's length is drawn ahead (the style's `rest.length_ln`; outside `rest_length_s`: drawn again, never cut). It is DUE when the bank holds that length
x a drawn factor (`rest_early`), after `rest_play_s` of play - waits not counted - and some EXP since the last one. What was rested is taken out, so
a rest cut short brings the next one sooner. The dial scales p: L = 0 never rests, nor does `--no-rest`. Time in a pause (the user's keyboard, the
scene camera lost, a look over a second late, the keys let go of by the guard: `reset`) counts nowhere.
THE START. Due, it waits for the Buff goal's lull (buff.lull) and then goes before a walk to a place, staying and a due buff: its urge is more than
anything on the map can pay. After `rest_late_s` with no lull it is URGENT: at the active goal's next yield point, a mob in reach or not.
IT KEEPS THE BODY until it is over (`at_yield`): neither a shot nor a late buff takes it. ONE WAY BACK: on the way, on the ground, not urgent, a mob
in the box -> it STEPS BACK - Combat shoots, the next lull starts it again (after the tiers' shortest stay), the bank is not touched. A hit on the way changes nothing: thrown off, the
mover plans again from where we are.
WHERE (safe.py's places, made at the hunt's start). A place costs the seconds of its way (the mover's own route, one place a look while a rest is due), one
that hops reach `rest_hop_s` more. Of the places under `rest_near_s` the cheapest, or the second (the style's `cheapest`); with none, it waits for the
hunt to bring one until it is urgent, then the cheapest anywhere. On the marks (platform mode): the ropes that touch a marked ground first. A place
where we were hit is barred for the hunt.
    THE HEIGHT on a rope: one of the user's own (px under the top: the style's `top_px`) that lies in the piece, a few px off its ends.
NO WAY IN. Not there after `rest_tries` tries (a catch that failed, a way given up) or `rest_way_s` - or twice the seconds foretold, for a far one -: the
place is left for this rest and another one asked for; after `rest_places` of them the rest is given up - Combat plays on, the bank stays - and asked for
again `rest_again_s` later.
IN IT no key goes down but a potion's. It counts from the first still look. WHAT ENDS IT: its length; a hit - the HP falling, or an HP potion's
count falling with no key of ours (the pet drinks at once), or a hit the hunt found behind the pet's potion (`struck`) - later than `rest_hit_s` after it began (the number of a hit on the climb comes late); our
feet out of the piece or off the rope; on a floor, a mob on it. NOT: a mob or a player near, our tag hidden. After it Combat has the body: its `go`
leaves the rope.
THE TIME OF A REST COUNTS NOWHERE ELSE (the brain, Combat.hold): not in rho, nor as `stuck`, off the marks or "the marks are dry".
THE LAST REST (`limit_at`: the moment on the run's clock; drawn by runtime/hunt_utility.py `HuntBody.limit`). Then, whatever the bank says and at any L: the next lull, after
`limit_late_s` the next yield point; a rest that is running becomes it. The cheapest `safe` place within `limit_way_s`, else the cheapest that hops reach -
off the marks too; hit there or not reached: another, `rest_places` in all. Still for `limit_still_s`, and `planned` says the hunt is over: the
loop exits the game. No place: at that lull at once. Our name tag hidden: nobody knows where we are, so no way is asked for and one under way may never be
left; past the limit and not one look of it for `limit_camera_s`, the hunt is over where we are (a pause between counts nowhere; Combat walks us out of
hiding meanwhile, and one look of the tag begins the time anew).

THE SAFE END (`begin`; PLAN-utility step 5b; the user, 2026-12-29): the bot can see and move but must not hunt on - its stars or its potions are out, a cast
costs what the profile does not say (the brain's `_stop`). It is the last rest with a reason and a wait of its own: at the next yield point, a mob in reach or
not, and no way back to one; the place as the limit's. Still, it waits for a time drawn from `safe_wait_s`, counted from the first still look; no key goes down in
it, a potion's neither (`hanging`: the brain hushes them). Hit there or not reached: another place, `rest_places` in all, for what is left of the wait. Then `planned`
says why the hunt is over; `spot`: no place was reached, or none for `safe_way_s`, or our tag was hidden for `limit_camera_s` on the way - the hunt ends where we
stand. The first end stands: a reason that comes in the limit's last rest only hurries it and gives it these `safe_way_s` too, the limit that comes in a safe end is not looked at; potions picked up
on the way change nothing. The alarm, the user's keys and the exit are the hunt's (runtime/hunt_utility.py).

AT A LIE DETECTOR (`flee`; the user, 2026-12-29: "go quickly to a safe spot to solve it manually"): the last rest again, with no wait: at the next yield point to the
place with the shortest way, of either kind, a rope before a floor as near (`flee_floor_s`: on a floor we may be pushed on), every way priced in one look; one that is not
reached in the seconds the hunt gives it is none. On a rope in such a place already: that is it. A way under way goes on. The hunt stops the bot (runtime/hunt_utility.py, THE LIE
DETECTOR): still, no place, or one of its own reasons.

DARK SIGHT (config `dark_sight`; a skill of use `hide`, a toggle the game ends at our next attack). On a map with no place of either kind the nearest rope is
one ("dark"), and it is the last rest's when no safe one is near: hanging still there, ONE press - never a buff's tapped cast - and the rest counts from the
moment its MP step has come and its icon has held for `HELD_S` (perception/icons.py, read by the hunt while `wants_icon`); else one more try, then the rest is
given up - the last one goes on to another place or the hunt's end, as when a place is not reached. The icon gone ends the rest. Hidden already: no press, the
same key would end it.
THE WAY (`ask`): the mover's (mover.py) - it takes a node and a POSITION on it, x on a floor, on a rope the height of our feet, and ends there still, no
key down. A move of it that fails at the place itself is a try.
Its random numbers are its own: with no rest due nothing in the hunt's other choices moves by a draw.
"""
import math
import zlib

from ...humanize import Humanizer
from . import safe
from .buff import lull, near_box
from .mover import Mover
from .tiers import Go, Goal, Halt, Option, Tap, Walk

INF = math.inf
FEW_PX = 6.0                    # a height keeps this far off the piece's ends (a third of a short one at most)
OUT_PX = 3.0                    # our feet this far out of the piece: out of it (the picture's whole px)
FRESH_S = 4.0                   # a way's seconds are good this long
OURS_S = 1.5                    # an HP potion's count falling this soon after our own key is our key's
HIDE_S = 1.5                    # a press of Dark Sight is given this long (its MP step came 0.17-0.31 s after the key, its icon 0.5-0.75 s) ...
HIDES = 2                       # ... and this many tries
HELD_S = 0.4                    # its icon must hold this long (one cast of five showed it for under 0.25 s and did not hold)
UNSEEN_S = 0.2                  # ... and is gone when not read for this long
ROPE_PX = (20.0, 10.0)          # hidden, a rope is a place but for this much under its top and over its foot
EDGE_PX = 24.0                  # a standing place on a floor keeps this far off the piece's ends


class Bank:
    """WHEN a rest is due and how long it is (the module's text)."""

    def __init__(self, st, cfg, hz, L: float = 1.0):
        """`st`: the style's `rest` part; `cfg`: config.Utility; `hz`: the rests' own Humanizer; `L`: the likeness dial (0: never)."""
        self.st, self.c, self.hz, self.L = st, cfg, hz, L
        self.t = self.have = self.play = 0.0    # the time counted; the rest owed, s; the play since the last rest, waits not counted
        self.paid = False                       # some EXP since the last rest
        self.share, self.until = 0.0, 0.0       # the share aimed at now, until when
        self._ahead()

    def _ahead(self) -> None:
        """The next rest's length, drawn ahead, and what the bank must hold for it."""
        c, hz = self.c, self.hz
        if c.rest_test:
            self.length, self.need = hz.between(*c.rest_test_s), hz.between(*c.rest_test_play_s)
            return
        (mean, sd), (lo, hi) = self.st["length_ln"], c.rest_length_s
        self.length = math.exp(mean)
        while hz.jitter > 0:                    # over the cap or under the least: drawn again, never cut
            self.length = math.exp(hz.rng.gauss(mean, sd))
            if lo <= self.length <= hi:
                break
        self.need = self.length * (hz.between(*c.rest_early) if hz.jitter > 0 else 1.0)

    def fill(self, dt: float) -> None:
        """Time outside rests."""
        while dt > 0:
            if self.t >= self.until:
                self.share = self.hz.between(*self.c.rest_share)
                self.until = self.t + self.hz.between(*self.c.rest_share_s)
            step = min(dt, self.until - self.t)
            p = self.share * self.L
            self.have += step * p / (1.0 - p)
            self.t, dt = self.t + step, dt - step

    def run(self, dt: float, playing: bool, paid: bool = False) -> None:
        """`dt` s outside a rest; `playing`: not waiting for a mob; `paid`: EXP came."""
        self.fill(dt)
        self.play += dt if playing else 0.0
        self.paid = self.paid or paid

    @property
    def due(self) -> bool:
        if self.L <= 0.0:
            return False
        if self.c.rest_test:
            return self.play >= self.need
        return self.have >= self.need and self.play >= self.c.rest_play_s and self.paid

    def rested(self, secs: float) -> None:
        """A rest is over after `secs`: taken out of the bank, the next one drawn."""
        self.t += secs
        self.have -= secs
        self.play, self.paid = 0.0, False
        self._ahead()


class Rest(Goal):
    name = "rest"

    def __init__(self, style, cfg, hz, registry, graph, combat, L: float = 1.0, profile=None):
        """`style`: the brain's (its `rest` part); `cfg`: config.Utility; `combat`: the Combat goal (its `where`: the marks, the mover's net); `profile`:
        the character's (its `hide` skill)."""
        self.st, self.stay_s = style.rest, style.stay_s
        self.cfg, self.registry, self.graph, self.combat = cfg, registry, graph, combat
        self.hz = Humanizer(hz.jitter, zlib.crc32(repr(hz.rng.getstate()).encode()))
        self.bank = Bank(self.st, cfg, self.hz, L if cfg.rest else 0.0)
        self.set_profile(profile)
        self.places = safe.places(graph, registry, cfg)
        self.shelter = bool(self.places)        # the map has a place that needs no Dark Sight
        if self.hide is not None:
            ends = [(float(a) + ROPE_PX[0], float(b) - ROPE_PX[1]) for a, b in zip(graph.rope_top, graph.rope_bottom)]
            self.places += [safe.Place("dark", -1 - i, a, b, float(graph.rope_x[i]), float(graph.rope_top[i])) for i, (a, b) in enumerate(ends)
                            if b - a >= cfg.rest_rope_px]
        self.icon = None                        # is Dark Sight's icon shown (set by the hunt on every look that `wants_icon`)
        self.hid: dict = {}                     # the press under way: {"tries", "asked", "mp", "since", "next"}
        self.icon_t = None                      # the icon last seen
        self.mp = None
        self.all = sum(float(registry.get(f"mob.{int(k)}.exp") or 0.0) for k in graph.spawn_kind)     # what the whole map can pay
        self.state = "idle"                     # idle / due / way / hide / still
        self.t = None                           # the last look's time
        self.paused = False
        self.due_t = self.again_t = self.back_t = -INF      # due since; not asked for again, not begun again before
        self.late = self.quiet = self.second = False
        self.barred: set = set()                # the places we were hit at
        self.left: set = set()                  # ... and the ones not reached in this rest
        self.secs: dict = {}                    # place -> (when asked, the seconds of its way)
        self.at = None                          # the place of the way or the rest under way, its index
        self.hang = None
        self.tries, self.way_t, self.way_s = 0, 0.0, 0.0
        self.still_t, self.length = 0.0, 0.0
        self.hp = self.pots = self.exp = None
        self.key_t = -INF                       # our last HP potion key
        self.struck = -INF                      # the last hit that the pet's potion hid (runtime/hits.py; the hunt sets it)
        self.limit_t = None                     # the hunt's limit on the run's clock (None: none)
        self.last = False                       # it has come: the rest under way or due is the last one
        self.reason = None                      # ... a safe end's: why the bot must not hunt on; None: the limit's
        self.hurry = False                      # ... and it begins at the next yield point
        self.flee_s = None                      # a Lie Detector: the seconds there are for the way
        self.end_t = None                       # a reason has come: since when we hang nowhere (None: none, the limit alone); until when we wait, once we have
        self.until = None
        self.spot = False                       # `planned`, and no place was reached: the hunt ends where we stand
        self.tag_t = -INF                       # ... and since then our tag was last seen (at first: when it came)
        self.planned = None                     # why the hunt is over (the loop exits the game), None: it is not
        self.told = False
        self.events: list = []                  # what happened, a line each (drained by the hunt: Utility.events)
        self.done: list = []                    # (when still, seconds, the place, the height, why it ended, the way's s, tries) of each rest

    # ---- the loop's side -----------------------------------------------------------------------------------------------
    def limit_at(self, t: float | None) -> None:
        self.limit_t = t

    def begin(self, s, reason: str) -> bool:
        """THE SAFE END begins now (the module's text) -> False: the limit's last rest is under way already, it only hurries."""
        self.hurry = self.late = True
        if self.last:
            self.end_t = s.t
            self.events.append(f"{reason}: the last rest at once")
            return False
        self.last, self.reason, self.end_t, self.tag_t = True, reason, s.t, s.t
        self.events.append(f"{reason}: to a safe place, a wait there, then the end")
        if self.state == "still":
            self.length = s.t - self.still_t + self._wait(s)
        elif not self.active:
            self.state, self.again_t = "idle", -INF
        return True

    def flee(self, s, secs: float) -> None:
        """A LIE DETECTOR is announced (the module's text): `secs` for the way to the nearest safe place."""
        self.hurry = self.late = True
        self.flee_s = secs
        if not self.last:
            self.last, self.reason, self.end_t, self.tag_t = True, "the Lie Detector", s.t, s.t
        if self.active:
            return
        self.state, self.again_t = "idle", -INF
        if s.seen and s.place == "rope":
            here = [i for i, p in enumerate(self.places) if p.node == s.node and p.kind != "dark" and p.lo <= s.y <= p.hi and i not in self.barred]
            if here:
                self.at, self.way_t = here[0], s.t
                self._still(s)

    def _wait(self, s) -> float:
        """How long a safe end's still hang lasts from now: the wait is drawn once, a second place gets what is left of it."""
        if self.until is None:
            self.until = s.t + self.hz.between(*self.cfg.safe_wait_s)
        return max(self.until - s.t, self.hz.between(*self.cfg.limit_still_s))

    def _over_now(self, how: str, spot: bool = True) -> None:
        """The last rest is over, and the hunt with it."""
        why = self.reason or "the hunt's limit"
        self.planned, self.spot = f"{why}: {how}", spot
        if spot:
            self.state = "idle"

    @property
    def hanging(self) -> bool:
        """A safe end's wait: no key goes down."""
        return self.reason is not None and self.state == "still"

    def reset(self) -> None:
        """After a pause (the user's keyboard, the scene camera): its time counts nowhere; a way under way is asked again from where we are."""
        self.paused = True
        self.hid.update(asked=None, mp=False, since=None)
        if self.state == "way":
            self.hang = self.ask(self.at, self.hang.pos)

    def set_profile(self, profile) -> None:
        s = next((s for s in getattr(profile, "skills", ()) if s.use == "hide" and s.key), None) if self.cfg.dark_sight else None
        cost = None if s is None else self.registry.get(f"skill.{s.name}.mp")
        self.hide = None if cost is None else (s.name, s.key, int(cost))

    @property
    def active(self) -> bool:
        return self.state in ("way", "hide", "still")

    @property
    def wants_icon(self) -> bool:
        """Dark Sight's icon is to be read now: awaited, or shown when last looked at."""
        return self.hide is not None and (self.state == "hide" or bool(self.icon) or (self.state == "still" and self.places[self.at].kind == "dark"))

    # ---- the clock ------------------------------------------------------------------------------------------------------
    def _clock(self, s) -> None:
        dt = 0.0 if self.t is None else s.t - self.t
        self.t = s.t
        if self.paused:
            self.paused = False
            for k in ("due_t", "again_t", "back_t", "way_t", "still_t", "icon_t", "tag_t"):
                setattr(self, k, (getattr(self, k) or 0.0) + dt)
            self.end_t, self.until = (None if v is None else v + dt for v in (self.end_t, self.until))
            self.hp = self.pots = None
            dt = 0.0
        paid = self.exp is not None and s.exp is not None and s.exp != self.exp
        self.exp = self.exp if s.exp is None else s.exp
        if self.state != "still":
            waits = bool(self.combat.opts) and all(o.data["do"] in ("linger", "wait") for o in self.combat.opts)
            self.bank.run(dt, playing=not waits, paid=paid)
        if any(k in s.downs for k, _ in s.items.get("hp", ())):
            self.key_t = s.t

    # ---- where ------------------------------------------------------------------------------------------------------------
    def _open(self) -> list:
        return [i for i, p in enumerate(self.places) if i not in self.barred and i not in self.left
                and (p.kind != "dark" or self.last or not self.shelter)]

    def _price(self, s) -> None:
        """One place's way a look: the one asked for longest ago - in the air from the floor under us."""
        todo = self._open()
        if not todo or s.place not in ("stand", "air") or not s.seen or s.x is None or s.floor not in self.combat.where.ways.map.floors:
            return                              # (the last: in the air off a rope, no floor known below)
        for i in todo if self.flee_s is not None else (min(todo, key=lambda i: self.secs.get(i, (-INF,))[0]),):
            p = self.places[i]
            at = (p.lo + p.hi) / 2 if p.node < 0 else min(max(s.x, p.lo), p.hi)
            self.secs[i] = (s.t, self.combat.where.ways.to(int(s.floor), float(s.x), p.node, at)[1])

    def _marked(self, p) -> bool:
        """A rope that touches a marked ground: the floor at its top or the one under its foot."""
        w, g = self.combat.where, self.graph
        if p.node >= 0:
            return False
        r = -1 - p.node
        under = int(g.place([g.rope_x[r]], [g.rope_bottom[r]]).node[0])
        return any(n and w.home(n) for n in (int(g.rope_top_node[r]), under))

    def _where(self, s) -> tuple:
        """(is every way's price known, the place's index or None)."""
        todo = self._open()
        if any(s.t - self.secs.get(i, (-INF,))[0] > max(FRESH_S, 1.5 * len(todo) * s.period) for i in todo):
            return False, None
        c = self.cfg
        if self.flee_s is not None:
            can = [(self.secs[i][1] + (c.flee_floor_s if self.places[i].node > 0 else 0.0), i) for i in todo if self.places[i].kind != "dark" and self.secs[i][1] <= self.flee_s]
            return True, min(can)[1] if can else None
        cost = {i: self.secs[i][1] + (c.rest_hop_s if self.places[i].kind == "hop" else 0.0) for i in todo if self.secs[i][1] < INF}
        can = sorted(cost, key=lambda i: (cost[i], i))
        if self.last:
            near = [i for i in can if self.places[i].kind == "safe" and self.secs[i][1] <= c.limit_way_s]
            return True, next(iter(near or [i for i in can if self.places[i].kind == "dark"] or [i for i in can if self.places[i].kind == "hop"]), None)
        pool = [i for i in can if self._marked(self.places[i])] if self.combat.where.home_grounds is not None else []
        near = [i for i in pool or can if cost[i] < c.rest_near_s]
        if near:
            return True, near[1 if self.second and len(near) > 1 else 0]
        return True, can[0] if can and self.late else None

    def height(self, p) -> float:
        """Where in the place we rest: on a rope our feet's height (the module's text), on a floor x."""
        hz = self.hz
        if p.node >= 0:
            m = min(EDGE_PX, (p.hi - p.lo) / 3)
            return hz.between(p.lo + m, p.hi - m) if hz.jitter > 0 else (p.lo + p.hi) / 2
        m = min(FEW_PX, (p.hi - p.lo) / 3)
        lo, hi = p.lo + m, p.hi - m
        own = [p.top + px for px in self.st["top_px"] if lo <= p.top + px <= hi]
        if not own:
            return hz.between(lo, min(hi, lo + 60.0)) if hz.jitter > 0 else lo
        y = own[hz.rng.randrange(len(own))] + hz.between(-FEW_PX, FEW_PX) if hz.jitter > 0 else own[len(own) // 2]
        return min(max(y, lo), hi)

    def ask(self, i: int, pos: float) -> Mover:
        """The way to a position on the place's node (the module's text)."""
        w = self.combat.where
        m = Mover(w.ways, w.model, self.places[i].node, pos, self.hz, still=True, moves=self.combat.moves)
        m.may_pass = self.combat.may_pass       # (past a body over a rope's top: never by a leap for EXP)
        return m

    def title(self, i: int) -> str:
        p = self.places[i]
        return f"{'rope' if p.node < 0 else 'floor'} {p.node} ({p.kind})"

    # ---- the goal -----------------------------------------------------------------------------------------------------------
    def options(self, s) -> list:
        self._clock(s)
        c, self.quiet = self.cfg, False
        if s.view is None or self.combat.where is None:
            return []
        if not self.last and self.limit_t is not None and s.now >= self.limit_t:
            self._limit(s)
        self.tag_t = s.t if s.seen else self.tag_t
        if self.last and self.planned is None and not self.hanging:
            if s.t - self.tag_t >= c.limit_camera_s:
                self._over_now(f"our name tag is not seen for {s.t - self.tag_t:.0f} s")
            elif self.end_t is not None and self.state != "still" and s.t - self.end_t >= c.safe_way_s:
                self._over_now(f"no safe place was reached in {s.t - self.end_t:.0f} s")
        if self.active:
            self._watch(s)
            return [self._row()] if self.active else []
        if self.planned is not None:
            return []
        if self.state == "idle":
            if s.t < self.again_t or not (self.last or self.bank.due):
                return []
            if not self.places and not self.last:
                if not self.told:
                    self.told = True
                    self.events.append("rest: this map has no safe place - no rests on it")
                return []
            self.state, self.due_t, self.left, self.secs = "due", s.t, set(), {}
            self.second = self.hz.jitter > 0 and self.hz.rng.random() >= self.st["cheapest"]
            if not self.last:
                self.events.append(f"rest due: {self.bank.length:.0f} s, {self.bank.play:.0f} s of play since the last one")
        self.late = self.hurry or s.t - self.due_t >= (c.limit_late_s if self.last else c.rest_late_s)
        self._price(s)
        if not s.seen or s.x is None or s.floor_y is None or not (s.place == "stand" or s.place == "air" and self.late):
            return []
        self.quiet = lull(s, c)
        if not (self.quiet and s.t >= self.back_t or self.late):
            return []
        known, i = self._where(s)
        if i is None:
            if known and self.last:
                if s.place == "stand":
                    self._over_now("no place to rest at")
            elif known and self.late:
                self._give_up(s, "no way to any place")
            return []
        self.at = i
        return [self._row()]

    def _row(self) -> Option:
        i = self.at
        return Option(f"rest at {self.title(i)}", 0.0, min(self.secs.get(i, (0.0, 0.0))[1], 60.0), data={"do": "rest", "place": i})

    def urge(self, s) -> tuple:
        """More than any place, shot or buff of this map can be worth (the module's text)."""
        return 4.0 * self.all + 120.0 * s.price + 1.0, self.late or self.active

    def at_yield(self, s) -> bool:
        return not self.active

    def decision_due(self, s) -> bool:
        return not self.active and s.place == "stand"

    def take(self, s, option: Option, acts: list) -> None:
        i = self.at = option.data["place"]
        p = self.places[i]
        self.state, self.tries, self.way_t, self.way_s = "way", 0, s.t, self.secs[i][1]
        self.hang = self.ask(i, self.height(p))
        self.events.append(f"rest{' (the last)' if self.last else ''}: to {self.title(i)} at {'y' if p.node < 0 else 'x'} {self.hang.pos:.0f}, "
                           f"the way {self.way_s:.1f} s{', urgent' if self.late and not self.quiet else ''}")

    def go_on(self, s, acts: list) -> None:
        h = self.hang
        if self.state == "hide" and self.hid["asked"] is None and s.t >= self.hid["next"]:
            self.hid.update(asked=s.now, mp=False, since=None, tries=self.hid["tries"] + 1)
            self.events.append(f"rest: {self.hide[0]}, try {self.hid['tries']}")
            acts.append(Tap("hide", goal=self.name))
        if self.state != "way" or h.status != "run":
            return
        acts.append(Go(h, s, self.name))

    def stop(self, s, acts: list) -> None:
        if self.state != "still" and self.hang is not None:
            acts.append(Halt(self.hang, self.name))
        acts.append(Walk(0, self.name))         # every key of the way comes up
        self.hang = None

    # ---- the way and the rest under way ----------------------------------------------------------------------------------
    def _watch(self, s) -> None:
        c = self.cfg
        if self.state == "still":
            return self._watch_still(s)
        if self.state == "hide":
            return self._watch_hide(s)
        h = self.hang
        for link, what in h.news():
            if not isinstance(link, bool):      # a move of the mover's: a try when it was to end here
                link, what = link.dst == self.places[self.at].node, f"{link.kind} {link.src}>{link.dst} {what}"
            self.tries += link
            self.events.append(f"rest: {what} (at {s.node}, try {self.tries})")
        if h.status == "done":
            if self.places[self.at].kind == "dark":
                self.state, self.mp = "hide", s.mp
                self.hid = {"tries": 0, "asked": None, "mp": False, "since": None, "next": s.t + self.hz.between(0.2, 0.7)}
                return
            return self._still(s)
        if h.status == "failed":
            self.tries += 1
            self.events.append(f"rest: the way failed: {h.reason} (try {self.tries})")
            self.hang = h = self.ask(self.at, h.pos)
        if not h.leavable(s.t, s.place):
            return
        if self.tries >= c.rest_tries or s.t - self.way_t > max(c.rest_way_s, 2.0 * self.way_s):
            self.events.append(f"rest: {self.title(self.at)} not reached after {s.t - self.way_t:.0f} s, {self.tries} tries")
            self._another(s)
        elif s.place == "stand" and s.seen and not self.late and near_box(s):
            self.state, self.back_t = "due", s.t + self.hz.between(*self.stay_s)        # it steps back
            self.events.append("rest: a mob in reach on the way - first the mob")

    def _still(self, s) -> None:
        """The first still look: from here on it counts."""
        self.state, self.still_t = "still", s.t
        self.length = self._wait(s) if self.reason is not None else self.hz.between(*self.cfg.limit_still_s) if self.last else self.bank.length
        self.hp = self.pots = None
        self.icon_t = s.t
        self.events.append(f"rest: still at {self.title(self.at)}, y {0 if s.y is None else s.y:.0f}, after {s.t - self.way_t:.1f} s (foretold "
                           f"{self.way_s:.1f}); for {self.length:.0f} s")

    def _watch_hide(self, s) -> None:
        """Dark Sight: one press, its MP step and its icon (the module's text)."""
        h, (name, _, cost) = self.hid, self.hide
        if s.seen and s.x is not None and not self._in_place(s):
            return self._another(s)
        fall, self.mp = (self.mp - s.mp if self.mp is not None and s.mp is not None else 0), self.mp if s.mp is None else s.mp
        if h["asked"] is None:
            if self.icon and not h["tries"]:
                self._still(s)                  # hidden already
            elif self.icon and s.t >= h["next"]:
                self._give_up(s, f"{name}'s icon stays, with no MP step")       # (one more press would end it)
            elif s.mp is not None and s.mp < cost:
                self._give_up(s, f"MP {s.mp} is under {name}'s {cost}")
            return
        h["mp"] = h["mp"] or cost - self.cfg.mp_recover <= fall <= cost + 1
        went = h["since"] is not None and not self.icon
        h["since"] = (h["since"] or s.t) if self.icon else None
        if h["mp"] and self.icon and s.t - h["since"] >= HELD_S:
            return self._still(s)
        if went or s.now - h["asked"] > HIDE_S:
            self.events.append(f"rest: {name} did not take: " + ("its icon went at once" if went else "no MP step" if not h["mp"] else "no icon"))
            if h["tries"] >= HIDES:
                return self._give_up(s, f"{name} did not take twice")
            h.update(asked=None, mp=False, since=None, next=s.t + self.hz.between(0.3, 0.9))

    def _in_place(self, s) -> bool:
        """Our feet, as seen, are in the place."""
        p = self.places[self.at]
        if p.node < 0:
            return s.place == "rope" and s.node == p.node and p.lo - OUT_PX <= s.y <= p.hi + OUT_PX
        return s.place == "stand" and s.floor == p.node and p.lo - OUT_PX <= s.x <= p.hi + OUT_PX

    def _another(self, s) -> None:
        """This place is left for this rest: another one, or none."""
        self.left.add(self.at)
        self.state = "due"
        if len(self.left) >= self.cfg.rest_places:
            if self.last:
                self._over_now("no place to rest at was reached")
            else:
                self._give_up(s, f"{len(self.left)} places not reached")

    def _give_up(self, s, why: str) -> None:
        if self.last:                           # (Dark Sight did not take: this place is no good, and the hunt must end)
            self.events.append(f"rest: {why}")
            return self._another(s)
        self.state, self.again_t = "idle", s.t + self.cfg.rest_again_s
        self.events.append(f"rest given up: {why}; asked again in {self.cfg.rest_again_s:.0f} s")

    def _hit(self, s) -> bool:
        """The HP fell, or an HP potion's count with no key of ours, or the hunt says a hit hid behind the pet's potion (the module's text)."""
        n = sum(a for _, a in s.items.get("hp", ()) if a is not None) if all(a is not None for _, a in s.items.get("hp", ())) else None
        hp, pots = self.hp, self.pots
        self.hp, self.pots = self.hp if s.hp is None else s.hp, self.pots if n is None else n
        if s.t - self.still_t <= self.cfg.rest_hit_s:
            return False
        return (self.struck > self.still_t + self.cfg.rest_hit_s or hp is not None and s.hp is not None and s.hp < hp
                or pots is not None and n is not None and n < pots and s.t - self.key_t > OURS_S)

    def _watch_still(self, s) -> None:
        p, secs = self.places[self.at], s.t - self.still_t
        if self._hit(s):
            self.barred.add(self.at)
            return self._over(s, "a hit")
        if s.seen and s.x is not None and not self._in_place(s):
            return self._over(s, "our feet left the place")
        if p.kind == "dark":
            self.icon_t = s.t if self.icon else self.icon_t
            if s.t - self.icon_t > UNSEEN_S:
                return self._over(s, "Dark Sight ended")
        if p.node >= 0 and bool((s.mob_seen & s.mob_live & (s.mob_node == p.node)).any()):
            return self._over(s, "a mob on the floor")
        if secs >= self.length:
            self._over(s, "its length")

    def _over(self, s, why: str) -> None:
        secs = s.t - self.still_t
        self.done.append((self.still_t, secs, self.places[self.at], self.hang.pos if self.hang is not None else None, why, self.still_t - self.way_t, self.tries))
        self.events.append(f"rest over after {secs:.1f} s: {why}")
        self.bank.rested(secs)
        if not self.last:
            self.state = "idle"
        elif why == "its length":               # (the body stays its own: no key until the game is gone)
            self._over_now(f"rested {secs:.0f} s", spot=False)
        else:
            self.end_t = None if self.end_t is None else s.t
            self._another(s)

    def _limit(self, s) -> None:
        """The hunt's limit has come: a rest under way is the last one."""
        self.last, self.tag_t = True, s.t
        self.events.append("the hunt's limit: the last rest")
        if self.state == "still":
            self.length = s.t - self.still_t + self.hz.between(*self.cfg.limit_still_s)
        elif not self.active:
            self.state, self.again_t = "idle", -INF

    # ---- the log --------------------------------------------------------------------------------------------------------------
    def context(self, s) -> str:
        return "last" if self.last else "late" if self.late else "lull"

    def terms(self, s) -> dict:
        b, r = self.bank, lambda v: None if v is None or abs(v) == INF else round(v, 2)     # noqa: E731
        return {"state": self.state, "have": r(b.have), "need": r(b.need), "length": r(b.length), "share": r(b.share * b.L), "play": r(b.play),
                "late": self.late, "at": self.title(self.at) if self.active else None, "tries": self.tries,
                "secs": r(s.t - (self.still_t if self.state == "still" else self.way_t)) if self.active else None, "last": self.last,
                **({} if self.reason is None else {"reason": self.reason})}

