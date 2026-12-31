"""Movement plan, wave 2, R2 question 2: is the user's roaming a circuit? Definitions: mv_r2_lib.

    python tools/brain/mv_r2_loop.py REF K1 K2        -> R2/loop.json

Two sequences of floors, neighbours that repeat taken together: KILL = the floors kills were cast from; STAND = the floors stood
on for 1 s or more (a stay, its hops on the spot included). A rest does not cut a sequence.
successor    of the steps X -> Y, the share where Y is the most common follower of X. `in sample` counts the step itself;
             `held out` = the follower learnt from all other steps (the honest number); `last two` = learnt from (W, X), falling
             back to X where that pair was not seen elsewhere.
chance       the same numbers on 200 shuffles of the sequence (no floor twice running): what the floors' own frequency gives.
             `markov` = on 200 sequences drawn from the one-step table: what one step of memory alone gives.
bits         H(next) and H(next | current), Miller-Madow corrected
repeats      at every position the longest run that already occurred earlier in the sequence (p50, p90, max)
revisit      leaving a floor (its last kill's time / stay's end) -> the next kill's / stay's start there
sweeps       the cast's x (y) cut at its turning points: a turn = coming back 400 px (x) or 200 px (y) from the extreme. The null
             = the same steps between floors in random order
"""
import collections
import json
import sys

import numpy as np

from mv_r2_lib import OUT, bundle, qs, q

RNG = np.random.default_rng(0)


def collapse(v):
    out = []
    for f, a, z in v:
        if out and out[-1][0] == f:
            out[-1][2] = z
        else:
            out.append([f, a, z])
    return out


def follow(seq):
    n = len(seq) - 1
    one, two = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for i in range(n):
        one[seq[i]][seq[i + 1]] += 1
        if i:
            two[(seq[i - 1], seq[i])][seq[i + 1]] += 1
    ins = sum(c.most_common(1)[0][1] for c in one.values()) / n
    h1 = h1b = h2 = h2b = cov = 0
    for i in range(1, n):
        a, b, y = seq[i - 1], seq[i], seq[i + 1]
        c = one[b].copy()
        c[y] -= 1
        r = [k for k, v in c.most_common(2) if v > 0]
        h1 += bool(r) and r[0] == y
        h1b += y in r
        d = two[(a, b)].copy()
        d[y] -= 1
        s = [k for k, v in d.most_common(2) if v > 0]
        cov += bool(s)
        s = s + [k for k in r if k not in s]
        h2 += bool(s) and s[0] == y
        h2b += y in s[:2]
    m = max(1, n - 1)
    return dict(n=n, in_sample=ins, held_out=h1 / m, held_out_first_two=h1b / m, last_two=h2 / m, last_two_first_two=h2b / m, pair_seen=cov / m)


def shuffled(seq):
    s = list(RNG.permutation(seq))
    for _ in range(50):
        bad = [i for i in range(len(s) - 1) if s[i] == s[i + 1]]
        if not bad:
            break
        for i in bad:
            j = int(RNG.integers(len(s)))
            s[i], s[j] = s[j], s[i]
    return s


def markov(seq):
    t = collections.defaultdict(list)
    for a, b in zip(seq, seq[1:]):
        t[a].append(b)
    s = [seq[0]]
    while len(s) < len(seq):
        z = t.get(s[-1])
        s.append(z[int(RNG.integers(len(z)))] if z else seq[int(RNG.integers(len(seq)))])
    return s


def repeats(seq):
    n = len(seq)
    best = np.zeros(n, int)
    prev = np.zeros(n + 1, int)
    for i in range(n - 1, -1, -1):                            # common run lengths of seq[i:] and seq[j:], j < i
        cur = np.zeros(n + 1, int)
        for j in range(i - 1, -1, -1):
            if seq[i] == seq[j]:
                cur[j] = min(prev[j + 1] + 1, i - j)
        best[i] = cur[:i].max() if i else 0
        prev = cur
    i = int(best.argmax())
    return best, [int(x) for x in seq[i:i + best[i]]]


