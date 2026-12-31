"""Diagnosis (M2 gate, JJ2-2's loot / buff rows): what the library's choice of SOURCE BURST by length does, and the
holds on the gate's 30 ms lattice. Reads only.

    python tools/brain/m2_loot_mix.py

1. For each of the user's JJ2-2 loot bursts (n presses), the set Library._burst picks its source from (bursts of the
   pool with >= n presses, of the three nearest lengths above) - with the pool as it is and with JJ2's bursts only;
   the expected hold mix of the bot (each source equally likely, each run of n inside it equally likely) and its KS
   to JJ2-2's holds; the same for the gaps.
2. Holds per lattice bin (amend_hands.lattice: 30 ms bins) per stretch: JJ2-1, JJ2-2, JJ2-3, REF, M, the pool.
3. hold.buff: JJ2-2's buff holds against the pool's range and JJ2's 3 fitted casts.

Output: F:\\dev\\maple-corpus\\work\\motor\\m2\\loot\\mix.json
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.append(str(HERE))
import amend_hands as AH  # noqa: E402
import resynth as R  # noqa: E402
from m2_loot_user import bursts, role_presses, q  # noqa: E402
from neuro.motor.library import Library  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\motor\m2\loot")


def weighted_ks(vals: np.ndarray, w: np.ndarray, user: list) -> float:
    """KS on the lattice between a weighted sample (the expected mix) and the user's values."""
    a = AH.lattice(vals)
    b = AH.lattice(user)
    xs = np.union1d(a, b)
    wa = np.array([w[a <= x].sum() for x in xs]) / w.sum()
    fb = np.array([(b <= x).mean() for x in xs])
    return float(np.abs(wa - fb).max())


def expected(items: list, sizes: list, field: str):
    """The bot's expected mix of `field` ("h" or "g") over the user's bursts of `sizes`: (values, weights, per burst
    the source set's lengths)."""
    vals, wts, info = [], [], []
    for n in sizes:
        fit = [i for i in items if len(i["h"]) >= n]
        if fit:
            near = sorted({len(i["h"]) for i in fit})[:3]
            fit = [i for i in fit if len(i["h"]) <= near[-1]]
        else:
            fit = [max(items, key=lambda i: len(i["h"]))]
        info.append({"n": n, "sources": len(fit), "lengths": sorted(len(i["h"]) for i in fit)})
        for i in fit:
            h, g = list(i["h"]), list(i["g"])
            while len(h) < n:
                g += [g[-1] if g else 0.17] + list(i["g"])
                h += list(i["h"])
            runs = len(h) - n + 1
            for k in range(runs):
                v = h[k:k + n] if field == "h" else g[k:k + n - 1]
                for x in v:
                    vals.append(x)
                    wts.append(1.0 / len(fit) / runs)
    return np.array(vals), np.array(wts), info


def bins(v) -> dict:
    b = collections.Counter(AH.lattice(v).astype(int).tolist())
    n = sum(b.values())
    return {f"[{0.0225 - 0.001 + 0.03 * k:.4f},{0.0225 - 0.001 + 0.03 * (k + 1):.4f})": round(c / n, 3) for k, c in sorted(b.items())}


