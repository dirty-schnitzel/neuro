"""One face for the bot's two hunts (L1, HH: cf_bot_dump.py) and the user's play on the same maps (K1, N5: cf_bot_user.py): the hits, the situation of every look, the
casts, the flights, the ways to another floor, the rope exits. Imported by cf_bot_hits.py and cf_bot_shots.py. ALL FOUR by the same rule, from the place alone.

S(s): T, x, y (map px, holes bridged), ok (our tag seen), pl (s stand, a air, r rope), fl (floor id, joined where two pieces touch), mobs [(id, kind, x, y, half, state, vx)] a look,
      hits, casts, F flights, W ways down / up, E rope exits, play_h (the user's rests left out; the bot had none)
HIT       a fall of the HUD's HP that is not Claw Booster's 30; and an HP RISE short of what the potion gives (L1's pet: 160) = a hit with the pet's potion in the same frame
          (the live log's `hit on us` misses those). contact = the HUD's fall - 0.43 s (cf_hits.py: the damage number comes 0.43 s, 0.30-0.53, before the HUD).
FLIGHT    looks in the air between two stands (0.15 s or more; a hole of the tag under 0.25 s is bridged as the state before it)
CAST      user: mv_s2_lib's (an MP fall, dated to its key). bot: the log's `cast at` lines (the key). Kind by our place: travelling = the flight it was made in (key 0.12 s before the
          take-off .. the landing) comes back to the same floor 0.35 of a full jump (32 px Beeperz, 29 Neuralz) or more from the take-off; in place = less; move = another floor
"""
import bisect
import pickle
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\careful\bot")
MAP = dict(L1=10003061, K1=10003061, HH=10001011, N5=10001011)
WHO = dict(L1="bot, Line 1 (Beeperz)", K1="user, Line 1 (Beeperz)", HH="bot, HHG2 (Neuralz)", N5="user, HHG2 (Neuralz)")
HALF = {14: 27.0, 7: 27.0, 6: 31.0, 9: 36.0, 5: 19.0, 4: 18.0, 13: 29.0, 3: 19.0}
HOP = dict(L1=91.0, K1=91.0, HH=84.0, N5=84.0)
LIVE = ("live", "hit", "tentative")
CONTACT = 0.43


def graph(m):
    from neuro.track.graph import Graph
    return Graph.for_map(m, ROOT / "assets" / "mcw", edges=False)


