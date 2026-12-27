"""PLAN-simulator STEP 5, GATE (a): THE THROW RULE ON THE NINE TAPES. The engine (neuro/sim) fed the user's own keys from a recorded moment on, our body and the mobs held where the
tracker had them (c_windows.py's variant `both`): what is left is the throw, the damage and the cast rule. Kept replays only: no game, no GPU; idle priority. Outputs: simulator-plan/s5/throw/.

    python tools/sim/s5_throw.py run CAPTURE [...] [--first 0] [--seeds 2] [--tag X]     the windows, a row each -> win_<capture>_both<tag>.jsonl (c_windows.py's row)
    python tools/sim/s5_throw.py table [CAPTURE ...] [--tag X]                           simulated / real kills at 15 s beside today's (c/table_both.json) -> table<tag>.json
    python tools/sim/s5_throw.py causes [CAPTURE ...] [--tag X] [--list CLASS]           each cast of a window's first 2 s that took another mob, by cause -> causes<tag>.json

WHAT IS TAKEN FROM c_windows.py: the tape (the keys, the tracks, the real casts and kills), which windows are left out, how a kill is counted (its casting key in the window). WHAT DIFFERS:
the world is the engine's; a mob is held at the height the tracker saw it at (a hop, too: today's test put it on its floor); its HP are the client's less the casts of ours it had taken,
each drawn from the character's calculated damage given that the mob outlived them; one that a cast before the window had killed falls when it fell (today's test let it live on); a
mob that the tracker does not see alive touches nobody (step 5b: `Held._touches`), but the stars still find it, as before: else a kill of ours that comes later than the tape's would be lost; the
characters and the client's numbers are the recording's own (s4_gate.SETS).
THE CLOCK is c_windows.py's: the world's time is the picture's, a key acts `lag` later, the capture's own (Settings.delays.hand)."""
import argparse
import bisect
import collections
import json
import math
import random
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import c_table  # noqa: E402
import c_windows as W  # noqa: E402
import s4_gate as S4  # noqa: E402
from neuro.nav.body import AIR, ROPE, STAND, KeyLog  # noqa: E402
from neuro.sim import rules as R  # noqa: E402
from neuro.sim import world as SW  # noqa: E402
from neuro.sim.settings import Character, Delays, Settings  # noqa: E402
from neuro.sim.sheet import Sheet  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)         # (c_table: means of what these rows leave empty)
OUT = S4.PLAN / "s5" / "throw"
CAPS = ("REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H2", "H1")
EVERY = {"REF": 10.0}                       # s between two windows; else 5
LONG, TAIL, INF = W.LONG, W.TAIL, math.inf
OF = {"H1": "N5", "H2": "N5"}               # whose character
CLOSE = 0.12                                # s: a simulated cast this near a real one is the same key press
SEEN_S = 0.12                               # s after its birth a mob that fades in is first seen (docs/game_rules.md E3)


def sheets(cap: str) -> list:
    """[(from when, the character's sheet)] of a capture."""
    out = []
    for name, (c, profile, changes, before) in S4.SETS.items():
        if c == OF.get(cap, cap):
            out.append((S4.LEVEL_UP_REF if name == "REF, level 34" else 0.0, Sheet(profile, changes, W.WHO[cap][2], S4.skills_then() if before else None)))
    return sorted(out, key=lambda q: q[0])


