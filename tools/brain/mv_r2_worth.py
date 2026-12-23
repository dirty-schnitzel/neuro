"""Movement plan, wave 2, R2: does the user choose by a mob's worth (EXP), by its EXP a blow, or by nearness? N5 (seven kinds, 4-26 EXP, 1-3
blows), K3 (Jr. Necki 39 / 1, Ligator 58 / 3), K4 (41 / 1.8, 45 / 2.0). Run mv_r2_choice.py for each first.

    python tools/brain/mv_r2_worth.py N5 K3 K4        -> R2/worth.json;   also the ladder of N5's five long floors

ladder   the steps between the five long floors (short side steps on the way passed over): does the next one go the same way (up / down)?
FLOOR    the choice at a journey's start among the used floors (mv_r2_more.py's model: seconds of the way, a mob in view, ...) with the mobs
         valued in different forms: log2 of their number, of their summed EXP, of their summed EXP a blow, of the best EXP / EXP a blow
         (each over the map's mean mob, so that weights compare between maps)
MOB      (many more cases) at the end of every cast that killed: which live mob in view does the user's next cast hit? Features: way = the
         seconds to the nearest cell it can be shot from; dx = the sideways distance in seconds of our walk; begun = already hit; then its worth.
         The mob hit is the step-5 tracker's blow 0.2-1.3 s after the key, matched to the kept replay's mobs by kind and place
Judged by the mean log-likelihood on held-out cases (10 folds, 5 shuffles): a form that is only noise makes it WORSE.
"""
import bisect
import collections
import json
import pickle
import sys

import numpy as np

import mv_r2_lib as L
from mv_r2_kinds import step5
from mv_r2_loop import RNG, markov, sequence

NAMES = {3: "Blue Snail", 4: "Shroom", 5: "Red Snail", 6: "Stump", 7: "Slime", 9: "Orange Mushroom", 13: "Green Mushroom", 18: "Jr. Necki", 29: "Ligator",
         19: "Horny Mushroom", 21: "Zombie Mushroom"}
FIVE = [16, 58, 86, 132, 168]


def fit(D, ridge=.05):
    k = D[0][0].shape[1]
    w = np.zeros(k)
    for _ in range(200):
        g, H = -ridge * w, -ridge * np.eye(k)
        for X, y in D:
            p = X @ w
            p = np.exp(p - p.max())
            p /= p.sum()
            mu = p @ X
            g = g + X[y] - mu
            H = H - (X.T * p) @ X + np.outer(mu, mu)
        s = np.linalg.solve(H, g)
        w = w - s * min(1., 1. / max(1e-9, np.abs(s).max()))
        if np.abs(s).max() < 1e-6:
            break
    return w, np.sqrt(np.diag(np.linalg.inv(-H)))


def score(D, w):
    ll, a = [], []
    for X, y in D:
        p = X @ w
        p = np.exp(p - p.max())
        p /= p.sum()
        ll.append(np.log(p[y]))
        a.append((p > p[y] + 1e-12).sum() + ((np.abs(p - p[y]) <= 1e-12).sum() - 1) / 2)     # ties share
    return np.array(ll), np.array(a)


def cv(D, reps=5):
    v = []
    for r in range(reps):
        o = np.random.default_rng(r).permutation(len(D))
        z = np.zeros(len(D))
        for f in range(10):
            te = o[f::10]
            tr = np.setdiff1d(o, te)
            w, _ = fit([D[i] for i in tr])
            z[te] = score([D[i] for i in te], w)[0]
        v.append(z)
    return np.mean(v, 0)


