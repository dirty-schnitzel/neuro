"""THE ORDER OF THE MOBS ON ONE FLOOR (the clearing loop's idea 3): one reader for the bot's simulated hunts, its live ones and the user's recordings. clear_order.py measures with it.

    import clear_order_lib as O;  V = O.visits("step4", 10003111)        # a list of Visit, kept in OUT\\visits_<name>_<map>.pkl

A HUNT'S NAME   step4 ref3 base    clear_runs.py's arms, new claw (profile Beeperz);   base_old    the base with the old one (Steel Titans), seeds 1-40
                H7 H4 H3, N1 .. N6    live, the Swamp, old gear / new;   L1    live, Line 1;   CF K3 (the Swamp), K1 REF (Line 1)    the user
A VISIT         clear_parts.py's: a stay on one ground of 0.15 s or more, the first and the last of a hunt left out, none with a pause in it.
    ground, long (600 px or more: The Swamp's bottom, Line 1's long floors), ta tb, n0 the living mobs on it at arrival, in the picture (650 px to either side), t x our track (30 a second at most), y
    shots       [(t the key, side, swing, the mob or None, our x, its x)] of the visit;   kills  [(t, the mob, its shots in this visit)]
    mobs        {id: (t, x)} the tracks of the ground's mobs and of every mob shot at, ta - 0.5 .. its death or tb;   hits  the hits on us;   xo  our x at the end
A MOB SHOT AT   simulated: the world's own; H*, N*, L1: the log's; CF K3 K1: the reader's label of each throw (cf_bot_lib.py); REF has the victims alone: a throw that killed nobody is given the next
                victim when that dies within 3 s, else nobody."""
import bisect
import ctypes
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import clear_parts as P  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\clear\order")
BATCH, WT = P.OUT / "batches", Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees")
SWAMP, LINE1 = 10003111, 10003061
VIEW_PX = 650.0
USER = ("CF", "K3", "K1", "REF")
LIVE = ("H7", "H4", "H3", "N1", "N2", "N3", "N4", "N5", "N6", "L1")


def floors(m) -> tuple:
    """({node: ground}, the grounds with births, {ground: its length})"""
    of, _, want = P.grounds(m, "all")
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    from neuro.sim.world import ASSETS
    from neuro.track.graph import Graph
    return of, want, [q.length for q in Places(Graph.for_map(m, ASSETS, edges=False), Config().utility).grounds]


def cut(h, of, want, length) -> list:
    """`h`: t x y place, ground (a look), play, shots [(t, side, swing, id)], dead {id: t}, hits, tracks {id: (t, x, ground)} -> the visits"""
    out, st = [], [s[0] for s in h.shots]
    V = P.visits(h.t, h.ground)
    live = [(i, q[0], q[1], q[2]) for i, q in h.tracks.items()]
    for k, a, b in V[1:-1]:
        if k not in want or not h.play[a:b + 1].all():
            continue
        ta, tb = float(h.t[a]), float(h.t[b])
        S = h.shots[bisect.bisect_left(st, ta - 0.25):bisect.bisect_right(st, tb)]
        aimed = {s[3] for s in S if s[3] is not None}
        mobs, n0 = {}, 0
        for i, t, x, g in live:
            if t[-1] < ta - 0.5 or t[0] > tb:
                continue
            u, v = np.searchsorted(t, ta - 0.5), np.searchsorted(t, tb + 0.01, "right")
            here = g[u:v] == k
            if v <= u or not (here.any() or i in aimed):
                continue
            mobs[i] = (t[u:v].astype(np.float32), x[u:v].astype(np.float32))
            w = (t[u:v] >= ta) & (t[u:v] <= ta + 0.31)
            n0 += bool((here & w).any()) and h.dead.get(i, 1e9) > ta and abs(float(np.interp(ta, t, x)) - float(h.x[a])) <= VIEW_PX
        at = lambda i, t: float(np.interp(t, h.tracks[i][0], h.tracks[i][1])) if i in h.tracks else None                  # noqa: E731
        us = lambda t: float(np.interp(t, h.t, h.x))                                                                        # noqa: E731
        shots = [(s[0], s[1], s[2], s[3], us(s[0]), None if s[3] is None else at(s[3], s[0])) for s in S]
        kills = sorted((h.dead[i], i, sum(s[3] == i for s in S)) for i in aimed if ta - 0.3 <= h.dead.get(i, 1e9) <= tb + 1.4)
        out.append(NS(hunt=h.name, ground=k, long=length[k] >= P.LONG_PX, length=length[k], ta=ta, tb=tb, n0=n0, t=h.t[a:b + 1].astype(np.float32), x=h.x[a:b + 1].astype(np.float32), y=h.y[a:b + 1].astype(np.float32),
                      shots=shots, kills=kills, mobs=mobs, hits=[t for t in h.hits if ta <= t <= tb], xo=float(h.x[b]), seconds=h.seconds, exp=h.exp))
    return out