class Held(SW.World):
    """The engine's world with nobody playing and nothing born: our body and the mobs are where the tape had them at every moment."""

    def __init__(self, tape, sheet):
        self.tape = tape
        prof = W.WHO[tape.name][0]
        super().__init__(Settings(tape.map_id, Character(prof), fill=0, delays=Delays(hand=tape.r.lag)), sheet=sheet)
        self.of: dict = {}                  # mob id -> its track
        self.need, self.needs = False, set()
        self.jumps = sorted(e[0] for e in tape.keys if e[1] == "jump" and e[2])
        ev = [e for q in getattr(tape.cp, "events", ()) for e in (q if isinstance(q, (list, tuple)) else [q]) if isinstance(e, dict) and e.get("ev") == "mob_new" and e.get("how") == "faded in"]
        seen = {tape.rid(e["id"]) for e in ev}
        self.faded = {v.id: v.t0 - SEEN_S + R.FADES_S for v in tape.order if v.id in seen}

    def begin(self, ts, seed, body, down, facing, swing, holds, log0, walk):
        self.reset(seed)
        self._todo.clear()                  # (no round)
        self.t = self._t = ts
        self._grid = self._looked = int(ts / self.step)
        self._looked = int(ts / R.CONTACT_S)
        self.log = KeyLog()
        for e in log0:
            self.log.key(*e)
        for h in holds:
            self.log.hold(*h)
        b = self.body
        b.log = self.log
        for a in type(b).__slots__:
            if a not in ("map", "log", "c", "motion", "lag"):
                setattr(b, a, getattr(body, a))
        b.held, b.t = dict(body.held), ts
        self.down, self.facing, self._walk_last, self.swing_until = set(down), facing, walk, swing
        self.hp = self.hp_max = self.mp = self.mp_max = 10 ** 8
        self.of, self.mobs, self.live, self._copy = {}, {}, 0, None
        self.needs.clear()
        self.where()

    # ---- our body
    def where(self) -> None:
        r, b, i = self.tape.r, self.body, self.frame(self._t)
        if r.place[i] < 0 or not np.isfinite(r.x[i]):
            return
        b.mode, b.x, b.y, b.node, b.vx, b.vy = int(r.place[i]), float(r.x[i]), float(r.y[i] - r.off), int(r.node[i]), 0.0, 0.0
        q = bisect.bisect_right(self.jumps, self._t - self.lag + 0.01)
        off = b.mode == STAND and q and self._t - self.lag - self.jumps[q - 1] < 0.3 and np.any(r.place[i:i + 10] == AIR)      # (his jump key is down: the picture shows it later)
        if off or b.mode == STAND and b.node not in self.map.terrain.floors or b.mode == ROPE and not b.node < 0:
            b.mode, b.node = AIR, 0
        if b.mode == STAND:
            self.node = b.node
        self._copy = None

    def frame(self, t: float) -> int:
        return int(np.searchsorted(self.tape.T, t, "right")) - 1

    def _move(self, t):
        super()._move(t)
        self.where()

    def _cast(self, t, held):
        self.now = self.now._replace(swing=self.tape.c.swing(t))            # (the buffs as they ran)
        super()._cast(t, held)

    def _touches(self, t):
        """Only a mob that the tracker sees alive at t can be on us: one that has died on the tape, or is lost, stays in the window for the stars alone. (It may be seen again: looked for at the
        next frame.)"""
        every = self.mobs
        self.mobs = {i: m for i, m in every.items() if self.seen(m, t) is not None}
        super()._touches(t)
        if len(self.mobs) < len(every):
            self._near_at = min(self._near_at, t + 1 / 60)
        self.mobs = every

    def _touch(self, t, m):                 # (it does not throw us: the tape says where we are)
        self.safe_until = t + R.TOUCH_S
        self.events.append(SW.E.Touch(t, m.id, m.kind.id, self.sheet.touch(m.kind.id, self._touch_luck) is not None, 0, 0.0, 0.0, 0))

    def _due(self, m, star, lands):
        if m.id not in self.needs:
            return super()._due(m, star, lands)
        m.due += 1                          # (--need: every cast takes one of the casts it really took)
        self._spare(m, lands)
        return (1, False), (0, False)

    def moments(self, distance: float, swing: float) -> tuple:
        """When a real cast's stars come to a mob, s after its key, by the engine's own rule."""
        return tuple(self.lag + v for v in R.star_lands(distance, swing, self.sheet.flight))

    # ---- the mobs
    def seen(self, m, t: float):
        """Its track's sample at t; None: not watched then."""
        v = self.of.get(m.id)
        if v is None or m.phase == SW.DYING:
            return None
        i = self.frame(t)
        k = int(np.searchsorted(v.f, i, "right")) - 1
        return k if k >= 0 and i - v.f[k] <= 3 and v.live[k] else None

    def x(self, m, t):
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
            m.lo, m.hi = m.floor.left, m.floor.right
        return m.x

    def y(self, m, t):
        k = self.seen(m, t)
        return super().y(m, t) if k is None else float(self.of[m.id].y[k])

    def put(self, v, k: int, t: float, taken: int, rng) -> object:
        """Track v's mob, as its sample k has it, after `taken` casts of ours; None: its floor is not known."""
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
            left = m.hp_max - sum(n or 0 for _ in range(taken) for n, _ in self.sheet.blows(v.kind, self.sheet.stars[0], rng))
            if left > 0:
                m.hp = m.was = left
                break
        else:
            if taken:
                m.hp = m.was = 1
        self.of[v.id] = v
        if self.need and self.tape.last.get(v.id, -INF) > t - 1.0:
            casts = self.tape.blow.get(v.id, ())
            m.hp = m.was = max(1, len(casts) - taken)
            m.hp_max = max(m.hp, len(casts))
            self.needs.add(v.id)
        return m


