"""Plans' amendment (2026-12-10), THE SHOT: what the user shoots at, from where, with which kind of shot - per capture,
with one set of definitions for all, in px and divided by the character's reach R. No video, no GPU, nothing pressed.

    python tools/brain/amend_shot.py NAME [NAME ...]      NAME: JJ2 M1 M2 M3 REF (or 'all')
    -> F:/dev/maple-corpus/work/utility-plan/amend/shot/<NAME>.json (+ <NAME>_*.png); amend_shot_compare.py joins them

Definitions (each constant printed with its check against the capture):
  cast        a press of the attack key with an MP fall of the cast's size (cost-4 .. cost+1) within 0.35 s (press
              cast), or such an MP fall with the attack key held since > 0.35 s and no press cast within 0.45 s
              before it (held cast; its time = the fall - the press casts' median lag)
  facing      the side of the last walk key-down before the cast (the old tools' rule)
  floor left  our feet's y on the last standing frame within 1 s before (else our feet)
  reaction    a mob's state changing into hit (from live / tentative) or into dying (from any other state). Each
              reaction is given to the cast whose predicted delay (a + b x the mob's dx at the cast, fitted per
              state on reactions with exactly one cast 0.05-1.3 s before them) is nearest, if within the tolerance;
              "competing" = another cast also within it
  box         0 < dx <= R in front, dy from the floor left within the band measured from the reactions (p2..p98)
  target      the mob whose reaction was given to the cast
  casts needed (hindsight) the target's casts from this one to its death: casts given its reactions + casts with
              no reaction at which it was the nearest in the box in front; only for targets seen dying
  swing       0.80 x (10 + tier) / 16 s, the tier lowered by 2 while Claw Booster (key 2 + an MP fall of 30 within
              1.6 s) is up (100 s)
"""
import argparse
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap, LIVE, ROOT  # noqa: E402
from jumpshot_kinds import classify  # noqa: E402
from neuro.config import CORPUS  # noqa: E402

OUT = Path(CORPUS) / "work" / "utility-plan" / "amend" / "shot"
CAPS = {  # name: (capture, R px, MP a cast, weapon tier, booster exists)
    "JJ2": ("20261210_001917_1#0", 300.0, 8, 5, False),
    "M1": ("20261126_200826_2#0", 400.0, 16, 3, True),
    "M2": ("20261126_202434_4#0", 400.0, 16, 3, True),
    "M3": ("20261127_235920_1#2", 400.0, 16, 3, True),
    "REF": ("20261210_103325_2#0", 400.0, 16, 4, True),
}
CAST_WIN = 0.35
REACT_MAX = 1.3
PUNCH = 65.0


def pct(v, ps=(10, 50, 90)):
    v = [x for x in v if x is not None and not (isinstance(x, float) and np.isnan(x))]
    if not v:
        return {"n": 0}
    a = np.asarray(v, float)
    d = {"n": len(a), "min": round(float(a.min()), 3), "max": round(float(a.max()), 3)}
    for p in ps:
        d[f"p{p}"] = round(float(np.percentile(a, p)), 3)
    return d


def share(cnt):
    s = sum(cnt.values())
    return {k: [v, round(v / s, 3)] for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])} if s else {}