def ladder(b, out):
    v = [x for x in sequence(b, "STAND") if x[0] in FIVE]
    seq = [v[0][0]]
    for x in v[1:]:
        if x[0] != seq[-1]:
            seq.append(x[0])
    pos = {f: i for i, f in enumerate(FIVE)}
    st = [pos[y] - pos[x] for x, y in zip(seq, seq[1:])]

    def keep(st, seq):
        z = [(p * q > 0) for p, q, f in zip(st, st[1:], seq[1:]) if f not in (FIVE[0], FIVE[-1])]
        return np.mean(z), len(z)
    k, n = keep(st, seq)
    mk = []
    for _ in range(300):
        z = markov(seq)
        s2 = [pos[y] - pos[x] for x, y in zip(z, z[1:])]
        mk.append(keep(s2, z)[0])
    out["ladder"] = dict(seq=[int(x) for x in seq], steps=st, one_floor=float(np.mean(np.abs(st) == 1)), same_way=float(k), n=n, markov=float(np.nanmean(mk)), markov_p95=float(np.nanpercentile(mk, 95)))
    print(f"ladder {FIVE} (bottom to top): {seq}")
    print(f"  {len(st)} steps, to the next floor {np.mean(np.abs(st) == 1):.0%}; on a floor between the ends the next step keeps the way {k:.0%} of {n} (one step of memory "
          f"{np.nanmean(mk):.0%}, p95 {np.nanpercentile(mk, 95):.0%})")


def show(lab, D, names, base, out):
    ll, r = score(D, fit(D)[0])
    w, se = fit(D)
    c = cv(D)
    d = c - base if base is not None else np.zeros(len(c))
    boot = [d[RNG.integers(len(d), size=len(d))].mean() for _ in range(1000)]
    out[lab] = dict(n=len(D), w=dict(zip(names, w.tolist())), se=dict(zip(names, se.tolist())), first=float((r < .5).mean()), first_two=float((r < 1.5).mean()), cv=float(c.mean()),
                    gain=float(d.mean()), gain_p5_p95=np.percentile(boot, [5, 95]).tolist())
    print(f"   {lab:34s} held out {c.mean():.3f}" + (f" (gain {d.mean():+.3f}, {np.percentile(boot, 5):+.3f}..{np.percentile(boot, 95):+.3f})" if base is not None else "") +
          f"; first {(r < .5).mean():.1%}, first two {(r < 1.5).mean():.1%}; " + ", ".join(f"{a} {x:+.2f}+-{e:.2f}" for a, x, e in zip(names, w, se)))
    return c


