"""Amendment, movement measurements: shared pieces for amend_move.py (loading the dumped arrays, the buffs, the
swing's rule, the MP falls, the casts, the game's swing as a model, walking, jumping, climbing).

The data comes from amend_move_dump.py (data/<SHORT>.npz + .json). Times are the capture's own clock (the frames'
and the keys' times are the same perf_counter clock). A frame's change (a new MP number, the first air frame) happened
somewhere between the frame before and that frame: such times are taken at the MIDPOINT of the two frames (+-8 ms).
"""
import bisect
import json
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\amend\move")
DATA = OUT / "data"
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}
BUFF_S = 100.0
LEVELUP_REF = 3509.9


def q(v, nd=3):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if len(v) == 0:
        return {"n": 0}
    p = np.percentile(v, [0, 1, 2, 5, 10, 25, 50, 75, 90, 100])
    return {"n": int(len(v)), "min": round(p[0], nd), "p1": round(p[1], nd), "p2": round(p[2], nd),
            "p5": round(p[3], nd), "p10": round(p[4], nd), "p25": round(p[5], nd), "p50": round(p[6], nd),
            "p75": round(p[7], nd), "p90": round(p[8], nd), "max": round(p[9], nd)}


def qs(d):
    """short text of q()"""
    if not d or d.get("n", 0) == 0:
        return "n 0"
    return f"n {d['n']}: {d['min']} | {d['p10']} / {d['p50']} / {d['p90']} | {d['max']}"