def ent(seq):
    def H(c):
        v = np.array(list(c.values()), float)
        p = v / v.sum()
        return float(-(p * np.log2(p)).sum() + (len(v) - 1) / (2 * v.sum() * np.log(2)))
    one = collections.defaultdict(collections.Counter)
    for a, b in zip(seq, seq[1:]):
        one[a][b] += 1
    n = len(seq) - 1
    return H(collections.Counter(seq[1:])), sum(sum(c.values()) / n * H(c) for c in one.values())


def sweeps(t, v, back):
    """[(t0, t1, travelled, steps)] between turning points (coming back `back` from the extreme)"""
    out = []
    lo = hi = 0
    d = 0
    st = 0
    for i in range(1, len(v)):
        if d >= 0 and v[i] > v[hi]:
            hi = i
        if d <= 0 and v[i] < v[lo]:
            lo = i
        if d == 0:
            if v[i] - v[lo] >= back:
                d, st, hi = 1, lo, i
            elif v[hi] - v[i] >= back:
                d, st, lo = -1, hi, i
        elif d > 0 and v[hi] - v[i] >= back:
            out.append((t[st], t[hi], v[hi] - v[st], hi - st))
            d, st, lo = -1, hi, i
        elif d < 0 and v[i] - v[lo] >= back:
            out.append((t[st], t[lo], v[lo] - v[st], lo - st))
            d, st, hi = 1, lo, i
    return out


def sequence(b, kind):
    if kind == "KILL":
        ks = sorted([(b.casts[k["cast"]]["floor"], b.casts[k["cast"]]["t"]) for k in b.kills if k["cast"] is not None], key=lambda r: r[1])
        return collapse([(f, t, t) for f, t in ks if f > 0])
    return collapse([(s["node"], s["ta"], s["tb"]) for s in b.S if s["tb"] - s["ta"] >= 1.0])