def sim(f, of) -> NS:
    d = pickle.load(open(f, "rb"))
    L, ev, m = d["looks"], d["events"], d["mobs"]
    t = np.array([q[0] for q in L])
    x, y = (np.array([q[c] for q in L], float) for c in (1, 2))
    dead = {e[3]: e[1] for e in ev if e[0] == "kill"}
    born = sorted((e[2], e[1], of.get(e[6])) for e in ev if e[0] == "birth")
    ends = np.r_[0, np.cumsum(m["n"])]
    rows = {i: ([], []) for i, _, _ in born}
    lost, ids = 0, [i for i, _, _ in born]
    alive, nxt = [], 0
    for k in range(len(t)):
        while nxt < len(born) and born[nxt][1] <= t[k] + 1e-9:
            alive.append(ids[nxt])
            nxt += 1
        if any(dead.get(i, 1e9) <= t[k] + 1e-9 for i in alive):
            alive = [i for i in alive if dead.get(i, 1e9) > t[k] + 1e-9]
        if len(alive) != m["n"][k]:                             # (a birth or a death on the very look)
            lost += 1
            continue
        for i, v in zip(alive, m["dx"][ends[k]:ends[k + 1]]):
            rows[i][0].append(k)
            rows[i][1].append(v)
    assert lost < 0.01 * len(t), (f, lost)
    g = {i: q for i, _, q in born}                              # (a mob stays on its ground: the two maps have no one-way joint between grounds)
    tracks = {i: (t[a], x[a] + np.array(b, float), np.full(len(a), -1 if g[i] is None else g[i])) for i, (a, b) in rows.items() if a}
    aim = {e[2]: e[3] for e in ev if e[0] == "target"}
    return NS(name=Path(f).stem, t=t, x=x, y=y, ground=[of.get(q[4]) if q[3] == "s" else None for q in L], play=np.ones(len(t), bool), dead=dead, tracks=tracks, hits=[e[1] for e in ev if e[0] == "touch" and e[4]],
              shots=[(e[1], e[4], e[7], aim.get(e[2])) for e in ev if e[0] == "cast"], seconds=float(t[-1]), exp=sum(e[5] for e in ev if e[0] == "kill"))


def seen(name, z, of, play, hits, shots, secs, exp) -> NS:
    """A live hunt of cf_bot_lib.S's face"""
    kept = {}

    def on(x, y):
        q = round(x / 6), round(y / 4)
        if q not in kept:
            kept[q] = of.get(int(z.floor_at(x, y)), -1)
        return kept[q]
    rows, dead = {}, {}
    step = max(1, round(0.033 / max(1e-3, float(np.median(np.diff(z.T))))))
    for i in range(0, len(z.T), step):
        for m in z.mobs[i]:
            if m[5] == "dying":
                dead.setdefault(m[0], float(z.T[i]))
            elif m[5] in P.LIVE:
                rows.setdefault(m[0], []).append((z.T[i], m[2], on(m[2], m[3])))
    tracks = {i: tuple(np.array(c) for c in zip(*r)) for i, r in rows.items() if len(r) > 5}
    g = [of.get(int(f)) if p == "s" and q else None for f, p, q in zip(z.fl, z.pl, play)]
    k = slice(None, None, step)
    return NS(name=name, t=z.T[k], x=z.x[k], y=z.y[k], ground=g[k], play=play[k], dead=dead, tracks=tracks, hits=hits, shots=shots, seconds=secs, exp=exp)


