"""Movement plan, B2, questions 3 and 4: what a place holds when we come back to it, and how well the respawn model foretells
it - a BELIEF of the mobs out of view, kept along the recording as the bot would keep it.

Places: every platform with a spawn point, cut into pieces of at most 400 px (fly=True, a map of flyers: a grid of 400 x
240 px over the space the flyers were seen in). A piece is "gone" when under 10 % of it is on screen, "here" when at least
90 % is. A return = gone -> here within 5 s. Away = from its last moment with over half of it on screen to the return's
start t0 (the last moment gone). Found = the live tracks on it 0.5 s after "here" + those on it that died in between.

The belief (NP random maps in parallel, 0.5 s steps): the mobs in view are the tracker's; a mob that leaves the view is
carried on (walks by mv_b_model's legs on its platform; a flyer by 2 s pieces of the recording's own flights); a believed
mob whose place is in view is struck out (we see the truth). At every round (mv_b2_clock.rounds2) new mobs on free points
drawn at random: mode "cap": capacity - all alive; mode "kills": as many as died since the round before. At t = 0:
random up to the capacity.
Beside it: "even" = the capacity shared by the piece's part of the points (flyers: of the mean density), "held" = what it held
when last seen, "held+" = held + the kills since x its points / the free points of the map (F of the belief).

    python tools/brain/mv_b2_belief.py K1 K2 REF      -> B2/belief.json, B2/returns_<cap>.json (every return)
    ... unjoined | novalves    without joining the floors cut into several nodes; without the one-way seams (mv_b2_valves.py)
    ... K2 floors      flyers counted by FLOOR: mv_a2_lib's joined floors (74 + 279 + 29, 8 + 280 + 66, 259 + 277 are one each),
                       cut into pieces of at most 400 px; on it = -130..+80 px of its ground (A2's band) -> belief_floors.json
    ... K2 floors bands   the same, the flyers' model by what mv_b2_hover.py found: a new flyer goes to one of the main bands and
                       stays there; which one: the arrivals of the recording's FIRST half (+ 1 each), apart for points above and
                       below the map's middle height; so its second half is the test -> belief_bands.json
"""
import json
import sys
from collections import defaultdict

import numpy as np

import mv_b2_lib as L

NP, MM, DT = 60, 64, .5
FLOORS, BANDS = "floors" in sys.argv, "bands" in sys.argv
JOIN = "unjoined" not in sys.argv
TAG = "_bands" if BANDS else "_floors" if FLOORS else ""
FLY = {17}


def view_of(d, i, x, y, ui):
    from mv_b_rounds import on_screen
    return on_screen(d, i, x, y, ui)


