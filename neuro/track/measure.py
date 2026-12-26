"""The dynamic values measured live (PLAN-tracker.md design 9, step 6; docs/state_model.md section 6): our walk,
climb and jump from our own motion, what a potion gives from the HUD's steps, each mob kind's speed against the
files', hits per kill. NOT the swing length: since step 6b it is the rule's (the weapon's attack speed from the
files, track/facts.py `us.swing_s` / `us.stance_ms`), checked once on a held-key recording
(tools/perc/track/replay_swing.py); the gaps between casts are still kept here (`gaps`), for the tools only. Every estimate goes into the facts registry
(track/facts.py `measured`: the rule's number stays beside it) once it has enough cases, and again when it moved by
more than 1 % - each time a `fact` event. The reference: tools/model/self_measure.py and PLAN-tracker measurements
4 and 6; graded on a capture by tools/perc/track/replay_facts.py.

SINCE PLAN-motor M1b (E7: the character as a variable) OUR WALK, CLIMB, AIR TIME AND APEX ARE CALCULATED from the
character file (track/facts.py `motion`), never replaced by a measurement. What this module sees of them is kept
BESIDE the calculated fact (`us.walk_seen`, `us.climb_seen`, `us.air_seen`, `us.jump_apex`); seen more than OFF
(3 %) from the calculated value = ONE LOG LINE naming the fact (`lines`, `log`: the profile lacks an item or a
buff - a buff cast before we looked shows so), no new value. When a calculated value moves (a buff began or ended)
what was seen under the old one is dropped. THE PATH'S TWO LAGS are the run's own facts, measured here (E7, 2):
`us.takeoff_lag_s` (a jump key-down made standing with no swing running -> the first air frame) and `us.cast_lag_s`
(the attack skill's key-down -> its MP step, from events.py's `cast` events: `cast_seen`), each config's start value
until 5 cases, then the median of the newest LAG_KEEP - a frame's age is in them.

`SelfMeasure.update(t, us, keys)` per frame: `us` = track/us.Us after its own update (our place, the keys held,
the HUD's numbers), `keys` = our key events since the last frame. It needs our keys: live they arrive with
the Motor (`--motor new`, PLAN-motor M1: perception/perceiver.py `_ours`).
  walk     |dx| / dt over WINDOW_S while we stand on ONE node, seen on every frame, with exactly one walk key
           held throughout. The value = the TOP PLATEAU: the median of the windows at least PLATEAU x their 90th
           percentile (a window that holds a start, a stop or a swing is slower and is left out by that).
  climb    |dy| / dt over WINDOW_S on a rope with up or down held throughout; the plateau alike.
  jump     from a jump key-down while standing to the next stand at the take-off height (a level hop): the apex
           above the take-off (the median), the sideways speed (the plateau), the air time (the take-off = between
           the last standing frame and the first air frame, the landing alike; the mean near the median). The
           tracker's place rule shows a landing a frame late (PLAN-motor part 9): the air time reads 0.012-0.020 s
           long at 60 frames a second, so its 3 % line is not reliable until that is settled (`stand_step`).
  casts    a CAST = a skill key's key-down with no swing running, confirmed by the MP step of that skill's cost
           (PLAN-tracker measurement 6); `gaps` = the gaps between two casts' key-downs of the attack skill (not a
           fact). Step 5's `cast` events replace this module's own cast finder (`on_cast`).
  potions  the largest step of HP (an `hp` item) or MP (`mp`) POTION_S after the item key's key-down; the value
           = the most frequent one.
`MobSpeed.update(t, mobs)` per frame with the tracker's mob records: per kind the median speed over WINDOW_S of
seen frames in a move (fly) pose on one node, against the files' rule -> `mob.<id>.speed_x`.
`Hits`: casts a kill by kind and skill, from step 5's events (`mob_hit` / `mob_died` by us): a window of the newest
kills (PLAN-utility 2b-1c; config `Events.hits_*`).
"""
import math
from collections import Counter, deque

