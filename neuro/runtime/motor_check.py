"""`python -m neuro motor-check OUT --character NAME [--arduino PORT] [--only PART ...]` - PLAN-motor step M3: the
Motor's gestures live, on any character (elevated, the game in front, the user watching; a quiet stretch of a long
flat floor). `--only back`: only that part, with the settling, the placing and the end it needs.

No brain and no fighting: a SCRIPT asks the Motor (neuro/motor/: `motor.play`, the anchors, the style file) for a
fixed list of gestures, as a brain will - only at ticks, 30 a second - and the run is recorded so that
tools/brain/m3_grade.py can hold what the game did against the character's facts (track/facts.py: every number of
the gate is calculated from the profile in use, none is written here). The list (config `MotorCheck`):

    place        a walk to where the list fits on the LEVEL stretch of the floor under us (none when it does)
    walk         a walk key down 3 s one way, the swap (one `hold` call: the Motor draws the turn), 3 s back
    turns        4 taps of a walk key, the sides in turn
    jumps        6 jumps in place, one run: each asked with anchor ("free", None) once the one before has begun
    walk_jumps   3 jumps with a walk key down to one side, 3 to the other (the key down a moment before the first:
                 a hop is `us.hop_px` only from the walk's full speed)
    shots        a run of 12 jump-shots at nothing, to the side we do not face (the first one's own turn)
    ground       3 ground shots, the sides in turn (each with its own turn: the facing belief, by the user's eye)
    held         the attack key kept down through 4 casts
    back         12 BACKWARD jump-shots (gestures.BackShot; PLAN-utility step 2a, the user's OK 2026-12-12): 6 hops
                 one way (the stars to the other side), then 6 back. Of each side's 6, 3 fresh - one run, each next
                 asked with ("free", None) once the one before has begun, the gesture pressing the walk key away
                 (B) itself - then 3 walking away: B held `lead_walk_s` (drawn) before each is asked, as
                 `walk_jumps`, the gesture letting it go. The part lays itself out first: its hops go the way the
                 level stretch has room for them, from a spot it walks to (as `place`); a stretch shorter than its
                 reach is said, and it starts at the stretch's end (`back_run` 3: three one way, three back,
                 twice - about half the reach)
    end          nothing asked; nothing may be down

THROUGH THE CARD (`--card`, PLAN-motor M4b: the game on the second PC, seen only through the capture card -
runtime/motor_card.py's loop) the list begins with one more part, after `settle`:

    late         12 jumps in place (`MotorCheck.late_jumps`), each asked once the one before has landed: L = the median
                 of key -> first air look (the key's "sent" time, the look's arrival) less the host's own
                 (`host_takeoff_lag_s`). Set for the rest of the run (`lateness`, `Motor.lateness`): from then on every
                 frame's time handed on is its arrival - L. Outside `late_band_s` the run ends there (stop rule 12); a
                 jump with no take-off in `late_takeoff_s` ends it too (stop rule 11: the picture shows no key's effect)

Between two parts a drawn pause; a part begins once we are seen standing. Before a part that casts, MP under what
its casts cost -> an MP potion first (`Tap("mp")`), else it is said and the part runs (the grader counts only the
presses made with MP for a cast).

WHAT THE SCRIPT DOES AS THE BRAIN WILL (E4, "Expectations, checked by the brain"): the first air frame after a
standing one -> `motor.confirm("takeoff", t)`; an MP step of the attack skill's cost -> `motor.confirm("cast",
t)`; an expectation whose window passed unseen (`motor.missed`) is a log line - never a retry.

SAFETY, as a hunt: the Lie Detector -> every key up, the siren, stopped; HP under the potion line -> an HP potion,
under the stop line with none -> stopped; the game not in front -> every key up, a pause, the part again; we are
not seen for `lost_s` (our tag hidden, or the scene camera lost) -> every key up, the part again once we are seen
standing; a walk key down `edge_px` from the floor's end -> every key up, stopped. It starts only with room on the
floor for its walks, and only where a hunt starts (runner.refuse: a clean map, the native window).

WHERE: the walk's speed and a jump's distance are the facts' only on level ground, so the list is laid on the level
stretch of the floor under us (`View.left` / `right`: its ends; a floor has slopes - Perion Street Corner's long one
is level for 743, 900, 810, 180 and 743 px). The first walk and the first walking jumps go to the side with more of
it, and `place` first walks us to the spot from which the list's farthest steps stay on it. A stretch too short for
that is said and the list is centred on it: what then happens on a slope is left out by the grader (a jump that
does not land at its take-off height, a walk window whose height changes), nothing more. The part `back` is not in
that reach: it lays itself out at its own start (its walks away add to its hops - `_back_reach`), and the grader
judges each of its landings (off the level ground = a row missed).

THE RUN'S FOLDER (`OUT/<date_time>/`): log.txt, ticks.jsonl (a tick a line: the frame's time, `timings.us` = the
tracker's place of us - x, y, stand / air - and the HUD's MP, `timings.check` = the part, `timings.events` =
track/events.py's events), frames, keys.jsonl (the Motor's own: every key at its "sent" time), hook.jsonl (what
this PC's key hook saw - the board's keys as Windows got them; the hook runs in its own process:
`python -m neuro.runtime.keylog`, so it never waits for this one's interpreter), check.json (the facts used, the
list as played: every gesture's anchor, planned presses, casts, the facing believed, the walk keys held when it was asked; what was confirmed and missed; the list asked; the
board's and the Motor's lines).
"""
from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ..motor import gestures as G

