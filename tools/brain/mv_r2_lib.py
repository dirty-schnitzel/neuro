"""Movement plan, wave 2, measurement R2 (how the user roams a near empty map): the shared pieces. CPU only, no video.

    from mv_r2_lib import bundle, Look, journeys, world;   b = bundle("K1")        # REF, K1, K2, later K3 (names as mv_i0_card's)

bundle(s)   mv_a2_lib.load(s) (A2: ground the graph cuts into several nodes = ONE floor, e.g. Transfer Area's 74 + 279 + 29,
            8 + 280 + 66, 259 + 277; a cast's key = the first tap before its MP fall) cut down to what R2 needs, pickled in R2/bundle_<s>.pkl (A takes minutes, this a second): our track,
            stays, transitions, casts, kills with their victims, rests, the camera, and the mobs of every 6th frame (0.1 s)
world(b)    mv_c_sim.World of the map with Haste: cells of 30 px on every floor and D = the seconds between any two of them at
            the USER's prices (measurement F: a constant + the game's flight), not the graph's own (1.5 x too long)
floor       mv_a_lib's: a graph node, chains of one floor under one id. A cast's floor = the one stood on last at its take-off
journey     the last cast on one floor -> the next cast, on ANOTHER floor (loot and buffs do not cut it); without a rest inside.
            decision moment `td` = the end of that last cast's cycle, or the last standing frame of the floor when the user had
            left it before that (a cast thrown in the leaving jump: `leaving` = True). The mob that cast is about to kill is
            not counted as alive.
in view     a mob: the tracker says live / hit / tentative AND its feet are inside the picture (1366 x 735 at the scene camera: the play area is 700 high, and a mob whose
            feet are up to 35 px under its edge still shows half its body);
            tracks of under 0.5 s in all are dropped. A floor: the share of its 30 px cells inside the picture (0 = fully out).
MOB -> PLACE  "node": the floor the tracker has the mob on. "shoot": every floor with a cell from which it can be shot (319 px =
            3/4 of the reach sideways, -120..+70 px in height: mv_c_policies' window). Flyers (Transfer Area) have only "shoot".
memory      Look keeps, at 0.1 s steps: when each floor cell was last in the picture; for each floor when at least half of it (or
            20 cells of it) was last in the picture and how many live mobs it held then; each mob's last place until it is seen
            dying, or its place is in the picture without it for 0.5 s.
"""
import bisect
import collections
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\R2")
SW, SH = 1366, 735
LIVE = ("live", "hit", "tentative")
# a character: `win` the places it can shoot from (3/4 of the reach + 25 px, the heights), `sh` in reach of where we stand, `cast` the
# seconds of one blow (the chord's gap + the swing + 0.35 s), `facts` whose speeds price the ways. Neuralz: reach 250 px, swing 0.75 s;
# its heights are my choice: 180 kills were at -61..+66 px of our feet, 94 % at -4..+24 (the floors are 240 px apart)
BEEPERZ = dict(win=(319.0, -120.0, 70.0), sh=(400.0, -130.0, 80.0), cast=1.02, facts="haste")
CHAR = {"N5": dict(win=(206.0, -80.0, 60.0), sh=(250.0, -90.0, 70.0), cast=1.17, facts="neuralz")}


def char(s):
    return CHAR.get(s, BEEPERZ)


EXPK = {"REF": 28, "K1": 28, "K2": 37}
FLY = ("K2",)
# a mixed map: kind -> (EXP, blows a kill); every other map: one kind, all mobs alike
KINDS = {"K3": {18: (39.0, 1.0), 29: (58.0, 3.0)}, "M3": {18: (39.0, 1.0), 29: (58.0, 2.0)},
         "K4": {19: (41.0, 1.82), 21: (45.0, 1.99)},
         "N5": {3: (4.0, 1.0), 4: (6.0, 1.0), 5: (8.0, 1.0), 6: (10.0, 2.0), 7: (12.0, 2.0), 9: (15.0, 2.07), 13: (26.0, 2.89)}}
GROUND = {"K3": 17, "M3": 17}             # The Murky Swamp II's half blind ground: node 60, joined with its slope 17 -> id 17
PLAIN = {"K3": ((690, 712), (791, 798), (856, 858), (1160.5, 1161.5)),     # throws with no MP: no cast is seen there
         "K4": ((350, 400), (1220, 1230), (1316, 1344)), "N5": ((101, 128),)}                      # the user typed in chat; plain throws
WAIT = {"K4": 10.0}                       # platform mode: a rest under this many seconds is a wait for spawns, kept
HAZARD = {"REF": .025, "K4": .025}        # mobs others take, a second (the draft's belief); K4's is an assumption: REF's value. Else 0.003
STEP = 6


