"""The two tiers (PLAN-utility.md B4, B5) and the decision log (B13). Both are computed on every tick; a change is
acted on only at a yield point.

TIER 1: WHICH GOAL. Every goal offers its options now, each with a gain in EXP and a time; an option's net value
V = gain - rho x time (value.py). The goal's score
        G(g) = max over its options of V  +  urge_g(Situation)                                      [EXP]
where the urge says what EXP does not show (HP is low, a buff ran out), in the same unit. A goal with no option
has no score.
  FOREGROUND goals own the body, one at a time. The active goal `a` stays unless another goal g has
  G(g) > G(a) + margin  AND  a's action is at a yield point  AND  a has been active for its minimum stay.
  An URGENT urge skips the margin and the stay - never the yield point. While a change is due and `a` is not at its
  yield point yet, `a` chooses nothing more: its action in hand ends, then the other goal has the body (Combat hands
  its next shot over before the body is free, so a run of shots alone never comes to a yield point). The margin
  (seconds, turned into EXP by rho) and the stay are drawn anew at every change, from the style's ranges: two close goals do not alternate.
  A goal left with no option is left at its next yield point, with no margin and no stay; with no goal that has an
  option nothing is active.
  BACKGROUND goals act beside the foreground one with a spare finger (Potion): each fires when its G > 0.

TIER 2: WHICH ACTION. At a decision point of a goal (the active one's `decision_due`; a background goal's firing)
every option o gets
        u(o) = V(o) / tau  +  L x kappa x log habit(o | context)
and one is chosen: the highest with humanizing off; with it on, drawn in proportion to exp(u) (the multinomial
choice model). tau = how many EXP of difference matter, kappa = the habit's weight (both the style's, per goal),
L = the likeness dial, habit = the user's share of that option in that context (1: none known). The goal then
acts on it (`take`): it adds INTENTS to the tick's list - what to do, by role, never a key - which the hunt loop
hands to the Motor. An action that takes many looks (Combat's way to a place) goes on in `go_on`, called for the active goal
on every tick after its choice.

THE DECISION LOG, one dict a tick (`Tiers.log` -> ticks.jsonl "timings.u"): t; fg = the active goal; rho; goals =
{name: G, V, urge, urgent, best = its best option, terms = the goal's own numbers}; choices = [goal, context,
options (name, gain, secs, V, habit, u, p), chosen, target = the chosen option's mob id] for every choice made on
this tick; options = THE ROWS of the goal that asks for them (`Goal.rows`: Combat) on every tick, a choice or not:
name, target, gain, secs, V, habit, u, p and the goal's own numbers of an option (Combat's shots: side, turn, gain0 =
the gain before the touch penalty, touch = the mobs it counts, kind_habit and side_habit = the habit's two parts, blows = the casts a kill of the target's kind) -
on a tick with no choice u and p mean "if it chose now", and nothing is drawn for them; fired = the background
goals that acted; acts = the intents; ms = what the brain cost (set by the brain).
"""
import math
from dataclasses import dataclass, field

from . import value


@dataclass
class Option:
    """One concrete action a goal offers now."""
    name: str
    gain: float = 0.0               # EXP it earns
    secs: float = 0.0               # the body's time it costs
    habit: float = 1.0              # the user's share of it in this context (1: no habit known)
    data: object = None             # the goal's own (what to do when it is taken)
    V: float = 0.0                  # its net value, set by tier 1
    u: float = 0.0                  # its utility and its chance in the last choice it was in, set by tier 2
    p: float | None = None


@dataclass
class Tap:
    """An intent: one press of the key of the profile's `n`-th item of use `role`, beside whatever the body does.
    `urgent`: at once, the hand's rules aside (PLAN-motor E4). The Door fills `handle` (the Motor's: the press is on
    its way until it is `done`)."""
    role: str
    n: int = 0
    urgent: bool = False
    goal: str = ""
    handle: object = field(default=None, compare=False, repr=False)

    def as_dict(self) -> dict:
        return {"act": "tap", "role": self.role, "n": self.n, "urgent": self.urgent, "goal": self.goal}


