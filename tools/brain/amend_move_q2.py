"""Amendment, Q2: the rhythm of the user's shooting on each capture / state and what it is made of; then the
comparison across the states in seconds and divided by the swing, the air time and the jump's own cycle.
Reads data/<SHORT>.npz (amend_move_dump.py) and q1_<SHORT>.json (amend_move_q1.py: the measured air time, walk speed).
Writes move/q2.json, move/compare.json, move/gaps_hist.png and prints.

    python tools/brain/amend_move_q2.py
"""
import bisect
import collections
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_move_lib import C, OUT, q, qs  # noqa: E402

RUN_GAP = 1.0
CHORD = 0.25


def minutes_in(c, sel):
    m = np.array([sel(t) for t in c.T[::30]])        # every 30th frame: 0.5 s resolution is plenty
    return float(m.mean() * c.dur) / 60


def analyse(c, J, sel, tag):
    """sel(t) -> the state holds at t"""
    R = {"state": tag}
    mins = minutes_in(c, sel)
    R["minutes"] = round(mins, 2)
    sp = c.pr.get("space", [])
    pc_all = c.press_casts()
    real = [j for j in J if j["kind"] == "jump"]
    jt = [j["t"] for j in J]
    shift_d = [d for d, u in c.pr.get("shift", [])]

    def jump_of(t):
        k = bisect.bisect_left(shift_d, t - CHORD)
        best = None
        while k < len(shift_d) and shift_d[k] <= t + CHORD:
            if best is None or abs(shift_d[k] - t) < abs(best - t):
                best = shift_d[k]
            k += 1
        return best

    jmap = {j["t"]: j for j in J}

    def in_flight(t):
        for j in reversed(real[:bisect.bisect_right([x["t"] for x in real], t)]):
            if j["takeoff"] <= t <= j["landing"]:
                return j
            if j["landing"] < t - 3:
                break
        return None

    # ---------------- a. casts, presses without a cast and why, where, holds
    casts, why = [], collections.Counter()
    prev_cast = None
    for x in pc_all:
        d, u = x["d"], x["u"]
        i = c.at(d)
        if x["fi"] is not None:
            jd = jump_of(d)
            j = jmap.get(jd) if jd is not None else None
            where = "chord" if jd is not None else ("flight" if (c.place[i] == c.AIR or in_flight(d)) else "ground")
            rec = dict(d=d, u=u, fall=x["fall"], jd=jd, j=j, where=where, S=c.swing(d))
            if sel(d):
                casts.append(rec)
            prev_cast = rec
            continue
        if not sel(d):
            continue
        if c.place[i] == c.ROPE:
            why["on a rope"] += 1
        elif np.isfinite(c.mp[i]) and c.mp[i] < c.cost:
            why["MP below the cost"] += 1
        elif prev_cast is not None and d - prev_cast["d"] < prev_cast["S"]:
            late = any(d + 0.35 < f <= u + 0.5 for f in c.l7t[bisect.bisect_left(c.l7t, d):bisect.bisect_left(c.l7t, u + 0.6)])
            if u >= prev_cast["d"] + prev_cast["S"]:
                why["inside a swing, held past its end" + (" (a later MP fall)" if late else " (no MP fall)")] += 1
            else:
                why["inside a swing, let go before its end"] += 1
        elif c.place[i] == c.AIR:
            why["in the air, no swing by the rule (unexplained)"] += 1
        else:
            why["on the ground, no swing by the rule (unexplained)"] += 1
    presses = sum(1 for d, u in sp if sel(d))
    R["a"] = {"presses": presses, "casts": len(casts), "casts_per_min": round(len(casts) / mins, 2),
              "no_cast": dict(why), "where": dict(collections.Counter(x["where"] for x in casts))}
    chord_jump = collections.Counter(x["j"]["kind"] if x["j"] else "none" for x in casts if x["where"] == "chord")
    R["a"]["chord_jump_kind"] = dict(chord_jump)
    holds = [(d, u) for d, u in sp if sel(d) and u - d >= 0.5]
    R["a"]["holds_ge_0.5"] = {"n": len(holds), "seconds": round(sum(u - d for d, u in holds), 1),
                              "falls_inside": sum(sum(1 for f in c.l7t if d - 0.02 < f <= u + 0.35) for d, u in holds),
                              "length": q([u - d for d, u in holds], 2)}
    # the chord's order: attack down minus jump down
    R["a"]["chord_attack_minus_jump"] = q([x["d"] - x["jd"] for x in casts if x["jd"] is not None])

    # ---------------- b. gaps between neighbouring casts
    gaps = [(a, b) for a, b in zip(casts, casts[1:]) if b["d"] - a["d"] < 3]
    g = np.array([b["d"] - a["d"] for a, b in gaps])
    R["b"] = {"gaps_lt3": q(g)}
    h = np.histogram(g, bins=np.arange(0, 3.0001, 0.02))[0] if len(g) else np.zeros(150, int)
    R["b"]["hist_0.02"] = h.tolist()
    sm = np.convolve(h, np.ones(5) / 5, mode="same")
    lo = int(0.3 / 0.02)
    pk = lo + int(np.argmax(sm[lo:100])) if len(g) else 0
    half = sm[pk] / 2
    a_ = pk
    while a_ > 0 and sm[a_ - 1] >= half:
        a_ -= 1
    b_ = pk
    while b_ < len(sm) - 1 and sm[b_ + 1] >= half:
        b_ += 1
    win = (a_ * 0.02, (b_ + 1) * 0.02)
    inpk = g[(g >= win[0]) & (g < win[1])]
    # the first trough after the peak (smoothed), within 2 s
    tr = pk
    while tr + 1 < 100 and not (sm[tr] <= sm[tr - 1] and sm[tr] <= sm[tr + 1] and sm[tr] < 0.35 * sm[pk]):
        tr += 1
    R["b"].update(peak_mode=round(pk * 0.02 + 0.01, 3), peak_window=[round(win[0], 2), round(win[1], 2)],
                  peak_n=int(len(inpk)), steady_rhythm=round(float(np.median(inpk)), 3) if len(inpk) else None,
                  first_trough_after_peak=round(tr * 0.02 + 0.01, 2))
    # runs (gaps under RUN_GAP)
    runs, cur = [], 1
    for a, b in zip(casts, casts[1:]):
        if b["d"] - a["d"] < RUN_GAP:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    if casts:
        runs.append(cur)
    R["b"]["runs"] = {"n": len(runs), "casts_per_run": q(runs, 0), "longest": max(runs) if runs else 0,
                      "gaps_0.9_1.1": int(np.sum((g >= 0.9) & (g < 1.1)))}

    # ---------------- c. inside runs of jump-shots: the cycle's parts
    cyc = []
    for a, b in gaps:
        if b["d"] - a["d"] >= RUN_GAP:
            continue
        ja, jb = a["j"], b["j"]
        if not (a["where"] == "chord" and b["where"] == "chord" and ja and jb and ja["kind"] == "jump"
                and jb["kind"] == "jump" and ja["t"] != jb["t"]):
            continue
        if ja["to"] != c.STAND:
            continue
        S = a["S"]
        n_between = sum(1 for t in shift_d if ja["t"] < t < jb["t"])
        cyc.append(dict(cycle=b["d"] - a["d"], S=S, to=jb["takeoff"] - jb["t"], air=ja["landing"] - ja["takeoff"],
                        land_to_jp=jb["t"] - ja["landing"], ap_minus_jp=b["d"] - jb["t"],
                        ap_vs_swing_end=b["d"] - (a["d"] + S), ap_vs_land=b["d"] - ja["landing"],
                        jp_vs_swing_end=jb["t"] - (a["d"] + S), extra_jumps=n_between,
                        fall_gap=b["fall"] - a["fall"], ground=jb["takeoff"] - ja["landing"],
                        to_to=jb["takeoff"] - ja["takeoff"]))
    R["c"] = {"cycles": len(cyc)}
    for k in ("cycle", "to", "air", "land_to_jp", "ap_minus_jp", "ap_vs_swing_end", "ap_vs_land", "jp_vs_swing_end",
              "fall_gap", "ground", "to_to"):
        R["c"][k] = q([x[k] for x in cyc])
    R["c"]["extra_jumps"] = dict(collections.Counter(x["extra_jumps"] for x in cyc))
    # patterns: where the next jump press falls against the landing and the swing end, and the attack press
    pat = collections.Counter()
    for x in cyc:
        jl = "jump before landing" if x["land_to_jp"] < 0 else ("jump <=0.1 s after landing" if x["land_to_jp"] <= 0.1
                                                                 else "jump >0.1 s after landing")
        js = "jump before swing end" if x["jp_vs_swing_end"] < 0 else "jump after swing end"
        ap = "attack before swing end" if x["ap_vs_swing_end"] < 0 else "attack after swing end"
        pat[f"{jl} | {js} | {ap}" + (f" | +{x['extra_jumps']} jump(s) between" if x["extra_jumps"] else "")] += 1
    R["c"]["patterns"] = dict(pat.most_common())
    # all neighbouring casts under RUN_GAP: the kinds a -> b
    R["c"]["pairs_by_where"] = dict(collections.Counter(f"{a['where']}->{b['where']}" for a, b in gaps
                                                        if b["d"] - a["d"] < RUN_GAP))
    # gaps where the swing is longer than the measured own cycle are in every cycle when S > to + air

    # ---------------- d. jumps
    js = [j for j in J if sel(j["t"])]
    rj = [j for j in js if j["kind"] == "jump"]
    sp_d = [d for d, u in sp]
    noshot = 0
    for j in rj:
        k = bisect.bisect_left(sp_d, j["t"] - CHORD)
        if not (k < len(sp_d) and sp_d[k] <= j["landing"]):
            noshot += 1
    fl = [j for j in rj if j.get("fit") and j["rms"] <= 4 and j["npts"] >= 20 and j["air_raw"] >= 0.4]
    mv = [j for j in fl if j["walk"] in ("left", "right") and "dx_raw" in j]
    R["d"] = {"jump_presses": len(js), "per_min": round(len(js) / mins, 2),
              "kinds": dict(collections.Counter(j["kind"] for j in js)),
              "real_jumps": len(rj), "jumps_with_no_attack_press": noshot,
              "forward_dx_walk_held": q([abs(j["dx_raw"]) for j in mv], 1),
              "forward_dx_walk_held_ge40": q([abs(j["dx_raw"]) for j in mv if abs(j["dx_raw"]) >= 40], 1),
              "air_fit": q([j["air_fit"] for j in fl]), "to_fit": q([j["to_fit"] for j in fl]),
              "to_raw_mid": q([j["takeoff"] - j["t"] for j in rj])}
    return R, cyc, g


