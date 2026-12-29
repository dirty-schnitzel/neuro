"""WHERE THE BRAIN'S CHOICE OF PLACE DIFFERS FROM THE USER'S on CFt and K3t (after `cf_swamp_plan.py rows` and `where`).

    python tools/brain/cf_swamp_where.py      -> careful/swamp/where.json, prints

JOURNEYS by the floor left: the user's next floor, the brain's first (replay_where's order), right. ROUND: +1 = 17 > 50 > 47 > 43 > 37 > 96 > 17, -1 the other way; ON = the same way as the
journey's own previous step. THE FIT: replay_where's softmax on the journeys, with a term more: `ring` = the floor lies on in the way round (one step of memory: the floor before the one left
is not this one - "do not go back"), without any map: `back` = 1 for the floor we came from. Graded a recording left out.
"""
import collections
import json
import pickle

import cf_swamp_plan as PL
import numpy as np

W = PL.W
RING = (17, 50, 47, 43, 37, 96)


def side(a, b):
    if a in RING and b in RING:
        k = (RING.index(b) - RING.index(a)) % 6
        return {1: 1, 5: -1}.get(k, 0)
    return 0


def rows(s, old=False):
    """the choice rows with the floor come from: K1, K2 ... from the plan's own R2"""
    from pathlib import Path
    f = (PL.R2 if s in W.BASE else Path(r"F:\dev\maple-corpus\work\movement-plan\R2")) / f"choice_rows_{s}.pkl"
    R = pickle.loads(f.read_bytes())
    return R


def moments(s, back):
    """replay_where.moments + `back`: 1 for the floor cast from before this one (the last journey's start, if it ended here)"""
    out, last = [], None
    for r in rows(s):
        fl = sorted(r["feat"])
        came = last["a"] if last is not None and last["b"] == r["a"] else None
        last = r
        if r["b"] not in fl:
            continue
        x = [[-z["secs"], float(z["n"] > 0), np.log2(max(1, z["n"])), float(np.nan_to_num(z["ahead"]) > 0), float(z["since"] < 15.0)] + ([float(f == came)] if back else []) for f, z in ((f, r["feat"][f]) for f in fl)]
        out.append((np.array(x), fl.index(r["b"])))
    return out


def softfit(R, k):
    w = np.zeros(k)
    for _ in range(300):
        g, h = -1e-2 * w, -1e-2 * np.eye(k)
        for x, y in R:
            p = x @ w
            p = np.exp(p - p.max())
            p /= p.sum()
            mu = p @ x
            g, h = g + x[y] - mu, h - (x.T * p) @ x + np.outer(mu, mu)
        st = np.linalg.solve(h, g)
        w = w - st * min(1.0, 1.0 / max(1e-9, abs(st).max()))
        if abs(st).max() < 1e-7:
            break
    return w


def named(R, w):
    o = [int(np.argmax(x @ w) == y) for x, y in R]
    ll = [float((x @ w)[y] - np.log(np.exp(x @ w - (x @ w).max()).sum()) - (x @ w).max()) for x, y in R]
    return round(100 * np.mean(o), 1), round(float(np.mean(ll)), 3), len(R)


def main():
    from neuro.track.graph import Graph
    from neuro.brain.utility.places import Places
    from neuro.config import Config
    P = Places(Graph.for_map(10003111, W.L.ROOT / "assets" / "mcw", edges=False), Config().utility)
    P.cut(400.0)
    gr = {f: P.ground_of(f) for f in RING}
    fl = {v: k for k, v in gr.items()}
    out = {}
    for s in ("K3t", "CFt"):
        J = rows(s)
        seq = [(r["a"], r["b"]) for r in J]
        d = [side(*z) for z in seq]
        on = [x == y for x, y in zip(d, d[1:]) if x and y]
        t = collections.Counter(seq)
        print(f"\n==== {s}: {len(J)} journeys; ring steps", dict(collections.Counter(d)), "same way as the last", sum(on), "of", len(on))
        G = json.loads((W.SW / f"where_{s}.json").read_text(encoding="utf-8"))
        jr = [r for r in G["rows"] if r["what"] == "journeys"]
        tab = collections.defaultdict(collections.Counter)
        for r in jr:
            a = r["from"]
            tab[a][(fl.get(r["is"], r["is"]), fl.get(r["order"][0], r["order"][0]) if r["order"] else None)] += 1
        for a in RING:
            n = sum(tab[a].values())
            us, br = collections.Counter(), collections.Counter()
            for (u, b), v in tab[a].items():
                us[u] += v
                br[b] += v
            print(f"  from {a}: n {n}, right {sum(v for (u, b), v in tab[a].items() if u == b)}; user {dict(us)} brain {dict(br)}  (user, brain) {dict(tab[a])}")
        # the brain's way against the last step
        prev, ub, bb = None, [], []
        for r in jr:
            a, b, c = r["from"], fl.get(r["is"]), fl.get(r["order"][0]) if r["order"] else None
            if prev is not None and prev[1] == a:
                back = prev[0]
                ub.append(b == back)
                bb.append(c == back)
            prev = (a, b)
        print("  goes straight back to the floor it came from: user", sum(ub), "of", len(ub), " brain", sum(bb))
        ce = [r for r in G["rows"] if r["what"] == "cast ends"]
        st = [r for r in ce if r["stays"]]
        go = [r for r in ce if not r["stays"]]
        early = collections.Counter(r["from"] for r in st if r["order"][:1] != [r["is"]])
        print("  cast ends: user stays", len(st), "brain would go", sum(early.values()), dict(early), "| user goes", len(go), "brain stays", sum(r["order"][0] == gr.get(r["from"], P.ground_of(r["from"])) for r in go if r["order"]))
        out[s] = dict(journeys=len(J), ring=dict(collections.Counter(d)), same_way=[sum(on), len(on)], by={str(a): {str(k): v for k, v in tab[a].items()} for a in tab}, back=[sum(ub), sum(bb), len(ub)],
                      steps={str(k): v for k, v in t.items()})
    print("\nTHE FIT: name first %, log-likelihood a journey, n;  weights: seconds, seen, number, onward, fresh (, back) in seconds of travel")
    NM = ("K1", "K2", "K3t", "CFt", "K4", "N5", "REF")
    for back in (False, True):
        M = {s: moments(s, back) for s in NM}
        for on in (("K1", "K3t"), ("K1", "CFt"), ("K1", "K3t", "CFt"), ("CFt",), ("K3t",), ("K1",)):
            w = softfit([r for s in on for r in M[s]], 6 if back else 5)
            res = {s: named(M[s], w) for s in NM}
            print("  back" if back else "      ", on, np.round(w[1:] / w[0], 2).tolist(), f"{w[0]:.2f}/s", {s: v[:2] for s, v in res.items()})
            out[f"fit {'back ' if back else ''}{on}"] = dict(w=[float(v) for v in w], res=res)
    n = {s: len(moments(s, True)) for s in NM}
    print(n)
    (W.SW / "where.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
