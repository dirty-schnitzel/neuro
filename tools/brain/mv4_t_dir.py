"""MV-4 T, follow-up, question 4: THE DIRECTION'S PULL IN THE CHOICE OF A PLACE. replay_where.py's softmax over the user's journeys (R2/choice_rows_<s>.pkl: the last cast on
one floor -> the next on another) with a term more: 1 for a place whose way BEGINS to the side we go to (mover.Ways' first leg from where we stood; 0 straight up / down or the other side).
   python tools/brain/mv4_t_dir.py          -> t\\dir.json     (needs t\\looks_<s>.pkl for the keys)
"the side we go to" at four moments: BEFORE = 0.35 s before the last shot's first key; SHOT = at its attack key; ASK = 0.15 s after that (where the walk through the last kill asks);
T = R2's own decision moment (the last cast's cycle over, or the leaving: by then the user walks to the place already - the answer, not a cause).
The side = the walk key down (the later of two), else the hop under way (half the walk speed or more). Fitted on K1 + K3, graded on REF, K2, K4, N5. Nothing is written to styles/."""
import json, pickle, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, replay_where as RW
SPD = {"N5": (150., 120.7, 250.)}
WHEN = ("BEFORE", "SHOT", "ASK", "T")


def ways(m, walk, climb, reach):
    from neuro.brain.utility.places import Places
    from neuro.brain.utility.mover import Ways
    from neuro.track.graph import Graph
    from neuro.nav.body import Motion
    from neuro.config import Config
    P = Places(Graph.for_map(m, K.ROOT / "assets" / "mcw", edges=False), Config().utility); P.cut(reach)
    return P, Ways(P, Motion(walk, climb, 555., 2000.), Config())


def data(s):
    d = pickle.load(open(K.OUT / f"looks_{s}.pkl", "rb"))
    P, W = ways(int(d["map"]), *SPD.get(s, (162.6, 129.7, 400.)))
    ct = np.array([c["t"] for c in d["casts"]]); T = np.array([r[0] for r in d["rows"]])
    wk = sorted((p[0], p[1] or 1e9, x) for x, k in ((-1, "left"), (1, "right")) for p in d["keys"][k])
    st = np.array([w[0] for w in wk])
    def going(t):
        for j in range(np.searchsorted(st, t, "right") - 1, -1, -1):
            if wk[j][1] > t: return wk[j][2]
            if t - wk[j][0] > 60: break
        r = d["rows"][min(np.searchsorted(T, t), len(T) - 1)]
        return 0 if r[4] != "air" or abs(r[8] or 0) < .5 * d["speed"] else 1 if r[8] > 0 else -1
    pg = P.ground[P.point_place]; out = []; lost = 0
    for r in pickle.loads((RW.R2 / f"choice_rows_{s}.pkl").read_bytes()):
        fl = sorted(r["feat"])
        if r["b"] not in fl: continue
        k = np.searchsorted(ct, r["t"] + .05) - 1
        if k < 0 or r["t"] - ct[k] > 4: lost += 1; continue
        c = d["casts"][k]; a = int(r["a"])
        if a not in W.map.floors: lost += 1; continue
        f = W.map.floors[a]; x = float(np.clip(r["x"], f.left, f.right)); secs = W.secs(a, x); side = []
        for g in fl:
            i = np.flatnonzero(pg == P.ground_of(int(g))) if P.ground_of(int(g)) is not None else []
            if not len(i) or not np.isfinite(secs[i]).any(): side.append(0); continue
            p = int(i[np.argmin(secs[i])]); legs, _ = W.to(a, x, int(P.point_node[p]), float(P.px[p]))
            dx = 0 if legs is None else (float(P.px[p]) if not legs else float(legs[0].x)) - x
            side.append(0 if abs(dx) < 10 else 1 if dx > 0 else -1)
        X = np.array([[-z["secs"], float(z["n"] > 0), np.log2(max(1, z["n"])), float(np.nan_to_num(z["ahead"]) > 0), float(z["since"] < RW.FRESH_S)] for z in (r["feat"][g] for g in fl)])
        t0 = (c["tj"] or c["t"])
        out.append(dict(X=X, y=fl.index(r["b"]), side=np.array(side), go=dict(BEFORE=going(t0 - .35), SHOT=going(c["t"]), ASK=going(c["t"] + .15), T=going(r["t"])), kind=c["kind"], f=c["f"], t=r["t"]))
    print(s, "journeys", len(out), "left out", lost, "| the way to the user's next place begins toward the side gone to (of the journeys with both sides known):",
          {m: "%.2f of %d" % (np.mean([j["side"][j["y"]] == j["go"][m] for j in q]), len(q)) for m in WHEN for q in [[j for j in out if j["go"][m] and j["side"][j["y"]]]]})
    return out


