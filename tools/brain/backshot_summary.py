"""PLAN-utility step 2a: the numbers of backshot_measure.py's per-cast rows (step2a/backshot.json), for the report.

    python tools/brain/backshot_summary.py     -> prints; F:/dev/maple-corpus/work/utility-plan/step2a/summary.json

Groups: BK = the user's capture made for the move; OTHER = every stretch of the plan together (REF1-8, JJ2-1..3,
M1-M3). Every number: n, min, p10, median, p90, max.
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backshot_measure import OUT, stats  # noqa: E402

d = json.loads((OUT / "backshot.json").read_text(encoding="utf-8"))
rows = d["casts"]
res = {}


def grp(name, sel):
    rs = [r for r in rows if sel(r)]
    back_all = [r for r in rs if r.get("back_motion")]          # THE definition: a backward flight, no knockback
    back = [r for r in back_all if "B_down" in r["km"]]          # ... with a B key down at the jump key-down (timings)
    fwd = [r for r in rs if r.get("keys") == "FWD" and r.get("motion") == "fwd"]
    g = {"n_casts": len(rs), "n_back": len(back_all), "n_back_with_B_at_jump": len(back), "n_fwd_moving": len(fwd),
         "back_keys": dict(collections.Counter(r["keys"] for r in back_all)),
         "back_kind7": dict(collections.Counter(r["kind7"] for r in back_all)),
         "KB_and_back_with_knockback": sum(1 for r in rs if r.get("keys") == "KB" and r.get("motion") == "back" and r.get("hp_fall")),
         "v_pre_back": stats([r.get("v_pre") for r in back_all], 0),
         "KB_A_down_by_motion": {m: stats([r["km"]["A_down"] for r in rs if r.get("keys") == "KB" and r.get("motion") == m])
                                 for m in ("back", "place", "fwd")},
         "KB_B_down_by_motion": {m: stats([r["km"]["B_down"] for r in rs if r.get("keys") == "KB" and r.get("motion") == m])
                                 for m in ("back", "place", "fwd")}}
    back_t = back
    back = back_all
    g["hop_back_px"] = stats([-r["along"] for r in back], 1)
    g["hop_fwd_px"] = stats([r["along"] for r in fwd], 1)
    g["flight_s_back"] = stats([r["landing"] - r["takeoff"] for r in back])
    g["flight_s_fwd"] = stats([r["landing"] - r["takeoff"] for r in fwd])
    km = collections.defaultdict(list)
    for r in back_t:
        k = r["km"]
        for f in ("B_down", "A_down", "B_up", "att_down", "A_up", "jump_up", "att_up", "overlap"):
            if k.get(f) is not None:
                km[f].append(k[f])
        if k.get("B_up") is not None:
            km["B_hold"].append(k["B_up"] - k["B_down"])
        if k.get("A_up") is not None:
            km["A_hold"].append(k["A_up"] - k["A_down"])
            km["A_up_minus_att_down"].append(k["A_up"] - k["att_down"])
        km["jump_hold"].append(k["jump_up"])
        if k.get("att_up") is not None:
            km["att_hold"].append(k["att_up"] - k["att_down"])
        km["att_minus_A_down"].append(k["att_down"] - k["A_down"])
    g["timings"] = {f: stats(v) for f, v in km.items()}
    g["order"] = dict(collections.Counter(
        " ".join(x for _, x in sorted([(r["km"]["B_down"], "Bv"), (0.0, "Jv"), (r["km"]["A_down"], "Av"),
                                       (r["km"].get("B_up") if r["km"].get("B_up") is not None else 9, "B^"),
                                       (r["km"]["att_down"], "Sv")])) for r in back_t).most_common(6))
    g["B_fresh_lt_0.3s"] = sum(1 for r in back_t if r["km"]["B_down"] > -0.3)
    g["overlap_both_down"] = sum(1 for r in back_t if r["km"].get("overlap", -1) > 0)
    # the situation
    g["front_n"] = dict(collections.Counter(min(len(r.get("front", [])), 3) for r in back if "front" in r))
    g["front_nearest"] = stats([r["front"][0] for r in back if r.get("front")], 0)
    g["behind_n"] = dict(collections.Counter(min(len(r.get("behind", [])), 3) for r in back if "behind" in r))
    g["both_sides"] = sum(1 for r in back if r.get("front") and r.get("behind"))
    g["near100_any"] = sum(1 for r in back if r.get("near100"))
    g["near100_nearest"] = stats([r["near100"][0] for r in back if r.get("near100")], 0)
    g["hp_share"] = stats([r.get("hp_share") for r in back])
    g["prev_kind"] = dict(collections.Counter(("BACK" if r.get("prev_back") else r.get("prev_kind7")) for r in back))
    g["prev_gap"] = stats([r.get("prev_gap") for r in back])
    g["room_behind"] = stats([r.get("room_behind") for r in back], 0)
    g["room_lt_hop"] = sum(1 for r in back if r.get("room_behind") is not None and r["room_behind"] < r["hop"])
    g["reacted"] = sum(1 for r in back if r.get("reacted_dx") is not None)
    g["reacted_dx"] = stats([r.get("reacted_dx") for r in back], 0)
    g["tgt_before"] = stats([r.get("tgt_before") for r in back], 0)
    g["tgt_after"] = stats([r.get("tgt_after") for r in back], 0)
    g["tgt_gain"] = stats([r["tgt_after"] - r["tgt_before"] for r in back
                           if r.get("tgt_after") is not None and r.get("tgt_before") is not None], 0)
    g["land_place"] = dict(collections.Counter(r.get("land_place") for r in back))
    # what the Motor's cut draws
    c = [r["cut"] or {} for r in back]
    g["cut"] = {"kind": dict(collections.Counter(x.get("kind") for x in c)),
                "walk": dict(collections.Counter(x.get("walk") for x in c)),
                "moving": dict(collections.Counter(x.get("moving") for x in c)),
                "side_is_A": sum(1 for x, r in zip(c, back) if x.get("side") == r["km"]["A_key"]),
                "lead": stats([x.get("lead") for x in c]), "tgap": stats([x.get("tgap") for x in c]),
                "has_tgap": sum(1 for x in c if "tgap" in x), "wup": stats([x.get("wup") for x in c]),
                "has_wup": sum(1 for x in c if "wup" in x)}
    res[name] = g
    print(f"\n===== {name}: casts {len(rs)}, backward {len(back)}, forward moving {len(fwd)}")
    for k, v in g.items():
        print(f"  {k}: {v}")


grp("BK", lambda r: r["name"] == "BK")
grp("OTHER", lambda r: r["name"] != "BK")
# the cases that do not fit: KB without a backward flight, a backward flight without KB keys
odd = [r for r in rows if "tj" in r and ((r.get("keys") == "KB") != bool(r.get("back_motion")))]
res["odd"] = [{k: r.get(k) for k in ("stretch", "t", "tj", "keys", "motion", "along", "v_pre", "hp_fall", "km", "kind7", "front", "behind")}
              for r in odd]
print("\n===== cases that do not fit (KB keys xor a backward flight):", len(odd))
print(collections.Counter(f"{r['keys']}/{r.get('motion')}{'/knock' if r.get('hp_fall') else ''}" for r in odd))
(OUT / "summary.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
