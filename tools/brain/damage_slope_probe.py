"""PLAN-damage, the throw on slopes: A CLOSER LOOK at the casts at a mob UP or DOWN the slope (damage_slope.py's
classes "slope up" / "slope down", user captures and bot runs; the pairs left out), one a line, with the measures the
grade's variants do not carry:

  x_us, floor_us, x_mob, floor_mob   map px (where on Perion's ground: the lips are at x -630, 630, 1530, 1800)
  pen_<from>_<to>   how deep the straight line from our <from> (feet = feet - 2; hand = feet - 28; high = feet - 60)
                    to the mob's <to> (feet - 2 / mid / top + 2) runs UNDER the ground of our floor's foothold chain,
                    px (+ = under the surface somewhere between; <= 0 = clear by that much), sampled every 2 px
  band_v_top / band_v_bot   the band's top and bottom edge at the mob's nearer edge clipped to [65, R] (px from our
                    feet, y down) - the mob's feet v and its top v + top against them
  episode           the same mob id within a run / capture: casts at one mob are not independent

    python tools/brain/damage_slope_probe.py --label NAME [--cls "slope up"]   -> OUT/NAME/probe_<cls>.txt (+ printed)
"""
import argparse
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_slope as D  # noqa: E402
import damage_slope_grade as G  # noqa: E402
import star_lib as S  # noqa: E402


chain_surface, pen = G.chain_surface, G.pen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--cls", default="slope up")
    a = ap.parse_args()
    d = D.OUT / a.label
    rows = pickle.load(open(d / "casts.pkl", "rb"))
    cs, _ = G.prep(rows)
    out = []
    W = out.append
    W(f"damage_slope_probe --label {a.label} --cls '{a.cls}' (the module's text)")
    W(f"{'cap':>18} {'t':>7} kind   place outcome  mob  ep  x_us  fl_us  x_mob fl_mob    d     v  top | band top/bot at"
      f" edge | inB tgt any | pen feet-feet hand-mid hand-top high-top | g_us g_mob")
    stats = defaultdict(list)
    eps = {}
    for c in sorted([c for c in cs if c["fam"] != "pairs" and c["cls"] == a.cls and c["tg"] is not None],
                    key=lambda c: (c["cap"], c["t"])):
        T = D.terrain(c["map"])
        g = c["tg"]
        x, y = c["us"]
        fu, _, ku = T.under(x, y)
        f = chain_surface(T, T.chain[ku])
        mx = x + g["d_c"] * c["f"]
        my = y + g["v"]
        top = g["top"]
        pp = {"feet-feet": pen(f, (x, y - 2), (mx, my - 2)), "hand-mid": pen(f, (x, y - 28), (mx, my + top / 2)),
              "hand-top": pen(f, (x, y - 28), (mx, my + top + 2)), "high-top": pen(f, (x, y - 60), (mx, my + top + 2))}
        xe = min(max(max(g["d_lo"], 65.0), 65.0), g["R"])
        h = 12.25 + 0.25 * (xe - 65)
        inB = G.inside(g, G.MEOW)
        anyB = any(G.inside(q, G.MEOW) for q in c["mobs"])
        key = (c["cap"], g["id"])
        eps.setdefault(key, len(eps))
        W(f"{c['cap'][-18:]:>18} {c['t']:7.2f} {c['kind']:6s} {c['place']:5s} {c['outcome']:7s} {g['id']:4d} {eps[key]:3d} "
          f"{x:5.0f} {fu if fu else 0:6.0f} {mx:6.0f} {g['floor_mob'] or 0:6.0f} {g['d_c']:5.0f} {g['v']:+5.0f} {top:4.0f} | "
          f"{-28 - h:+5.0f}/{-28 + h:+4.0f} at {xe:3.0f} | {'Y' if inB else 'n'} {'Y' if anyB else 'n'} | "
          + " ".join(f"{pp[k]:+6.0f}" for k in pp) + f" | {c['g_us_f'] if c['g_us_f'] is None else round(c['g_us_f'], 2)}"
          f" {None if g['g_mob'] is None else round(g['g_mob'], 2)}")
        if 100 <= g["d_c"] and inB:
            for k in pp:
                stats[(c["outcome"], k)].append(pp[k])
            stats[(c["outcome"], "ep")].append(eps[key])
    W("")
    W("casts with the target inside the band and d >= 100: the penetration's spread by outcome (min / quartiles / max, n,"
      " distinct mobs)")
    for (oc, k), v in sorted(stats.items()):
        if k == "ep":
            continue
        q = np.percentile(v, [0, 25, 50, 75, 100])
        W(f"  {oc:7s} {k:9s} n {len(v):3d} mobs {len(set(stats[(oc, 'ep')])):3d}: " + " ".join(f"{x:+6.0f}" for x in q))
    tag = a.cls.replace(" ", "_")
    p = d / f"probe_{tag}.txt"
    if p.exists():
        sys.exit(f"{p} exists: not overwritten")
    p.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