def bundle(s, rebuild=False):
    f = OUT / f"bundle_{s}.pkl"
    if f.exists() and not rebuild:
        return pickle.loads(f.read_bytes())
    from mv_a2_lib import load
    a = load(s)                                               # registers the capture; seams joined, a cast's key = the first tap
    life = {}
    for i in range(0, a.n, 2):
        for m in a.cp.mobs[i]:
            if m[0] in life:
                life[m[0]][1] = i
            else:
                life[m[0]] = [i, i]
    ok = {k for k, (i, j) in life.items() if a.T[j] - a.T[i] >= 0.5}
    idx = np.arange(0, a.n, STEP)
    mobs = [[(m[0], m[1], float(m[2]), float(m[3]), a.rep.get(int(m[4]), None) if m[4] is not None else None, m[5])
             for m in a.cp.mobs[i] if m[0] in ok] for i in idx]
    b = SimpleNamespace(s=s, cap=a.cp.cap, map=int(a.cp.stay["map"]), T=a.T, dt=a.dt, x=a.x, y=a.y, pl=a.pl, floor=a.floor,
                        stay=a.stay, S=a.S, X=a.X, casts=a.casts, kills=a.kills, cam=a.cp.cam, rest=a.cl == "rest", cl=a.cl,
                        STAND=a.cp.STAND, AIR=a.cp.AIR, ROPE=a.cp.ROPE, idx=idx, mobs=mobs, rep=a.rep, outl=a.outl,
                        first_dying=a.first_dying, n=a.n)
    OUT.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(b, protocol=pickle.HIGHEST_PROTOCOL))
    return b


_W = {}


def world(b):
    if b.map not in _W:
        import mv_c_sim as S
        S.OUT = OUT
        nm, old = char(b.s)["facts"], (S.char_facts, S.REACH)
        if nm != "haste":                                     # another character: its own speeds and reach
            import mv_i0_card as I
            from capload import Cap
            I.register(b.s)
            fc = Cap(b.cap).facts()
            S.char_facts, S.REACH = (lambda name: fc), char(b.s)["win"][0] / .75
        try:
            _W[b.map] = S.World.get(b.map, nm)
        finally:
            S.char_facts, S.REACH = old
    W = _W[b.map]
    W.win_of = char(b.s)["win"]
    W.fl = np.array([b.rep.get(int(q), int(q)) for q in W.cn[:W.nf]])       # the bundle's floors (seams joined), not the graph's
    return W


def cell(W, floor, x, y):
    """the cell of a floor (merged id) nearest to a point"""
    c = np.flatnonzero(W.fl == floor)
    return int(c[np.argmin(np.abs(W.cx[c] - x) + 2 * np.abs(W.cy[c] - y))]) if len(c) else None


def q(v, nd=2):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    if not len(v):
        return {"n": 0}
    p = np.percentile(v, [0, 10, 50, 90, 100])
    return {"n": int(len(v)), **{k: round(float(x), nd) for k, x in zip(("min", "p10", "p50", "p90", "max"), p)}}


def qs(v, nd=2):
    d = q(v, nd)
    return "n 0" if not d["n"] else f"n {d['n']}: {d['min']} | {d['p10']} / {d['p50']} / {d['p90']} | {d['max']}"


def ix(b, t):
    return int(np.clip(np.searchsorted(b.T, t), 0, b.n - 1))


def longest(b, i, j):
    """seconds of the longest rest between two frames"""
    best = run = 0.0
    for r, d in zip(b.rest[i:j], b.dt[i:j]):
        run = run + d if r else 0.0
        best = max(best, run)
    return best


def journeys(b):
    vic = collections.defaultdict(list)
    for k in b.kills:
        if k["cast"] is not None and k["vic"]:
            vic[k["cast"]].append(k["vic"])
    t0s = [x["t1"] for x in b.X]                              # a transition under way at the take-off counts: its landing is later
    out = []
    for n, (c, d) in enumerate(zip(b.casts, b.casts[1:])):
        if c["floor"] == d["floor"] or c["floor"] <= 0 or d["floor"] <= 0:
            continue
        i0 = ix(b, c["start"])
        # the transition that leaves the floor for good: the first one that lands after the cast's take-off
        j = bisect.bisect_left(t0s, c["start"])
        X = [x for x in b.X[j:] if x["t0"] < d["start"] + 0.02] if j < len(b.X) and b.X[j]["t0"] < d["start"] + 0.02 else []
        if not X:
            continue
        # the last leaving of the floor (it may be left and come back to without a cast)
        last = next((x for x in reversed(X) if x["a"] == c["floor"]), X[0])
        te = min(c["end"], d["start"])
        lv = last["t0"] < te
        td = min(te, last["t0"])
        i, e = ix(b, td), ix(b, d["start"])
        r = dict(n=n, a=int(c["floor"]), b=int(d["floor"]), tc=c["t"], te=te, td=float(td), t_leave=float(last["t0"]), leaving=bool(lv),
                 t2=float(d["start"]), s=float(d["start"] - te), i=i, i0=i0, e=e, hops=len(X), rest=longest(b, i0, e) > WAIT.get(b.s, 0.0),
                 x=float(b.x[i]), y=float(b.y[i]), xl=float(b.x[last["i0"]]), yl=float(b.y[last["i0"]]), il=int(last["i0"]),
                 x2=float(b.x[e]), y2=float(b.y[e]), via=[int(x["b"]) for x in X[:-1]], vic=vic.get(n + 1, []), kill=bool(d["exp"] > 0),
                 kind=last["kind"], arr=int(X[-1]["i1"]))
        out.append(r)
    return out