class World:
    def __init__(self, d):
        from mv_b_model import Map
        from mv_b_rounds import ui_of
        self.d, self.m, self.ui = d, Map(d["map"]), ui_of(d)
        self.fly = set(self.m.kind.tolist()) <= FLY
        self.rep, self.valves = {}, []
        if not self.fly and JOIN:
            self._join()
            if "novalves" not in sys.argv:
                from mv_b2_valves import valves
                self.valves = valves(d["map"])
        T = d["T"]
        self.ts = np.arange(T[0], T[-1] - .5, DT)
        self.fr = np.searchsorted(T, self.ts).clip(0, len(T) - 1)
        self.obs = self._obs()
        self.C = self.m.C
        if self.fly:
            self.xb, self.yb, self.bank = self._flights()
        self.pieces = self._pieces()

    def _join(self):
        """One floor cut into several graph nodes is one floor for a mob too (mv_a2_lib's seams: K3 has some, Line 1 none):
        without this the belief puts a wall at the seam. `unjoined` on the command line leaves the nodes as they are."""
        from mv_a2_lib import load
        a2, m = load(self.d["name"]), self.m
        self.rep = {int(k): int(v) for k, v in a2.rep.items()}
        self.joined = [tuple(map(int, z)) for z in a2.merged]
        new = np.array([a2.rep.get(int(k), int(k)) for k in m.node])
        lo, hi = {}, {}
        for k in set(new.tolist()):
            x = a2.lines[k][0] if k in a2.lines else None
            old = [int(z) for z, w in zip(m.node, new) if w == k]
            lo[k], hi[k] = (float(x.min()) + 15, float(x.max()) - 15) if x is not None else (min(m.lo[z] for z in old), max(m.hi[z] for z in old))
            if not any(k in z for z in self.joined):
                lo[k], hi[k] = min(m.lo[z] for z in old), max(m.hi[z] for z in old)
        m.node, m.lo, m.hi = new, lo, hi

    def _obs(self):
        d = self.d
        out = [dict() for _ in self.ts]
        self.dead = {x["id"]: x["t"] for x in d["deaths"]}
        for m, (f, x, y, s, st) in d["tr"].items():
            if m not in d["births"]:
                continue
            a, b = np.searchsorted(self.fr, [f[0], f[-1]])
            for k in range(a, min(b + 1, len(self.fr))):
                j = min(int(np.searchsorted(f, self.fr[k])), len(f) - 1)
                if st[j] != 1 and self.ts[k] < self.dead.get(m, 1e9):
                    out[k][m] = (float(x[j]), float(y[j]), bool(s[j]), d["births"][m]["kind"])
        return out

    def _flights(self):
        d = self.d
        V, X, Y = [], [], []
        for m, (f, x, y, s, st) in d["tr"].items():
            if m not in d["births"]:
                continue
            j = np.arange(0, len(f) - 30, 30)
            ok = s[j] & s[j + 30] & (st[j] == 0) & (f[j + 30] - f[j] == 30) if len(j) else np.zeros(0, bool)
            v = np.c_[(x[j + 30] - x[j]), (y[j + 30] - y[j])] if len(j) else np.zeros((0, 2))
            X += list(x[s]); Y += list(y[s])  # noqa: E702
            for k in range(0, len(j) - 3):
                if ok[k:k + 4].all():
                    V.append(v[k:k + 4])
        return np.percentile(X, [.2, 99.8]), np.percentile(Y, [.2, 99.8]), np.array(V)

    def _bands(self):
        """The main bands (B2/hover.json) as platforms, and P(band | the point's half of the map) from the first half."""
        h = json.loads((L.OUT2 / "hover.json").read_text(encoding="utf-8"))[self.d["name"]]
        self.bands = [int(b) for b in h["main bands"]]
        by = np.array([np.median(self.lines[b][1]) for b in self.bands])
        self.midy = (min(by) + max(by)) / 2
        self.pb = np.ones((2, len(self.bands)))
        for t0, t1, b, prev, i in h["events"]:
            if t1 < self.ts[-1] / 2 and b in self.bands and prev is None:
                q = self.d["births"][i]
                self.pb[int(q["y"] > self.midy), self.bands.index(b)] += 1
        self.pb /= self.pb.sum(1, keepdims=True)

    def _pieces(self):
        m, P = self.m, []
        if self.fly and FLOORS:
            from mv_a2_lib import load
            a2 = load(self.d["name"])
            self.lines = a2.lines
            for f in sorted({a2.rep.get(k, k) for k in a2.lines}):
                lx, ly = a2.lines[f]
                k = max(1, int(np.ceil((lx[-1] - lx[0]) / 400)))
                e = np.linspace(lx[0], lx[-1], k + 1)
                for a, b in zip(e, e[1:]):
                    if b - a > 80:
                        c = np.linspace(a + 10, b - 10, 9)
                        P.append(dict(node=int(f), x0=a, x1=b, line=(lx, ly), pts=0, sx=np.tile(c, 2), sy=np.r_[np.interp(c, lx, ly), np.interp(c, lx, ly) - 80]))
            if BANDS:
                self._bands()
            return P
        if self.fly:
            nx, ny = (max(1, int(round((b[1] - b[0]) / s))) for b, s in ((self.xb, 400), (self.yb, 240)))
            xs, ys = np.linspace(*self.xb, nx + 1), np.linspace(*self.yb, ny + 1)
            for a, b in zip(xs, xs[1:]):
                for u, v in zip(ys, ys[1:]):
                    P.append(dict(node=None, x0=a, x1=b, y0=u, y1=v))
        else:
            for n in sorted(set(m.node.tolist())):
                k = max(1, int(np.ceil((m.hi[n] - m.lo[n]) / 400)))
                e = np.linspace(m.lo[n] - 15, m.hi[n] + 15, k + 1)
                y = float(np.median(m.y[m.node == n]))
                yy = m.y[m.node == n]
                P += [dict(node=int(n), x0=a, x1=b, y0=float(yy.min()) - 70, y1=float(yy.max()) + 70, y=y) for a, b in zip(e, e[1:])]
        for p in P:
            p["pts"] = int(((m.x >= p["x0"]) & (m.x < p["x1"]) & ((m.y >= p["y0"]) & (m.y < p["y1"]) if self.fly else m.node == p["node"])).sum())
            sx = np.linspace(p["x0"] + 10, p["x1"] - 10, 9)
            p["sx"], p["sy"] = (np.tile(sx, 3), np.repeat(np.linspace(p["y0"] + 20, p["y1"] - 20, 3), 9)) if self.fly else (sx, np.full(9, p["y"]))
        return P

    def inside(self, p, x, y):
        if "line" in p:
            h = y - np.interp(x, *p["line"])
            return (x >= p["x0"]) & (x < p["x1"]) & (h >= -130) & (h <= 80)
        return (x >= p["x0"]) & (x < p["x1"]) & (y >= p["y0"]) & (y < p["y1"])

    def visible(self):
        """fraction of every piece on screen, every step."""
        d = self.d
        sx, sy = np.array([p["sx"] for p in self.pieces]), np.array([p["sy"] for p in self.pieces])
        return np.array([view_of(d, i, sx, sy, self.ui).mean(1) if not np.isnan(d["cam"][i, 0]) else np.zeros(len(sx)) for i in self.fr])


