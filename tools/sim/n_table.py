"""Letter n, the tables from n/stars_<S>.json (n_assign.py) -> n/table.json + text.

    python tools/sim/n_table.py REF JJ2 M1 M2 K4 N5 K1

CLEAN star = its pair is a cast's, within 0.12 s of the lag line, over that cast's own target, and the target was seen to die or
flinch by it (how kill / react), and its value lies in 0.65-1.45 x (a critical: -1.85 x) the median normal hit on that kind. The damage tables use clean stars only. SUM of a mob = every number drawn over it (ours by pair,
others' too) up to its death, for mobs whose every number stood alone (no other mob within 70 px) - see `sums`.
"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import OUT, CORPUS, np, json, pickle
import collections
G = np.random.default_rng(1)


def corr(x, y):
    """Pearson's r and its p by 4,000 shuffles"""
    r = np.corrcoef(x, y)[0, 1]; q = [np.corrcoef(x, G.permutation(y))[0, 1] for _ in range(4000)]
    return r, float(np.mean(np.abs(q) >= abs(r)))


def meandiff(x, y):
    """p of the difference of the means of the 1st and the 2nd star, by 4,000 random swaps inside the pairs"""
    e = x - y; q = [(e * G.choice((-1, 1), len(e))).mean() for _ in range(4000)]
    return float(np.mean(np.abs(q) >= abs(e.mean())))


def d(v):
    v = np.asarray(v, float)
    if not len(v): return "n 0"
    p = np.percentile(v, [5, 50, 95]); return f"n {len(v):4d}  min {v.min():.4g}  p5 {p[0]:.4g}  p50 {p[1]:.4g}  p95 {p[2]:.4g}  max {v.max():.4g}  mean {v.mean():.2f} +-{v.std(ddof=1) / len(v) ** .5 if len(v) > 1 else 0:.2f} sd {v.std():.2f}"


