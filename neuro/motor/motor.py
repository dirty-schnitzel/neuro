"""The Motor (PLAN-motor.md E1, E4): the brain's one door to the keys. Step M1: its shell - the KeyDriver's verbs
(runtime/keys.py) on the key clock (clock.py), so brain v2, `goto` and the movement skills run on it unchanged.
The gestures, the anchors and the hand rules are step M2's.

    motor.hold({"right", "up"})        the SET of keys to keep down (replaces the last set)
    motor.tap("space", 0.13)           a press of ~0.13 s (varied), returns at once
    motor.tap("z", 0.09, after=0.1)    ... starting ~0.1 s from now
    motor.busy(key), motor.cancel_taps(key), motor.held(), motor.release_all(), motor.want, motor.sent, motor.lost_focus
    motor.tick(t)                      once a tick of the hunt loop: see below

What a verb does is decided when it is called: each key event gets its due time there and goes to the clock, which
writes it at that time (the KeyDriver decided in its thread's `pump`, which woke on Windows' 15.6 ms timer). The
timing rules are the KeyDriver's (config `Humanize`): a new key goes down after a short random reaction pause, a
dropped one comes up after its own small pause, so two keys changed together never change at the same instant;
every tap's length is varied; taps of one key never overlap - the next goes down a varied gap after the last one's
key-up; a tap of a held key, or of a key that has a tap waiting, is refused; a key held while its tap is down stays
down. (One difference: a tap still waiting when its key is asked held is dropped - the KeyDriver played it after
the hold ended.)

`tick(t)`, once a tick, `t` = the frame's time on the run's clock:
- THE DEAD-MAN's first link: when the last tick was over `deadman_s` ago, everything is released first (the loop
  hung; behind the board its own dead-man has let go already). Counted in `hung`: whoever believes a key of ours still
  down has to look there (the utility brain's hunt: runtime/hunt_utility.py).
- the focus guard (the clock asks it before every send too): not focused, or the link lost -> every key up. It may be
  over by the next tick (the card's frames late, the focus gone for a moment): counted in `dropped`, to be looked at as `hung` is.
- THE BOARD ASKED AGAIN (leonardo.py: no answer for a while, so everything was let go of): whoever asks the guard next - the clock before
  each key it writes, `tick` - finds `link.doubts` changed and lets go of all this side believes down or planned, once, also when
  the board is sure again by then (`_may`); counted in `dropped`.
- THE HEARTBEAT of the board (`link.beat()`, at most every `beat_s`): while the Motor has keys to send the link's
  own free-running heartbeat is off (`link.own_beat`), so a hunt loop that hangs stops feeding the board, which
  lets go of every key 1 s later - as when the bot dies or the cable is out. `release_all` gives the heartbeat
  back to the link (nothing of ours is down: a pause, the time between two hunts); the next verb or tick takes it.
- what the clock wrote since the last tick -> `keys.jsonl` (the recorder's format: `t`, `key`, `down`, `"inj":
  true` = the bot's own key, `late` in ms when the write was `late_s` or more after its due time) and -> the
  return value: our key events up to `t`, for the tracker (track/us.py, measure.py, events.py).
  "Sent" (`t`) = the write + `link_ms` behind a board (PLAN-motor measurement 5: 5.3 ms at the median, the poll's
  phase is not known per key), on the run's clock (`t0`).

THE CARD'S LATENESS (PLAN-motor M4b; `lateness`, 0 = the host): on the second PC the game is seen through a capture
card, and a frame's time handed on - to `tick`, `confirm`, the perceiver - is its arrival - `lateness` (L, measured by
the run's own jumps: runtime/motor_check.py's part `late`), so a key and its effect stand to each other as on the host.
Two things here count it back: an open expectation is given up only L after its window's end (the frame that confirms
it arrives L later), and the tick's own time is counted from the frame's arrival (`t` + L), so nothing of L is taken
off a reaction (decision D2). Due times, anchors, the hand rules and the clock are untouched.

THE GESTURES (step M2; with a style - `Motor(style=library.Library, roles=gestures.roles_of(profile), facts=...)`;
without one the Motor is the shell above, unchanged):

    h = motor.play(JumpShot("right", moving=True), anchor=("free", None))   # -> a Handle: refused / cancelled / done
    motor.cancel(h)                    its key-downs not yet sent are dropped; a key already down comes up as planned
    motor.keep(h, more=1)              a shot's attack key that is down stays down through `more` more casts (the
    motor.let_go(h)                    brain's hold, decided at each swing's end: PLAN-utility B6) / comes up now
    motor.expect                       what follows from the keys planned: swing_until, air_until, free_at, facing(t)
    motor.confirm("takeoff", t)        perception saw it (the first air frame, a cast's MP step) at the run time t
    motor.missed                       the expectations whose window passed unseen: events for the brain, no retry

- An intent names ROLES (gestures.py); the key comes from the profile. The times come from one draw of the library
  (library.py: a whole recorded instance of the wanted context and attack-speed tier, smoothed, carried by the tempo).
- A jump-shot may name SPANS its draw must fit (`JumpShot.off`, `.lead`, `.gap`, `BackShot.off`: gestures.py): one of
  the library's instances inside them; a turning tap whose own lead is outside is taken from an instance inside. So is
  the walk key's lead of a moving `Jump` (`Jump.lead`), and the gap after the free moment when the instance's own is
  not of this context (`.gap`).
- ANCHORS. `anchor=None`: now + a reaction delay (the style's, with half a frame period and the tick's own time
  taken off, never under 0.02 s). `("free", gap)`: the body's free moment - `expect.free_at`, the later of the
  swing's end (the cast's key-down + `us.swing_s`) and the landing (the jump's key-down + `us.takeoff_lag_s` +
  `us.air_s`, corrected by `confirm("takeoff")`) - + `gap`, drawn from the style when None (the instance's own gap
  after a shot, or after a jump with no shot); `("landing", gap)` and `("swing_end", gap)` name one of the two. So a
  run keeps the user's rhythm - the swing + their gap - with no landing waited for, on any character (E7). A body
  gesture asked while the body is busy is placed the same way. No jump key-down is ever due before `free_at`, no
  attack key-down of a new shot before `swing_until`.
- AN ANSWER TO WHAT WAS SEEN COMING (PLAN-movement MV-4f). `("answer", ref, answers)`: a shot timed from a moment that was known
  before it came - `ref` on the Motor's clock, None: `expect.free_at` - by one of the player's own answers (s, sorted: that moment ->
  the attack key). No key of it goes down before that moment, nor before now. An answer too fast for that is DRAWN AGAIN, with a
  gesture anew, never clipped (so is a gesture whose own turn comes too late for its throw: config `turn_step_s`); after twenty such pairs the draw is among the answers the last gesture can still give (`_answer`);
  with none left it is a reaction like any other.
- THE END OF OUR OWN WALK (the clearing loop's round 2). `("change", ref, change, whole, hold)`: a shot to the other side than the walk key that is down, handed over before that walk's end `ref` (the
  Motor's clock), by ONE recorded moment of the player's own (the brain draws it and foretells the shot by it): the key that is down comes up at `ref`, the shot's own walk key goes down `change` s
  later (under 0: before it, both down for a moment), the attack key `whole` s after `ref`. `hold`: that walk key is a tap so long; a `moving` shot keeps it down. The chord and the holds are a drawn instance's; one
  whose jump key would come before either walk key's change is drawn again, after twenty the gesture is refused. Taken back (`cancel`) before a key of it went out, the old key stays down.
- THE TURN BEFORE THE THROW (config `turn_alone`; docs/game_rules.md A5). The game looks at the walk keys once in 30 ms, so a throw flies to the new side for certain only when that side's key has
  been down alone for that long, outside a swing. A shot of any kind that has to turn us goes out only when its keys - with those already down or planned, and the swing that runs -
  give that (`turn_s`: the step + `turn_wire_s`; `_short`). A gesture that does not is DRAWN ANEW, whole, never clipped (a backward shot among the instances that turn in time); one whose arrow is down
  already, or that the old arrow's planned key-up keeps from turning us, waits until it has been; after twenty draws a tap that began in the swing waits for its end, and any other is refused (the plan and
  the held set stay as they were): a later attack key than the span asked would be a throw from
  another height, at another mob than the brain foretold, so the span is the brain's to widen (combat.py: it asks none its own tap cannot give). A shot at the end of our own walk is refused at once: its times are one recorded moment, not drawn here.
  NOT COVERED: a knock-back, which may drop an arrow the game was sent; the side kept on a rope as in a swing (seen once: docs/game_rules.md A5), so an arrow alone only there counts here; a held attack key's
  next cast after the arrow changed (never seen; the turn is taken to count from the swing's end).
- THE WALK KEY'S OWN PRESS. A body gesture with a `side` presses that side's walk key itself when it is needed
  (`moving` and the key is not down; or not moving and we face the other way: a tap that turns), `lead` before its
  anchor as the drawn instance has it; a `moving` one leaves the key down and adds it to the held set. The other
  side's key, when down, is let go a drawn turn gap around it and leaves the held set. A HELD WALK KEY HAS ONE PRESS
  that stays down: a `moving` gesture asked while its side's key is down for a while only (a turn's tap, a release
  planned) keeps it down; one whose own press comes before the hold's (a turn's drawn gap still running) is that press;
  one taken back (`cancel`) before its press went out leaves the key to be pressed for the hold. `hold()` with a style: a
  swap of the walk keys is a turn (new-down minus old-up drawn: both down for a moment in a third of the user's).
  The BACKWARD jump-shot (`BackShot`, PLAN-utility step 2a) has two walk keys of its own: the one away from its side
  (pressed unless the brain holds it already - walking away) and its side's, after the jump key; both leave the
  held set, and its side's key, when held, is let go first (`_back_keys`).
- THE MOVER'S GESTURES (PLAN-movement V10): `("at", t)` = the jump key at the moment t of the Motor's clock, where the body model says the take-off is;
  not before the body is free, nor config `swing_end_s` after a swing's end. `play(..., air=s)`: this flight's own seconds, from the feet leaving to the
  landing or the catch - the landing the Motor then expects. Grab, Drop, Leap, Hops: gestures.py. A gesture can be DRAFTED first - `draft`: nothing is
  pressed, nothing changes; `keys_of(h)`: what it would press; then `commit(h)` or `drop(h)` - so that the mover's forecast runs on the very
  instance that is played. `planned()`: every key event of ours the brain has not been told of yet, sent or still to come. `hold(keys, at=t)`: the held set
  changes at the moment t.
- THE HAND RULES: a key-down that the style's hand table never shows beside a key that is down then is held back
  until it fits (no loot press while jump or attack is down, no buff key in a chord, and the reverse); a potion tap
  in a flight goes to its own place (the instance's time after the jump press, 0.10-0.95 s) and not within 60 ms
  of a chord's key-downs - unless `urgent`: at once.
- A BUFF (`BuffCast`, PLAN-utility step 3a) goes down only with the body free and keeps it busy for its own action (the
  registry's `skill.<name>.action_s`, from the first tap, or a later one the game took instead: `acted`): what follows is placed after it, as after a swing.
  `("free", gap)`: its first tap that long after the free moment. `cancel` drops the taps still to come at its HUD step.
- THE FRAME RULE (E7): the brain acts only at ticks, so no key event may be due a fixed lag after one. Every due
  time here is an anchor + a draw at least one frame period wide (a reaction; a gap after a moment that is itself a
  key's time); what would be due at once - a key let go, a new held key, an intent handed after its moment - gets a
  uniform 0..1 period added. tools/brain/likeness.py checks the result against the run's own ticks.
- The game's own rules stay (rules/brain.md): one press = one swing; a held attack key casts again at each swing's
  end (`attack_holds`: the profile's `hold`); the facing follows the walk key down alone, a change during a swing
  counts from the swing's end. With config `turn_unsure` a turn shorter than the game's step leaves us NOT SURE (neuro/facing.py; `expect.facing` 0): no side is ours, so the next shot presses its arrow.
"""
from __future__ import annotations

