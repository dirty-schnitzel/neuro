"""Movement plan, measurement A: the tables - the time budget, the EXP by class and floor, the travel per transition,
what there was to shoot, the losses ranked with their upper bounds; REF whole, its first 50 minutes, its last 30, and
M1, M2, M3. The classes and events: mv_a_lib.py's docstring. Nothing decoded.

    python tools/brain/mv_a_budget.py            # -> <work>/movement-plan/A/budget.json, transitions_<cap>.json; prints

Extra definitions
  outside rests   every rate "an hour" of a loss is over the time without class rest
  engaged         shoot + approach + wait1 (on a floor, going for or shooting a mob); engaged+ adds the trips with casts
  journey         from the end of the last act (a cast's cycle, a loot run, a buff run) on a floor to the start of the
                  next act when at least one floor change lies between: the walk to the exit, the trips, the floors
                  crossed and the walk after the arrival. Rest seconds inside are taken out; journeys with a rest are
                  counted apart.
  a kill's floor  the floor stood on last at its cast's take-off
  the bounds      EXP outside rests x (T / (T - s) - 1): the saved seconds s are spent at the capture's own average
                  rate outside rests (T = those seconds). NOT mob-limited: the map's supply is printed beside them.
"""
import bisect
import collections
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a_lib import A, CAPS, CLASSES, OUT, LIVE, q, qs  # noqa: E402

GROUPS = {"rests": ("rest",), "shooting": ("shoot",), "going for a mob on the floor": ("approach", "wait1"),
          "trip with casts": ("trip+",), "trip without casts": ("trip-",),
          "walk to the exit + floors only crossed": ("runup", "pass"), "search on the floor": ("search",),
          "waiting": ("wait0",), "looting": ("loot",), "buffing": ("buff",),
          "recovery": ("knock", "unmeant", "redo"), "place lost": ("lost",)}
PLAY = ("left", "right", "up", "down", "shift", "space", "z", "1", "2")


def inwin(t, w):
    return w[0] <= t < w[1]


def journeys(a, w):
    acts = sorted([(c["start"], c["end"], "cast") for c in a.casts] + [(x, y, "loot") for x, y, _ in a.lootruns]
                  + [(x, y, "buff") for x, y, _ in a.buffruns])
    ts = [x["t0"] for x in a.X]
    out, end = [], None
    for s0, e0, k in acts:
        if end is not None and s0 > end and inwin(end, w):
            i, j = bisect.bisect_left(ts, end - 0.3), bisect.bisect_left(ts, s0 - 0.02)
            if j > i and a.floor[a.ix(end)] != a.floor[a.ix(s0)]:
                seg = slice(a.ix(end), a.ix(s0))
                rest = float(a.dt[seg][a.cl[seg] == "rest"].sum())
                n0 = int(a.floor[a.ix(end)])
                out.append(dict(t=end, s=s0 - end - rest, rest=rest, hops=j - i, a=n0, b=int(a.floor[a.ix(s0)]),
                                to=k, tr=float(sum(x["net"] for x in a.X[i:j]))))
        end = max(end or 0, e0)
    return out


