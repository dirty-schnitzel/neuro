"""A RECORDING'S KEYS PLAYED AGAIN IN THE ENGINE, a window of LONG seconds at a time (the simulated mobs walk elsewhere within 2 s, so a whole hunt cannot be fed again). For exam.py.

    tape = Tape.load(path)                              the keys, our body, every mob's track, the real casts, kills and hits, as tools/sim/exam_tapes.py wrote them down from a kept replay
    w = Held(tape, sheet, us=True, mobs=True)           the engine's world with nothing born and nobody playing but the tape. `us`, `mobs`: they are held where the tracker had them
    w = Held(tape, sheet, us=False, mobs=False, lend=True)      ... a mob we have not hit walks as a REAL one did at another moment of the same recording
    row = window(tape, w, t0, seed)                     from the recorded moment t0 on -> the real and the simulated casts, kills, touches (a text: why this window is no use)

THE CLOCK is the picture's (the recording's frame times); a key acts `lag` later, the recording's own.
A KILL counts by its casting key in the window, on both sides: a star still in flight at its end is no edge case.
THE START  our body as nav/body.Follow had it beside the tracker for the 1.5 s before (`bodies`, made with the tape). A mob: every confirmed track seen alive then, or hidden for under 2 s; its HP the client's
less the casts of ours it had taken, each drawn from the character's calculated damage given that it outlived them; one that a cast of before has killed falls when it fell; the stars in the air come down.
MOBS THAT APPEAR LATER come in when and where the tracker first saw them alive. Deaths that are not ours (`foreign`) come at their time. Nothing is born by the engine.
HELD: a mob is held at the height the tracker saw it at (a hop, too). One that the tracker does not see alive touches nobody, but the stars still find it: else a kill of ours that comes later
than the tape's would be lost. A touch does not throw us: the tape says where we are.
FREE (`us`, `mobs` False): the engine's rules from the start on. A mob goes on with the leg it is on, the rest of it drawn given how long it has lasted; one we had hit is held or follows us.
LENT: its way over the 0.35 s before is the same, its steps mirrored where needed, taken at least 4 s after any hit, turned about at its floor's ends. What `free` loses against the recording and `lent` loses
too is the price of feeding keys to other walks (the user aimed at mobs that are elsewhere now), and no fault of the rules: `free` / `lent` is what tells."""
import bisect
import json
import math
import pickle
import random
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from ...nav.body import AIR, ROPE, STAND, Body, KeyLog
from .. import events as E
from .. import rules as R
from .. import world as W
from ..luck import Luck
from ..settings import Character, Delays, Factors, Settings

LONG, TAIL, INF = 15.0, 1.3, math.inf
SEEN_S = 0.12                               # s after its birth a mob that fades in is first seen (docs/game_rules.md E3)
LENT_S, LENT_LOOK_S = 14.0, 1 / 30          # a lent walk is used so long at most; looked up so often
SAFE_BACK_S = 12.0                          # a mob we have hit has given up when we were off its floor for longer