class Sides:
    """The two sheets of REF, one of the others."""

    def __init__(self, tape, need: bool = False):
        self.worlds = [(t, Held(tape, s)) for t, s in sheets(tape.name)]
        for _, w in self.worlds:
            w.need = need

    def at(self, t: float) -> Held:
        return next(w for t0, w in reversed(self.worlds) if t >= t0)


def lands(tape, w, c) -> tuple:
    """When a real cast's stars came to its mob, by the engine's own rule."""
    swing = c["sw"]
    return tuple(c["t"] + v for v in w.moments(abs(c["tdx"] or 100.0), swing))


def window(tape, w, t0: float, seed: int):
    ts, end, T = t0, t0 + LONG + TAIL, tape.T
    b = tape.follow(ts)
    if b is None:
        return "our place"
    rng = random.Random(f"{tape.name} {t0:.2f} {seed}")
    j, down = bisect.bisect_right(tape.kt, ts), set()
    for _, k, d in tape.keys[max(0, j - 400):j]:
        (down.add if d else down.discard)(k)
    walk = next((k for _, k, d in reversed(tape.keys[max(0, j - 4000):j]) if d and k in ("left", "right")), "right")
    last = next(iter(reversed(tape.casts[:bisect.bisect_right(tape.ct, ts)])), None)
    swing = last["t"] + last["sw"] if last else -math.inf
    if swing <= ts and "attack" in down and not (last and swing > ts - 0.3):
        swing = -math.inf
    holds = [h for h in tape.r.log.holds if ts - 3 < h[0] <= ts and not (last and h[0] > last["t"] + 0.02 and h[0] < swing)]
    if last and last["t"] > ts - 3:
        holds = [h for h in holds if abs(h[0] - last["t"]) > 0.3] + [(last["t"], swing)]
    w.begin(ts, rng.randrange(1 << 30), b, down, 1 if walk == "right" else -1, swing, holds, [e for e in tape.keys[max(0, j - 60):j] if e[1] != "attack"], walk)
    first = len(w.events)

    def taken(v, t):
        return sum(lands(tape, w, c)[-1] <= t for c in tape.blow.get(v.id, ()))

    def enter(t, v, k):
        w.put(v, k, t, taken(v, t), rng)

    def foreign(t, i):                      # (somebody else's kill)
        m = w.mobs.get(i)
        if m is not None and m.phase != SW.DYING:
            m.x, m.since, m.v, m.until, m.phase, m.died = w.x(m, t), t, 0.0, math.inf, SW.DYING, t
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
        v = tape.tr[m.id]
        if tape.last.get(m.id, INF) <= ts and v.died is not None:
            m.hp = m.due = 1
            w._later(max(ts, v.died), foreign, m.id)
    for c in tape.casts[bisect.bisect_left(tape.ct, ts - 1.3):bisect.bisect_right(tape.ct, ts)]:         # stars in the air
        m = w.mobs.get(c["tg"])
        if c["how"] in ("kill", "react") and m is not None and not w._doomed(m):
            q = [x for x in lands(tape, w, c) if x > ts]
            if q:
                w._later(q[0], w._star, m, -1, w.sheet.stars[0], tuple(q), w._due(m, w.sheet.stars[0], tuple(q)), 1)
    hold = next((float(w.sheet._registry(())[f"skill.{n}.action_s"]) for n in w.sheet.buffs if w.sheet._registry(()).get(f"skill.{n}.action_s")), None)
    for t in tape.buffs:
        if ts < t < end:
            w._later(t, lambda t: w._hold(t, hold or 0.47, "buff") if w.body.mode == STAND and t >= w.swing_until else None)
    fell, motion = None, None
    try:
        for t, k, d in tape.keys[j:bisect.bisect_right(tape.kt, end)] + [(end, None, None)]:
            while w.t < t - 1e-9:
                q = tape.r.motion(w.t)
                if q != motion:
                    w.body.motion = motion = q
                w.run(min(t, w.t + 0.25))
            if k is not None:
                w.key(t, k, d)
    except (RuntimeError, KeyError) as e:
        fell = repr(e)[:60]
    ev = w.events[first:]
    cast = {e.cast: e for e in ev if e.what == "cast"}
    tg = {e.cast: e for e in ev if e.what == "target"}
    at = lambda x: round(x - t0, 3)  # noqa: E731
    inside = lambda t: t0 <= t < t0 + LONG  # noqa: E731
    kills = [(cast[e.cast].t, e) for e in ev if e.what == "kill" and e.cast in cast]
    did = {e.cast: "kill" for _, e in kills}
    touches = [e for e in ev if e.what == "touch" and inside(e.t)]
    return dict(cap=tape.name, t0=round(t0, 3), seed=seed, v="both", fell=fell, real=[[at(t), m, k, e] for t, m, k, e in tape.real if inside(t)],
                sim=[[at(t), e.mob, e.kind, e.exp, e.casts] for t, e in kills if inside(t)], rhits=[at(h["t"]) for h in tape.hits if inside(h["t"])],
                shits=[at(e.t) for e in touches if e.hit], touches=[at(e.t) for e in touches],
                rcasts=[[at(q["t"]), q["tg"] if q["how"] in ("kill", "react") else None, q["how"], q["tkind"], None if q["tdx"] is None else round(q["tdx"]), q["kind"],
                         None if q["tdy"] is None else round(q["tdy"])] for q in tape.casts[bisect.bisect_left(tape.ct, t0):bisect.bisect_left(tape.ct, t0 + LONG)]],
                scasts=[[at(c.t), tg[n].mob if n in tg else None, did.get(n, "hit" if n in tg else None), round(tg[n].distance, 1) if n in tg else None, round(c.x, 1), round(c.y, 1), c.facing,
                         "air" if c.air else "ground", c.held, n in tg and len(tg[n].lands) == 1] for n, c in cast.items() if inside(c.t)],
                where=[], err={}, n0=0, later=0, foreign=sum(inside(t) for t in tape.foreign.values()))