def believe(W, C, mode, seed=0, want=None, FK=None):
    """-> E[step, piece]: the expected number of mobs on it (believed out of view + seen in view); F: the free points of
    the map at every round; tot: the mobs alive on the whole map, every step."""
    d, m, rng = W.d, W.m, np.random.default_rng(seed)
    R = d["R0"]
    D = W.deaths
    x, y, vx = (np.zeros((NP, MM)) for _ in range(3))
    lo, hi = np.zeros((NP, MM)), np.zeros((NP, MM))
    al = np.zeros((NP, MM), bool)
    kd = np.zeros((NP, MM), int)
    seg = np.zeros((NP, MM), int)
    ph = np.zeros((NP, MM), int)
    from mv_b_model import LEG, SPEED, STAND
    SPEED.update({18: 134., 29: 74.})            # The Murky Swamp II, moving steps p50 on K3 (mv_b2_kinds.py)
    if d["name"] == "N5":                             # Henesys Hunting Ground II, moving steps p50 on N5
        SPEED.update({3: 62., 4: 88., 5: 62., 6: 44., 7: 100., 9: 124., 13: 100.})
    names = sorted(m.lo)

    def add(q, px, py, k, n=None):
        """one mob to the particles q (index array) at px, py (arrays or numbers)"""
        s = np.argmin(al[q], axis=1)
        al[q, s] = True
        x[q, s], y[q, s], kd[q, s], vx[q, s] = px, py, k, 0
        if W.fly:
            seg[q, s], ph[q, s] = rng.integers(len(W.bank), size=len(q)), rng.integers(4, size=len(q))
            if BANDS:
                px, py = np.broadcast_to(px, len(q)).astype(float), np.broadcast_to(py, len(q)).astype(float)
                at = np.full(len(q), -1)
                for z, b in enumerate(W.bands):
                    lx, ly = W.lines[b]
                    h = py - np.interp(px, lx, ly)
                    if n is None:                    # one that left our view inside a band stays with it; a new one flies off
                        at[(px >= lx[0] - 20) & (px <= lx[-1] + 20) & (h > -80) & (h < 45)] = z
                go = at < 0
                for hf in (0, 1):
                    w = go & ((py > W.midy) == bool(hf))
                    at[w] = rng.choice(len(W.bands), size=int(w.sum()), p=W.pb[hf])
                seg[q, s] = at
                l0, l1 = (np.array([W.lines[b][0][e] for b in W.bands])[at] for e in (0, -1))
                lo[q, s], hi[q, s] = l0, l1
                x[q, s] = np.where(go, l0 + (l1 - l0) * rng.random(len(q)), px)
        else:
            n = np.asarray(n)
            lo[q, s] = [m.lo[int(z)] for z in np.broadcast_to(n, len(q))]
            hi[q, s] = [m.hi[int(z)] for z in np.broadcast_to(n, len(q))]

    def node_at(px, py):
        ok = [(abs(np.median(m.y[m.node == n]) - py) + 1e3 * (not m.lo[n] - 40 <= px <= m.hi[n] + 40), n) for n in names]
        return min(ok)[1]

    def fill(K, ob, kind=None):
        ox, oy = (np.array([v[z] for v in ob.values()], float) for z in (0, 1))
        ok_ = np.array([v[3] for v in ob.values()])
        bl = ((np.hypot(m.x[:, None] - ox[None], m.y[:, None] - oy[None]) < 100) & (m.kind[:, None] == ok_[None])).any(1) if len(ox) else np.zeros(m.n, bool)
        b2 = ((np.hypot(m.x[None, :, None] - x[:, None, :], m.y[None, :, None] - y[:, None, :]) < 100) & al[:, None, :] & (kd[:, None, :] == m.kind[None, :, None])).any(2)
        free = ~(bl[None] | b2)
        if FK is not None and kind is None:
            FK.append([float(free[:, m.kind == k].sum(1).mean()) for k in sorted(set(m.kind.tolist()))])
        if kind is not None:
            free = free & (m.kind == kind)[None]
        u = np.where(free, rng.random(free.shape), 9)
        o = np.argsort(u, 1)
        nf = free.sum(1)
        K = np.minimum(np.broadcast_to(K, NP), nf)
        for z in range(int(K.max()) if len(K) else 0):
            q = np.nonzero(K > z)[0]
            p = o[q, z]
            add(q, m.x[p], m.y[p] if not W.fly else W.sy[p], m.kind[p], m.node[p])
        return nf.mean()

    E = np.zeros((len(W.ts), len(W.pieces)))
    F, tot = [], []
    ri, last_ob, lastR = 0, {}, W.ts[0]
    fill(C - len(W.obs[0]), W.obs[0])
    for k, t in enumerate(W.ts):
        i = W.fr[k]
        blind = np.isnan(d["cam"][i, 0])
        ob = W.obs[k]
        inv = {a: v for a, v in ob.items() if not blind and bool(view_of(d, i, v[0], v[1], W.ui))}
        # mobs that were in view and are not now: carried on, unless dead or lost in mid screen
        for a, v in last_ob.items():
            if a not in inv and W.dead.get(a, 1e9) > t:
                v2 = ob.get(a, v)
                sx, sy = v[0] - d["cam"][i, 0], v[1] - d["cam"][i, 1] - 25
                if blind or not (150 < sx < 1216 and 90 < sy < 620):
                    q = np.nonzero(al.sum(1) < MM - 1)[0]
                    add(q, v2[0], v2[1], v[3], None if W.fly else node_at(v2[0], v2[1]))
        last_ob = inv if not blind else {}
        # rounds
        while ri < len(R) and R[ri] <= t:
            K = C - len(inv) - al.sum(1) if mode == "cap" else np.full(NP, int(((D > lastR) & (D <= R[ri])).sum()))
            if mode == "kind":                        # the rival rule: every kind keeps its own number
                for q in sorted(W.dk):
                    fill(np.full(NP, int(((W.dk[q] > lastR) & (W.dk[q] <= R[ri])).sum())), inv, q)
            else:
                F.append(fill(np.maximum(0, K), inv))
            lastR = R[ri]
            ri += 1
        # move
        if W.fly and BANDS:
            z = rng.random(x.shape) < DT / 1.3
            vx[:] = np.where(z, rng.choice([-150., 0., 150.], size=x.shape), vx)
            x += vx * DT
            o = (x < lo) | (x > hi)
            np.clip(x, lo, hi, out=x)
            vx[:] = np.where(o, -vx, vx)
            for z, b in enumerate(W.bands):
                w = al & (seg == z)
                y[w] = np.interp(x[w], *W.lines[b]) - 18
        elif W.fly:
            b = W.bank[seg, ph]
            x += b[..., 0]; y += b[..., 1]  # noqa: E702
            ox, oy = (x < W.xb[0]) | (x > W.xb[1]), (y < W.yb[0]) | (y > W.yb[1])
            np.clip(x, *W.xb, out=x); np.clip(y, *W.yb, out=y)  # noqa: E702
            ph += 1
            z = (ph >= 4) | ox | oy
            seg[z], ph[z] = rng.integers(len(W.bank), size=int(z.sum())), 0
        else:
            z = (rng.random(x.shape) < DT / LEG)
            u = rng.random(x.shape)
            s = np.vectorize(lambda a: SPEED.get(int(a), 110.))(kd) if len(set(m.kind.tolist())) > 1 else SPEED.get(int(m.kind[0]), 110.)
            vx[:] = np.where(z, np.where(u < STAND, 0, np.where(u < STAND + (1 - STAND) / 2, -s, s)), vx)
            was = x.copy()
            x += vx * DT
            o = (x < lo) | (x > hi)
            np.clip(x, lo, hi, out=x)
            vx[:] = np.where(o, -vx, vx)
            for v in W.valves:                         # a one-way seam: back at it from its closed side
                on = al & (np.abs(y - v["y"]) < 60) & (lo < v["x"] - 60) & (hi > v["x"] + 60)
                shut = on & ((was >= v["x"]) & (x < v["x"]) if v["way"] == "right" else (was <= v["x"]) & (x > v["x"]))
                x[shut], vx[shut] = was[shut], -vx[shut]
        if not blind:
            al &= ~view_of(d, i, x, y, W.ui)
        for j, p in enumerate(W.pieces):
            E[k, j] = (al & W.inside(p, x, y)).sum() / NP + sum(bool(W.inside(p, v[0], v[1])) for v in inv.values())
        tot.append(al.sum() / NP + len(inv))
    return E, np.array(F), np.array(tot)


