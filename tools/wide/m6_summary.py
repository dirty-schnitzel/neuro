"""PLAN-wide-view measurement 6: the tables A-E from m6_view.py's per-capture JSON, + m6_summary.json and a PNG of the
targets' screen places at the approach's start (m6_targets.png).

    python tools/wide/m6_summary.py
"""
import collections
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m6_lib import CAPS, OUT, VIEWS, pct  # noqa: E402

V19 = [v for v in VIEWS if v != "1366"]


def share(cnt, n):
    return {k: [v, round(v / n, 3)] for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])} if n else {}


def summ(d):
    s = {"cap": d["cap"], "minutes": d["minutes"], "casts": d["casts"], "targeted_casts": d["targeted_casts"],
         "visits": d["visits"], "D": d["D"], "C_frames": d["C_frames"], "map_spawns": d["map_spawns"],
         "farmed_spawns": d["farmed_spawns"], "farmed_nodes": len(d["farmed_nodes"]), "floor_nodes": d["floor_nodes"]}
    # ---------------- A
    A_all = d["A"]
    A = [r for r in A_all if not r["handover"]]
    a = {"switches": len(A_all), "handover_excluded": len(A_all) - len(A), "n": len(A),
         "no_move": sum(r["no_move"] for r in A), "clipped_at_prev_cast": sum(r["clipped"] for r in A),
         "lead_s": pct([r["lead_s"] for r in A], 2),
         "m2_class": share(collections.Counter(r["m2_class"] for r in A), len(A))}
    for tag in ("m1", "m2"):
        rr = [r[tag] for r in A if "dx" in r[tag]]
        a[tag] = {"held_with_place": len(rr), "dx": pct([x["dx"] for x in rr]), "abs_dx": pct([abs(x["dx"]) for x in rr]),
                  "dy": pct([x["dy"] for x in rr]), "sx": pct([x["sx"] for x in rr]), "sy": pct([x["sy"] for x in rr]),
                  "edge": pct([x["edge"] for x in rr]),
                  "same_node": sum(1 for x in rr if x["same_node"]),
                  "seen_for_s": pct([r[tag]["seen_for_s"] for r in A], 2),
                  "seen_before": sum(1 for r in A if r[tag]["seen_before"])}
    # C on A: the targets not seen (or outside the view) at m2
    un = [r for r in A if r["m2_class"] in ("not yet seen", "seen, not held at m2", "remembered, outside view")]
    ca = {"n": len(un), "spawned_after_m2": sum(1 for r in un if "spawned_after_m2_s" in r.get("c_est", {})),
          "no_estimate": sum(1 for r in un if "est_x" not in r.get("c_est", {}))}
    est = [r for r in un if "est_x" in r.get("c_est", {}) and "spawned_after_m2_s" not in r["c_est"]]
    ca["estimated"] = len(est)
    ca["est_gap_s"] = pct([r["c_est"].get("est_gap_s") for r in est], 2)
    for v in VIEWS:
        ca["in_" + v] = sum(1 for r in est if r["c_est"].get("in_" + v))
    ca["est_screen_x"] = pct([r["c_est"]["est_sx"] for r in est])
    ca["est_screen_y"] = pct([r["c_est"]["est_sy"] for r in est])
    a["C_unseen"] = ca
    # near the edge at m2: inside a 1920 view with a margin over 100 px?
    s["A"] = a
    # ---------------- E
    mv = [r for r in A if not r["no_move"]]
    e = {"n_moving": len(mv)}
    near = [r for r in mv if "edge" in r["m2"] and 0 <= r["m2"]["edge"] <= 100]
    inside = [r for r in mv if "edge" in r["m2"] and r["m2"]["edge"] > 100]
    unseen = [r for r in mv if "edge" not in r["m2"] or r["m2"]["edge"] < 0]
    e["near_edge_le100"] = len(near)
    e["well_inside_gt100"] = len(inside)
    e["unseen_or_outside"] = len(unseen)
    e["near_abs_dx"] = pct([abs(r["m2"]["dx"]) for r in near])
    e["near_dy"] = pct([r["m2"]["dy"] for r in near])
    e["near_dist"] = pct([float(np.hypot(r["m2"]["dx"], r["m2"]["dy"])) for r in near])
    far = sorted(near, key=lambda r: -float(np.hypot(r["m2"]["dx"], r["m2"]["dy"])))[:3]
    e["farthest_near_edge"] = [{"t1": r["t1"], "t2": r["t2"], "dx": r["m2"]["dx"], "dy": r["m2"]["dy"],
                                "sx": r["m2"]["sx"], "sy": r["m2"]["sy"]} for r in far]
    allseen = [r for r in mv if "edge" in r["m2"] and r["m2"]["edge"] >= 0]
    e["seen_abs_dx_all"] = pct([abs(r["m2"]["dx"]) for r in allseen])
    # the same with m2 not clipped (a real approach start)
    nc = [r for r in mv if not r["clipped"]]
    e["unclipped"] = {"n": len(nc), "class": share(collections.Counter(r["m2_class"] for r in nc), len(nc))}
    # which edge
    e["near_edge_side"] = dict(collections.Counter(
        min((("left", r["m2"]["sx"]), ("right", 1366 - r["m2"]["sx"]), ("top", r["m2"]["sy"]),
             ("bottom", 700 - r["m2"]["sy"])), key=lambda kv: kv[1])[0] for r in near))
    s["E"] = e
    # ---------------- B
    B_all = d["B"]
    B = [r for r in B_all if not r["knockback"] and not r["nokey"] and r["dec"] is not None]
    b = {"walk_offs": len(B_all), "knockback": sum(r["knockback"] for r in B_all),
         "nokey": sum(r["nokey"] and not r["knockback"] for r in B_all), "n": len(B),
         "dec_to_leave_s": pct([r["t_leave"] - r["t_dec"] for r in B], 2),
         "lastcast_to_dec_s": pct([r["t_dec"] - r["t_lastcast"] for r in B if r["t_lastcast"] is not None], 2),
         "class_at_dec": share(collections.Counter(r["class"] for r in B), len(B))}
    cl2 = collections.Counter()
    for r in B:
        c = r["cast"]
        if c is None:
            cl2["no cast on the old node"] += 1
        elif c["share_1366"] >= 0.99:
            cl2["full, mob seen" if c["mobs_seen"] else "full, no mob seen"] += 1
        elif c["share_1366"] > 0:
            cl2["partly"] += 1
        else:
            cl2["out of view"] += 1
    b["class_at_lastcast"] = share(cl2, len(B))
    b["dest_share_1366"] = pct([r["dec"]["share_1366"] for r in B], 3)
    b["dest_mobs_seen"] = pct([r["dec"]["mobs_seen"] for r in B], 0)
    b["dest_spawns_in_1366_of_total"] = [sum(r["dec"]["spawns_1366"] for r in B), sum(r["dest_spawns"] for r in B)]
    b["near_edge"] = pct([r["dec"].get("near_edge") for r in B])
    fr = [r for r in B if r["first"] is not None]
    b["first_cast"] = {"n": len(fr), "no_targeted_cast_in_dest_visit": len(B) - len(fr),
                       "on_dest": sum(r["first"]["on_dest"] for r in fr),
                       "seen_at_dec": sum(r["first"]["seen_at_dec"] for r in fr),
                       "walk_into_empty_screen": sum(not r["first"]["seen_at_dec"] for r in fr),
                       "first_seen_after_dec_s": pct([r["first"]["first_seen_after_dec_s"] for r in fr], 2)}
    emp = [r for r in fr if not r["first"]["seen_at_dec"]]
    b["first_cast"]["empty_spawned_after_dec"] = sum(1 for r in emp if r["first"].get("spawned_after_dec_s") is not None)
    for v in VIEWS:
        b["first_cast"]["empty_est_in_" + v] = sum(1 for r in emp if r["first"].get("est_in_" + v)
                                                   and r["first"].get("spawned_after_dec_s") is None)
    # C on B: the partly / out-of-view ones
    po = [r for r in B if r["class"] in ("partly", "out of view")]
    cb = {"n": len(po)}
    for v in VIEWS:
        cb["full_" + v] = sum(1 for r in po if r["dec"]["share_" + v] >= 0.99)
        cb["half_" + v] = sum(1 for r in po if r["dec"]["share_" + v] >= 0.5)
        cb["all_spawns_" + v] = sum(1 for r in po if r["dec"]["spawns_" + v] == r["dest_spawns"])
        cb["share_" + v] = pct([r["dec"]["share_" + v] for r in po], 3)
    for v in V19:
        cb["mobs_held_" + v] = sum(r["dec"]["mobs_" + v] for r in po)
    cb["mobs_held_1366"] = sum(r["dec"]["mobs_seen"] for r in po)
    # all B: spawns of the destination in view, per view
    for v in VIEWS:
        cb["all_B_spawns_in_" + v] = sum(r["dec"]["spawns_" + v] for r in B)
    b["C"] = cb
    s["B"] = b
    return s


