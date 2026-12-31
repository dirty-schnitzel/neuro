"""Amendment, Q1: the character's facts in each capture (walk, jump, climb, the swing, MP / HP), measured from the
footage beside the rule's numbers. Reads data/<SHORT>.npz (amend_move_dump.py). Writes move/q1_<SHORT>.json and prints.

    python tools/brain/amend_move_q1.py [JJ2 M1 M2 M3 REF]
"""
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_move_lib import C, LEVELUP_REF, OUT, q, qs  # noqa: E402


def busy_mask(c, starts):
    b = np.zeros(c.n, bool)
    for t, kind, pi in starts:
        b[np.searchsorted(c.T, t):np.searchsorted(c.T, t + c.swing(t) + 0.2)] = True
    return b


def splits(c, t):
    tags = ["all"]
    if c.s != "JJ2":
        tags.append("haste" if c.up("haste", t) else "nohaste")
        tags.append("booster" if c.up("booster", t) else "nobooster")
    if c.s == "REF":
        tags.append("lv33" if t < LEVELUP_REF else "lv34")
    return tags


def by_split(c, items, tfun, vfun):
    out = collections.defaultdict(list)
    for it in items:
        v = vfun(it)
        if v is None:
            continue
        for tg in splits(c, tfun(it)):
            out[tg].append(v)
    return {k: q(v) for k, v in out.items()}


