"""Movement plan, wave 2, R2 question 3, continued: what the simple rules miss. Reads R2/choice_rows_<s>.pkl (run mv_r2_choice.py first).

    python tools/brain/mv_r2_more.py REF K1 K2        -> R2/more.json

two-stage    the nearest floor with a live mob in view ("shoot"), and when there is none the nearest used floor
passed by    journeys that start with a shootable mob in view for another floor and end on a floor that had none: how much nearer the
             destination was than that mob, whether that mob's floor was cast from, or that mob killed, within 10 s
fit          a choice model over the used floors other than the one left: score = sum of weight x feature, P = softmax. Weights divided
             by the one of a second of the way = "worth so many seconds". Fitted on one capture, graded on the others (first / first
             two / mean log-likelihood against a uniform draw). Features: secs (the seconds to the floor's nearest cell), mob (1 =
             a live mob in view can be shot from it), more (log2 of their number), believed (mobs expected on its unseen points),
             fresh (exp(-t / 15 s) since the last cast from it), ahead (+1 / -1: the side we moved to last; 0 for floors longer
             than 1800 px), up (+1 the floor is higher)
"""
import json
import pickle
import sys

import numpy as np

import mv_r2_lib as L

F = ("secs", "mob", "more", "believed", "fresh", "ahead", "up")


def vec(z):
    return [-z["secs"], float(z["n"] > 0), np.log2(max(1, z["n"])), z["believed"], np.exp(-z["since"] / 15), float(np.nan_to_num(z["ahead"])), z["up"]]


def data(rows):
    out = []
    for r in rows:
        fl = sorted(r["feat"])
        if r["b"] in fl:
            out.append((np.array([vec(r["feat"][f]) for f in fl]), fl.index(r["b"])))
    return out


def fit(D, use):
    w = np.zeros(len(F))
    m = np.array([f in use for f in F])
    for _ in range(100):                                      # Newton with a step limit, a small ridge
        g, H = -1e-2 * w, -1e-2 * np.eye(len(F))
        for X, y in D:
            p = X @ w
            p = np.exp(p - p.max())
            p /= p.sum()
            mu = p @ X
            g = g + X[y] - mu
            H = H - (X.T * p) @ X + np.outer(mu, mu)
        s = np.zeros(len(F))
        s[m] = np.linalg.solve(H[np.ix_(m, m)], g[m])
        w = w - s * min(1.0, 1.0 / max(1e-9, np.abs(s).max()))
        if np.abs(s).max() < 1e-6:
            break
    se = np.full(len(F), np.nan)
    se[m] = np.sqrt(np.diag(np.linalg.inv(-H[np.ix_(m, m)])))
    return w, se


def grade(D, w):
    a = b = ll = lu = 0
    for X, y in D:
        p = X @ w
        p = np.exp(p - p.max())
        p /= p.sum()
        o = np.argsort(-p)
        a += o[0] == y
        b += y in o[:2]
        ll += np.log(p[y])
        lu += -np.log(len(p))
    n = len(D)
    return dict(n=n, first=a / n, first_two=b / n, ll=ll / n, ll_uniform=lu / n)