class Tape:
    """name, map_id; T: the frames' times, w: how many are 0.35 s, cam: the picture's corner; lag; place, node, x, y: ours a frame (y: our feet on the map; place -1: not known);
    keys: [(t, role, down)], holds: [(from, until)] of the swings; motions, swings: [(from when, what)]; buffs: when one was cast; plain: a throw without MP; left_out: [(from, until)];
    casts: {"t", "sw" the swing, "tg" the mob, "how", "tkind", "tdx", "tdy", "kind"}; real: [(the killing key's time, mob, kind, EXP)]; steps: [(when the EXP number rose, by how much)];
    hits: when one took HP; tracks: {id: .kind .f .x .y .n .live .lf .t0 .t1 .died}; foreign: {id: when it died, not by us}; last: {id: the key that killed it}; faded: the ids that faded in;
    dies: every death seen, with its place; bodies: {window's start: our body then}."""

    def __init__(self, **kw):
        self.__dict__.update(kw)
        self.ready()

    def ready(self) -> "Tape":
        self.kt, self.ct = [k[0] for k in self.keys], [c["t"] for c in self.casts]
        self.order = sorted(self.tracks.values(), key=lambda v: v.t0)
        self.blow = defaultdict(list)                   # mob -> the casts of ours that hit it
        for c in self.casts:
            if c["how"] in ("kill", "react") and c["tg"] is not None:
                self.blow[c["tg"]].append(c)
        self._jumps = [k[0] for k in self.keys if k[1] == "jump" and k[2]]
        return self

    @classmethod
    def load(cls, path) -> "Tape":
        return cls(**pickle.loads(Path(path).read_bytes()))

    def at(self, steps: list, t: float):
        return steps[max(0, bisect.bisect_right(steps, t, key=lambda q: q[0]) - 1)][1]

    def motion(self, t: float):
        return self.at(self.motions, t)

    def swing(self, t: float) -> float:
        return self.at(self.swings, t)

    def no_use(self, t0: float) -> str | None:
        """Why no window begins at t0."""
        k = bisect.bisect_left(self.plain, t0 - 1)
        if k < len(self.plain) and self.plain[k] < t0 + LONG:
            return "a plain throw"
        if any(a - 2 < t0 + LONG and t0 - 2 < b for a, b in self.left_out):
            return "left out"
        return None if self.bodies.get(t0) is not None else "our place"

    def starts(self) -> list:
        return sorted(self.bodies)

    # ---- the walks to lend
    def way(self, v, a: int, b: int, speed: float) -> int:
        """Which way it went between its samples a and b; 0: it stood."""
        a, b = max(0, a), min(len(v.f) - 1, b)
        dt = self.T[v.f[b]] - self.T[v.f[a]]
        s = (v.x[b] - v.x[a]) / dt if dt > 0.05 else 0.0
        return 0 if abs(s) < 0.35 * speed else 1 if s > 0 else -1

    def donors(self, speeds: dict) -> dict:
        """{0: standing, 1: walking: [(track, its sample k)]}, one every half second of every track, none near a hit."""
        if not hasattr(self, "_donors"):
            self._donors = {0: [], 1: []}
            for v in self.tracks.values():
                hits = [c["t"] for c in self.blow.get(v.id, ())]
                for k in range(self.w, len(v.f) - 60, 30):
                    if v.kind in speeds and v.live[k] and v.f[k + 60] - v.f[k] <= 62 and v.f[k] - v.f[k - self.w] <= self.w + 2 and not any(-1.0 < self.T[v.f[k]] - h < 4.0 for h in hits):
                        self._donors[abs(self.way(v, k - self.w, k, speeds[v.kind]))].append((v, k))
        return self._donors


class Lent:
    """A real mob's walk under one of ours."""
    __slots__ = ("track", "k", "k0", "from_t", "x0", "side", "ratio", "at", "x", "way")


