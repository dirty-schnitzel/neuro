"""PLAN-movement MV-4, measurement C, part 5: what the design needs beside the forms' tables. No replay.
    python tools/brain/mv4_c_final.py     -> mv4/c/final.json
1 paired: the loss a cast of a form less A's on the same casts, the family left out, 90 % by 60-second blocks redrawn
2 cells: how many of the user's choices each cell of the blows table (prev | moving | first | blows, and with the band) holds, by capture
3 the form L3 fitted on ALL ten captures: tau, price, kappa, the side, its coefficients; the kinds it draws, moving and still, by blows
4 by the target's blows: the user's kinds against A's and L3's, held out
"""
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_c_fit as F  # noqa: E402
import mv4_c_tables as T  # noqa: E402

NEED = ("K1", "K2", "K3", "K4", "N5", "REF", "JJ2")


def main():
    D = {s: F.load(s) for s in F.S}
    Q = pickle.loads((F.OUT / "moments.pkl").read_bytes())
    import mv_s2_stay as ST
    out = {"paired": {}, "cells": {}, "by_blows": {}}
    LS = defaultdict(dict)
    keep = {}
    for f in sorted(set(F.FAMILY.values())):
        tr = [r for z in F.S if F.FAMILY[z] != f for r in Q[z]]
        F.STAY_B[f] = ST.fit(ST.X(tr, ("kmax",)), np.array([r["y"] for r in tr], float), np.array([1 / np.sqrt(len(Q[r["s"]])) for r in tr]))
        train = [z for z in F.S if F.FAMILY[z] != f]
        for form, stay in (("A", None), ("L-", None), ("B", None), ("B2", None), ("L3", None), ("Lk", None), ("A", "S"), ("A", "J"), ("L3", "S"), ("L3", "Sw"), ("L3", "J")):
            hab, b = F.fit(D, train, form, stay, None, f)
            k = form + ("+" + stay if stay else "")
            for s in [z for z in NEED if F.FAMILY[z] == f]:
                R = [r for r in D[s] if r["y"] is not None]
                P = [F.probs(r, hab, b, stay, f) for r in R]
                LS[s][k] = np.array([-np.log(max(p[r["y"]], 1e-9)) for p, r in zip(P, R)])
                keep[s, k] = (R, P)
    rng = np.random.default_rng(0)
    print("1. loss a cast less the reference's, held out [90 %]")
    for a, ref in (("L3", "A"), ("L3", "L-"), ("L-", "A"), ("B", "A"), ("B2", "A"), ("Lk", "L3"), ("A+S", "A"), ("A+J", "A"), ("L3+S", "L3"), ("L3+Sw", "L3"), ("L3+J", "L3")):
        row, line = {}, f"   {a:6s} - {ref:3s}"
        for s in NEED:
            z = LS[s][a] - LS[s][ref]
            blk = np.array([r["blk"] for r in keep[s, a][0]])
            u = np.unique(blk)
            S_, N_ = np.array([z[blk == x].sum() for x in u]), np.array([(blk == x).sum() for x in u])
            v = [S_[i].sum() / N_[i].sum() for i in (rng.integers(0, len(u), len(u)) for _ in range(1000))]
            row[s] = [round(float(z.mean()), 3), *(round(float(x), 3) for x in np.percentile(v, [5, 95]))]
            line += f" {s} {row[s][0]:+.3f} [{row[s][1]:+.3f},{row[s][2]:+.3f}]"
        out["paired"][f"{a} - {ref}"] = row
        print(line)
    print("2. cells (the user's choices)")
    C, by = Counter(), defaultdict(Counter)
    for s in F.S:
        for r in D[s]:
            if r["y"] is not None:
                o = r["shots"][r["y"]]
                p, m, f, b = o["c"]
                C[p, m, f, F.cls(o["b"]), b] += 1
                by[p, m, f, F.cls(o["b"])][s] += 1
    for k in sorted(by):
        n5 = [C.get((*k, b), 0) for b in range(6)]
        out["cells"]["|".join(map(str, k))] = dict(n=sum(by[k].values()), bands=n5, by=dict(by[k]))
        print("   ", "|".join(map(str, k)), sum(by[k].values()), "by band", n5, dict(by[k]))
    print("   cells with the band: ", sum(v < 8 for v in C.values()), "of", len(C), "hold under 8 choices")
    print("3. L3 on all")
    for form in ("L3", "A"):
        for name, fx in (("free", None), ("decided tau 4, price 1.2", {0: 0.25, 1: 1.2})):
            hab, b = F.fit(D, F.S, form, None, fx)
            res = dict(tau_s=round(1 / b[0], 3), price=round(b[1], 3), touch_s=round(b[1] / b[0], 2), kappa=round(b[2], 3), keep=round(hab.keep, 4))
            print("   ", form, name, res)
            out[f"all {form} {name}"] = res
            tot = {}
            for s in NEED:
                R = [r for r in D[s] if r["shots"]]
                m = T.measures(R, [F.probs(r, hab, b, None, None) for r in R], T.cal(D, 0))
                tot[s] = (m["miss4"], m["hop"])
            print("       in sample miss4, hop [on offer, taken, expected]:", tot)
        if form == "L3":
            names = ["1", "after a ground shot", "moving", "first", "moving x first", "ground x moving", *[f"band {i}" for i in range(6 - 1)], "log blows", "log blows x moving"]
            B = hab.B - hab.B[:, :1]
            out["L3 coefficients"] = {n: B[i].round(3).tolist() for i, n in enumerate(names)}
            for n, v in out["L3 coefficients"].items():
                print("       ", f"{n:22s}", dict(zip(F.KINDS, v)))
            for prev in "-g":
                for m in "ms":
                    for f in "fl":
                        for b_ in (1, 3):
                            line = f"        {prev}|{m}|{f}|band {b_}: "
                            for k in (1, 2, 3):
                                o = dict(c=(prev, m, f, b_), b=float(k), kmax=float(k))
                                e = np.array(F.lx(o, "c"), float) @ hab.B
                                e = np.exp(e - e.max())
                                line += f"{k} blows {'/'.join('%.0f' % (100 * v) for v in e / e.sum())}   "
                            print(line)
    print("4. by the target's blows, held out: user | A | L3 (own shot offered)")
    for s in NEED:
        for k in (1, 2, 3):
            line = {}
            for form in ("A", "L3"):
                R, P = keep[s, form]
                ix = [i for i, r in enumerate(R) if F.cls(r["shots"][r["y"]]["b"]) == k]
                if len(ix) < 25:
                    continue
                M = np.zeros(5)
                for i in ix:
                    for o, q in zip(R[i]["shots"], P[i]):
                        M[o["ri"]] += q
                line[form] = (100 * M / len(ix)).round(0).astype(int).tolist()
                line["user"] = [round(100 * sum(R[i]["kind"] == x for i in ix) / len(ix)) for x in F.KINDS]
                line["n"] = len(ix)
                line["loss " + form] = round(float(np.mean([LS[s][form][i] for i in ix])), 3)
            if line:
                out["by_blows"][f"{s} {k}"] = line
                print("   ", s, k, line)
    (F.OUT / "final.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