@dataclass
class Play:
    """An intent: one BODY gesture of the Motor (PLAN-motor E4), by what the hand does with a role - never a key, never
    a skill's name (B16). `what`: "jump_shot" (the chord: the jump role, the attack role a moment later), "back_shot"
    (the chord with the walk role away from `side` down at the jump and `side`'s pressed in the air), "ground_shot"
    (the attack role alone), "held_shot" (the attack role kept down through `casts` casts), "jump" (the jump role with
    no shot), "turn" (a tap of the side's walk key). `side`: -1 left / +1 right; `moving`: the side's walk key stays down through the jump;
    `anchor`: "free" = placed on the body's free moment + the player's gap (a run keeps its rhythm), None = now + a
    reaction; `off`, `lead`: the spans, s, a jump-shot's draw must fit - the attack key after the jump key, the turn tap's
    walk key before it (PLAN-damage D3; None: any of the player's; four numbers: and its up after it) - a moving jump's `lead`: its own walk key's (D4);
    `gap`: the gap after the free moment (anchor "free") a moving jump-shot's draw must fit near the floor's end
    (PLAN-utility 2b-2, Combat's `_gap`); `answers`: SEEN COMING (PLAN-movement MV-4f) - timed by one of the player's own
    answers, s, from the moment the `anchor` names: "turn" = the body's free one, "top" = the exit at a rope's top, at `ref`
    (the run's clock; None: the body's free moment); `change`: our walk to the other side ends at `ref` (the anchor "step_end"), and the
    shot's own keys follow it as in one recorded moment of the player's, s: its walk key after so long, its attack key, for how
    long that walk key is down (Combat, THE END OF A STEP). The Door fills `handle` (the Motor's: refused / casts / done),
    `key_until` (until when its attack key is planned down, the run's clock) and, that clock too, `first` and `act`
    (when its first key and its jump or attack key go down)."""
    what: str
    side: int = 0
    moving: bool = False
    anchor: str | None = None
    casts: int = 1
    goal: str = ""
    handle: object = None
    key_until: float | None = None
    off: tuple | None = None
    lead: tuple | None = None
    gap: tuple | None = None
    answers: tuple | None = None
    change: tuple | None = None
    ref: float | None = None
    first: float | None = None
    act: float | None = None
    since: float | None = None      # (the anchor "step_end") since when the brain has seen this shot on offer, for the log and the runs' readers
    watched: bool = False           # the brain itself takes it back when it is no longer right (Combat's `_recheck`), a late landing too

    def as_dict(self) -> dict:
        d = {"act": self.what, "side": self.side, "moving": self.moving, "anchor": self.anchor, "casts": self.casts,
             "goal": self.goal}
        for k in ("off", "lead", "gap"):
            if getattr(self, k) is not None:
                d[k] = [round(float(x), 4) for x in getattr(self, k)]
        return d


@dataclass
class TakeBack:
    """An intent: the shot `play` (or the pet's food, a Tap), handed over ahead of its moment, is not made after all (what it was chosen for has changed): none
    of its keys has gone out, and none goes."""
    play: Play
    why: str = ""
    goal: str = ""

    def as_dict(self) -> dict:
        return {"act": "take_back", "why": self.why, "goal": self.goal}


@dataclass
class Cast:
    """An intent: a cast of a buff - its own role's key (`buff:<skill>`) tapped until the cast's HUD step, at most as often
    as the player's own instance was. `gap`: s after the body is free (the anchor "free"); None = after a reaction. The
    Door fills `handle`; the goal sets `over` when the step is seen: the taps still to come are dropped; and `taken`, the key-down of the tap the game took (the state's clock;
    None: not told, the Motor's own belief - the first tap - stands)."""
    role: str
    gap: float | None = None
    goal: str = ""
    over: bool = False
    taken: float | None = None
    handle: object = field(default=None, compare=False, repr=False)

    def as_dict(self) -> dict:
        return {"act": "buff", "role": self.role, "gap": None if self.gap is None else round(self.gap, 4), "goal": self.goal}


@dataclass
class Walk:
    """An intent: the walk key to keep down (`side` -1 / +1), or none (0) - it replaces the last one."""
    side: int = 0
    goal: str = ""

    def as_dict(self) -> dict:
        return {"act": "walk", "side": self.side, "goal": self.goal}