def main():
    style = json.loads(R.STYLE.read_text(encoding="utf-8"))
    s = R.stretch("JJ2-2")
    Z = role_presses(s, "loot")
    B = bursts(Z, s["iv"])
    uh = [b - a for a, b, _ in Z]
    ug = [y[0] - x[0] for bb in B for x, y in zip(bb, bb[1:])]
    sizes = [len(b) for b in B]
    sw = s["state"].at(s["iv"][0][0] + 60)[0]
    lib = Library(style, seed=1)
    pool = lib.pool("loot", sw, {"walk": 1}).items
    jj = [i for i in pool if style["sources"][i["s"]]["character"] == "JenkinsJob2"]
    bz = [i for i in pool if style["sources"][i["s"]]["character"] != "JenkinsJob2"]
    res = {"user_sizes": sizes, "user_hold": q(uh), "user_gap": q(ug)}
    for name, items in (("pool as is (walk=1)", pool), ("JJ2 only", jj), ("Beeperz only", bz)):
        vh, wh, info = expected(items, sizes, "h")
        vg, wg, _ = expected(items, sizes, "g")
        jshare = None
        if name.startswith("pool"):
            # the expected share of the presses whose source is JJ2's
            tot = jj_w = 0.0
            for n in sizes:
                fit = [i for i in items if len(i["h"]) >= n]
                near = sorted({len(i["h"]) for i in fit})[:3]
                fit = [i for i in fit if len(i["h"]) <= near[-1]]
                tot += n
                jj_w += n * sum(1 for i in fit if style["sources"][i["s"]]["character"] == "JenkinsJob2") / len(fit)
            jshare = round(jj_w / tot, 3)
        mh = float(np.average(vh, weights=wh))
        res[name] = {"ks_hold_expected_mix": round(weighted_ks(vh, wh, uh), 4),
                     "ks_gap_expected_mix": round(weighted_ks(vg, wg, ug), 4),
                     "ks_hold_unweighted_items": round(AH.ks([h for i in items for h in i["h"]], uh)[0], 4),
                     "ks_gap_unweighted_items": round(AH.ks([g for i in items for g in i["g"]], ug)[0], 4),
                     "mix_hold_mean": round(mh, 4), "mix_gap_mean": round(float(np.average(vg, weights=wg)), 4),
                     "jj2_share_of_presses_expected": jshare, "sources_per_burst": info}
        print(name, {k: v for k, v in res[name].items() if k != "sources_per_burst"}, flush=True)
        for x in info:
            print("   n", x["n"], "->", x["sources"], "sources, lengths", x["lengths"])
    # the lattice bins
    res["bins"] = {}
    groups = {n: [b - a for a, b, _ in role_presses(R.stretch(n), "loot")] for n in ("JJ2-1", "JJ2-2", "JJ2-3")}
    groups["REF1-8"] = sum(([b - a for a, b, _ in role_presses(R.stretch(f"REF{i}"), "loot")] for i in range(1, 9)), [])
    groups["M1-3"] = sum(([b - a for a, b, _ in role_presses(R.stretch(n), "loot")] for n in ("M1", "M2", "M3")), [])
    groups["pool JJ2 items"] = [h for i in jj for h in i["h"]]
    groups["pool Beeperz items"] = [h for i in bz for h in i["h"]]
    for k, v in groups.items():
        res["bins"][k] = {"n": len(v), "bins": bins(v)}
        print("bins", k, len(v), res["bins"][k]["bins"])
    gg = {n: [y[0] - x[0] for bb in bursts(role_presses(R.stretch(n), "loot"), R.stretch(n)["iv"]) for x, y in zip(bb, bb[1:])]
          for n in ("JJ2-1", "JJ2-2", "JJ2-3")}
    gg["pool JJ2 items"] = [g for i in jj for g in i["g"]]
    gg["pool Beeperz items"] = [g for i in bz for g in i["g"]]
    res["gap_bins"] = {k: {"n": len(v), "bins": bins(v)} for k, v in gg.items()}
    for k, v in res["gap_bins"].items():
        print("gap bins", k, v)
    # hold.buff
    F = role_presses(s, "buff")
    bh = [b - a for a, b, _ in F]
    jjb = [i for i in style["gestures"]["buff"] if style["sources"][i["s"]]["character"] == "JenkinsJob2"]
    bpool = lib.pool("buff", sw, {"role": "buff:Nimble Feet"}).items
    pv = [h for i in bpool for h in i["h"]]
    res["buff"] = {"user_holds": sorted(round(x, 4) for x in bh), "user_casts": [g["n"] for g in s["res"]["gestures"] if g["kind"] == "buff"],
                   "jj2_fitted_casts": [{"role": i["role"], "h": i["h"], "src": i["s"]} for i in jjb],
                   "pool_size": len(bpool), "pool_hold": q(pv), "pool_lengths": dict(collections.Counter(len(i["h"]) for i in bpool)),
                   "user_share_above_jj2_fitted_max": round(float(np.mean(np.array(bh) > max(h for i in jjb for h in i["h"]))), 3),
                   "user_share_above_pool_p95": round(float(np.mean(np.array(bh) > np.percentile(pv, 95))), 3),
                   "ks_pool_vs_user": round(AH.ks(pv, bh)[0], 4),
                   "ks_jj2_fitted_vs_user": AH.ks([h for i in jjb for h in i["h"]] * 5, bh)[0],
                   "bins_user": bins(bh), "bins_pool": bins(pv)}
    print("buff", json.dumps(res["buff"], indent=1))
    (OUT / "mix.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