def returns(W, V):
    out = []
    ts = W.ts
    for j, p in enumerate(W.pieces):
        v = V[:, j]
        cnt = [sum(bool(W.inside(p, a[0], a[1])) for a in o.values()) for o in W.obs]
        half = np.nonzero(v > .5)[0]
        k = 1
        while k < len(ts):
            if v[k - 1] < .1 and v[k] >= .1:
                k0 = k - 1
                k1 = next((q for q in range(k, min(k + 11, len(ts))) if v[q] >= .9 or v[q] < .1), None)
                if k1 is not None and v[k1] >= .9 and k1 + 1 < len(ts):
                    h = half[half < k0]
                    dead = sum(ts[k0] < x["t"] <= ts[k1 + 1] and bool(W.inside(p, x["x"], x["y"])) for x in W.d["deaths"])
                    kh = int(h[-1]) if len(h) else None
                    out.append(dict(p=j, k0=k0, t0=float(ts[k0]), t1=float(ts[k1]), away=float(ts[k0] - ts[kh]) if kh is not None else None,
                                    held=cnt[kh] if kh is not None else None, kh=kh, found=cnt[k1 + 1] + dead, dead=dead,
                                    found0=cnt[k1], found1=cnt[min(k1 + 2, len(ts) - 1)] + dead, pts=p["pts"]))
                    k = k1
            k += 1
    return out