import numpy as np

from .graph import PLACES

STAND, ROPE = PLACES.index("stand"), PLACES.index("rope")
WINDOW_S = 0.25                 # one speed sample (tools/model/self_measure.py: 15 frames at 60 a second)
PLATEAU = 0.9                   # the plateau: samples at least this x their 90th percentile
KEEP = 2000                     # samples kept per value (the newest: a value that changes is followed)
MIN_N = {"walk": 20, "climb": 10, "jump": 5, "potion": 3, "mob": 100, "lag": 5}
MOVED = 0.01                    # a new estimate is a fact when it differs from the last by more than this share
OFF = 0.03                      # PLAN-motor M1b: seen this far from its CALCULATED fact = a log line naming the fact
SETTLE_S = 1.0                  # after a calculated value moved (a buff began or ended) nothing is sampled this long
TAKEOFF_MAX_S = 0.20            # a jump press whose first air frame comes later took off nothing by itself (it fell
                                # inside a swing): no case of the lag (seen: 0.02-0.09 s + a frame's age)
LAG_MOVED_S = 0.004             # a lag is a new fact when its median moved by more than this
LAG_KEEP = 200                  # ... over the newest cases
AIR_BAND_S = 0.04               # the air time = the mean of the cases this near their median (frame steps average out)
MOVED_MOB = 0.03                # ... a mob kind's speed factor (its median wanders 1.98-2.02 on 30 windows)
CAST_STEP_S = 0.30              # the MP step shows at most this long after the cast's key-down (seen 0.04-0.26)
BUSY = 0.995                    # x the rule's shortest swing stance (the prototype's BUSY: 0.84 of a stab's 0.844 s)
SWING_GAP_MAX = 1.3             # a longer gap between two casts is a pause, not a swing
POTION_S = (0.25, 0.75)         # a potion's step after its key-down (seen 0.46-0.51 s)
LEVEL_HOP = 3.0                 # px: landed at the take-off height
HOP_MIN = 20.0                  # px: an apex under this is not a jump
HOP_MAX_S = 1.5


def plateau(v) -> float | None:
    """The top plateau of speed samples: the median of those at least PLATEAU x the 90th percentile."""
    if not len(v):
        return None
    a = np.asarray(v, float)
    return float(np.median(a[a >= PLATEAU * np.percentile(a, 90)]))


class _Value:
    """One measured value: its samples, the estimate, and the registry's fact kept in step with it."""

    def __init__(self, facts, name, unit, how, min_n, est=plateau, nd=1, moved=MOVED, moved_abs=0.0, keep=KEEP):
        self.facts, self.name, self.unit, self.how, self.min_n, self.est, self.nd = facts, name, unit, how, min_n, est, nd
        self.moved, self.moved_abs = moved, moved_abs
        self.v = deque(maxlen=keep)
        self.n = 0
        self.last = None

    def add(self, x, t):
        self.v.append(x)
        self.n += 1
        if self.n < self.min_n or (self.n % 5 and self.last is not None):
            return
        e = self.est(self.v)
        if e is None:
            return
        e = round(e, self.nd)
        if self.last is None or abs(e - self.last) > max(self.moved * abs(self.last), self.moved_abs):
            self.last = e
            self.facts.measured(self.name, e, f"measured live: {self.how}", t, self.n, self.unit)

    def value(self):
        e = self.est(self.v)
        return None if e is None else round(e, self.nd)

    def shift(self, d, t):
        """Every case less `d` (`SelfMeasure.clock_moved`); the fact follows once it is off by what makes a new one."""
        self.v = deque((x - d for x in self.v), maxlen=self.v.maxlen)
        if self.last is None:
            return
        e = round(self.est(self.v), self.nd)
        if abs(e - self.last) > max(self.moved * abs(self.last), self.moved_abs):
            self.last = e
            self.facts.measured(self.name, e, f"measured live: {self.how}", t, self.n, self.unit)


