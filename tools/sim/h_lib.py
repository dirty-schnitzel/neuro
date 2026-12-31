"""Letter h, shared by h_*.py: how a mob that outlived our hit moves. Kept replays only (no GPU, nothing pressed).

    from h_lib import load, CAPS;  d = load("K3")      # built once -> work/simulator-plan/h/data_<s>.pkl

d.T [s]; d.me_x, d.me_y (holes up to 2 s filled in a straight line, else NaN); d.me_pl (0 stand, 1 air, 3 rope, -1), d.me_fl = the floor
last stood on (joined, below), NaN-free; d.me_gy its y; d.tr {id: Tr}: i0 (first frame), x, y, fl (joined floor), st (state code), hp - one entry a
frame from the first sighting to the last; d.hits {id: [(t, i, how, by us)]}.

A HIT = a reaction: the hit pose begins (and lasts 0.1 s or more), or its HP meter falls / is seen for the first time under full. Reactions of
one mob within 0.45 s are one hit. OURS: the casts file (S2/casts_*.pkl) gives it to one of our casts, or a meter moved within 0.6 s of it
(only a mob WE hit shows a meter). The hit pose alone, neither: not ours ("other").
FLOORS JOINED: two chains meeting end to end at one point with no wall between them are one floor (a slope's seams), whatever the links.
"""
import collections, json, pickle, sys
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools/brain"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\h")
OUT.mkdir(parents=True, exist_ok=True)
S2 = Path(r"F:\dev\maple-corpus\work\movement-plan\S2")
CAPS = dict(K3="20261222_205124_card#0", JJ2="20261210_001917_1#0", J3="20261213_101643_2#0", J4="20261218_001422_1#0", N5="20261222_235309_card#0",
            SP="20261128_194822_4#0", K4="20261222_230306_card#0", M1="20261126_200826_2#0", M2="20261126_202434_4#0",
            K5="20261225_092856_card#0", K6="20261225_094537_card#0", K2="20261222_173034_card#0")
CODE = dict(live=0, tentative=0, hit=1, dying=2, hidden=3, offscreen=4)      # 5: no entry on this frame
CARD = ("K2", "K3", "K4", "K5", "K6", "N5")


def idle():
    import ctypes
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def cap_of(s):
    import capload
    import mv_i0_card as I
    I._clean_cap()
    if s in ("J3", "J4"):
        capload.CACHE = OUT / "cache"
    return capload.Cap(CAPS[s])


def joined(g):
    """{node: joined floor}"""
    up = {}

    def f(a):
        while up.get(a, a) != a:
            a = up[a]
        return a
    ch = [c for c in g.chains]
    ids = [int(i) for i in g.ids if i > 0]
    out = {i: i for i in ids}
    for a, b, x, y, wall, links in g.joints:
        if not wall:
            up[f(b)] = f(a)
    fl = {}
    for i in ids:                                    # the graph's own floors too
        k = int(g.floor_of([i])[0])
        if k in fl:
            up[f(i)] = f(fl[k])
        fl[k] = i
    return {i: f(i) for i in out}


