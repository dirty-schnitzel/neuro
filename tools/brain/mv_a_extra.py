"""Movement plan, measurement A: what budget.json leaves out. Nothing decoded.
    python tools/brain/mv_a_extra.py      # -> <work>/movement-plan/A/extra.json, prints
  no_target    the time with no cast's cycle running and nothing shootable, by what the tracker holds then
  density      kills a minute by the live mobs on the screen, and the bound "always at the rate of 5 or more"
  windows      each class group's share in 5-minute windows (outside rests; windows with 60 s or more of play)
  trip_mobs    what stood on the floor a journey led to at its start (live / remembered / none held)
  failures     rope grabs tried and missed, hits that threw us to another floor
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a_budget import GROUPS, journeys  # noqa: E402
from mv_a_lib import A, CAPS, HELD, LIVE, OUT, q  # noqa: E402

res = {}
for s in CAPS:
    a = A(s)
    M, dt, nr = a.M, a.dt, a.cl != "rest"
    act = float(dt[nr].sum())
    pc = lambda m: round(100 * float(dt[m].sum()) / act, 1)  # noqa: E731
    free = nr & ~a.cyc & (M["shoot"] == 0)
    own, seen, rem = M["own"] > 0, M["seen_else"] > 0, M["rem"] > 0
    r = {"no_target": dict(all=pc(free), mob_on_our_floor=pc(free & own), only_seen_on_other_floors=pc(free & ~own & seen),
                           only_remembered=pc(free & ~own & ~seen & rem), none_held=pc(free & ~own & ~seen & ~rem),
                           target_and_no_cycle=pc(nr & ~a.cyc & (M["shoot"] > 0)), cycle=pc(nr & a.cyc))}
    ki = np.array([a.casts[k["cast"]]["i"] for k in a.kills if k["cast"] is not None])
    lv = M["live"]
    d = {}
    for n, m in (("0-2", lv <= 2), ("3-4", (lv >= 3) & (lv <= 4)), ("5+", lv >= 5)):
        sec = float(dt[nr & m].sum())
        d[n] = dict(pct=round(100 * sec / act, 1), kills_min=round(float(m[ki].sum()) / sec * 60, 1))
    d["bound_pct"] = round(100 * (d["5+"]["kills_min"] / (len(ki) / act * 60) - 1), 1)
    r["density"] = d
    W = {g: [] for g in GROUPS if g != "rests"}
    for t in np.arange(a.t0, a.t1 - 200, 300):
        m = nr & (a.T >= t) & (a.T < t + 300)
        x = float(dt[m].sum())
        if x >= 60:
            for g in W:
                W[g].append(100 * float(dt[m & np.isin(a.cl, GROUPS[g])].sum()) / x)
    r["windows"] = {g: q(v, 1) for g, v in W.items()}
    J = [j for j in journeys(a, (a.t0, a.t1 + 1)) if j["rest"] == 0]
    c = {"live": 0, "remembered": 0, "none held": 0}
    for j in J:
        st = [m[5] for m in a.cp.mobs[a.ix(j["t"])] if m[5] in HELD and a.rep.get(int(m[4] or 0)) == j["b"]]
        c["live" if any(x in LIVE for x in st) else "remembered" if st else "none held"] += 1
    r["trip_mobs"] = dict(n=len(J), **c)
    on = [h for h in a.hits if h["onset"]]
    r["failures"] = dict(missed_grabs=len(a.miss), missed_then_grabbed=sum(m["regrab"] is not None for m in a.miss),
                         grabs=len(a.grabs), rope_trips=sum(bool(x["ropes"]) for x in a.X), jumps_short=len(a.short),
                         unmeant=len(a.unmeant), hits=len(a.hits), thrown=len(on),
                         thrown_to_another_floor=sum(h["f0"] != h["f1"] for h in on))
    res[s] = r
    print(s, json.dumps(r, indent=0, default=float).replace("\n", " "))
(OUT / "extra.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