def run(s):
    c = C(s)
    R = {"cap": s, "dur_min": round(c.dur / 60, 2), "buffs": {k: len(v) for k, v in c.buff.items()}}
    print(f"\n===== {s}: {c.dur / 60:.1f} min; buff casts {R['buffs']}; L7 falls {len(c.l7)}")
    if c.s != "JJ2":
        sh = sum(min(c.buff['haste'][i + 1] - c.buff['haste'][i], 100) for i in range(len(c.buff['haste']) - 1)) + (
            min(100, c.t1 - c.buff['haste'][-1]) if c.buff['haste'] else 0)
        sb = sum(min(c.buff['booster'][i + 1] - c.buff['booster'][i], 100) for i in range(len(c.buff['booster']) - 1)) + (
            min(100, c.t1 - c.buff['booster'][-1]) if c.buff['booster'] else 0)
        R["share_up"] = {"haste": round(sh / c.dur, 3), "booster": round(sb / c.dur, 3)}
        print("  time with haste / booster up:", R["share_up"])
    starts = c.simulate()
    m2, used2 = c.match(starts)

    # ---------------- a. walking
    segs = c.walk_segments(busy_mask(c, starts))
    good, wrong, stopped = [], 0, 0
    for sg in segs:
        key = "right" if c.heldarr["right"][sg["a"]] else "left"
        if abs(sg["v"]) < 30:
            stopped += 1
            continue
        if (sg["v"] > 0) != (key == "right"):
            wrong += 1
            continue
        sg["speed"] = abs(sg["v"])
        good.append(sg)
    wa = by_split(c, good, lambda g: g["t"] + g["dur"] / 2, lambda g: g["speed"])
    wsec = sum(g["dur"] for g in good)
    wmed = float(np.median([g["speed"] for g in good])) if good else None
    # the time-weighted median
    if good:
        order = sorted(good, key=lambda g: g["speed"])
        cum = np.cumsum([g["dur"] for g in order])
        wmed_t = order[int(np.searchsorted(cum, cum[-1] / 2))]["speed"]
    else:
        wmed_t = None
    R["walk"] = {"segments": wa, "seconds": round(wsec, 1), "stopped_lt30": stopped, "wrong_sign": wrong,
                 "median_time_weighted": wmed_t, "seg_dur": q([g["dur"] for g in good]),
                 "rms_px": q([g["rms"] for g in good], 2),
                 "speed_stat_implied": round(wmed_t / 1.25 - 20, 1) if wmed_t else None}
    print(f"[walk] segments {len(good)} ({wsec:.0f} s; stopped {stopped}, wrong sign {wrong}); time-weighted median "
          f"{wmed_t:.1f} px/s -> Speed {wmed_t / 1.25 - 20:.1f}")
    for k, v in wa.items():
        print(f"   {k:9s} {qs(v)}")

    # ---------------- b. jumps
    J = c.jumps()
    kinds = collections.Counter(j["kind"] for j in J)
    real = [j for j in J if j["kind"] == "jump"]
    fitted = [j for j in real if j.get("fit")]
    # a fit is kept when it is a parabola (rms <= 4 px) over most of a normal flight (>= 20 points, >= 0.4 s)
    flat = [j for j in fitted if j["rms"] <= 4 and j["npts"] >= 20 and j["air_raw"] >= 0.4]
    bad = [j for j in fitted if j not in flat]
    R["jump_kinds"] = dict(kinds)
    R["jump_flat_n"] = len(flat)
    R["jump_fit_rejected"] = [dict(t=round(j["t"], 2), rms=round(j["rms"], 1), npts=j["npts"], air_raw=round(j["air_raw"], 3),
                                   apex_raw=j["apex_raw"]) for j in bad]
    print(f"   fits rejected {len(bad)}: " + ", ".join(f"t {x['t']} rms {x['rms']} pts {x['npts']} air {x['air_raw']} apex {x['apex_raw']}" for x in R["jump_fit_rejected"][:8]))
    print(f"[jump] presses {len(J)}: {dict(kinds)}; flat same-height landings with a parabola fit {len(flat)}")
    jr = {}
    for name, f in (("to_raw", lambda j: j["to_raw"]), ("to_fit", lambda j: j["to_fit"]),
                    ("air_raw", lambda j: j["air_raw"]), ("air_fit", lambda j: j["air_fit"]),
                    ("apex_fit", lambda j: j["apex_fit"]), ("apex_raw", lambda j: j["apex_raw"]),
                    ("g_fit", lambda j: j["g"]), ("rms", lambda j: j["rms"]),
                    ("J_from_air", lambda j: j["air_fit"] * 1000 / 5.55),
                    ("J_from_apex", lambda j: np.sqrt(4000 * j["apex_fit"]) / 5.55),
                    ("J_from_fit_v0", lambda j: j["g"] * j["air_fit"] / 2 / 5.55)):
        jr[name] = by_split(c, flat, lambda j: j["t"], f)
    mv = [j for j in flat if j["walk"] in ("left", "right") and "vx" in j]
    st = [j for j in flat if j["walk"] == "" and "vx" in j]
    jr["moving_n"], jr["still_n"] = len(mv), len(st)
    jr["moving_vx"] = by_split(c, mv, lambda j: j["t"], lambda j: abs(j["vx"]))
    jr["moving_dx_fit"] = by_split(c, mv, lambda j: j["t"], lambda j: abs(j["dx_fit"]))
    jr["moving_dx_raw"] = by_split(c, mv, lambda j: j["t"], lambda j: abs(j.get("dx_raw", np.nan)))
    jr["still_dx_raw"] = by_split(c, st, lambda j: j["t"], lambda j: abs(j.get("dx_raw", np.nan)))
    # the walk key still held at landing vs let go mid-air
    jr["moving_held_to_land"] = sum(1 for j in mv if c.held(j["landing"], j["walk"]))
    R["jump"] = jr
    for k in ("to_raw", "to_fit", "air_raw", "air_fit", "apex_fit", "apex_raw", "g_fit", "rms", "J_from_air",
              "J_from_apex", "J_from_fit_v0", "moving_vx", "moving_dx_fit", "moving_dx_raw", "still_dx_raw"):
        print(f"   {k:14s} {qs(jr[k].get('all'))}")
        for sp in ("haste", "nohaste"):
            if sp in jr[k]:
                print(f"     {sp:12s} {qs(jr[k][sp])}")
    print(f"   moving {len(mv)} (walk key still down at landing {jr['moving_held_to_land']}), still {len(st)}")

    # ---------------- c. climbing
    cl = c.climb_segments()
    R["climb"] = {}
    for d in ("up", "down"):
        sg = [g for g in cl[d] if abs(g["v"]) >= 20]
        R["climb"][d] = by_split(c, sg, lambda g: g["t"], lambda g: abs(g["v"]))
        R["climb"][d + "_slow_segments"] = len(cl[d]) - len(sg)
        print(f"[climb {d}] {qs(R['climb'][d].get('all'))}; haste {qs(R['climb'][d].get('haste'))}; "
              f"no haste {qs(R['climb'][d].get('nohaste'))}")

    # ---------------- d. the swing
    sw = {}
    # (i) holds with >= 3 falls inside
    holds = []
    for d, u in c.pr.get("space", []):
        fs = [x for x in c.l7t if d - 0.02 < x <= u + 0.35]
        if len(fs) >= 3:
            b0, b1 = c.up("booster", d), c.up("booster", fs[-1])
            holds.append(dict(d=d, u=u, k=len(fs), per=(fs[-1] - fs[1]) / (len(fs) - 2) if len(fs) >= 3 else None,
                              per_all=(fs[-1] - fs[0]) / (len(fs) - 1), gaps=list(np.diff(fs)), bst=b0 if b0 == b1 else None))
    for tag, hs in (("all", holds), ("booster", [h for h in holds if h["bst"] is True]),
                    ("nobooster", [h for h in holds if h["bst"] is False])):
        if not hs:
            continue
        g_all = [g for h in hs for g in h["gaps"]]
        g_inner = [g for h in hs for g in h["gaps"][1:]]
        # pooled slope: total span / total gaps, excluding the first gap (press -> first fall is not a swing)
        span = sum(h["per"] * (h["k"] - 2) for h in hs)
        cnt = sum(h["k"] - 2 for h in hs)
        # a line through each hold's fall times against the cast's index, one slope shared (own intercepts):
        # the endpoints' jitter does not weigh more than any other fall's
        num = den = 0.0
        for h in hs:
            fs = np.array([x for x in c.l7t if h["d"] - 0.02 < x <= h["u"] + 0.35])
            jx = np.arange(len(fs)) - (len(fs) - 1) / 2
            num += float(np.sum(jx * (fs - fs.mean())))
            den += float(np.sum(jx * jx))
        sw[f"hold_{tag}"] = {"holds": len(hs), "casts": sum(h["k"] for h in hs), "gaps_all": q(g_all),
                             "gaps_after_first": q(g_inner), "endpoint_period": round(span / cnt, 4) if cnt else None,
                             "lsq_period": round(num / den, 4), "rule": round(c.swing(hs[0]["d"]), 3),
                             "gap_mode_0.0167": collections.Counter(round(g / (1 / 60)) for g in g_all).most_common(4)}
        print(f"[swing i, holds {tag}] {len(hs)} holds, {sum(h['k'] for h in hs)} falls; fall gaps "
              f"{qs(q(g_all))}; least-squares period {num / den:.4f}, endpoints {sw[f'hold_{tag}']['endpoint_period']} "
              f"(rule {c.swing(hs[0]['d']):.3f}); most common gaps in frames {sw[f'hold_{tag}']['gap_mode_0.0167']}")
    # (ii) the lower edge of neighbouring casts' key-downs and of neighbouring falls
    pc = [x for x in c.press_casts() if x["fi"] is not None]
    R["press_casts"] = len(pc)
    R["space_presses"] = len(c.pr.get("space", []))
    for tag in ("all", "booster", "nobooster"):
        sel = lambda t: tag == "all" or (tag == "booster") == c.up("booster", t)  # noqa: E731
        if c.s == "JJ2" and tag != "all":
            continue
        kd = [b["d"] - a["d"] for a, b in zip(pc, pc[1:]) if sel(a["d"]) and sel(b["d"])]
        fg = [b - a for a, b in zip(c.l7t, c.l7t[1:]) if sel(a) and sel(b)]
        sw[f"lower_{tag}"] = {"keydown_gaps": q(kd), "fall_gaps": q(fg),
                              "keydown_lowest10": [round(x, 3) for x in sorted(kd)[:10]],
                              "fall_lowest10": [round(x, 3) for x in sorted(fg)[:10]]}
        print(f"[swing ii {tag}] key-down gaps p1 {q(kd).get('p1')} p2 {q(kd).get('p2')} p5 {q(kd).get('p5')} "
              f"min {q(kd).get('min')} (n {len(kd)}); lowest {sw[f'lower_{tag}']['keydown_lowest10'][:6]}; "
              f"fall gaps p1 {q(fg).get('p1')} p2 {q(fg).get('p2')} p5 {q(fg).get('p5')} min {q(fg).get('min')} (n {len(fg)})"
              f" lowest {sw[f'lower_{tag}']['fall_lowest10'][:6]}")
    # (iii) presses made while a cast runs: previous = a press-cast whose press found no swing running (model)
    #       r = the release minus the previous press; did it cast (an L7 fall later than the previous one by 0.25 s
    #       and before the release + 0.5 s)?
    inside = []
    pcs = {x["d"]: x for x in pc}
    sp = c.pr.get("space", [])
    ft = c.l7t
    for i in range(1, len(sp)):
        d, u = sp[i]
        prev = pcs.get(sp[i - 1][0])
        if prev is None:
            continue
        dp = prev["d"]
        S = c.swing(dp)
        if d - dp >= S - 0.03:            # not clearly inside the rule's swing
            continue
        if any(c.place[c.at(x)] == c.ROPE for x in (d, u)):
            continue
        k = bisect.bisect_right(ft, prev["fall"] + 0.25)
        fnext = ft[k] if k < len(ft) else None
        cast = fnext is not None and fnext <= max(u, dp + S) + 0.5 and fnext < (sp[i + 1][0] if i + 1 < len(sp) else 1e9) + 0.1
        inside.append(dict(dp=dp, d=d, u=u, r=u - dp, dd=d - dp, S=S, cast=cast,
                           f2f=(fnext - prev["fall"]) if cast else None,
                           lag_end=(fnext - max(u, dp + S)) if cast else None,
                           bst=c.up("booster", dp)))
    for tag in ("all", "booster", "nobooster"):
        if c.s == "JJ2" and tag != "all":
            continue
        ins = [x for x in inside if tag == "all" or x["bst"] == (tag == "booster")]
        if not ins:
            continue
        bins = collections.OrderedDict()
        for x in sorted(ins, key=lambda x: x["r"]):
            b = round(np.floor(x["r"] / 0.04) * 0.04, 2)
            bins.setdefault(b, [0, 0])
            bins[b][0] += 1
            bins[b][1] += int(x["cast"])
        nocast_r = [x["r"] for x in ins if not x["cast"]]
        cast_r = [x["r"] for x in ins if x["cast"]]
        f2f = [x["f2f"] for x in ins if x["cast"]]
        f2f_held = [x["f2f"] for x in ins if x["cast"] and x["r"] >= x["S"] + 0.05]
        sw[f"inside_{tag}"] = {"n": len(ins), "cast": len(cast_r), "release_minus_prev_press_bins": {str(k): v for k, v in bins.items()},
                               "max_r_nocast": round(max(nocast_r), 3) if nocast_r else None,
                               "min_r_cast": round(min(cast_r), 3) if cast_r else None,
                               "fall_to_fall_cast": q(f2f), "fall_to_fall_held_past_rule_end": q(f2f_held),
                               "rule": round(ins[0]["S"], 3)}
        print(f"[swing iii {tag}] presses inside the rule's swing {len(ins)}, cast {len(cast_r)}; released at r (s after "
              f"the previous press) -> n / cast: " + ", ".join(f"{k:.2f}:{v[0]}/{v[1]}" for k, v in bins.items() if 0.3 <= k <= 1.0))
        print(f"      largest r with no cast {sw[f'inside_{tag}']['max_r_nocast']}; smallest r with a cast "
              f"{sw[f'inside_{tag}']['min_r_cast']}; fall->fall when cast {qs(q(f2f))}; held past the rule's end {qs(q(f2f_held))}")
    # the model check: the rule simulated (2 tiers and 1 tier for the Booster), each start's fall lag by kind
    for bt in ((2, 1) if c.s != "JJ2" else (2,)):
        st_ = c.simulate(booster_tiers=bt)
        mm, used = c.match(st_)
        for tag in ("all", "booster", "nobooster"):
            if c.s == "JJ2" and tag != "all":
                continue
            sel = [x for x in mm if tag == "all" or c.up("booster", x[0]) == (tag == "booster")]
            lp = [x[3] for x in sel if x[1] == "press" and x[3] is not None]
            lh = [x[3] for x in sel if x[1] == "held" and x[3] is not None]
            nh = sum(1 for x in sel if x[1] == "held")
            key = f"model_bt{bt}_{tag}"
            sw[key] = {"starts": len(sel), "press": sum(1 for x in sel if x[1] == "press"), "press_matched": len(lp),
                       "held": nh, "held_matched": len(lh), "lag_press": q(lp), "lag_held": q(lh),
                       "rule": round(0.80 * (10 + c.tier(sel[0][0], bt)) / 16, 3) if sel and tag != "all" else None}
            if lh and lp and sw[key]["rule"]:
                # a held cast starts at the true swing end; the model put it at the rule's end: the lag's shift
                sw[key]["swing_estimate"] = round(sw[key]["rule"] + float(np.median(lh) - np.median(lp)), 3)
            if lh and lp and c.s == "JJ2":
                sw[key]["swing_estimate"] = round(0.75 + float(np.median(lh) - np.median(lp)), 3)
            print(f"[model booster={bt} tiers, {tag}] starts {len(sel)}: at a press {sw[key]['press']} (an MP fall {len(lp)}), "
                  f"held through a swing end {nh} (an MP fall {len(lh)}); lag press {qs(q(lp))}; lag held {qs(q(lh))}")
        sw[f"model_bt{bt}_unmatched_falls"] = len(c.l7) - len(used)
        print(f"   L7 falls with no modelled start {len(c.l7) - len(used)} of {len(c.l7)}")
    R["swing"] = sw

    # ---------------- e. MP / HP
    e = {}
    e["mp_changes"] = {str(k): v for k, v in collections.Counter(int(x[2]) for x in c.mpch).most_common()}
    e["hp_changes"] = {str(k): v for k, v in collections.Counter(int(x[2]) for x in c.hpch).most_common()}
    e["press_cast_mp"] = {str(k): v for k, v in collections.Counter(int(-c.l7[x["fi"]][2]) for x in pc).items()}
    e["press_cast_lag_mid"] = q([x["fall"] - x["d"] for x in pc])
    # potions
    pot = {}
    for key, arr, ch in (("delete", "hp", c.hpch), ("end", "mp", c.mpch), ("home", "mp", c.mpch)):
        st = collections.Counter()
        lags = collections.defaultdict(list)
        none = 0
        for d, u in c.pr.get(key, []):
            f = next((x for x in ch if d - 0.02 < x[1] <= d + 1.0 and x[2] > 0 and x[2] >= 30), None)
            if f is None:
                none += 1
                continue
            st[int(f[2])] += 1
            lags[int(f[2])].append(f[0] - d)
        pot[key] = {"presses": len(c.pr.get(key, [])), "no_step_within_1s": none, "steps": dict(st),
                    "lag": {str(k): q(v) for k, v in lags.items()}}
        if c.pr.get(key):
            print(f"[potion {key}] presses {len(c.pr[key])}: steps {dict(st)}, none {none}; lag "
                  + "; ".join(f"+{k}: {qs(q(v))}" for k, v in lags.items()))
    e["potions"] = pot
    # rises not explained by a potion press (1 s before)
    potp = sorted(d for k in ("delete", "end", "home") for d, u in c.pr.get(k, []))
    for nm, ch in (("mp", c.mpch), ("hp", c.hpch)):
        rises = [x for x in ch if x[2] > 0 and not any(0 <= x[1] - p <= 1.0 for p in potp[max(0, bisect.bisect_left(potp, x[1] - 1.0) - 1):bisect.bisect_right(potp, x[1]) + 1])]
        sizes = collections.Counter(int(x[2]) for x in rises)
        out = {"sizes": dict(sizes)}
        for sz in sizes:
            if sizes[sz] < 5:
                continue
            ts = [x[0] for x in rises if int(x[2]) == sz]
            out[f"period_{sz}"] = q([b - a for a, b in zip(ts, ts[1:]) if b - a < 60], 2)
            # standing still at the tick? (no key held, stand)
            stillc = sum(1 for x in rises if int(x[2]) == sz and c.place[x[3]] == c.STAND and not any(
                c.heldarr[k][x[3]] for k in ("left", "right", "up", "down", "shift", "space")))
            out[f"still_{sz}"] = stillc
        # also the L7 falls that carried a regen tick (cost - 3): a regen tick too
        e[f"{nm}_rises_no_potion"] = out
        print(f"[{nm} rises not after a potion] {dict(sizes)}; " + "; ".join(
            f"+{sz}: period {qs(out[f'period_{sz}'])}, standing with no key {out[f'still_{sz}']}" for sz in sizes if f"period_{sz}" in out))
    # all regen-like +3 ticks incl. those merged with a cast (-13): period
    if c.s != "JJ2":
        tk = sorted([x[0] for x in c.mpch if int(x[2]) == 3] + [x[0] for x in c.mpch if int(x[2]) == -13])
    else:
        tk = sorted([x[0] for x in c.mpch if int(x[2]) == 3] + [x[0] for x in c.mpch if int(x[2]) == -5])
    e["mp_regen3_period_incl_merged"] = q([b - a for a, b in zip(tk, tk[1:]) if b - a < 60], 2)
    print(f"[mp +3 ticks incl. merged with a cast] n {len(tk)}, period {qs(e['mp_regen3_period_incl_merged'])}")
    # HP falls not a buff's cost (Booster: -30 within 1.6 s of a key-2 press)
    bp = [d for d, u in c.pr.get("2", [])]
    falls = [x for x in c.hpch if x[2] < 0 and not (c.s != "JJ2" and int(x[2]) in (-30,) and any(0 <= x[1] - p <= 1.6 for p in bp))]
    e["hp_falls_not_buff"] = {"n": len(falls), "per_min": round(len(falls) / c.dur * 60, 2), "size": q([-x[2] for x in falls], 0)}
    print(f"[hp falls, not a buff] n {len(falls)} = {len(falls) / c.dur * 60:.2f} a minute; size {qs(q([-x[2] for x in falls], 0))}")
    R["mp_hp"] = e
    (OUT / f"q1_{s}.json").write_text(json.dumps(R, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["JJ2", "M1", "M2", "M3", "REF"]):
        run(s)
