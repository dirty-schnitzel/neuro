"""Movement plan, S2: ONE RULE OR THE USER'S HABITS CHANGING FROM MAP TO MAP? Two tests on the casts of mv_s2_lib (its kinds,
`thrown` and casts with no target left out).

    python tools/brain/mv_s2_rule.py [NAME ...] [--base REF]      -> S2/rule.json, S2/rule.txt

A  the cells        (moving | first | the target's distance in fifths of the reach): per cell the kinds' shares of a recording
                    against the base's, n and the difference in points; then the difference of the whole shares cut in two:
                    MIX (the base's cell shares under this recording's cells, less the base's shares) + WITHIN (the rest:
                    the same situation played differently). Cells the base has under 8 casts of back off to (moving | first).
B  the transfer     a multinomial logit of the kind on inputs only, fitted on every OTHER recording and graded on this one:
                      hab   moving, first, the distance band (the habit table's key)
                      +K    hab + K (the casts a kill takes of the target's kind, this recording's mean: what a bot knows
                            from its own damage) + will it live (K less the hits it already has >= 1.5)
                      +near +K + live mobs within 100 / 200 px / the reach
                      own   the +near inputs fitted on this recording's other 60-second blocks (5 folds): what any rule on
                            these inputs could reach here
                      flat  this recording's own shares, no inputs (the same folds)
                    log-loss a cast (lower is better), the kinds' shares it predicts beside the real ones, and TV = half
                    the sum of their differences (0 = the same mix, 1 = none in common).
                    A recording for which "+near" is near "own" is explained by the one rule. The recordings of one map
                    and character are left out together (REF + K1; M1 + M2 + K4; M3 + K3).
"""
import json
import sys

import numpy as np

import mv_s2_lib as L
from mv_s2_lib import KINDS

FAMILY = {"REF": 1, "K1": 1, "K2": 2, "M1": 3, "M2": 3, "K4": 3, "M3": 4, "K3": 4, "JJ2": 5, "N5": 6}