import json
import sys
import time
from bisect import bisect_right

from ..facing import alone, free_of, side_at
from ..humanize import Humanizer
from . import gestures as G
from .clock import KeyClock, windows_repeat

INF = float("inf")
EPS = 0.002                             # s: the least a key event is due after "now" or after the body is free
KEY_GAP = 0.02                          # s: between a key's up and its next down
POTION_WINDOW = (0.10, 0.95)            # s after the jump press: a potion tap's own place in a flight (measurement 1)
CHORD_CLEAR = 0.06                      # s: a potion tap is not this near a chord's key-downs (E4)


class Handle:
    """One played gesture: `refused` (nothing was scheduled), `cancelled`, `done` (its last key event is past)."""

    def __init__(self, motor, intent):
        self._m, self.intent = motor, intent
        self.refused = self.cancelled = False
        self.why = ""
        self.presses: list = []         # the Motor's plan entries of this gesture: [down due, up due, id, id]
        self.t = self.end = None        # the anchor's time; the last key event's
        self.casts: list = []           # when each cast it should give begins
        self.takeoff = None
        self.draw = self.gap = None     # the library's draw it was played from; the gap after the body was free
        self.plan = None                # drafted: what `commit` will schedule
        self.added: set = set()         # the keys it put into the held set
        self.kept: list = []            # the arrows whose key-up its draft took away: (the press, when it was to come up)
        self.first = None               # its first key event's time
        self.ends = None                # it ends our walk the other way: when (the anchor "change")
        self.let: list = []             # the held keys it lets go: (key, the press)
        self.snap, self.serial, self.touched = None, 0, 0

    @property
    def done(self) -> bool:
        return not (self.refused or self.cancelled) and self.end is not None and self._m.clock() >= self.end


class Expect:
    """What follows from the keys the Motor planned (E4): until when a swing runs and we are in the air, which way
    we face, and what perception should show (`open`: each cast its MP step, each jump its take-off, with a
    window; unseen ones end in `missed`). The game's rules as the body model has them (config Body; docs/game_rules.md A3, A5, A7): a cast begins
    at an attack key-down when no swing runs, and at a swing's end while the key is still down - on a rope never; a jump begins at a jump
    key-down when the body is free, or in the last `swing_late_s` of a swing; earlier in a swing, or in the air, the key is lost - but one that has
    been down `rejump_s` at a landing jumps again there. A buff's cast holds a climb as a swing holds a walk."""

    def __init__(self, rules=None, step: float = 0.0):
        """`step`: a walk key alone for less than this leaves the side NOT SURE (neuro/facing.py), s; 0: it turns us at once."""
        from ..config import Body
        self.rules, self.step = rules or Body(), step
        self.rope = False               # we hang on a rope (the Door says so)
        self.flight = None              # the last jump's own seconds in the air, when the mover told them
        self.swing_until = self.air_until = self.last_att = self.jump_t = -INF
        self.last_kind = None           # "shot" | "jump": the last body gesture
        self.faces: list = []           # the walk keys' presses, [down, up, .., .., key] of the plan; one taken back is taken out
        self.swings: list = []          # (from, to) of the last ones
        self.side = None                # ... and what the presses before those turned us to
        self.open: list = []
        self.missed: list = []
        self.serial = self.touched = 0  # gestures scheduled; those that changed what is expected here

    @property
    def free_at(self) -> float:
        return max(self.swing_until, self.air_until)

    def facing(self, t: float):
        """The side we face at t: the walk key's that is down alone, or was last (neuro/facing.py). None: no key yet; 0: not sure."""
        return side_at(t, alone(self.faces), self.swings, self.side, self.step)

    def leans(self):
        """The walk key that was, or will be, down alone last."""
        return next((k for _, k in reversed(alone(self.faces)) if k), self.side)

    def _swing(self, a: float, b: float) -> None:
        self.swings.append((a, b))
        del self.swings[:-12]

    def attack(self, d: float, u: float, swing: float, holds: bool) -> list:
        if self.rope:
            return []
        if d >= self.swing_until - 1e-9:
            t = d
        elif holds and u > self.swing_until:
            t = self.swing_until
        else:
            return []
        casts = []
        while True:
            casts.append(t)
            self._swing(t, t + swing)
            self.swing_until = t = t + swing
            if not (holds and u > t):
                break
        self.last_att = d
        return casts

    def act(self, d: float, secs: float) -> None:
        """A skill's own action (a buff's): the body is busy for `secs` from its key-down, when it was free then."""
        if d >= self.free_at - 1e-9:
            self.swing_until = d + secs
            self._swing(d, d + secs)

    def jump(self, d: float, u: float, air: float, lag: float):
        r, land = self.rules, self.air_until
        if d >= land - 1e-9 and d >= self.swing_until - r.swing_late_s:
            t = d
        elif u > land and land - d >= r.rejump_s and self.swing_until <= land:
            t = land
        else:
            return None                 # (a press that does nothing - in mid-flight, let go before the landing - is no
        self.jump_t = d                 # jump: the take-off seen must still answer the one that took off)
        self.air_until, self.flight = t + lag + air, None
        while u - self.air_until > 1e-9 and self.air_until - d >= r.rejump_s:       # (held through a run of hops)
            self.air_until += air
        return t

    def face(self, e: list) -> None:
        """A walk key's press, as the plan holds it (its up may change yet)."""
        self.faces.append(e)
        while len(self.faces) > 8:      # (the one longest let go; a key still down is not forgotten)
            old = min(self.faces, key=lambda q: q[1])
            self.side = self.facing(old[1])
            self.unface(old)

    def unface(self, e: list) -> None:
        self.faces = [q for q in self.faces if q is not e]

    def state(self) -> tuple:
        return (self.swing_until, self.air_until, self.last_att, self.jump_t, self.last_kind, list(self.faces),
                list(self.open), self.flight, list(self.swings), self.side)

    def restore(self, s: tuple) -> None:
        self.swing_until, self.air_until, self.last_att, self.jump_t, self.last_kind = s[:5]
        self.faces, self.open, self.flight, self.swings, self.side = list(s[5]), list(s[6]), s[7], list(s[8]), s[9]