class C:
    def __init__(self, s):
        self.s = s
        d = np.load(DATA / f"{s}.npz")
        m = json.loads((DATA / f"{s}.json").read_text(encoding="utf-8"))
        self.m = m
        self.T, self.me, self.place, self.node = d["T"], d["me"], d["place"], d["node"]
        self.hp, self.mp, self.hpmax, self.mpmax = d["hp"], d["mp"], d["hpmax"], d["mpmax"]
        self.n = len(self.T)
        self.STAND, self.AIR, self.ROPE = m["STAND"], m["AIR"], m["ROPE"]
        self.pr = {k: sorted([a, b if b is not None else a + 0.1] for a, b in v) for k, v in m["pr"].items()}
        self.t0, self.t1 = float(self.T[0]), float(self.T[-1])
        self.dur = self.t1 - self.t0
        self.cost = 8 if s == "JJ2" else 16
        self.l7sizes = (self.cost, self.cost - 3, self.cost - 6)
        self.heldarr = {k: self._held(k) for k in ("left", "right", "up", "down", "shift", "space")}
        self._falls()
        self._buffs()

    # ------------------------------------------------------------------ basics
    def at(self, t):
        return max(0, min(self.n - 1, bisect.bisect_right(self.T, t) - 1))

    def _held(self, k):
        a = np.zeros(self.n, bool)
        for d, u in self.pr.get(k, []):
            a[np.searchsorted(self.T, d):np.searchsorted(self.T, u, "right")] = True
        return a

    def held(self, t, k):
        for d, u in self.pr.get(k, []):
            if d <= t <= u:
                return True
            if d > t:
                break
        return False

    def _falls(self):
        """MP / HP changes: (mid time, first-show time, size signed, frame)"""
        self.mpch, self.hpch = [], []
        for arr, out in ((self.mp, self.mpch), (self.hp, self.hpch)):
            v = arr
            ok = ~np.isnan(v)
            idx = np.nonzero(ok[1:] & ok[:-1] & (np.diff(np.nan_to_num(v)) != 0))[0] + 1
            for i in idx:
                out.append(((self.T[i - 1] + self.T[i]) / 2, self.T[i], float(v[i] - v[i - 1]), int(i)))
        self.l7 = [c for c in self.mpch if -c[2] in self.l7sizes]
        self.l7t = [c[0] for c in self.l7]

    def _buffs(self):
        """buff casts: a press of 1 (Haste, -15 MP) / 2 (Claw Booster, -30 MP) with its MP fall within 1.6 s"""
        self.buff = {"haste": [], "booster": []}
        if self.s == "JJ2":
            return
        for key, name, size in (("1", "haste", 15), ("2", "booster", 30)):
            for d, u in self.pr.get(key, []):
                f = next((c for c in self.mpch if d - 0.02 < c[1] <= d + 1.6 and -c[2] in (size, size - 3)), None)
                if f:
                    self.buff[name].append(d)
        for k in self.buff:
            self.buff[k] = sorted(set(self.buff[k]))

    def up(self, name, t):
        b = self.buff.get(name, [])
        j = bisect.bisect_right(b, t) - 1
        return j >= 0 and t - b[j] < BUFF_S

    def tier(self, t, booster_tiers=2):
        base = {"JJ2": 5, "REF": 4}.get(self.s, 3)
        return base - (booster_tiers if self.up("booster", t) else 0)

    def swing(self, t, booster_tiers=2):
        return 0.80 * (10 + self.tier(t, booster_tiers)) / 16

    # ------------------------------------------------------------------ casts
    def press_casts(self):
        """the brief's cast: a press of space with an L7 MP fall shown within (press - 0.02, press + 0.35];
        each fall claimed once. -> list of dict(d, u, fall=(mid, show) or None)"""
        out, used = [], set()
        for d, u in self.pr.get("space", []):
            k = bisect.bisect_right([c[1] for c in self.l7], d - 0.02)
            f = None
            while k < len(self.l7) and self.l7[k][1] <= d + 0.35:
                if k not in used:
                    f = k
                    break
                k += 1
            if f is not None:
                used.add(f)
            out.append(dict(d=d, u=u, fi=f, fall=self.l7[f][0] if f is not None else None))
        return out

    def simulate(self, booster_tiers=2, S_fixed=None):
        """the game's rule as a model: a cast starts when the key is down and no swing runs; a key down at a
        swing's end starts the next one then. -> starts [(t, kind press|held, press index)]"""
        free, starts = -1e9, []
        for pi, (d, u) in enumerate(self.pr.get("space", [])):
            t = max(d, free)
            while t <= u:
                if self.place[self.at(t)] == self.ROPE:
                    break
                starts.append((t, "press" if t == d else "held", pi))
                free = t + (S_fixed if S_fixed else self.swing(t, booster_tiers))
                t = free
        return starts

    def match(self, starts, win=0.5):
        used, res = set(), []
        st = [c[1] for c in self.l7]
        for t, kind, pi in starts:
            k = bisect.bisect_right(st, t - 0.02)
            f = None
            while k < len(st) and st[k] <= t + win:
                if k not in used:
                    f = k
                    break
                k += 1
            if f is not None:
                used.add(f)
            res.append((t, kind, pi, self.l7[f][0] - t if f is not None else None))
        return res, used

    # ------------------------------------------------------------------ jumps
    def jumps(self):
        """per jump press: the take-off (first air frame within 0.25 s), landing (first stand / rope frame),
        a parabola fit of the feet's y in the air (sub-frame take-off / landing / apex / g), x's line fit."""
        out = []
        T, me, pl = self.T, self.me, self.place
        for d, u in self.pr.get("shift", []):
            i = self.at(d)
            if pl[i] == self.ROPE:
                out.append(dict(t=d, kind="from rope"))
                continue
            if pl[i] == self.AIR:
                out.append(dict(t=d, kind="in the air already"))
                continue
            k = i + 1
            while k < self.n and T[k] <= d + 0.25 and pl[k] != self.AIR:
                k += 1
            if k >= self.n or T[k] > d + 0.25 or pl[k] != self.AIR:
                out.append(dict(t=d, kind="no take-off" if pl[i] == self.STAND else "unknown place"))
                continue
            land = k
            while land < self.n and pl[land] in (self.AIR, -1) and T[land] < T[k] + 2.5:
                land += 1
            if land >= self.n or pl[land] in (self.AIR, -1):
                out.append(dict(t=d, kind="lost"))
                continue
            y0 = me[k - 1, 1]
            x0 = me[k - 1, 0]
            j = dict(t=d, u=u, kind="jump", ik=k, il=land, to_raw=T[k] - d, to_lo=T[k - 1] - d,
                     takeoff=(T[k - 1] + T[k]) / 2, landing=(T[land - 1] + T[land]) / 2,
                     n0=int(self.node[k - 1]), n1=int(self.node[land]), to=pl[land],
                     y0=y0, x0=x0, yl=me[land, 1], xl=me[land, 0],
                     walk=("left" if self.held(d, "left") else "") + ("right" if self.held(d, "right") else ""),
                     ud=self.held(d, "up") or self.held(d, "down"))
            j["air_raw"] = j["landing"] - j["takeoff"]
            j["flat"] = (pl[land] == self.STAND and j["n0"] == j["n1"] and np.isfinite(y0)
                         and np.isfinite(j["yl"]) and abs(j["yl"] - y0) <= 2)
            seg = slice(k, land)
            tt, yy, xx = T[seg], me[seg, 1], me[seg, 0]
            ok = np.isfinite(yy)
            if j["flat"] and ok.sum() >= 12:
                tau = tt[ok] - T[k]
                a, b, c = np.polyfit(tau, yy[ok], 2)
                res = yy[ok] - np.polyval([a, b, c], tau)
                disc = b * b - 4 * a * (c - y0)
                if a > 0 and disc > 0:
                    r1 = (-b - np.sqrt(disc)) / (2 * a)
                    r2 = (-b + np.sqrt(disc)) / (2 * a)
                    j.update(fit=True, g=2 * a, air_fit=r2 - r1, to_fit=T[k] + r1 - d, land_fit=T[k] + r2,
                             takeoff_fit=T[k] + r1, apex_fit=y0 - (c - b * b / (4 * a)), rms=float(np.sqrt(np.mean(res ** 2))),
                             apex_raw=y0 - np.nanmin(yy), npts=int(ok.sum()))
                    okx = np.isfinite(xx)
                    if okx.sum() >= 8:
                        vx, cx = np.polyfit(tt[okx] - T[k], xx[okx], 1)
                        j.update(vx=vx, dx_fit=vx * (r2 - r1))
            if np.isfinite(x0) and np.isfinite(j["xl"]):
                j["dx_raw"] = j["xl"] - x0
            out.append(j)
        return out

    # ------------------------------------------------------------------ segments of steady motion
    def walk_segments(self, busy):
        """flat walking: stand, exactly one walk key, no up / down, the hold >= 0.35 s old, no jump press within
        -0.4..+0.2 s, no air frame within +-0.25 s, not in a swing (busy mask) nor 0.2 s after one; then runs of
        such frames on one node with the feet's y constant (range <= 1 px), >= 0.3 s: a line fit of x(t)."""
        T, me = self.T, self.me
        L, R = self.heldarr["left"], self.heldarr["right"]
        U, D = self.heldarr["up"], self.heldarr["down"]
        one = (L ^ R) & ~U & ~D & (self.place == self.STAND) & np.isfinite(me[:, 0]) & ~busy
        # the hold's age
        age_ok = np.zeros(self.n, bool)
        for k in ("left", "right"):
            for d, u in self.pr.get(k, []):
                age_ok[np.searchsorted(T, d + 0.35):np.searchsorted(T, u, "right")] = True
        one &= age_ok
        for d, u in self.pr.get("shift", []):
            one[np.searchsorted(T, d - 0.4):np.searchsorted(T, d + 0.2)] = False
        air = self.place == self.AIR
        ai = np.nonzero(air)[0]
        near = np.zeros(self.n, bool)
        for i in ai:
            near[max(0, i - 15):i + 16] = True
        one &= ~near
        return self._segments(one, axis=0, keep_y_const=True)

    def climb_segments(self):
        T = self.T
        L, R = self.heldarr["left"], self.heldarr["right"]
        U, D = self.heldarr["up"], self.heldarr["down"]
        base = (self.place == self.ROPE) & ~L & ~R & ~self.heldarr["shift"] & np.isfinite(self.me[:, 1])
        out = {}
        for name, msk in (("up", U & ~D), ("down", D & ~U)):
            age_ok = np.zeros(self.n, bool)
            for d, u in self.pr.get(name, []):
                age_ok[np.searchsorted(T, d + 0.25):np.searchsorted(T, u, "right")] = True
            out[name] = self._segments(base & msk & age_ok, axis=1, keep_y_const=False)
        return out

    def _segments(self, mask, axis, keep_y_const):
        T, me = self.T, self.me
        segs = []
        i = 0
        n = self.n
        while i < n:
            if not mask[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and mask[j + 1] and self.node[j + 1] == self.node[i]:
                j += 1
            # split where y changes (slopes) when walking
            if keep_y_const:
                a = i
                for b in range(i, j + 2):
                    if b == j + 1 or abs(me[b, 1] - me[a, 1]) > 1:
                        self._fit_seg(a, b - 1, axis, segs)
                        a = b
            else:
                self._fit_seg(i, j, axis, segs)
            i = j + 1
        return segs

    def _fit_seg(self, a, b, axis, segs):
        if b - a + 1 < 18 or self.T[b] - self.T[a] < 0.3:
            return
        t = self.T[a:b + 1]
        x = self.me[a:b + 1, axis]
        v, c = np.polyfit(t - t[0], x, 1)
        res = x - np.polyval([v, c], t - t[0])
        segs.append(dict(a=a, b=b, t=float(t[0]), dur=float(t[-1] - t[0]), v=float(v),
                         rms=float(np.sqrt(np.mean(res ** 2))), y=float(np.nanmedian(self.me[a:b + 1, 1]))))