class _Seen(_Value):
    """A value measured BESIDE the fact calculated for it (`against`: PLAN-motor E7 - calculated from the character
    file, never replaced by a measurement). The estimate is its own fact (`us.walk_seen` ...); once it leaves the
    calculated value by more than OFF, `say` is called - once for one calculated value. When the calculated value
    moves (a buff began or ended) what was seen under the old one is dropped, and nothing is sampled for SETTLE_S."""

    def __init__(self, facts, name, unit, how, min_n, against, say, est=plateau, nd=1):
        super().__init__(facts, name, unit, how, min_n, est, nd)
        self.against, self.say = against, say
        self.calc = facts.get(against)
        self.hold = None
        self.said = None

    def add(self, x, t):
        calc = self.facts.get(self.against)
        if calc != self.calc:
            self.calc, self.hold, self.n, self.last = calc, t + SETTLE_S, 0, None
            self.v.clear()
            return
        if self.hold is not None and t < self.hold:
            return
        super().add(x, t)
        if self.last is None or not calc or self.said == calc:
            return
        off = self.last / calc - 1
        if abs(off) > OFF:
            self.said = calc
            self.say(self.against, calc, self.last, self.n, off, t, self.unit)


def _median(v):
    return float(np.median(np.asarray(v, float))) if len(v) else None


def _band_mean(v):
    """The mean of the cases within AIR_BAND_S of their median: times read off frames come in frame steps."""
    if not len(v):
        return None
    a = np.asarray(v, float)
    return float(a[np.abs(a - np.median(a)) <= AIR_BAND_S].mean())


def _mode(v):
    return float(Counter(v).most_common(1)[0][0]) if len(v) else None


