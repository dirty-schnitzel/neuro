"""Movement plan, G2 question 4: the false flags - a flag in normal play (V.normal: 1.0 s after and 0.1 s before a throw by a mob left
out) - how many a minute, when, and beside what.

    python tools/nav/mv_g2_false.py [REF K1 K2 ...] [--sheet N] [--rshift]     -> G2/false.json; the sheet of N drawn: G2/sheet_false_<s>.png

Each flag gets the FIRST tag that fits, in this order:
  rope top     the model climbed out at a rope's top and walks, the tracker stands on that floor too, the gap sideways: the
               game lets us stand there ~0.1 s first (mv_g2_top.py)
  chain        within 1.2 s after another flag (false or not): the body was taken from the picture again and had not settled
  hidden       our position missing >= 3 frames (50 ms) in the 0.35 s before
  hit          an HP fall shown from 0.2 s before to 1.2 s after the flag that `normal` did not leave out
  cast without MP  a swing the model believes started / ended within 0.35 s before, whose MP fall is missing (no fall in key .. +0.6 s)
  swing        a swing's start or end (by the model) in the 0.35 s before, its MP fall seen
  rope         the model or the tracker on a rope at the flag or within 0.2 s before
  edge         the model or the tracker within 12 px of its floor's end
  landing      the model or the tracker landed in the 0.25 s before
  other
--rshift: mv_g2_lib.track (-> G2/false_rshift.json)
"""
import sys
from collections import Counter

import numpy as np

from mv_g2_lib import A, NAMES, R, S, V, args, save, track

STEP = {"K2": 1545.62, "K4": 1347.07}
ORDER = ("rope top", "chain", "hidden", "hit", "cast without MP", "swing", "rope", "edge", "landing", "other")


def tagged(tr, e, r):
    """-> rows of the false flags"""
    c, T, pl = tr.c, tr.T, tr.place
    ok = V.normal(tr, e, r["t"])
    F = np.flatnonzero(r["flag"])
    mpt = np.array([w for _, w, d, _ in c.mpch if d < 0])
    hpt = np.array([w for _, w, d, _ in c.hpch if d < 0 and abs(d + 30) > 3])
    out = []
    for q, f in enumerate(F):
        if not ok[f]:
            continue
        t, i = float(r["t"][f]), int(r["idx"][f])
        tk = t - tr.lag
        near = [p for p in tr.pins if p[0] <= tk + 0.02 and (tk - 0.35 <= p[0] or tk - 0.35 <= p[1] <= tk + 0.1)]
        w = slice(max(0, i - 21), i + 1)
        nd = tr.byid.get(int(tr.node[i]))
        x = tr.me[i, 0]
        if r["why"][f] == "grab" and r["mode"][f] == S and pl[i] == S and abs(r["gy"][f]) < 1:
            tag = "rope top"
        elif q and t - r["t"][F[q - 1]] < 1.2:
            tag = "chain"
        elif (pl[w] < 0).sum() >= 3:
            tag = "hidden"
        elif ((hpt > t - 0.2) & (hpt < t + 1.2)).any():
            tag = "hit"
        elif near and not all(((mpt > p[0] - 0.02) & (mpt < p[0] + tr.lag + 0.52)).any() for p in near):
            tag = "cast without MP"
        elif near:
            tag = "swing"
        elif r["mode"][f] == R or (pl[max(0, i - 12):i + 1] == R).any() or r["why"][f] in ("grab", "leap"):
            tag = "rope"
        elif nd is not None and pl[i] == S and min(abs(x - nd[1]), abs(x - nd[2])) < 12 or r["why"][f] == "edge":
            tag = "edge"
        elif (pl[max(0, i - 15):i + 1] == A).any() and pl[i] == S or r["why"][f] == "landed":
            tag = "landing"
        else:
            tag = "other"
        out.append(dict(t=round(t, 2), tag=tag, model=NAMES.get(int(r["mode"][f]), "?"), why=r["why"][f], seen=NAMES[int(pl[i])],
                        gx=round(float(r["gx"][f])), gy=round(float(r["gy"][f]))))
    dt = np.diff(r["t"], append=r["t"][-1])
    return out, ok, dt


def main():
    n = int(sys.argv[sys.argv.index("--sheet") + 1]) if "--sheet" in sys.argv else 0
    if n:
        del sys.argv[sys.argv.index("--sheet"):sys.argv.index("--sheet") + 2]
    for s in args():
        tr, e = track(s)
        res = {}
        for way in ("60", "30", "30late"):
            lim, runs = V.CH[way]
            r = V.look(tr, way, limit=lim, runs=runs)
            rows, ok, dt = tagged(tr, e, r)
            mins = float(dt[ok].sum()) / 60
            c = Counter(x["tag"] for x in rows)
            blocks = []
            for b in np.arange(0, tr.T[-1], 300):
                w = ok & (r["t"] >= b) & (r["t"] < b + 300)
                blocks.append(round(sum(b <= x["t"] < b + 300 for x in rows) / max(1e-6, float(dt[w].sum()) / 60), 1))
            res[way] = dict(n=len(rows), minutes=round(mins, 1), a_minute=round(len(rows) / mins, 2),
                            tags={k: [c[k], round(c[k] / mins, 2)] for k in ORDER}, blocks=blocks, rows=rows)
            print(f"== {s} {way}: {len(rows)} in {mins:.1f} min = {len(rows) / mins:.2f} a minute;", {k: f"{c[k]} ({c[k] / mins:.2f})" for k in ORDER if c[k]})
            print("   a minute by 5-minute block", blocks)
            print("  ", Counter((x["model"], x["why"], x["seen"]) for x in rows).most_common(8))
            if s in ("K2", "K4"):
                for nm, a, b in (("before the step", 0, STEP[s]), ("after it", STEP[s], 1e9)):
                    w = ok & (r["t"] >= a) & (r["t"] < b)
                    k = sum(a <= x["t"] < b for x in rows)
                    res[way][nm] = [k, round(float(dt[w].sum()) / 60, 1)]
                    print(f"   {nm}: {k} in {dt[w].sum() / 60:.1f} min = {k / dt[w].sum() * 60:.2f}")
            if n and way == "30late":
                from mv_g2_sheet import panel, sheet
                z = [rows[i] for i in sorted(np.random.default_rng(7).permutation(len(rows))[:n])]
                sheet([panel(tr, x["t"], f"{s} {x['t']} {x['tag']}: {x['model']}/{x['why']} {x['seen']} {x['gx']},{x['gy']}", 0.7, 0.5) for x in z],
                      f"sheet_false_{s}.png")
        save("false_rshift" if "--rshift" in sys.argv else "false", s, res)


if __name__ == "__main__":
    main()