def main():
    res, hists, cycs = {}, {}, {}
    states = []
    for s in ("JJ2", "M1", "M2", "M3", "REF"):
        c = C(s)
        J = c.jumps()
        todo = [("all", lambda t: True)]
        if s != "JJ2":
            todo += [("booster", lambda t, c=c: c.up("booster", t)), ("nobooster", lambda t, c=c: not c.up("booster", t))]
        if s == "REF":
            todo += [("haste", lambda t, c=c: c.up("haste", t)), ("nohaste", lambda t, c=c: not c.up("haste", t))]
        for tag, sel in todo:
            name = f"{s}-{tag}"
            R, cyc, g = analyse(c, J, sel, name)
            res[name] = R
            hists[name] = g
            cycs[name] = cyc
            a, b, cc, d = R["a"], R["b"], R["c"], R["d"]
            print(f"\n== {name}: {R['minutes']} min; presses {a['presses']}, casts {a['casts']} = {a['casts_per_min']}/min; "
                  f"where {a['where']}; no cast {a['no_cast']}")
            print(f"   chord attack-jump {qs(a['chord_attack_minus_jump'])}; holds>=0.5 {a['holds_ge_0.5']['n']} "
                  f"({a['holds_ge_0.5']['seconds']} s, falls {a['holds_ge_0.5']['falls_inside']})")
            print(f"   gaps<3 {qs(b['gaps_lt3'])}; peak {b['peak_mode']} window {b['peak_window']} n {b['peak_n']} "
                  f"steady {b['steady_rhythm']}; trough {b['first_trough_after_peak']}; runs {b['runs']['n']} "
                  f"{qs(b['runs']['casts_per_run'])} longest {b['runs']['longest']}; gaps 0.9-1.1: {b['runs']['gaps_0.9_1.1']}")
            print(f"   cycles {cc['cycles']}: cycle {qs(cc['cycle'])}")
            for k in ("to", "air", "land_to_jp", "ap_minus_jp", "ap_vs_swing_end", "ap_vs_land", "jp_vs_swing_end", "fall_gap",
                      "ground", "to_to"):
                print(f"     {k:16s} {qs(cc[k])}")
            print(f"     extra jumps {cc['extra_jumps']}; pairs {cc['pairs_by_where']}")
            for k, v in list(cc["patterns"].items())[:8]:
                print(f"       {v:4d}  {k}")
            print(f"   jumps {d['jump_presses']} = {d['per_min']}/min {d['kinds']}; with no attack press {d['jumps_with_no_attack_press']} "
                  f"of {d['real_jumps']}; forward dx walk held {qs(d['forward_dx_walk_held'])}")
    (OUT / "q2.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")

    # ---------------- the histogram sheet
    names = [n for n in res if n.endswith("-all") or n.startswith("REF-") or n.startswith("M1-")]
    W, H, pad = 900, 110, 30
    img = np.full((pad + H * len(names), W + 160, 3), 255, np.uint8)
    for r, n in enumerate(names):
        h = np.array(res[n]["b"]["hist_0.02"], float)
        y0 = pad + r * H + H - 15
        mx = max(h.max(), 1)
        for i, v in enumerate(h):
            x = 140 + i * W // 150
            cv2.rectangle(img, (x, int(y0 - v / mx * (H - 30))), (x + W // 150 - 1, y0), (180, 120, 60), -1)
        for t in (0.5, 1.0, 1.5, 2.0, 2.5):
            x = 140 + int(t / 0.02) * W // 150
            cv2.line(img, (x, y0 - H + 25), (x, y0), (200, 200, 200), 1)
        pk = res[n]["b"]["steady_rhythm"]
        if pk:
            x = 140 + int(pk / 0.02 * W / 150)
            cv2.line(img, (x, y0 - H + 25), (x, y0), (0, 0, 220), 1)
        cv2.putText(img, f"{n} n={res[n]['b']['gaps_lt3'].get('n', 0)} steady={pk}", (5, y0 - H + 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    cv2.putText(img, "gaps between neighbouring casts' key-downs, 0-3 s, 0.02 s bins; grey 0.5 s lines; red = steady rhythm",
                (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
    cv2.imwrite(str(OUT / "gaps_hist.png"), img)

    # ---------------- the comparison
    q1 = {s: json.loads((OUT / f"q1_{s}.json").read_text(encoding="utf-8")) for s in ("JJ2", "M1", "M2", "M3", "REF")}
    comp_states = ["JJ2-all", "M1-all", "M2-all", "REF-booster", "REF-nobooster", "M3-all"]
    table = {}
    for n in comp_states:
        s, tag = n.split("-")
        jr = q1[s]["jump"]
        hs = "haste" if (s != "JJ2" and tag == "booster") or s == "M2" else ("nohaste" if s == "REF" else "all")
        air = jr["air_fit"].get(hs, jr["air_fit"]["all"])["p50"]
        to = jr["to_fit"].get(hs, jr["to_fit"]["all"])["p50"]
        wk = q1[s]["walk"]["segments"].get(hs, q1[s]["walk"]["segments"]["all"])
        walk = wk["p50"] if wk.get("n", 0) >= 3 else (162.5 if hs == "haste" else 150.0)
        cyc = cycs[n]
        own = to + air
        row = {"air": air, "to": to, "own_cycle": round(own, 3), "walk": walk, "n_cycles": len(cyc)}
        for k in ("cycle", "to", "air", "land_to_jp", "ap_minus_jp", "ap_vs_swing_end", "ap_vs_land", "jp_vs_swing_end",
                  "ground", "to_to"):
            v = [x[k] for x in cyc]
            row[k] = {"s": round(float(np.median(v)), 3) if v else None,
                      "/swing": round(float(np.median([x[k] / x["S"] for x in cyc])), 3) if v else None,
                      "/air": round(float(np.median(v)) / air, 3) if v else None,
                      "/own": round(float(np.median(v)) / own, 3) if v else None}
        st = res[n]["b"]["steady_rhythm"]
        Sm = float(np.median([x["S"] for x in cyc])) if cyc else None
        row["steady_rhythm"] = {"s": st, "/swing": round(st / Sm, 3) if st and Sm else None,
                                "/air": round(st / air, 3) if st else None, "/own": round(st / own, 3) if st else None}
        row["swing_rule"] = Sm
        dx = res[n]["d"]["forward_dx_walk_held_ge40"].get("p50")
        row["forward_dx"] = {"px": dx, "/(walk*air)": round(dx / (walk * air), 3) if dx else None}
        table[n] = row
    # agreement: the spread across JJ2, M1, M2, REF-B, REF-nB of each quantity under each scaling, against M1-M2
    agree = {}
    core = ["JJ2-all", "M1-all", "M2-all", "REF-booster", "REF-nobooster"]
    for k in ("cycle", "steady_rhythm", "to", "air", "land_to_jp", "ap_minus_jp", "ap_vs_swing_end", "ap_vs_land",
              "jp_vs_swing_end", "ground", "to_to", "forward_dx"):
        agree[k] = {}
        for sc in (("s", "/swing", "/air", "/own") if k != "forward_dx" else ("px", "/(walk*air)")):
            v = [table[n][k][sc] for n in core]
            if any(x is None for x in v):
                continue
            floor = abs(table["M1-all"][k][sc] - table["M2-all"][k][sc])
            agree[k][sc] = {"values": v, "range": round(max(v) - min(v), 3), "M1_M2": round(floor, 3),
                            "range_over_median": round((max(v) - min(v)) / max(abs(np.median(v)), 1e-6), 3)}
    (OUT / "compare.json").write_text(json.dumps({"table": table, "agree": agree}, indent=1, default=float), encoding="utf-8")
    print("\n===== comparison (median per state; core = JJ2, M1, M2, REF-B, REF-nB; M3 last)")
    print("state:", comp_states)
    for n in comp_states:
        r = table[n]
        print(f"  {n:14s} swing {r['swing_rule']} air {r['air']} to {r['to']} own {r['own_cycle']} walk {r['walk']} cycles {r['n_cycles']}")
    for k, d in agree.items():
        for sc, v in d.items():
            print(f"  {k:16s} {sc:11s} values {v['values']} range {v['range']} (M1-M2 {v['M1_M2']}) range/median {v['range_over_median']}"
                  + f"  M3 {table['M3-all'][k][sc]}")


if __name__ == "__main__":
    main()