class Held(W.World):
    KEY_STEP_S = 0.0                        # (when in the game's step a recorded key came nobody knows: the recording's own delay is the best there is)

    def __init__(self, tape: Tape, sheet, us: bool = True, mobs: bool = True, lend: bool = False, need: bool = False):
        """`need`: a mob the user really killed takes exactly the casts it really took."""
        self.tape, self.hold_us, self.hold_mobs, self.lend = tape, us, mobs, lend
        super().__init__(Settings(tape.map_id, Character(sheet.prof.name), fill=0, delays=Delays(hand=tape.lag)), sheet=sheet)
        self.of: dict = {}                  # mob id -> its track
        self.lent: dict = {}
        self.need, self.needs = need, set()
        self.speeds = {k: v.v or 60.0 for k, v in self.kinds.items()}
        self.faded = {v.id: v.t0 - SEEN_S + R.FADES_S for v in tape.order if v.id in tape.faded}

    def begin(self, ts: float, seed: int, body, down, facing: int, swing: float, holds, log0, walk: str) -> None:
        self.reset(seed)
        self._todo.clear()                  # (no round)
        self.t = self._t = ts
        self._grid = int(ts / self.step)
        self._looked = int(ts / R.CONTACT_S)
        self.log = KeyLog()
        for e in log0:
            self.log.key(*e)
        for h in holds:
            self.log.hold(*h)
        b = self.body
        b.log = self.log
        for a in Body.__slots__:
            if a not in ("map", "log", "c", "motion", "lag"):
                setattr(b, a, getattr(body, a))
        b.held, b.t = dict(body.held), ts
        self.down, self.facing, self._walk_last, self.swing_until = set(down), facing, walk, swing
        self.hp = self.hp_max = self.mp = self.mp_max = 10 ** 8
        self.of, self.mobs, self.live, self._copy, self.lent = {}, {}, 0, None, {}
        self.needs.clear()
        if self.hold_us:
            self.where()
        else:
            self.node = b.node if b.mode == STAND and b.node in self.map.terrain.floors else self.tape_floor(ts)

    def tape_floor(self, t: float) -> int:
        """The floor we stood on last, on the tape."""
        i, q = self.frame(t), self.tape
        while i > 0 and not (q.place[i] == STAND and int(q.node[i]) in self.map.terrain.floors):
            i -= 1
        return int(q.node[i]) if int(q.node[i]) in self.map.terrain.floors else self.start

    # ---- our body
    def where(self) -> None:
        r, b, i = self.tape, self.body, self.frame(self._t)
        if r.place[i] < 0 or not np.isfinite(r.x[i]):
            return
        b.mode, b.x, b.y, b.node, b.vx, b.vy = int(r.place[i]), float(r.x[i]), float(r.y[i]), int(r.node[i]), 0.0, 0.0
        q = bisect.bisect_right(r._jumps, self._t - self.lag + 0.01)
        off = b.mode == STAND and q and self._t - self.lag - r._jumps[q - 1] < 0.3 and np.any(r.place[i:i + 10] == AIR)      # (his jump key is down: the picture shows it later)
        if off or b.mode == STAND and b.node not in self.map.terrain.floors or b.mode == ROPE and not b.node < 0:
            b.mode, b.node = AIR, 0
        if b.mode == STAND:
            self.node = b.node
        self._copy = None

    def frame(self, t: float) -> int:
        return int(np.searchsorted(self.tape.T, t, "right")) - 1

    def _move(self, t: float) -> None:
        super()._move(t)
        if self.hold_us:
            self.where()

    def _cast(self, t: float, held: bool) -> None:
        self.now = self.now._replace(swing=self.tape.swing(t))              # (the buffs as they ran)
        super()._cast(t, held)

    def _touches(self, t: float) -> None:
        """Held mobs: only one that the tracker sees alive at t can be on us. (It may be seen again: looked for at the next frame.)"""
        if not self.hold_mobs:
            return super()._touches(t)
        every = self.mobs
        self.mobs = {i: m for i, m in every.items() if self.seen(m, t) is not None}
        super()._touches(t)
        if len(self.mobs) < len(every):
            self._near_at = min(self._near_at, t + 1 / 60)
        self.mobs = every

    def _touch(self, t: float, m) -> None:
        if not self.hold_us:
            return super()._touch(t, m)
        self.safe_until = t + R.TOUCH_S
        self.events.append(E.Touch(t, m.id, m.kind.id, self.sheet.touch(m.kind.id, self._touch_luck) is not None, 0, 0.0, 0.0, 0))

    def _due(self, m, star, lands):
        if m.id not in self.needs:
            return super()._due(m, star, lands)
        m.due += 1
        self._spare(m, lands)
        return (1, False), (0, False)

    def moments(self, c: dict) -> tuple:
        """When a real cast's stars came to its mob, by the engine's own rule."""
        return tuple(c["t"] + (self.lag + v) for v in R.star_lands(abs(c["tdx"] or 100.0), c["sw"], self.sheet.flight))

    # ---- the mobs
    def seen(self, m, t: float):
        """Its track's sample at t; None: not watched then, or not held."""
        v = self.of.get(m.id) if self.hold_mobs else None
        if v is None or m.phase == W.DYING:
            return None
        i = self.frame(t)
        k = int(np.searchsorted(v.f, i, "right")) - 1
        return k if k >= 0 and i - v.f[k] <= 3 and v.live[k] else None

    def x(self, m, t: float) -> float:
        if self.lend and not m.follows and m.phase in (W.WALK, W.HOP) and not m.kind.flies:
            return self._walked(m, t)
        k = self.seen(m, t)
        if k is None:
            return super().x(m, t)
        v = self.of[m.id]
        while m.until <= t:                 # (what it does goes on by the rules; where it is does not)
            self._next_leg(m, m.until)
        m.x, m.since, m.up = float(v.x[k]), t, 0.0
        n = int(v.n[k])
        if n != m.node and n in self.map.terrain.floors:
            m.node, m.floor = n, self.map.terrain.floors[n]
            m.lo, m.hi, m.wide = m.floor.left, m.floor.right, False
        return m.x

    def y(self, m, t: float) -> float:
        k = self.seen(m, t)
        return super().y(m, t) if k is None else float(self.of[m.id].y[k])

    def _walked(self, m, t: float) -> float:
        """A lent walk's place at t."""
        q, T, r = self.lent.get(m.id), self.tape.T, m.walks
        if q is None or q.at < m.since - 1e-9:                      # (its own again after a hit: another walk from here)
            q = self.lent[m.id] = Lent()
            q.at, q.x, q.way = t, W.World.x(self, m, t), (m.v > 0) - (m.v < 0)
            self._borrow(m, q)
        while q.at + LENT_LOOK_S <= t + 1e-9:
            q.at += LENT_LOOK_S
            v = q.track
            while q.k < len(v.f) and T[v.f[q.k]] - T[v.f[q.k0]] < q.at - q.from_t:
                q.k += 1
            if q.k >= len(v.f) or not v.live[q.k] or q.at - q.from_t > LENT_S:
                k = min(q.k, len(v.f)) - 1
                q.way = self.tape.way(v, k - self.tape.w, k, self.speeds[v.kind]) * q.side
                self._borrow(m, q)
                continue
            x = q.x0 + (float(v.x[q.k]) - float(v.x[q.k0])) * q.side * q.ratio
            self._led_over(m, x)
            q.x = min(max(x, m.lo), m.hi)
            if q.x != x:                                                                # its floor's end
                q.way = 1 if q.x <= m.lo else -1
                self._borrow(m, q)
        m.phase, m.x, m.since, m.v, m.until = W.WALK, q.x, min(t, q.at), 0.0, INF
        return q.x

    def _led_over(self, m, x: float) -> None:
        """A lent walk over a one-way joint of the floors, or on inside its new one."""
        if m.wide:
            self._inside(m)
        for way, (at, to) in self.joints.get(m.node, {}).items():
            if (x - at) * way > 0:
                self._room(m, to)
                m.lo, m.hi, m.wide = min(m.lo, x), max(m.hi, x), True
                return

    def _borrow(self, m, q: Lent) -> None:
        pool = self.tape.donors(self.speeds)
        q.track, q.k = m.walks.choice(pool[abs(q.way)] or pool[0] + pool[1])
        v = q.track
        q.k0, q.from_t, q.x0 = q.k, q.at, q.x
        q.side, q.ratio = (self.tape.way(v, q.k - self.tape.w, q.k, self.speeds[v.kind]) or 1) * (q.way or 1), m.kind.v / self.speeds[v.kind]

    def put(self, v, k: int, t: float, taken: list, rng, back: bool = True):
        """Track v's mob, as its sample k has it, after those casts of ours (when each was over); None: its floor is not known. `back`: it was there before."""
        node, floors = int(v.n[k]), self.map.terrain.floors
        if node not in floors:
            under = [(f.y(v.x[k]), n) for n, f in floors.items() if f.left <= v.x[k] <= f.right and f.y(v.x[k]) >= v.y[k] - 12]
            if not under:
                return None
            node = min(under)[1]
        if v.kind not in self.kinds:
            return None
        self._next_id = v.id
        self._birth((float(v.x[k]), float(v.y[k]), v.kind, node), t)
        m = self.mobs[v.id]
        m.born, m.solid = -INF, self.faded.get(v.id, -INF)      # (it was there; or it fades in as it did)
        for _ in range(200 if taken else 0):
            left = m.hp_max - sum(n or 0 for _ in taken for n, _ in self.sheet.blows(v.kind, self.sheet.stars[0], rng))
            if left > 0:
                m.hp = m.was = left
                break
        else:
            if taken:
                m.hp = m.was = 1
        self.of[v.id] = v
        if self.need and self.tape.last.get(v.id, -INF) > t - 1.0:
            casts = self.tape.blow.get(v.id, ())
            m.hp = m.was = max(1, len(casts) - len(taken))
            m.hp_max = max(m.hp, len(casts))
            self.needs.add(v.id)
        if not self.hold_mobs:
            self._goes_on(m, v, k, t, max(taken, default=-INF), rng, back)
        return m

    def _goes_on(self, m, v, k: int, t: float, hit: float, rng, back: bool) -> None:
        """What a free mob is doing at t, `hit` its last hit."""
        tape = self.tape
        if m.kind.flies:
            return
        way = tape.way(v, k - tape.w, k, self.speeds[v.kind]) if back and k >= 6 else tape.way(v, k, k + tape.w, self.speeds[v.kind])
        if hit > -INF and self.settings.mobs.follow and m.kind.v:
            i, gone = self.frame(t), 0.0                                                # how long we have been off its floor
            while i > 0 and gone < SAFE_BACK_S and not (tape.place[i] == STAND and int(tape.node[i]) == m.node):
                i -= 1
                gone = t - float(tape.T[i])
            if t < hit + R.HELD_S:
                self._after_us(m, hit)
                m.phase, m.v, m.until, m.hit_at, m.way = W.HELD, 0.0, hit + R.HELD_S, hit, way
                return
            if gone < SAFE_BACK_S:
                m.follows, m.hit_at, m.way = True, hit, way
                side = 1 if self.body.x > m.x else -1
                m.phase, m.towards, m.back, m.may_turn = W.COME, (way or side) == side, 0.0, t + rng.uniform(*R.TURN_S)
                m.left, m.gives_up = (t - gone, max(gone + 0.05, rng.uniform(*R.GIVES_UP_S))) if gone > 0.5 else (None, rng.uniform(*R.GIVES_UP_S))
                self._set_out(m, t, way or side)
                m.turn_at = t
                self._comers.append(m)
                self._come_at = min(self._come_at, t)
                return
        age, q = 0.0, k - tape.w
        while back and q - tape.w >= 0 and age < 8 and tape.way(v, q - tape.w, q, self.speeds[v.kind]) == way:
            q -= 6
            age = float(tape.T[v.f[k]] - tape.T[v.f[q]])
        still, secs = self.legs["walk" if way else "stand"]
        share = -still[min(bisect.bisect_left(secs, age), len(still) - 1)]
        m.way, m.walk_until = way, t + max(0.05, R.drawn_length((still, secs), rng.random() * share) - age)
        self._go(m, t)