ROOT = Path(__file__).resolve().parents[2]
INF = float("inf")
PHASES = ("settle", "place", "walk", "turns", "jumps", "walk_jumps", "shots", "ground", "held", "back", "end")
PARTS = PHASES[2:-1]                    # the parts `--only` may name (settle, place and end come with any)
SEEN_AS = {"takeoff": "take-off", "cast": "cast's MP step"}
FACTS = ("us.speed", "us.jump", "us.walk_speed", "us.jump_speed", "us.air_s", "us.apex_px", "us.hop_px",
         "us.attack_speed", "us.swing_s", "us.throw_px", "us.takeoff_lag_s", "us.cast_lag_s", "game.gravity")


@dataclass
class View:
    """What the script sees of a frame: are we seen, where (the tracker's place: stand / air / rope; map px; the
    ends of the LEVEL stretch of the floor under us, and the floor's own ends - None: the level stretch's), the
    HUD's MP and whether the MP potion's slot holds one."""
    t: float
    seen: bool = False
    place: str | None = None
    x: float | None = None
    y: float | None = None
    left: float | None = None
    right: float | None = None
    mp: int | None = None
    mp_max: int | None = None
    mp_potions: bool | None = None
    floor_left: float | None = None
    floor_right: float | None = None


def phases_of(only=(), card: bool = False) -> tuple:
    """The list as played: every part, or only the parts named (config MotorCheck.only) with settle, place and end,
    in the list's order; through the card (`card`) the part `late` after `settle` (`only` may name it alone). A name
    that is no part -> ValueError."""
    named = tuple(only)
    only = tuple(p for p in only if not (card and p == "late"))
    if bad := sorted(set(only) - set(PARTS)):
        raise ValueError(f"no such part of the list: {', '.join(bad)} (the parts: {', '.join(PARTS)})")
    out = PHASES if not named else tuple(p for p in PHASES if p in only or p not in PARTS)
    return out[:1] + ("late",) + out[1:] if card else out


