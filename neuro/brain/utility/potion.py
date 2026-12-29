"""The Potion goal (PLAN-utility.md B8): a BACKGROUND goal - it never takes the body, its tap is played beside
whatever the foreground goal does. One instance for HP and one for MP (`potion.hp`, `potion.mp`): each has its own
line, its own wait and its own row in the decision log.

THE LINE. At each EPISODE a line is drawn from the user's own shares at their presses of that potion (the style
file: for HP the presses above the critical line). Under the line the urge is positive and grows as the value
falls; the goal fires (tiers.py: G > 0), the tap goes out, and the episode ends with the potion's HUD step - then a
new line is drawn. The line is a SHARE of the HP / MP max the HUD shows, on any character (the user, 2026-12-10,
question 12: "stay with percent range").
THE CRITICAL LINE: under it the potion is URGENT (the Motor plays the tap at once, the hand's rules aside).
  HP: 0.28 of the HP (config Utility.hp_critical - the user, 2026-11-29: "0.28, but dial also").
  MP: under one cast of the profile's attack skill (the fact `skill.<name>.mp`: 8 on one character, 16 on another).
THE DIAL (B11): the drawn line acts above the critical one and moves with the likeness dial L:
  line = critical + L x (the draw - critical) - L = 1: the user's own distribution; L = 0: the critical line itself.
THE WAIT. After our key went down its HUD step is awaited `potion_step_s` (0.6 s) + one frame period; a rise of the
value in that time is the step. None: one more press after a gap drawn from the style (`again_s`), and so on while
the need lasts. A tap asked for whose key never went down within `potion_down_s` (the hand refused it, the focus
was lost) is asked again. A key-down of one of our potion keys that this goal did not ask for is taken as its own
press (open loop: the user's keys are ours).
WHICH KEY: one option for each item of that use in the profile that has a count left (the hotkey reader; a count
not read is not "none left"), its habit the user's share of presses on the first, second ... item - so tier 2's
choice rule picks among them at the user's ratio. No item left: no option, and `gone` says so (the brain stops when
the need is critical: B12).
THE LAST ONE (`Stock`; PLAN-utility step 5b): the brain's reasons to end the hunt ask whether no potion of a use is left. Seen with some in this hunt and now
with none on any of its keys, that must hold for config `gone_s` of the hotkey reader's own exact reads: a count misread for a moment, or a covered bar, is no
reason. A hunt begun with none has seen none: it is told so at once, and the brain ends it only once the HP was read under the critical line, the MP as good for a few
casts only, for as long.
Its option earns no EXP and costs the body no time: its score is its urge = the urge's price (value.Rho.price) x
the style's `urge_s` x how far under the line the value is, as a share of the line.
"""
from .tiers import Goal, Option, Tap

VALUE = {"hp": ("hp", "hp_max"), "mp": ("mp", "mp_max")}


class Stock:
    """Is no potion of a use left (the module's text, THE LAST ONE)."""

    def __init__(self, use: str, keys, hold_s: float):
        self.use, self.keys, self.hold_s = use, tuple(keys), hold_s
        self.had = False                # some were seen in this hunt
        self.row, self.since = None, None

    def none(self, s, slots) -> bool:
        """`slots`: the tracker's (us.Us.state's `slots`)."""
        row = s.items.get(self.use, ())
        if row != self.row:
            self.row = row
            self.had = self.had or any(n for _, n in row)
            self.since = None if any(n is None or n > 0 for _, n in row) else s.t if self.since is None else self.since
        if self.since is None:
            return False
        return not self.had or min(((slots.get(k) or {}).get("seen_t", s.t) for k in self.keys), default=s.t) - self.since >= self.hold_s


