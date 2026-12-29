"""A RECORDING AS THE SIMULATOR'S TOOLS READ IT: `Tape` - the keys on the picture's clock, the mobs' tracks (one mob under two ids joined), the casts of PLAN-movement's S2, the kills and who
made them, our body at a moment. tools/sim/exam_tapes.py makes the exam's tapes of it (neuro/sim/players/tape.py plays them); the measurements of PLAN-simulator read it too.
What this file did besides - the old simulator's world on the user's keys, window by window (letter C) - is in git until 2026-12-28; its results: simulator-plan/c/.

CLOCK. The time is the PICTURE's (the capture's frame times); a key of time k acts at k + the capture's own delay (mv_g_model.Track1.lag, its level jumps' median; on card captures the keys
were already moved to REF's clock: mv_i0_card). A track counts from 6 frames live or hit on; ours or `foreign`: a track that died with no EXP step of ours."""
import bisect
import collections
import ctypes
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests", "tools/nav", "tools/brain", "")]
import numpy as np  # noqa: E402

import replay_body as RB  # noqa: E402

k_ = ctypes.windll.kernel32
k_.GetCurrentProcess.restype = ctypes.c_void_p
k_.SetPriorityClass(ctypes.c_void_p(k_.GetCurrentProcess()), 0x40)

from neuro.config import Body as Rules, Events  # noqa: E402,F401
from neuro.nav.body import AIR, ROPE, STAND, Body, KeyLog, Terrain  # noqa: E402,F401

OUT = Path("F:/dev/maple-corpus/work/simulator-plan/c")
S2 = Path("F:/dev/maple-corpus/work/movement-plan/S2")
LIVE = ("live", "hit", "tentative")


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