@dataclass
class Keep:
    """An intent: the hold goes on - the attack key of the shot `play` stays down through `more` more casts."""
    play: Play
    more: int = 1
    goal: str = ""
    ok: bool | None = None

    def as_dict(self) -> dict:
        return {"act": "keep", "more": self.more, "goal": self.goal}


@dataclass
class LetGo:
    """An intent: the hold ends - the attack key of the shot `play` comes up now."""
    play: Play
    goal: str = ""

    def as_dict(self) -> dict:
        return {"act": "let_go", "goal": self.goal}


@dataclass
class Go:
    """An intent: one look of the way under way (mover.Mover) - the Door steps it with the Motor's gestures by role; `s`: this tick's Situation."""
    way: object
    s: object
    goal: str = ""

    def as_dict(self) -> dict:
        return {"act": "go", "to": self.way.node, "x": round(self.way.x, 1), "move": self.way.move, "goal": self.goal}


@dataclass
class Halt:
    """An intent: the way under way is left - a gesture of it that has pressed nothing yet is taken back; its held keys are the next intent's."""
    way: object
    goal: str = ""

    def as_dict(self) -> dict:
        return {"act": "halt", "goal": self.goal}


class Goal:
    """What a goal gives the tiers. `background`: acts beside the foreground goal."""
    name = ""
    background = False
    rows = None                     # the numbers of `Option.data` its rows in the log carry; None: no rows

    def options(self, s) -> list:
        """Its options now, each with its gain, time and habit ([]: nothing to do)."""
        return []

    def urge(self, s) -> tuple:
        """(what it adds to its best option's value, EXP; urgent)."""
        return 0.0, False

    def at_yield(self, s) -> bool:
        """Its action can be left now: not in the air, not in a swing."""
        return True

    def decision_due(self, s) -> bool:
        """Tier 2 chooses now: its last action ended, or it yields and something changed."""
        return True

    def take(self, s, option: Option, acts: list) -> None:
        """Act on the chosen option: its intents into `acts`."""

    def go_on(self, s, acts: list) -> None:
        """What the foreground goal does on every tick, after its choice if one was due (an action that takes many looks)."""

    def stop(self, s, acts: list) -> None:
        """Another goal takes the body."""

    def context(self, s) -> str:
        """The situation its habits are read by (the log names it)."""
        return ""

    def terms(self, s) -> dict:
        """Its own numbers behind this tick's score, for the log."""
        return {}


def option_rows(options, keys, tau: float, kappa: float, L: float) -> list:
    """The log's rows of a goal's options now (the module's text): the choice rule's own u and p, nothing drawn and
    nothing set on the options."""
    if not options:
        return []
    u = utilities(options, tau, kappa, L)
    top = max(u)
    e = [math.exp(x - top) for x in u]
    tot = sum(e)
    out = []
    for o, x, w in zip(options, u, e):
        d = o.data if isinstance(o.data, dict) else {}
        at = d.get("target")
        r = {"name": o.name, "target": None if at is None else int(at), "gain": round(o.gain, 3),
             "secs": round(o.secs, 3), "V": round(o.V, 3), "habit": round(o.habit, 4), "u": round(x, 4),
             "p": round(w / tot, 4)}
        for k in keys:
            if k in d:
                v = d[k]
                r[k] = round(v, 4) if isinstance(v, float) else v
        out.append(r)
    return out


def utilities(options, tau: float, kappa: float, L: float) -> list:
    """u(o) of each option; `o.V` is set."""
    w = L * kappa
    return [o.V / tau + (w * math.log(max(o.habit, 1e-9)) if w else 0.0) for o in options]


def choose(options, tau: float, kappa: float, L: float, hz) -> Option:
    """Tier 2's choice rule over a goal's options (their `u` and `p` are set). Humanizing off: the highest u (the
    first of equals); on: drawn in proportion to exp(u)."""
    u = utilities(options, tau, kappa, L)
    top = max(u)
    e = [math.exp(x - top) for x in u]
    tot = sum(e)
    for o, x, w in zip(options, u, e):
        o.u, o.p = x, w / tot
    if hz.jitter <= 0 or len(options) == 1:
        return options[u.index(top)]
    r = hz.rng.random() * tot
    for o, w in zip(options, e):
        r -= w
        if r < 0:
            return o
    return options[-1]


