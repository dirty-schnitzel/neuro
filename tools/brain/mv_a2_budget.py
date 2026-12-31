"""Movement plan, measurement A2: the tables of the first wave's A (mv_a_budget.table, unchanged) and of mv_a_extra on any
captures, whole and by halves, side by side. Definitions: mv_a_lib, mv_a_budget, mv_a_extra; what changed: mv_a2_lib.

    python tools/brain/mv_a2_budget.py REF K1 K2       # -> A2/budget_<cap>.json, .txt (every line)
    python tools/brain/mv_a2_budget.py K4 --rest-min=10     # rests under 10 s kept in play -> budget_K4_r10.json

Beside the first wave's:
  halves        the capture cut at its middle second
  windows       the class groups' shares in 5-minute windows (60 s or more of play)
  places        what the player's place was in the rests; rests closer than 15 s are one `break`
  height        the killed mobs' height over the ground stood on (cast on a floor): the share over 60 px above and over 40 px
                below it - "another floor" without a node, so it can be compared with a flying map
  others        kills a play minute with 0 / 1 / 2+ other players in view, and with a MOVING one; inside the 5-minute blocks
                where both occur the difference is taken per block (a map's hour and its players change together)
  no_pay        mobs seen dying with no EXP step within -0.9..+0.2 s: another player's kill
"""
import bisect
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a2_lib import OUT, leaps, load, q  # noqa: E402
from mv_a_budget import GROUPS, journeys, table  # noqa: E402
from mv_a_lib import HELD, LIVE  # noqa: E402