class SelfMeasure:
    def __init__(self, facts, profile, skills: dict | None = None, log=None):
        """`facts`: track/facts.Facts; `profile`: neuro/profile.Profile (the keys: jump, the skills, the
        items); `skills`: assets/mcw/skills.json (None: read) - each skill's MP cost at the profile's level;
        `log`: called with each line of the 3 % check (`lines` keeps them too)."""
        if skills is None:
            from ..gamedata import load_skills
            skills = load_skills()
        self.facts, self.profile, self.log = facts, profile, log
        self.lines = []                                 # the 3 % check's lines: {t, name, calc, seen, n, off, line}
        V = lambda *a, **k: _Value(facts, *a, **k)      # noqa: E731
        S = lambda *a, **k: _Seen(facts, *a, say=self._say, **k)    # noqa: E731
        self.walk = S("us.walk_seen", "px/s", f"the top plateau of {WINDOW_S} s windows, one walk key held on one "
                      "node (track/measure.py)", MIN_N["walk"], "us.walk_speed")
        self.climb = S("us.climb_seen", "px/s", f"the top plateau of {WINDOW_S} s windows on a rope, up / down held "
                       "(track/measure.py)", MIN_N["climb"], "us.climb_speed")
        self.apex = S("us.jump_apex", "px", "the median apex of level hops (track/measure.py)", MIN_N["jump"],
                      "us.apex_px", est=_median)
        self.air = S("us.air_seen", "s", "level hops, the last standing frame's and the first air frame's midpoint to "
                     "the landing's: the mean near the median (track/measure.py)", MIN_N["jump"], "us.air_s",
                     est=_band_mean, nd=3)
        self.jump_vx = V("us.jump_vx", "px/s", "the top plateau of level hops' sideways speed (track/measure.py)",
                         MIN_N["jump"])
        # the path's two lags (PLAN-motor E7, 2): the run's own, a frame's age in them
        self.takeoff = V("us.takeoff_lag_s", "s", "the median from a jump key-down made standing with no swing running "
                         "to the first air frame (track/measure.py)", MIN_N["lag"], _median, 3,
                         moved_abs=LAG_MOVED_S, keep=LAG_KEEP)
        self.cast_lag = V("us.cast_lag_s", "s", "the median from the attack skill's key-down to its MP step "
                          "(events.py's casts by a key-down; track/measure.py)", MIN_N["lag"], _median, 3,
                          moved_abs=LAG_MOVED_S, keep=LAG_KEEP)
        self._busy_until = -1e9                         # a cast's swing runs until then (events.py's `cast`)
        roles = profile.roles()
        self.jump_key = roles.get("jump")
        self.attack_key = roles.get("attack")
        self.cost = {}                                  # skill key -> its MP cost at the profile's level
        for s in profile.skills:
            d = profile.skill_data(s.name, skills) if s.key else None
            row = None if d is None or s.level is None else d["levels"].get(str(s.level))
            if row and row.get("mpCon"):
                self.cost[s.key] = int(row["mpCon"])
        self.items = {i.key: i for i in profile.items if i.use in ("hp", "mp")}
        self.potion = {k: V(f"item.{k}.gives", "points", f"the most frequent {i.use.upper()} step "
                            f"{POTION_S[0]}-{POTION_S[1]} s after the key (track/measure.py)", MIN_N["potion"], _mode, 0)
                       for k, i in self.items.items()}
        rule = facts.get("us.swing_min_s")
        self.busy = BUSY * rule if rule else None       # a key-down this soon after an attack cast is inside its swing
        self._attack_t = None                           # the last attack cast's key-down
        self.gaps = []                                  # (gap, sure) between two attack casts: for the tools, no fact
        self.swing_sure = []                            # the gaps between two casts of ONE key-down each
        self.casts = []                                 # (key-down t, key) of the casts found, for the tool
        self._run = None                                # walk: (t0, x0, node, key)
        self._crun = None                               # climb: (t0, y0, x0, key)
        self._hop = None                                # a jump under way: [the key-down, x0, y0, min y, the last
                                                        # standing frame's t, no swing ran at the key-down, the first
                                                        # air frame's t, the last air frame's t]
        self._downs = {}                                # skill key -> its recent key-down times
        self._last_cast = {}                            # skill key -> its last cast's key-down
        self._prev = (0.0, 0.0, 0.0, False)             # the last frame's (t, x, y, we stood and were seen)
        self._waiting = []                              # potions: (t of the key-down, key)
        self._hp = self._mp = None
        self._steps = deque(maxlen=64)                  # (t, stat, the step)

    # ------------------------------------------------------------------ the 3 % check, the casts of events.py
    def _say(self, name, calc, seen, n, off, t, unit):
        line = (f"fact check: {name} is calculated {calc} {unit}, seen {seen} (n {n}, {off:+.1%}: over "
                f"{OFF:.0%}) - the profile lacks an item or a buff; the calculated value stays")
        self.lines.append({"t": t, "name": name, "calc": calc, "seen": seen, "n": n, "off": round(off, 4), "line": line})
        if self.log is not None:
            self.log(line)

    def cast_seen(self, t: float, t_mp: float, key: str, how: str, until: float | None = None) -> None:
        """A `cast` event of track/events.py: its key-down t (the swing's start), its MP step t_mp, how it was
        confirmed, `until` = its swing's end. The attack skill's casts confirmed by their own key-down and the
        client's own MP step (how "key") are the cases of `us.cast_lag_s`; a jump press before `until` is no case
        of `us.takeoff_lag_s`."""
        if until is not None:
            self._busy_until = max(self._busy_until, until)
        if key == self.attack_key and how == "key":
            self.cast_lag.add(t_mp - t, t_mp)

    def clock_moved(self, d: float, t: float) -> None:
        """The frames' times handed on are `d` s earlier from now on (the capture card's lateness L grew by d:
        card/lateness.py). The two lags are measured from a key's own time to such a frame's: their cases move with it,
        so what L now holds is not counted in them a second time (PLAN-card-hunt C5b)."""
        self.takeoff.shift(d, t)
        self.cast_lag.shift(d, t)

    # ------------------------------------------------------------------ casts (until step 5's `cast` events)
    def on_cast(self, t: float, key: str, sure: bool = True) -> None:
        """A cast of the skill on `key` whose key-down was at t (`sure`: that key-down is known exactly)."""
        last = self._last_cast.get(key)
        self._last_cast[key] = (t, sure)
        self.casts.append((t, key))
        if key != self.attack_key:
            return
        self._attack_t = t
        if last is not None and t - last[0] <= SWING_GAP_MAX:
            if sure and last[1]:
                self.swing_sure.append(t - last[0])
            if self.busy is not None or (sure and last[1]):
                self.gaps.append(t - last[0])

    def _mp_step(self, t, d):
        """An MP step of exactly a skill's cost = a cast of it. Its key-down (the prototype's rule, proto_events.py
        `casts`, without its server-echo cases): that key's first key-down in the CAST_STEP_S before the step
        that is not inside the swing of the attack cast before it - `busy` = BUSY x the RULE's shortest swing
        stance (a stab: 0.844 s for a polearm), so the measured swing length cannot come out under the rule's by
        more than that slack. A weapon with no rule (a claw): the key's first key-down in the window, sure only
        when it is the one key-down there. `swing_sure` keeps the gaps between two such one-key-down casts: the
        swing length with nothing taken from the rule."""
        if d >= 0:
            return
        for key, cost in self.cost.items():
            if cost != -d:
                continue
            c = [x for x in self._downs.get(key, ()) if t - CAST_STEP_S <= x <= t]
            if self.busy is not None and self._attack_t is not None:
                free = [x for x in c if x >= self._attack_t + self.busy]
                if c and not free:
                    return                              # every key-down inside that swing: the server's echo
                c2 = free
            else:
                c2 = c
            if c2:
                self.on_cast(c2[0], key, len(c) == 1)
                self._downs[key].clear()
                return

    # ------------------------------------------------------------------ one frame
    def update(self, t: float, us, keys=()) -> None:
        p, ok = us.place, us.seen and getattr(us, "exact", True)     # (a place some px off is not measured from)
        for k in keys or ():
            if not k["down"]:
                continue
            kt = k.get("t", t)
            if k["key"] in self.cost:
                self._downs.setdefault(k["key"], deque(maxlen=16)).append(kt)
            if k["key"] in self.items:
                self._waiting.append((kt, k["key"]))
            if k["key"] != self.jump_key:
                continue
            free = kt >= self._busy_until
            if self._prev[3]:                           # the key came after the last frame: we stood on that one
                self._hop = [kt, self._prev[1], self._prev[2], self._prev[2], None, free, None, None]
            elif p is not None and p.x is not None and p.place == STAND and ok:
                self._hop = [kt, p.x, p.y, p.y, None, free, None, None]
        for stat, now in (("hp", us.hp), ("mp", us.mp)):
            was = self._hp if stat == "hp" else self._mp
            if now is not None:
                if was is not None and now[0] != was:
                    self._steps.append((t, stat, now[0] - was))
                    if stat == "mp":
                        self._mp_step(t, now[0] - was)
                if stat == "hp":
                    self._hp = now[0]
                else:
                    self._mp = now[0]
        while self._waiting and t - self._waiting[0][0] > POTION_S[1]:
            t0, key = self._waiting.pop(0)
            use = self.items[key].use
            got = [d for ts, st, d in self._steps if st == use and d > 0 and POTION_S[0] <= ts - t0 <= POTION_S[1]]
            if got:
                self.potion[key].add(max(got), t)
        if p is None or p.x is None:
            self._prev = (t, self._prev[1], self._prev[2], False)
            return
        held = us.held
        # walk
        key = "left" if "left" in held else "right"
        one = ("left" in held) != ("right" in held)
        r = self._run
        if ok and one and p.place == STAND and r is not None and r[2] == p.node and r[3] == key:
            if t - r[0] >= WINDOW_S:
                self.walk.add(abs(p.x - r[1]) / (t - r[0]), t)
                self._run = (t, p.x, p.node, key)
        else:
            self._run = (t, p.x, p.node, key) if ok and one and p.place == STAND else None
        # climb
        ckey = "up" if "up" in held else "down"
        cone = ("up" in held) != ("down" in held)
        c = self._crun
        if ok and cone and p.place == ROPE and c is not None and c[3] == ckey and abs(p.x - c[2]) <= 1:
            if t - c[0] >= WINDOW_S:
                self.climb.add(abs(p.y - c[1]) / (t - c[0]), t)
                self._crun = (t, p.y, p.x, ckey)
        else:
            self._crun = (t, p.y, p.x, ckey) if ok and cone and p.place == ROPE else None
        # jump
        h = self._hop
        if h is not None:
            if not ok or t - h[0] > HOP_MAX_S or p.place == ROPE:
                self._hop = None
            elif p.place != STAND:
                if h[4] is None:                        # the first frame in the air: the take-off was the frame before
                    h[4] = self._prev[0]
                    h[1] = self._prev[1]
                    h[6] = t
                    if h[5] and t - h[0] <= TAKEOFF_MAX_S:
                        self.takeoff.add(t - h[0], t)
                h[3] = min(h[3], p.y)
                h[7] = t
            elif h[4] is not None:                      # landed
                up = h[2] - h[3]
                if up >= HOP_MIN and abs(p.y - h[2]) <= LEVEL_HOP:
                    self.apex.add(up, t)
                    self.air.add((h[7] + t) / 2 - (h[4] + h[6]) / 2, t)
                    if t - h[4] > 0.2:
                        self.jump_vx.add(abs(p.x - h[1]) / (t - h[4]), t)
                self._hop = None
        self._prev = (t, p.x, p.y, ok and p.place == STAND)

    def report(self) -> dict:
        out = {v.name: (v.value(), v.n) for v in (self.walk, self.climb, self.apex, self.air, self.jump_vx,
                                                    self.takeoff, self.cast_lag)}
        out.update({v.name: (v.value(), v.n) for v in self.potion.values()})
        return out


