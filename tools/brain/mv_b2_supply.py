"""Movement plan, B2, questions 2 and 6: births seen a round against the kills since the round before (rounds of
mv_b2_clock), and the supply. F = the map's free points at a round, from mv_b2_belief.py (run it first).

    python tools/brain/mv_b2_supply.py K1 K2 REF       -> B2/supply.json
  expected   the sum over rounds of deaths since the last round x (free points in view) / F
  max        capacity x 3600 / 7.083 kills an hour (every mob killed every round); the user's kills an hour, overall and in play
             (outside mv_a2_lib's rests)
"""
import json

import numpy as np

import mv_b2_lib as L

NAMES = L.args()
from mv_b2_clock import deaths, use  # noqa: E402

use()
from mv_b_capacity import A, forms  # noqa: E402


def play_minutes(n, d):
    from mv_a2_lib import load
    a = load(n)
    return (d["T"][-1] - d["T"][0] - sum(z[1] - z[0] for z in a.rests)) / 60


for n in NAMES:
    d, R, view, rows = L.tab(n)
    m = json.loads((A / str(d["map"]) / "map.json").read_text(encoding="utf-8"))
    C = forms(m)["footholds, no walls"][0]
    F = float(json.loads((L.OUT2 / "belief.json").read_text(encoding="utf-8"))[n]["free points on the map at a round (belief)"][2])
    D = deaths(d)
    te = np.repeat([k[0] for k in d["kills"]], [k[1] for k in d["kills"]])
    k_all, k_us = (np.histogram(z, np.r_[-1, R])[0] for z in (D, te))
    fr, sp = np.zeros(len(R)), np.zeros(len(R))
    for x in rows:
        fr[x["r"]] += x["near"] >= 100
        sp[x["r"]] += x["spawn"]
    e = np.minimum(k_all, C) * fr / F
    r = dict(capacity=C, F=F, rounds=len(R), deaths_a_round=L.pc(k_all), deaths_over_C=int((k_all > C).sum()),
             births_seen=int(sp.sum()), births_se=round(float(np.sqrt(sp.sum())), 1), expected=round(float(e.sum()), 1),
             expected_our_kills_only=round(float((k_us * fr / F).sum()), 1), deaths_known=len(D),
             births_seen_blown_up_to_the_map=round(float(sp.sum() / (e.sum() / k_all.sum()))),
             points_in_view_share=round(float(view.mean()), 3), free_share_in_view=round(float(fr.mean() / F), 3))
    o = np.argsort(e, kind="stable")
    r["by the expected number (rounds, expected, seen, se)"] = [(len(g), round(float(e[g].mean()), 2), round(float(sp[g].mean()), 2), round(float(sp[g].std() / np.sqrt(len(g))), 2)) for g in np.array_split(o, 6)]
    r["corr"] = round(float(np.corrcoef(e, sp)[0, 1]), 3)
    r["by deaths since the last round (rounds, births seen, expected)"] = {
        f"{a}-{b - 1}": (int(q.sum()), int(sp[q].sum()), round(float(e[q].sum()), 1)) for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 30)) for q in [(k_all >= a) & (k_all < b)]}
    r["by 5 minutes (births seen, expected)"] = [(int(sp[q].sum()), round(float(e[q].sum()), 1)) for a in np.arange(0, d["T"][-1], 300) for q in [(R >= a) & (R < a + 300)]]
    f = fr / F
    X = np.c_[k_all * f, np.r_[0, k_all[:-1]] * f, np.r_[0, 0, k_all[:-2]] * f]
    r["least squares: births = a, b, c x the deaths of the last round's 7 s, the one before, the one before that (x the share in view)"] = np.linalg.lstsq(X, sp, rcond=None)[0].round(3).tolist()
    h = (d["T"][-1] - d["T"][0]) / 3600
    pm = play_minutes(n, d)
    top = C * 3600 / 7.083
    r["supply"] = dict(max_kills_h=round(top), our_kills=len(te), our_kills_h=round(len(te) / h), share=round(len(te) / h / top, 3), play_minutes=round(pm, 1),
                       in_play_h=round(len(te) / pm * 60), in_play_share=round(len(te) / pm * 60 / top, 3), others_deaths_seen=len(d["other"]))
    print("==", n)
    for k, v in r.items():
        print("  ", k, v)
    L.save("supply", n, r)