def window(tape: Tape, w: Held, t0: float, seed: int):
    if (why := tape.no_use(t0)) is not None:
        return why
    ts, end, T = t0, t0 + LONG + TAIL, tape.T
    b = SimpleNamespace(**tape.bodies[t0])
    rng = random.Random(f"{tape.name} {t0:.2f} {seed}")
    j, down = bisect.bisect_right(tape.kt, ts), set()
    for _, k, d in tape.keys[max(0, j - 400):j]:
        (down.add if d else down.discard)(k)
    walk = next((k for _, k, d in reversed(tape.keys[max(0, j - 4000):j]) if d and k in ("left", "right")), "right")
    last = next(iter(reversed(tape.casts[:bisect.bisect_right(tape.ct, ts)])), None)
    swing = last["t"] + last["sw"] if last else -INF
    if swing <= ts and "attack" in down and not (last and swing > ts - 0.3):
        swing = -INF
    holds = [h for h in tape.holds if ts - 3 < h[0] <= ts and not (last and h[0] > last["t"] + 0.02 and h[0] < swing)]
    if last and last["t"] > ts - 3:
        holds = [h for h in holds if abs(h[0] - last["t"]) > 0.3] + [(last["t"], swing)]
    w.begin(ts, rng.randrange(1 << 30), b, down, 1 if walk == "right" else -1, swing, holds, [e for e in tape.keys[max(0, j - 60):j] if e[1] != "attack"], walk)
    first = len(w.events)

    def taken(v, t):
        return [x for c in tape.blow.get(v.id, ()) if (x := w.moments(c)[-1]) <= t]

    def enter(t, v, k):
        w.put(v, k, t, taken(v, t), rng, back=False)

    def foreign(t, i):                      # (somebody else's kill)
        m = w.mobs.get(i)
        if m is not None and m.phase != W.DYING:
            m.x, m.since, m.v, m.until, m.phase, m.died = w.x(m, t), t, 0.0, INF, W.DYING, t
            w._later(t + m.kind.lies_s, w._gone, i)

    i = int(np.searchsorted(T, ts, "right")) - 1
    for v in tape.order:
        if v.t0 > end - 0.8:
            break
        if v.t1 < ts or v.died is not None and v.died <= ts:
            continue
        q = int(np.searchsorted(v.lf, i, "right")) - 1                          # its last live frame up to now
        if q >= 0 and T[i] - T[v.lf[q]] < (2.0 if q + 1 < len(v.lf) else 0.1):
            w.put(v, int(np.searchsorted(v.f, v.lf[q])), ts, taken(v, ts), rng)
        elif q + 1 < len(v.lf) and T[v.lf[q + 1]] < end - 0.8:
            w._later(float(T[v.lf[q + 1]]), enter, v, int(np.searchsorted(v.f, v.lf[q + 1])))
    for v in tape.order:
        t = tape.foreign.get(v.id)
        if t is not None and ts < t - 0.18 < end:
            w._later(t - 0.18, foreign, v.id)
    for m in list(w.mobs.values()):                                             # one that a cast of before has killed falls when it fell
        v = tape.tracks[m.id]
        if tape.last.get(m.id, INF) <= ts and v.died is not None:
            m.hp = m.due = 1
            w._later(max(ts, v.died), foreign, m.id)
    for c in tape.casts[bisect.bisect_left(tape.ct, ts - 1.3):bisect.bisect_right(tape.ct, ts)]:         # stars in the air
        m = w.mobs.get(c["tg"])
        if c["how"] in ("kill", "react") and m is not None and not w._doomed(m):
            q = [x for x in w.moments(c) if x > ts]
            if q:
                w._later(q[0], w._star, m, -1, w.sheet.stars[0], tuple(q), w._due(m, w.sheet.stars[0], tuple(q)), 1)
    if not w.hold_us and any(abs(w.x(m, ts) - w.body.x) < 60 and abs(w.y(m, ts) - w.body.y) < 60 for m in w.mobs.values()):
        w.safe_until = ts + rng.random() * R.TOUCH_S                            # (a mob is on us: its touch was a moment ago)
    reg = w.sheet._registry(())
    hold = next((float(reg[f"skill.{n}.action_s"]) for n in w.sheet.buffs if reg.get(f"skill.{n}.action_s")), None)
    for t in tape.buffs:
        if ts < t < end:
            w._later(t, lambda t: w._hold(t, hold or 0.47, "buff") if w.body.mode == STAND and t >= w.swing_until else None)
    fell, motion = None, None
    try:
        for t, k, d in tape.keys[j:bisect.bisect_right(tape.kt, end)] + [(end, None, None)]:
            while w.t < t - 1e-9:
                q = tape.motion(w.t)
                if q != motion:
                    w.body.motion = motion = q
                w.run(min(t, w.t + 0.25))
            if k is not None:
                w.key(t, k, d)
    except (RuntimeError, KeyError) as e:
        fell = repr(e)[:60]
    return _row(tape, w, w.events[first:], t0, seed, fell)