class MobSpeed:
    """Each kind's speed as seen against the files' rule. `kinds`: track/kinds.kinds() of the map."""

    def __init__(self, facts, kinds: dict):
        self.facts, self.kinds = facts, kinds
        self.val = {i: _Value(facts, f"mob.{i}.speed_x", "x the files' speed", f"the median speed over {WINDOW_S} s "
                              "in a move pose / the files' rule (track/measure.py)", MIN_N["mob"], _median, 2,
                              MOVED_MOB)
                    for i in kinds}
        self._run = {}                                  # mob id -> (t0, x0, y0, node, the last t)

    def sample(self, t: float, mid: int, kind: int, x: float, y: float, pose: str, node=None) -> None:
        """One seen mob on one frame."""
        k = self.kinds.get(kind)
        if k is None:
            return
        moving = pose.rsplit("_", 1)[0] == ("fly" if k.fly else "move")
        r = self._run.get(mid)
        if not moving or r is None or r[3] != node or t - r[4] > 0.05:
            self._run[mid] = (t, x, y, node, t) if moving else None
            return
        if t - r[0] >= WINDOW_S:
            d = abs(x - r[1]) if not k.fly else float(np.hypot(x - r[1], y - r[2]))
            self.val[kind].add(d / (t - r[0]) / k.v_file, t)
            self._run[mid] = (t, x, y, node, t)
        else:
            self._run[mid] = (*r[:4], t)

    def update(self, t: float, mobs) -> None:
        """Per frame with the tracker's records (track/state.Mob)."""
        for m in mobs:
            if m.seen and m.confirmed:
                self.sample(t, m.id, m.kind, m.x, m.y, m.pose, m.node if m.place == "stand" else None)

    def report(self) -> dict:
        return {i: (v.value(), v.n) for i, v in self.val.items() if v.n}