def more(a):
    M, dt, nr, T = a.M, a.dt, a.cl != "rest", a.T
    act = float(dt[nr].sum())
    pc = lambda m: round(100 * float(dt[m].sum()) / act, 1)  # noqa: E731
    r = {}
    free = nr & ~a.cyc & (M["shoot"] == 0)
    own, seen, rem = M["own"] > 0, M["seen_else"] > 0, M["rem"] > 0
    r["no_target"] = dict(all=pc(free), mob_on_our_floor=pc(free & own), only_seen_elsewhere=pc(free & ~own & seen),
                          only_remembered=pc(free & ~own & ~seen & rem), none_held=pc(free & ~own & ~seen & ~rem),
                          target_and_no_cycle=pc(nr & ~a.cyc & (M["shoot"] > 0)), cycle=pc(nr & a.cyc))
    ki = np.array([a.casts[k["cast"]]["i"] for k in a.kills if k["cast"] is not None])
    lv, d = M["live"], {}
    for n, m in (("0-2", lv <= 2), ("3-4", (lv >= 3) & (lv <= 4)), ("5+", lv >= 5)):
        sec = float(dt[nr & m].sum())
        d[n] = dict(pct=round(100 * sec / act, 1), kills_min=round(float(m[ki].sum()) / max(sec, 1) * 60, 1))
    d["bound_pct"] = round(100 * (d["5+"]["kills_min"] / (len(ki) / act * 60) - 1), 1)
    r["density"] = d
    W = {g: [] for g in GROUPS if g != "rests"}
    W["kills a minute"], W["trips a minute"] = [], []
    for t in np.arange(a.t0, a.t1 - 200, 300):
        m = nr & (T >= t) & (T < t + 300)
        x = float(dt[m].sum())
        if x >= 60:
            for g in GROUPS:
                if g != "rests":
                    W[g].append(100 * float(dt[m & np.isin(a.cl, GROUPS[g])].sum()) / x)
            W["kills a minute"].append(sum(t <= k["t"] < t + 300 for k in a.kills) / x * 60)
            W["trips a minute"].append(sum(t <= z["t0"] < t + 300 for z in a.X) / x * 60)
    r["windows"] = {g: dict(q(v, 1), each=[round(z, 1) for z in v]) for g, v in W.items()}
    J = [j for j in journeys(a, (a.t0, a.t1 + 1)) if j["rest"] == 0]
    c = {"live": 0, "remembered": 0, "none held": 0}
    for j in J:
        st = [m[5] for m in a.cp.mobs[a.ix(j["t"])] if m[5] in HELD and a.rep.get(int(m[4] or 0)) == j["b"]]
        c["live" if any(x in LIVE for x in st) else "remembered" if st else "none held"] += 1
    r["trip_mobs"] = dict(n=len(J), **c)
    r["journey_share"] = round(100 * sum(j["s"] for j in J) / act, 1)
    r["journeys_with_shootable_end"] = sum(M["shoot"][a.ix(j["t"])] > 0 for j in J)
    on = [h for h in a.hits if h["onset"]]
    r["failures"] = dict(missed_grabs=len(a.miss), missed_then_grabbed=sum(m["regrab"] is not None for m in a.miss),
                         missed_from_a_rope=sum(m["src"] == "rope" for m in a.miss),
                         grabs=len(a.grabs), rope_trips=sum(bool(x["ropes"]) for x in a.X), jumps_short=len(a.short),
                         unmeant=len(a.unmeant), hits=len(a.hits), thrown=len(on), hits_play_min=round(len(a.hits) / act * 60, 2),
                         thrown_to_another_floor=sum(h["f0"] != h["f1"] for h in on),
                         thrown_s=q([h["back"] - h["onset"] for h in on]))
    r["stay"] = q([s["tb"] - s["ta"] - sum(max(0, min(y, s["tb"]) - max(x, s["ta"])) for x, y, _ in a.rests) for s in a.S])
    lp = leaps(a)
    r["failures"].update({f"of the missed grabs: {k}": len(v) for k, v in lp.items()})
    r["failures"]["real misses, s lost"] = round(sum(m["cost"] for m in lp["missed"]), 1)
    r["real_misses"] = [dict(t=round(m["t"], 1), rope=m["rope"], floor=m["floor"], cost=round(m["cost"], 2)) for m in lp["missed"]]
    r["merged_nodes"] = a.merged
    ap = a.events("approach")
    r["approach_runs"] = dict(s=q([e[2] for e in ap]), short_share=round(100 * sum(e[2] for e in ap if e[2] <= 0.3) / sum(e[2] for e in ap), 1))
    # rests -> breaks
    B = []

    def where(i):                                    # the place read last (place unknown for minutes: a rope, the tag hidden)
        while i > 0 and a.cp.place[i] < 0:
            i -= 1
        return a.cp.PLACES[a.cp.place[i]], int(a.cp.node[i])
    for x, y, _ in a.rests:
        i = a.ix((x + y) / 2)
        p = where(i)
        if B and x - B[-1]["end"] < 15:
            B[-1]["s"] += y - x
            B[-1]["end"] = y
        else:
            B.append(dict(t=round(float(x), 1), s=float(y - x), end=float(y), place=p[0], node=p[1]))
    r["breaks"] = dict(n=len(a.rests), s=q([y - x for x, y, _ in a.rests]),
                       on_rope=sum(where(a.ix((x + y) / 2))[0] == "rope" for x, y, _ in a.rests),
                       rope_s=round(sum(y - x for x, y, _ in a.rests if where(a.ix((x + y) / 2))[0] == "rope"), 1),
                       over_10s=sum(y - x > 10 for x, y, _ in a.rests), list=B)
    # the killed mobs' height
    gy, last = np.full(a.n, np.nan), np.nan
    for i in range(a.n):
        if a.pl[i] == a.cp.STAND and not np.isnan(a.y[i]):
            last = a.y[i]
        gy[i] = last
    hv, node = [], []
    for k in a.kills:
        if k["vic"]:
            i = a.casts[k["cast"]]["i"]
            hv.append(k["vic"][2] + a.y[i] - gy[i])
            node.append(not k["vic"][3])
    hv = np.array(hv)
    r["height"] = dict(n=len(hv), dy=q(hv, 0), above_60=round(100 * float(np.mean(hv < -60)), 1),
                       below_40=round(100 * float(np.mean(hv > 40)), 1), another_floor_by_node=round(100 * float(np.mean(node)), 1))
    # what a kill costs
    kc = [c for c in a.casts if c["exp"] > 0]
    r["cast_place"] = dict(casts=len(a.casts), kills=len(a.kills), casts_a_kill=round(len(a.casts) / len(a.kills), 3),
                           kills_cast_in_the_air=round(100 * float(np.mean([a.pl[c["i"]] == a.cp.AIR for c in kc])), 1),
                           casts_in_the_air=round(100 * float(np.mean([a.pl[c["i"]] == a.cp.AIR for c in a.casts])), 1),
                           casts_in_a_trip=round(100 * float(np.mean([a.cl[c["i"]] == "trip+" for c in a.casts])), 1))
    # other players
    P = M["players"]
    if np.isfinite(P).all():
        o, km = {}, np.zeros(a.n)
        np.add.at(km, ki, 1)
        for n, m in (("0", P == 0), ("1", P == 1), ("2+", P >= 2), ("any", P > 0), ("moving", M["moving"] > 0),
                     ("idle only", (P > 0) & (M["moving"] == 0))):
            sec = float(dt[nr & m].sum())
            o[n] = dict(s=round(sec), pct=round(100 * sec / act, 1), kills=int(km[nr & m].sum()),
                        kills_min=round(float(km[nr & m].sum()) / sec * 60, 1) if sec > 20 else None)
        blk, dif, w = (T // 300).astype(int), [], []
        for b in np.unique(blk):
            m0, m1 = nr & (blk == b) & (P == 0), nr & (blk == b) & (P > 0)
            s0, s1 = float(dt[m0].sum()), float(dt[m1].sum())
            if s0 >= 30 and s1 >= 30:
                dif.append(km[m1].sum() / s1 * 60 - km[m0].sum() / s0 * 60)
                w.append(min(s0, s1))
        o["within_blocks"] = dict(q(dif, 1), weighted=round(float(np.average(dif, weights=w)), 1) if dif else None)
        r["others"] = o
    et = [k["t"] for k in a.kills]
    dd = [t for t, _ in a.first_dying]
    np_ = sum(bisect.bisect_left(et, t - 0.9) == bisect.bisect_right(et, t + 0.2) for t in dd)
    r["no_pay"] = dict(deaths=len(dd), unpaid=np_, pct=round(100 * np_ / max(1, len(dd)), 1))
    return r


def jd(o):
    return o.item() if hasattr(o, "item") else str(o)


def main(names, rest_min=2.0):
    sys.stdout.reconfigure(encoding="utf-8")
    for s in names:
        a = load(s, rest_min=rest_min)
        s += "" if rest_min == 2 else f"_r{rest_min:.0f}"
        mid = (a.t0 + a.t1) / 2
        buf, res = io.StringIO(), {}
        with contextlib.redirect_stdout(buf):
            for n, w in ((s, (a.t0, a.t1 + 1)), (s + " 1st half", (a.t0, mid)), (s + " 2nd half", (mid, a.t1 + 1))):
                res[n] = table(a, w, n)
        res["more"] = more(a)
        (OUT / f"budget_{s}.txt").write_text(buf.getvalue(), encoding="utf-8")
        (OUT / f"budget_{s}.json").write_text(json.dumps(res, indent=1, default=jd), encoding="utf-8")
        print("done", s)


if __name__ == "__main__":
    ns = sys.argv[1:]
    main([n for n in ns if not n.startswith("--")], next((float(n.split("=")[1]) for n in ns if n.startswith("--rest-min=")), 2.0))