def table(a, w, name):
    T, dt = a.T, a.dt
    m = (T >= w[0]) & (T < w[1])
    R = {"window": [round(w[0], 1), round(w[1], 1)]}
    tot = float(dt[m].sum())
    rest = float(dt[m & (a.cl == "rest")].sum())
    act = tot - rest
    kills = [k for k in a.kills if inwin(k["t"], w)]
    exp = sum(k["exp"] for k in kills)
    casts = [c for c in a.casts if inwin(c["t"], w)]
    R["seconds"], R["outside_rests_s"] = round(tot, 1), round(act, 1)
    R["exp"], R["exp_steps"], R["casts"] = exp, len(kills), len(casts)
    R["exp_h"], R["exp_h_outside"] = round(exp / tot * 3600), round(exp / act * 3600)
    R["kills_min_outside"], R["casts_min_outside"] = round(len(kills) / act * 60, 2), round(len(casts) / act * 60, 2)
    R["casts_no_exp"] = sum(1 for c in casts if c["exp"] == 0)
    R["haste_up"] = round(float(np.mean([a.c.up("haste", t) for t in T[m][::30]])), 2)
    R["booster_up"] = round(float(np.mean([a.c.up("booster", t) for t in T[m][::30]])), 2)
    print(f"\n######## {name}: {tot / 60:.1f} min, {act / 60:.1f} outside rests; EXP {exp:.0f} in {len(kills)} steps = "
          f"{R['exp_h']} an hour, {R['exp_h_outside']} outside rests; casts {len(casts)}; Haste up {R['haste_up']}, "
          f"Booster {R['booster_up']}")
    # ------------------------------------------------------------ 1 the budget
    ce = collections.Counter()
    ck = collections.Counter()
    for k in kills:
        c = str(a.cl[a.casts[k["cast"]]["i"]]) if k["cast"] is not None else "no cast"
        ce[c] += k["exp"]
        ck[c] += 1
    R["budget"] = {}
    print("  1. class: seconds | % of all | % outside rests | events: n, min | p10 / p50 / p90 | max | EXP steps cast in it")
    for c in CLASSES:
        ev = [L for i, j, L in a.events(c, m)]
        s = float(dt[m & (a.cl == c)].sum())
        r = dict(s=round(s, 1), pct=round(100 * s / tot, 1), pct_outside=None if c == "rest" else round(100 * s / act, 1),
                 len=q(ev), kills=ck[c], exp=ce[c])
        R["budget"][c] = r
        print(f"   {c:9s} {s:7.1f} {r['pct']:5.1f} {r['pct_outside'] or 0:5.1f}  {qs(r['len'])}  | {ck[c]}")
    R["groups"] = {}
    for g, cs in GROUPS.items():
        s = sum(R["budget"][c]["s"] for c in cs)
        R["groups"][g] = dict(s=round(s, 1), pct=round(100 * s / tot, 1),
                              pct_outside=round(100 * s / act, 1) if g != "rests" else None,
                              kills=sum(ck[c] for c in cs))
        print(f"   = {g:40s} {s:7.1f} s  {100 * s / tot:5.1f} %  {100 * s / act if g != 'rests' else 0:5.1f} % outside "
              f"rests; kills {R['groups'][g]['kills']}")
    air = (a.pl == a.cp.AIR)
    onrope = (a.pl == a.cp.ROPE)
    nr = m & (a.cl != "rest")
    pause = np.zeros(a.n, bool)
    pl_runs = [(x, y) for x, y, _ in a.e.rest_runs if 0.3 <= y - x < 2]
    for x, y in pl_runs:
        pause[np.searchsorted(T, x):np.searchsorted(T, y)] = True
    R["overlays"] = dict(cycle_pct=round(100 * float(dt[nr & a.cyc].sum()) / act, 1),
                         air_pct=round(100 * float(dt[nr & air].sum()) / act, 1),
                         rope_pct=round(100 * float(dt[nr & onrope].sum()) / act, 1),
                         pause_03_2_s=round(float(dt[nr & pause].sum()), 1),
                         pause_n=sum(1 for x, y in pl_runs if inwin(x, w)),
                         rope_still_s=round(float(dt[nr & onrope & a.still].sum()), 1),
                         pause_by_class={c: round(float(dt[nr & pause & (a.cl == c)].sum()), 1) for c in CLASSES})
    print("   overlays (outside rests):", R["overlays"])
    R["rests"] = [dict(t=round(x, 1), s=round(y - x, 1), floor=int(a.nd[a.ix((x + y) / 2)]),
                       place=a.cp.PLACES[a.pl[a.ix((x + y) / 2)]] if a.pl[a.ix((x + y) / 2)] >= 0 else "?",
                       shootable=int(a.M["shoot"][a.ix(x)]), live=int(a.M["live"][a.ix(x)]))
                  for x, y, _ in a.rests if inwin(x, w)]
    # ------------------------------------------------------------ 2 EXP by floor
    eng = np.isin(a.cl, ("shoot", "approach", "wait1"))
    engp = eng | (a.cl == "trip+")
    s1, s2 = float(dt[m & eng].sum()), float(dt[m & engp].sum())
    e1 = sum(ce[c] for c in ("shoot", "approach", "wait1"))
    e2 = e1 + ce["trip+"]
    R["engaged"] = dict(s=round(s1, 1), exp_s=round(e1 / s1, 2), s_plus=round(s2, 1), exp_s_plus=round(e2 / s2, 2),
                        exp_s_outside=round(exp / act, 2), exp_s_all=round(exp / tot, 2),
                        kills_in_trips=ck["trip+"] + ck["trip-"], kills=len(kills))
    print("  2. engaged:", R["engaged"])
    vk = [k for k in kills if k["vic"]]
    R["victims"] = {}
    for c in ("shoot", "trip+"):
        v = [k for k in vk if a.cl[a.casts[k["cast"]]["i"]] == c]
        R["victims"][c] = dict(n=len(v), own_floor=sum(k["vic"][3] for k in v),
                               above=sum(not k["vic"][3] and k["vic"][2] < -20 for k in v),
                               level_or_below=sum(not k["vic"][3] and k["vic"][2] >= -20 for k in v),
                               dx=q([k["vic"][1] for k in v], 0), dy_feet=q([k["vic"][2] for k in v], 0))
    print("  the mobs killed, by the class of the cast (own floor / another, above our feet / level or below):",
          json.dumps(R["victims"], default=float))
    st = [s for s in a.S if inwin(s["ta"], w)]
    fk, fe = collections.Counter(), collections.Counter()
    for k in kills:
        if k["cast"] is not None:
            f = a.casts[k["cast"]]["floor"]
            fk[f] += 1
            fe[f] += k["exp"]
    kst = [a.ix(a.casts[k["cast"]]["start"]) for k in a.kills if k["cast"] is not None]
    stay_ix = [s["ia"] for s in a.S]
    kn = collections.Counter(bisect.bisect_right(stay_ix, i) - 1 for i in kst)
    R["floors"] = {}
    base = {id(s): k for k, s in enumerate(a.S)}
    fs = collections.defaultdict(list)
    for s in st:
        fs[s["node"]].append(s)
    sp = collections.Counter(a.rep.get(int(n), int(n)) for n in a.g.spawn_node)
    for f, ss in sorted(fs.items(), key=lambda r: -fe[r[0]]):
        kv = [kn[base[id(s)]] for s in ss]
        sec = float(dt[m & (a.floor == f) & (a.pl == a.cp.STAND) & (a.cl != "rest")].sum())
        fsec = float(dt[m & (a.floor == f) & (a.cl != "rest")].sum())
        R["floors"][f] = dict(visits=len(ss), stay=q([s["tb"] - s["ta"] for s in ss]), kills=fk[f], exp=fe[f],
                              share=round(fe[f] / max(1, exp), 3), kills_visit=q(kv, 1),
                              visits_no_kill=sum(1 for v in kv if v == 0), sec=round(fsec, 1),
                              exp_s=round(fe[f] / max(fsec, 1), 2), spawns=sp[f],
                              width=round(a.outl[f][1] - a.outl[f][0]))
        r = R["floors"][f]
        print(f"   floor {f:4d} w {r['width']:4d} spawns {sp[f]:2d}: visits {len(ss):3d} (no kill "
              f"{r['visits_no_kill']}), stay p50/p90 {r['stay']['p50']}/{r['stay']['p90']} s, kills {fk[f]:3d} "
              f"({100 * r['share']:.1f} % EXP), a visit {np.mean(kv):.2f} (max {max(kv)}), {fsec:.0f} s, "
              f"{r['exp_s']} EXP/s")
    allkv = [kn[base[id(s)]] for s in st]
    R["kills_a_visit"] = q(allkv)
    R["kills_a_visit_hist"] = dict(sorted(collections.Counter(min(v, 6) for v in allkv).items()))
    print("   kills a visit:", qs(R["kills_a_visit"]), R["kills_a_visit_hist"])
    # ------------------------------------------------------------ 3 travel
    X = [x for x in a.X if inwin(x["t0"], w)]
    clean = [x for x in X if x["rest"] == 0 and x["lost"] < 0.3]
    R["trips"] = {k: q([x["net"] for x in clean if x["with"] == (k == "with casts")]) for k in ("with casts", "without")}
    R["trips_total"] = len(X)
    R["kinds"] = {k: dict(n=len(v), s=q([x["net"] for x in v]), with_casts=sum(x["with"] for x in v)) for k, v in
                  ((k, [x for x in clean if x["kind"] == k]) for k in sorted({x["kind"] for x in clean}))}
    print(f"  3. transitions {len(X)} ({len(X) / act * 60:.1f} a minute outside rests); with casts "
          f"{qs(R['trips']['with casts'])}; without {qs(R['trips']['without'])}")
    for k, v in R["kinds"].items():
        print(f"     {k:10s} with casts {v['with_casts']:3d}  {qs(v['s'])}")
    tb = collections.defaultdict(list)
    for x in clean:
        tb[(x["a"], x["b"])].append(x)
    R["transitions"] = {f"{p[0]}>{p[1]}": dict(all=q([x["net"] for x in v]), without=q([x["net"] for x in v if not x["with"]]),
                                               n_with=sum(x["with"] for x in v),
                                               kinds=dict(collections.Counter(x["kind"] for x in v)))
                        for p, v in sorted(tb.items(), key=lambda r: -len(r[1]))}
    for p, v in list(R["transitions"].items())[:14]:
        print(f"     {p:9s} with casts {v['n_with']:3d}; without: {qs(v['without'])}  {v['kinds']}")
    J = journeys(a, w)
    Jc = [j for j in J if j["rest"] == 0]
    R["journeys"] = dict(n=len(J), with_rest=len(J) - len(Jc), s=q([j["s"] for j in Jc]), hops=q([j["hops"] for j in Jc]),
                         moving_between=q([j["tr"] for j in Jc]),
                         by_hops={h: q([j["s"] for j in Jc if min(j["hops"], 5) == h]) for h in range(1, 6)})
    print("     journeys (last act -> next act on another floor):", len(J), qs(R["journeys"]["s"]))
    for h, v in R["journeys"]["by_hops"].items():
        print(f"        {h}{'+' if h == 5 else ''} floor changes: {qs(v)}")
    trav = sum(R["budget"][c]["s"] for c in ("trip+", "trip-", "runup", "pass"))
    trn = sum(R["budget"][c]["s"] for c in ("trip-", "runup", "pass"))
    R["travel_s_per_kill"] = dict(broad=round(trav / max(1, len(kills)), 2), without_casts=round(trn / max(1, len(kills)), 2),
                                  trips_only=round((R["budget"]["trip+"]["s"] + R["budget"]["trip-"]["s"]) / max(1, len(kills)), 2))
    print("     travel seconds a kill:", R["travel_s_per_kill"])
    leave, leave_k, arrive, arr_sh, arr_no, shot_left = [], [], [], [], [], 0
    lastc = collections.defaultdict(lambda: None)
    firstc = {}
    for c in a.casts:
        k = bisect.bisect_right(stay_ix, a.ix(c["start"])) - 1
        if k < 0:
            continue
        if c["exp"] > 0:
            lastc[k] = c
        firstc.setdefault(k, c)
    n_leave_shootable = n_leave = 0
    for s in st:
        k = base[id(s)]
        rst = lambda t0, t1: (a.cl[a.ix(t0):a.ix(t1)] == "rest").any()  # noqa: E731
        if k + 1 < len(a.S):
            n_leave += 1
            n_leave_shootable += a.M["shoot"][s["ib"]] > 0
        if lastc[k] is not None and lastc[k]["start"] > s["tb"]:
            shot_left += 1                               # the stay's last kill was cast in the leaving jump or fall
        elif lastc[k] is not None and k + 1 < len(a.S) and not rst(lastc[k]["t"], s["tb"]):
            leave.append(s["tb"] - lastc[k]["t"])
            leave_k.append(s["tb"] - lastc[k]["kill_t"])
        if k in firstc and k > 0 and not rst(s["ta"], max(firstc[k]["start"], s["ta"] + 0.01)):
            v = max(0.0, firstc[k]["start"] - s["ta"])
            arrive.append(v)
            (arr_sh if a.M["shoot"][s["ia"]] > 0 else arr_no).append(v)
    R["last_kill_cast_to_leaving"], R["last_kill_to_leaving"] = q(leave), q(leave_k)
    R["last_kill_cast_after_leaving"] = shot_left
    print("     stays whose last kill was cast after leaving the floor (in the jump / fall):", shot_left)
    R["arrive_to_first_cast"] = q(arrive)
    R["arrive_to_first_cast_shootable"], R["arrive_to_first_cast_none"] = q(arr_sh), q(arr_no)
    R["left_with_shootable"] = [int(n_leave_shootable), n_leave]
    print("     last kill's cast -> leaving:", qs(R["last_kill_cast_to_leaving"]))
    print("     last kill's EXP step -> leaving (negative: it died after we left):", qs(R["last_kill_to_leaving"]))
    print("     arriving -> first cast's start:", qs(q(arrive)), "\n        a mob shootable at the arrival:", qs(q(arr_sh)),
          "\n        none:", qs(q(arr_no)))
    print(f"     left a floor with a mob still shootable: {n_leave_shootable} of {n_leave}")
    # ------------------------------------------------------------ 4 what there was to shoot
    M = a.M
    sh, own, seen, rem, live = (M[k] for k in ("shoot", "own", "seen_else", "rem", "live"))
    none = nr & (sh == 0)
    r4 = dict(shootable=q(sh[nr][::6]), own_live=q(M["own_live"][nr][::6]), seen_else=q(seen[nr][::6]),
              remembered=q(rem[nr][::6]), live=q(live[nr][::6]),
              nothing_shootable_pct=round(100 * float(dt[none].sum()) / act, 1),
              nothing_but_own_floor_pct=round(100 * float(dt[none & (own > 0)].sum()) / act, 1),
              nothing_but_seen_else_pct=round(100 * float(dt[none & (own == 0) & (seen > 0)].sum()) / act, 1),
              nothing_but_remembered_pct=round(100 * float(dt[none & (own == 0) & (seen == 0) & (rem > 0)].sum()) / act, 1),
              nothing_held_pct=round(100 * float(dt[none & (own == 0) & (seen == 0) & (rem == 0)].sum()) / act, 1),
              shootable_idle_pct=round(100 * float(dt[nr & (sh > 0) & ~a.cyc].sum()) / act, 1),
              shootable_idle_floor_pct=round(100 * float(dt[nr & (sh > 0) & ~a.cyc & (a.pl == a.cp.STAND)].sum()) / act, 1),
              players_in_view_pct=round(100 * float(dt[nr & (M["players"] > 0)].sum()) / act, 1))
    kt = [a.casts[k["cast"]]["i"] for k in kills if k["cast"] is not None]
    r4["by_shootable"], r4["by_live"], r4["by_players"] = {}, {}, {}
    for key, arr, cap in (("by_shootable", sh, 6), ("by_live", live, 12), ("by_players", M["players"], 3)):
        v = np.minimum(arr, cap).astype(int)
        kc = collections.Counter(int(v[i]) for i in kt)
        for b in range(cap + 1):
            s = float(dt[nr & (v == b)].sum())
            if s >= 5:
                r4[key][b] = dict(s=round(s), pct=round(100 * s / act, 1), kills_min=round(kc[b] / s * 60, 1))
    # what the time with nothing shootable is spent on
    r4["nothing_shootable_by_class"] = {c: round(float(dt[none & (a.cl == c)].sum()), 1) for c in CLASSES}
    died = sum(1 for t, _ in a.first_dying if inwin(t, w))
    r4["deaths_seen"], r4["own_steps"] = died, len(kills)
    R["available"] = r4
    print("  4.", json.dumps(r4, default=float))
    # ------------------------------------------------------------ 5 losses
    rate = exp / act
    L = {}

    def loss(k, s, why):
        L[k] = dict(s=round(s, 1), s_h=round(s / act * 3600), exp_h_engaged=round(s / act * 3600 * e2 / s2),
                    gain_pct=round(100 * (act / (act - s) - 1), 1) if s < act else None,
                    gain_exp_h=round(rate * 3600 * (act / (act - s) - 1)) if s < act else None, why=why)
    B = R["budget"]
    for c in ("trip-", "runup", "pass", "search", "loot", "buff", "wait0", "wait1"):
        loss("all of " + c, B[c]["s"], "the class's whole time gone")
    loss("all recovery", sum(B[c]["s"] for c in ("knock", "unmeant", "redo")), "knock + unmeant + redo")
    # trips at the user's own p10 of the same transition (5 or more of it), else of its kind
    s = 0.0
    n5 = 0
    kp = {k: v["s"]["p10"] for k, v in R["kinds"].items() if v["s"]["n"]}
    for p, v in tb.items():
        ls = [x["net"] for x in v]
        p10 = np.percentile(ls, 10) if len(ls) >= 5 else None
        n5 += len(ls) if p10 is not None else 0
        for x in v:
            s += max(0.0, x["net"] - (p10 if p10 is not None else kp[x["kind"]]))
    loss("every trip at its own p10", s, f"the same transition's p10 where it has 5 or more ({n5} of {len(clean)} trips),"
         " else its kind's p10; trips with casts included")
    s = sum(max(0.0, x["net"] - np.percentile([y["net"] for y in tb[(x['a'], x['b'])]], 50)) for x in clean
            if len(tb[(x["a"], x["b"])]) >= 5)
    loss("no trip slower than its own median", s, "transitions with 5 or more")
    # moving at the full walk speed on the floor
    v0, v1 = a.cp.facts(())["us.walk_speed"], a.cp.facts(("Haste",))["us.walk_speed"]
    hv = np.zeros(a.n, bool)
    for b in a.c.buff["haste"]:
        hv[np.searchsorted(T, b):np.searchsorted(T, b + 100)] = True
    vw = np.where(hv, v1, v0)
    dx = np.abs(np.append(np.diff(a.x), 0))
    dx = np.where(np.isnan(dx) | (dx > 15), 0, dx)
    fl = m & np.isin(a.cl, ("runup", "pass", "approach", "search"))
    s = float(dt[fl].sum() - (dx[fl] / vw[fl]).sum())
    R["floor_speed_share"] = {c: round(float((dx[m & (a.cl == c)] / vw[m & (a.cl == c)]).sum() / max(1e-6, B[c]["s"])), 3)
                              for c in ("runup", "pass", "approach", "search", "loot")}
    loss("walks at the full walk speed", s, "runup, pass, approach, search: their time less their path at the walk speed")
    # net displacement: turns back
    nets = 0.0
    for c in ("runup", "pass"):
        for i, j, ln in a.events(c, m):
            if j - i > 3 and not np.isnan(a.x[i]) and not np.isnan(a.x[j - 1]):
                nets += max(0.0, float((dx[i:j] / vw[i:j]).sum()) - abs(a.x[j - 1] - a.x[i]) / float(vw[i]))
    loss("no turning back on the way out", nets, "runup, pass: the path less the straight line, at the walk speed")
    # a mob shootable, on a floor, no swing running: everything over a hand's 0.15 s
    idle = nr & (sh > 0) & ~a.cyc & (a.pl == a.cp.STAND) & np.isin(a.cl, ("approach", "runup", "pass", "wait1", "search"))
    d = np.diff(np.concatenate([[0], idle.astype(int), [0]]))
    cs = np.concatenate([[0], np.cumsum(dt)])
    s = sum(max(0.0, cs[y] - cs[x] - 0.15) for x, y in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))
    loss("no delay with a mob shootable", s, "a floor, a live mob in the box either side, no swing: all but 0.15 s of each")
    # haste always up
    mv = m & np.isin(a.cl, ("trip-", "trip+", "runup", "pass", "approach", "search")) & ~hv
    s = float(dt[mv].sum()) * (1 - v0 / v1)
    loss("Haste always up", s, "the moving time without Haste shortened by the walk speeds' ratio")
    s = sum(max(0.0, x["cyc_s"] and 0) for x in X)
    # detour for loot
    det = 0.0
    lens = []
    for t0, t1, _ in a.lootruns:
        if not inwin(t0, w):
            continue
        k = bisect.bisect_left([c["t"] for c in a.casts], t0)
        if 0 < k < len(a.casts):
            c0, c1 = a.casts[k - 1], a.casts[k]
            i0, i1, i2 = a.ix(c0["end"]), a.ix(t0), a.ix(c1["start"])
            if a.floor[i0] == a.floor[i1] == a.floor[i2] and i0 < i1 < i2 and c1["start"] - c0["end"] < 10:
                e = (abs(a.x[i1] - a.x[i0]) + abs(a.x[i2] - a.x[i1]) - abs(a.x[i2] - a.x[i0])) / v1
                if np.isfinite(e):
                    det += e
                    lens.append(e)
    R["loot_detour"] = q(lens)
    loss("no loot detours on the floor", det, "cast -> loot -> cast on one floor: the path over the straight line")
    one = [j["s"] for j in Jc if j["hops"] == 1]
    s = sum(max(0.0, j["s"] - np.median(one)) for j in Jc)
    loss("every journey a median one-floor one", s, f"last act -> next act on another floor, cut to the median "
         f"({np.median(one):.2f} s) of those with one floor change: a better choice of WHERE")
    s = sum(max(0.0, j["s"] - np.percentile([y["s"] for y in Jc if min(y["hops"], 3) == min(j["hops"], 3)], 25))
            for j in Jc)
    loss("every journey at the p25 of its length", s, "the same number of floor changes (1, 2, 3+): a better HOW")
    loss("both: every journey at the p25 of one floor", sum(max(0.0, j["s"] - np.percentile(one, 25)) for j in Jc),
         "where and how together")
    R["losses"] = dict(sorted(L.items(), key=lambda r: -r[1]["s"]))
    print(f"  5. losses (rate outside rests {rate * 3600:.0f} EXP/h; engaged+ {e2 / s2 * 3600:.0f}):")
    for k, v in R["losses"].items():
        print(f"     {k:36s} {v['s']:6.1f} s = {v['s_h']:4d} s an hour; at the engaged+ rate {v['exp_h_engaged']:6d} "
              f"EXP/h; bound +{v['gain_pct']} % = +{v['gain_exp_h']}")
    R["rest_bound_pct"] = round(100 * (tot / act - 1), 1)
    print("     no rest at all:", R["rest_bound_pct"], "%")
    print("     floor speed share:", R["floor_speed_share"], "loot detours", qs(R["loot_detour"]))
    b = a.g.bounds
    W, H = b["right"] - b["left"] - 40, b["bottom"] - b["top"] + 330
    R["supply"] = dict(spawn_points=len(a.g.spawn_node), bounds=b, cap_at_mobRate_1=math.floor(max(800, W) * max(600, H - 450) / 128000))
    return R


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    res = {}
    for s in CAPS:
        a = A(s)
        w = {s: (a.t0, a.t1 + 1)}
        if s == "REF":
            w.update({"REF first 50 min": (0, 3000), "REF last 30 min": (a.t1 - 1800, a.t1 + 1)})
        for n, x in w.items():
            res[n] = table(a, x, n)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "budget.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print("\nwritten", OUT / "budget.json")


if __name__ == "__main__":
    main()