def casts_a_kill(counts, rank: int, window: int) -> float:
    """THE PUBLISHED CASTS A KILL of a window of kills (their counts, newest last; PLAN-utility 2b-1c): the
    `rank`-th smallest of the newest `window`; with fewer kills the same place in proportion. Above the middle: one
    or two odd high kills in nine are ignored, a kind split between two counts publishes the higher one once three
    of nine took it (planning one cast too few leaves a mob alive)."""
    w = sorted(list(counts)[-window:])
    return float(w[max(0, math.ceil(rank / window * len(w) - 1e-9) - 1)])


class Hits:
    """Casts a kill by mob kind and skill, from the events (`on_hit` / `on_died`: a mob_hit / mob_died BY US of
    PLAN-tracker step 5). The unit is OUR CASTS: events.py makes every witness of one cast (Lucky Seven's two stars)
    one blow (PLAN-utility 2b-1c (a): Hits' count = the casts on the mob for 1,558 of 1,559 kills). The fact
    `hits.<kind>.<skill>` = `casts_a_kill` over the newest kills of the mobs we killed with that skill alone, seen
    from their first hit: published from the config's `hits_first`-th kill, again on every kill. The windows of a
    skill are cleared - the fact back to None, the style's table the fallback - when the character file's level of
    that skill or its weapon changes. No full-HP filter: the kills begun on a mob already hurt are 1-4 % (config
    `hits_hurt_filter`)."""

    def __init__(self, facts, cfg=None):
        if cfg is None:
            from ..config import Events
            cfg = Events()
        self.facts, self.cfg = facts, cfg
        self.open = {}                                  # mob id -> [kind, {skill: hits}]
        self.kills = {}                                 # (kind, skill) -> Counter of hits
        self.win = {}                                   # (kind, skill) -> the newest kills' counts
        self._watched = set()

    def on_hit(self, t: float, mid: int, kind: int, skill: str) -> None:
        h = self.open.setdefault(mid, [kind, Counter()])
        h[1][skill] += 1

    def on_died(self, t: float, mid: int, kind: int, skill: str | None = None) -> None:
        """The mob died; `skill`: the killing blow's, when the death itself is the first sign of that hit."""
        h = self.open.pop(mid, [kind, Counter()])
        if skill is not None:
            h[1][skill] += 1
        if len(h[1]) != 1:
            return
        (sk, n), = h[1].items()
        self.kills.setdefault((kind, sk), Counter())[n] += 1
        self._watch(sk)
        w = self.win.setdefault((kind, sk), deque(maxlen=self.cfg.hits_window))
        w.append(n)
        if len(w) >= self.cfg.hits_first:
            self.facts.measured(f"hits.{kind}.{sk}", casts_a_kill(w, self.cfg.hits_rank, self.cfg.hits_window),
                                f"measured live: the {self.cfg.hits_rank}th smallest casts of the newest "
                                f"{self.cfg.hits_window} mobs killed with that skill alone (track/measure.py)", t,
                                len(w), "casts a kill")

    def _watch(self, skill: str) -> None:
        if skill in self._watched:
            return
        self._watched.add(skill)
        self.facts.watch({f"profile.skill.{skill}.level", "profile.weapon"}, lambda *_: self._clear(skill))

    def _clear(self, skill: str) -> None:
        """The character file's level of `skill` or its weapon changed: what was counted under the old is dropped."""
        for kind, sk in list(self.win):
            if sk == skill:
                del self.win[(kind, sk)]
                self.facts.measured(f"hits.{kind}.{sk}", None, "measured live: cleared - the skill's level or the "
                                    "weapon changed in the character file (track/measure.py)", unit="casts a kill")

    def gone(self, mid: int) -> None:
        self.open.pop(mid, None)

    def report(self) -> dict:
        return {k: dict(sorted(c.items())) for k, c in self.kills.items()}