def build(s):
    c = cap_of(s)
    T, n = c.T, c.n
    J = joined(c.g)
    good = np.isfinite(c.me[:, 0])
    gi = np.flatnonzero(good)
    mx, my = np.interp(T, T[gi], c.me[gi, 0]), np.interp(T, T[gi], c.me[gi, 1])
    k = np.clip(np.searchsorted(gi, np.arange(n)), 1, len(gi) - 1)
    hole = T[gi[k]] - T[gi[k - 1]]
    mx[(~good) & (hole > 2)] = np.nan
    fl, gy, last, ly = np.zeros(n, int), np.full(n, np.nan), 0, np.nan
    for i in range(n):
        if c.place[i] == c.STAND:
            last, ly = J.get(int(c.node[i]), int(c.node[i])), c.me[i, 1]
        fl[i], gy[i] = last, ly
    raw = collections.defaultdict(list)
    for i, ms in enumerate(c.mobs):
        for m in ms:
            raw[m[0]].append((i, m))
    kinds = {}
    tr = {}
    for a, v in raw.items():
        i0, i1 = v[0][0], v[-1][0]
        L = i1 - i0 + 1
        t = NS(i0=i0, n=L, x=np.full(L, np.nan), y=np.full(L, np.nan), fl=np.zeros(L, int), st=np.full(L, 5, np.int8), hp=np.full(L, np.nan))
        for i, m in v:
            j = i - i0
            t.x[j], t.y[j], t.st[j] = m[2], m[3], CODE[m[5]]
            t.fl[j] = J.get(int(m[4] or 0), int(m[4] or 0))
            if m[6] is not None:
                t.hp[j] = m[6]
        t.kind = collections.Counter(m[1] for _, m in v).most_common(1)[0][0]
        tr[a] = t
    # ---- hits
    rc = collections.defaultdict(list)
    f = S2 / f"casts_{s}.pkl"
    if f.exists():
        D = pickle.loads(f.read_bytes())
        inv = collections.defaultdict(list)
        for a, b in D["root"].items():
            inv[b].append(a)
        for cs in D["casts"]:
            for z, r, t in cs.get("rc", []):
                if z in ("hit", "meter"):
                    i = int(np.searchsorted(T, t - 1e-4))
                    for a in set(inv.get(r, [])) | {r}:
                        q = tr.get(a)
                        if q is not None and q.i0 <= i < q.i0 + q.n:
                            rc[a].append(t)
    hits = {}
    for a, t in tr.items():
        ev = []
        st = t.st
        e = np.flatnonzero(np.diff(np.concatenate([[0], (st == 1).astype(int), [0]])))
        for p, q in zip(e[::2], e[1::2]):
            if T[t.i0 + q - 1] - T[t.i0 + p] >= 0.08:
                ev.append((T[t.i0 + p], "pose"))
        h = None
        for j in range(t.n):
            v = t.hp[j]
            if np.isfinite(v) and st[j] != 2:
                if (h is None and v < .999) or (h is not None and v < h - .02):
                    ev.append((T[t.i0 + j], "meter"))
                h = v
        ev += [(z, "cast") for z in rc.get(a, [])]
        ev.sort()
        out = []
        for z, w in ev:
            if out and z - out[-1][1] <= 0.45:
                out[-1][1] = z
                out[-1][2].add(w)
            else:
                out.append([z, z, {w}])
        if out:
            hits[a] = [(o[0], bool(o[2] & {"meter", "cast"}), sorted(o[2])) for o in out]
    d = dict(s=s, map=c.stay["map"], T=T, me_x=mx, me_y=my, me_pl=c.place, me_fl=fl, me_gy=gy, tr=tr, hits=hits, cam=c.cam, J=J,
             ends={f0: (min(float(c.g.outline(i)[0][0]) for i in J if J[i] == f0), max(float(c.g.outline(i)[0][-1]) for i in J if J[i] == f0))
                   for f0 in set(J.values())})
    (OUT / f"data_{s}.pkl").write_bytes(pickle.dumps(d, protocol=5))
    return d


def load(s, rebuild=False):
    f = OUT / f"data_{s}.pkl"
    d = pickle.loads(f.read_bytes()) if f.exists() and not rebuild else build(s)
    return NS(**d)


def names():
    out = {}
    for p in (ROOT / "assets/mcw/mobs").glob("*/mob.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        out[int(p.parent.name)] = (j["name"], ((j["info"].get("speed") or 0) + 100) * 1.25, "jump" in j["frames"])
    return out


if __name__ == "__main__":
    idle()
    for s in sys.argv[1:] or CAPS:
        d = load(s, True)
        o = [h for v in d.hits.values() for h in v]
        print(s, d.map, len(d.T), "tracks", len(d.tr), "hits", len(o), "ours", sum(h[1] for h in o), flush=True)