class S:
    def __init__(self, s):
        self.s = s
        self.bot = s in ("L1", "HH")
        d = self.d = pickle.load(open(OUT / f"{s}.pkl", "rb"))
        g = self.g = graph(MAP[s])
        self.lines = {}
        for n in range(400):
            try:
                lx, ly = g.outline(int(n))[:2]
            except Exception:
                continue
            if len(lx) and lx[-1] - lx[0] > 1:
                self.lines[int(n)] = (np.asarray(lx, float), np.asarray(ly, float))
        self.rep = {n: n for n in self.lines}
        ends = [(n, v[0][k], v[1][k]) for n, v in self.lines.items() for k in (0, -1)]
        for a, xa, ya in ends:
            for b, xb, yb in ends:
                if a < b and abs(xa - xb) <= 6 and abs(ya - yb) <= 8:
                    ra, rb = self.rep[a], self.rep[b]
                    self.rep = {k: (min(ra, rb) if v in (ra, rb) else v) for k, v in self.rep.items()}
        (self._bot if self.bot else self._user)(d)
        self._floors()
        self._segments()
        self._casts()
        self._label()
        for h in self.hits:
            self._one(h)

    # ---- loading
    def _bot(self, d):
        R = [r for r in d["rows"] if r["mode"] not in ("AFTER", "CONTROL", "PAUSED", "STOP") and r["t"] is not None]
        self.R = R
        self.T = np.array([r["t"] for r in R])
        me = np.array([r["me"] if r["me"] else (np.nan, np.nan) for r in R], float)
        pl = np.array([{"stand": "s", "air": "a", "rope": "r"}.get(r["place"], "") for r in R])
        self._xy(me, pl)
        # the mobs: the brain's own list (`track.mobs`). obs.mobs is ANOTHER tracker with ids of its own: only its places stand in where our tag is lost (ids + 100000, so that
        # nothing is joined across the two). The speed = the mob's own places over 0.3 s, as for the user's recordings
        self.mobs, last = [], {}
        for r in R:
            q = [(m[0], m[1], float(m[2]), float(m[3]), float(m[4]), m[5]) for m in r["mobs"]] or \
                [(o[0] + 100000, o[1], float(o[2]), float(o[3]), HALF[o[1]], o[4]) for o in r["omobs"] if (o[7] or 0) < 0.3]
            w = []
            for m in q:
                p = last.get(m[0])
                if p is None or r["t"] - p[0] > 0.6:
                    p = last[m[0]] = (r["t"], m[2], 0.0)
                elif r["t"] - p[0] >= 0.29:
                    p = last[m[0]] = (r["t"], m[2], (m[2] - p[1]) / (r["t"] - p[0]))
                w.append(m + (p[2],))
            self.mobs.append(w)
        self.cam = np.array([r["cam"] or (np.nan, np.nan) for r in R], float)
        self.play = np.ones(len(R), bool)
        self.play_h = float(self.T[-1] - self.T[0]) / 3600
        self.hits, prev = [], None
        full = 160 if self.s == "L1" else 100
        for r in R:
            h = r["hp"]
            if prev is not None and h is not None and h != prev:
                z = h - prev
                if z < 0 and z != -30:
                    self.hits.append(dict(hud=r["t"], size=-z, hidden=False))
                elif 0 < z < full:
                    self.hits.append(dict(hud=r["t"], size=full - z, hidden=True))
            prev = h if h is not None else prev
        ex = [(r["t"], r["exp"]) for r in R if r["exp"] is not None]
        self.exp = [(b[0], b[1] - a[1]) for a, b in zip(ex, ex[1:]) if b[1] != a[1]]
        # the keys as the picture shows them
        self.pr = {}
        op = {}
        for e in d["keys"]:
            k = e["key"]
            if e["down"]:
                op.setdefault(k, e["t"])
            elif k in op:
                self.pr.setdefault(k, []).append((op.pop(k), e["t"]))
        log = (ROOT / "runs" / "card_hunt" / d["run"] / "log.txt").read_text(encoding="utf-8", errors="replace")
        self.log = log
        self.raw = [dict(t=float(a), asked=k, side=1 if q == "right" else -1, mob=int(m), res=r) for a, k, q, m, r in
                    re.findall(r"cast at ([\d.]+) s: (moving jump-shot|jump-shot in place|ground shot|hold[^\n]*?|backward jump-shot) (left|right) at mob (\d+) -> ([^\n]*)", log)]
        self.raw.sort(key=lambda c: c["t"])

    def _user(self, d):
        self.T = d["T"]
        c = d["codes"]
        pl = np.array([{c["STAND"]: "s", c["AIR"]: "a", c["ROPE"]: "r"}.get(int(v), "") for v in d["pl"]])
        self._xy(np.asarray(d["me"], float), pl)
        self.mobs = []
        last = {}
        for i, q in enumerate(d["mobs"]):
            w = []
            for m in q:
                p = last.get(m[0])
                if p is None or self.T[i] - p[0] > 0.6:
                    p = (self.T[i], m[2], 0.0)
                    last[m[0]] = p
                elif self.T[i] - p[0] >= 0.3:
                    p = (self.T[i], m[2], (m[2] - p[1]) / (self.T[i] - p[0]))
                    last[m[0]] = p
                w.append((m[0], m[1], float(m[2]), float(m[3]), HALF.get(m[1], 25.0), m[5], p[2]))
            self.mobs.append(w)
        self.cam = np.asarray(d["cam"], float)
        self.play = np.asarray(d["play"], bool)
        self.play_h = float(np.asarray(d["dt"])[self.play].sum()) / 3600
        self.hits = [dict(hud=float(h["t_hud"]), size=float(h["size"]), hidden=None) for h in d["hits"]]
        self.exp = [(k["t"], k["exp"]) for k in d["kills"]]
        self.pr = d["pr"]
        self.raw = [dict(t=c["t"], asked=c["kind"], side=c["f"], mob=c["tg"], res=c["how"], need=c["need"], user=c) for c in d["casts"]]

    def _xy(self, me, pl):
        self.ok = ~np.isnan(me[:, 0])
        T = self.T
        self.x, self.y = (np.interp(T, T[self.ok], me[self.ok, k]) for k in (0, 1))
        pl = pl.astype(object)
        i = 0
        n = len(pl)
        while i < n:                                               # short holes = the state before
            if pl[i] == "" and i:
                j = i
                while j < n and pl[j] == "":
                    j += 1
                if j < n and T[j] - T[i - 1] < 0.25:
                    pl[i:j] = pl[i - 1]
                i = j
            else:
                i += 1
        self.pl = pl

    def at(self, t):
        return min(len(self.T) - 1, max(0, int(np.searchsorted(self.T, t))))

    def floor_at(self, x, y):
        best, d = -1, 16.0
        for n, (lx, ly) in self.lines.items():
            if lx.min() - 8 <= x <= lx.max() + 8:
                e = abs(float(np.interp(x, lx, ly)) - y)
                if e < d:
                    best, d = self.rep[n], e
        return best

    def ends(self, f):
        v = [self.lines[n][0] for n in self.lines if self.rep[n] == f]
        return (min(q.min() for q in v), max(q.max() for q in v)) if v else (-1e9, 1e9)

    def _floors(self):
        self.fl = np.full(len(self.T), -1)
        c = {}
        for i in np.flatnonzero(self.pl == "s"):
            k = (round(self.x[i]), round(self.y[i]))
            if k not in c:
                c[k] = self.floor_at(*k)
            self.fl[i] = c[k]

    def _segments(self):
        """runs of one state; F flights [i0 the last stand look, i1 the landing look], with the ropes in between"""
        T, pl, n = self.T, self.pl, len(self.T)
        st = np.flatnonzero(pl == "s")
        self.F, self.E = [], []
        for a, b in zip(st, st[1:]):
            if b - a < 2 or T[b] - T[a] < 0.15:
                continue
            mid = pl[a + 1:b]
            rope = (mid == "r").any()
            lost = float((mid == "").mean())
            f = dict(i0=int(a), i1=int(b), t0=float(T[a]), t1=float(T[b]), a=int(self.fl[a]), b=int(self.fl[b]), dy=float(self.y[b] - self.y[a]), dx=float(self.x[b] - self.x[a]),
                     rope=bool(rope), lost=lost)
            if not rope and (mid == "a").mean() < 0.3 and (f["a"] == f["b"] or abs(f["dy"]) <= 5 or T[b] - T[a] > 2.5):
                continue                                            # only a hole of the tag (a change of floor inside one is kept)
            f["land"] = int(b)                                      # the first look with our feet on the ground of floor b: a hit there throws us up again before `i1`
            if not rope and f["a"] != f["b"] and f["b"] >= 0 and f["dy"] > 5:
                for q in range(a + 2, b):
                    if T[q] - T[a] > 0.2 and self.y[q] >= self.y[b] - 25 - max(0.0, 0.0) and self.floor_at(self.x[q], min(self.y[q] + 12, self.y[b])) == f["b"]:
                        f["land"] = q
                        break
            self.F.append(f)
            if rope:
                r = np.flatnonzero(mid == "r") + a + 1
                j = int(r[-1])                                      # the last look on the rope
                k = int(np.argmin(abs(self.g.rope_x - self.x[j]) + 1000 * ((self.g.rope_top - 60 > self.y[j]) | (self.g.rope_bottom + 60 < self.y[j]))))
                f["j"] = j
                top = abs(self.y[j] - self.g.rope_top[k]) <= 25 and self.y[b] - self.g.rope_top[k] < 20
                self.E.append(dict(t=float(T[j]), i=j, top=bool(top), ropek=k, x=float(self.g.rope_x[k]), ytop=float(self.g.rope_top[k]), on=float(T[j] - T[r[0]]), i1=int(b), up=bool(self.y[r[0]] > self.y[j] + 10)))

    def _casts(self):
        self.casts = []
        t0 = [f["t0"] for f in self.F]
        for c in self.raw:
            k = bisect.bisect_right(t0, c["t"] + 0.12) - 1
            f = self.F[k] if k >= 0 and c["t"] <= self.F[k]["t1"] - 0.02 else None
            q = dict(c, f=None if f is None else k)
            if f is None:
                q["kind"] = "ground"
            elif f["rope"] or f["a"] != f["b"]:
                q["kind"] = "move"
            else:
                q["kind"] = "jump" if abs(f["dx"]) >= 0.35 * HOP[self.s] else "place"
            self.casts.append(q)

    def _label(self):
        """the situation of every look (cf_hits.py's order, by eye's names)"""
        T, n = self.T, len(self.T)
        lab = np.full(n, "", dtype="U20")

        def paint(i, j, nm):
            q = lab[max(0, i):max(0, j)]
            q[q == ""] = nm
        ix = lambda t: int(np.searchsorted(T, t))  # noqa: E731
        lab[self.pl == "r"] = "on a rope"
        for e in self.E:
            paint(e["i"] + 1, ix(e["t"] + 1.0), "rope's top" if e["top"] else "off a rope")
        shot = {c["f"] for c in self.casts if c["f"] is not None}
        for k, f in enumerate(self.F):
            f["shot"] = k in shot
            if f["rope"]:
                j = f["j"] + 1
                paint(j, ix(f["t1"] + 0.5), "off a rope")
                paint(f["i0"] + 1, f["i1"], "off a rope")
                continue
            if f["a"] != f["b"]:
                paint(f["i0"] + 1, ix(f["t1"] + 0.5), "landing down" if f["dy"] > 5 else "crossing up")
            else:
                far = abs(f["dx"]) >= 0.35 * HOP[self.s]
                paint(f["i0"] + 1, ix(f["t1"] + 0.3), ("jump-shot " if k in shot else "hop ") + ("travelling" if far else "in place"))
        v = np.zeros(n)
        for i in range(n):
            a, b = ix(T[i] - 0.1), min(n - 1, ix(T[i] + 0.1))
            v[i] = (self.x[b] - self.x[a]) / max(T[b] - T[a], 1e-3)
        self.v = v
        lab[(lab == "") & (abs(v) > 40)] = "walking"
        lab[lab == ""] = "standing"
        lab = np.array([str(v) for v in lab], object)
        self.lab = lab
        dt = np.diff(np.r_[T, T[-1]])
        dt[dt > 0.5] = 0
        self.secs = {k: float(dt[(lab == k) & self.play].sum()) for k in set(lab)}

    def near(self, i, x, y, dyup=110.0, dydn=110.0, live=LIVE):
        return sorted((max(0.0, abs(m[2] - x) - m[4]), k) for k, m in enumerate(self.mobs[i]) if m[5] in live and -dyup < m[3] - y < dydn)

    def _one(self, h):
        """the contact, our situation there, the mob whose body was nearest, who closed the distance"""
        T = self.T
        t = h["t"] = h["hud"] - CONTACT
        best = None
        for j in range(self.at(t - 0.30), self.at(t + 0.15) + 1):
            for m in self.mobs[j]:
                if m[5] in LIVE and abs(m[3] - self.y[j]) < 90:
                    g = max(0.0, abs(m[2] - self.x[j]) - m[4])
                    if best is None or g < best[0]:
                        best = (g, j, m)
        i = self.at(t - 0.05)
        h.update(sit=str(self.lab[i]), floor=int(self.fl[i]), hiddentag=not bool(self.ok[i]), gap=None, mob=None, kind=None, who=None)
        if best:
            g, j, m = best
            h.update(gap=round(g, 1), mob=m[0], kind=m[1])
            a, b = self.at(t - 0.45), self.at(t)
            p = [q for q in self.mobs[a] if q[0] == m[0]]
            w = [q for q in self.mobs[b] if q[0] == m[0]]
            if p and w:
                sd = np.sign(p[0][2] - self.x[a]) or 1
                us, mv = float((self.x[b] - self.x[a]) * sd), float(-(w[0][2] - p[0][2]) * sd)
                tot = max(us, 0) + max(mv, 0)
                h.update(us=round(us), mv=round(mv), who=None if tot < 3 else "U" if max(us, 0) / tot > 0.65 else "M" if max(us, 0) / tot < 0.35 else "B")
