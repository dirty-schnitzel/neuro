"""Amendment, the shot - follow-up tables from amend_shot.py's per-cast rows (<NAME>.json `_casts`, same definitions):
  1  the kind of shot by the target's mob kind, by that kind's casts-a-kill median, first cast at a target vs later
  2  the held attack key hold by hold (start, during, end, next key) + the separate-press stretches on multi-cast mobs
  3  the opening cast (no cast in the 1.5 s before) by what happened in the 1.5 s before: we approached / stood /
     the target approached; for an approach, when the target first came inside R and the seconds to the cast

    python tools/brain/amend_shot_more.py NAME [NAME ...]   -> shot/<NAME>_more.json (+ printed tables)
Target of a cast: the mob whose reaction was given to it; with no reaction, the nearest live mob in the box in front.
"""
import bisect
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_shot import CAPS, OUT, pct  # noqa: E402
from capload import Cap, LIVE  # noqa: E402

GROUP = ["moving jump", "jump in place", "ground", "held"]


def kinds_share(cs):
    c = collections.Counter(x["kind"] if x["kind"] in GROUP else "other" for x in cs)
    n = sum(c.values())
    return {"n": n, **{k: round(c[k] / n, 3) for k in GROUP + ["other"] if n}}


def run(name):
    d = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    cp = Cap(CAPS[name][0])
    R, band = d["R"], d["band"]
    T, me, mobs, place, node = cp.T, cp.me, cp.mobs, cp.place, cp.node
    from capload import ROOT
    mj = json.loads((ROOT / "assets" / "mcw" / "maps" / str(d["map"]) / "map.json").read_text(encoding="utf-8"))
    KN = {i: json.loads((ROOT / "assets" / "mcw" / "mobs" / str(i) / "mob.json").read_text(encoding="utf-8")).get("name")
          for i in sorted({int(x["id"]) for x in mj.get("mobs") or []})}
    ckill = {nm: v["filled"].get("p50") for nm, v in d["casts_a_kill"].items()}
    W = cp.walk_presses()
    wt = [w[0] for w in W]

    def facing(t):
        j = bisect.bisect_right(wt, t) - 1
        return (1 if W[j][2] == "right" else -1) if j >= 0 else 0

    def floor(i):
        k = i
        while k > 0 and T[i] - T[k] < 1.0 and place[k] != cp.STAND:
            k -= 1
        if place[k] == cp.STAND and not np.isnan(me[k, 1]):
            return me[k, 1], int(node[k])
        return me[i, 1], int(node[i])

    def walking(t):
        return any(t0 <= t and (t1 is None or t1 >= t) for t0, t1, _ in W)

    def front_box(i, f):
        if np.isnan(me[i, 0]) or not f:
            return []
        gy, _ = floor(i)
        out = [((m[2] - me[i, 0]) * f, m) for m in mobs[i] if m[5] in LIVE
               and 0 < (m[2] - me[i, 0]) * f <= R and band[0] <= m[3] - gy <= band[1]]
        return sorted(out, key=lambda z: z[0])

    def mob_at(i, mid):
        return next((m for m in mobs[i] if m[0] == mid), None)

    # dying times per mob id
    dead, prev = {}, {}
    for i in range(cp.n):
        for m in mobs[i]:
            if m[5] == "dying" and prev.get(m[0]) != "dying" and m[0] not in dead:
                dead[m[0]] = T[i]
            prev[m[0]] = m[5]

    # ------------------------------------------------------------ targets
    casts = [c for c in d["_casts"]]
    added = 0
    for c in casts:
        c["tid"] = c["tkind"] = None
        if not c["ok"]:
            continue
        i = cp.at(c["t"])
        if c["tg"]:
            c["tid"], c["tkind"], c["tdx"] = c["tg"]["id"], KN.get(c["tg"]["kind"], str(c["tg"]["kind"])), c["tg"]["dx"]
        else:
            fb = front_box(i, facing(c["t"]))
            if fb:
                c["tid"], c["tkind"], c["tdx"] = fb[0][1][0], KN.get(fb[0][1][1], str(fb[0][1][1])), fb[0][0]
                added += 1
    res = {"name": name, "R": R, "rows_added_by_nearest_in_box": added,
           "rows_with_target": sum(1 for c in casts if c["tid"] is not None), "rows_ok": sum(1 for c in casts if c["ok"])}

    # ------------------------------------------------------------ 1. kind of shot by mob kind
    tc = [c for c in casts if c["tid"] is not None]
    seen = set()
    for c in tc:
        c["first"] = c["tid"] not in seen
        seen.add(c["tid"])
    by_kind = collections.defaultdict(list)
    for c in tc:
        by_kind[c["tkind"]].append(c)
    res["by_mob_kind"] = {k: {"casts_a_kill_p50": ckill.get(k), "all": kinds_share(v),
                              "first": kinds_share([c for c in v if c["first"]]),
                              "later": kinds_share([c for c in v if not c["first"]])} for k, v in by_kind.items()}

    def grp(k):
        p = ckill.get(k)
        return "?" if p is None else "1" if p <= 1 else "2-3" if p <= 3 else "4+"
    by_g = collections.defaultdict(list)
    for c in tc:
        by_g[grp(c["tkind"])].append(c)
    res["by_kill_group"] = {g: {"all": kinds_share(v), "first": kinds_share([c for c in v if c["first"]]),
                                "later": kinds_share([c for c in v if not c["first"]])} for g, v in sorted(by_g.items())}

    # ------------------------------------------------------------ 2. holds
    A = sorted(cp.pr.get("space", []))
    holds = []
    ct = [c["t"] for c in casts]
    keys_after = [e for e in cp.keys if e["down"] and e["key"] != "space"]
    kt = [e["t"] for e in keys_after]
    for t0, t1 in A:
        if t1 is None or t1 - t0 < 0.5:
            continue
        hc = [c for c in casts if t0 - 0.02 <= c["t"] <= t1 + 0.05]
        if len(hc) < 2:
            continue
        i0, i1 = cp.at(t0), cp.at(t1)
        f0 = facing(t0)
        fb0 = front_box(i0, f0)
        tgt = next((c for c in hc if c["tid"] is not None), None)
        pl = place[i0]
        st = "air" if pl == cp.AIR else "rope" if pl == cp.ROPE else "stand" if pl == cp.STAND else "unknown"
        # during: kills, the nearest live mob in front on our platform
        kill_ids = {c["tid"] for c in hc if c["tid"] is not None and c["tid"] in dead and t0 <= dead[c["tid"]] <= t1 + 1.2}
        mind = None
        for i in range(i0, i1 + 1, 3):
            if np.isnan(me[i, 0]):
                continue
            f = facing(T[i])
            _, nd = floor(i)
            ds = [(m[2] - me[i, 0]) * f for m in mobs[i] if m[5] in LIVE and m[4] == nd and (m[2] - me[i, 0]) * f > 0]
            if ds:
                mind = min(ds) if mind is None else min(mind, min(ds))
        # the end
        last = hc[-1]
        f1 = facing(t1)
        fb1 = front_box(i1, f1)
        lt = last["tid"]
        if lt is not None and lt in dead and last["t"] <= dead[lt] <= t1 + 0.3:
            how = "last target died"
        elif not fb1:
            how = "no live mob left in the box in front"
        else:
            how = "mob(s) still in the box"
        k = bisect.bisect_right(kt, t1)
        nxt = (keys_after[k]["key"], round(kt[k] - t1, 3)) if k < len(kt) else (None, None)
        # nearest live mob on our platform, any side, at the release
        near_rel = None
        if not np.isnan(me[i1, 0]):
            _, nd = floor(i1)
            ds = [abs(m[2] - me[i1, 0]) for m in mobs[i1] if m[5] in LIVE and m[4] == nd]
            near_rel = min(ds) if ds else None
        holds.append(dict(t0=round(t0, 2), len=round(t1 - t0, 2), casts=len(hc), kills=len(kill_ids),
                          tkind=tgt["tkind"] if tgt else None, tdx=tgt["tdx"] if tgt else None,
                          n_front=len(fb0), place=st, walk=walking(t0), min_front_platform=mind, end=how,
                          front_at_release=fb1[0][0] if fb1 else None, near_platform_at_release=near_rel,
                          next_key=nxt[0], next_dt=nxt[1]))
    res["holds"] = holds
    hs = holds
    res["holds_summary"] = {
        "n": len(hs), "casts": pct([h["casts"] for h in hs], (10, 50, 90)), "kills": dict(collections.Counter(h["kills"] for h in hs)),
        "start_tdx_px": pct([h["tdx"] for h in hs]), "start_tdx_R": pct([h["tdx"] / R for h in hs if h["tdx"]]),
        "start_kind": dict(collections.Counter(h["tkind"] for h in hs)), "start_n_front": dict(collections.Counter(h["n_front"] for h in hs)),
        "start_place": dict(collections.Counter(h["place"] for h in hs)), "start_walk_held": sum(h["walk"] for h in hs),
        "min_front_platform": pct([h["min_front_platform"] for h in hs], (0, 10, 50, 90)),
        "end": dict(collections.Counter(h["end"] for h in hs)),
        "front_at_release_when_mobs_left": pct([h["front_at_release"] for h in hs if h["end"] == "mob(s) still in the box"], (0, 10, 50, 90)),
        "near_platform_at_release": pct([h["near_platform_at_release"] for h in hs], (0, 10, 50, 90)),
        "next_key": dict(collections.Counter(h["next_key"] for h in hs)),
        "next_dt": pct([h["next_dt"] for h in hs if h["next_dt"] is not None], (10, 50, 90))}

    # separate-press stretches on a multi-cast target: all its casts presses, 2+ casts
    by_t = collections.defaultdict(list)
    for c in tc:
        by_t[c["tid"]].append(c)
    stretches = {"held": [], "presses": []}
    for tid, cs in by_t.items():
        if len(cs) < 2:
            continue
        typ = "held" if any(c["how"] == "held" for c in cs) else "presses"
        c0 = cs[0]
        i0 = cp.at(c0["t"])
        fb = front_box(i0, facing(c0["t"]))
        pl = place[i0]
        stretches[typ].append(dict(tdx=c0["tdx"], n_front=len(fb), walk1s=any(t0 <= c0["t"] and (t1 is None or t1 >= c0["t"] - 1) for t0, t1, _ in W),
                                   air=pl == cp.AIR, kind0=c0["kind"], n=len(cs), tkind=c0["tkind"]))
    res["multi_cast_stretches"] = {typ: {"n": len(v), "start_tdx_px": pct([s["tdx"] for s in v]),
                                         "start_tdx_R": pct([s["tdx"] / R for s in v]),
                                         "start_n_front": dict(sorted(collections.Counter(min(s["n_front"], 3) for s in v).items())),
                                         "walk_in_1s_before": sum(s["walk1s"] for s in v), "air_at_start": sum(s["air"] for s in v),
                                         "first_kind": dict(collections.Counter(s["kind0"] for s in v)),
                                         "casts": pct([s["n"] for s in v], (10, 50, 90)),
                                         "mob_kind": dict(collections.Counter(s["tkind"] for s in v))}
                                   for typ, v in stretches.items()}

    # ------------------------------------------------------------ 3. opening casts
    op = []
    for k, c in enumerate(casts):
        if not c["ok"] or c["tid"] is None or (k > 0 and c["t"] - casts[k - 1]["t"] < 1.5):
            continue
        i1, i0 = cp.at(c["t"]), cp.at(c["t"] - 1.5)
        m1, m0 = mob_at(i1, c["tid"]), mob_at(i0, c["tid"])
        if m1 is None or np.isnan(me[i0, 0]) or np.isnan(me[i1, 0]):
            cls = "unknown"
        else:
            side = 1 if m1[2] > me[i1, 0] else -1
            we = (me[i1, 0] - me[i0, 0]) * side
            they = None if m0 is None else (m0[2] - m1[2]) * side
            if we >= 40:
                cls = "a: we approached"
            elif they is not None and they >= 40:
                cls = "c: target approached"
            elif they is None:
                cls = "b: stood / moved less (target unseen 1.5 s before)"
            else:
                cls = "b: stood / moved less"
        row = dict(cls=cls, tdx=c["tdx"], kind=c["kind"])
        if cls.startswith("a"):
            # back from the cast: the first moment the target was inside R (|dx| <= R, in the band) - scan up to 8 s
            j = i1
            first = None
            while j > 0 and T[i1] - T[j] <= 8.0:
                m = mob_at(j, c["tid"])
                if m is None or np.isnan(me[j, 0]):
                    break
                gy, _ = floor(j)
                if abs(m[2] - me[j, 0]) <= R and band[0] <= m[3] - gy <= band[1]:
                    first = j
                    j -= 1
                else:
                    break
            if first is not None:
                m = mob_at(first, c["tid"])
                row["inside_R_dist"] = abs(m[2] - me[first, 0])
                row["inside_R_to_cast"] = T[i1] - T[first]
                row["inside_R_cut"] = (j > 0 and T[i1] - T[j] > 8.0) or mob_at(j, c["tid"]) is None or np.isnan(me[j, 0])
        op.append(row)
    oc = collections.defaultdict(list)
    for r in op:
        oc[r["cls"]].append(r)
    res["opening"] = {cls: {"n": len(v), "tdx_px": pct([r["tdx"] for r in v]), "tdx_R": pct([r["tdx"] / R for r in v]),
                            "kinds": kinds_share(v)} for cls, v in sorted(oc.items())}
    a = [r for r in op if r["cls"].startswith("a") and "inside_R_to_cast" in r]
    res["opening_a_inside_R"] = {"n": len(a), "entered_seen": sum(1 for r in a if not r["inside_R_cut"]),
                                 "dist_at_first_inside": pct([r["inside_R_dist"] for r in a if not r["inside_R_cut"]]),
                                 "s_to_cast_entered_seen": pct([r["inside_R_to_cast"] for r in a if not r["inside_R_cut"]], (10, 50, 90)),
                                 "s_to_cast_lower_bound_cut": pct([r["inside_R_to_cast"] for r in a if r["inside_R_cut"]], (10, 50, 90))}
    (OUT / f"{name}_more.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "holds"}, default=str))


if __name__ == "__main__":
    for nm in sys.argv[1:]:
        run(nm)
