"""Letter n: the clean stars of every capture together, from n/stars.csv (n_csv.py): the criticals, the misses, the exact deaths.
    python tools/sim/n_pool.py"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import OUT, np, json
import collections, csv
R = [r for r in csv.DictReader(open(OUT / "stars.csv", encoding="utf-8")) if r["clean"] == "1"]
G = np.random.default_rng(2)


def wil(k, n):
    p, z = k / n, 1.96; c = (p + z * z / 2 / n) / (1 + z * z / n); h = z / (1 + z * z / n) * (p * (1 - p) / n + z * z / 4 / n / n) ** .5; return f"{k}/{n} = {p:.4f} ({c - h:.4f}..{c + h:.4f})"


who = dict(REF="Beeperz", K1="Beeperz", K4="Beeperz", M1="Beeperz Meba", M2="Beeperz Meba", JJ2="JenkinsJob2", N5="Neuralz")
for key, f in (("capture", lambda r: r["capture"]), ("character", lambda r: who[r["capture"]].split()[0]), ("all", lambda r: "all")):
    by = collections.defaultdict(list)
    for r in R: by[f(r)].append(r)
    for k, v in by.items():
        n = len(v); c = sum(r["critical"] == "1" for r in v); print(f"{key} {k}: stars {n}, critical {wil(c, n)}, missed 0/{n} (under {1 - .05 ** (1 / n):.4f} at 95 %)")
# critical / normal: every critical over the mean normal of its own capture and kind
q, w = [], []; cell = collections.defaultdict(lambda: ([], []))
for r in R: cell[r["capture"], r["kind"]][int(r["critical"])].append(float(r["number"]))
for k, (a, b) in cell.items():
    if len(a) >= 30: q += [x / np.mean(a) for x in b]
q = np.array(q); print(f"critical / mean normal of its capture and kind: n {len(q)} mean {q.mean():.3f} +-{q.std(ddof=1) / len(q) ** .5:.3f} min {q.min():.3f} max {q.max():.3f}")
s = np.concatenate([np.array(a) / np.mean(a) for a, b in cell.values() if len(a) >= 30]); print(f"normal / its mean: n {len(s)} sd {s.std():.3f} min {s.min():.3f} max {s.max():.3f}; criticals' sd {q.std():.3f}, by x{q.mean():.2f} of the normals {s.std() * q.mean():.3f}")
# REF: level 33 -> 34 at 3509.9 s
for lo, hi in ((0, 3509.9), (3509.9, 9e9)):
    a = [float(r["number"]) for r in R if r["capture"] == "REF" and r["critical"] == "0" and lo <= float(r["cast_t"]) < hi]
    if a: print(f"REF normal, {lo:.0f}-{hi:.0f} s: n {len(a)} min {min(a):.0f} max {max(a):.0f} mean {np.mean(a):.2f} +-{np.std(a) / len(a) ** .5:.2f}")
for b in ("REF",):                                                     # a drift of the character inside a recording
    a = [(float(r["cast_t"]), float(r["number"])) for r in R if r["capture"] == b and r["critical"] == "0"]; e = np.linspace(0, max(x[0] for x in a) + 1, 7)
    print(b, "sixths of the recording: mean", [round(float(np.mean([v for t, v in a if e[i] <= t < e[i + 1]])), 1) for i in range(6)], "min", [int(min(v for t, v in a if e[i] <= t < e[i + 1])) for i in range(6)], "max", [int(max(v for t, v in a if e[i] <= t < e[i + 1])) for i in range(6)])
P = collections.defaultdict(dict)
for r in R: P[r["capture"], r["cast"]][r["star"]] = int(r["critical"])
P = [v for v in P.values() if len(v) == 2]; a, b = np.mean([v["1"] for v in P]), np.mean([v["2"] for v in P])
print(f"casts with both stars: {len(P)}; both critical {sum(v['1'] and v['2'] for v in P)}, expected by chance {a * b * len(P):.1f}; 1st {a:.4f} 2nd {b:.4f}")
J = json.loads((OUT / "deaths.json").read_text(encoding="utf-8")); c = collections.Counter(int(x - v["hp"]) for v in J.values() for x in v["died"]); l = [x - v["hp"] for v in J.values() for x in v["alive_after"] if x]
print("mobs that died", sum(len(v["died"]) for v in J.values()), "under maxHP", sum(x < v["hp"] for v in J.values() for x in v["died"]), "| total - maxHP from 0 up:", [c[i] for i in range(11)], "| from -1 down:", [c[-i] for i in range(1, 11)])
print("still alive after a sum", len(l), "at or over maxHP", sum(x >= 0 for x in l), "the closest under", sorted(x for x in l if x < 0)[-6:])
# two captures of one character on one kind
