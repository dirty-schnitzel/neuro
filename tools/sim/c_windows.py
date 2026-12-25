"""Simulator plan, measurement C, part 1: IS THE SIMULATOR'S WORLD TRUE, WHATEVER THE PLAYER DOES? The world of tests/arena_floors.py (`Floors`)
without the brain and the Motor: started from a recorded moment, fed the user's OWN KEYS, its kills held against what happened.

    python tools/sim/c_windows.py K1 [REF K4 M1 M2 N5 JJ2 H1 H2] [--every 5] [--seeds 3] [--variants full,body,mobs,both] [--part a/b] [--tag X]

-> F:/dev/maple-corpus/work/simulator-plan/c/win_<capture>_<variant><tag>.jsonl, one row a window and seed; tools/sim/c_table.py reads them.

A WINDOW. t0 every `--every` s of the capture. The world starts at ts = t0 - `--warm` (0 s) and runs to t0 + 15 + 1.3 s. Counted: the kills whose
KILLING CAST'S KEY went down in [t0, t0 + H) - the same clock on both sides, so a star still in flight at H is no edge case. Real kill = an EXP step
(S2/casts_<capture>.pkl, `kills`), its key = the cast it was given to (0.08-0.9 s before the step); without a cast: the step - 0.55 s.
CLOCK. The world's time is the PICTURE's (the capture's frame times); a key of time k acts at k + the capture's own delay (mv_g_model.Track1.lag, its
level jumps' median; on card captures the keys were already moved to REF's clock: mv_i0_card). `us.takeoff_lag_s` = that delay.
OUR BODY AT ts   nav/body.Follow beside the tracker for the 1.5 s before (the middle copy: place, speeds, keys held); else the tracker's place alone; none: skipped.
    Our facing = the last walk key; the swing under way = the last real cast's (mv S2's time + its swing). Speed / swing: the buffs as they ran.
THE MOBS AT ts   every CONFIRMED track (6 frames live or hit; one mob under two ids is joined) seen live then (or hidden for under 2 s): kind, x, node. Its walk goes on: the way and age of the leg it is on, the rest of it drawn from the
    world's own leg lengths given that age. BLOWS TAKEN = the casts of ours that hit it before (chains; a cast with no reaction is none); its total is drawn from
    the world's own table given that it lives. A mob hit in the last seconds is held / comes as the world has it.
STARS IN FLIGHT AT ts are carried over: a real cast whose star (by the world's flight line) lands after ts lands on its real target.
MOBS THAT APPEAR (born, or come into the picture) are put in when and where the tracker first saw them. NO births of the world's own.
DEATHS NOT OURS (`foreign`: a track that died with no EXP step of ours) are imposed at their time.
LEFT OUT windows: a plain throw (no MP; the world has none) from 1 s before ts on; our place unknown at ts; LEFT_OUT of replay_body.
VARIANTS  full  our body and the mobs move by the world's rules
          body  our body is put where the tracker had it at every step (no throw); the mobs are the world's
          mobs  the mobs are put where the tracker had them as long as it saw them; our body is the world's
          both  both: what is left is the throw, the blows and the cast rule
          donor  as full, but an unhit mob walks as a REAL mob did at another, random moment of the capture (its way over the 0.35 s before the same, its
                 steps mirrored where needed, at least 4 s after any hit, turned back at the floor's ends): walks that are true in kind but not the
                 ones the user saw and aimed at. What `full` loses and `donor` loses too is the price of feeding keys to other walks, no fault of the rules
          +need a mob the user really killed has exactly its real blows left (e.g. "full+need")"""
import argparse
import bisect
import collections
import ctypes
import json
import math
import pickle
import random
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests", "tools/nav", "tools/brain", "")]
import numpy as np  # noqa: E402

import replay_body as RB  # noqa: E402

k_ = ctypes.windll.kernel32
k_.GetCurrentProcess.restype = ctypes.c_void_p
k_.SetPriorityClass(ctypes.c_void_p(k_.GetCurrentProcess()), 0x40)

from arena_floors import BORN_S, COME_S, DT, HELD_S, WHOSE, Floors  # noqa: E402,F401
from neuro.config import Body as Rules, Events  # noqa: E402
from neuro.nav.body import AIR, ROPE, STAND, Body, KeyLog, Terrain  # noqa: E402