T = {}
for s in sys.argv[1:]:
    D = json.loads((OUT / f"stars_{s}.json").read_text(encoding="utf-8")); R, fit = D["rows"], D["fit"]
    lagline = lambda r: fit["a"] + fit["b"] * max(r["dist"], 0) + (.115 if r["star"] == 2 else 0)
    ours = [r for r in R if r["cast"] is not None]
    clean = [r for r in ours if r["how"] in ("kill", "react") and abs(r["lag"] - lagline(r)) <= .12]
    # another player's number taken for ours: far outside the character's own values on that kind (the median of the normal hits)
    med = {k: np.median([r["v"] for r in clean if r["name"] == k and not r["crit"]] or [np.nan]) for k in {r["name"] for r in clean}}
    foreign = [r for r in clean if not .65 * med[r["name"]] <= r["v"] <= (1.85 if r["crit"] else 1.45) * med[r["name"]]]
    bad = {(r["cast"], r["star"]) for r in foreign}; clean = [r for r in clean if (r["cast"], r["star"]) not in bad]
    print("\nleft out as another player's:", [(r["name"], r["v"], "critical" if r["crit"] else "normal") for r in foreign])
    print(f"\n==== {s}: casts {D['casts']}, stars given to a cast {len(ours)}, clean {len(clean)}; MISS on any mob {sum(r['miss'] for r in R)}; lag line {fit['a']:.3f} s + {1000 * fit['b']:.2f} ms/px (sd {fit['sd']:.3f})")
    by = collections.defaultdict(list)
    for r in clean: by[r["cast"]].append(r)
    two = [sorted(v, key=lambda r: r["star"]) for v in by.values() if len(v) == 2]
    print("key -> 1st", d([a["lag"] for a, b in two])); print("key -> 2nd", d([b["lag"] for a, b in two])); print("1st -> 2nd", d([b["t0"] - a["t0"] for a, b in two]))
    print("1st - 0.00129 x distance", d([a["lag"] - fit["b"] * a["dist"] for a, b in two]), "| across from the mob's middle", d([a["dx"] for a, b in two if a["dx"] is not None]))
    for u, w in ((0, 0), (0, 1), (1, 0)):
        print("2nd higher by, criticals", (u, w), d([a["y0"] - b["y0"] for a, b in two if (a["crit"], b["crit"]) == (u, w)]))
    C = pickle.loads((CORPUS / f"work/movement-plan/S2/casts_{s}.pkl").read_bytes())["casts"]
    for h in (False, True):
        for sw in sorted({round(x["sw"], 2) for x in C}):
            q = [a["lag"] - fit["b"] * a["dist"] for a, b in two if C[a["cast"]]["held"] == h and round(C[a["cast"]]["sw"], 2) == sw]
            if len(q) > 5: print(f"   1st at zero distance, {'held key' if h else 'new press'}, swing {sw}:", d(q))
    for name in sorted({r["name"] for r in clean if r["name"]}):
        q = [r for r in clean if r["name"] == name]; nn, cc = [r["v"] for r in q if not r["crit"]], [r["v"] for r in q if r["crit"]]
        k = next(v for v in D["KD"].values() if v["name"] == name)
        print(f"-- {name} (level {k['level']}, PDD {k['PDDamage']}, HP {k['maxHP']}, eva {k['eva']})\n   normal   {d(nn)}\n   critical {d(cc)}")
        if len(nn) > 1: print(f"   critical share {len(cc)}/{len(q)} = {len(cc) / len(q):.3f}   min/max normal {min(nn) / max(nn):.3f}   p1/p99 {np.percentile(nn, 1) / np.percentile(nn, 99):.3f}   crit mean / normal mean {np.mean(cc) / np.mean(nn) if cc else 0:.3f}   crit min/min {min(cc) / min(nn) if cc else 0:.3f} max/max {max(cc) / max(nn) if cc else 0:.3f}")
        T[s, name] = nn, cc, k
        print("   the 1st number's top over the mob's feet, px", d([r["above"] for r in q if r["star"] == 1 and r["above"] and abs(r["dx"]) < 20]))
        print("   values seen between min and max:", len(set(nn)), "of", max(nn) - min(nn) + 1, "| tenths of the range:", np.histogram(nn, 10)[0].tolist())
        w = [(a, b) for a, b in two if a["name"] == name]; z = [(a["v"], b["v"]) for a, b in w if not a["crit"] and not b["crit"]]
        if len(z) > 10:
            x, y = np.array(z, float).T; rr = corr(x, y); f = collections.Counter(nn); same = sum(c * c for c in f.values()) / len(nn) ** 2
            print(f"   the cast's two: {len(z)} normal pairs, r {rr[0]:+.3f} (p {rr[1]:.2f}), equal values {np.mean(x == y):.3f} (by chance {same:.3f}), 1st mean {x.mean():.2f} 2nd {y.mean():.2f} (swap p {meandiff(x, y):.2f}); criticals: both {sum(a['crit'] and b['crit'] for a, b in w)}, one {sum(a['crit'] != b['crit'] for a, b in w)}, of {len(w)}; 1st {sum(a['crit'] for a, b in w)} 2nd {sum(b['crit'] for a, b in w)}")
    # ---- the sums
    M = collections.defaultdict(list)
    for r in R:
        if r["mob"] is not None: M[r["mob"]].append(r)
    hp = {k["name"]: k["maxHP"] for k in D["KD"].values()}
    lost = {}                                                                 # casts that did something and have not two numbers
    out = collections.defaultdict(list)
    for mob, q in M.items():
        q.sort(key=lambda r: r["t0"]); nm = collections.Counter(r["name"] for r in q).most_common(1)[0][0]
        if len({r["name"] for r in q}) > 1 or nm not in hp or not all(r["alone"] for r in q) or not all(r["both"] for r in q if r["cast"] is not None): continue
        dead = q[0]["dying"]; tot = sum(r["v"] for r in q)
        if dead is not None and abs(q[-1]["t0"] - dead) < .8:
            before = sum(r["v"] for r in q if r["t0"] <= q[-1]["t0"] - (.4 if True else 0))
            out[nm].append((tot, before, len(q), mob, dead - q[-1]["t0"], [r["v"] for r in q]))
        elif dead is None: out[nm + " (not seen to die)"].append((tot, tot, len(q), mob, 0, [r["v"] for r in q]))
    for nm, v in sorted(out.items()):
        h = hp[nm.split(" (")[0]]; t = [x[0] for x in v]
        print(f"   SUM {nm}: {d(t)}  HP {h}; under HP {sum(x < h for x in t)}; the sum before the last blow >= HP {sum(x[1] >= h for x in v)}", [x for x in sorted(v) if (x[0] < h) == ("not seen" not in nm)][:4])
names = {}
for (s, nm), (nn, cc, k) in T.items(): names.setdefault(s, []).append((nm, nn, cc, k))
for s, L in names.items():
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            A, B = L[i], L[j]
            if min(len(A[1]), len(B[1])) < 8: continue
            q = np.mean(A[1]) / np.mean(B[1]); e = q * ((np.std(A[1]) / np.mean(A[1])) ** 2 / len(A[1]) + (np.std(B[1]) / np.mean(B[1])) ** 2 / len(B[1])) ** .5
            print(f"{s}: {A[0]} (lv {A[3]['level']}, PDD {A[3]['PDDamage']}) / {B[0]} (lv {B[3]['level']}, PDD {B[3]['PDDamage']}): mean {q:.3f} +-{e:.3f}   median {np.median(A[1]) / np.median(B[1]):.3f}   max {max(A[1]) / max(B[1]):.3f}   100/(100+PDD) alone would be {(100 + B[3]['PDDamage']) / (100 + A[3]['PDDamage']):.3f}")
