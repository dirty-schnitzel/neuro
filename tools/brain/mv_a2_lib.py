"""Movement plan, measurement A2 (the key recordings): mv_a_lib.A on any capture, with what a card capture needs. The
classes, events and thresholds are mv_a_lib's; read its docstring. Nothing decoded.

    from mv_a2_lib import load;  a = load("K1")          # REF, M1-M3, K1, K2 ... (a card capture is registered here)

Changed against mv_a_lib, each one switchable so that its effect on REF can be shown:
  tap      the cast's key = the FIRST attack press up to 0.35 s before the MP fall and later than 0.3 s after the cast
           before (mv_a_lib: the last one). The user double-taps on the card captures; with the last press the key came
           0.11 s before the fall on K2 (p50 0.10), with the first 0.19 - REF's 0.21. On every capture.
  players  M["players"] = mv_i0_players.others (no pet, no EXP lines, 1 s or longer); `moving` = those that move > 60 px
  seams    two graph nodes we walked between in under 0.15 s (no air, no rope: one ground cut into several nodes; Transfer
           Area 74 + 279 + 29, 8 + 280 + 66, 259 + 277) are one floor. Line 1 has none. seams=False = mv_a_lib's.
  flying   (own="geo"; the default where the map's killed kinds have no floor: FLY) a mob is "on our floor" when it can be shot
           from somewhere on it: its x within the floor's ends +- R, its height -130..+80 px of the floor's
           ground at that x - the band of `shootable`. Its node is never read. own="node" = mv_a_lib's.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_i0_card as I  # noqa: E402
import mv_i0_players as IP  # noqa: E402
import mv_a_lib as AL  # noqa: E402
from mv_a_lib import A, HELD, LIVE, R, UP, DOWN, q, qs  # noqa: E402, F401

OUT = I.WORK / "movement-plan" / "A2"
OUT.mkdir(parents=True, exist_ok=True)
FLY = ("K2",)


class A2(A):
    def __init__(self, s, tap=True, own=None, seams=True):
        self.seams, self.tap, self.own_by = seams, tap, own or ("geo" if s in FLY else "node")
        super().__init__(s)

    def _stays(self):
        super()._stays()
        self.merged = []
        self.lines = {f: tuple(np.asarray(v, float) for v in self.g.outline(f)[:2]) for f in self.outl}
        while self.seams:
            k = next(((x["a"], x["b"]) for x in self.X if x["s"] < 0.15 and not x["ropes"]), None)
            if k is None:
                break
            a, b = min(k), max(k)
            self.merged.append((a, b))
            self.rep = {i: a if r == b else r for i, r in self.rep.items()}
            self.nd[self.nd == b] = a
            x, y = (np.concatenate([self.lines[a][z], self.lines[b][z]]) for z in (0, 1))
            o = np.argsort(x, kind="stable")
            self.lines[a] = self.lines[b] = (x[o], y[o])
            self.outl[a] = self.outl[b] = (float(x.min()), float(x.max()), float(np.median(y)))
            super()._stays()

    def _casts(self):
        c = self.c
        keep = c.pr.get("space", [])
        if self.tap:
            att, new, last = [p[0] for p in keep], [], -9.0
            for mid, show, size, i in c.l7:
                k = [t for t in att if show - 0.35 <= t <= show + 0.02 and t >= last + 0.3]
                last = k[0] if k else mid - 0.10
                if k:
                    new.append([k[0], k[0] + 0.1])
            c.pr["space"] = new
        super()._casts()
        c.pr["space"] = keep

    def _mobs(self, step=6):
        super()._mobs(step)
        M, n = self.M, self.n
        if self.own_by == "geo":
            doomed = {k["vic"][0]: self.casts[k["cast"]]["t"] for k in self.kills if k["vic"]}
            out = self.lines
            for i in range(0, n, step):
                f, x = int(self.floor[i]), self.x[i]
                v = dict(own=0, own_live=0, own_reach=0, seen_else=0, own_near=np.nan)
                if f in out:
                    ox, oy = out[f][0], out[f][1]
                    for m in self.cp.mobs[i]:
                        if m[5] not in HELD or self.T[i] >= doomed.get(m[0], 1e9):
                            continue
                        own = ox[0] - R <= m[2] <= ox[-1] + R and UP <= m[3] - np.interp(m[2], ox, oy) <= DOWN
                        lv = m[5] in LIVE
                        v["own"] += own
                        v["own_live"] += own and lv
                        v["own_reach"] += own and lv and abs(m[2] - x) <= R
                        v["seen_else"] += lv and not own
                        if own and not abs(m[2] - x) >= abs(v["own_near"]):
                            v["own_near"] = m[2] - x
                for k, z in v.items():
                    M[k][i:i + step] = z
        M["players_raw"] = M["players"]
        M["players"], M["moving"] = players(self.s, self.T)


def players(s, T):
    if s not in IP.PATH:
        cap = AL.CAPS[s]
        f = cap.replace("#", "_") + ".pkl"
        IP.PATH[s] = (I.OUT if s in I.CARD else I.WORK / "movement-plan" / "H") / "players" / f
    if not IP.PATH[s].exists():
        print(s, "NO PLAYER TRACKS:", IP.PATH[s])
        return np.full(len(T), np.nan), np.full(len(T), np.nan)
    _, by, _ = IP.others(s)
    n, m = np.zeros(len(T)), np.zeros(len(T))
    for v in by.values():
        i, j = np.searchsorted(T, v[0][0]), np.searchsorted(T, v[-1][0], "right")
        n[i:j] += 1
        m[i:j] += np.ptp([z[1] for z in v]) > 60
    return n, m


def leaps(a):
    """mv_a_lib's `miss` list split. leap = we had hung on that rope 0.1 s or more: jumped off it on purpose with up still down;
    topped = a jump begun on a floor whose path rose over the rope's top (up only still held); else a real missed grab.
    Checked on K1's 18 by eye (mv_a2_cases.py K1 miss)."""
    out = {"missed": [], "leap": [], "topped": []}
    for m in a.miss:
        i = a.ix(m["t"]) - 1
        k = i
        while k > 0 and a.pl[k] == a.cp.ROPE:
            k -= 1
        hung = a.T[i] - a.T[k]
        m["hung"] = float(hung)
        out["leap" if hung >= 0.1 else "topped" if m["src"] == "stand" and m["y0"] - 5 > m["rt"] > m["ymin"] and m["y1"] < m["rt"] + 5
            else "missed"].append(m)
    return out


def load(s, **kw):
    if s in I.CARD:
        I.register(s)
    else:
        I.register()                                    # the same process may hold both: the patched paths serve all
    return A2(s, **kw)
