"""Plans' amendment, measurement RESTS part 3: REF's statistics per 5-minute window (16) and per 10-minute window (8),
their spread and trend, and a self-check of a "band" rule (each window against the p10-p90 band of the others).
Reads amend_rests.py's ev_REF.pkl (run `amend_rests.py extract 20261210_103325_2#0` first).

    python tools/brain/amend_rests_windows.py [NAME]        # NAME = REF by default -> windows_<NAME>.json

Per window: casts, jump presses, loot presses, HP- and MP-potion presses a minute; key events (presses and releases,
auto-repeat removed) a second; EXP steps a minute and EXP an hour; goal_timeline's time shares; the shot kinds'
shares (jumpshot_kinds); the steady rhythm = the median cast -> cast gap inside BAND (chosen from the histogram printed
first); seconds in rests of 2 s or more (amend_rests' definition). Also casts a minute and EXP an hour over the
window's time outside its rests ("active").
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rests import OUT, DT  # noqa: E402

KINDS = ("ground", "advance", "turn", "stand", "tap")
BAND = None          # set from the histogram in main()


def load(name):
    with open(OUT / f"ev_{name}.pkl", "rb") as fh:
        d = pickle.load(fh)

    class E:
        pass
    e = E()
    e.__dict__.update(d)
    return e


def gaps_hist(e, lo=0.3, hi=1.6, w=0.02):
    c = np.asarray(e.casts)
    g = np.diff(c)
    h, edges = np.histogram(g, bins=np.arange(lo, hi + w / 2, w))
    return g, h, edges


def booster_up(e, t):
    bs = [b for b, k in e.buffs if k == "2" and b <= t]
    return bool(bs) and t - bs[-1] <= 100


def stats(e, t0, t1, band):
    m = (t1 - t0) / 60
    inn = lambda ts: [t for t in ts if t0 <= t < t1]  # noqa: E731
    rests = [(max(a, t0), min(b, t1)) for a, b, _ in e.rest_runs if b - a >= 2 and b > t0 and a < t1]
    rest_s = sum(b - a for a, b in rests)
    act_m = max(1e-6, (t1 - t0 - rest_s) / 60)
    casts = inn(e.casts)
    ex = [(t, s) for t, s in e.exp_steps if t0 <= t < t1]
    ev = 0
    for k, v in e.pr.items():
        for a, b in v:
            ev += (t0 <= a < t1) + (b is not None and t0 <= b < t1)
    s = {"casts_min": len(casts) / m, "jumps_min": len(inn(e.jumps)) / m, "loot_min": len(inn(e.loots)) / m,
         "hp_pot_min": len(inn(e.hp_pr)) / m, "mp_pot_min": len(inn(e.mp_pr)) / m, "key_ev_s": ev / (t1 - t0),
         "exp_steps_min": len(ex) / m, "exp_hour": sum(x for _, x in ex) / (t1 - t0) * 3600,
         "casts_min_active": len(casts) / act_m, "exp_hour_active": sum(x for _, x in ex) / (act_m * 60) * 3600}
    lab = e.labels[int(t0 / 0.05):int(t1 / 0.05)]
    for k in ("shoot", "move", "loot", "buff", "idle"):
        s[f"share_{k}"] = float(np.mean(lab == k))
    ks = [k for t, k in e.kinds if t0 <= t < t1]
    for k in KINDS:
        s[f"kind_{k}"] = ks.count(k) / max(1, len(ks))
    g = np.diff(casts)
    gb = g[(g >= band[0]) & (g <= band[1])]
    s["rhythm_med"] = float(np.median(gb)) if len(gb) else float("nan")
    s["rhythm_n"] = int(len(gb))
    s["rest_s"] = rest_s
    return s


def spearman_perm(y, n_perm=20000, seed=1):
    y = np.asarray(y, float)
    ok = ~np.isnan(y)
    y = y[ok]
    x = np.arange(len(y))
    if len(y) < 4 or np.all(y == y[0]):
        return float("nan"), float("nan")
    ry = np.argsort(np.argsort(y, kind="stable"), kind="stable").astype(float)
    # average ranks for ties
    for v in np.unique(y):
        idx = y == v
        ry[idx] = ry[idx].mean()
    rx = x.astype(float)
    rho = np.corrcoef(rx, ry)[0, 1]
    rng = np.random.default_rng(seed)
    cnt = 0
    for _ in range(n_perm):
        cnt += abs(np.corrcoef(rx, rng.permutation(ry))[0, 1]) >= abs(rho) - 1e-12
    return float(rho), (cnt + 1) / (n_perm + 1)


def analyse(e, W, band, tag):
    n = int(e.dur // W)
    wins = [(i * W, (i + 1) * W) for i in range(n)]
    rows = [stats(e, a, b, band) for a, b in wins]
    keys = [k for k in rows[0] if k != "rhythm_n"]
    out = {"windows": [list(w) for w in wins], "values": {k: [round(r[k], 4) for r in rows] for k in rows[0]}}
    summ, inside = {}, {}
    hrs = np.array([(a + b) / 2 / 3600 for a, b in wins])
    for k in keys:
        v = np.array([r[k] for r in rows], float)
        ok = ~np.isnan(v)
        med = float(np.median(v[ok]))
        slope = float(np.polyfit(hrs[ok], v[ok], 1)[0]) if ok.sum() > 2 else float("nan")
        rho, p = spearman_perm(v)
        summ[k] = {"p10": float(np.percentile(v[ok], 10)), "p50": med, "p90": float(np.percentile(v[ok], 90)),
                   "min": float(v[ok].min()), "max": float(v[ok].max()),
                   "slope_per_hour_of_median": slope / med if med else float("nan"), "rho": rho, "p": p}
        ins = []
        for i in range(len(v)):
            o = np.delete(v, i)
            o = o[~np.isnan(o)]
            lo, hi = np.percentile(o, 10), np.percentile(o, 90)
            ins.append(bool(lo <= v[i] <= hi) if not np.isnan(v[i]) else None)
        inside[k] = ins
    out["summary"] = summ
    out["inside"] = inside
    per_win = []
    for i in range(len(wins)):
        flags = [inside[k][i] for k in keys if inside[k][i] is not None]
        per_win.append(sum(flags) / len(flags))
    out["share_inside_per_stat"] = {k: sum(1 for x in inside[k] if x) / len(wins) for k in keys}
    out["windows_inside_all"] = sum(1 for x in per_win if x >= 1 - 1e-9)
    out["windows_inside_ge80"] = sum(1 for x in per_win if x >= 0.8 - 1e-9)
    out["per_window_share_inside"] = [round(x, 2) for x in per_win]
    # what each window holds
    marks = []
    for a, b in wins:
        m = []
        for r0, r1, _ in e.rest_runs:
            if r1 - r0 >= 5 and r1 > a and r0 < b:
                m.append(f"rest {r0:.0f}+{r1 - r0:.0f}s")
        if 3491 < b and 3992 > a:
            m.append("in the 501 s without buffs")
        for lu in e.levelups:
            if a <= lu < b:
                m.append(f"level-up {lu:.0f}")
        marks.append(m)
    out["marks"] = marks
    print(f"\n===== {tag}: {len(wins)} windows of {W:.0f} s")
    print(f"{'stat':20s} " + " ".join(f"{i:>6d}" for i in range(len(wins))) +
          "  |   p10    p50    p90    min    max  slope/h  rho     p   inside")
    for k in keys:
        v = out["values"][k]
        s = summ[k]
        print(f"{k:20s} " + " ".join(f"{x:6.3g}" for x in v) +
              f"  | {s['p10']:6.3g} {s['p50']:6.3g} {s['p90']:6.3g} {s['min']:6.3g} {s['max']:6.3g} "
              f"{s['slope_per_hour_of_median']:+7.2f} {s['rho']:+5.2f} {s['p']:6.3f}  {out['share_inside_per_stat'][k]:.2f}")
    print(f"inside on all {len(keys)} stats: {out['windows_inside_all']} of {len(wins)}; on >= 80 %: "
          f"{out['windows_inside_ge80']}; per window: {out['per_window_share_inside']}")
    for i, m in enumerate(marks):
        if m:
            print(f"  window {i}: {m}")
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "REF"
    e = load(name)
    g, h, edges = gaps_hist(e)
    print(f"cast -> cast gaps: n {len(g)}; 0.3-1.6 s histogram (20 ms bins, count): ")
    print("  " + " ".join(f"{edges[i]:.2f}:{h[i]}" for i in range(len(h)) if h[i]))
    up = np.array([booster_up(e, t) for t in e.casts[1:]])
    for lab, sel in (("Booster up", up), ("Booster down", ~up)):
        gg = g[sel]
        gg = gg[(gg > 0.3) & (gg < 1.2)]
        print(f"  {lab}: n {len(gg)} (0.3-1.2 s), p10 {np.percentile(gg, 10):.3f} p25 {np.percentile(gg, 25):.3f} "
              f"p50 {np.median(gg):.3f} p75 {np.percentile(gg, 75):.3f} p90 {np.percentile(gg, 90):.3f}")
    # the main peak: the 20 ms bin with the most gaps, then out to where the count falls under a quarter of it
    pk = int(np.argmax(h))
    lo = pk
    while lo > 0 and h[lo - 1] >= h[pk] / 4:
        lo -= 1
    hi = pk
    while hi + 1 < len(h) and h[hi + 1] >= h[pk] / 4:
        hi += 1
    band = (float(edges[lo]), float(edges[hi + 1]))
    print(f"  the main peak: {edges[pk]:.2f}-{edges[pk + 1]:.2f} s ({h[pk]}); band (bins >= 1/4 of the peak): "
          f"{band[0]:.2f}-{band[1]:.2f} s holding {int(h[lo:hi + 1].sum())} of {len(g)} gaps; the plans' 0.55-0.80 s "
          f"band holds {int(np.sum((g >= 0.55) & (g <= 0.80)))}")
    res = {"band": band, "hist": {"edges": [round(x, 2) for x in edges.tolist()], "count": h.tolist()},
           "band_old_0.55_0.80_n": int(np.sum((g >= 0.55) & (g <= 0.80))), "n_gaps": int(len(g))}
    res["w5"] = analyse(e, 300.0, band, "5-minute")
    res["w10"] = analyse(e, 600.0, band, "10-minute")
    # the same rhythm with the plans' band, for comparison
    res["rhythm_old_band_w5"] = [round(stats(e, a, b, (0.55, 0.80))["rhythm_med"], 3)
                                 for a, b in res["w5"]["windows"]]
    print("rhythm with the old 0.55-0.80 band, 5-min windows:", res["rhythm_old_band_w5"])
    (OUT / f"windows_{name}.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