def main(names):
    out, D = {}, {}
    for s in names:
        b = L.bundle(s)
        W = L.world(b)
        rows = pickle.loads((L.OUT / f"choice_rows_{s}.pkl").read_bytes())
        D[s] = data(rows)
        out[s] = R = {}
        n = len(rows)
        a1 = a2 = 0
        near = [sorted(r["feat"], key=lambda f: r["feat"][f]["secs"]) for r in rows]
        for r, nr in zip(rows, near):
            o = r["orders"]["shoot nearest"]
            z = o + [f for f in nr if f not in o]
            a1 += z[:1] == [r["b"]]
            a2 += r["b"] in z[:2]
        R["two_stage"] = [a1 / n, a2 / n, n]
        R["nearest_used_floor"] = [sum(z[0] == r["b"] for z, r in zip(near, rows)) / n, sum(r["b"] in z[:2] for z, r in zip(near, rows)) / n]
        print(f"\n#### {s}: {n} journeys; two-stage rule first {a1 / n:.1%}, first two {a2 / n:.1%}; simply the nearest used floor, mobs or not: "
              f"{R['nearest_used_floor'][0]:.1%} / {R['nearest_used_floor'][1]:.1%}")
        by = [r for r in rows if r["pf_shoot"] and r["b"] not in r["pf_shoot"]]
        has = [r for r in rows if r["pf_shoot"]]
        dt = [min(v[0] for v in r["pf_shoot"].values()) - r["secs"] for r in by]
        ct = np.array([c["t"] for c in b.casts])
        kt = {k["vic"][0]: b.casts[k["cast"]]["t"] for k in b.kills if k["vic"]}
        late = got = gotb = 0
        for r in by:
            i0, i1 = np.searchsorted(ct, r["t2"] - .01), np.searchsorted(ct, r["t"] + 10)
            f = min(r["pf_shoot"], key=lambda f: r["pf_shoot"][f][0])
            late += any(b.casts[i]["floor"] in r["pf_shoot"] and b.casts[i]["floor"] != r["a"] for i in range(i0, i1))
            got += any(kt.get(m[0], 1e9) <= r["t"] + 10 for m in r["live"])
            ms = [m for m, w in zip(r["live"], L.win(W, r["live"])[np.flatnonzero(W.fl == f)].any(0)) if w]
            gotb += any(kt.get(m[0], 1e9) <= r["t"] + 10 for m in ms)
        q = max(1, len(by))
        R["passed_by"] = dict(n=len(by), of=len(has), nearer_s=L.q(dt), dest_nearer=float(np.mean(np.array(dt) > 0)), cast_from_10s=late / q,
                              any_visible_killed_10s=got / q, nearest_killed_10s=gotb / q, found=float(np.mean([r.get("arr5_sh", 0) > 0 for r in by])))
        print(f"  a mob in view for another floor, but gone to a floor with none: {len(by)} of {len(has)} ({len(by) / len(has):.1%}); the nearest of those mobs was "
              f"farther than the destination by {L.qs(dt)} s (farther in {R['passed_by']['dest_nearer']:.0%}); within 10 s: cast from a floor that had one "
              f"{late / q:.0%}, killed any mob that was in view {got / q:.0%}, killed the nearest one {gotb / q:.0%}; a mob in reach at the destination "
              f"{R['passed_by']['found']:.0%}")
        ch = [r["pf_shoot"][r["b"]] for r in rows if r["b"] in r["pf_shoot"]]
        no = [v for r in rows for f, v in r["pf_shoot"].items() if f != r["b"]]
        R["chosen"] = dict(secs=L.q([v[0] for v in ch]), mobs=L.q([v[1] for v in ch], 0), mean=float(np.mean([v[1] for v in ch])))
        R["not_chosen"] = dict(secs=L.q([v[0] for v in no]), mobs=L.q([v[1] for v in no], 0), mean=float(np.mean([v[1] for v in no])))
        print(f"  floors with a mob in view, chosen: {L.qs([v[0] for v in ch])} s away, mean {R['chosen']['mean']:.2f} mobs; not chosen: "
              f"{L.qs([v[0] for v in no])} s, mean {R['not_chosen']['mean']:.2f}")
        # the nearest and the richest floor disagree: which one was taken
        dis = [r for r in rows if len(r["pf_shoot"]) > 1 and r["pf_shoot"][r["orders"]["shoot most"][0]][1] > r["pf_shoot"][r["orders"]["shoot nearest"][0]][1]]
        tn, tm = sum(r["b"] == r["orders"]["shoot nearest"][0] for r in dis), sum(r["b"] == r["orders"]["shoot most"][0] for r in dis)
        ex = [r["pf_shoot"][r["orders"]["shoot most"][0]][0] - r["pf_shoot"][r["orders"]["shoot nearest"][0]][0] for r in dis]
        R["nearest_against_most"] = dict(n=len(dis), nearest=tn, most=tm, other=len(dis) - tn - tm, extra_s=L.q(ex))
        print(f"  the richest floor is not the nearest one ({len(dis)} journeys, it is {L.qs(ex)} s farther): the nearest taken {tn}, the richest {tm}, another {len(dis) - tn - tm}")
    out["fit"] = {}
    for nm, use in (("seconds alone", ("secs",)), ("seconds + mob in view", ("secs", "mob")), ("+ their number", ("secs", "mob", "more")),
                    ("+ believed", ("secs", "mob", "more", "believed")), ("all", F)):
        for s in names:
            w, se = fit(D[s], use)
            g = {t: grade(D[t], w) for t in names}
            out["fit"][f"{nm} | {s}"] = dict(w=dict(zip(F, w.tolist())), se=dict(zip(F, se.tolist())), seconds={f: float(v / w[0]) for f, v in zip(F, w)}, grade=g)
            print(f"\nfit on {s}, {nm}: " + ", ".join(f"{f} {v:+.2f} (se {e:.2f}) = {v / w[0]:+.2f} s" for f, v, e in zip(F, w, se) if f in use))
            print("   " + "; ".join(f"{t}{' (fitted)' if t == s else ''} first {x['first']:.1%} first two {x['first_two']:.1%} ll {x['ll']:.2f} (uniform {x['ll_uniform']:.2f}, n {x['n']})"
                                    for t, x in g.items()))
    (L.OUT / ("more.json" if len(names) > 1 else f"more_{names[0]}.json")).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["REF", "K1", "K2"])