OUT = Path("F:/dev/maple-corpus/work/simulator-plan/c")
S2 = Path("F:/dev/maple-corpus/work/movement-plan/S2")
WARM, LONG, TAIL = 0.0, 15.0, 1.3
LIVE = ("live", "hit", "tentative")
WHO = {"REF": ("recorded/Beeperz-2026-12-10", None, ("Haste", "Claw Booster")), "K1": ("recorded/Beeperz-2026-12-22", None, ("Haste", "Claw Booster")),
       "K4": ("recorded/Beeperz-2026-12-22", None, ("Haste", "Claw Booster")), "M1": ("recorded/Beeperz-2026-11-26", None, ("Haste", "Claw Booster")),
       "M2": ("recorded/Beeperz-2026-11-26", None, ("Haste", "Claw Booster")), "N5": ("recorded/Neuralz-2026-12-22", None, ()),
       "H2": ("recorded/Neuralz-2026-12-22", None, ()), "H1": ("recorded/Neuralz-2026-12-22", None, ()), "JJ2": ("recorded/JenkinsJob2-2026-12-10", 48, ())}
ROLE = {"space": "attack"}


def own_blows(names) -> dict:
    """tools/brain/world_blows.py's rule on these captures: {kind: {casts that hit a kill: kills}}"""
    n = collections.defaultdict(collections.Counter)
    for c in names:
        d = pickle.loads((S2 / f"casts_{c}.pkl").read_bytes())
        for k in d["kills"]:
            h = sum(not d["casts"][i]["dry"] for i in k.get("chain") or ())
            if (k.get("sure") or 0) >= 1 and h:
                n[int(k.get("kind") or k.get("ekind") or 0)][h] += 1
    return {k: dict(v) for k, v in n.items() if k and sum(v.values()) >= 5}


