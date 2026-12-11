"""Diagnosis (M2, the chord's two holds): the spread of r over many seeds on one stretch, with and without the
chords whose jump or attack hold is 0.5 s or more (a held shot in a chord), the gate's dithered statistic beside it;
and the style's chorded held shots by tier.

    python tools/brain/m2_chord_seeds.py [STRETCH] [--n 20]

Output: F:\\dev\\maple-corpus\\work\\motor\\m2\\chord\\seeds_<STRETCH>.json
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.append(str(HERE))
import m2_chord_stages as M  # noqa: E402


def r_of(p):
    a = np.array(p, float)
    return float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]) if len(a) > 4 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stretch", nargs="?", default="JJ2-2")
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    style = json.loads(M.R.STYLE.read_text(encoding="utf-8"))
    s = M.R.stretch(a.stretch)
    rows = []
    for seed in range(1, a.n + 1):
        run = M.R.synth(a.stretch, style, seed)
        p = M.chord_pairs(run["keys"], s["iv"], s["key_role"])
        pd = M.chord_pairs(run["keys"], s["iv"], s["key_role"], True)
        all_ = [M.lg(jb - ja, ab - aa) for ja, jb, aa, ab in p]
        longs = [[round(jb - ja, 3), round(ab - aa, 3)] for ja, jb, aa, ab in p if ab - aa >= 0.5 or jb - ja >= 0.5]
        rows.append({"seed": seed, "n": len(p), "r": r_of(all_), "r_dithered": r_of([M.lg(jb - ja, ab - aa) for ja, jb, aa, ab in pd]),
                     "r_no_long": r_of(M.short_only(p)), "spearman": M.spearman(all_), "long": longs})
    f = lambda k: [x[k] for x in rows]  # noqa: E731
    summ = {k: {"median": round(float(np.median(f(k))), 3), "min": round(min(f(k)), 3), "max": round(max(f(k)), 3)}
            for k in ("r", "r_dithered", "r_no_long", "spearman")}
    held = [i for i in style["gestures"].get("held_shot", [])]
    by = collections.Counter((round(i["sw"], 2), i.get("chord", 0)) for i in held)
    out = {"stretch": a.stretch, "summary": summ, "seeds": rows,
           "style_held_shots_by_tier_and_chord": {f"sw {k[0]} chord {k[1]}": v for k, v in sorted(by.items())},
           "style_chorded_held_shots": [{k: i.get(k) for k in ("s", "sw", "jh", "n", "ex", "after")} for i in held if i.get("chord")]}
    M.OUT.mkdir(parents=True, exist_ok=True)
    (M.OUT / f"seeds_{a.stretch}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("summary", "style_held_shots_by_tier_and_chord", "style_chorded_held_shots")}, indent=1))
    print("per seed r / r_no_long:", [(x["seed"], round(x["r"], 2), round(x["r_no_long"], 2)) for x in rows])


if __name__ == "__main__":
    main()
