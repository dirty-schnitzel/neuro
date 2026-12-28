"""Simulator plan, measurement C, part 1: one line a capture and variant out of c_table.py's JSONs, and full / donor PAIRED (the same windows; 95 % by 60 s blocks) -> c/pairs.json

    python tools/sim/c_sum.py"""
import json

import numpy as np

import c_table as T

out = {}
caps = ["REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H1", "H2"]
for v in ("full", "donor", "mobs", "body", "both", "both+need"):
    d = json.loads((T.OUT / f"table_{v}.json").read_text(encoding="utf-8"))
    print("==", v)
    for c in caps:
        if c not in d:
            continue
        o = d[c]
        print(f"{c:4} n {o['windows']:3}", " ".join(f"H{h} {x['kills'][0]:.2f}[{x['kills'][1]:.2f}-{x['kills'][2]:.2f}]e{x['exp'][0]:.2f}" for h, x in o["H"].items()), "| hits15", o["H"]["15"]["hits"][:2] if "15" in o["H"] else o["H"][15]["hits"][:2],
              "| exact", " ".join(f"{x['exact']:.2f}/{x['busy_exact']:.2f}/{x['chance']:.2f}" for x in o["H"].values()))
        print("       target", {k: [z["n"], z.get("same"), z.get("another"), z.get("none"), z.get("no cast")] for k, z in o["target"].items()}, "dry a mob", [z["dry"].get("a mob") for z in o["target"].values()], "place", o["place"], "casts15", o["H"]["15"]["casts"][0])
rng = np.random.default_rng(0)
print("== full / donor, paired")
for c in caps:
    A, B = T.rows(c, "full"), T.rows(c, "donor")
    out[c] = {}
    for h in T.HS:
        f = lambda R: {(r["t0"], r["seed"]): sum(x[0] < h for x in r["sim"]) for r in R}  # noqa: E731
        a, b = f(A), f(B)
        ks = sorted(a.keys() & b.keys())
        blk = np.array([int(k[0] // 60) for k in ks])
        u, inv = np.unique(blk, return_inverse=True)
        x, y = np.bincount(inv, [a[k] for k in ks]), np.bincount(inv, [b[k] for k in ks])
        i = rng.integers(0, len(u), (2000, len(u)))
        q = np.percentile(x[i].sum(1) / np.maximum(y[i].sum(1), 1), (2.5, 97.5))
        out[c][h] = [round(float(x.sum() / y.sum()), 3), *[round(float(z), 3) for z in q]]
    print(c, out[c])
(T.OUT / "pairs.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
d = json.loads((T.OUT / "table_full.json").read_text(encoding="utf-8"))
b = json.loads((T.OUT / "table_both.json").read_text(encoding="utf-8"))
print("== mobs unhit, error px p50/75/90 of the world | standing still: 0.5, 1, 2, 3, 5 s")
for c in caps:
    print(c, d[c]["mobs"])
print("== kinds, H 3, full | both H 15")
for c in caps:
    print(c, d[c]["H"]["3"]["kinds"], "\n      both15", b[c]["H"]["15"]["kinds"])