class World(Floors):
    """`Floors` with nobody playing: `begin` sets the state, `play` feeds the keys."""

    def __init__(self, name, map_id):
        who, power, active = WHO[name]
        super().__init__(who, power=power, map_id=map_id, active=active, seed=1)
        if name in ("M1", "M2"):
            self.blows = own_blows(("M1", "M2"))
        self.camera = SimpleNamespace(run=lambda *a: None)
        self.flight = (self.cfg.events.flight.get(self.reg.get("us.weapon_class")) or {}).get("hit", (0.57, 0.0013))
        self.exp_of = {int(k): int(self.reg.get(f"mob.{k}.exp") or 0) for k in set(self.graph.spawn_kind.tolist())}

    def _mob(self, i, kind, x, y, node, left, hits):
        b = self.reg.get(f"mob.{kind}.body_box") or [-25, -40, 25, 0]
        fly = bool(self.reg.get(f"mob.{kind}.fly"))
        p = self.nav.platforms[node]
        return {"id": i, "kind": kind, "sp": -1, "x": x, "y": y if fly else p.y_at(p.clamp(x)), "home": x, "hy": y, "node": node, "fly": fly, "hits": hits,
                "left": left, "state": "live", "until": 0.0, "dir": 0, "way": 0, "leg_until": 0.0, "comes_until": 0.0, "back": 0, "aggro": False,
                "died": -9.0, "half": float(max(-b[0], b[2], 0)), "body": (float(b[0]), float(b[1]), float(b[2])),
                "v": float(self.reg.get(f"mob.{kind}.speed") or 60.0)}

    def begin(self, ts, rng, body, keys_down, facing, swing, holds, log0, mobs, sw):
        self.rng = rng
        self.wt = self.now[0] = ts
        self.log = KeyLog()
        for e in log0:
            self.log.key(*e)
        for h in holds:
            self.log.hold(*h)
        q = Body(self.body.map, self.log, body.motion, body.lag)
        for a in Body.__slots__:
            if a not in ("map", "log", "c"):
                setattr(q, a, getattr(body, a))
        q.held, q.t = dict(body.held), ts
        self.body = self.sim.b.__dict__["q"] = q
        self.sim.b.__dict__["q"] = q
        self.reg.put("us.takeoff_lag_s", body.lag, "s", "the capture's")
        self.down, self.facing, self.belief = set(keys_down), facing, facing
        self._last_walk = None
        self.swing_until, self.takeoff_at, self.sw = swing, None, sw
        self.hp = self.hp_max = self.mp = self.mp_max = 10 ** 8
        self.safe_until, self.todo, self.hurt, self.thrown = ts + rng.random() * 1.5, [], [], False
        self.mobs = mobs
        self.last_round = self.next_round = math.inf
        self.deaths_since, self.waiting = 0, False
        self.casts, self.touches, self.landings, self.firsts, self._early, self.jumps = [], [], [], [], [], []
        self.exp_steps, self.dead_ids, self.done = [], [], []
        self.kills = self.hits_taken = 0
        self.node = q.node if q.mode == STAND and q.node in self.nav.platforms else self.node
        self.next_drop = math.inf
        self.pose = self.herd = self.lend = None

    def _cast(self, t, held):                   # Floors' rule word for word, without the brain's notes; the star knows its cast
        swing = self.sw(t)
        self._swing(t, swing)
        rec = {"t": t, "held": held, "facing": self.facing, "target": None, "ground": 0, "home": True, "d": None}
        self.casts.append(rec)

        def take():
            hit = self._in_band(rec["facing"])
            b = self.sim.b
            rec.update(x=round(b.x, 1), y=round(b.y, 1), place=b.state)
            if hit is None:
                return
            m, d = hit
            rec["target"], rec["d"] = m["id"], round(d, 1)
            self._later(t + self.flight[0] * swing + self.flight[1] * d, lambda: self._star(m, rec))
        self._later(t + (0.0 if held else float(self.reg["us.takeoff_lag_s"])), take)

    def _star(self, m, rec):
        k = self.kills
        rec["landed"] = round(self.wt, 3)
        was = m["state"]
        self._land(m)
        rec["did"] = "dead already" if was == "dying" else "kill" if self.kills > k else "miss" if m["state"] != "hit" or m["until"] < self.wt + HELD_S - 1e-6 else "hit"
        if self.kills > k:
            self.done.append((rec["t"], m["id"], m["kind"], m["hits"]))

    def _touch(self, t, m):                     # (no knock with our body put by the tracker)
        if self.pose is not None:
            self.safe_until = t + 1.5
            hit = self.rng.random() < self.HIT_SHARE
            self.touches.append((t, hit))
            self.hits_taken += hit
            return
        super()._touch(t, m)

    def _move(self, t):
        super()._move(t)
        if self.pose is not None:
            self.pose(t)

    def _mobs_step(self, t, dt):
        was = [(m, m["x"], m["state"]) for m in self.mobs] if self.lend else ()
        super()._mobs_step(t, dt)
        for m, x, st in was:
            if m["state"] == "live" and st == "live" and t >= m["comes_until"]:
                self.lend(m, x, t)
        if self.herd is not None:
            self.herd(t)