def floors(b, rows, out):
    W = L.world(b)
    look = L.Look(b)
    K = L.KINDS[b.s]
    me = np.mean([v[0] for k, v in K.items() for _ in range(sum(1 for q in b.kills if q["vic"] and round(q["exp"]) == round(v[0])))])
    mb = np.mean([v[0] / v[1] for k, v in K.items() for _ in range(sum(1 for q in b.kills if q["vic"] and round(q["exp"]) == round(v[0])))])
    D = collections.defaultdict(list)
    kinds = sorted(K)
    pair = collections.Counter()
    cases = []
    for r in rows:
        fl = sorted(r["feat"])
        if r["b"] not in fl:
            continue
        y = fl.index(r["b"])
        M = L.win(W, r["live"])
        ex = np.array([K[m[1]][0] if m[1] in K else 0. for m in r["live"]])
        pb = np.array([K[m[1]][0] / K[m[1]][1] if m[1] in K else 0. for m in r["live"]])
        F = {k: [] for k in ("n", "sum EXP", "sum EXP a blow", "best EXP", "best EXP a blow", "kind")}
        q = {}
        for f in fl:
            c = look.cells[f]
            on = M[c].any(0) if len(r["live"]) else np.zeros(0, bool)
            s, z = -r["feat"][f]["secs"], float(on.any())
            lg = lambda v, m: np.log2(max(v, 1e-9) / m) if z else 0.  # noqa: E731
            F["n"].append([s, z, np.log2(max(1, on.sum()))])
            F["sum EXP"].append([s, z, lg(ex[on].sum(), me)])
            F["sum EXP a blow"].append([s, z, lg(pb[on].sum(), mb)])
            F["best EXP"].append([s, z, lg(ex[on].max(initial=0), me)])
            F["best EXP a blow"].append([s, z, lg(pb[on].max(initial=0), mb)])
            F["kind"].append([s] + [float(any(m[1] == k for m, o in zip(r["live"], on) if o)) for k in kinds])
            if z:
                q[f] = (-s, float(ex[on].max()), float(pb[on].max()), float(ex[on].sum()))
        for k in F:
            D[k].append((np.array(F[k]), y))
        if len(q) >= 2 and r["b"] in q:
            near, be, bb, su = (max(q, key=lambda f: (-q[f][0], q[f][1])), max(q, key=lambda f: (q[f][1], -q[f][0])), max(q, key=lambda f: (q[f][2], -q[f][0])), max(q, key=lambda f: (q[f][3], -q[f][0])))
            pair["n"] += 1
            for nm, g in (("dearest mob", be), ("best EXP a blow", bb), ("most EXP", su)):
                if g != near:
                    pair[f"{nm}: not the nearest"] += 1
                    pair[f"{nm}: nearest taken"] += r["b"] == near
                    pair[f"{nm}: it taken"] += r["b"] == g
            cases.append((round(r["t"], 1), r["a"], r["b"], {f: tuple(round(x, 1) for x in v) for f, v in q.items()}))
    print(f" FLOOR: {len(D['n'])} journeys (a mob in view for another used floor in {sum(X[:, 1].any() for X, _ in D['n'])}); the destination and 1+ others had one: {dict(pair)}")
    o = out["floor"] = dict(pairs=dict(pair), cases=[str(c) for c in cases])
    base = show("the way + a mob in view", [(X[:, :2], y) for X, y in D["n"]], ["way", "mob"], None, o)
    for k in ("n", "sum EXP", "sum EXP a blow", "best EXP", "best EXP a blow"):
        show("+ log2 " + k, D[k], ["way", "mob", k], base, o)
    show("one weight a kind", D["kind"], ["way"] + [NAMES[k] for k in kinds], base, o)


