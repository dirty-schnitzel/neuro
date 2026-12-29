"""Between the utility brain and the Motor, for a live hunt (hunt_utility.py, card/hunt.py) and for the simulator (sim/players/brain.py), which must load nothing of what a live hunt
needs: no capture, no keyboard, no perception. The classes are hunt_utility.py's, moved word for word; it still gives them out under their names.

THE DOOR (`Door`). The brain names roles, never keys, and what the hand does, never a skill: every intent goes to
the Motor's gestures (`motor.play`, PLAN-motor E4; the Motor is built with the HANDS' style - config Motor.style, else
Utility.hands - the profile's roles and the facts registry, as `motor-check` builds it):
    Tap(role, n, urgent)      -> play(Tap(role)): a potion beside the body - in a flight at its own place, urgent at once
    Play(what, side, ...)     -> play(JumpShot / BackShot / GroundShot / HeldShot / Jump / Turn), anchor ("free", None)
                                 for a run, ("answer", ...) with `answers` (its moment was seen coming), ("change", ...) with `change` (at the end of our own walk); a jump-shot's spans (`off`, `lead`) and a jump's (`lead`) go with it
    TakeBack(play)            -> cancel(its handle), while none of its keys has gone out
    Cast(role, gap)           -> play(BuffCast(role)): a buff's own key; the taps left at its HUD step are dropped (`see`)
    Walk(side)                -> hold({the side's walk key}) or hold(nothing)
    Go(way, s), Halt(way)     -> one look of the way (brain/utility/mover.py) with the Motor by role (`Hands`); the way is left
    Keep(play) / LetGo(play)  -> keep(handle) / let_go(handle): the hold goes on one more cast / ends now
The handle goes back on the intent (the goal reads: refused, and until when its attack key is planned down).
`Door.see`: the brain's part of E4 - the first air frame after a standing one confirms a take-off, an MP fall of the
skill's cost a cast; the Motor's expectations nobody saw are counted in the log. `Expected` gives the Situation the
Motor's swing and air on the run's clock. With no hands' style file the hunt does not start."""
import math

from ..brain.utility.tiers import Cast, Go, Halt, Keep, LetGo, Play, TakeBack, Tap, Walk
from ..facing import SIDES, UNSURE
from ..motor import gestures as G

SIDE = {-1: "left", 1: "right"}


class Expected:
    """The Motor's expectations on the RUN's clock, for the Situation (brain/utility/situation.py): until when a
    swing runs and we are in the air, as the keys PLANNED give it (PLAN-motor E4)."""

    def __init__(self, motor):
        self.m = motor

    @property
    def swing_until(self) -> float:
        return self.m.expect.swing_until - self.m.t0

    @property
    def air_until(self) -> float:
        return self.m.expect.air_until - self.m.t0

    @property
    def facing(self) -> int:
        """The side we will face once every walk key PLANNED has gone down (-1 / +1; 0: none planned yet) - the
        tracker's belief follows the keys already sent, a tick or two behind a gesture just handed over."""
        return {"left": -1, "right": 1}.get(self.m.expect.facing(float("inf")), 0)

    @property
    def unsure(self) -> int:
        """Once every walk key planned has gone down we cannot be sure of our side (neuro/facing.py, NOT SURE): the side of the key that was down alone last (-1 / +1); 0: we are sure."""
        return SIDES.get(self.m.expect.leans(), 1) if self.m.expect.facing(float("inf")) == UNSURE else 0

    @property
    def pending(self) -> list:
        """Our key events the Motor sent after the frame handed on (its `tick(t)` keeps them for the next tick): through
        the card, L of them - the Situation's walk belief up to now (PLAN-card-hunt C5; read only when L > 0)."""
        return list(self.m.sent_events)

    @property
    def walking(self) -> int:
        """The side of a walk key the Motor has PLANNED and not yet let go - down now or still to go down, its
        key-up not yet due (-1 / +1; 0: none): a turn tap or a gesture's own walk key handed over, whether or not it
        has been sent (the Situation's `drift`: a jump made meanwhile can travel)."""
        m = self.m
        with m.lock:
            now = m.clock()
            for side, role in ((-1, "left"), (1, "right")):
                if any(e[1] > now for e in m.plan.get(m.roles.get(role, role), ())):
                    return side
        return 0