# ---------------------------------------------------------------------------------------------------- the recording
class Tape:
    def __init__(self, name):
        if name == "H1":
            import c_h1
            self.r = c_h1.Rec1(Rules())
        else:
            self.r = RB.Rec(name, Rules())
        self.name = name
        r = self.r
        self.cp, self.c, self.T = r.tr.cap, r.tr.c, r.T
        self.w = 21 if float(np.median(np.diff(self.T))) < 0.02 else 10     # the frames of 0.35 s
        self.map_id = int(self.cp.stay["map"])
        d = pickle.loads((S2 / f"casts_{name}.pkl").read_bytes()) if name not in ("H1", "H2") else pickle.loads((OUT / f"casts_{name}.pkl").read_bytes())
        self.casts, self.kills, self.hits = d["casts"], d["kills"], d["hits"]
        self.ct = [c["t"] for c in self.casts]
        self.att = [(e[0], e[1], e[2]) for e in sorted([(a, "attack", True) for a, b in self.c.pr.get("space", [])] + [(b, "attack", False) for a, b in self.c.pr.get("space", []) if b is not None])]
        self.keys = sorted(list(r.log.ev) + self.att)
        self.kt = [k[0] for k in self.keys]
        self.buffs = sorted(t for v in self.c.buff.values() for t in v)
        plain = "q" if name == "JJ2" else "c"
        self.plain = sorted(a for a, b in self.c.pr.get(plain, []))
        self.left_out = RB.LEFT_OUT.get(name, ())
        self._tracks()
        for c in self.casts:
            c["tg"] = self.rid(c["tg"])
        for k in self.kills:
            k["mob"] = self.rid(k["mob"])
        self._real()

    def _tracks(self):
        tr = {}
        for i, ms in enumerate(self.cp.mobs):
            for m in ms:
                tr.setdefault(m[0], [m[1], [], [], [], [], []])
                v = tr[m[0]]
                v[1].append(i), v[2].append(m[2]), v[3].append(m[3]), v[4].append(m[4] or 0), v[5].append(m[5])
        self.tr, self.root = {}, {}
        cam = self.cp.cam
        ends = sorted(((v[1][max(k for k, z in enumerate(v[5]) if z in LIVE)], i) for i, v in tr.items() if "dying" not in v[5] and sum(z in ("live", "hit") for z in v[5]) >= 6))
        for f1, i in ends:                                      # one mob under two ids: joined (ended in the picture, another of its kind there within 2 s)
            v = tr[i]
            k = v[1].index(f1)
            best = min(((abs(u[2][0] - v[2][k]), j) for j, u in tr.items() if j != i and u[0] == v[0] and -0.3 < self.T[u[1][0]] - self.T[f1] < 2.0 and u[1][0] > v[1][0]
                        and abs(u[2][0] - v[2][k]) < 120 and abs(u[3][0] - v[3][k]) < 40 and j not in self.root and sum(z in ("live", "hit") for z in u[5]) >= 6), default=None)
            if best and not np.isnan(cam[f1][0]) and cam[f1][0] + 40 < v[2][k] < cam[f1][0] + 1326:
                self.root[best[1]] = i
        rid = lambda i: rid(self.root[i]) if i in self.root else i  # noqa: E731
        self.rid = rid
        for j in sorted(self.root, key=lambda j: tr[j][1][0]):
            a, b = tr[rid(j)], tr.pop(j)
            k = bisect.bisect_left(a[1], b[1][0])
            for q in range(1, 6):
                a[q] = a[q][:k] + b[q]
        for i, (kind, f, x, y, n, s) in tr.items():
            live = np.array([z in LIVE for z in s])
            if sum(z in ("live", "hit") for z in s) < 6:       # (never confirmed: a flicker of the finder, no mob)
                continue
            f = np.array(f)
            dy = [k for k, z in enumerate(s) if z == "dying"]
            self.tr[i] = SimpleNamespace(id=i, kind=int(kind), f=f, x=np.array(x, float), y=np.array(y, float), n=np.array(n), s=s, live=live, lf=f[live],
                                         t0=float(self.T[f[live][0]]), t1=float(self.T[f[-1]]), died=float(self.T[f[dy[0]]]) if dy else None)
        self.order = sorted(self.tr.values(), key=lambda v: v.t0)

    def _real(self):
        self.real = []
        for k in self.kills:
            kind = k.get("kind") or k.get("ekind")
            t = self.casts[k["cast"]]["t"] if k["cast"] is not None else k["t"] - 0.55
            self.real.append((float(t), k["mob"], int(kind or 0), float(k["exp"])))
        self.real.sort(key=lambda z: z[0])
        ours, loose = {k["mob"] for k in self.kills}, [k["t"] for k in self.kills if k["mob"] is None]
        self.foreign = {v.id: v.died for v in self.tr.values() if v.died is not None and v.id not in ours and not any(-0.5 <= v.died - t <= 0.9 for t in loose)}
        self.blow = collections.defaultdict(list)               # mob -> the casts of ours that hit it
        for c in self.casts:
            if c["how"] in ("kill", "react") and c["tg"] is not None:
                self.blow[c["tg"]].append(c)
        self.last = {k["mob"]: self.casts[k["cast"]]["t"] for k in self.kills if k["mob"] is not None and k["cast"] is not None}

    def donors(self):
        """{way: [(track, its sample k)]} every 0.5 s of the confirmed tracks; way 0 / 1 (a walk to the left is mirrored)"""
        if not hasattr(self, "_don"):
            self._don = {0: [], 1: []}
            for v in self.tr.values():
                hits = [c["t"] for c in self.blow.get(v.id, ())]
                for k in range(self.w, len(v.f) - 60, 30):
                    if not v.live[k] or v.f[k + 60] - v.f[k] > 62 or v.f[k] - v.f[k - self.w] > self.w + 2:
                        continue
                    t = float(self.T[v.f[k]])
                    if any(-1.0 < t - h < 4.0 for h in hits):
                        continue
                    self._don[abs(self.way(v, k - self.w, k))].append((v, k))
        return self._don

    def way(self, v, a, b):
        a, b = max(0, a), min(len(v.f) - 1, b)
        dt = self.T[v.f[b]] - self.T[v.f[a]]
        s = (v.x[b] - v.x[a]) / dt if dt > 0.05 else 0.0
        return 0 if abs(s) < 0.35 * self.speed[v.kind] else 1 if s > 0 else -1

    def lands(self, c, flight):
        return c["t"] + flight[0] * c["sw"] + flight[1] * abs(c["tdx"] or 100.0)

    def follow(self, ts):
        r = self.r
        i1 = int(np.searchsorted(self.T, ts, "right")) - 1
        i0 = int(np.searchsorted(self.T, ts - 1.5))
        if r.place[i1] < 0 or i1 - i0 < self.w:
            return None
        i0 += (i1 - i0) % 2
        b = r.follow(i0, i1 + 1, want=[i1])[2].get(i1)
        if b is None or b.mode != r.place[i1]:
            b = r.seat(i1)
        if b is None:
            return None
        b.run(ts)
        return b