HALF_BLIND = {"K3": (60,)}            # grass over the ground floor (the brief, K3.3)


def deaths_by_kind(d):
    """{kind: death times}: our EXP steps by their size (39 = 18 Jr. Necki, 58 = 29 Ligator), the unpaid deaths by their mob."""
    from mv_b2_kinds import kills_by_kind
    out = {k: [t for t, q in kills_by_kind(d) if q == k] for k in sorted({p["kind"] for p in d["pts"]})}
    for x in d["other"]:
        out.setdefault(x["kind"], []).append(x["t"] - .3)
    return {k: np.sort(v) for k, v in out.items()}


BIN = (0, 5, 10, 20, 40, 60, 90, 120, 180, 300, 1e9)


def score(e, f):
    e, f = np.asarray(e, float), np.asarray(f, float)
    r = e - f
    return dict(n=len(f), mean_error=round(float(r.mean()), 3), sd=round(float(r.std()), 3), mae=round(float(np.abs(r).mean()), 3),
                poisson_sd=round(float(np.sqrt(e.mean())), 3), corr=round(float(np.corrcoef(e, f)[0, 1]), 3) if len(f) > 5 and e.std() > 1e-9 and f.std() > 0 else None,
                loglik=round(float((f * np.log(np.maximum(e, .02)) - np.maximum(e, .02)).mean()), 4))