def live(name, of) -> NS:
    if name in ("K1", "L1"):
        import cf_bot_lib as B
        B.ROOT, B.OUT = WT / "movement-build", Path(r"F:\dev\maple-corpus\work\movement-plan\careful\bot")
        z = B.S(name)
        shots = [(float(c["t"]), c["side"] or 1, 0.6, c["mob"]) for c in z.casts]
        play, hits, secs = z.play.copy(), [h["t"] for h in z.hits], z.play_h * 3600
        exp = sum(e for _, e in z.exp if e > 0)
    else:
        import clear_leave_lib as L
        z = L.load(name)
        shots = [(float(c[0]), c[3].get("side") or 1, float(c[1]), c[3].get("mob")) for c in z.C]
        play, hits, secs = z.play.copy(), [h["t"] for h in z.hits], z.min * 60
        exp = sum(e for _, e in z.exp if e > 0)
    for i in np.flatnonzero(np.diff(z.T) > P.HOLE_S):
        play[i:i + 2] = False
    return seen(name, z, of, play, hits, shots, secs, exp)


def ref(of) -> NS:
    b = pickle.load(open(r"F:\dev\maple-corpus\work\movement-plan\R2\bundle_REF.pkl", "rb"))
    rows, dead, vic = {}, {}, {}
    for i, q in zip(b.idx, b.mobs):
        for m in q:
            if m[5] in P.LIVE:
                rows.setdefault(m[0], []).append((b.T[i], m[2], of.get(m[4], -1)))
            elif m[5] == "dying":
                dead.setdefault(m[0], float(b.T[i]))
    for k in b.kills:
        if k["cast"] is not None and k["vic"]:
            vic[k["cast"]] = k["vic"][0]
            dead.setdefault(k["vic"][0], k["t"] - 0.4)
    tracks = {i: tuple(np.array(c) for c in zip(*r)) for i, r in rows.items() if len(r) > 5}
    shots, nxt = [], None
    for n in range(len(b.casts) - 1, -1, -1):
        c = b.casts[n]
        if n in vic:
            nxt = (c["t"], vic[n])
        i = nxt[1] if nxt and nxt[0] - c["t"] < 3.0 else None
        x = float(np.interp(c["t"], b.T, b.x))
        side = 1 if i is None or i not in tracks else 1 if np.interp(c["t"], *tracks[i][:2]) >= x else -1
        shots.append((c["t"], side, 0.6, i))
    k = slice(None, None, 2)
    pl = np.array([{b.STAND: "s", b.AIR: "a", b.ROPE: "r"}.get(int(v), "") for v in b.pl])
    play = ~b.rest
    return NS(name="REF", t=b.T[k], x=np.interp(b.T, b.T[~np.isnan(b.x)], b.x[~np.isnan(b.x)])[k], y=np.interp(b.T, b.T[~np.isnan(b.y)], b.y[~np.isnan(b.y)])[k],
              ground=[of.get(int(f)) if p == "s" and q else None for f, p, q in zip(b.floor, pl, play)][k], play=play[k], dead=dead, tracks=tracks, hits=[], shots=shots[::-1], seconds=float(b.dt[play].sum()), exp=sum(q["exp"] for q in b.kills))


def visits(name, m, seeds=range(1, 41)) -> list:
    f = OUT / f"visits_{name}_{m}.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    OUT.mkdir(exist_ok=True)
    of, want, length = floors(m)
    V = []
    if name in USER + LIVE:
        V = cut(ref(of) if name == "REF" else live(name, of), of, want, length)
    else:
        d = BATCH / f"{m}_{'recorded-Beeperz-2026-12-27' if name.endswith('_old') else 'Beeperz'}_996" / "runs"
        for s in seeds:
            V += cut(sim(d / f"{name.removesuffix('_old')}_{s}.pkl", of), of, want, length)
    pickle.dump(V, open(f, "wb"), 4)
    return V


if __name__ == "__main__":
    for w in sys.argv[1:]:
        n, m = w.split(":")
        V = visits(n, {"S": SWAMP, "L": LINE1}[m])
        k = sum(len(v.kills) for v in V)
        print(w, "visits", len(V), "kills", k, "shots", sum(len(v.shots) for v in V), "with a mob", sum(s[3] is not None for v in V for s in v.shots), "3 mobs or more at arrival:", sum(v.n0 >= 3 for v in V),
              "of them long", sum(v.n0 >= 3 and v.long for v in V), "mean mobs", round(float(np.mean([v.n0 for v in V])), 2), "kills a visit", round(k / len(V), 2), flush=True)