def mobs_at(tape, w, ts, rng, need):
    """-> (the mobs at ts, {id: when, how to put in later})"""
    T, out, later = tape.T, [], []
    i = int(np.searchsorted(T, ts, "right")) - 1
    for v in tape.order:
        if v.t0 > ts + WARM + LONG + 0.5:
            break
        if v.t1 < ts:
            continue
        if v.died is not None and v.died <= ts:
            continue
        j = int(np.searchsorted(v.lf, i, "right")) - 1          # its last live frame up to ts
        if j >= 0 and T[i] - T[v.lf[j]] < (2.0 if j + 1 < len(v.lf) else 0.1):
            out.append(put(tape, w, v, int(np.searchsorted(v.f, v.lf[j])), ts, rng, need, back=True))
        elif j + 1 < len(v.lf) and T[v.lf[j + 1]] < ts + WARM + LONG + 0.5:
            later.append((float(T[v.lf[j + 1]]), v, int(np.searchsorted(v.f, v.lf[j + 1]))))
    return [m for m in out if m is not None], later


def put(tape, w, v, k, t, rng, need, back):
    """Track v at its sample k as a mob of the world at time t."""
    node, x, y = int(v.n[k]), float(v.x[k]), float(v.y[k])
    if node not in w.nav.platforms:
        node = w.nav.below(x, y - 12)
        node = getattr(node, "id", node)
        if node not in w.nav.platforms:
            return None
    casts = tape.blow.get(v.id, ())
    taken = sum(tape.lands(c, w.flight) <= t for c in casts)
    hits = w._hits(v.kind)
    for _ in range(60):
        if hits > taken:
            break
        hits = w._hits(v.kind)
    left = max(1, hits - taken)
    if need and v.id in tape.last and tape.last[v.id] > t - 1.0:
        left = max(1, sum(tape.lands(c, w.flight) > t for c in casts))
    m = w._mob(v.id, v.kind, x, y, node, left, taken + left)
    # its walk: the way over 0.35 s before (a mob that just appears: after), and how long it has gone that way
    T, W = tape.T, tape.w

    def way(a, b):
        return tape.way(v, a, b)
    d = way(k - W, k) if back and k >= 6 else way(k, k + W)
    age, q = 0.0, k - W
    while back and q - W >= 0 and age < 8 and way(q - W, q) == d:
        q -= 6
        age = float(T[v.f[k]] - T[v.f[q]])
    secs, still = w.legs["walk" if d else "stand"]
    a = next((z for s, z in zip(secs, still) if s >= age), still[-1])
    u = rng.random() * a
    m["way"] = m["dir"] = d
    m["leg_until"] = t + max(0.05, next((s for s, z in zip(secs, still) if z <= u), secs[-1]) - age)
    th = max((tape.lands(c, w.flight) for c in casts if tape.lands(c, w.flight) <= t), default=-1e9)
    if t - th < HELD_S + max(COME_S):
        if t < th + HELD_S:
            m["state"], m["until"], m["back"] = "hit", th + HELD_S, 0
        if rng.random() < w.COMES:
            m["comes_until"] = th + HELD_S + rng.choice(COME_S)
            if m["comes_until"] > t:
                m["leg_until"] = m["comes_until"]
    elif v.s[k] == "hit":
        m["state"], m["until"] = "hit", t + 0.3
    return m


