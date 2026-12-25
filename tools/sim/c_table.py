"""Simulator plan, measurement C, part 1: the tables of tools/sim/c_windows.py's rows.

    python tools/sim/c_table.py [--variant full] [--tag X] [CAPTURE ...]      -> prints, and c/table_<variant><tag>.json

ratio      sum of simulated kills / sum of real ones over the windows (the mean over the seeds); [ ] = 95 % of 2,000 bootstrap draws of whole 60 s blocks
           of the capture (the windows overlap: a new one every 5 s; a block keeps the overlap together). EXP the same with the kinds' EXP / the real EXP steps.
exact      the share of (window, seed) pairs with the same number of kills; `busy` = of those where either side has one; within 1 = differ by at most one
chance     what `exact` would be if the simulated count came from another window of the capture drawn at random
target     of the real casts whose target is known (killed or seen to react), by their age in the window: the simulated star of the same key press (within 0.12 s) took
           the same mob / another / none (no mob in the band) / no cast; dry = of the real casts with no reaction, the simulated ones that found no mob
place      our simulated body within 20 px of the tracker's and the same place (floor, air, rope), at t0 + 0, 1, 2, 3, 5, 8, 15 s"""
import argparse
import collections
import json
from pathlib import Path

import numpy as np

OUT = Path("F:/dev/maple-corpus/work/simulator-plan/c")
HS = (2, 3, 5, 8, 15)
NAMES = {3: "Blue Snail", 4: "Shroom", 5: "Red Snail", 6: "Stump", 7: "Slime", 9: "Orange M", 13: "Green M", 14: "Bubbling", 19: "Horny M", 21: "Zombie M", 2: "Snail", 11: "Dark Stump", 0: "?"}


def rows(cap, variant, tag=""):
    return [json.loads(x) for x in open(OUT / f"win_{cap}_{variant}{tag}.jsonl", encoding="utf-8")]