class Script:
    """The scripted brain (the module's text). `step(view)` once a tick -> False once it is over (`status`: "ok",
    "not started: ...", "stopped: ..."). `motor`: a Motor with a style; `check`: config.MotorCheck; `hz`: the
    Humanizer the waits are drawn from; `cost`: the attack skill's MP a cast; `say(line)`: the log."""

    def __init__(self, motor, check, hz, cost: int, say, card: bool = False):
        self.m, self.c, self.hz, self.cost, self.say = motor, check, hz, cost, say
        self.card = card
        self.list = phases_of(check.only, card)
        self.lateness: float | None = None      # L, once the part `late` has measured it (the card)
        self.late: dict | None = None           # the part `late` as played
        self._downs: list = []                  # our jump key-downs' "sent" times (the keys handed to `step`)
        self.v: View | None = None
        self.status: str | None = None
        self.i, self.attempt, self.gen = 0, 1, None
        self.first: str | None = None           # the side walked first: where the level floor is longer
        self.start_x: float | None = None       # where the list begins (`_settle`; `_place` walks there)
        self.played: list = []
        self.phases: list = []
        self.confirmed = {"takeoff": 0, "cast": 0}
        self.missed: list = []
        self.held_at_end: list | None = None
        self._prev: View | None = None          # the last frame we were seen on
        self._mp_was = None
        self._lost = None
        self._paused = False

    @property
    def phase(self) -> str:
        return self.list[self.i] if self.i < len(self.list) else "done"

    # ---- once a tick -----------------------------------------------------------------------------------------
    def step(self, v: View, keys=None) -> bool:
        """`keys`: our key events sent since the last call (`motor.tick`'s; the part `late` times its jumps by them)."""
        if self.status is not None:
            return False
        if keys:
            jk = self.m.roles.get("jump")
            self._downs += [k["t"] for k in keys if k["key"] == jk and k["down"]]
        self.v = v
        self._see(v)
        if not v.seen:
            self._lost = v.t if self._lost is None else self._lost
            if not self._paused and self.phase != "settle" and v.t - self._lost > self.c.lost_s:
                self.again(f"we are not seen for {v.t - self._lost:.2f} s (our tag or the scene camera)")
            if self._paused or self.phase != "settle":
                return True
        else:
            self._lost = None
            if self._paused:
                self._paused = False
                self.attempt += 1
                self.say(f"seen again -> the part `{self.phase}` starts again (try {self.attempt})")
        if v.seen and v.place == "stand" and v.left is not None and v.right is not None:
            lo = v.left if v.floor_left is None else v.floor_left
            hi = v.right if v.floor_right is None else v.floor_right
            for side in G.WALK:                             # a walk key down towards the floor's end
                room = v.x - lo if side == "left" else hi - v.x
                if side in self.m.held() and room < self.c.edge_px:
                    self.m.release_all()
                    self.status = f"stopped: the floor's end is {room:.0f} px ahead with `{side}` down -> every key up"
                    self.say(self.status)
                    return False
        if self.gen is None:
            self.gen = getattr(self, "_" + self.phase)()
            self.phases.append({"name": self.phase, "attempt": self.attempt, "t0": round(v.t, 4)})
            self.say(f"part `{self.phase}`" + (f" (try {self.attempt})" if self.attempt > 1 else ""))
        try:
            next(self.gen)
        except StopIteration:
            self.phases[-1]["t1"] = round(v.t, 4)
            self.gen, self.i, self.attempt = None, self.i + 1, 1
            if self.status is None and self.i >= len(self.list):
                self.status = "ok"
        return self.status is None

    def again(self, why: str) -> None:
        """Every key up now; the part under way starts again once we are seen (standing)."""
        self.m.release_all()
        self.gen, self._paused = None, True
        self.say(f"PAUSED: {why} -> every key up")

    def _see(self, v: View) -> None:
        """What the Motor expects, seen (E4): a take-off, a cast's MP step; the unseen ones named."""
        p = self._prev
        if v.seen:
            if p is not None and p.place == "stand" and v.place == "air" and v.t - p.t < 0.2:
                self.confirmed["takeoff"] += self.m.confirm("takeoff", v.t) is not None
            self._prev = v
        if v.mp is not None:
            if self._mp_was is not None and self._mp_was - v.mp == self.cost:
                self.confirmed["cast"] += self.m.confirm("cast", v.t) is not None
            self._mp_was = v.mp
        for e in self.m.missed[len(self.missed):]:
            rec = {"what": e["what"], "t": round(e["t"] - self.m.t0, 4), "until": round(e["until"] - self.m.t0, 4),
                   "phase": self.phase}
            self.missed.append(rec)
            self.say(f"expected {SEEN_AS.get(e['what'], e['what'])} of the key at {rec['t']:.2f} s not seen by "
                     f"{rec['until']:.2f} s")

    # ---- the parts' tools ------------------------------------------------------------------------------------
    def _now(self) -> float:
        return self.m.clock()

    def _fact(self, name: str, default: float) -> float:
        v = None if self.m.facts is None else self.m.facts.get(name)
        return default if v is None else float(v)

    def _facing(self) -> str:
        return self.m.expect.facing(self._now()) or self.first or "right"

    def _wait(self, secs: float):
        end = self._now() + secs
        while self._now() < end:
            yield

    def _pause(self):
        yield from self._wait(self.hz.between(*self.c.pause_s))

    def _standing(self):
        """Until we are seen standing `settle_s`."""
        since = None
        while True:
            v = self.v
            if v.seen and v.place == "stand":
                since = v.t if since is None else since
                if v.t - since >= self.c.settle_s:
                    return
            else:
                since = None
            yield

    def _free(self):
        """Until the body is free of what was played (the swing's end, the landing) and no press is to come."""
        while self._now() < self.m.expect.free_at or self.m.busy():
            yield

    def _play(self, intent, anchor=None):
        held = sorted(self.m.want)                          # the walk keys the script holds as it asks (BackShot:
        h = self.m.play(intent, anchor)                     # B held = walking away)
        n = sum(1 for x in self.played if x["phase"] == self.phase and x["attempt"] == self.attempt)
        at = None if h.refused else (h.casts[0] if h.casts else h.t)
        self.played.append({"phase": self.phase, "attempt": self.attempt, "n": n, "intent": intent,
                            "anchor": anchor[0] if anchor else None, "h": h, "asked": self._now(), "held": held,
                            "facing": None if at is None else self.m.expect.facing(at)})
        if h.refused:
            self.say(f"REFUSED {intent}: {h.why}")
        return h

    def _run(self, intents):
        """A run: the first asked now (a reaction), each next with anchor ("free", None) once the one before it
        has begun - the Motor times it from the body's free moment + its own drawn gap."""
        prev = None
        for it in intents:
            if prev is not None and not prev.refused:
                while self._now() < prev.t:
                    yield
                prev = self._play(it, ("free", None))
            else:
                prev = self._play(it)
            yield
        yield from self._free()

    def _top_up(self, casts: int):
        """MP for the part's casts: a potion first when short and there is one."""
        need = casts * self.cost
        for _ in range(3):
            v = self.v
            if v.mp is None or v.mp >= (need if v.mp_max is None else min(need, v.mp_max)):
                break
            if "mp" not in self.m.roles or v.mp_potions is False:
                break
            self.say(f"MP {v.mp}: under the {need} the next {casts} casts cost -> an MP potion first")
            was, end = v.mp, self._now() + self.c.potion_wait_s
            self._play(G.Tap("mp"))
            while self.v.mp is not None and self.v.mp <= was and self._now() < end:
                yield
            yield from self._wait(self.hz.between(*self.c.turn_gap_s))
        v = self.v
        if v.mp is not None and v.mp < need:
            self.say(f"short of MP: {v.mp} of the {need} the next {casts} casts cost - the presses made without MP "
                     "for a cast are not counted")

    # ---- the parts -------------------------------------------------------------------------------------------
    def _settle(self):
        yield from self._standing()
        v, c = self.v, self.c
        if v.left is None or v.right is None:
            self.status = "not started: no room known - we stand on no level stretch of a floor (a slope?)"
            self.say(self.status)
            return
        # how far the list goes from its start, from the facts: to the first side (`far`) and to the other (`near`) -
        # the walks and the walking jumps, those of them in the list (`back` lays itself out: `_back`)
        walk, half = self._fact("us.walk_speed", 150.0), c.walk_jumps // 2
        hop = self._fact("us.hop_px", walk * self._fact("us.air_s", 0.563))
        walks = "walk" in self.list
        drift = walk * (c.walk_s * (c.walk_more - 1) + 0.1) if walks else 0.0  # the two walks' lengths differ by this
        most = walk * (c.lead_walk_s[1] + 0.3) + half * (hop + walk * 0.25)      # the walking jumps, the farthest
        least = walk * c.lead_walk_s[0] + half * hop
        far = walk * (c.walk_s * c.walk_more + 0.1) if walks else 0.0
        near = 0.0
        if "walk_jumps" in self.list:
            far, near = max(far, drift + most), drift + most - least
        lo, hi = v.left, v.right
        best = None
        for first in G.WALK:
            a, b = (near, far) if first == "right" else (far, near)     # the room wanted on our left, on our right
            fits = lo + a <= hi - b
            m = min((hi - b - lo - a) / 2, 0.3 * walk)      # what the stretch has to spare, on both sides
            x = min(max(v.x, lo + a + m), hi - b - m) if fits else (lo + hi) / 2 + (a - b) / 2
            if best is None or (fits, -abs(x - v.x)) > (best[0], -abs(best[1] - v.x)):
                best = (fits, x, first, a, b)
        fits, self.start_x, self.first, a, b = best
        fl, fr = (lo if v.floor_left is None else v.floor_left), (hi if v.floor_right is None else v.floor_right)
        if self.start_x - a < fl + c.edge_px or self.start_x + b > fr - c.edge_px:
            self.status = (f"not started: no room - the floor is x {fl:.0f}..{fr:.0f} and the list goes {a:.0f} px to "
                           f"the left and {b:.0f} to the right of its start: stand on a longer level floor")
            self.say(self.status)
            return
        if "back" in self.list and fr - fl < self._back_reach() + 2 * c.edge_px:
            self.status = (f"not started: no room - the floor is x {fl:.0f}..{fr:.0f} and the part `back` goes "
                           f"{self._back_reach():.0f} px one way: stand on a longer floor")
            self.say(self.status)
            return
        self.say(f"standing at x {v.x:.0f} on a level stretch x {lo:.0f}..{hi:.0f} ({hi - lo:.0f} px); the list goes "
                 f"{far:.0f} px to its first side and {near:.0f} to the other: it starts at x {self.start_x:.0f}, the "
                 f"first walk goes {self.first}"
                 + ("" if fits else " - THE STRETCH IS SHORTER THAN THE LIST: what happens on a slope is not counted"))

    def _walk_to(self, x: float, what: str):
        """A walk key down until we are at `x` (none when we are within `place_tol` of it), then a pause."""
        walk = self._fact("us.walk_speed", 150.0)
        d = x - self.v.x
        if abs(d) <= self.c.place_tol * walk:
            return
        side, sign = ("right", 1.0) if d > 0 else ("left", -1.0)
        self.say(f"walking {side} to {what}, {abs(d):.0f} px")
        self.m.hold({side})
        while (x - self.v.x) * sign > 2 * self.m.period * walk:     # (the key comes up a tick or two later)
            yield
        self.m.hold(set())
        while self.m.held():
            yield
        yield from self._pause()

    def _place(self):
        yield from self._walk_to(self.start_x, "the list's start")

    def _late(self):
        """The card's lateness L from `late_jumps` jumps in place (the module's text)."""
        c = self.c
        jumps = []
        self.late = {"n": c.late_jumps, "jumps": jumps, "L": None}
        for i in range(c.late_jumps):
            yield from self._standing()
            h = self._play(G.Jump(None, False))
            if h.refused:
                self.m.release_all()
                self.status = f"stopped: the part `late`'s jump {i + 1} was refused ({h.why})"
                self.say(self.status)
                return
            j = {"asked": round(self.v.t, 4)}
            jumps.append(j)
            n0 = len(self._downs)
            while len(self._downs) == n0:               # its key-down, as the clock sent it
                yield
            key, prev = self._downs[n0], None
            j["key"] = round(key, 4)
            while True:
                v = self.v
                if v.seen and v.place == "air" and prev is not None and prev.place == "stand" and v.t > key:
                    j["air"], j["lag"] = round(v.t, 4), round(v.t - key, 4)
                    break
                if v.t - key > c.late_takeoff_s:
                    self.m.release_all()
                    self.status = (f"stopped: the jump key at {key:.3f} s (the part `late`'s jump {i + 1}) showed no "
                                   f"take-off in {c.late_takeoff_s:g} s - a key the picture must show and does not "
                                   "(stop rule 11) -> every key up")
                    self.say(self.status)
                    return
                prev = v if v.seen else prev
                yield
            while not (self.v.seen and self.v.place == "stand"):
                yield
            j["landed"] = round(self.v.t, 4)
            self.say(f"the part `late`: jump {i + 1}: key {key:.3f} s -> first air look {j['air']:.3f} s "
                     f"({1000 * j['lag']:.0f} ms)")
        lags = sorted(j["lag"] for j in jumps)
        med = statistics.median(lags)
        L = med - c.host_takeoff_lag_s
        self.late.update(L=round(L, 4), took_off=len(lags), median_s=round(med, 4), min_s=lags[0], max_s=lags[-1])
        lo, hi = c.late_band_s
        line = (f"the card's lateness L = {1000 * L:.1f} ms: key -> first air look median {1000 * med:.1f} ms (min "
                f"{1000 * lags[0]:.0f}, max {1000 * lags[-1]:.0f}; {len(lags)} jumps) less the host's "
                f"{1000 * c.host_takeoff_lag_s:.0f}")
        if not lo <= L <= hi:
            self.late["L"] = None
            self.late["measured"] = round(L, 4)
            self.m.release_all()
            self.status = (f"stopped: the card's lateness {1000 * L:.1f} ms is outside {1000 * lo:.0f}-{1000 * hi:.0f} "
                           "(stop rule 12: the hardware's state - the card's USB cable, the second PC's settings)")
            self.say(line)
            self.say(self.status)
            return
        self.lateness = self.m.lateness = L
        self.say(line + " - set for the rest of the run: every frame's time handed on is its arrival - L")
        yield from self._pause()

    def _walk(self):
        yield from self._standing()
        a, b, c = self.first, G.OTHER[self.first], self.c
        for keys in ({a}, {b}):
            self.m.hold(keys)
            yield from self._wait(2 * self.m.period + self.hz.between(c.walk_s, c.walk_more * c.walk_s))
        self.m.hold(set())
        while self.m.held():
            yield
        yield from self._pause()

    def _turns(self):
        yield from self._standing()
        side = self.first
        for _ in range(self.c.turns):
            h = self._play(G.Turn(side))
            while not (h.refused or h.done):
                yield
            yield from self._wait(self.hz.between(*self.c.turn_gap_s))
            side = G.OTHER[side]
        yield from self._pause()

    def _jumps(self):
        yield from self._standing()
        yield from self._run([G.Jump(None, False) for _ in range(self.c.jumps)])
        yield from self._pause()

    def _walk_jumps(self):
        for side in (self.first, G.OTHER[self.first]):
            yield from self._standing()
            self.m.hold({side})
            yield from self._wait(self.hz.between(*self.c.lead_walk_s))
            yield from self._run([G.Jump(side, True) for _ in range(self.c.walk_jumps // 2)])
            self.m.hold(set())
            while self.m.held():
                yield
            yield from self._pause()

    def _shots(self):
        yield from self._standing()
        yield from self._top_up(self.c.shots)
        side = G.OTHER[self._facing()]
        self.say(f"{self.c.shots} jump-shots: every star should fly {side.upper()}")
        yield from self._run([G.JumpShot(side, False) for _ in range(self.c.shots)])
        yield from self._pause()

    def _ground(self):
        yield from self._standing()
        yield from self._top_up(self.c.ground_shots)
        side = G.OTHER[self._facing()]
        sides = [side if n % 2 == 0 else G.OTHER[side] for n in range(self.c.ground_shots)]
        self.say(f"{self.c.ground_shots} ground shots: the stars should fly " + ", ".join(s.upper() for s in sides))
        for side in sides:
            self._play(G.GroundShot(side))
            yield
            yield from self._free()
            yield from self._wait(self.hz.between(*self.c.turn_gap_s))
        yield from self._pause()

    def _held(self):
        yield from self._standing()
        yield from self._top_up(self.c.held_casts)
        side = G.OTHER[self._facing()]
        self.say(f"the attack key held through {self.c.held_casts} casts: the stars should fly {side.upper()}")
        self._play(G.HeldShot(side, self.c.held_casts, False))
        yield
        yield from self._free()
        yield from self._pause()

    def _back_list(self, side: str) -> list:
        """The part `back` as played: [(the star's side, walking away)] - `back_run` of one side's, the first with
        their stars to `side`, then as many of the other side's, and so on; of each side's half, the first half fresh,
        the rest walking away."""
        n = self.c.back_shots // 2
        left = {s: [False] * (n - n // 2) + [True] * (n // 2) for s in G.WALK}
        out, s = [], side
        while left[s]:
            k = max(1, self.c.back_run)
            out += [(s, w) for w in left[s][:k]]
            left[s] = left[s][k:]
            s = G.OTHER[s]
        return out

    def _back_reach(self) -> float:
        """How far the part `back` goes at most the way its first hops go, from the facts (`_settle`'s way): a fresh
        backward hop = its walk key's own lead before the take-off (0.35 s at most) + a hop; walking away = a walk of
        `lead_walk_s` + 0.3 s (the reaction) + a hop. The farthest run of one way."""
        c, walk = self.c, self._fact("us.walk_speed", 150.0)
        hop = self._fact("us.hop_px", walk * self._fact("us.air_s", 0.563))
        far, s, x = 0.0, None, 0.0
        for side, walking in self._back_list("left"):
            if side != s:
                s, x = side, 0.0
            x += hop + walk * ((c.lead_walk_s[1] + 0.3) if walking else 0.35)
            far = max(far, x)
        return far

    def _back(self):
        yield from self._standing()
        yield from self._top_up(self.c.back_shots)
        v, c, walk = self.v, self.c, self._fact("us.walk_speed", 150.0)
        reach, m = self._back_reach(), 0.3 * walk          # (m: what is kept from the stretch's ends)
        lo, hi = (v.left, v.right) if v.left is not None else (v.x, v.x)
        best = None                                         # the way of its first hops and the spot it starts from
        for way in G.WALK:
            a, b = (lo + m, hi - m - reach) if way == "right" else (lo + m + reach, hi - m)
            fits = a <= b
            x = min(max(v.x, a), b) if fits else (a if way == "right" else b)
            if best is None or (fits, -abs(x - v.x)) > (best[0], -abs(best[1] - v.x)):
                best = (fits, x, way)
        fits, x, way = best
        side = G.OTHER[way]
        self.say(f"the part `back`: {c.back_shots} backward jump-shots reaching {reach:.0f} px {way} at most; on the "
                 f"level stretch x {lo:.0f}..{hi:.0f} they start at x {x:.0f}"
                 + ("" if fits else " - THE LEVEL STRETCH IS SHORTER THAN THE PART: its last hops may land off it "
                    "(the grader judges every landing)"))
        yield from self._walk_to(x, "the part's start")
        seq, i = self._back_list(side), 0
        while i < len(seq):
            s, run = seq[i][0], []
            while i < len(seq) and seq[i][0] == s:
                run.append(seq[i][1])
                i += 1
            fresh, away = run.count(False), G.OTHER[s]
            yield from self._standing()
            self.say(f"{len(run)} backward jump-shots: the hops go {away}, every star should fly {s.upper()} ("
                     f"{fresh} fresh, {len(run) - fresh} walking {away} first)")
            if fresh:
                yield from self._run([G.BackShot(s) for _ in range(fresh)])
            for _ in range(len(run) - fresh):               # walking away: B held, then the gesture (it lets B go)
                self.m.hold({away})
                yield from self._wait(self.hz.between(*c.lead_walk_s))
                self._play(G.BackShot(s))
                yield
                yield from self._free()
            yield from self._pause()

    def _end(self):
        self.m.hold(set())
        end = self._now() + 2.0
        while (self.m.held() or self.m.busy()) and self._now() < end:
            yield
        self.held_at_end = sorted(self.m.held())
        self.say("keys down at the list's end: " + (", ".join(self.held_at_end) or "none"))

    # ---- the record ------------------------------------------------------------------------------------------
    def style_gaps(self) -> dict:
        """The style's two gaps of a run of standing jump-shots at our swing's tier (the medians of the instances
        such a shot is drawn from): `gap` = the body's free moment -> the next jump key-down, `off` = the jump
        key-down -> the attack key-down. A run's cast -> cast gap is `us.swing_s` + the two (E7)."""
        lib, sw = self.m.lib, self._fact("us.swing_s", 0.6)
        p = lib.pool("jump_shot", sw, {"walk": 0, "after": "shot"})
        items = [] if p is None else list(p.items)
        own = [i for i in items if i.get("after") == "shot" and "gap" in i]
        if not own or not items:
            return {"n": 0, "gap": None, "off": None, "swing": sw}
        return {"n": len(own), "gap": round(statistics.median(i["gap"] for i in own), 4),
                "off": round(statistics.median(i["off"] for i in items), 4), "swing": sw,
                "tiers": sorted({round(i["sw"], 3) for i in items})}

    def record(self) -> dict:
        t0 = self.m.t0

        def rt(x):
            return None if x is None or abs(x) == INF else round(x - t0, 4)

        def plain(d):
            return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in (d or {}).items()
                    if isinstance(v, (int, float, str, bool, list)) or v is None}
        gestures = []
        for x in self.played:
            h, it = x["h"], x["intent"]
            gestures.append({
                "phase": x["phase"], "attempt": x["attempt"], "n": x["n"], "kind": type(it).__name__,
                "side": getattr(it, "side", None), "moving": bool(getattr(it, "moving", False)),
                "role": getattr(it, "role", None), "anchor": x["anchor"], "asked": rt(x["asked"]), "held": x["held"],
                "facing": x["facing"], "refused": h.refused, "why": h.why, "cancelled": h.cancelled, "t": rt(h.t),
                "end": rt(h.end), "gap": None if h.gap is None else round(h.gap, 4), "casts": [rt(c) for c in h.casts],
                "takeoff": rt(h.takeoff), "presses": [[e[4], rt(e[0]), rt(e[1])] for e in h.presses],
                "draw": plain(h.draw)})
        return {"status": self.status, "first": self.first, "start_x": self.start_x, "list": list(self.list),
                "phases": self.phases, "gestures": gestures,
                "back_shots": self.c.back_shots if "back" in self.list else 0,
                "back_after_s": self.m.cfg.back_after_s,         # the game frame A must follow the jump key by
                # (config Motor.back_after_s: docs/game_rules.md A4)
                "confirmed": dict(self.confirmed), "missed": list(self.missed), "held_at_end": self.held_at_end,
                "style_gaps": self.style_gaps(), **({"late": self.late, "lateness": self.lateness} if self.card else {})}


# ======================================================================================================= live
class Hook:
    """This PC's key hook in its own process (`python -m neuro.runtime.keylog PATH T0`; time.perf_counter is one
    clock for both processes): the hook never waits for this process's interpreter, which the perception holds."""

    def __init__(self, path: Path, t0: float):
        self.path, self.t0, self.p, self.line, self.stats = path, t0, None, "not started", {}

    def start(self) -> "Hook":
        self.p = subprocess.Popen([sys.executable, "-m", "neuro.runtime.keylog", str(self.path), repr(self.t0)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=str(ROOT),
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.line = self.p.stdout.readline().strip() or "no answer"
        return self

    def stop(self) -> dict:
        if self.p is None:
            return self.stats
        try:
            self.p.stdin.write("\n")
            self.p.stdin.flush()
            self.stats = json.loads(self.p.stdout.readline() or "{}")
            self.p.wait(5)
        except (OSError, ValueError, subprocess.TimeoutExpired) as e:
            self.stats = {"error": repr(e)}
            self.p.kill()
        self.p = None
        return self.stats


def cast_cost(prof, role_key: str, skills: dict | None = None):
    """(the skill on the attack key, its MP a cast at the profile's level) - (None, None) when the files or the
    profile do not give it (track/measure.py reads it the same way)."""
    if skills is None:
        from ..gamedata import load_skills
        skills = load_skills()
    s = next((s for s in prof.skills if s.key and s.key == role_key), None)
    d = None if s is None else prof.skill_data(s.name, skills)
    row = None if d is None or s.level is None else d["levels"].get(str(s.level))
    return (s, int(row["mpCon"])) if row and row.get("mpCon") else (s, None)


def level_stretches(g, node: int, step: float = 5.0) -> list:
    """[(left, right)] of a floor's level stretches (track/graph.Graph `g`, its node `node`): its surface sampled
    every `step` px, the runs of one height (to 0.5 px) at least two samples long - so each end is on the level
    part, at most `step` inside it."""
    import numpy as np
    k = g.index.get(int(node))
    if k is None or k >= len(g.left):
        return []
    lo, hi = float(g.left[k]), float(g.right[k])
    xs = np.unique(np.append(np.arange(lo, hi, step), hi))
    ys = np.asarray(g.surface_y(np.full(len(xs), int(node), np.int64), xs), float)
    out, a = [], 0
    for i in range(1, len(xs) + 1):
        if i == len(xs) or not abs(ys[i] - ys[a]) < 0.5:
            if i - a >= 2 and not np.isnan(ys[a]):
                out.append((float(xs[a]), float(xs[i - 1])))
            a = i
    return out


def view_of(perceiver, obs, t: float, level: dict | None = None) -> View:
    """`level`: a cache of `level_stretches` by node (the caller's, kept over the run)."""
    from ..track.graph import PLACES, STAND
    u = perceiver.us
    p = None if u is None else u.place
    v = View(t, mp=obs.mp_now, mp_max=obs.mp_max, mp_potions=obs.mp_potions)
    if p is None or not u.seen or p.x is None:
        return v
    v.seen, v.place, v.x, v.y = True, PLACES[p.place], p.x, p.y
    g, node = p.g, int(p.node)
    k = g.index.get(node) if p.place == STAND else None
    if k is not None and k < len(g.left):
        level = {} if level is None else level
        if node not in level:
            level[node] = level_stretches(g, node)
        v.floor_left, v.floor_right = float(g.left[k]), float(g.right[k])
        v.left, v.right = next(((a, b) for a, b in level[node] if a <= p.x <= b), (None, None))
    return v


def motor_check(out: Path, cfg, focus: bool = True, frames_every: int = 3, video: bool = False) -> int:
    from .recorder import Recorder
    from .runner import _init_map, _picture, _setup, refuse
    out = Path(out) / f"{datetime.now():%Y%m%d_%H%M%S}"
    rec = Recorder(out, every=frames_every, video=video)
    t0 = time.perf_counter()

    def say(msg):
        rec.say(f"{time.perf_counter() - t0:7.2f}s {msg}")

    rig = _setup(cfg, say, focus)
    if rig is None:
        rec.close()
        return 1
    status = "not started"
    try:
        deadline = time.time() + 180
        while not rig.kb.focused():
            if time.time() > deadline:
                say("timed out waiting for the game")
                return 1
            time.sleep(rig.hz.vary(0.2))
        time.sleep(rig.hz.vary(1.0))
        say(_picture(rig.screen, rig.screen.calibrate()))
        if not _init_map(rig, say, save_to=out):
            return 1
        if (why := refuse(rig)) is not None:
            say(f"NOT STARTED: {why}")
            return 1
        status = _live(rig, rec, t0, say)
    finally:
        rig.screen.close()
        rec.close()
    print(f"-> {out}")
    return 0 if status == "ok" else 2


def _live(rig, rec, t0: float, say) -> str:
    from .. import keyboard
    from ..keyboard import FocusLost, foreground_title, sender_mark, sender_stats
    from ..motor.library import Library
    from ..motor.motor import Motor
    from ..perception.perceiver import Perceiver
    from ..profile import active
    from . import window
    from .pace import speed_line
    from .pace import Pacer, checked_grab
    from .runner import _on_lie, alarm
    cfg, kb, screen, hz = rig.cfg, rig.kb, rig.screen, rig.hz
    c = cfg.check
    prof = active()
    roles = G.roles_of(prof)
    rig.locator.origin = None
    perceiver = Perceiver(cfg, rig.self_tag, rig.kit, lie_detector=rig.lie, locator=rig.locator)
    if perceiver.us is None or perceiver.registry is None:
        say("NOT STARTED: the tracker does not run (no clean scene, no graph of the map): our place and the facts come from it")
        return "not started: no tracker"
    facts = perceiver.registry
    skill, cost = cast_cost(prof, roles.get("attack"))
    if cost is None:
        say(f"NOT STARTED: {prof.path or prof.name} gives no MP cost for the attack skill (its `level`, or the skill "
            "is not in assets/mcw/skills.json)")
        return "not started: no cast cost"
    style = ROOT / "styles" / f"{cfg.motor.style or c.style}.json"
    if not style.exists():
        say(f"NOT STARTED: no style file {style} (tools/brain/style_fit.py builds it)")
        return "not started: no style"
    lib = Library.load(style, seed=cfg.humanize.seed, smooth=cfg.motor.smooth)
    period = 1.0 / cfg.perception.bot_fps
    link = keyboard.sender()
    start = {n: facts.get(n) for n in FACTS}
    say(f"motor-check: {prof.name} ({skill.name}, {cost} MP a cast, the key {'casts again while held' if skill.hold else 'casts once a press'}), "
        f"style {style.name}, the bot looks {cfg.perception.bot_fps} times a second; keys through "
        + (f"the board ({cfg.motor.link_ms:g} ms added to a write: its \"sent\" time)" if link is not None
           else "SendInput - NO BOARD: no gate is measured so (PLAN-motor, the key path)"))
    say("facts of this character (track/facts.py): " + ", ".join(f"{n} {start[n]}" for n in FACTS))
    hook = Hook(rec.out / "hook.jsonl", t0).start()
    say(f"this PC's key hook, in its own process -> hook.jsonl: {hook.line}")
    motor = Motor(kb.send, kb.focused, hz, cfg.humanize, link=link, mcfg=cfg.motor, t0=t0,
                  log_path=rec.out / "keys.jsonl", style=lib, roles=roles, facts=facts, period=period,
                  attack_holds=bool(skill.hold)).start()
    script = Script(motor, c, hz, cost, say)
    say("the list: " + ", ".join(script.list))
    sent0 = sender_mark()
    pacer = Pacer(checked_grab(screen, kb), cfg.perception.bot_fps)
    status, speed, potion_t, hp_was, level = None, [], 0.0, None, {}
    end = time.perf_counter() + c.seconds
    try:
        while status is None:
            if time.perf_counter() >= end:
                status = f"stopped: the run's cap of {c.seconds:g} s (in part `{script.phase}`)"
                break
            try:
                tick0 = time.perf_counter()
                frame, tg = pacer.next()
                t = tg - t0
                obs = perceiver.observe(frame, t, screen.cursor(), keys=motor.tick(t))
                tp = time.perf_counter()
                if perceiver.shadow_error:
                    status = f"aborted: the tracker stopped ({perceiver.shadow_error})"
                    break
                if obs.lie_detector:
                    motor.release_all()
                    _on_lie(rig, say, "LIE DETECTOR on screen -> keys released")
                    status = "STOPPED: lie detector"
                    break
                if obs.hp_now is not None:
                    if hp_was is not None and obs.hp_now < hp_was:
                        say(f"HP {hp_was} -> {obs.hp_now}: we were hit - this stretch is not quiet")
                    hp_was = obs.hp_now
                    if obs.hp < cfg.safety.hp_potion_at and obs.hp_potions and "hp" in roles and t >= potion_t:
                        motor.play(G.Tap("hp", urgent=True))
                        potion_t = t + hz.between(1.5, 3.0)
                        say(f"HP {obs.hp:.0%} -> an HP potion")
                    if obs.hp < cfg.safety.hp_stop and not obs.hp_potions:
                        motor.release_all()
                        status = f"STOPPED: HP {obs.hp:.0%}"
                        alarm()
                        break
                v = view_of(perceiver, obs, t, level)
                going = script.step(v)
                tb = time.perf_counter()
                u = perceiver.us
                timings = {"grab_ms": round(1000 * (tg - tick0)), "perceive_ms": round(1000 * (tp - tg)),
                           "brain_ms": round(1000 * (tb - tp), 2), "total_ms": round(1000 * (tb - tick0)),
                           "us": {"seen": v.seen, "place": v.place, "x": v.x, "y": v.y, "node": int(u.place.node),
                                  "mp": [obs.mp_now, obs.mp_max], "hp": [obs.hp_now, obs.hp_max]},
                           "check": {"phase": script.phase, "attempt": script.attempt},
                           "held": sorted(motor.want), "down": sorted(motor.held()),
                           "events": list(perceiver.our_events or ())}
                if getattr(perceiver, "parts", None):
                    timings["parts"] = perceiver.parts
                speed.append((1000 * (tb - tg), dict(getattr(perceiver, "parts", None) or {})))
                rec.tick(frame, obs, [], script.phase, timings, facts=getattr(perceiver, "facts", None))
                if not going:
                    status = script.status
            except FocusLost as e:
                script.again("the game is not in front")
                say(window.pause_line(e, foreground_title))
                if not window.wait_back(screen, kb.focused, hz, say, lambda: time.perf_counter() < end, e):
                    status = "stopped: the game did not come back in front"
                    break
                say("resumed")
                pacer.reset()
                time.sleep(hz.vary(1.0))
    except Exception as e:                         # noqa: BLE001 - report it; keys are released below
        status = f"aborted: {type(e).__name__}: {e}"
        rec.log.write(traceback.format_exc())
    finally:
        left = sorted(motor.held())
        motor.release_all()
        motor.stop()
        kb.release_all()
        seen = hook.stop()
    say(status)
    late = sorted(motor.late)
    q = (lambda p: round(1000 * late[min(len(late) - 1, int(p * len(late)))], 3)) if late else (lambda p: None)
    board = sender_stats(sent0)
    measure = perceiver.ours[0] if perceiver.ours else None
    out = script.record()
    out.update({
        "status": status, "character": prof.name, "profile": str(prof.path), "map": cfg.perception.map_id,
        "style": style.name, "bot_fps": cfg.perception.bot_fps, "period": period, "board": link is not None,
        "link_ms": cfg.motor.link_ms if link is not None else 0.0, "skill": skill.name, "cost": cost,
        "attack_holds": bool(skill.hold), "roles": roles, "facts_start": start,
        "facts": {n: facts.get(n) for n in FACTS}, "measured": measure.report() if measure else {},
        "fact_lines": measure.lines if measure else [], "held_at_exit": left,
        "late_ms": {"n": len(late), "p50": q(0.5), "p99": q(0.99), "max": q(1.0)}, "motor_line": motor.late_line(),
        "board_line": board, "hook": {"line": hook.line, **seen}, "rate_line": pacer.line()})
    (rec.out / "check.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    say("keys down when the run ended, before the release: " + (", ".join(left) or "none"))
    say(f"confirmed: {out['confirmed']['takeoff']} take-offs, {out['confirmed']['cast']} casts; expected and not seen: "
        f"{len(out['missed'])}; refused gestures: {sum(1 for g in out['gestures'] if g['refused'])}")
    say(motor.late_line())
    if board:
        say(board)
    say(f"the hook: {seen}")
    say(speed_line(speed))
    say(pacer.line())
    return status