def deaths(b):
    """mob id -> the key time of the cast that kills it (else its first dying frame)"""
    d = {i: t for t, i in b.first_dying}
    for k in b.kills:
        if k["vic"]:
            d[k["vic"][0]] = min(b.casts[k["cast"]]["t"], d.get(k["vic"][0], 1e9))
    return d


class Look:
    """walks through a capture and hands out what was known at the asked moments: snaps(times) -> one namespace each"""

    def __init__(self, b):
        self.b, self.W = b, world(b)
        self.doom = deaths(b)
        W = self.W
        self.floors = sorted(set(W.fl.tolist()))
        self.cells = {f: np.flatnonzero(W.fl == f) for f in self.floors}

    def snaps(self, times):
        b, W, nf = self.b, self.W, self.W.nf
        order = np.argsort(times)
        res = [None] * len(times)
        lt = np.full(nf, -np.inf)
        seen = {}                                             # floor -> (t, live mobs on it then by node, by shoot)
        mem = {}                                              # id -> [x, y, node, t last seen, t place empty since]
        tt = b.T[b.idx]
        cx, cy = W.cx[:nf], W.cy[:nf]
        o = 0
        for k, i in enumerate(b.idx):
            t = tt[k]
            cam = b.cam[i]
            blind = not np.isfinite(cam[0])
            live = []
            if not blind:
                vis = (cx >= cam[0]) & (cx <= cam[0] + SW) & (cy >= cam[1]) & (cy <= cam[1] + SH)
                lt[vis] = t
                for m in b.mobs[k]:
                    if t >= self.doom.get(m[0], 1e9) or m[5] == "dying":
                        mem.pop(m[0], None)
                        continue
                    if m[5] in LIVE and cam[0] <= m[2] <= cam[0] + SW and cam[1] <= m[3] <= cam[1] + SH:
                        live.append(m)
                        mem[m[0]] = [m[2], m[3], m[4], t, None]
                now = {m[0] for m in live}
                for j in list(mem):
                    e = mem[j]
                    if j in now:
                        continue
                    if cam[0] + 20 <= e[0] <= cam[0] + SW - 20 and cam[1] + 20 <= e[1] <= cam[1] + SH - 20:
                        e[4] = e[4] if e[4] is not None else t
                        if t - e[4] >= 0.5:
                            del mem[j]
                    else:
                        e[4] = None
                cn = collections.Counter(m[4] for m in live)
                for f in self.floors:
                    c = self.cells[f]
                    v = int(vis[c].sum())
                    if v >= 0.5 * len(c) or v >= 20:
                        seen[f] = (t, cn.get(f, 0))
            nxt = tt[k + 1] if k + 1 < len(tt) else 1e18
            while o < len(order) and times[order[o]] < nxt:
                share = {f: (0.0 if blind else float(vis[self.cells[f]].mean())) for f in self.floors}
                ids = {m[0] for m in live}
                res[order[o]] = SimpleNamespace(t=t, k=k, live=[m for m in live], share=share, lt=lt.copy(), seen=dict(seen), blind=blind,
                                                mem=[(j, None, e[0], e[1], e[2], t - e[3]) for j, e in mem.items() if j not in ids])
                o += 1
        return res


def win(W, mobs):
    """floor cells x mobs: can it be shot from there"""
    nf, (reach, UP, DOWN) = W.nf, W.win_of
    if not mobs:
        return np.zeros((nf, 0), bool)
    mx, my = np.array([m[2] for m in mobs]), np.array([m[3] for m in mobs])
    dy = my[None] - W.cy[:nf, None]
    return (np.abs(mx[None] - W.cx[:nf, None]) <= reach) & (dy >= UP) & (dy <= DOWN)


def per_floor(W, L, d, mobs, tk, mode, val=None, sec=None):
    """floor -> (seconds to the nearest cell from which one of its mobs can be shot, how many mobs, the best mobs a second)"""
    out = {}
    if not mobs:
        return out
    M = win(W, mobs)
    val = np.ones(len(mobs)) if val is None else val              # EXP of each mob, and the seconds to kill it
    sec = np.full(len(mobs), tk) if sec is None else sec
    if mode == "node":
        nd = np.array([m[4] if m[4] is not None else 0 for m in mobs])
        for f in set(nd.tolist()):
            if f not in L.cells:
                continue
            c = L.cells[f]
            mx = np.array([m[2] for m, k in zip(mobs, nd) if k == f])
            near = np.abs(W.cx[c, None] - mx[None]).min(1) <= max(W.win_of[0], np.abs(W.cx[c, None] - mx[None]).min() + 1)
            s = float(d[c][near].min())
            n = len(mx)
            out[f] = (s, n, float(val[nd == f].sum() / (s + sec[nd == f].sum())))
        return out
    cnt, V, S = M.sum(1), M @ val, M @ sec
    for f, c in L.cells.items():
        z = cnt[c]
        if not z.any():
            continue
        k = z > 0
        out[f] = (float(d[c][k].min()), int(z.max()), float((V[c][k] / (d[c][k] + S[c][k])).max()))
    return out