def boot(t0, a, b, n=2000):
    """a, b per window -> ratio, lo, hi"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if b.sum() == 0:
        return None
    blk = (np.asarray(t0) // 60).astype(int)
    u, inv = np.unique(blk, return_inverse=True)
    A, B = np.bincount(inv, a), np.bincount(inv, b)
    k = np.random.default_rng(0).integers(0, len(u), (n, len(u)))
    q = A[k].sum(1) / np.maximum(B[k].sum(1), 1e-9)
    return [round(float(a.sum() / b.sum()), 3), *[round(float(x), 3) for x in np.percentile(q, (2.5, 97.5))]]


def table(R):
    by = collections.defaultdict(list)
    for r in R:
        by[r["t0"]].append(r)
    T = sorted(by)
    out = dict(windows=len(T), seeds=len(R) / len(T), fell=sum(r["fell"] is not None for r in R), H={})
    rng = np.random.default_rng(1)
    for h in HS:
        n = lambda r, k: sum(x[0] < h for x in r[k])  # noqa: E731
        real = [n(by[t][0], "real") for t in T]
        sim = [np.mean([n(r, "sim") for r in by[t]]) for t in T]
        ex = [sum(x[3] for x in by[t][0]["real"] if x[0] < h) for t in T]
        ex2 = [np.mean([sum(x[3] for x in r["sim"] if x[0] < h) for r in by[t]]) for t in T]
        pr = np.array([(n(r, "sim"), n(r, "real")) for r in R])
        busy = pr.max(1) > 0
        hr, hs = [sum(x < h for x in by[t][0]["rhits"]) for t in T], [np.mean([sum(x < h for x in r["shits"]) for r in by[t]]) for t in T]
        rc, sc = [n(by[t][0], "rcasts") for t in T], [np.mean([n(r, "scasts") for r in by[t]]) for t in T]
        sh = rng.permutation(pr[:, 0])
        kinds = {}
        for k in sorted({x[2] for t in T for x in by[t][0]["real"]} | {x[2] for r in R for x in r["sim"]}):
            a = [np.mean([sum(x[0] < h and x[2] == k for x in r["sim"]) for r in by[t]]) for t in T]
            b = [sum(x[0] < h and x[2] == k for x in by[t][0]["real"]) for t in T]
            kinds[NAMES.get(k, k)] = [round(sum(a), 1), sum(b), boot(T, a, b)]
        out["H"][h] = dict(real=sum(real), sim=round(float(sum(sim)), 1), kills=boot(T, sim, real), exp=boot(T, ex2, ex), exact=round(float((pr[:, 0] == pr[:, 1]).mean()), 3),
                           busy_exact=round(float((pr[busy, 0] == pr[busy, 1]).mean()), 3), busy_n=int(busy.sum()), within1=round(float((abs(pr[:, 0] - pr[:, 1]) <= 1).mean()), 3),
                           chance=round(float((sh == pr[:, 1]).mean()), 3), corr=round(float(np.corrcoef(sim, real)[0, 1]), 3), casts=boot(T, sc, rc),
                           hits=[round(float(sum(hs)), 1), sum(hr), boot(T, hs, hr)], kinds=kinds)
    tg = {}
    for lo, hi in ((0, 2), (2, 5), (5, 15)):
        c, dry = collections.Counter(), collections.Counter()
        for r in R:
            st = [s[0] for s in r["scasts"]]
            for q in r["rcasts"]:
                if not lo <= q[0] < hi:
                    continue
                k = min(range(len(st)), key=lambda j: abs(st[j] - q[0]), default=None)
                s = None if k is None or abs(st[k] - q[0]) > 0.12 else r["scasts"][k]
                if q[1] is not None:
                    c["no cast" if s is None else "none" if s[1] is None else "same" if s[1] == q[1] else "another"] += 1
                else:
                    dry["no cast" if s is None else "none" if s[1] is None else "a mob"] += 1
        n, m = sum(c.values()), sum(dry.values())
        tg[f"{lo}-{hi}"] = dict(n=n, **{k: round(v / n, 3) for k, v in c.items()}, dry=dict(n=m, **{k: round(v / m, 3) for k, v in dry.items()}))
    out["target"] = tg
    W = [r["where"] for r in R]
    E = collections.defaultdict(list)
    for r in R:
        for h, v in r.get("err", {}).items():
            E[h] += v
    out["mobs"] = {h: [len(v), *[round(float(x)) for x in np.percentile(np.abs(np.array(v)[:, 0]), (50, 75, 90))], *[round(float(x)) for x in np.percentile(np.abs(np.array(v)[:, 1]), (50, 75, 90))]] for h, v in E.items()}
    out["place"] = [round(float(np.mean([abs(w[k][0]) <= 20 and abs(w[k][1]) <= 20 for w in W if len(w) > k and w[k] is not None])), 3) for k in range(7)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="*")
    ap.add_argument("--variant", default="full")
    ap.add_argument("--tag", default="")
    ap.add_argument("--brief", action="store_true")
    a = ap.parse_args()
    caps = a.caps or [c for c in ("REF", "K1", "K4", "M1", "M2", "N5", "JJ2", "H2", "H1") if (OUT / f"win_{c}_{a.variant}{a.tag}.jsonl").exists()]
    f = OUT / f"table_{a.variant}{a.tag}.json"
    res = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for c in caps:
        o = res[c] = table(rows(c, a.variant, a.tag))
        print(f"== {c} {a.variant}: {o['windows']} windows x {o['seeds']:.1f}, fell {o['fell']}, place {o['place']}")
        print("   mobs unhit, s after the start: n, |world - real| p50 p75 p90, |stood still - real| p50 p75 p90:", o["mobs"])
        for h, v in o["H"].items():
            print(f"   H {h:2}: kills {v['sim']}/{v['real']} = {v['kills']}  exp {v['exp']}  exact {v['exact']} (busy {v['busy_exact']} n {v['busy_n']}; within1 {v['within1']}; chance {v['chance']}) r {v['corr']}  casts {v['casts']}  hits {v['hits']}")
            if h in (3, 15) and not a.brief and len(v["kinds"]) > 1:
                print("        ", "  ".join(f"{k} {x[0]}/{x[1]} {x[2]}" for k, x in v["kinds"].items()))
        for k, v in o["target"].items():
            print("   target", k, v)
    f.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