class Tiers:
    def __init__(self, goals, style, hz, likeness: float | None = None):
        self.goals, self.style, self.hz = list(goals), style, hz
        self.likeness = style.likeness if likeness is None else likeness
        self.fg = [g for g in self.goals if not g.background]
        self.bg = [g for g in self.goals if g.background]
        self.by_name = {g.name: g for g in self.goals}
        self.active = None                      # the foreground goal's name
        self.since = None                       # ... active since
        self.margin_s = self.stay_s = 0.0       # drawn at the last change
        self.changes = 0
        self.log = {}

    def _draw(self, t):
        self.since = t
        self.margin_s = self.hz.between(*self.style.margin_s)
        self.stay_s = self.hz.between(*self.style.stay_s)

    def _decide(self, g, s, opts, acts, choices):
        o = choose(opts, self.style.tau(g.name, s.rho), self.style.kappa(g.name), self.likeness, self.hz)
        at = o.data.get("target") if isinstance(o.data, dict) else None
        choices.append({"goal": g.name, "context": g.context(s),
                        "options": [{"name": x.name, "gain": round(x.gain, 3), "secs": round(x.secs, 3),
                                     "V": round(x.V, 3), "habit": round(x.habit, 4), "u": round(x.u, 4),
                                     "p": None if x.p is None else round(x.p, 4)} for x in opts],
                        "chosen": o.name,       # ... and the mob it is at, when the goal's option names one
                        "target": None if at is None else int(at)})
        g.take(s, o, acts)

    def step(self, s) -> list:
        """One tick -> the intents. `self.log` = this tick's decision log."""
        rho = s.rho
        G, opts, urgent, rows = {}, {}, {}, {}
        for g in self.goals:
            oo = opts[g.name] = g.options(s)
            for o in oo:
                o.V = value.net(o.gain, o.secs, rho)
            urge, urgent[g.name] = g.urge(s)
            best = max(oo, key=lambda o: o.V) if oo else None
            G[g.name] = None if best is None else best.V + urge
            rows[g.name] = {"G": None if best is None else round(G[g.name], 3),
                            "V": None if best is None else round(best.V, 3), "urge": round(urge, 3),
                            "urgent": bool(urgent[g.name]), "best": None if best is None else best.name,
                            "terms": g.terms(s)}
        acts, choices, fired = [], [], []
        # ---- tier 1, the foreground goal: commitment at yield points
        a = self.by_name.get(self.active)
        cands = [g for g in self.fg if G[g.name] is not None]
        best = max(cands, key=lambda g: G[g.name]) if cands else None
        new = a
        if a is None or G[a.name] is None:
            new = best
        elif best is not None and best is not a:
            lead = G[best.name] - G[a.name]
            if urgent[best.name]:
                ok = lead > 0
            else:
                ok = lead > self.margin_s * rho and s.t - self.since >= self.stay_s
            if ok:
                new = best
        due = new is not a and a is not None and not a.at_yield(s)     # a change that waits for a's yield point
        if new is not a and not due:
            if a is not None:
                a.stop(s, acts)
            self.active = None if new is None else new.name
            self.changes += 1
            self._draw(s.t)
            a = new
        # ---- tier 2, the active goal's action
        if a is not None and not due and opts[a.name] and a.decision_due(s):
            self._decide(a, s, opts[a.name], acts, choices)
        if a is not None:
            a.go_on(s, acts)
        # ---- the background goals: each fires when its G is over 0
        for g in self.bg:
            if G[g.name] is not None and G[g.name] > 0:
                fired.append(g.name)
                self._decide(g, s, opts[g.name], acts, choices)
        shown = next((g for g in self.goals if g.rows is not None), None)
        table = [] if shown is None else option_rows(opts[shown.name], shown.rows, self.style.tau(shown.name, rho),
                                                     self.style.kappa(shown.name), self.likeness)
        self.log = {"t": round(s.t, 4), "fg": self.active, "rho": round(rho, 4), "goals": rows, "choices": choices,
                    "options": table, "fired": fired, "acts": [x.as_dict() for x in acts], "ms": None}
        return acts
