"""Measurement E (bot), step 3: the tables. For a group of runs (mv_ebot_lib.runs): the walk speed, every kind of link
move (n, seconds, plan, first try, the take-off and landing spread), trips against their planned route seconds, the
pause from a kill / an arrival to the first key and the first motion, stops between two moves of a trip, reversals,
hops while travelling, failures and rope misses in a row.
Run: python tools/nav/mv_ebot_moves.py L1|AT|OTHER|GOTO     -> <OUT>/moves_<group>.json (+ rows_<group>.pkl)
"""
import collections
import json
import pickle
import re
import statistics
import sys
from multiprocessing import Pool

import mv_ebot_lib as L
from mv_ebot_lib import DOWN, HOLD, HP, MODE, NEAR, NODE, SRC, ST, SWING, T, TR, UP, VX, VY, WPN, X, Y, q  # noqa: F401


def one(run):
    """Everything measured on one run, as rows."""
    R = L.load(run)
    if R["map"] is None or not R["ticks"]:
        return None
    tk = R["ticks"]
    o = {"run": run, "map": R["map"], "play": 0.0, "moves": [], "trips": [], "vx": [], "climb": [], "gap": [],
         "kill": [], "mode_s": collections.Counter(), "hops": collections.Counter(), "flips": 0, "pend": 0,
         "travel_s": 0.0, "flips_travel": 0}
    for a, b in zip(tk, tk[1:]):
        dt = b[T] - a[T]
        if 0 < dt < 0.5:
            o["play"] += dt
            o["mode_s"][a[MODE]] += dt
            o["travel_s"] += dt if a[TR] else 0.0
    # walk speed: the walk key held the same way for 0.6 s+, on the ground, the position from our tag
    run_i = 0
    for i, k in enumerate(tk):
        if i and (k[HOLD] != tk[i - 1][HOLD] or k[ST] != "g" or k[SRC] != "tag" or k[NODE] != tk[i - 1][NODE]
                  or k[T] - tk[i - 1][T] > 0.2):
            run_i = i
        if k[HOLD] and k[T] - tk[run_i][T] > 0.6:
            o["vx"].append(abs(k[VX]))
        if k[ST] == "r" and k[SRC] == "tag" and (k[UP] or k[DOWN]) and abs(k[VY]) > 40:
            o["climb"].append(abs(k[VY]))
    # reversals of the held walk key; a pendulum = 3+ in 2.5 s (HISTORY.md's own definition)
    d, ft = 0, []
    for k in tk:
        if k[HOLD] and k[HOLD] != d:
            if d:
                ft.append(k[T])
                o["flips_travel"] += bool(k[TR])
            d = k[HOLD]
    o["flips"] = len(ft)
    last = -9
    for i in range(2, len(ft)):
        if ft[i] - ft[i - 2] <= 2.5 and ft[i] - last > 2.5:
            o["pend"] += 1
            last = ft[i]
    TS = [k[T] for k in tk]
    # trips and moves
    for a, tr in enumerate(L.trips(R)):
        ms = L.moves(R, tr)
        t0, t1 = tk[tr["i0"]][T], tk[min(tr["i1"], len(tk) - 1)][T]
        dirs = [tk[i][HOLD] for i in range(tr["i0"], tr["i1"]) if tk[i][HOLD]]
        o["trips"].append({"t": t0, "secs": t1 - t0, "cost": tr["cost"], "links": tr["links"], "end": tr["end"],
                           "why": tr["why"], "n_moves": len(ms), "fails": sum(not m["ok"] and not m["cut"] for m in ms),
                           "knocks": sum(m["knock"] for m in ms), "src": tr["src"], "dst": tr["dst"],
                           "swings": sum(tk[i][SWING] for i in range(tr["i0"], tr["i1"])),
                           "flips": sum(x != y for x, y in zip(dirs, dirs[1:])),
                           "dist": abs(tr["x"] - tr["x0"])})
        for b, m in enumerate(ms):
            k = m["link"]
            row = {x: m.get(x) for x in ("kind", "t0", "t1", "src", "end_node", "ok", "cut", "knock", "plan", "dist",
                                         "matched", "x0", "t_go", "x_go", "y_go", "vx_go", "t_off", "x_off", "y_off",
                                         "t_land", "x_land", "y_land", "n_land", "min_hp_drop", "last")}
            row["i"], row["trip"], row["run"] = b, a, run
            row["n_phase_go"] = sum(p in ("air", "crouch") and (j == 0 or m["phases"][j - 1] not in ("air", "crouch"))
                                    for j, p in enumerate(m["phases"]))
            row["downs"] = sum(p == "down" and (j == 0 or m["phases"][j - 1] != "down") for j, p in enumerate(m["phases"]))
            row["runs"] = sum(p == "run" and (j == 0 or m["phases"][j - 1] != "run") for j, p in enumerate(m["phases"]))
            row["link"] = (k.kind, k.src, k.dst, round(k.lo), round(k.hi), k.dir) if k else None
            row["swings"] = sum(tk[i][SWING] for i in range(m["i0"], m["i1"]))
            if k and k.kind == "grab":
                row["rope_x"] = L.nav(R["map"], run).rope(k.dst).x
            o["moves"].append(row)
            # hops on the way: the ground left upwards while the move had not taken off
            for i in range(m["i0"] + 1, m["i1"]):
                if tk[i][ST] == "a" and tk[i - 1][ST] == "g" and tk[i][TR][2] in ("approach", "run", "recover"):
                    up = min(tk[j][Y] for j in range(i, min(i + 12, len(tk)))) < tk[i - 1][Y] - 12
                    j = min(i + 40, len(tk) - 1)
                    hurt = L._hurt(tk, max(i - 3, 0), j) > 0
                    near = min((tk[j][NEAR] for j in range(max(i - 6, 0), i + 1) if tk[j][NEAR] is not None), default=999)
                    o["hops"][("up" if up else "flat") + ("+hurt" if hurt else "+mob60" if near <= 60 else "")] += 1
            # the pause between two moves of a trip: from the landing / arrival to the first key and the first motion
            if b and m["i0"] < len(tk) - 2:
                i = m["i0"]
                p = ms[b - 1]
                if not p["ok"]:
                    kind = "after a failed " + p["kind"]
                else:
                    kind = p["kind"]
                key = next((j for j in range(i, min(i + 200, len(tk))) if tk[j][HOLD] or tk[j][UP] or tk[j][DOWN]
                            or (tk[j][TR] and tk[j][TR][2] in ("air", "crouch"))), None)
                mot = next((j for j in range(i, min(i + 200, len(tk))) if abs(tk[j][X] - tk[i][X]) > 4 or
                            abs(tk[j][Y] - tk[i][Y]) > 4), None)
                o["gap"].append({"prev": kind, "next": m["kind"], "ok": p["ok"], "key": None if key is None else TS[key] - TS[i],
                                 "move": None if mot is None else TS[mot] - TS[i]})
    # from a kill to the first walk / climb key with no press of the attack between: what comes next
    kills = [float(m[1]) for m in (re.match(r"^\s*([\d.]+)s kill #", x) for x in R["log"]) if m]
    import bisect
    for a, t in enumerate(kills):
        i = bisect.bisect_left(TS, t)
        end = kills[a + 1] if a + 1 < len(kills) else 1e12
        w = {"to": None}
        j = i
        free = None                                       # our swing over (the game takes walk keys again)
        while j < len(tk) and TS[j] < min(end, t + 12):
            if tk[j][SWING]:
                w["to"] = "swing"
                break
            if free is None and tk[j][WPN] != "swing":
                free = TS[j]
            if tk[j][HOLD] or tk[j][UP] or tk[j][DOWN] or (tk[j][TR] and tk[j][TR][2] in ("air", "crouch")):
                w["to"] = "trip" if tk[j][TR] else "walk"
                break
            j += 1
        if w["to"] is None or j >= len(tk):
            continue
        w["s"] = TS[j] - t
        w["after_swing"] = None if free is None else TS[j] - free
        w["beat"] = any(tk[x][MODE] == "BREAK" for x in range(i, j + 1))
        w["idle"] = any(tk[x][MODE] == "IDLE" for x in range(i, j + 1))
        o["kill"].append(w)
    o["mode_s"], o["hops"] = dict(o["mode_s"]), dict(o["hops"])
    o["vx"] = [q(o["vx"], 1), sum(1 for v in o["vx"] if v > 160)]
    o["climb"] = q(o["climb"], 1)
    return o