def _row(tape, w, ev, t0: float, seed: int, fell) -> dict:
    """What came of it, every time counted from t0."""
    cast, tg = {e.cast: e for e in ev if e.what == "cast"}, {e.cast: e for e in ev if e.what == "target"}
    at = lambda x: round(x - t0, 3)  # noqa: E731
    inside = lambda t: t0 <= t < t0 + LONG  # noqa: E731
    kills = [(cast[e.cast].t, e) for e in ev if e.what == "kill" and e.cast in cast]
    did = {e.cast: "kill" for _, e in kills}
    touches = [e for e in ev if e.what == "touch" and inside(e.t)]
    return dict(cap=tape.name, t0=round(t0, 3), seed=seed, fell=fell, real=[[at(t), m, k, e] for t, m, k, e in tape.real if inside(t)],
                sim=[[at(t), e.mob, e.kind, e.exp, e.casts] for t, e in kills if inside(t)], rhits=[at(t) for t in tape.hits if inside(t)],
                shits=[at(e.t) for e in touches if e.hit], touches=[at(e.t) for e in touches],
                rcasts=[[at(q["t"]), q["tg"] if q["how"] in ("kill", "react") else None, q["how"], q["tkind"], None if q["tdx"] is None else round(q["tdx"]), q["kind"],
                         None if q["tdy"] is None else round(q["tdy"])] for q in tape.casts[bisect.bisect_left(tape.ct, t0):bisect.bisect_left(tape.ct, t0 + LONG)]],
                scasts=[[at(c.t), tg[n].mob if n in tg else None, did.get(n, "hit" if n in tg else None), round(tg[n].distance, 1) if n in tg else None, round(c.x, 1), round(c.y, 1), c.facing,
                         "air" if c.air else "ground", c.held, n in tg and len(tg[n].lands) == 1] for n, c in cast.items() if inside(c.t)],
                foreign=sum(inside(t) for t in tape.foreign.values()))