def rows(s, floor=False):
    d = L.load(s, need_a=False)
    K = {}
    for m in d.info["KD"]:
        z = [k["sure"] for k in d.kills if k["mob"] is not None and k.get("kind") == m and k["chain"]]
        if z:
            K[m] = float(np.mean(z))
    had, out = {}, []
    allK = float(np.mean([k["sure"] for k in d.kills if k["mob"] is not None and k["chain"]]))
    for c in d.casts:
        h = had.get(c["tg"], 0)
        if c["how"] in ("kill", "react"):
            had[c["tg"]] = h + 1
        if any(x <= c["t"] < y for x, y in L.OUTSIDE.get(s, ())):
            continue
        if floor and c["kind"] == "move":
            continue
        if c["kind"] == "thrown" or not c["ok"] or c["band"] is None:
            continue
        k = K.get(c["tkind"], allK)
        out.append(dict(y=KINDS.index(c["kind"]), mov=int(c["moving"]), first=int(c["first"]), band=c["band"], K=k,
                        live=int(k - h >= 1.5), n100=min(c["n100"], 3), n200=min(c["n200"], 4), nR=min(c["nR"], 5),
                        blk=int(c["t"] // 60)))
    return out


def X(R, what):
    f = [[1, r["mov"], r["first"], r["mov"] * r["first"]] + [r["band"] == b for b in range(5)] for r in R]
    if what != "hab":
        f = [a + [np.log(r["K"]), r["live"], r["live"] * r["mov"], np.log(r["K"]) * r["mov"]] for a, r in zip(f, R)]
    if what in ("+near", "own"):
        f = [a + [r["n100"], r["n200"], r["nR"], r["n100"] * r["live"]] for a, r in zip(f, R)]
    return np.array(f, float)


def fit(x, y, w=None, l2=2.0):
    """softmax regression by Newton-free gradient steps with momentum (the inputs are few and scaled alike)"""
    k, n = len(KINDS), len(y)
    mu, sd = x.mean(0), x.std(0) + 1e-9
    mu[0], sd[0] = 0, 1
    sd[sd < 1e-6] = 1
    z = (x - mu) / sd
    Y = np.eye(k)[y]
    w = np.ones(n) if w is None else w
    w = w / w.sum() * n
    B = np.zeros((z.shape[1], k))
    V = np.zeros_like(B)
    for _ in range(1500):
        p = np.exp(z @ B - (z @ B).max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        g = z.T @ ((p - Y) * w[:, None]) / n + l2 * np.vstack([0 * B[:1], B[1:]]) / n
        V = 0.9 * V - 0.3 * g
        B += V

    def prob(q):
        s = ((q - mu) / sd) @ B
        p = np.exp(s - s.max(1, keepdims=True))
        return p / p.sum(1, keepdims=True)
    return prob


def score(p, y):
    p = 0.98 * p + 0.02 / len(KINDS)
    real = np.bincount(y, minlength=len(KINDS)) / len(y)
    return dict(loss=round(float(-np.log(p[np.arange(len(y)), y]).mean()), 3), pred=[round(100 * float(v), 1) for v in p.mean(0)],
                TV=round(float(np.abs(p.mean(0) - real).sum() / 2), 3), hit=round(100 * float((p.argmax(1) == y).mean()), 1))


def main():
    argv = sys.argv[1:]
    base = argv[argv.index("--base") + 1] if "--base" in argv else "REF"
    argv = [a for i, a in enumerate(argv) if a != "--base" and (i == 0 or argv[i - 1] != "--base")]
    S = L.names(argv)
    D = {s: rows(s) for s in S}
    out, txt = {"kinds": KINDS}, []
    say = txt.append
    # A
    b = D[base]
    cell = lambda r: (r["mov"], r["first"], r["band"])  # noqa: E731
    sh = lambda R: np.bincount([r["y"] for r in R], minlength=5) / max(len(R), 1)  # noqa: E731
    out["cells"], out["split"] = {}, {}
    say(f"A. cells moving|first|band, the shares {KINDS} in %, against {base}")
    for s in S:
        if s == base:
            continue
        mix = np.zeros(5)
        say(f"-- {s} (n {len(D[s])})")
        for c in sorted({cell(r) for r in D[s]}, reverse=True):
            m = [r for r in D[s] if cell(r) == c]
            o = [r for r in b if cell(r) == c]
            o2 = o if len(o) >= 8 else [r for r in b if cell(r)[:2] == c[:2]] or b
            mix += len(m) * sh(o2)
            key = f"{'moving' if c[0] else 'still'}|{'first' if c[1] else 'later'}|{c[2]}"
            out["cells"][f"{s} {key}"] = dict(n=len(m), n_base=len(o), here=(100 * sh(m)).round(1).tolist(), base=(100 * sh(o)).round(1).tolist())
            if len(m) >= 10 and len(o) >= 10:
                say(f"   {key:18s} n {len(m):4d} / {len(o):4d}  here {'/'.join(f'{v:.0f}' for v in 100 * sh(m)):18s} {base} "
                    f"{'/'.join(f'{v:.0f}' for v in 100 * sh(o)):18s} diff {'/'.join(f'{v:+.0f}' for v in 100 * (sh(m) - sh(o)))}")
        mix /= len(D[s])
        tot, mx = 100 * (sh(D[s]) - sh(b)), 100 * (mix - sh(b))
        out["split"][s] = dict(total=tot.round(1).tolist(), mix=mx.round(1).tolist(), within=(tot - mx).round(1).tolist())
        say(f"   ALL: total {'/'.join(f'{v:+.1f}' for v in tot)} = mix {'/'.join(f'{v:+.1f}' for v in mx)} + within "
            f"{'/'.join(f'{v:+.1f}' for v in tot - mx)}")
    # B
    out["transfer"] = {}
    transfer(S, D, out["transfer"], say, "all casts")
    transfer(S, {s: rows(s, True) for s in S}, out.setdefault("transfer, floor casts", {}), say, "FLOOR casts (no shot during a move between floors)")
    inside(S, out.setdefault("inside", {}), say)
    (L.OUT / "rule.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (L.OUT / "rule.txt").write_text("\n".join(txt), encoding="utf-8")
    print("\n".join(txt))


def inside(S, out, say):
    """C: inside ONE recording (one map, one day): the floor casts by the mob kind shot at (its mean casts a kill), and by the
    casts it still needs (hindsight; targets killed)"""
    say("\nC. inside one recording, floor casts: jump/place/ground/held %, a walk key down %, the next cast from the same spot %")
    for s in S:
        d = L.load(s, need_a=False)
        C = [(c, d.casts[i + 1] if i + 1 < len(d.casts) else None) for i, c in enumerate(d.casts)]
        C = [z for z in C if z[0]["kind"] in KINDS[:4] and z[0]["ok"] and z[0]["how"] in ("kill", "react")]
        G = {}
        for c, e in C:
            nm = d.info["KD"][c["tkind"]]["name"] if c["tkind"] is not None else "?"
            G.setdefault("kind " + nm, []).append((c, e))
            if c["need"]:
                G.setdefault(f"need {min(c['need'], 3)}{'+' if c['need'] >= 3 else ''}{' first' if c['first'] else ' later'}", []).append((c, e))
        for g in sorted(G):
            V = G[g]
            if len(V) < 10:
                continue
            f = [100 * np.mean([c["kind"] == k for c, _ in V]) for k in KINDS[:4]]
            sp = 100 * np.mean([e is not None and abs(e["x"] - c["x"]) <= 30 and abs(e["gy"] - c["gy"]) <= 30 for c, e in V])
            out[f"{s} {g}"] = dict(n=len(V), kinds=np.round(f, 1).tolist(), walk=round(100 * np.mean([c["walk"] for c, _ in V]), 1), spot=round(float(sp), 1))
            say(f"   {s:4s}{g:24s} n {len(V):4d}  {'/'.join(f'{v:.0f}' for v in f):16s} walk {100 * np.mean([c['walk'] for c, _ in V]):3.0f}  spot {sp:3.0f}")


def transfer(S, D, OUT_, say, title):
    sh = lambda R: np.bincount([r["y"] for r in R], minlength=5) / max(len(R), 1)  # noqa: E731
    say(f"\nB. the kind predicted by one rule fitted on the other families: {title}")
    rng = np.random.default_rng(0)
    for s in S:
        y = np.array([r["y"] for r in D[s]])
        tr = [(r, len(D[z])) for z in S if FAMILY[z] != FAMILY[s] for r in D[z]]
        w = np.array([1 / np.sqrt(n) for _, n in tr])                  # a long recording does not outvote the rest by its length
        T = [r for r, _ in tr]
        yt = np.array([r["y"] for r in T])
        res = OUT_[s] = dict(n=len(y), real=(100 * sh(D[s])).round(1).tolist())
        say(f"-- {s} n {len(y)}, real {'/'.join(f'{v:.0f}' for v in 100 * sh(D[s]))}")
        for what in ("hab", "+K", "+near"):
            res[what] = score(fit(X(T, what), yt, w)(X(D[s], what)), y)
        blk = np.array([r["blk"] for r in D[s]])
        fold = {k: i % 5 for i, k in enumerate(rng.permutation(np.unique(blk)))}
        f = np.array([fold[k] for k in blk])
        p, q0 = np.zeros((len(y), 5)), np.zeros((len(y), 5))
        for i in range(5):
            a = f != i
            p[~a] = fit(X([r for r, u in zip(D[s], a) if u], "own"), y[a])(X([r for r, u in zip(D[s], a) if not u], "own"))
            q0[~a] = np.bincount(y[a], minlength=5) / a.sum()
        res["own"], res["flat"] = score(p, y), score(q0, y)
        for what in ("hab", "+K", "+near", "own", "flat"):
            z = res[what]
            say(f"   {what:6s} loss {z['loss']:.3f}  TV {z['TV']:.3f}  right {z['hit']:4.1f} %  predicts {'/'.join(f'{v:.0f}' for v in z['pred'])}")


if __name__ == "__main__":
    main()