def window(tape, w, t0, seed, variant):
    ts, end = t0 - WARM, t0 + LONG + TAIL
    base, need = variant.split("+")[0], variant.endswith("+need")
    b = tape.follow(ts)
    if b is None:
        return "our place"
    rng = random.Random(f"{tape.name} {t0:.2f} {seed}")
    c = tape.c
    lag = tape.r.lag
    j = bisect.bisect_right(tape.kt, ts)
    # the keys as they are at ts on the keys' clock: the presses of the last `lag` are still to act - they are in the log
    down = set()
    for t, k, d in tape.keys[max(0, j - 400):j]:
        (down.add if d else down.discard)(k)
    lastw = next((k for t, k, d in reversed(tape.keys[max(0, j - 4000):j]) if d and k in ("left", "right")), "right")
    lc = next((q for q in reversed(tape.casts[:bisect.bisect_right(tape.ct, ts)])), None)
    swing = lc["t"] + lc["sw"] if lc else -math.inf
    if swing <= ts and "attack" in down and not (lc and swing > ts - 0.3):
        swing = -math.inf
    holds = [h for h in tape.r.log.holds if ts - 3 < h[0] <= ts and not (lc and h[0] > lc["t"] + 0.02 and h[0] < swing)]
    if lc and lc["t"] > ts - 3:
        holds = [h for h in holds if abs(h[0] - lc["t"]) > 0.3] + [(lc["t"], swing)]
    log0 = [e for e in tape.keys[max(0, j - 60):j] if e[1] != "attack"]
    mobs, later = mobs_at(tape, w, ts, rng, need)
    w.begin(ts, rng, b, down, 1 if lastw == "right" else -1, swing, holds, log0, mobs, c.swing)
    w._last_walk = lastw
    if not mobs or not any(w._on_us(m) for m in mobs):
        w.safe_until = ts
    byid = {m["id"]: m for m in mobs}
    for q in tape.casts[bisect.bisect_left(tape.ct, ts - 1.3):bisect.bisect_right(tape.ct, ts)]:
        if q["how"] in ("kill", "react") and q["tg"] in byid and tape.lands(q, w.flight) > ts:
            w._later(tape.lands(q, w.flight), lambda m=byid[q["tg"]], t=q["t"]: w._star(m, {"t": t}))

    def enter(v, k, t):
        m = put(tape, w, v, k, t, rng, need, back=False)
        if m is not None:
            w.mobs.append(m)
    for t, v, k in later:
        w._later(t, lambda v=v, k=k, t=t: enter(v, k, t))

    def foreign(i):
        for m in w.mobs:
            if m["id"] == i and m["state"] != "dying":
                m["state"], m["died"] = "dying", w.wt
                w._later(w.wt + 0.6, lambda m=m: w.mobs.remove(m) if m in w.mobs else None)
    for v in tape.order:
        t = tape.foreign.get(v.id)
        if t is not None and ts < t - 0.18 < end:
            w._later(t - 0.18, lambda i=v.id: foreign(i))
    for t in tape.buffs:
        if ts < t < end:
            w._later(t, lambda t=t: w._swing(t, 0.47) if w.sim.b.state == "ground" and t >= w.swing_until else None)
    T, r = tape.T, tape.r
    if base in ("body", "both"):
        def pose(t):
            i = int(np.searchsorted(T, t, "right")) - 1
            if r.place[i] < 0 or not np.isfinite(r.x[i]):
                return
            q = w.body
            q.mode, q.x, q.y, q.node = int(r.place[i]), float(r.x[i]), float(r.y[i] - r.off), int(r.node[i])
            if q.mode == STAND and q.node not in w.nav.platforms or q.mode == ROPE and not q.node < 0:
                q.mode, q.node = AIR, 0
            q.vx = q.vy = 0.0
        w.pose = pose
    if base in ("mobs", "both"):
        def herd(t):
            i = int(np.searchsorted(T, t, "right")) - 1
            for m in w.mobs:
                v = tape.tr.get(m["id"])
                if v is None or m["state"] == "dying":
                    continue
                k = int(np.searchsorted(v.f, i, "right")) - 1
                if k >= 0 and i - v.f[k] <= 3 and v.live[k]:
                    m["x"], n = float(v.x[k]), int(v.n[k])
                    if n in w.nav.platforms and n != m["node"]:
                        m["node"] = n
                    m["y"] = w.nav.platforms[m["node"]].y_at(w.nav.platforms[m["node"]].clamp(m["x"]))
        w.herd = herd
    if base == "donor":
        don = tape.donors()

        def lend(m, x, t):
            q = m.get("don")
            if q is None or t - q[4] > 0.1 or q[1] >= len(q[0].f) or T[q[0].f[q[1]]] - q[2] > 14:
                d = m["dir"] if q is None or t - q[4] > 0.1 else q[5]
                v, k = rng.choice(don[abs(d)] or don[0] + don[1])
                q = m["don"] = [v, k, float(T[v.f[k]]), t, t, d, x, float(v.x[k]), (tape.way(v, k - tape.w, k) or 1) * (d or 1)]
            v, k = q[0], q[1]
            while k < len(v.f) and T[v.f[k]] - q[2] < t - q[3]:
                k += 1
            q[4], q[1] = t, k
            if k >= len(v.f) or v.s[k] not in ("live", "tentative"):
                q[5], q[1] = tape.way(v, k - tape.w, k - 1) * q[8], 10 ** 9
                m["x"] = x
                return
            nx = q[6] + (float(v.x[k]) - q[7]) * q[8] * m["v"] / tape.speed[v.kind]
            p = w.nav.platforms[m["node"]]
            lo, hi = (p.left + 20, p.right - 20) if p.right - p.left > 60 else ((p.left + p.right) / 2,) * 2
            if not lo <= nx <= hi:
                nx = min(max(nx, lo), hi)
                q[1], q[5] = 10 ** 9, 1 if nx <= lo else -1
            m["x"], m["y"] = nx, p.y_at(nx)
        w.lend = lend
    where, marks = [], [t0 + h for h in (0, 1, 2, 3, 5, 8, 15)]
    ev = [(t, 0, k, d) for t, k, d in tape.keys[j:bisect.bisect_right(tape.kt, end)]] + [(t, 1, None, None) for t in marks] + [(ts + h, 3, h, None) for h in (0.0, 0.5, 1.0, 2.0, 3.0, 5.0)] + [(end, 2, None, None)]
    first, err = {m["id"]: m["x"] for m in mobs}, {}
    fell, motion = None, None
    for t, what, k, d in sorted(ev, key=lambda z: (z[0], z[1])):
        try:
            while w.wt < t - 1e-9:                              # (the speeds follow the user's buffs)
                q = r.motion(w.wt)
                if q != motion:
                    w.body.motion = motion = q
                w._world(min(t, w.wt + 0.25))
        except (RuntimeError, KeyError) as e:
            fell = repr(e)[:60]
            break
        if what == 0:
            w.now[0] = t
            w._key(k, d)
        elif what == 1:
            i = min(int(np.searchsorted(T, t)), len(T) - 1)
            q = w.sim.b
            real = (None if r.place[i] < 0 or not np.isfinite(r.x[i]) else [round(q.x - float(r.x[i]), 1), round(q.y - float(r.y[i] - r.off), 1), int(w.body.mode == r.place[i] and w.body.node == r.node[i])])
            where.append(real)
        elif what == 3:                                         # the unhit mobs against the tracker: [the world's error, a mob standing still's]
            i = min(int(np.searchsorted(T, t)), len(T) - 1)
            for m in w.mobs:
                v = tape.tr[m["id"]]
                if m["id"] not in first or m["left"] < m["hits"] or m["state"] == "dying" or any(ts - 5 < z["t"] < t for z in tape.blow.get(m["id"], ())):
                    continue
                q = int(np.searchsorted(v.f, i))
                if q < len(v.f) and v.f[q] - i <= 1 and v.live[q]:
                    err.setdefault(k, []).append([round(m["x"] - float(v.x[q])), round(first[m["id"]] - float(v.x[q]))])
    R = lambda x: round(x - t0, 3)  # noqa: E731
    return dict(cap=tape.name, t0=round(t0, 3), seed=seed, v=variant, fell=fell,
                real=[[R(t), m, k, e] for t, m, k, e in tape.real if t0 <= t < t0 + LONG],
                sim=[[R(t), m, k, w.exp_of.get(k, 0), h] for t, m, k, h in w.done if t0 <= t < t0 + LONG],
                rhits=[R(h["t"]) for h in tape.hits if t0 <= h["t"] < t0 + LONG],
                shits=[R(t) for t, h in w.touches if h and t0 <= t < t0 + LONG], touches=[R(t) for t, h in w.touches if t0 <= t < t0 + LONG],
                rcasts=[[R(q["t"]), q["tg"] if q["how"] in ("kill", "react") else None, q["how"], q["tkind"], None if q["tdx"] is None else round(q["tdx"]), q["kind"], None if q["tdy"] is None else round(q["tdy"])] for q in
                        tape.casts[bisect.bisect_left(tape.ct, t0):bisect.bisect_left(tape.ct, t0 + LONG)]],
                scasts=[[R(q["t"]), q["target"], q.get("did"), q["d"], q.get("x"), q.get("y"), q["facing"], q.get("place")] for q in w.casts if t0 <= q["t"] < t0 + LONG],
                where=where, err=err, n0=len(mobs), later=len(later), foreign=sum(1 for t in tape.foreign.values() if t0 <= t < t0 + LONG))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="+")
    ap.add_argument("--every", type=float, default=5.0)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--variants", default="full")
    ap.add_argument("--most", type=int, default=10 ** 9)
    ap.add_argument("--tag", default="")
    ap.add_argument("--warm", type=float, default=0.0)
    a = ap.parse_args(argv)
    global WARM
    WARM = a.warm
    OUT.mkdir(parents=True, exist_ok=True)
    for s in a.caps:
        t = time.perf_counter()
        tape = Tape(s)
        w = World(s, tape.map_id)
        tape.speed = {k: float(w.reg.get(f"mob.{k}.speed") or 60.0) for k in {v.kind for v in tape.tr.values()}}
        print(s, "lag", round(tape.r.lag, 4), "off", tape.r.off, "tracks", len(tape.tr), "foreign deaths", len(tape.foreign), "of", sum(v.died is not None for v in tape.tr.values()),
              "swing", w.reg["us.swing_s"], round(tape.c.swing(tape.T[-1] / 2), 3), "band", w.reg["us.throw_band"], "lip", w.reg.get("us.throw_lip"), "blows", w.blows, "plain", len(tape.plain),
              f"loaded {time.perf_counter() - t:.0f} s", flush=True)
        for v in a.variants.split(","):
            f = open(OUT / f"win_{s}_{v}{a.tag}.jsonl", "w", encoding="utf-8")
            t, n, skip = time.perf_counter(), 0, collections.Counter()
            for t0 in np.arange(tape.T[0] + 4.0, tape.T[-1] - LONG - 2, a.every)[:a.most]:
                k = bisect.bisect_left(tape.plain, t0 - WARM - 1)
                if k < len(tape.plain) and tape.plain[k] < t0 + LONG:
                    skip["plain throw"] += 1
                    continue
                if any(p - 2 < t0 + LONG and t0 - 2 < q for p, q in tape.left_out):
                    skip["left out"] += 1
                    continue
                for seed in range(a.seeds):
                    o = window(tape, w, float(t0), seed, v)
                    if isinstance(o, str):
                        skip[o] += 1
                        break
                    f.write(json.dumps(o, default=float) + "\n")
                    n += 1
            f.close()
            print("  ", s, v, n, "rows", dict(skip), f"{time.perf_counter() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