# ---- one mob after a hit ----------------------------------------------------------------------------------------------------
class Followed(W.World):
    """HOW A MOB FOLLOWS after a hit of ours: one mob from where its hit pose ended, our real path imposed. A stretch: .kind, .x its real x, .mx ours, .same (are we on its floor), .tau (s) by frame,
    .ends of its floor, .vw its walking speed (tools/sim/exam_tapes.py)."""
    _kinds: dict = {}

    def __init__(self, sheet, map_id: int):
        super().__init__(Settings(map_id, Character(sheet.prof.name), fill=0), sheet=sheet)

    def _move(self, t: float) -> None:
        self._t, self._copy = t, None
        self.body.x = self.me

    def play(self, s, seed: int) -> np.ndarray:
        """The mob's x at the stretch's frames."""
        self.reset(0)
        self.luck = Luck(seed)
        self._todo.clear()
        self.events.clear()
        self.safe_until, self.me = INF, float(s.mx[0])
        k = self._kinds.get(s.kind)
        if k is None:
            k = self._kinds[s.kind] = W.Kind(s.kind, json.loads((W.ASSETS / "mobs" / str(s.kind) / "mob.json").read_text(encoding="utf-8")), Factors(), self.settings.mobs.hop)
        self.kinds = {s.kind: k}
        self._birth((float(s.x[0]), 0.0, s.kind, self.start), 0.0)
        m = next(iter(self.mobs.values()))
        lo, hi = (float(v) for v in s.ends)
        m.lo, m.hi = (lo + R.FLOOR_END_PX, hi - R.FLOOR_END_PX) if hi - lo > R.FLOOR_LEAST_PX else ((lo + hi) / 2,) * 2
        m.lo, m.hi = min(m.lo, float(s.x[0])), max(m.hi, float(s.x[0]))
        m.x, m.since, m.v, m.phase, m.until = float(s.x[0]), R.KNOCK_S - R.HELD_S, 0.0, W.HELD, 0.0
        self._after_us(m, -R.HELD_S)
        out, away = np.empty(len(s.tau)), -10 ** 6
        for i, t in enumerate(s.tau):
            self.me, self.node = float(s.mx[i]), m.node if s.same[i] else away
            self.run(float(t))
            out[i] = self.x(m, float(t))
        return out