def run(a) -> None:
    for s in a.caps or CAPS:
        t = time.perf_counter()
        tape = W.Tape(s)
        worlds, skip, rows = Sides(tape, a.need), collections.Counter(), []
        for t0 in np.arange(tape.T[0] + 4.0, tape.T[-1] - LONG - 2, EVERY.get(s, 5.0)):
            k = bisect.bisect_left(tape.plain, t0 - 1)
            if k < len(tape.plain) and tape.plain[k] < t0 + LONG:
                skip["a plain throw"] += 1
                continue
            if any(p - 2 < t0 + LONG and t0 - 2 < q for p, q in tape.left_out):
                skip["left out"] += 1
                continue
            for seed in range(a.first, a.first + a.seeds):
                o = window(tape, worlds.at(float(t0)), float(t0), seed)
                if isinstance(o, str):
                    skip[o] += 1
                    break
                rows.append(o)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"win_{s}_both{a.tag}.jsonl").write_text("".join(json.dumps(o, default=float) + "\n" for o in rows), encoding="utf-8")
        print(s, "lag", round(tape.r.lag, 4), len(rows), "rows", dict(skip), f"{time.perf_counter() - t:.0f} s", flush=True)


def table(a) -> dict:
    today = json.loads((W.OUT / "table_both.json").read_text(encoding="utf-8"))
    c_table.OUT, out = OUT, {}
    for s in a.caps or CAPS:
        if not (OUT / f"win_{s}_both{a.tag}.jsonl").exists():
            continue
        o, was = c_table.table(c_table.rows(s, "both", a.tag)), today[s]
        h, g = o["H"][15], was["H"]["15"]
        out[s] = o
        print(f"{s:4s} {o['windows']} windows x {o['seeds']:.0f}  kills {h['sim']}/{h['real']} = {h['kills'][0]:.3f} [{h['kills'][1]:.3f}-{h['kills'][2]:.3f}] (today {g['kills'][0]:.3f}), EXP {h['exp'][0]:.3f}, "
              f"casts {h['casts'][0]:.3f} (today {g['casts'][0]:.3f}), the same mob 0-2 s {o['target']['0-2'].get('same')} (today {was['target']['0-2'].get('same')}), 5-15 s {o['target']['5-15'].get('same')} "
              f"(today {was['target']['5-15'].get('same')}), hits on us {h['hits'][0]}/{h['hits'][1]} (today {g['hits'][0]})", flush=True)
    (OUT / f"table{a.tag}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def causes(a) -> dict:
    """c_causes.py's classes, by the places the game had when it took the key; `gone`: the simulated target was dying already; `killed before`: an earlier simulated cast had killed the real
    target; `none`: the engine found nobody though the real one is in the band."""
    res = {}
    for s in a.caps or CAPS:
        p = OUT / f"win_{s}_both{a.tag}.jsonl"
        if not p.exists():
            continue
        tape = W.Tape(s)
        worlds = Sides(tape)
        C, out, n, L = collections.Counter(), collections.defaultdict(list), 0, []
        for r in map(json.loads, p.read_text(encoding="utf-8").splitlines()):
            if r["seed"] != a.first:
                continue
            for q in r["rcasts"]:
                if q[0] >= 2 or q[1] is None:
                    continue
                n += 1
                z = min(r["scasts"], key=lambda k: abs(k[0] - q[0]), default=None)
                if z is not None and abs(z[0] - q[0]) <= CLOSE and z[1] == q[1]:
                    C["same"] += 1
                    continue
                what, more = why(tape, worlds.at(r["t0"]), r, q, z)
                C[what] += 1
                if more is not None:
                    out[what].append(more)
                L.append((what, r["t0"] + q[0], q, z, more))
        res[s] = dict(n=n, **C, out={k: [len(v), round(float(np.median(v))), round(float(max(v)))] for k, v in out.items()})
        print(s, res[s], flush=True)
        for what, t, q, z, more in L:
            if a.list and what == a.list:
                print(f"    {t:9.2f} real {q} | simulated {z} | {more}")
    tot = collections.Counter()
    for r in res.values():
        tot.update({k: v for k, v in r.items() if k != "out"})
    print("all", dict(tot), "; mismatches", tot["n"] - tot["same"])
    (OUT / f"causes{a.tag}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def why(tape, w, r, q, z) -> tuple:
    if z is None or abs(z[0] - q[0]) > CLOSE:
        return "no cast", None
    if any(k[1] == q[1] and k[0] < z[0] for k in r["sim"]):
        return "killed before", None
    i = min(w.frame(r["t0"] + q[0] + tape.r.lag), len(tape.T) - 1)

    def at(mob):
        v = tape.tr.get(mob)
        if v is None:
            return None
        k = int(np.searchsorted(v.f, i, "right")) - 1
        return (v, k) if k >= 0 and i - v.f[k] <= 3 and v.live[k] else None
    g = at(q[1])
    if g is None or tape.r.place[i] < 0 or not np.isfinite(tape.r.x[i]) or g[0].kind not in w.kinds:
        return "unknown", None
    (v, k), f = g, z[6]
    ux, uy, box, band = float(tape.r.x[i]), float(tape.r.y[i] - tape.r.off), w.kinds[g[0].kind].box, w.now.band
    d, dy = (float(v.x[k]) - ux) * f, float(v.y[k]) - uy
    if abs(dy) > 150:
        return "unknown", None
    lo, hi = (d + box[0], d + box[2]) if f > 0 else (d - box[2], d - box[0])
    x0, x1, up, half, widen = band
    h = half + widen * (min(hi, x1) - x0)
    if lo > x1:
        return "beyond", lo - x1
    if hi < x0:
        return "near", x0 - hi
    if dy + box[1] > -up + h:
        return "low", dy + box[1] + up - h
    if dy < -up - h:
        return "high", -up - h - dy
    if z[1] is None:
        return "none", d
    u = at(z[1])
    if u is None:
        return "gone", None
    e = d - (float(u[0].x[u[1]]) - ux) * f
    return ("tie" if 0 <= e <= 20 else "nearer" if e > 20 else "farther"), e


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["run", "table", "causes"])
    ap.add_argument("caps", nargs="*")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--need", action="store_true", help="a mob the user really killed takes exactly the casts it really took: what the luck of the damage costs")
    ap.add_argument("--tag", default="")
    ap.add_argument("--list")
    a = ap.parse_args()
    {"run": run, "table": table, "causes": causes}[a.what](a)


if __name__ == "__main__":
    main()