def run(name):
    capid, R, cost, tier0, has_boost = CAPS[name]
    cp = Cap(capid)
    T, me, mp, mobs, place, node = cp.T, cp.me, cp.mp, cp.mobs, cp.place, cp.node
    n = cp.n
    dur = T[-1] - T[0]
    res = {"name": name, "cap": capid, "R": R, "minutes": round(dur / 60, 2), "map": cp.stay["map"]}
    print(f"\n===== {name} {capid} {dur / 60:.1f} min, R {R:.0f}")

    # mob kinds' facts
    mj = json.loads((ROOT / "assets" / "mcw" / "maps" / str(cp.stay["map"]) / "map.json").read_text(encoding="utf-8"))
    KIND = {}
    for i in sorted({int(x["id"]) for x in mj.get("mobs") or []}):
        j = json.loads((ROOT / "assets" / "mcw" / "mobs" / str(i) / "mob.json").read_text(encoding="utf-8"))
        inf = j.get("info") or {}
        KIND[i] = dict(name=j.get("name"), hp=inf.get("maxHP"), exp=inf.get("exp"), level=inf.get("level"),
                       speed=((inf.get("speed") or 0) + 100) * 0.625)
    res["kinds"] = KIND

    # ------------------------------------------------------------ MP falls, casts
    falls = []
    for i in range(1, n):
        a, b = mp[i - 1], mp[i]
        if a is not None and b is not None and b < a:
            falls.append((T[i], a - b))
    fsz = collections.Counter(d for _, d in falls)
    ft = [f[0] for f in falls]
    A = sorted(cp.pr.get("space", []))
    used = set()
    casts = []
    nopress = []
    for t0, t1 in A:
        k = bisect.bisect_left(ft, t0 - 0.02)
        hit = None
        while k < len(ft) and ft[k] <= t0 + CAST_WIN:
            if cost - 4 <= falls[k][1] <= cost + 1 and k not in used:
                hit = k
                break
            k += 1
        if hit is None:
            nopress.append((t0, t1))
            continue
        used.add(hit)
        casts.append(dict(t=t0, up=t1, lag=ft[hit] - t0, how="press", fall=ft[hit]))
    lag50 = float(np.median([c["lag"] for c in casts])) if casts else 0.14
    held_n, stray = 0, 0
    ptimes = sorted(c["fall"] for c in casts)
    for k, (tf, d) in enumerate(falls):
        if k in used or not (cost - 4 <= d <= cost + 1):
            continue
        sp = [p for p in A if p[0] < tf - CAST_WIN and (p[1] is None or p[1] >= tf - 0.1)]
        j = bisect.bisect_right(ptimes, tf) - 1
        if sp and not (j >= 0 and tf - ptimes[j] < 0.45):
            casts.append(dict(t=tf - lag50, up=None, lag=lag50, how="held", fall=tf))
            held_n += 1
        else:
            stray += 1
    casts.sort(key=lambda c: c["t"])
    res["casts"] = {"presses": len(A), "press_casts": len(casts) - held_n, "held_casts": held_n,
                    "stray_falls_of_cast_size": stray, "presses_no_fall": len(nopress), "mp_lag": pct([c["lag"] for c in casts if c["how"] == "press"]),
                    "fall_sizes": dict(fsz.most_common(8))}
    print(f"casts: presses {len(A)}, press casts {len(casts) - held_n}, held casts {held_n}, stray falls {stray}, "
          f"fall sizes {fsz.most_common(6)}")

    # booster windows -> swing per time
    boost = []
    if has_boost:
        for t0, _ in cp.pr.get("2", []):
            k = bisect.bisect_left(ft, t0 - 0.02)
            while k < len(ft) and ft[k] <= t0 + 1.6:
                if 28 <= falls[k][1] <= 31:
                    boost.append(ft[k])
                    break
                k += 1

    def swing(t):
        j = bisect.bisect_right(boost, t) - 1
        tier = tier0 - 2 if j >= 0 and t - boost[j] <= 100 else tier0
        return 0.80 * (10 + tier) / 16
    res["booster_casts"] = len(boost)
    res["booster_share"] = round(sum(1 for c in casts if swing(c["t"]) < 0.80 * (10 + tier0) / 16) / max(len(casts), 1), 3)

    # ------------------------------------------------------------ geometry per cast
    W = cp.walk_presses()
    wt = [w[0] for w in W]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][2] == "right" else -1) if j >= 0 else 0

    def floor_y(i):
        k = i
        while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
            k -= 1
        if place[k] == cp.STAND and not np.isnan(me[k, 1]):
            return me[k, 1], int(node[k])
        return me[i, 1], int(node[i])

    for c in casts:
        i = cp.at(c["t"])
        c["i"] = i
        c["f"] = facing(c["t"])
        c["ok"] = not np.isnan(me[i, 0]) and c["f"] != 0
        if c["ok"]:
            c["mx"], c["my"] = me[i]
            c["gy"], c["gnode"] = floor_y(i)
            c["mobs"] = {m[0]: m for m in mobs[i]}
    ok = [c for c in casts if c["ok"]]

    # ------------------------------------------------------------ reactions
    prev = {}
    reac = []
    for i in range(n):
        for m in mobs[i]:
            p = prev.get(m[0])
            if p is not None:
                if m[5] == "hit" and p in ("live", "tentative"):
                    reac.append((T[i], m[0], "hit", m[1]))
                elif m[5] == "dying" and p != "dying":
                    reac.append((T[i], m[0], "dying", m[1]))
            prev[m[0]] = m[5]
    ct = [c["t"] for c in casts]

    def cands(tr, mid):
        out = []
        k0 = bisect.bisect_left(ct, tr - REACT_MAX)
        for k in range(k0, len(ct)):
            if ct[k] > tr - 0.05:
                break
            c = casts[k]
            if not c["ok"] or mid not in c["mobs"]:
                continue
            m = c["mobs"][mid]
            dx = (m[2] - c["mx"]) * c["f"]
            dyg = m[3] - c["gy"]
            if abs(dx) <= R + 150 and abs(dyg) <= 200:
                out.append((k, dx, dyg, tr - ct[k]))
        return out
    fit = {}
    for st in ("hit", "dying"):
        xs, ys = [], []
        for tr, mid, s, kd in reac:
            if s != st:
                continue
            cc = cands(tr, mid)
            if len(cc) == 1 and cc[0][1] > 0:
                xs.append(cc[0][1]); ys.append(cc[0][3])
        if len(xs) >= 15:
            Am = np.vstack([xs, np.ones(len(xs))]).T
            b, a = np.linalg.lstsq(Am, np.array(ys), rcond=None)[0]
            r = np.array(ys) - (a + b * np.array(xs))
            # one refit without the outliers (another cast's reaction)
            keep = np.abs(r) <= 3 * 1.4826 * np.median(np.abs(r - np.median(r))) + 0.02
            b, a = np.linalg.lstsq(Am[keep], np.array(ys)[keep], rcond=None)[0]
            r = (np.array(ys) - (a + b * np.array(xs)))[keep]
            mad = 1.4826 * float(np.median(np.abs(r)))
            fit[st] = dict(a=float(a), b=float(b), n=int(keep.sum()), n_all=len(xs), mad=mad,
                           tol=max(0.10, 3 * mad), res=pct(r.tolist(), (5, 50, 95)))
        else:
            fit[st] = dict(a=0.42, b=0.0011, n=len(xs), mad=None, tol=0.2, res={})
    res["reaction_fit"] = fit
    print("fit", {k: (round(v['a'], 3), round(1000 * v['b'], 3), v['n'], round(v['tol'], 3)) for k, v in fit.items()})
    for c in casts:
        c["rc"] = []
    comp = 0
    unassigned = collections.Counter()
    for tr, mid, s, kd in reac:
        cc = cands(tr, mid)
        f = fit[s]
        sc = sorted((abs(d - (f["a"] + f["b"] * max(dx, 0))), k, dx, dyg, d) for k, dx, dyg, d in cc)
        good = [x for x in sc if x[0] <= f["tol"]]
        if not good:
            unassigned["no cast fits" if cc else "no cast 0.05-1.3 s before with it near"] += 1
            continue
        if len(good) > 1:
            comp += 1
        _, k, dx, dyg, d = good[0]
        casts[k]["rc"].append(dict(id=mid, st=s, kind=kd, dx=dx, dyg=dyg, dy=casts[k]["mobs"][mid][3] - casts[k]["my"],
                                   lag=d, t=tr, comp=len(good)))
    # one target per cast: the first reaction (a cast's later reactions: counted)
    multi = sum(1 for c in casts if len({r["id"] for r in c["rc"]}) > 1)
    res["reactions"] = {"n": len(reac), "assigned": len(reac) - sum(unassigned.values()), "unassigned": dict(unassigned),
                        "competing": comp, "casts_with_2_mobs_reacting": multi}
    print(res["reactions"])
    for c in casts:
        c["tg"] = min(c["rc"], key=lambda r: r["t"]) if c["rc"] else None

    # ------------------------------------------------------------ 1. reach, band
    tgt = [c for c in ok if c["tg"]]
    dxs = [c["tg"]["dx"] for c in tgt]
    dyg = [c["tg"]["dyg"] for c in tgt if c["tg"]["dx"] > 0]
    band = (float(np.percentile(dyg, 2)) - 10, float(np.percentile(dyg, 98)) + 10) if len(dyg) > 20 else (-80.0, 80.0)
    res["band"] = [round(band[0]), round(band[1])]
    behind = sum(1 for x in dxs if x <= 0)
    hist = collections.Counter(int(x // 25) * 25 for x in dxs)
    res["reach"] = {"dx": pct(dxs), "dx_over_R": pct([x / R for x in dxs if x > 0]), "behind_or_0": behind,
                    "beyond_R": sum(1 for x in dxs if x > R), "beyond_R_list": sorted(round(x) for x in dxs if x > R),
                    "behind_list": sorted(round(x) for x in dxs if x <= 0),"farthest": round(max(dxs), 1) if dxs else None,
                    "farthest_over_R": round(max(dxs) / R, 3) if dxs else None,
                    "dy_floor": pct(dyg, (2, 10, 50, 90, 98)),
                    "dy_feet": pct([c["tg"]["dy"] for c in tgt if c["tg"]["dx"] > 0], (2, 10, 50, 90, 98)),
                    "outside_old_band80": sum(1 for y in dyg if abs(y) > 80), "hist25": dict(sorted(hist.items())),
                    "lag_hit": pct([c["tg"]["lag"] for c in tgt if c["tg"]["st"] == "hit"]),
                    "lag_dying": pct([c["tg"]["lag"] for c in tgt if c["tg"]["st"] == "dying"]),
                    "old_window_0.9_misses": sum(1 for c in tgt if c["tg"]["lag"] > 0.9)}
    print("reach", res["reach"]["dx"], "band", res["band"], "beyond R", res["reach"]["beyond_R"], "behind", behind)

    def box(c, side):
        """live mobs in the box on `side` (+1 in front, -1 behind): [(dist, mob)] nearest first"""
        out = []
        for m in c["mobs"].values():
            if m[5] not in LIVE:
                continue
            dx = (m[2] - c["mx"]) * c["f"] * side
            if 0 < dx <= R and band[0] <= m[3] - c["gy"] <= band[1]:
                out.append((dx, m))
        return sorted(out, key=lambda z: z[0])
    for c in ok:
        c["front"], c["back"] = box(c, 1), box(c, -1)
        # nearest live mob in front in the band at any distance
        fr = sorted(((m[2] - c["mx"]) * c["f"], m) for m in c["mobs"].values() if m[5] in LIVE
                    and (m[2] - c["mx"]) * c["f"] > 0 and band[0] <= m[3] - c["gy"] <= band[1])
        c["near_front"] = fr[0][0] if fr else None
    none = [c for c in ok if not c["tg"]]
    nb = [c for c in none if c["front"]]
    res["no_reaction"] = {"n": len(none), "of_casts": len(ok), "with_mob_in_box_front": len(nb),
                          "none_in_box": len(none) - len(nb),
                          "nearest_in_box_dx_over_R": pct([c["front"][0][0] / R for c in nb]),
                          "nearest_in_box_dy_floor": pct([c["front"][0][1][3] - c["gy"] for c in nb]),
                          "nearest_in_box_state": dict(collections.Counter(c["front"][0][1][5] for c in nb)),
                          "none_in_box_nearest_any_side_px": pct([min((abs(m[2] - c["mx"]) for m in c["mobs"].values() if m[5] in LIVE), default=None) for c in none if not c["front"]])}
    # delay line scatter for the picture
    res["_scatter"] = [(round(c["tg"]["dx"], 1), round(c["tg"]["lag"], 3), c["tg"]["st"]) for c in tgt]

    # ------------------------------------------------------------ 2. target among mobs
    rank = collections.Counter()
    for c in tgt:
        ids = [m[0] for _, m in c["front"]]
        rank[ids.index(c["tg"]["id"]) + 1 if c["tg"]["id"] in ids else 0] += 1
    res["target_rank"] = dict(sorted(rank.items()))
    res["n_front"] = dict(sorted(collections.Counter(min(len(c["front"]), 4) for c in ok).items()))
    res["n_back"] = dict(sorted(collections.Counter(min(len(c["back"]), 4) for c in ok).items()))

    # ------------------------------------------------------------ 3. kinds of shot
    J = sorted(cp.pr.get("shift", []))
    jt = [x[0] for x in J]
    names = {"advance": "moving jump", "stand": "jump in place", "turn": "turn in chord", "tap": "start"}
    for c in casts:
        i = cp.at(c["t"])
        if c["how"] == "held":
            c["kind"] = "held"
            continue
        j = bisect.bisect_right(jt, c["t"] + 0.25) - 1
        if j >= 0 and abs(c["t"] - jt[j]) <= 0.25:
            c["kind"] = names[classify(cp, jt[j], c["t"])[0]]
            c["tj"] = jt[j]
        elif place[i] == cp.AIR:
            c["kind"] = "in a flight"
        elif place[i] == cp.ROPE:
            c["kind"] = "rope"
        else:
            c["kind"] = "ground"
    kc = collections.Counter(c["kind"] for c in casts)
    res["kinds"] = share(kc)
    res["follows_1s"] = dict(collections.Counter(f"{a['kind']}->{b['kind']}" for a, b in zip(casts, casts[1:])
                                                 if b["t"] - a["t"] < 1.0).most_common(14))
    # attack key holds through casts
    holds = [(t0, t1) for t0, t1 in A if t1 is not None and t1 - t0 >= 0.5]
    res["holds"] = {"n": len(holds), "seconds": round(sum(t1 - t0 for t0, t1 in holds), 1),
                    "len": pct([t1 - t0 for t0, t1 in holds])}
    print("kinds", res["kinds"])

    # ------------------------------------------------------------ 4. casts needed (hindsight), kind vs situation
    dead = {}
    for tr, mid, s, kd in reac:
        if s == "dying" and mid not in dead:
            dead[mid] = tr
    by_mob = collections.defaultdict(list)
    for k, c in enumerate(casts):
        if c["tg"]:
            by_mob[c["tg"]["id"]].append(k)
    for c in casts:
        c["need"] = None
    per_kill = collections.defaultdict(list)
    per_kill_strict = collections.defaultdict(list)
    for mid, ks in by_mob.items():
        if mid not in dead:
            continue
        td = dead[mid]
        first = casts[ks[0]]["t"]
        kind = casts[ks[0]]["tg"]["kind"]
        # casts in [first, death] given to it, or with no reaction while it was the nearest in the box in front
        mine = []
        for k in range(bisect.bisect_left(ct, first - 1e-6), len(ct)):
            if ct[k] >= td - 0.05:
                break
            c = casts[k]
            if c["tg"] and c["tg"]["id"] == mid:
                mine.append(k)
            elif not c["tg"] and c["ok"] and c.get("front") and c["front"][0][1][0] == mid:
                mine.append(k)
        if not mine:
            continue
        for r, k in enumerate(mine):
            casts[k]["need"] = len(mine) - r
        per_kill[kind].append(len(mine))
        per_kill_strict[kind].append(sum(1 for k in mine if casts[k]["tg"]))
    res["casts_a_kill"] = {KIND.get(k, {}).get("name", str(k)): {"filled": pct(v), "strict": pct(per_kill_strict[k]),
                                                                  "dist": dict(sorted(collections.Counter(v).items()))}
                           for k, v in per_kill.items()}
    nn = sum(1 for c in ok if c["need"] is not None)
    res["need_known"] = [nn, len(ok)]

    def band_px(d):
        if d is None:
            return "none"
        for lim in (65, 130, 200, 300, 400):
            if d <= lim:
                return f"<={lim}"
        return ">400"

    def band_R(d):
        if d is None:
            return "none"
        for lim in (0.2, 0.4, 0.6, 0.8, 1.0):
            if d / R <= lim:
                return f"<={lim}R"
        return ">R"
    KS = ["moving jump", "jump in place", "ground", "held", "turn in chord", "start", "in a flight", "rope"]

    def table(key):
        t = collections.defaultdict(collections.Counter)
        for c in ok:
            t[key(c)][c["kind"]] += 1
        return {b: {"n": sum(v.values()), **{k: round(v[k] / sum(v.values()), 3) for k in KS if v[k]}} for b, v in sorted(t.items())}
    res["kind_by_dist_px"] = table(lambda c: band_px(c["near_front"]))
    res["kind_by_dist_R"] = table(lambda c: band_R(c["near_front"]))
    res["kind_by_need"] = table(lambda c: "?" if c["need"] is None else "1" if c["need"] == 1 else "2+")
    res["kind_by_walk_1s"] = table(lambda c: "walk" if any(t0 <= c["t"] and (t1 is None or t1 >= c["t"] - 1.0)
                                                           for t0, t1, _ in W) else "no walk")
    # punch: ground casts by nearest in front; grounded attack presses with no MP fall
    gr = [c for c in ok if c["kind"] == "ground"]
    res["ground_nearest_front"] = pct([c["near_front"] for c in gr], (0, 5, 10, 50, 90))
    res["ground_nearest_front_le65"] = sum(1 for c in gr if c["near_front"] is not None and c["near_front"] <= PUNCH)
    res["ground_lowest5"] = sorted(round(c["near_front"]) for c in gr if c["near_front"] is not None)[:8]
    allj = [c for c in ok if c["kind"] in ("moving jump", "jump in place", "turn in chord", "start", "in a flight")]
    res["jump_nearest_front_le65"] = [sum(1 for c in allj if c["near_front"] is not None and c["near_front"] <= PUNCH), len(allj)]
    pun = []
    for t0, t1 in nopress:
        i = cp.at(t0)
        if place[i] != cp.STAND or np.isnan(me[i, 0]):
            continue
        f = facing(t0)
        if not f:
            continue
        fr = sorted((m[2] - me[i, 0]) * f for m in mobs[i] if m[5] in LIVE and (m[2] - me[i, 0]) * f > 0
                    and band[0] <= m[3] - me[i, 1] <= band[1])
        jn = bisect.bisect_right(jt, t0 + 0.25) - 1
        kc_ = bisect.bisect_right(ct, t0 - 0.01) - 1
        insw = kc_ >= 0 and t0 - ct[kc_] < swing(ct[kc_])
        # a reaction within 0.4 s of a mob in front (a punch lands at once, a star flies)
        rq = [r for r in reac if t0 + 0.05 <= r[0] <= t0 + 0.6]
        pun.append(dict(near=fr[0] if fr else None, jump=jn >= 0 and abs(t0 - jt[jn]) <= 0.25,
                        mp=mp[i], insw=insw, rq=[round(r[0] - t0, 2) for r in rq]))
    clean = [p for p in pun if not p["jump"] and not p["insw"]]
    res["presses_no_fall_grounded"] = {"n": len(pun), "with_jump_chord": sum(p["jump"] for p in pun),
                                       "inside_a_swing": sum(1 for p in pun if p["insw"] and not p["jump"]),
                                       "clean_n": len(clean),
                                       "clean_mp_low": sum(1 for p in clean if p["mp"] is not None and p["mp"] < cost),
                                       "clean_nearest_front": sorted(round(p["near"]) for p in clean if p["near"] is not None),
                                       "clean_reaction_lags": [p["rq"] for p in clean]}
    # the old tool's window: reactions with 2+ casts 0.05-0.9 s before them
    comp_old = 0
    for tr, mid, s, kd in reac:
        k0 = bisect.bisect_left(ct, tr - 0.9)
        k1 = bisect.bisect_right(ct, tr - 0.05)
        comp_old += (k1 - k0) >= 2
    res["reactions"]["two_casts_in_0.05_0.9_window"] = comp_old

    # ------------------------------------------------------------ 5. movement against the target
    head = collections.Counter()
    dbef, daft = [], []
    for c in tgt:
        if c["kind"] not in ("moving jump", "jump in place", "turn in chord", "start"):
            continue
        ij = cp.at(c["tj"])
        k = ij
        while k < n and T[k] <= c["tj"] + 0.25 and place[k] != cp.AIR:
            k += 1
        land = k
        while land < n and place[land] in (cp.AIR, -1) and T[land] < T[k] + 2.0:
            land += 1
        if land >= n or np.isnan(me[ij, 0]) or np.isnan(me[min(land, n - 1), 0]):
            continue
        fdx = me[land, 0] - me[ij, 0]
        mid = c["tg"]["id"]
        side = 1 if (c["mobs"][mid][2] - c["mx"]) > 0 else -1
        h = "straight up" if abs(fdx) < 20 else "toward" if fdx * side > 0 else "away"
        head[(c["kind"], h)] += 1
        m0 = next((m for m in mobs[ij] if m[0] == mid), None)
        m1 = next((m for m in mobs[land] if m[0] == mid), None)
        if m0 is not None and m1 is not None and c["kind"] == "moving jump":
            dbef.append(abs(m0[2] - me[ij, 0]))
            daft.append(abs(m1[2] - me[land, 0]))
    res["heading"] = {f"{a}|{b}": v for (a, b), v in sorted(head.items())}
    res["moving_jump_target_dist"] = {"before": pct(dbef), "after": pct(daft),
                                      "change": pct([b - a for a, b in zip(dbef, daft)])}
    nplat = []
    for c in ok:
        ds = [abs(m[2] - c["mx"]) for m in c["mobs"].values() if m[5] in LIVE and m[4] == c["gnode"]]
        nplat.append(min(ds) if ds else None)
    res["nearest_on_our_platform"] = pct(nplat, (0, 5, 10, 50, 90))
    res["nearest_on_our_platform_none"] = sum(1 for x in nplat if x is None)

    # ------------------------------------------------------------ 6. side
    sd = collections.Counter()
    for c in ok:
        inb = [(m[2] - c["mx"], m) for m in c["mobs"].values() if m[5] in LIVE and 0 < abs(m[2] - c["mx"]) <= R
               and band[0] <= m[3] - c["gy"] <= band[1]]
        if not inb:
            continue
        sd["cases"] += 1
        nearest = 1 if min(inb, key=lambda z: abs(z[0]))[0] > 0 else -1
        cnt = {s: sum(1 for dx, _ in inb if dx * s > 0) for s in (1, -1)}
        f0 = facing(c["t"] - 0.3)
        keep = f0 if f0 and cnt[f0] > 0 else nearest
        both = cnt[1] > 0 and cnt[-1] > 0
        sd["nearest"] += c["f"] == nearest
        sd["keep"] += c["f"] == keep
        if both:
            sd["both"] += 1
            sd["both_nearest"] += c["f"] == nearest
            sd["both_keep"] += c["f"] == keep
        if c["tg"]:
            sd["with_target"] += 1
            sd["target_in_front"] += int(c["tg"]["dx"] > 0)
    res["side"] = dict(sd)

    # ------------------------------------------------------------ 7. readiness
    grid = np.arange(T[0], T[-1], 0.1)
    ctimes = [c["t"] for c in casts]
    waits, rns, rs, tot = [], 0, 0, 0
    armed = None
    for t in grid:
        i = cp.at(t)
        if np.isnan(me[i, 0]):
            armed = None
            continue
        tot += 1
        mx = me[i, 0]
        gy = floor_y(i)[0]
        f = facing(t)
        k = bisect.bisect_right(ctimes, t) - 1
        insw = k >= 0 and t - ctimes[k] < swing(ctimes[k])
        inb = [m[2] - mx for m in mobs[i] if m[5] in LIVE and 0 < abs(m[2] - mx) <= R and band[0] <= m[3] - gy <= band[1]]
        front = f and any(dx * f > 0 for dx in inb)
        if inb:
            if insw:
                rs += 1
            else:
                rns += 1
        if front and not insw:
            if armed is None:
                armed = t
        else:
            if armed is not None and insw and ctimes[k] >= armed - 0.1:
                waits.append(ctimes[k] - armed)
            armed = None
    res["ready_wait"] = pct(waits, (10, 50, 70, 90))
    res["box_no_swing_share"] = round(rns / max(tot, 1), 3)
    res["box_in_swing_share"] = round(rs / max(tot, 1), 3)
    res["swing_s"] = [round(swing(T[0] + 1e9), 3), round(0.80 * (10 + tier0) / 16, 3)]

    # ------------------------------------------------------------ 8. EXP
    steps = []
    for i in range(1, n):
        a, b = cp.exp[i - 1], cp.exp[i]
        if a is not None and b is not None and b > a:
            steps.append((T[i], b - a))
    tot_exp = sum(d for _, d in steps)
    ek = collections.Counter()
    expmap = {v["exp"]: v["name"] for v in KIND.values()}
    for _, d in steps:
        ek[expmap.get(d, f"other {d}")] += 1
    res["exp"] = {"steps": len(steps), "steps_a_min": round(len(steps) / dur * 60, 2), "exp_an_hour": round(tot_exp / dur * 3600),
                  "casts_a_step": round(len(casts) / max(len(steps), 1), 3), "casts_a_min": round(len(casts) / dur * 60, 2),
                  "by_size": dict(ek.most_common(10)), "dying_reactions_by_kind": dict(collections.Counter(
                      KIND.get(kd, {}).get("name", kd) for _, _, s, kd in reac if s == "dying"))}
    print("exp", res["exp"])
    # map context: platform lengths of the floors we shot from
    lens = []
    for c in ok:
        p = cp.g.platforms.get(c["gnode"])
        if p is not None:
            lens.append(float(p.right - p.left))
    res["floor_len_at_cast"] = pct(lens)
    res["_casts"] = [dict(t=round(c["t"], 3), kind=c["kind"], how=c["how"], ok=c["ok"],
                          near=None if not c["ok"] or c["near_front"] is None else round(c["near_front"], 1),
                          need=c["need"], tg=None if not c["tg"] else dict(dx=round(c["tg"]["dx"], 1), st=c["tg"]["st"],
                                                                             lag=round(c["tg"]["lag"], 3), kind=c["tg"]["kind"],
                                                                             dyg=round(c["tg"]["dyg"]), dy=round(c["tg"]["dy"]),
                                                                             id=c["tg"]["id"]),
                          air=bool(c["ok"] and abs(c["my"] - c["gy"]) > 3), up=None if not c["ok"] else round(c["gy"] - c["my"]))
                     for c in casts]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    pictures(name, res, R)
    return res


def pictures(name, res, R):
    import cv2
    # histogram of the target's dx (25 px bins) and the delay scatter
    H, Wd = 300, 640
    img = np.full((H * 2 + 40, Wd, 3), 255, np.uint8)
    h = res["reach"]["hist25"]
    if h:
        mx = max(h.values())
        for k, v in h.items():
            x0 = int(40 + (int(k) + 100) * (Wd - 60) / 650)
            cv2.rectangle(img, (x0, H - 20 - int(v / mx * (H - 60))), (x0 + 7, H - 20), (180, 120, 40), -1)
        xr = int(40 + (R + 100) * (Wd - 60) / 650)
        cv2.line(img, (xr, 20), (xr, H - 20), (0, 0, 200), 1)
        x0 = int(40 + 100 * (Wd - 60) / 650)
        cv2.line(img, (x0, 20), (x0, H - 20), (0, 0, 0), 1)
    cv2.putText(img, f"{name}: target dx in front (-100..550 px, 25 px bins); red = R {R:.0f}", (10, 14),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
    oy = H + 40
    for dx, lag, st in res["_scatter"]:
        x = int(40 + (dx + 100) * (Wd - 60) / 650)
        y = int(oy + H - 20 - lag / 1.3 * (H - 40))
        cv2.circle(img, (x, y), 2, (200, 60, 0) if st == "hit" else (0, 0, 200), -1)
    for st, col in (("hit", (200, 60, 0)), ("dying", (0, 0, 200))):
        f = res["reaction_fit"][st]
        pts = [(int(40 + (d + 100) * (Wd - 60) / 650), int(oy + H - 20 - (f["a"] + f["b"] * d) / 1.3 * (H - 40))) for d in (0, 500)]
        cv2.line(img, pts[0], pts[1], col, 1)
    cv2.putText(img, "delay press->reaction (0..1.3 s) vs dx; blue hit, red dying", (10, oy - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
    cv2.imwrite(str(OUT / f"{name}_reach.png"), img)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("names", nargs="+")
    a = ap.parse_args()
    names = list(CAPS) if a.names == ["all"] else a.names
    for nm in names:
        run(nm)


if __name__ == "__main__":
    main()