def main(names):
    out = {}
    for s in names:
        b = bundle(s)
        out[s] = R = {}
        print(f"\n#### {s}")
        for kind in ("KILL", "STAND"):
            v = sequence(b, kind)
            seq = [x[0] for x in v]
            r = follow(seq)
            nul = [follow(shuffled(seq)) for _ in range(200)]
            r["chance"] = {k: float(np.mean([z[k] for z in nul])) for k in r}
            mk = [markov(seq) for _ in range(200)]
            mf = [follow(z) for z in mk]
            r["markov"] = {k: float(np.mean([z[k] for z in mf])) for k in nul[0]}
            r["bits"] = ent(seq)
            best, longest = repeats(seq)
            rs = [repeats(z)[0] for z in mk[:20]]
            ss = [repeats(shuffled(seq))[0] for _ in range(10)]
            r["repeats"] = dict(run=q(best, 1), longest=longest, markov_max=float(np.mean([z.max() for z in rs])), markov_mean=float(np.mean([z.mean() for z in rs])),
                                mean=float(best.mean()), chance_mean=float(np.mean([z.mean() for z in ss])), chance_max=float(np.mean([z.max() for z in ss])))
            last, gap, steps, perf = {}, [], [], collections.defaultdict(list)
            for i, (f, t0, t1) in enumerate(v):
                if f in last:
                    gap.append(t0 - last[f][0])
                    steps.append(i - last[f][1])
                    perf[f].append(gap[-1])
                last[f] = (t1, i)
            r["revisit"], r["revisit_steps"] = q(gap, 1), q(steps, 0)
            r["revisit_hist"] = {f"<{h}": round(float(np.mean(np.array(gap) < h)), 3) for h in (3, 7.1, 14.2, 30, 60, 120)}
            r["back_at_once"] = float(np.mean(np.array(steps) == 2)) if steps else 0
            r["back_share_of_steps"] = float(np.mean([seq[i] == seq[i - 2] for i in range(2, len(seq))]))
            top = collections.Counter(seq).most_common(8)
            r["revisit_by_floor"] = {str(f): q(perf[f], 1) for f, _ in top}
            # the commonest followers
            one = collections.defaultdict(collections.Counter)
            for x, y in zip(seq, seq[1:]):
                one[x][y] += 1
            r["followers"] = {str(f): [(int(y), n, round(n / sum(one[f].values()), 2)) for y, n in one[f].most_common(3)] for f, _ in top}
            R[kind] = r
            print(f"{kind}: {len(seq)} floors in a row, {len(set(seq))} different; {len(seq) / (b.dt[~b.rest].sum() / 60):.1f} a play minute")
            for k in ("in_sample", "held_out", "held_out_first_two", "last_two", "last_two_first_two", "pair_seen"):
                print(f"   {k:20s} {r[k]:6.1%}   chance {r['chance'][k]:6.1%}   markov {r['markov'][k]:6.1%}")
            print("   bits H(next) %.2f, H(next | current) %.2f" % r["bits"])
            print(f"   repeated runs: {qs(best, 1)}; mean {best.mean():.2f} (markov {r['repeats']['markov_mean']:.2f}, chance {r['repeats']['chance_mean']:.2f}); "
                  f"max against markov {r['repeats']['markov_max']:.1f}, chance {r['repeats']['chance_max']:.1f}; longest {longest}")
            print(f"   back on a floor after: {qs(gap, 1)} s; steps {qs(steps, 0)}; {r['revisit_hist']}; straight back A-B-A {r['back_share_of_steps']:.1%} of steps")
            for f, _ in top:
                print(f"      floor {f}: revisit {qs(perf[f], 1)}; followers {r['followers'][str(f)]}")
        c = [x for x in b.casts if np.isfinite(b.x[x["i"]]) and np.isfinite(b.y[x["i"]])]
        t = np.array([x["t"] for x in c])
        for nm, arr, back in (("x", b.x, 400), ("y", b.y, 200)):
            v = np.array([arr[x["i"]] for x in c])
            w = sweeps(t, v, back)
            nul = []
            for _ in range(50):
                d = RNG.permutation(np.diff(v))
                u = [v[0]]
                for z in d:                                    # a random order of the same steps, kept inside the map
                    p = u[-1] + z
                    u.append(p if v.min() <= p <= v.max() else u[-1] - z if v.min() <= u[-1] - z <= v.max() else u[-1])
                nul += [abs(z[2]) for z in sweeps(t, np.array(u), back)]
            sg = np.sign(np.diff(v)[np.abs(np.diff(v)) > 60])
            R["sweep_" + nm] = dict(seconds=q([z[1] - z[0] for z in w], 1), px=q([abs(z[2]) for z in w], 0), casts=q([z[3] for z in w], 0),
                                    null_px=q(nul, 0), same_sign=float(np.mean(sg[1:] == sg[:-1])), map_span=float(np.ptp(v)))
            print(f"sweeps in {nm} (turn = {back} px back): {len(w)}; seconds {qs([z[1] - z[0] for z in w], 1)}; px {qs([abs(z[2]) for z in w], 0)} of {np.ptp(v):.0f}; "
                  f"casts {qs([z[3] for z in w], 0)}; random order px {qs(nul, 0)}; next step (> 60 px) the same way {R['sweep_' + nm]['same_sign']:.1%}")
            if nm == "x":
                up = [z for z in w if z[2] > 0]
                f = lambda g: round(float(np.median([abs(z[2]) / max(.1, z[1] - z[0]) for z in g])), 1) if g else None  # noqa: E731
                print("   px a second to the right / left:", f(up), f([z for z in w if z[2] < 0]))
    (OUT / ("loop.json" if len(names) > 1 else f"loop_{names[0]}.json")).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["REF", "K1", "K2"])