def picture(data):
    W, H = 980, 640
    panels = []
    for name, d in data.items():
        A = [r for r in d["A"] if not r["handover"] and not r["no_move"]]
        img = np.full((H, W, 3), 255, np.uint8)
        sc = 0.40
        ox, oy = 125, 215
        def P(x, y):
            return int(ox + x * sc), int(oy + y * sc)
        cv2.rectangle(img, P(0, 0), P(1366, 700), (0, 0, 0), 2)
        cv2.rectangle(img, P(-277, -156), P(1643, 856), (0, 140, 0), 1)
        cv2.rectangle(img, P(-277, -312), P(1643, 700), (200, 120, 0), 1)
        cv2.rectangle(img, P(-277, 0), P(1643, 1012), (0, 0, 200), 1)
        for r in A:
            m2 = r["m2"]
            if "sx" in m2:
                col = (0, 0, 0) if m2["edge"] > 100 else (0, 0, 255)
                cv2.circle(img, P(m2["sx"], m2["sy"]), 3, col, -1)
            elif "c_est" in r and "est_sx" in r["c_est"]:
                cv2.drawMarker(img, P(r["c_est"]["est_sx"], r["c_est"]["est_sy"]), (255, 0, 255), cv2.MARKER_CROSS, 7, 1)
        cv2.putText(img, f"{name}: target at approach start (moment 2), n {len(A)}", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
        cv2.putText(img, "black box 1366x700; green 1920 split; blue 1920 up; red 1920 down", (10, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (60, 60, 60), 1)
        cv2.putText(img, "dot red: within 100 px of edge; magenta x: unseen, first-seen place", (10, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (60, 60, 60), 1)
        panels.append(img)
    while len(panels) % 2:
        panels.append(np.full((H, W, 3), 255, np.uint8))
    rows = [np.hstack(panels[i:i + 2]) for i in range(0, len(panels), 2)]
    cv2.imwrite(str(OUT / "m6_targets.png"), np.vstack(rows))


def main():
    data = {nm: json.loads((OUT / f"{nm}.json").read_text(encoding="utf-8")) for nm in CAPS if (OUT / f"{nm}.json").exists()}
    out = {nm: summ(d) for nm, d in data.items()}
    (OUT / "m6_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    picture(data)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