class Motor:
    def __init__(self, send, focused, hz: Humanizer | None = None, hcfg=None, clock=time.perf_counter, link=None,
                 mcfg=None, t0: float = 0.0, log_path=None, style=None, roles: dict | None = None, facts=None,
                 period: float | None = None, attack_holds: bool = True):
        """`send(key, up)` = one key event (keyboard.Keyboard.send); `focused()` = the game is in front and the
        link is alive; `link` = the board (leonardo.Leonardo: `beat()`, `own_beat`) or None = SendInput.
        The gestures: `style` = the library (library.Library), `roles` = role -> key (gestures.roles_of(profile)),
        `facts` = the character's facts (track/facts.Facts, or anything with `.get(name)`: us.swing_s, us.air_s,
        us.takeoff_lag_s, us.cast_lag_s), `period` = the bot's frame period, s."""
        from ..config import Humanize
        from ..config import Motor as MotorCfg
        self.hcfg, self.cfg = hcfg or Humanize(), mcfg or MotorCfg()
        self.hz = hz or Humanizer(self.hcfg.jitter, self.hcfg.seed)
        self.clock, self.link, self.t0 = clock, link, t0
        self.lib, self.roles, self.facts = style, dict(roles or {}), facts
        self.fam = {k: G.family(r) for r, k in self.roles.items()}
        self.period = period or self.cfg.frame_s
        self.attack_holds = attack_holds
        self.expect = Expect(step=self.cfg.turn_step_s if self.cfg.turn_unsure else 0.0)
        self.plan: dict = {}                   # key -> [[down due, up due (INF: stays down), id, id]] planned presses
        self.missed: list = []                 # expectations unseen in their window: {"what", "t", "until"}
        self.tick_own = 0.0                    # the tick's own time: a frame -> the brain's call (a running mean)
        self.lateness = 0.0                    # s: L, a frame's arrival less its time handed on (the card; 0: the host)
        self._focused, self._doubts = focused, getattr(link, "doubts", 0)
        self.keys = KeyClock(send, focused if link is None else self._may, clock, repeat=None if link is not None else windows_repeat(
            (self.hcfg.repeat_delay_s, self.hcfg.repeat_s)), spin_s=self.cfg.spin_s, on_lost=self._forget)
        self.lock = self.keys.lock
        self.want: set = set()                 # the brain's held set
        self.due: dict = {}                    # key -> (the clock's id of its pending down (+1) / up (-1), +1 | -1)
        self.taps: list = []                   # [key, id of its down, id of its up]: waiting or down
        self.tap_free: dict = {}               # key -> earliest time the next tap of it may go down
        self.sent_events: list = []            # our key events not handed out yet: {"t", "key", "down"}
        self.late: list = []                   # every write's lateness (s) of this run: the hunt's line
        self.hung = 0                          # ticks that came over deadman_s after the last one
        self._tick_t = self._beat_t = None
        self._own = True                       # the link's own heartbeat runs
        self._switch, self._timer = None, 0
        self._path, self._f = log_path, None

    # ---- the brain's side ------------------------------------------------------------------------------------
    def hold(self, keys, at: float | None = None) -> None:
        keys = set(keys)
        if self.lib is not None:
            return self._hold_style(keys, at)
        with self.lock:
            self._mine()
            now, c = self.clock(), self.keys
            for k in sorted(keys - self.want):         # (sorted: a set's order is the process's hash seed)
                self._undue(k)                             # a pending release of it is cancelled
                tap = next((t for t in self._live() if t[0] == k), None)
                if tap is not None:
                    self.taps.remove(tap)
                    if not c.pending(tap[1]):              # mid-tap: its key-up is cancelled, it stays down
                        c.cancel(tap[2])
                        continue
                    c.cancel(tap[1], tap[2])
                if k not in c.down:
                    self.due[k] = (c.at(now + self._react(), k, False), +1)
            for k in sorted(self.want - keys):
                self._undue(k)                             # wanted and dropped before it ever went down
                if k in c.down:
                    self.due[k] = (c.at(now + self._release_pause(), k, True), -1)
            self.want = keys

    def tap(self, key: str, secs: float, after: float = 0.0) -> bool:
        """A press. Refused (False) if the key is held, or has a tap waiting (no pile-ups when the brain asks
        again next tick)."""
        with self.lock:
            c = self.keys
            if key in self.want or any(t[0] == key and c.pending(t[1]) for t in self._live()):
                return False
            self._mine()
            t = max(self.clock() + after + self._react(), self.tap_free.get(key, 0.0))
            d = self.due.get(key)
            if d is not None and d[1] < 0 and c.pending(d[0]):        # let go by a hold: after that key-up
                t = max(t, c.due_of(d[0]) + self.hz.vary(self.hcfg.tap_gap_s))
            secs = self.hz.vary(secs)
            self.taps.append([key, c.at(t, key, False), c.at(t + secs, key, True)])
            self.tap_free[key] = t + secs + self.hz.vary(self.hcfg.tap_gap_s)
            if self.lib is not None:                       # the hand rules see the old verb's presses too
                self.plan.setdefault(key, []).append([t, t + secs, self.taps[-1][1], self.taps[-1][2], key])
        return True

    def press_key(self, key: str, secs: float) -> None:
        """One press now, `secs` long, of a key that is no role's (the exit from the game: runtime/exit_game.py): its times are the caller's."""
        with self.lock:
            self._mine()
            now = self.clock() + EPS
            self._press(key, now, now + secs)

    def busy(self, key: str | None = None) -> bool:
        """A tap of `key` (any key if None) is waiting or still down; with a style also a gesture's press of it
        (`key` may be a role's name)."""
        with self.lock:
            if any(key is None or t[0] == key for t in self._live()):
                return True
            now = self.clock()
            k = self.roles.get(key, key)
            return any(e[1] < INF and e[1] > now for kk, v in self.plan.items() if key is None or kk == k for e in v)

    def cancel_taps(self, key: str | None = None) -> int:
        """Drop the taps (of `key`, or all) that have not gone down yet; one already down finishes normally."""
        with self.lock:
            gone = [t for t in self._live() if self.keys.pending(t[1]) and (key is None or t[0] == key)]
            for t in gone:
                self.keys.cancel(t[1], t[2])
                self.taps.remove(t)
            return len(gone)

    def held(self) -> set:
        with self.lock:
            return set(self.keys.down)

    def release_all(self) -> None:
        """Everything up NOW (no pauses) and every wish forgotten: stops, pauses, the end of a hunt."""
        with self.lock:
            self.keys.release_all()
            self._forget()
            self._beats(own=True)

    @property
    def sent(self) -> int:
        return self.keys.sent

    @property
    def lost_focus(self) -> bool:
        return self.keys.lost_focus

    @property
    def dropped(self) -> int:
        return self.keys.dropped

    def _may(self) -> bool:
        """The guard behind a board (THE BOARD ASKED AGAIN; under the clock's lock)."""
        may, n = self._focused(), getattr(self.link, "doubts", 0)
        if n != self._doubts:
            self._doubts = n
            self.keys.let_go()
        return may and not getattr(self.link, "unsure", False)

    # ---- once a tick -----------------------------------------------------------------------------------------
    def tick(self, t: float | None = None) -> list:
        """See the module's text. -> our key events sent up to `t` (None: all of them), oldest first."""
        now = self.clock()
        with self.lock:
            last, self._tick_t = self._tick_t, now
            if last is not None and now - last > self.cfg.deadman_s and (self.keys.down or self.want or self.taps):
                self.hung += 1
                self.release_all()
            self.keys.guard()
            if self.keys.down or self.want or self.taps:
                self._mine()
            if self.lib is not None:
                if t is not None:                          # the tick's own time: the frame -> this call
                    own = min(max(now - self.t0 - t - self.lateness, 0.0), 0.1)     # (from the arrival)
                    self.tick_own += 0.1 * (own - self.tick_own) if self.tick_own else own
                for k in list(self.plan):                  # the presses long past
                    self.plan[k] = [e for e in self.plan[k] if e[1] > now - 1.0]
                    if not self.plan[k]:
                        del self.plan[k]
                ex = self.expect
                late = [e for e in ex.open if e["until"] + self.lateness < now]     # (its frame comes L later)
                if late:
                    ex.open = [e for e in ex.open if e["until"] + self.lateness >= now]
                    ex.missed += late
                    self.missed += late
        if self.link is not None and not self._own and (self._beat_t is None or now - self._beat_t >= self.cfg.beat_s):
            self._beat_t = now
            self.link.beat()
        self._drain()
        n = len(self.sent_events) if t is None else sum(1 for k in self.sent_events if k["t"] <= t)
        out, self.sent_events = self.sent_events[:n], self.sent_events[n:]
        return out

    def _drain(self) -> None:
        log, lag = self.keys.log, (self.cfg.link_ms / 1000.0 if self.link is not None else 0.0)
        while log:
            tw, key, up, late = log.popleft()
            self.late.append(late)
            rec = {"t": round(tw + lag - self.t0, 4), "key": key, "down": not up, "inj": True}
            if late >= self.cfg.late_s:
                rec["late"] = round(1000 * late, 2)
            self.sent_events.append(rec)
            if self._f is not None:
                self._f.write(json.dumps(rec) + "\n")

    def late_line(self) -> str:
        """'motor: N key events, written late p50 / p99 / max ms, N late' for the hunt's log."""
        v = sorted(self.late)
        if not v:
            return "motor: no key events"
        q = lambda p: 1000 * v[min(len(v) - 1, int(p * len(v)))]      # noqa: E731
        return (f"motor: {len(v)} key events, written after their due time p50 {q(0.5):.3f} ms, p99 {q(0.99):.3f}, "
                f"max {1000 * v[-1]:.3f}; {sum(1 for x in v if x >= self.cfg.late_s)} late by "
                f"{1000 * self.cfg.late_s:g} ms or more; ticks after a gap over {self.cfg.deadman_s:g} s: {self.hung}")

    # ---- start / stop ----------------------------------------------------------------------------------------
    def start(self) -> "Motor":
        if self._path is not None:
            self._f = open(self._path, "w", buffering=1, encoding="utf-8")
        if self.cfg.switch_s:                              # the clock's thread gets the interpreter sooner
            self._switch = sys.getswitchinterval()
            sys.setswitchinterval(self.cfg.switch_s)
        if self.cfg.timer_ms:                              # ... and its timed wait for it is not rounded to 15.6 ms
            try:
                import ctypes
                ctypes.WinDLL("winmm").timeBeginPeriod(self.cfg.timer_ms)
                self._timer = self.cfg.timer_ms
            except (OSError, AttributeError):
                pass
        self.keys.start()
        return self

    def stop(self) -> None:
        self.keys.stop()
        with self.lock:
            self._forget()
            self._beats(own=True)
        self._drain()
        if self._switch is not None:
            sys.setswitchinterval(self._switch)
            self._switch = None
        if self._timer:
            import ctypes
            ctypes.WinDLL("winmm").timeEndPeriod(self._timer)
            self._timer = 0
        if self._f is not None:
            self._f.close()
            self._f = None

    # ---- inside ----------------------------------------------------------------------------------------------
    def _live(self) -> list:
        """The taps still waiting or down (the finished ones dropped)."""
        self.taps = [t for t in self.taps if self.keys.pending(t[2])]
        return self.taps

    def _undue(self, k) -> None:
        d = self.due.pop(k, None)
        if d is not None:
            self.keys.cancel(d[0])

    def _forget(self) -> None:
        self.want = set()
        self.due.clear()
        self.taps.clear()
        self.plan.clear()                                  # what was planned and never sent is gone with it
        now, ex = self.clock(), self.expect
        ex.faces = [e for e in ex.faces if e[0] <= now]
        for e in ex.faces:
            e[1] = min(e[1], now)
        ex.swings = [q for q in ex.swings if q[0] <= now]  # (a cast that will not be freezes no turn; the swing that runs does, to its end)
        ex.swing_until, ex.air_until, ex.open = min(ex.swing_until, now), min(ex.air_until, now), []

    # ---- the gestures (step M2) ------------------------------------------------------------------------------
    def play(self, intent, anchor=None, air: float | None = None) -> Handle:
        """Play a gesture (the module's text). `anchor`: None, ("free", gap | None), ("landing", gap | None),
        ("swing_end", gap | None), ("answer", ref | None, answers), ("change", ref, change, whole, hold) or ("at", t). -> its Handle."""
        with self.lock:
            return self.commit(self.draft(intent, anchor), air)

    def commit(self, h: Handle, air: float | None = None) -> Handle:
        """Play a gesture drafted a moment ago, nothing asked of the Motor since."""
        if h.refused or h.plan is None:
            return h
        with self.lock:
            ev, T, swing, own, body, jumps, want = h.plan
            h.added, self.want = want - self.want, want
            h.plan = None
            self._schedule(h, h.intent, ev, T, swing, own if air is None else air, body, jumps)
            if air is not None:
                self.expect.flight = air
        return h

    def drop(self, h: Handle) -> None:
        """A drafted gesture is not played."""
        h.plan, h.cancelled = None, True
        if self.cfg.turn_alone or self.cfg.turn_unsure:
            with self.lock:
                self._give_back(h)

    def keys_of(self, h: Handle) -> list:
        """[(when on the run's clock, role, down)] of a drafted gesture's movement keys."""
        role, off = self._role_of, self._lag - self.t0
        return [] if h.plan is None else sorted(((t + off, role.get(k, k), not up) for t, k, up in h.plan[0]), key=lambda e: e[0])

    def begun(self, h: Handle) -> bool:
        """Has a key of this gesture gone out?"""
        with self.lock:
            return h.first is not None and (self.clock() >= h.first or any(e[2] is not None and not self.keys.pending(e[2]) for e in h.presses))

    def planned(self) -> list:
        """[(when on the run's clock, role, down)]: our key events that `tick` has not handed out yet, sent or still to come."""
        with self.lock:
            self._drain()
            role, off, c = self._role_of, self._lag - self.t0, self.keys
            out = [(e["t"], role.get(e["key"], e["key"]), e["down"]) for e in self.sent_events]
            for k, lst in self.plan.items():
                for e in lst:
                    if e[2] is not None and c.pending(e[2]):
                        out.append((e[0] + off, role.get(k, k), True))
                    if e[3] is not None and c.pending(e[3]):
                        out.append((e[1] + off, role.get(k, k), False))
        return sorted(out, key=lambda e: e[0])

    @property
    def _role_of(self) -> dict:
        return {k: r for r, k in self.roles.items()}

    @property
    def _lag(self) -> float:
        return self.cfg.link_ms / 1000.0 if self.link is not None else 0.0

    def draft(self, intent, anchor=None) -> Handle:
        """`play` up to the keys' times: nothing is pressed or expected until `commit`. A refused one leaves the plan and the held set as they were."""
        with self.lock:
            was = [(e, e[1]) for k in G.WALK for e in self.plan.get(k, ())]
            h = self._draft(intent, anchor)
            h.kept = [(e, up) for e, up in was if e[1] != up]
            if h.refused:
                self._give_back(h)
        return h

    def _give_back(self, h: Handle) -> None:
        """A gesture that is not made after all took the key-up off an arrow that is down for a while only (`_keep_down`): it comes up as planned, or it would stay down for good."""
        for e, up in h.kept:
            if e[1] == INF and e[-1] not in self.want and any(q is e for q in self.plan.get(e[-1], ())):
                e[1], e[3] = up, self.keys.at(up, e[-1], True)
        h.kept = []

    def _draft(self, intent, anchor=None, again: int = 20, anew: int = 20, press: bool = False) -> Handle:
        """`draft`. `again`: so often a pair of an answer and a gesture that do not fit each other is drawn anew; `anew`: a gesture that does not turn us in time (THE TURN BEFORE THE THROW). `press`: a shot
        presses its arrow itself, though that key is down where the gesture is first placed (a tap that is up again when its keys go out)."""
        h = Handle(self, intent)
        lib, want = self.lib, set(self.want)
        with self.lock:
            used = {"loot"} if isinstance(intent, G.LootBurst) else {intent.role} if isinstance(
                intent, (G.Tap, G.BuffCast)) else {intent.side} if isinstance(intent, G.Turn) else set()
            jumps = isinstance(intent, (G.JumpShot, G.BackShot, *G.MOVES)) or (isinstance(intent, G.HeldShot) and intent.jump)
            shoots = isinstance(intent, (G.JumpShot, G.BackShot, G.GroundShot, G.HeldShot))
            used |= ({"jump"} if jumps else set()) | ({"attack"} if shoots else set())
            lacks = [r for r in used if r not in self.roles]
            if lib is None or lacks or self.keys.lost_focus:
                h.refused, h.why = True, ("no style" if lib is None else f"the profile has no key for {lacks}"
                                          if lacks else "focus lost")
                return h
            self._mine()
            now, ex = self.clock(), self.expect
            swing, air = self._fact("us.swing_s", 0.6), self._fact("us.air_s", 0.563)
            body = isinstance(intent, G.BODY)
            kind = intent.kind
            named = anchor[0] if anchor else None
            if named == "change":                          # (from here on as one whose moment is told: the walk's end)
                h.ends, named = anchor[1], None
            ends = h.ends
            T, after = now + self._reaction() if ends is None else ends + EPS, None
            answers = seen = None
            if named == "answer":                          # (drawn as what follows the last gesture only when timed from the body's free moment)
                seen, answers = ex.free_at if anchor[1] is None else anchor[1], anchor[2]
                named = None if anchor[1] is not None else named
            walk = 1 if ends is None and any(self._down_at(k, T) for k in G.WALK) else 0       # (the walk that ends is none of the shot's)
            # ---- the draw, by its context
            n = None
            if body:
                if named or T < (ex.free_at if jumps else ex.swing_until):
                    after = ex.last_kind                   # it follows the last body gesture: timed from the body
                prefer = {"walk": walk, "after": after}
                if isinstance(intent, G.BackShot):         # walking away already (B down) or B the gesture's own
                    away = G.OTHER[intent.side]
                    prefer["walk"] = int(away in self.want or self._down_at(away, T))
                if isinstance(intent, G.MOVES):
                    prefer = {"ctx": intent.ctx or ("travel" if intent.moving or walk else "stand"), "after": after}
                elif isinstance(intent, G.HeldShot):
                    prefer = {"chord": int(intent.jump), "after": after}
            elif isinstance(intent, G.LootBurst):
                prefer, n = {"walk": walk}, max(1, intent.n)
            elif isinstance(intent, G.BuffCast):
                prefer, n = {"role": intent.role}, intent.n
            elif isinstance(intent, G.Tap):
                fam = G.family(intent.role)
                kind = "pot" if fam == "pot" or not lib.kinds.get("basic") else "basic"
                ctx = "flight" if ex.jump_t <= T < ex.air_until else "walk" if walk else "stand"
                prefer = {"ctx": ctx, "role": intent.role.split(":")[0]} if kind == "pot" else {}
            else:
                prefer = {}
            off = getattr(intent, "off", None)             # (every kind: of the tier nearest to ours - E7)
            span = getattr(intent, "gap", None)            # the gap after the free moment (a moving JumpShot's)
            within = {k: v for k, v in (("off", off), ("gap", span)) if v}
            if self.cfg.turn_alone and isinstance(intent, G.BackShot):
                within["alone"] = (self.turn_s, INF)
            buff = isinstance(intent, G.BuffCast)          # (a buff's taps hang on no attack speed: its role's own pool)
            d = lib.draw(kind, None if buff else swing, prefer, n=n, within=within or None)
            if d is None and isinstance(intent, G.HeldShot):  # no held shot recorded at all: a shot's own times
                d = lib.draw("jump_shot" if intent.jump else "ground_shot", swing, {"walk": walk, "after": after})
                d = d and {**d, "ex": lib.rng.uniform(0.2, 0.8) if lib.humanize else 0.5}
            if d is None:
                h.refused, h.why = True, "its own turn would come too late for its throw" if "alone" in within and lib.kinds.get(kind) else f"the style holds no {kind}"
                return h
            if isinstance(intent, G.HeldShot) and intent.jump and "jh" not in d:
                j = lib.draw("jump_shot", swing, {"walk": walk, "after": after}) or {}
                d.update(off=j.get("off", 0.05), jh=j.get("jh", 0.17))
            # ---- when: the anchor
            if named == "at":
                T = max(anchor[1], now + EPS)
            elif answers is not None:                      # (moved to its answer once its keys are known: below)
                T = max(seen, now) + EPS
            elif ends is not None:
                _, _, change, whole, hold = anchor
                at = d.get("off", 0.0) if "jh" in d and not isinstance(intent, G.GroundShot) else 0.0          # (the attack key after the gesture's own moment: gestures.events)
                if jumps and at > min(whole, whole - change) - EPS:
                    if again and lib.humanize:
                        self.want = set(want)
                        return self._draft(intent, anchor, again - 1, anew, press)
                    h.refused, h.why, self.want = True, "no chord of theirs fits the walk's end", set(want)
                    return h
                T, h.gap = ends + whole - at, change
            elif body and after is not None:
                ref = {"landing": ex.air_until, "swing_end": ex.swing_until}.get(
                    named, ex.air_until if after == "jump" and ex.air_until > -INF else ex.free_at)
                gap = anchor[1] if anchor and len(anchor) > 1 else None
                if gap is None:
                    gap = d.get("gap") if d.get("after") == after else None
                    for _ in range(4):                     # a jump pressed well before the body was free: not a run's
                        if gap is not None and (gap >= -0.06 or not jumps):
                            break
                        f = lib.field(kind, swing, ("gap",), {"after": after}, within={"gap": span} if span else None)
                        gap = None if f is None else f.get("gap")
                        if f is None:
                            break
                    gap = 0.1 if gap is None else gap
                if jumps and gap < 0:
                    gap = min(-gap, 0.3)                   # no jump key-down before the body is free
                    if span:
                        gap = min(gap, max(span[1], 0.0))  # (... and still inside the span asked)
                h.gap = gap
                if ref > -INF:
                    T = ref + gap if named else max(T, ref + gap)
                if T < now + EPS:
                    T = now + EPS + self._dither()         # handed after its moment: the frame rule
            elif named and buff and len(anchor) > 1 and anchor[1] is not None and ex.free_at + anchor[1] > now + EPS:
                T = ex.free_at + anchor[1]                 # (a pair's second: the gap after the first one's action)
            elif named:
                T = now + EPS + self._dither()             # nothing to follow: at once
            if isinstance(intent, G.Tap) and kind == "pot":
                if intent.urgent:
                    T = now + EPS + self._dither()
                elif ex.jump_t <= T < ex.air_until:        # in a flight: its own place after the jump press
                    aj = d.get("aj", lib.rng.uniform(*POTION_WINDOW) if lib.humanize else 0.5)
                    T = max(T, ex.jump_t + min(max(aj, POTION_WINDOW[0]), POTION_WINDOW[1]))
            # ---- the walk key's own press
            side = getattr(intent, "side", None)
            let_go = None
            if isinstance(intent, G.BackShot):
                let_go, T = self._back_keys(intent, d, T, swing)
            elif isinstance(intent, G.Leap):               # (its walk key is in its own events; the climb key's end as well)
                self.want.add(side)
                if intent.let_go is not None:
                    self.want.discard(intent.let_go[0])
                if intent.up is not None:
                    self.want.add("up")
            elif body and side in G.WALK:
                moving, step = bool(intent.moving), intent.step
                is_down = not press and self._down_at(side, T)
                if step is None:
                    step = moving or press or ex.facing(T) != side
                if ends is not None:
                    for k in ("lead", "wup", "tgap"):
                        d.pop(k, None)
                    d["lead"] = T - ends - change
                    if self._down_at(G.OTHER[side], now):
                        d["tgap"] = change
                        self.want.discard(G.OTHER[side])
                    if moving:
                        self.want.add(side)
                    else:
                        d["wup"] = hold - d["lead"]
                elif step and not is_down:
                    wup = not moving
                    span = getattr(intent, "lead", None) if wup or isinstance(intent, G.Jump) else None
                    within = None if not span else {"lead": span[:2], **({"wup": span[2:]} if wup and len(span) == 4 else {})}
                    if "lead" not in d or ("wup" in d) != wup or (within and not all(a <= d[k] <= b for k, (a, b) in within.items())):
                        has, lk = (("lead", "wup"), ()) if wup else (("lead",), ("wup",))
                        f = (lib.field(kind, swing, ("lead", "wup", "tgap"), has=has, lacks=lk,
                                       within=within)
                             or lib.field("jump_shot", swing, ("lead", "wup", "tgap"), has=has, lacks=lk)
                             or ({"lead": 0.1, "wup": 0.08} if wup else {"lead": 0.1}))
                        for k in ("lead", "wup", "tgap"):
                            d.pop(k, None)
                        d.update(f)
                    other = G.OTHER[side]
                    if self._down_at(other, T - d["lead"]):
                        if "tgap" not in d:
                            d["tgap"] = (lib.draw("turn", swing) or {"g": 0.03})["g"]
                        self.want.discard(other)
                    else:
                        d.pop("tgap", None)
                    if moving:
                        self.want.add(side)
                else:
                    for k in ("lead", "wup", "tgap"):
                        d.pop(k, None)
                    if moving and is_down:                 # down already - from here on for good (a turn's tap too)
                        self.want.add(side)
                        self._keep_down(next(e for e in self.plan[side] if e[0] <= T < e[1]))
            if isinstance(intent, G.Grab):
                self.want.add("up")
            ev = [[T + t, self.roles[r], up] for t, r, up in
                  G.events(intent, d, swing, air if self.cfg.noop_jumps else None)]
            if let_go is not None:                         # the mob's side was down: it comes up before B's down
                ev.append([T + let_go, self.roles[intent.side], True])
            if answers is not None:
                first, begin = min(e[0] for e in ev), max(seen, now) + EPS
                shoot = next(t for t, k, up in sorted(ev, key=lambda e: e[0]) if k == self.roles["attack"] and not up)
                least = shoot + max(0.0, begin - first) - seen
                h.gap = self._answer(answers, -INF)
                turn = next((t for t, k, up in ev if k == self.roles.get(side) and not up), -INF) if not isinstance(intent, G.BackShot) else -INF
                if h.gap < least or shoot - turn < self.cfg.turn_step_s:     # too fast for it, or its own turn too late for its throw: both drawn again; at last, among the answers it can still give
                    if again and lib.humanize:
                        self.want = set(want)
                        return self._draft(intent, anchor, again - 1, anew, press)
                    h.gap = self._answer(answers, least)
                by = seen + h.gap - shoot if h.gap is not None else begin + self._reaction() - first
                for e in ev:
                    e[0] += by
                T += by
            elif after is None and not named and ends is None:         # a reaction is to the FIRST key (the walk key's own press)
                first = min(e[0] for e in ev)
                if first < T:
                    for e in ev:
                        e[0] += T - first
                    T += T - first
            if isinstance(intent, G.Turn):
                other = G.OTHER[intent.side]
                if self._down_at(intent.side, T):
                    h.refused, h.why = True, "that walk key is down"
                    return h
                if self._down_at(other, T):                # a turn: the other key comes up a drawn gap around it
                    ev.append([T - (lib.draw("turn", swing) or {"g": 0.03})["g"], other, True])
                    self.want.discard(other)
            # ---- held back until it fits: the clock, the body, the key itself, the hand rules
            urgent = getattr(intent, "urgent", False)
            turns = self.cfg.turn_alone and shoots and side in G.WALK and getattr(intent, "step", None) is not False
            for _ in range(12):
                need = self._fits(ev, now, jumps, shoots, urgent, kind == "pot", self.cfg.swing_end_s if named == "at" else EPS)
                if buff:                                   # (ignored inside a swing or a flight: not before the body is free)
                    need = max(need, ex.free_at + EPS - min(e[0] for e in ev))
                if need <= 0 and turns:
                    short, own = self._short(ev, side, intent)
                    if short and (ends is not None or own and anew and lib.humanize):
                        short = INF                        # (its own draw is to blame: drawn anew first; and the end of our walk is where it is)
                    if short == INF:
                        break
                    need = short + self._dither() if short else 0.0
                if need <= 0:
                    break
                need += self._dither() if need > 0 and _ == 0 and min(e[0] for e in ev) < now + EPS else 0.0
                for e in ev:
                    e[0] += need
                T += need
            if turns and self._short(ev, side, intent)[0]: # THE TURN BEFORE THE THROW (the module's text)
                self.want = set(want)
                press |= not any(k == side and not up for _, k, up in ev)
                if anew and lib.humanize and ends is None:
                    return self._draft(intent, anchor, anew=anew - 1, press=press)
                h.refused, h.why = True, "its own turn would come too late for its throw"
                return h
            h.draw, h.t = d, T
            h.plan, self.want = (ev, T, swing, air, body, jumps, self.want), want
        return h

    def cancel(self, h: Handle) -> None:
        """Drop what of a gesture has not been sent: a key-down still to come goes with its key-up; a key already
        down comes up as planned. The expectations go back when nothing of it was sent and nothing came after. A walk
        key of the held set whose press went with it is pressed for the hold."""
        with self.lock:
            if h.refused or h.cancelled:
                return
            h.cancelled, c, sent = True, self.keys, False
            for e in h.presses:
                if e[2] is not None and c.pending(e[2]):
                    c.cancel(e[2], e[3])
                    self.expect.unface(e)
                    lst = self.plan.get(e[4], [])
                    if e in lst:
                        lst.remove(e)
                else:
                    sent = True
            # (nothing came after - for a walk's end (`ends`): nothing that the expectations know of, so a potion's tap in between does not keep a swing alive that will not be)
            if not sent and h.snap is not None and (h.serial == self.expect.serial or h.ends is not None and h.touched == self.expect.touched):
                self.expect.restore(h.snap)
                self._tidy()
            else:                                          # (a cast that will not be: it freezes no turn)
                off = [q for q in h.casts or () if q > self.clock()]
                self.expect.swings = [q for q in self.expect.swings if q[0] not in off]
            if not sent:                                   # (the climb key a leap was to let go stays down, and the walk key of a walk that was to end)
                for k, e in h.let:
                    self._keep_down(e)
                    self.want.add(k)
                if isinstance(h.intent, (G.Grab, G.Leap)) or h.ends is not None:
                    self.want -= h.added
            for k in G.WALK:
                if k in self.want and self._open(k) is None:
                    self._press(k, max(self.clock() + EPS + self._dither(), self._last_up(k) + KEY_GAP), INF)

    def _tidy(self) -> None:
        """An arrow's press that was taken back, or that a gesture's own press replaced, is down for nobody. (It stayed down in `Expect.faces` for good; one of each side left there, and no key alone turned our belief
        any more. Config `turn_alone` or `turn_unsure`: without them as it was.)"""
        if self.cfg.turn_alone or self.cfg.turn_unsure:
            ex = self.expect
            ex.faces = [e for e in ex.faces if e[1] < INF or any(q is e for q in self.plan.get(e[-1], ()))]

    def _attack_press(self, h: Handle):
        """A shot's attack-key press whose key-up is still to come (None: refused, cancelled, or up already)."""
        if h is None or h.refused or h.cancelled or not h.casts:
            return None
        ak = self.roles.get("attack")
        e = next((e for e in h.presses if e[4] == ak), None)
        if e is None or e[3] is None or not self.keys.pending(e[3]):
            return None
        return e

    def attack_until(self, h: Handle) -> float | None:
        """Until when a shot's attack key is planned down (this clock); None: it is up, or the gesture is gone."""
        with self.lock:
            e = self._attack_press(h)
            return None if e is None else e[1]

    def keep(self, h: Handle, more: int = 1) -> bool:
        """THE HOLD GOES ON (PLAN-utility B6: at a swing's end the brain chose "keep the key down"): a shot's attack
        key that is still down - or still to come down - stays down through `more` more casts. Its key-up moves to
        the same share of the last swing it had; the casts and their expectations are added. False: nothing
        changed (the key is up already, the gesture is gone, or the skill does not cast again while held)."""
        with self.lock:
            e = self._attack_press(h)
            if e is None or more < 1 or not self.attack_holds:
                return False
            ex, swing, last = self.expect, self._fact("us.swing_s", 0.6), h.casts[-1]
            share = min(max((e[1] - last) / swing, 0.2), 0.8)
            up = last + (more + share) * swing
            self.keys.cancel(e[3])
            e[1], e[3] = up, self.keys.at(up, e[4], True)
            win = (self._fact("us.cast_lag_s", 0.15) + 0.2 if self._measured("us.cast_lag_s") else 0.35) + self.period
            for k in range(1, more + 1):
                h.casts.append(last + k * swing)
                ex._swing(h.casts[-1], h.casts[-1] + swing)
                ex.open.append({"what": "cast", "t": h.casts[-1], "until": h.casts[-1] + win})
            ex.swing_until = max(ex.swing_until, h.casts[-1] + swing)
            h.end = max(h.end or up, up)
            return True

    def let_go(self, h: Handle) -> bool:
        """THE HOLD ENDS EARLY (B6: another option won at a swing's end, or no mob it can hit is left): a shot's
        attack key that is down comes up now (the frame rule: + a uniform 0..1 period), before its planned key-up;
        the casts that had not begun are taken back. False: nothing changed."""
        with self.lock:
            e = self._attack_press(h)
            now = self.clock()
            if e is None or self.keys.pending(e[2]):
                return False                               # (not down yet: `cancel` drops it)
            t = max(now + EPS + self._dither(), e[0] + KEY_GAP)
            if t >= e[1]:
                return False
            ex, swing = self.expect, self._fact("us.swing_s", 0.6)
            self.keys.cancel(e[3])
            e[1], e[3] = t, self.keys.at(t, e[4], True)
            gone = [c for c in h.casts if c > t]
            if gone:
                h.casts = [c for c in h.casts if c <= t]
                ex.swings = [q for q in ex.swings if q[0] not in gone]
                ex.open = [o for o in ex.open if not (o["what"] == "cast" and o["t"] in gone)]
                if ex.swing_until <= gone[-1] + swing + 1e-9:
                    ex.swing_until = (h.casts[-1] + swing) if h.casts else min(ex.swing_until, t)
            h.end = max(t, max((p[1] for p in h.presses if p[1] < INF and p is not e), default=t))
            return True

    def acted(self, t: float, secs: float) -> float:
        """The game took a skill's key at `t` (the clock of `tick`'s events) and holds the body for `secs` from there: a later end than believed is believed from now on, an
        earlier one never. -> how much later, s."""
        with self.lock:
            a, ex = t + self.t0 - self._lag, self.expect
            late = a + secs - ex.swing_until
            if late <= EPS:
                return 0.0
            ex.swing_until = a + secs
            ex._swing(a, a + secs)
            return late

    def confirm(self, what: str, t: float, air: float | None = None) -> dict | None:
        """Perception saw what a key should give, at the run time `t` (a frame's): "takeoff" = the first air frame
        after a jump, "cast" = an MP step of the cast's cost. -> the expectation it answers, or None. A take-off
        seen corrects the landing: the first air frame's time minus half a frame period, + `us.air_s` (E7) - or
        + `air`, this jump's own air time when the brain knows it lands lower or higher than it took off (a slope)."""
        with self.lock:
            ta, ex = t + self.t0, self.expect
            for e in ex.open:
                if e["what"] == what and e["t"] - 0.02 <= ta <= e["until"]:
                    ex.open.remove(e)
                    if what == "takeoff" and e["t"] >= ex.jump_t - 1e-9:
                        own = ex.flight if ex.flight is not None else air
                        ex.air_until = ta - self.period / 2 + (self._fact("us.air_s", 0.563) if own is None else own)
                    return e
        return None

    def _hold_style(self, keys: set, at: float | None = None) -> None:
        """`hold` with a style: the frame rule on every change, and a swap of the walk keys drawn as a turn. `at`: a moment to come, itself
        no frame's."""
        with self.lock:
            self._mine()
            now, lib = self.clock(), self.lib
            begin = lambda: at if at is not None and at > now + EPS else now + EPS + self._dither()           # noqa: E731
            # sorted: a set's order follows the process's hash seed, and each key below takes a draw
            add, drop = sorted(keys - self.want), sorted(self.want - keys)
            self.want = set(keys)
            old = next((k for k in drop if k in G.WALK and self._open(k) is not None), None)
            new = next((k for k in add if k in G.WALK and not self._down_at(k, now) and not self._coming(k, now)), None)
            if old is not None and new is not None and G.OTHER[old] == new:
                g = (lib.draw("turn", self._fact("us.swing_s", 0.6)) or {"g": 0.03})["g"]
                t = begin()
                self._release(old, t if g >= 0 else t - g)
                self._press(new, t + g if g >= 0 else t, INF)
                add, drop = [k for k in add if k != new], [k for k in drop if k != old]
            for k in add:
                e = next((e for e in reversed(self.plan.get(k, ())) if e[1] > now), None)
                if e is not None:                          # down, or a gesture's own press of it to come
                    self._keep_down(e)
                    continue
                self._press(k, max(begin(), self._last_up(k) + KEY_GAP), INF)
            for k in drop:
                self._release(k, begin(), keep=at is not None)

    # ---- inside the gestures ---------------------------------------------------------------------------------
    def _fact(self, name: str, default: float) -> float:
        v = None if self.facts is None else self.facts.get(name)
        return default if v is None else float(v)

    def _measured(self, name: str) -> bool:
        f = getattr(self.facts, "fact", None)
        try:
            return f is not None and f(name).n is not None
        except KeyError:
            return False

    def _reaction(self) -> float:
        if not self.lib.humanize:
            return 0.0
        return max(0.02, self.lib.reaction() - self.period / 2 - self.tick_own)

    def _answer(self, answers, least: float) -> float | None:
        """One of the player's answers (sorted, s; between two of them that follow each other), `least` s or slower: one under it is
        drawn again - the same as drawing among the rest. None: no frame period of them is left there."""
        n = len(answers) - 1
        if answers[n] - least < self.period:
            return None
        i = bisect_right(answers, least) - 1
        k0 = 0.0 if i < 0 else i + ((least - answers[i]) / (answers[i + 1] - answers[i]) if answers[i + 1] > answers[i] else 0.0)
        k = k0 + (self.lib.rng.random() if self.lib.humanize else 0.5) * (n - k0)
        i = min(int(k), n - 1)
        return max(least, answers[i] + (k - i) * (answers[i + 1] - answers[i]))

    def _dither(self) -> float:
        """The frame rule's uniform 0..1 frame period (0 with humanizing off)."""
        return self.lib.rng.uniform(0.0, self.period) if self.lib.humanize else 0.0

    def _back_keys(self, intent, d: dict, T: float, swing: float):
        """The backward jump-shot's walk keys (gestures.BackShot; PLAN-utility step 2a). B - the key away from
        `side` - is the gesture's own press unless it is down already (walking away: then the gesture only lets it
        go); either way it leaves the held set. HELD = the brain holds it (the held set, or a press that stays down): a
        key down whose release is already planned is not held - B is pressed again after it (the hand rule of a key's
        own gap). A held B that went down (or will) later than the user's shortest recorded lead before the jump key
        (the pool's B presses) moves the jump that much later: B always leads the jump, as in every instance. The key
        of `side`, when held (walking up to the mob), is let go first: a drawn turn gap before B's own down (both down
        a moment when the gap is negative, as the user's turns), or before A's own down when B was held.
        -> (that let-go's time from the anchor or None, the anchor)."""
        lib, away, side = self.lib, G.OTHER[intent.side], intent.side
        if away in self.want or self._open(away) is not None:
            d.pop("bd", None)
            e = self._open(away) or next((e for e in reversed(self.plan.get(away, ())) if e[1] > T), None)
            p = lib.pool("back_shot", swing, None, ("bd",))
            if e is not None and p is not None:
                T = max(T, e[0] - max(i["bd"] for i in p.items))     # (bd < 0: the least lead is the largest bd)
        elif "bd" not in d:                    # an instance made walking away, drawn for a fresh press: B's down
            d["bd"] = (lib.field("back_shot", swing, ("bd",)) or {"bd": -0.15})["bd"]      # from another instance
        self.want.discard(away)
        if not (side in self.want or self._open(side) is not None):
            return None, T
        self.want.discard(side)
        g = (lib.draw("turn", swing) or {"g": 0.03})["g"]
        if "bd" in d:
            return min(d["bd"] - g, d["ad"] - KEY_GAP), T
        return d["ad"] - max(abs(g), KEY_GAP), T

    def _down_at(self, key: str, t: float) -> bool:
        return any(e[0] <= t < e[1] for e in self.plan.get(key, ()))

    def _coming(self, key: str, t: float) -> bool:
        return any(e[0] > t for e in self.plan.get(key, ()))

    def _open(self, key: str):
        return next((e for e in reversed(self.plan.get(key, ())) if e[1] == INF), None)

    def _keep_down(self, e: list) -> None:
        """The planned press `e` has no key-up any more: it stays down until `_release`."""
        if e[1] < INF:
            self.keys.cancel(e[3])
            e[1], e[3] = INF, None

    def _last_up(self, key: str) -> float:
        return max((e[1] for e in self.plan.get(key, ()) if e[1] < INF), default=-INF)

    def _press(self, key: str, d: float, u: float, h: Handle | None = None) -> list:
        c = self.keys
        e = [d, u, c.at(d, key, False), c.at(u, key, True) if u < INF else None, key]
        self.plan.setdefault(key, []).append(e)
        if h is not None:
            h.presses.append(e)
        if key in G.WALK:
            self.expect.face(e)
        return e

    def _release(self, key: str, t: float, keep: bool = False) -> None:
        """The key that stays down comes up at `t` (not before it has been down a moment). A press not sent yet is
        dropped - unless `keep` and `t` comes after its down: a backward jump-shot letting go of its held away key
        (PLAN-utility step 2a: asked the tick after that key, it must not lose the press)."""
        e = self._open(key)
        if e is None:
            return
        if self.keys.pending(e[2]) and not (keep and t > e[0]):    # asked down and dropped before it went down
            self.keys.cancel(e[2])
            self.plan[key].remove(e)
            self.expect.unface(e)
            return
        e[1] = max(t, e[0] + KEY_GAP)
        e[3] = self.keys.at(e[1], key, True)

    def _fits(self, ev: list, now: float, jumps: bool, shoots: bool, urgent: bool, potion: bool, after: float = EPS) -> float:
        """How much later the gesture's events must be (0: they fit). `after`: a jump key this long after a swing's end."""
        ex, lib, need = self.expect, self.lib, 0.0
        need = max(need, now + EPS - min(e[0] for e in ev))
        first = {}
        for t, key, up in ev:
            if not up and key not in first:
                first[key] = t
        jk, ak = self.roles.get("jump"), self.roles.get("attack")
        if jumps and jk in first:
            need = max(need, ex.air_until + EPS - first[jk], ex.swing_until + after - first[jk])
        if shoots and ak in first:
            need = max(need, ex.swing_until + EPS - first[ak])
        spans, down_t = [], {}
        for t, key, up in sorted(ev, key=lambda e: e[0]):
            if not up:
                down_t[key] = t
                need = max(need, self._last_up(key) + KEY_GAP - t if not self._open(key) else 0.0)
            elif key in down_t:
                spans.append((key, down_t.pop(key), t))
        spans += [(k, t, INF) for k, t in down_t.items()]
        if urgent:
            return need
        for key, d, u in spans:
            f = self.fam.get(key)
            if f in (None, "walk", "updown"):
                continue
            for k2, lst in self.plan.items():
                f2 = self.fam.get(k2)
                if k2 == key or f2 in (None, "walk", "updown"):
                    continue
                for e in lst:
                    if e[0] <= d < e[1] and lib.never(f, f2):          # ours would go down while that one is down
                        need = max(need, e[1] + KEY_GAP - d)
                    if d < e[0] < u and lib.never(f2, f):              # that one would go down while ours is
                        need = max(need, e[1] + KEY_GAP - d)
                    if potion and f2 in ("jump", "attack") and abs(d - e[0]) < CHORD_CLEAR:
                        need = max(need, e[0] + CHORD_CLEAR - d)
        return need

    @property
    def turn_s(self) -> float:
        """How long the new side's key is down alone before a throw that it has to turn: the game's step, and what the path to the game may take off it."""
        return self.cfg.turn_step_s + self.cfg.turn_wire_s

    def _short(self, ev: list, side: str, intent) -> tuple:
        """THE TURN BEFORE THE THROW (the module's text): how much later a shot's events must be so that `side` turns us before its attack key, s (0: it does already, INF: no wait helps), and: is its own
        draw to blame, not a key that is down or planned already? The walk keys as `_schedule` will have them; a stretch that is over, or that is none of the gesture's, turned us by the belief's own rule."""
        ex, K, pend = self.expect, G.WALK, self.keys.pending
        q = [[e[0], e[1], e[2], e[-1]] for e in ex.faces]
        own, skip, first, keep = {}, set(), INF, isinstance(intent, (G.BackShot, G.Leap))
        for t, key, up in sorted((e for e in ev if e[1] in K), key=lambda e: e[0]):
            first = min(first, t)
            held = next((p for p in reversed(q) if p[3] == key and p[1] == INF), None)
            if not up:
                if any(p[3] == key and p[0] <= t < p[1] for p in q):         # (down as things will be then: this gesture may have let it go first)
                    skip.add(key)
                elif held is not None and held[2] is not None and pend(held[2]):
                    held[0] = t
                    skip.add(key)
                else:
                    own[key] = [t, INF, None, key]
                    q.append(own[key])
            elif key in own:
                own.pop(key)[1] = t
            elif key not in skip and held is not None:
                if held[2] is not None and pend(held[2]) and not (keep and t > held[0]):
                    q.remove(held)
                else:
                    held[1] = max(t, held[0] + KEY_GAP)
        ak = self.roles["attack"]
        att = min(t for t, key, up in ev if key == ak and not up)
        ch, face, short, mine = alone(q), ex.side, INF, True
        moves = {t for t, key, _ in ev if key in K}
        for i, (when, to) in enumerate(ch):
            if when > att:
                if to == side and when not in moves:       # (the old arrow comes up only then, or ours goes down: by the plan, and it stays there while the shot waits)
                    short, mine = when - att + self.turn_s, False
                    break
                continue
            if not to or to == face:
                continue
            end = ch[i + 1][0] if i + 1 < len(ch) else INF
            least = self.turn_s if end >= att or end > first else ex.step
            most = max(free_of(when, min(att, end), ex.swings), default=0.0)
            if most > 0 and most >= least - 1e-6:
                face = to
                continue
            face = 0 if most > 0 else face
            if to == side:
                at = next((b for a, b in ex.swings if a <= when < b), when)       # (in a swing: it turns us from its end on)
                mine = not (end >= att and when < first)
                short = least - (min(att, end) - at) if not mine or at > when else INF
        return (0.0, False) if face == side else (max(short, EPS), mine)

    def _schedule(self, h: Handle, intent, ev: list, T: float, swing: float, air: float, body: bool, jumps: bool) -> None:
        ex = self.expect
        h.snap, h.t = ex.state(), T
        ex.serial += 1
        h.serial = ex.serial
        down_t, presses, skip, stays = {}, [], set(), set()
        for t, key, up in sorted(ev, key=lambda e: e[0]):
            if not up:
                if self._down_at(key, t):
                    skip.add(key)                          # (a key that is down already: nothing of it is ours)
                    continue
                e = self._open(key)
                if e is not None and self.keys.pending(e[2]):      # held, its press still to come: this one is it
                    self.keys.cancel(e[2])
                    self.plan[key].remove(e)
                    self._tidy()
                    stays.add(key)
                down_t[key] = t
            elif key in stays:
                continue
            elif key in down_t:
                presses.append((key, down_t.pop(key), t))
            elif key not in skip:                          # a turn: the other walk key's up (a backward shot's: its
                if (isinstance(intent, G.Leap) or h.ends is not None) and self._open(key) is not None:
                    h.let.append((key, self._open(key)))
                self._release(key, t, keep=isinstance(intent, (G.BackShot, G.Leap)))     # held away key's, kept: `_release`)
        presses += [(k, t, INF) for k, t in down_t.items()]
        lag = self._fact("us.takeoff_lag_s", 0.0)
        jk, ak = self.roles.get("jump"), self.roles.get("attack")
        for key, d, u in sorted(presses, key=lambda p: p[1]):
            self._press(key, d, u, h)
            if isinstance(intent, G.BuffCast):
                ex.act(d, self._fact(f"skill.{intent.role.split(':', 1)[-1]}.action_s", swing))
            if key == jk:
                t = ex.jump(d, u, air, lag)
                if t is not None:
                    h.takeoff = t
                    win = lag + 0.05 + self.period if self._measured("us.takeoff_lag_s") else 0.12
                    ex.open.append({"what": "takeoff", "t": t, "until": t + win})
            elif self.fam.get(key) == "attack":
                casts = ex.attack(d, u, swing, self.attack_holds and key == ak)
                h.casts += casts
                win = (self._fact("us.cast_lag_s", 0.15) + 0.2 if self._measured("us.cast_lag_s") else 0.35) + self.period
                ex.open += [{"what": "cast", "t": c, "until": c + win} for c in casts]
        if body:
            ex.last_kind = "jump" if isinstance(intent, G.MOVES) else "shot"
        h.end, h.first = max((e[0] for e in ev), default=T), min((e[0] for e in ev), default=T)
        ex.touched += ex.state() != h.snap
        h.touched = ex.touched

    def _mine(self) -> None:
        self._beats(own=False)

    def _beats(self, own: bool) -> None:
        """Who feeds the board's dead-man: the link's own thread (`own`), or `tick`."""
        if self.link is not None and own != self._own:
            self._own = self.link.own_beat = own
            if not own:
                self._beat_t = None

    def _react(self) -> float:
        return self.hz.between(self.hcfg.react_min_s, self.hcfg.react_max_s)

    def _release_pause(self) -> float:
        return self.hz.between(self.hcfg.release_min_s, self.hcfg.release_max_s)