class Potion(Goal):
    background = True

    def __init__(self, use: str, style, cfg, hz, likeness: float | None = None):
        self.use, self.name = use, f"potion.{use}"
        self.style, self.cfg, self.hz = style, cfg, hz
        self.likeness = style.likeness if likeness is None else likeness
        self.asked = 0                  # taps asked for
        self.presses = 0                # presses made (the one on its way included)
        self.steps = 0                  # HUD steps seen after a press
        self.state = "ok"               # ok / need / wait (for our key, then for its step) / again (the gap)
        self.prev = None                # the value on the tick before
        self.key = None                 # the key of the press on its way (the profile's: read off the Situation)
        self.hushed = False             # a safe end's wait (rest.py): no key goes down, this one's neither
        self.tap = None                 # ... its intent (the Door puts the Motor's handle on it)
        self.events: list = []          # what happened, for the hunt's log (drained by it: Utility.events)
        self.new_episode()

    # ---- the line ---------------------------------------------------------------------------------------------
    def new_episode(self) -> None:
        """A new line is drawn (its place in the user's distribution; the median with humanizing off), and nothing
        is waited for."""
        self.u = self.hz.rng.random() if self.hz.jitter > 0 else 0.5
        self.drawn = self.style.quantile(self.use, self.u)      # the user's share at that place (once an episode)
        self.asked_t = self.down_t = self.again_t = None

    def critical(self, s) -> float | None:
        """The critical line as a share of the max (None: not known)."""
        if self.use == "hp":
            return self.cfg.hp_critical
        cast = getattr(s.f, "cast_mp", None)
        return cast / s.mp_max if cast and s.mp_max else None

    def line(self, s) -> float:
        crit = self.critical(s) or 0.0
        return crit + self.likeness * max(0.0, self.drawn - crit)

    def _read(self, s) -> tuple:
        """(the share now, the line, the critical line, urgent) - (None, ...) while the HUD is not read."""
        a, b = VALUE[self.use]
        val, mx = getattr(s, a), getattr(s, b)
        if val is None or not mx:
            return None, None, None, False
        crit = self.critical(s)
        share = val / mx
        return share, self.line(s), crit, crit is not None and share < crit

    def left(self, s) -> list:
        """[(n, left)] of the profile's items of this use that may still hold one (left None: not read)."""
        return [(n, left) for n, (_, left) in enumerate(s.items.get(self.use, ())) if left is None or left > 0]

    def gone(self, s) -> bool:
        """No potion of this use is left on any key (or the profile binds none)."""
        return not self.left(s)

    # ---- the goal ---------------------------------------------------------------------------------------------
    def options(self, s) -> list:
        share, line, _, urgent = self._read(s)
        if share is None or self.hushed:
            return []
        val = getattr(s, VALUE[self.use][0])
        items = s.items.get(self.use, ())
        if self.asked_t is not None and self.down_t is None:        # our tap: has its key gone down?
            d = s.downs.get(self.key)
            if d is not None and d >= self.asked_t:
                self.down_t = d
            elif s.t - self.asked_t > self.cfg.potion_down_s and not self._on_its_way():    # it never did: ask again
                self.presses -= 1
                self.asked_t = None
                self.events.append(f"{self.use.upper()} potion: its key never went down")
        elif self.asked_t is None:                                  # a press of one of our keys nobody asked for
            for key, _ in items:
                if key in s.downs:
                    self.key, self.asked_t, self.down_t, self.again_t = key, s.downs[key], s.downs[key], None
                    self.presses += 1
                    self.events.append(f"{self.use.upper()} potion: a press nobody asked for")
                    break
        if self.down_t is not None:                                 # waiting for the potion's step
            by = self.down_t + self.cfg.potion_step_s + s.period
            if self.prev is not None and val > self.prev and s.t > self.down_t:
                self.steps += 1
                self.events.append(f"{self.use.upper()} potion: its step, +{val - self.prev} "
                                   f"{s.t - self.down_t:.2f} s after the key")
                self.new_episode()
                share, line, _, urgent = self._read(s)
            elif self.again_t is None and s.t > by:
                self.again_t = by + self.hz.between(*self.style.potion["again_s"])
        self.prev = val
        need = urgent or share < line
        if self.asked_t is not None and (self.again_t is None or s.t < self.again_t):
            self.state = "again" if self.again_t is not None else "wait"
            return []
        self.state = "need" if need else "ok"
        if not need:
            return []
        return [Option(f"{self.use} {n + 1}", habit=self.style.key_habit(self.use, n), data=n)
                for n, _ in self.left(s)]

    def urge(self, s) -> tuple:
        share, line, _, urgent = self._read(s)
        if share is None or not (urgent or share < line):
            return 0.0, False
        depth = min(1.0, max(0.0, (line - share) / line)) if line > 0 else 1.0
        return s.price * self.style.potion["urge_s"] * max(depth, 1e-6), urgent

    def take(self, s, option: Option, acts: list) -> None:
        n = option.data
        self.key = s.items[self.use][n][0]
        self.asked_t, self.down_t, self.again_t = s.t, None, None
        self.asked += 1
        self.presses += 1
        self.state = "wait"
        self.tap = Tap(self.use, n, self._read(s)[3], self.name)
        acts.append(self.tap)

    def _on_its_way(self) -> bool:
        """The Motor holds our tap for its place in the hand (in a flight: PLAN-motor E4) and has not played it yet."""
        h = getattr(self.tap, "handle", None)
        return h is not None and not h.refused and not h.cancelled and not h.done

    def context(self, s) -> str:
        return f"{len(s.items.get(self.use, ()))} keys"

    def terms(self, s) -> dict:
        share, line, crit, _ = self._read(s)
        left = [x for _, x in s.items.get(self.use, ())]
        r = lambda v: None if v is None else round(v, 4)      # noqa: E731
        return {"share": r(share), "line": r(line), "critical": r(crit), "state": self.state,
                "left": None if any(x is None for x in left) else sum(left)}