def spread(v):
    v = sorted(v)
    n = len(v)
    return {"sd": round(statistics.pstdev(v), 1), "p10_p90": round(v[int(.9 * (n - 1))] - v[int(.1 * (n - 1))], 1),
            "top4px": round(max(sum(1 for w in v if a <= w < a + 4) for a in v) / n, 2)}


def main():
    grp = sys.argv[1]
    names = L.runs(grp)
    with Pool(8) as p:
        rs = [r for r in p.imap_unordered(one, names) if r]
    rs.sort(key=lambda r: r["run"])
    (L.OUT / f"rows_{grp}.pkl").write_bytes(pickle.dumps(rs))
    out = {"group": grp, "runs": [r["run"] for r in rs], "minutes": round(sum(r["play"] for r in rs) / 60, 1)}
    ms = [m for r in rs for m in r["moves"]]
    trs = [t for r in rs for t in r["trips"]]
    tab = {}
    for kind in ("walk_to", "walk", "jump", "jump0", "drop", "fall", "grab", "grab0", "descend", "exit", "let_go", "leap"):
        base = kind.rstrip("0")
        v = [m for m in ms if m["kind"] == base]
        if kind in ("jump", "grab"):
            v = [m for m in v if m["link"] and m["link"][5]]
        if kind in ("jump0", "grab0"):
            v = [m for m in v if m["link"] and not m["link"][5]]
        full = [m for m in v if not m["cut"]]
        ok = [m for m in full if m["ok"]]
        clean = [m for m in ok if not m["knock"] and not m["swings"]]
        bad = [m for m in full if not m["ok"]]
        t = {"n": len(v), "cut_by_a_new_trip_or_fight": len(v) - len(full), "ok": len(ok), "failed": len(bad),
             "ok_share": round(len(ok) / max(len(full), 1), 3),
             "knocked_share": round(sum(m["knock"] for m in full) / max(len(full), 1), 3),
             "ok_share_not_knocked_not_hurt": None, "secs_ok": q([m["t1"] - m["t0"] for m in ok]),
             "secs_clean_minus_plan": q([m["t1"] - m["t0"] - m["plan"] for m in clean if m.get("plan") is not None]),
             "plan": q([m["plan"] for m in clean if m.get("plan") is not None]),
             "secs_failed": q([m["t1"] - m["t0"] for m in bad])}
        c = [m for m in full if not m["knock"] and not m["min_hp_drop"]]
        t["ok_share_not_knocked_not_hurt"] = [round(sum(m["ok"] for m in c) / max(len(c), 1), 3), len(c)]
        air = [m["t_land"] - m["t_off"] for m in ok if m.get("t_land") and m.get("t_off")]
        t["air_s"] = q(air)
        t["land_dx"] = q([abs(m["x_land"] - m["x_off"]) for m in ok if m.get("t_land") and m.get("t_off")], 0)
        t["go_to_ground_left_s"] = q([m["t_off"] - m["t_go"] for m in ok if m.get("t_off") and m.get("t_go")])
        t["takeoffs_in_a_move"] = dict(collections.Counter(m["n_phase_go"] for m in full))
        t["runs_in_a_move"] = dict(collections.Counter(m["runs"] for m in full))
        if base == "descend":
            t["downs"] = dict(collections.Counter(m["downs"] for m in ok))
        t["fail_where"] = dict(collections.Counter(
            "back on the source" if m["end_node"] == m["src"] else ("in the air" if m["end_node"] is None else
                                                                   "another rope" if m["end_node"] < 0 else "another floor")
            for m in bad))
        tab[kind] = t
    out["moves"] = tab
    # the same link again and again: the spread of the take-off and landing x
    by = collections.defaultdict(list)
    for r in rs:
        for m in r["moves"]:
            if m["link"] and m["ok"] and m.get("x_off") is not None and m.get("x_land") is not None:
                by[(r["map"], m["link"])].append(m)
    lk = []
    for (mp, k), v in by.items():
        if len(v) >= 25:
            lk.append({"map": mp, "link": k, "n": len(v), "window": k[4] - k[3], "off": spread([m["x_off"] for m in v]),
                       "land": spread([m["x_land"] for m in v])})
    lk.sort(key=lambda r: -r["n"])
    out["links"] = lk[:60]
    out["links_all"] = len(lk)
    out["links_summary"] = {
        kind: {"links": sum(1 for r in lk if r["link"][0] == kind),
               "off_sd": q([r["off"]["sd"] for r in lk if r["link"][0] == kind], 1),
               "off_top4px": q([r["off"]["top4px"] for r in lk if r["link"][0] == kind]),
               "land_sd": q([r["land"]["sd"] for r in lk if r["link"][0] == kind], 1),
               "window": q([r["window"] for r in lk if r["link"][0] == kind], 0)}
        for kind in ("jump", "drop", "fall", "grab", "leap", "let_go")}
    # trips
    T_ = {"n": len(trs), "why": dict(collections.Counter(t["why"] for t in trs)),
          "end": dict(collections.Counter(t["end"] for t in trs))}
    done = [t for t in trs if t["end"] in ("done", "on the floor")]
    T_["done_secs"] = q([t["secs"] for t in done])
    T_["done_cost"] = q([t["cost"] for t in done])
    T_["done_links"] = q([t["links"] for t in done], 0)
    T_["done_ratio"] = q([t["secs"] / t["cost"] for t in done if t["cost"] and t["cost"] > 1])
    T_["done_ratio_by_what"] = {
        n: q([t["secs"] / t["cost"] for t in done if t["cost"] and t["cost"] > 1 and f(t)]) for n, f in
        (("clean", lambda t: not t["fails"] and not t["knocks"] and not t["swings"]),
         ("a failed move", lambda t: t["fails"]), ("knocked", lambda t: t["knocks"]), ("swings on the way", lambda t: t["swings"]))}
    T_["cut_secs"] = q([t["secs"] for t in trs if t["end"] == "cut"])
    T_["swings_on_the_way_share"] = round(sum(t["swings"] > 0 for t in trs) / max(len(trs), 1), 3)
    T_["flips"] = dict(collections.Counter(min(t["flips"], 5) for t in done))
    out["trips"] = T_
    out["gaps"] = {k: {"key": q([g["key"] for g in v]), "motion": q([g["move"] for g in v])} for k, v in
                   ((n, [g for r in rs for g in r["gap"] if f(g)]) for n, f in
                    [("all after a move that worked", lambda g: g["ok"]), ("after a failed move", lambda g: not g["ok"])]
                    + [(f"after {p}", (lambda p: lambda g: g["ok"] and g["prev"] == p)(p)) for p in
                       ("jump", "drop", "fall", "grab", "descend", "exit", "let_go", "leap", "walk")])}
    kl = [w for r in rs for w in r["kill"]]
    out["kill_then"] = {"n": len(kl), "to": dict(collections.Counter(w["to"] for w in kl))}
    for to in ("trip", "walk"):
        v = [w for w in kl if w["to"] == to]
        out["kill_then"][to] = {
            "secs from the kill": q([w["s"] for w in v]),
            "no beat, no idle": q([w["s"] for w in v if not w["beat"] and not w["idle"]]),
            "no beat: from the end of our swing": q([w["after_swing"] for w in v if not w["beat"] and not w["idle"]
                                                     and w["after_swing"] is not None]),
            "with a beat": q([w["s"] for w in v if w["beat"]]), "with an idle": q([w["s"] for w in v if w["idle"]]),
            "beat_share": round(sum(w["beat"] for w in v) / max(len(v), 1), 3),
            "key within 0.1 s of the swing's end": round(sum(1 for w in v if w["after_swing"] is not None and
                                                             w["after_swing"] <= 0.1) / max(len(v), 1), 3)}
    hop = collections.Counter()
    for r in rs:
        hop.update(r["hops"])
    mode = collections.Counter()
    for r in rs:
        mode.update(r["mode_s"])
    out["hops_before_the_takeoff"] = dict(hop)
    out["mode_minutes"] = {k: round(v / 60, 1) for k, v in mode.items()}
    out["travel_minutes"] = round(sum(r["travel_s"] for r in rs) / 60, 1)
    m_ = out["minutes"]
    out["flips_per_min"] = round(sum(r["flips"] for r in rs) / m_, 2)
    out["flips_per_travel_min"] = round(sum(r["flips_travel"] for r in rs) / max(out["travel_minutes"], .1), 2)
    out["pendulums_per_3min"] = round(3 * sum(r["pend"] for r in rs) / m_, 2)
    out["walk_vx_p50_per_run"] = q([r["vx"][0].get("p50") for r in rs], 1)
    out["climb_vy_p50_per_run"] = q([r["climb"].get("p50") for r in rs], 1)
    (L.OUT / f"moves_{grp}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for k, v in out.items():
        if k in ("runs", "links"):
            continue
        if isinstance(v, dict):
            print(f"## {k}")
            for a, b in v.items():
                print("  ", a, b)
        else:
            print(k, v)
    for r in lk[:14]:
        print(r)


if __name__ == "__main__":
    main()