def mobs(b, S5, out):
    W = L.world(b)
    look = L.Look(b)
    K = L.KINDS.get(b.s)
    match, blows, died, kind = S5
    al = sorted((t, i) for i, v in blows.items() for t in v)
    tt = [x[0] for x in al]
    ct = [c["t"] for c in b.casts]

    def hit(n):
        """the mob cast n hit: the first blow 0.2-1.3 s after its key that is nearer to this cast's 0.55 s than to the next one's"""
        best = None
        for j in range(bisect.bisect_left(tt, ct[n] + .2), bisect.bisect_right(tt, ct[n] + 1.3)):
            t, i = al[j]
            if n + 1 < len(ct) and abs(t - ct[n + 1] - .6) < abs(t - ct[n] - .6):
                break
            best = best or i
        return best
    H = [hit(n) for n in range(len(ct))]
    P = []
    for n in range(len(ct) - 1):
        c, d = b.casts[n], b.casts[n + 1]
        if c["exp"] <= 0 or H[n + 1] is None or any(a <= c["t"] <= z for a, z in L.PLAIN.get(b.s, ())) or L.longest(b, L.ix(b, c["t"]), L.ix(b, d["t"])) > 2:
            continue
        P.append((n, min(c["end"], d["start"])))
    S = look.snaps([p[1] for p in P])
    vic = collections.defaultdict(set)
    for k in b.kills:
        if k["cast"] is not None and k["vic"]:
            vic[k["cast"]].add(k["vic"][0])
    v = W.v
    D, miss = [], collections.Counter()
    kinds = sorted(K) if K else []
    stat = collections.Counter()
    pick = collections.Counter()
    offer = collections.Counter()
    for (n, t), r in zip(P, S):
        i = L.ix(b, t)
        if r.blind or not np.isfinite(b.x[i]) or b.floor[i] <= 0:
            miss["no place"] += 1
            continue
        ms = [m for m in r.live if m[0] not in vic[n] and (not K or m[1] in K)]
        ids = [match(dict(kind=m[1], x=m[2], y=m[3]), t) for m in ms]
        keep = [k for k, q in enumerate(ids) if q is not None and q != H[n] and died.get(q, 1e9) > t + .1]
        ms, ids = [ms[k] for k in keep], [ids[k] for k in keep]
        if H[n + 1] not in ids:
            miss["the mob hit was not in view at the decision"] += 1
            continue
        if len(set(ids)) < 2:
            miss["only one mob in view"] += 1
            continue
        d = W.D[L.cell(W, int(b.floor[i]), b.x[i], b.y[i]), :W.nf]
        M = L.win(W, ms)
        way = np.where(M, d[:, None], np.inf).min(0)
        way = np.minimum(way, 60.)
        dx = np.abs(np.array([m[2] for m in ms]) - b.x[i]) / v
        bg = np.array([float(any(q <= t + .3 for q in blows.get(z, ()))) for z in ids])
        y = ids.index(H[n + 1])
        X = [-way, -dx, bg]
        if K:
            ex, bl = (np.array([K[m[1]][q] for m in ms]) for q in (0, 1))
            X += [np.log2(ex), np.log2(ex / bl), np.log2(bl)] + [np.array([float(m[1] == k) for m in ms]) for k in kinds]
        D.append((np.array(X).T, y))
        stat["n"] += 1
        stat["the way is the shortest"] += way[y] <= way.min() + .05
        stat["nearest sideways of those with the shortest way"] += dx[y] <= dx[way <= way.min() + .05].min() + 1e-6
        if K:
            z = (way <= way[y] + .5) & (dx <= dx[y] + .5)      # what was offered no farther away than the one taken
            if len(set(ex[z])) > 1:
                stat["a dearer and a cheaper one as near"] += 1
                stat["... the dearest taken"] += ex[y] == ex[z].max()
                stat["... expected at random"] += float((ex[z] == ex[z].max()).mean())
                stat["... the best EXP a blow taken"] += (ex / bl)[y] >= (ex / bl)[z].max() - 1e-9
                stat["... that at random"] += float(((ex / bl)[z] >= (ex / bl)[z].max() - 1e-9).mean())
            pick[ms[y][1]] += 1
            for m in ms:
                offer[m[1]] += 1
    print(f" MOB: {len(D)} choices after a kill with 2 or more live mobs in view (left out: {dict(miss)}); mobs offered {L.qs([len(X) for X, _ in D], 0)}")
    print("   ", {k: round(x, 1) for k, x in stat.items()})
    o = out["mob"] = dict(stat={k: float(x) for k, x in stat.items()}, left_out=dict(miss))
    base = show("way + dx + begun", [(X[:, :3], y) for X, y in D], ["way", "dx", "begun"], None, o)
    if not K:
        return
    print("    taken / offered:", {NAMES[k]: f"{pick[k]}/{offer[k]}" for k in kinds})
    for lab, c in (("+ log2 EXP", [3]), ("+ log2 EXP a blow", [4]), ("+ log2 blows", [5]), ("+ log2 EXP + log2 blows", [3, 5])):
        show(lab, [(X[:, [0, 1, 2] + c], y) for X, y in D], ["way", "dx", "begun"] + lab[2:].split(" + "), base, o)
    k = list(range(6, 6 + len(kinds)))
    show("+ one weight a kind", [(X[:, [0, 1, 2] + k], y) for X, y in D], ["way", "dx", "begun"] + [NAMES[q] for q in kinds], base, o)


def main(names):
    out = {}
    for s in names:
        b = L.bundle(s)
        out[s] = {}
        print(f"\n#### {s}")
        if s == "N5":
            ladder(b, out[s])
        if s in L.KINDS:
            floors(b, pickle.loads((L.OUT / f"choice_rows_{s}.pkl").read_bytes()), out[s])
        mobs(b, step5(b), out[s])
    (L.OUT / "worth.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["N5", "K3", "K4"])