def main():
    from mv_b2_clock import deaths, use
    use()
    for n in NAMES:
        d, R, view, rows = L.tab(n)
        W = World(d)
        W.deaths = deaths(d)
        if W.fly:
            from mv_b_model import A
            sp = {q["index"]: q["spriteY"] for q in json.loads((A / str(d["map"]) / "map.json").read_text(encoding="utf-8"))["mobs"]}
            W.sy = np.array([sp[q["i"]] for q in d["pts"]], float)
        V = W.visible()
        Q = returns(W, V)
        r = dict(C=W.C, pieces=len(W.pieces), piece_px=L.pc([p["x1"] - p["x0"] for p in W.pieces]), returns=len(Q),
                 found_at_0_05_1s=[round(float(np.mean([q[k] for q in Q])), 3) for k in ("found0", "found", "found1")])
        dens = np.zeros(len(W.pieces))
        if W.fly:                                            # mean density: the believed map's own long mean
            pass
        FK = []
        E, F, tot = believe(W, W.C, "cap", FK=FK)
        r["joined floors"] = getattr(W, "joined", None)
        if len(set(W.m.kind.tolist())) > 1:
            r["free points by kind (belief), p50"] = dict(zip([str(k) for k in sorted(set(W.m.kind.tolist()))], np.median(FK, 0).round(2).tolist()))
            W.dk = deaths_by_kind(d)
            Ek = believe(W, W.C, "kind")[0]
        E2, F2, tot2 = believe(W, W.C, "kills")
        r["free points on the map at a round (belief)"] = L.pc(F)
        r["alive on the map, belief of the mode kills"] = L.pc(tot2)
        r["alive by 5 minutes, mode kills"] = [round(float(tot2[(W.ts >= a) & (W.ts < a + 300)].mean()), 1) for a in range(0, int(W.ts[-1]), 300)]
        dens = E.mean(0) if W.fly else np.array([W.C * p["pts"] / len(d["pts"]) for p in W.pieces])
        Fm = float(np.mean(F))
        for q in Q:
            j, k = q["p"], q["k0"]
            q["cap"], q["kills"], q["even"] = float(E[k, j]), float(E2[k, j]), float(dens[j])
            if hasattr(W, "dk"):
                q["kind"] = float(Ek[k, j])
            if q["kh"] is not None:
                kk = int(((W.deaths > W.ts[q["kh"]]) & (W.deaths <= W.ts[k])).sum())
                q["held+"] = q["held"] + kk * q["pts"] / Fm
                q["map_kills"] = kk
        H = [q for q in Q if q["away"] is not None and q["away"] >= 2]
        r["scores, all returns after 2 s and more"] = {a: score([q[a] for q in H], [q["found"] for q in H]) for a in ("cap", "kills", "even", "held", "held+")}
        if n in HALF_BLIND:
            raised = [q for q in H if W.pieces[q["p"]]["node"] not in [W.rep.get(z, z) for z in HALF_BLIND[n]]]
            for nm, G in (("raised floors", raised), ("raised floors, away 20 s and more", [q for q in raised if q["away"] >= 20]), ("the half-blind floor", [q for q in H if q not in raised])):
                r["scores, " + nm] = {a: score([q[a] for q in G], [q["found"] for q in G]) for a in ("cap", "kills", "kind", "even", "held", "held+") if a in G[0]}
            r["raised floors, by seconds away"] = {f"{a}-{b:.0f}": dict(n=len(z), held=round(float(np.mean([q["held"] for q in z])), 2), found=round(float(np.mean([q["found"] for q in z])), 2), se=round(float(np.std([q["found"] for q in z]) / np.sqrt(len(z))), 2),
                                                   cap=[round(float(np.mean([q["cap"] for q in z])), 2), round(float(np.std([q["cap"] - q["found"] for q in z])), 2)], even=round(float(np.mean([q["even"] for q in z])), 2))
                                                   for a, b in zip(BIN, BIN[1:]) for z in [[q for q in raised if a <= q["away"] < b]] if z}
            o = sorted(raised, key=lambda q: q["cap"])
            r["raised floors, calibration (belief, found, share with a mob, n)"] = [(round(float(np.mean([q["cap"] for q in g])), 2), round(float(np.mean([q["found"] for q in g])), 2), round(float(np.mean([q["found"] > 0 for q in g])), 2), len(g))
                                                                                    for g in np.array_split(np.array(o, object), 6)]
        B = {}
        for a, b in zip(BIN, BIN[1:]):
            z = [q for q in H if a <= q["away"] < b]
            if z:
                f = np.array([q["found"] for q in z], float)
                B[f"{a}-{b:.0f}"] = dict(n=len(z), held=round(float(np.mean([q["held"] for q in z])), 2), found=round(float(f.mean()), 2), se=round(float(f.std() / np.sqrt(len(f))), 2),
                                         found_q=L.pc(f, (10, 50, 90)), found_over_even=round(float(f.sum() / sum(q["even"] for q in z)), 2),
                                         **{m: [round(float(np.mean([q[m] for q in z])), 2), round(float(np.std([q[m] - q["found"] for q in z])), 2)] for m in ("cap", "kills", "held+", "even")})
        r["by seconds away"] = B
        KB = {}
        for a, b in ((0, 3), (3, 8), (8, 15), (15, 25), (25, 40), (40, 80), (80, 1e9)):
            z = [q for q in H if a <= q["map_kills"] < b]
            if z:
                KB[f"{a}-{b - 1:.0f}"] = dict(n=len(z), away_p50=L.pc([q["away"] for q in z], (50,)), **{m: round(float(np.mean([q[m] for q in z])), 2) for m in ("held", "found", "cap", "even")})
        r["by the map's kills since"] = KB
        mid = W.ts[-1] / 2
        r["scores of cap, the first and the second half of the recording"] = [score([q["cap"] for q in H if (q["t0"] < mid) == z], [q["found"] for q in H if (q["t0"] < mid) == z]) for z in (True, False)]
        r["scores, away 20 s and more"] = {a: score([q[a] for q in H if q["away"] >= 20], [q["found"] for q in H if q["away"] >= 20]) for a in ("cap", "even", "held", "held+")}
        # is a high belief a high find? the belief in five equal groups
        o = sorted(H, key=lambda q: q["cap"])
        r["calibration (belief cap: mean -> found mean, share with a mob)"] = [
            (round(float(np.mean([q["cap"] for q in g])), 2), round(float(np.mean([q["found"] for q in g])), 2), round(float(np.mean([q["found"] > 0 for q in g])), 2), len(g))
            for g in np.array_split(np.array(o, object), 6)]
        # the capacity by the finds: the likelihood of what was found under other capacities
        r["capacity sweep"] = {}
        for C in (8, 10, 12, 14, 16, 18, 20, 23, 26, 30):
            if C != W.C:
                e = believe(W, C, "cap", seed=1)[0]
            else:
                e = E
            r["capacity sweep"][C] = score([e[q["k0"], q["p"]] for q in H], [q["found"] for q in H])
        print("==", n)
        for k, v in r.items():
            if isinstance(v, dict):
                print("  ", k)
                for a, b in v.items():
                    print("      ", a, b)
            else:
                print("  ", k, v)
        L.save("belief" + TAG, n, r)
        (L.OUT2 / f"returns_{n}{TAG}.json").write_text(json.dumps(dict(pieces=[{k: v for k, v in p.items() if k not in ("sx", "sy", "line")} for p in W.pieces], returns=Q), default=float), encoding="utf-8")


if __name__ == "__main__":
    NAMES = L.args()
    main()