def rows(J, onward, when):
    out = []
    for j in J:
        X = j["X"] if onward else np.delete(j["X"], 3, axis=1)
        if when: X = np.column_stack([X, (j["side"] == j["go"][when]) * float(j["go"][when] != 0)])
        out.append((X, j["y"]))
    return out


def fit(R):
    n = R[0][0].shape[1]; w = np.zeros(n)
    for _ in range(100):
        g, h = -1e-2 * w, -1e-2 * np.eye(n)
        for x, y in R:
            p = x @ w; p = np.exp(p - p.max()); p /= p.sum(); mu = p @ x
            g = g + x[y] - mu; h = h - (x.T * p) @ x + np.outer(mu, mu)
        s = np.linalg.solve(h, g); w = w - s * min(1., 1. / max(1e-9, abs(s).max()))
        if abs(s).max() < 1e-6: break
    return w


def grade(J, R, w):
    ll = first = side = n2 = 0
    for j, (x, y) in zip(J, R):
        v = x @ w; p = np.exp(v - v.max()); p /= p.sum(); ll += np.log(p[y]); k = int(v.argmax()); first += k == y
        if j["side"][y]: n2 += 1; side += j["side"][k] == j["side"][y]
    return dict(ll=round(ll / len(J), 4), first=round(first / len(J), 3), side=round(side / max(1, n2), 3), n=len(J), n_side=n2)


if __name__ == "__main__":
    K.idle(); D = {s: data(s) for s in ("K1", "K3", "REF", "K2", "K4", "N5")}; on = D["K1"] + D["K3"]; rng = np.random.default_rng(1); res = {}
    for ow in (True, False):
        for when in (None,) + WHEN:
            R = rows(on, ow, when); w = fit(R); nm = ("onward" if ow else "no onward") + (f" + going at {when}" if when else "")
            b = None
            if when:
                z = []
                for _ in range(200):
                    i = rng.integers(0, len(R), len(R)); v = fit([R[k] for k in i]); z.append(v[-1] / v[0])
                b = [round(float(q), 2) for q in np.percentile(z, (2.5, 97.5))]
            g = {s: grade(D[s], rows(D[s], ow, when), w) for s in ("REF", "K2", "K4", "N5")}
            res[nm] = dict(per_s=float(w[0]), secs=[round(float(x / w[0]), 3) for x in w[1:]], dir_s=None if not when else round(float(w[-1] / w[0]), 3), ci=b, on=grade(on, R, w), graded=g)
            print(f"{nm:30s} {w[0]:.2f}/s terms s {res[nm]['secs']} dir {res[nm]['dir_s']} {b} | on it ll {res[nm]['on']['ll']} |", " ".join(f"{s} ll {x['ll']:.3f} first {x['first']:.2f} side {x['side']:.2f}" for s, x in g.items()))
    # the same weight capture by capture (is it one number?), at ASK and BEFORE
    for when in ("BEFORE", "ASK"):
        print(when, "fitted on each alone, s:", {s: round(float(v[-1] / v[0]), 2) for s in D for v in [fit(rows(D[s], False, when))]})
        for k, f in (("moving jump-shot", lambda j: j["kind"] in ("jump", "move")), ("the other kinds", lambda j: j["kind"] not in ("jump", "move"))):
            q = [j for s in D for j in D[s] if f(j)]; v = fit(rows(q, False, when)); print("    last shot a", k, len(q), "s %.2f" % (v[-1] / v[0]))
    json.dump(res, open(K.OUT / "dir.json", "w"), indent=1)
