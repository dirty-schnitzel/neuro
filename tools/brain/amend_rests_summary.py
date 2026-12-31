"""Plans' amendment, measurement RESTS: the report's tables from amend_rests.py's rests_<NAME>.json files.

    python tools/brain/amend_rests_summary.py      -> prints; writes <OUT>/summary.json
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_rests import OUT, pct  # noqa: E402

NAMES = ("REF", "JJ2", "M1", "M2", "M3", "SP")


def kind_of(r):
    if r.get("edge"):
        return r["edge"]
    menu = [k for k in r.get("menu_in", []) if k not in ("ctrl", "lwin")]
    if r["len"] > 100 and r.get("where") == "?":
        return "name tag hidden (c)"
    if any(k in menu for k in ("s", "k")) and len(menu) >= 4:
        return "menus (level-up points)"
    if "enter" in menu:
        return "chat / menu"
    if len(r.get("pots_in", [])) >= 3:
        return "potion burst"
    return r.get("where", "?")


def main():
    out = {}
    for nm in NAMES:
        p = OUT / f"rests_{nm}.json"
        if not p.exists():
            continue
        j = json.loads(p.read_text(encoding="utf-8"))
        rs = j["rests"]
        mins = j["dur_s"] / 60
        for r in rs:
            r["kind"] = kind_of(r)
        play = [r for r in rs if not r.get("edge")]
        L = [r["len"] for r in play]
        o = {"dur_min": round(mins, 1), "n_all": len(rs), "n_no_edges": len(play),
             "per_10min": round(len(play) / mins * 10, 2), "length": pct(L, 1),
             "bins": {f"{a}-{b}": sum(1 for x in L if a <= x < b) for a, b in ((2, 5), (5, 10), (10, 30), (30, 100),
                                                                               (100, 1000))},
             "kinds": dict(collections.Counter(r["kind"] for r in play)),
             "seconds_by_kind": {k: round(sum(r["len"] for r in play if r["kind"] == k), 1)
                                 for k in set(r["kind"] for r in play)},
             "hp_lost": sum(1 for r in play if r.get("hp_lost", 0) > 0),
             "mobs400": sum(1 for r in play if r.get("n400", 0) > 0),
             "end_keys": dict(collections.Counter(r["end_key"] for r in play)),
             "end_hp_fell": sum(1 for r in play if r.get("end_hp_fell")),
             "end_mob_came": sum(1 for r in play if r.get("end_mob_came")),
             "since_cast": pct([r.get("since_cast") for r in play], 1),
             "hp_s": pct([r.get("hp_s") for r in play], 2), "mp_s": pct([r.get("mp_s") for r in play], 2),
             "rope_ge5": [(r["t"], r["len"], r["node"], r.get("mp_s"), r.get("mp_s_end"), r.get("hp_s"), r.get("hp_s_end"),
                           r.get("n400"), r.get("near"), r.get("end_key"), r.get("buff_near"))
                          for r in play if r["len"] >= 5],
             "buff_after_end_10s": sum(1 for r in play if any(r["len"] <= x <= r["len"] + 10 for x, _ in r.get("buff_near", []))),
             "pots_in_rest": sum(len(r.get("pots_in", [])) for r in play)}
        for lo in (5, 15):
            sel = [r for r in play if r["len"] >= lo]
            o[f"ge{lo}_n"] = len(sel)
            o[f"ge{lo}_buff_after"] = sum(1 for r in sel if any(r["len"] - 0.5 <= x <= r["len"] + 10
                                                                  for x, _ in r.get("buff_near", [])))
        o["pauses"] = j["pauses_0.5_2"]
        o["strict"] = j["strict_no_key"]
        o["shares"] = j["shares"]
        o["visits"] = j.get("visits")
        o["rope"] = j.get("rope")
        o["potions"] = j.get("potions")
        if "buff_recasts" in j:
            br = j["buff_recasts"]
            o["buff_recasts"] = {}
            for k in ("1", "2"):
                rr = [x for x in br if x["key"] == k]
                lull = [x for x in rr if x["casts_2s_before"] == 0 and x["casts_2s_after"] == 0]
                o["buff_recasts"][k] = {"n": len(rr), "since": pct([x["since"] for x in rr], 1),
                                        "since_list": sorted(x["since"] for x in rr),
                                        "in_lull": len(lull), "casting_both_sides": sum(1 for x in rr if x["casts_2s_before"] and x["casts_2s_after"]),
                                        "casting_before_only": sum(1 for x in rr if x["casts_2s_before"] and not x["casts_2s_after"]),
                                        "casting_after_only": sum(1 for x in rr if not x["casts_2s_before"] and x["casts_2s_after"]),
                                        "mobs_in_reach": pct([x["n_reach"] for x in rr], 0),
                                        "with_mob_in_reach": sum(1 for x in rr if x["n_reach"] > 0),
                                        "place": dict(collections.Counter(x["place"] for x in rr)),
                                        "over_100s": sum(1 for x in rr if x["since"] > 100)}
        out[nm] = o
        print(f"\n===== {nm}")
        print(json.dumps(o, default=str))
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