class Hands:
    """The Motor for the mover (brain/utility/mover.py): keys by role, every time on the run's clock as the key's "sent" time."""

    def __init__(self, motor):
        self.m, self.off = motor, motor.t0 - motor._lag

    def now(self) -> float:
        """The time a key pressed now is sent at."""
        return self.m.clock() - self.off

    def hold(self, roles, at: float | None = None) -> None:
        self.m.hold({self.m.roles.get(r, r) for r in roles}, None if at is None else at + self.off)

    def planned(self) -> list:
        return self.m.planned()

    def draft(self, intent, key: float):
        """A gesture whose jump key goes down at `key`."""
        return self.m.draft(intent, ("at", key + self.off))

    def keys_of(self, handle) -> list:
        return self.m.keys_of(handle)

    def when(self, handle) -> float:
        return handle.t - self.off

    def commit(self, handle, air: float) -> None:
        self.m.commit(handle, air)

    def drop(self, handle) -> None:
        self.m.drop(handle)

    def cancel(self, handle) -> None:
        self.m.cancel(handle)

    def begun(self, handle) -> bool:
        """Has a key of it gone out?"""
        return self.m.begun(handle)


class Door:
    """The brain's intents -> the Motor's verbs, and - the brain's part of PLAN-motor E4 - what perception saw of
    the Motor's expectations handed back to it (`see`). `roles`: the profile's role -> key (motor/gestures.roles_of)."""

    def __init__(self, motor, style, hz, cfg=None, graph=None):
        self.motor, self.style, self.hz, self.cfg, self.graph = motor, style, hz, cfg, graph
        self.refused = 0
        self.confirmed = {"takeoff": 0, "cast": 0}
        self.missed = 0                         # the Motor's expectations unseen in their window, counted
        self.lines: list = []
        self.last_play = None                   # the last body gesture handed to the Motor
        self.last_buff = None                   # the last buff's cast, until its step is seen
        self.late_actions = 0                   # ... and those: a buff's action goes on longer than believed
        self.late_landings = 0                  # gestures taken back: we were still in the air at the landing expected
        self._place = self._place_t = self._mp = None

    def _until(self, play) -> None:
        u = self.motor.attack_until(play.handle)
        play.key_until = None if u is None else u - self.motor.t0

    def do(self, acts, s) -> None:
        m = self.motor
        for a in acts:
            if isinstance(a, Tap):
                role = a.role if a.n == 0 else f"{a.role}:{a.n + 1}"
                if m.lib is None:               # the Motor's shell (no gestures): the old verb
                    if not m.tap(s.items[a.role][a.n][0], self.hz.between(*self.style.potion["hold_s"])):
                        self.refused += 1
                    continue
                if m.busy(role):                # a press of that key is on its way or down
                    self.refused += 1
                    continue
                a.handle = m.play(G.Tap(role, urgent=a.urgent))
                self.refused += bool(a.handle.refused)
            elif isinstance(a, Play):
                side = SIDE[a.side]
                intent = (G.Turn(side) if a.what == "turn"
                          else G.JumpShot(side, a.moving, off=a.off, lead=a.lead, gap=a.gap) if a.what == "jump_shot"
                          else G.BackShot(side, a.off) if a.what == "back_shot"
                          else G.Jump(side, a.moving, lead=a.lead) if a.what == "jump"
                          else G.GroundShot(side) if a.what == "ground_shot" else G.HeldShot(side, a.casts, False))
                a.handle = m.play(intent, ("change", a.ref + m.t0 - m._lag, *a.change) if a.change else ("answer", None if a.ref is None else a.ref + m.t0, a.answers) if a.answers else
                                  ("free", None) if a.anchor == "free" else None)
                self.last_play = a
                if a.handle.refused:
                    self.refused += 1
                    self.lines.append(f"REFUSED {a.what} {side}: {a.handle.why}")
                else:
                    self._until(a)
                    a.first, a.act = a.handle.first - m.t0, a.handle.t - m.t0
            elif isinstance(a, TakeBack):
                if a.play.handle is not None and not m.begun(a.play.handle):
                    m.cancel(a.play.handle)
            elif isinstance(a, Cast):
                a.handle = m.play(G.BuffCast(a.role), None if a.gap is None else ("free", a.gap))
                self.last_buff = a
                if a.handle.refused:
                    self.refused += 1
                    self.lines.append(f"REFUSED {a.role}: {a.handle.why}")
            elif isinstance(a, Walk):
                m.hold({SIDE[a.side]} if a.side else set())
            elif isinstance(a, Go):
                a.way.step(a.s, Hands(m))
            elif isinstance(a, Halt):
                a.way.stop(Hands(m))
            elif isinstance(a, Keep):
                a.ok = a.play is not None and a.play.handle is not None and m.keep(a.play.handle, a.more)
                if a.ok:
                    self._until(a.play)
            elif isinstance(a, LetGo):
                if a.play is not None and a.play.handle is not None and m.let_go(a.play.handle):
                    self._until(a.play)

    def _air(self, s) -> float | None:
        """This jump's own air time when the floor under its landing is lower or higher than under its take-off (a
        moving jump on a slope: the jump's curve - the registry's take-off speed and gravity - down to that
        height, where that air time itself lands us: a longer flight down a slope carries us on to a lower floor, a
        shorter one up it stops short of the higher - 2b-2's offline pass, item `early`); None: level, or not known
        - the Motor's `us.air_s` stands."""
        g, f = self.graph, s.f
        if g is None or not (f.jump_speed and f.gravity and f.air_s) or abs(s.vx) < 20.0 or s.floor_y is None:
            return None
        air, drop = f.air_s, None
        for _ in range(6):                      # (a fixed point: 2-3 rounds to the millisecond on the map's slopes)
            y1 = float(g.surface_y([int(s.floor)], [s.x + s.vx * air])[0])
            disc = f.jump_speed ** 2 + 2.0 * f.gravity * (y1 - s.floor_y)
            if y1 != y1 or disc <= 0:           # past the floor's end, or above the curve: the last air time stands
                break
            drop, was = y1 - s.floor_y, air     # (+: the landing is lower)
            air = (f.jump_speed + math.sqrt(disc)) / f.gravity
            if abs(air - was) < 5e-4:
                break
        if drop is None or abs(drop) < 3.0:
            return None
        return air

    def _acted(self, b) -> None:
        """(in `see`: A BUFF'S ACTION BY THE TAP THE GAME TOOK)"""
        m, h = self.motor, None if self.last_play is None else self.last_play.handle
        first = min((e[0] for e in b.handle.presses), default=math.inf) if b.handle is not None else math.inf
        secs, at = m._fact(f"skill.{b.role.split(':', 1)[-1]}.action_s", 0.0), b.taken + m.t0 - m._lag
        if at <= first + 0.001:                 # it was the first one: as believed
            return
        if h is not None and h.presses and not (h.refused or h.cancelled) and not m.begun(h) and h.first < at + secs:
            m.cancel(h)
            self.late_actions += 1
        m.acted(b.taken, secs)

    def see(self, s) -> None:
        """A take-off (the first air frame after a standing one) and a cast's MP step (a fall of the skill's cost, the
        registry's) confirm the Motor's expectations; the unseen ones are counted - never a retry (E4)."""
        m = self.motor
        if m.lib is None:
            return
        b = self.last_buff
        if b is not None and b.over:            # its HUD step: the taps still to come are dropped
            m.cancel(b.handle)
            self.last_buff = None
            if b.taken is not None:             # A BUFF'S ACTION BY THE TAP THE GAME TOOK (buff.py): ends it later than believed, what was handed over for the end believed is
                self._acted(b)                  # taken back while none of its keys is out, as at a late landing below; the brain plans again
        if s.seen:
            m.expect.rope = s.place == "rope"
            if self._place == "stand" and s.place == "air" and s.t - self._place_t < 0.2:
                self.confirmed["takeoff"] += m.confirm("takeoff", s.t, self._air(s)) is not None
            self._place, self._place_t = s.place, s.t
            # A LANDING WHERE AND WHEN THE JUMP SAID (B12; E4): still in the air at the moment the Motor expected us
            # down (a landing lower on a slope, a knock-back) -> the body gesture placed on that landing is taken
            # back while none of its keys has gone out; the brain plans again once we stand (a `watched` one it looks after itself)
            p = self.last_play
            h = None if p is None else p.handle
            if (s.place == "air" and h is not None and p.anchor == "free" and not p.watched and not (h.refused or h.cancelled)
                    and s.t >= m.expect.air_until - m.t0 and h.presses
                    and min(e[0] for e in h.presses) > m.clock()):
                m.cancel(h)
                self.late_landings += 1
        if s.mp is not None:
            cost, less = s.f.cast_mp, (self.cfg.mp_recover if self.cfg is not None else 0)
            if self._mp is not None and cost and cost - less <= self._mp - s.mp - s.mp_buff <= cost + 1:
                self.confirmed["cast"] += m.confirm("cast", s.t) is not None
            self._mp = s.mp
        self.missed = len(m.missed)
