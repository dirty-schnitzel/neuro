"""THE HELD ATTACK KEY, bot and user: one reader for clear_hold_*.py, on clear_gaps_lib.py's hunts (its casts, kinds, looks).

    import clear_hold_lib as H;  hunts = H.load("sim:1-40" | "new:1-40" | "simuser" | "H7,H4,H3" | "N3,N1,N2" | "CF,K3")
    H.rows(h) -> a dict a cast from the ground (a first ground shot or a held one): did the key stay down for the next one, and how things stood at THE MOMENT, `LEAD` s before its swing's end (the
    moment the bot decides; the user's too, for both the same)
sim: the old claw's stored hunts (Steel Titans, the batch 10003111_recorded-..., played again by clear_gaps_replay.py), new: the new claw's (clear_hold_replay.py).
A row: h, p (the cast), q (the next cast, None: over GONE s later), n (0 = the first ground shot, 1 = the first held cast ...), on (q is held), e (the swing's end), t (the moment), hit (a hit on us between the
two), and by the mobs as they stood at t:
  live       the target of p is alive and our stars do not kill it
  tgt        (dx along the side we face, dy, kind, its blows left) of the nearest such mob the hold could be thrown at: the star's band from the floor on that side; None
  same       it is the one p was thrown at
  near       |dx| of the nearest surviving mob at our height, either side;  others: how many surviving mobs within 400 px, 70 px in height, beside tgt;  behind: ... on the other side
  room       px of floor behind us; floor: "raised" | "ground", the class of the ground we stand on"""
import bisect
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_lib as G  # noqa: E402
import numpy as np  # noqa: E402

OUT = G.OUT.parent / "hold"
LEAD, GONE = 0.2, 2.5
KIND = (2, 3)                                   # a `birth`: its mob, its kind
OLD, NEW = {29: 3, 18: 1}, {29: 2, 18: 1}       # the casts a kill (the style's for the old claw; the new claw: the likeness session, 2.00)


def load(spec: str) -> list:
    if spec == "simuser":
        return [_done(G.sim("user"), OLD, G.OUT / "replay" / "user.pkl")]
    if spec.startswith(("sim:", "new:")):
        what, _, r = spec.partition(":")
        lo, _, hi = r.partition("-")
        out = []
        for n in range(int(lo), int(hi or lo) + 1):
            f = G.OUT / "replay" / f"{n}.pkl" if what == "sim" else OUT / "replay" / "10003111_Beeperz_996" / f"{n}.pkl"
            if f.exists():
                h = G.sim(n if what == "sim" else str(f)[:-4])
                h.name = f"{what}{n}"
                out.append(_done(h, OLD if what == "sim" else NEW, f))
        return out
    return [_done(G.live(n), NEW if n.startswith("N") else OLD) for n in spec.split(",")]


def _done(h, need, f=None):
    h.need, h.shots = need, {}
    if f is not None:
        d = pickle.load(open(f, "rb"))
        h.events, h.stored = d["events"], d["keys"]
        h.kinds = {e[KIND[0]]: e[KIND[1]] for e in d["events"] if e[0] == "birth"}
        h.full = {}
        for q in h.mobs[::30]:
            for m in q:
                if m[0] in h.kinds:
                    h.full[h.kinds[m[0]]] = max(h.full.get(h.kinds[m[0]], 0), m[5])
    else:
        h.kinds = {m[0]: m[1] for q in h.z.mobs for m in q}
    for c in h.casts:
        if c["target"] is not None:
            h.shots.setdefault(c["target"], []).append(c["t"])
    return h


def mobs(h, i) -> list:
    """[(id, kind, dx, dy, blows left, surviving, mask)] of the living mobs at look i. The blows: the kind's casts a kill less our casts at it so far (one rule for all hunts: a live one keeps no HP)"""
    out = []
    for m in h.mobs[i]:
        k = h.kinds.get(m[0], 0)
        n = bisect.bisect_right(h.shots.get(m[0], ()), h.t[i])
        out.append((m[0], k, m[1] - h.x[i], m[2] - h.y[i], max(1, h.need.get(k, 2) - n), not m[6], m[7]))
    return out


def rows(h) -> list:
    out, n, C = [], 0, h.casts
    want = {k: c for c in ("raised",) for k in G.P.grounds(h.old.map, c)[2]}
    for a, p in enumerate(C):
        n = n + 1 if p["held"] and p["kind"] == "hold" else 0
        if p["kind"] not in ("ground", "hold"):
            continue
        q = C[a + 1] if a + 1 < len(C) and C[a + 1]["t"] - p["t"] - p["sw"] < GONE else None
        e = p["t"] + p["sw"]
        i = G.at(h, e - LEAD)
        M = mobs(h, i)
        bit = 1 if p["side"] < 0 else 2
        up = [m for m in M if m[5]]
        can = sorted((m for m in up if m[6] & bit), key=lambda m: abs(m[2]))
        g = can[0] if can else None
        lvl = [m for m in up if abs(m[3]) <= 70 and abs(m[2]) <= 400]
        j = bisect.bisect_right(h.old.t, e) - 1
        ground = h.old.ground[max(0, j)]
        t2 = q["t"] if q is not None else e + 0.3
        out.append(dict(h=h, a=a, p=p, q=q, n=n, on=bool(q is not None and q["held"]), e=e, t=e - LEAD, hit=bool(((h.hits > p["t"]) & (h.hits < t2)).any()),
                        live=any(m[0] == p["target"] and m[5] for m in M), tgt=None if g is None else (g[2] * p["side"], g[3], g[1], g[4]), same=g is not None and g[0] == p["target"], tid=None if g is None else g[0],
                        near=min((abs(m[2]) for m in lvl), default=999.0), others=len(lvl) - (g is not None and any(m[0] == g[0] for m in lvl)), behind=sum(m[2] * p["side"] < 0 for m in lvl),
                        close=min((abs(m[2]) for m in lvl if g is None or m[0] != g[0]), default=999.0), floor="raised" if ground in want else "ground", stand=h.place[i] == "s", play=_play(h, p["t"]),
                        up=_up(h, p["t"]), mobs=M, i=i))
    return out


def _play(h, t) -> bool:
    return bool(h.old.play[min(len(h.old.t) - 1, int(np.searchsorted(h.old.t, t)))])


def _up(h, t) -> float:
    """When the attack key that made the cast at t comes up."""
    A = h.keys.get("attack", [])
    k = bisect.bisect_right([a for a, _ in A], t + 0.06) - 1
    return A[k][1] if k >= 0 else float("nan")


def wilson(k, n) -> str:
    if not n:
        return "-"
    z, p = 1.96, k / n
    c, w = (p + z * z / 2 / n) / (1 + z * z / n), z * (p * (1 - p) / n + z * z / 4 / n / n) ** 0.5 / (1 + z * z / n)
    return f"{100 * p:.0f} % [{100 * (c - w):.0f}, {100 * (c + w):.0f}] {k}/{n}"
