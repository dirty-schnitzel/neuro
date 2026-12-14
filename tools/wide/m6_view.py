"""PLAN-wide-view measurement 6: what the user's 1366 x 768 view held when they chose a new target or left a platform,
and what a 1920 x 1080 view would have held (geometry only). Kept replays only: no GPU, nothing pressed.

    python tools/wide/m6_view.py NAME [NAME ...]     NAME: JJ2 REF M1 M2 M3 (or all)
    -> F:/dev/maple-corpus/work/wide-view-plan/m6/<NAME>.json (every decision a row) ; m6_summary.py joins them

Definitions (m6_lib.py for the views and the loader):
  cast, target   amend_shot.py's `_casts` (utility-build; the reaction matched by the star's flight line)
  switch (A)     a cast with a target whose target id differs from the previous cast-with-a-target's; moment 1 = the
                 cast's key-down. `handover` flags a likely tracker id change of ONE mob: the old id is never seen
                 dying / dead within 1 s of the switch and the new id was first held within 1.0 s after the old id's
                 last frame, within 60 px of it.
  moving         a frame where left, right or jump is held, or our place is air or rope
  approach (A2)  from moment 1 back: the run of moving frames (gaps under 0.25 s bridged) that reaches to within
                 0.25 s of the cast; its first frame = moment 2, but not earlier than the previous targeted cast
                 (then `clipped`) and not more than 10 s back. No moving frame in the 0.25 s before the cast: moment 2
                 = moment 1 (`no_move`).
  visit (B)      proto_where.py's: consecutive standing frames on one floor node, 1 s or more; air / rope frames
                 between do not end it. A walk-off = a visit followed by a visit to another node. Leave = the old
                 visit's last standing frame. Decision (key) = the first frame of the unbroken run (gaps < 0.25 s)
                 of held movement keys (left, right, jump, up, down) that reaches the leave, at most 10 s back.
                 Knock-back = an HP fall within 0.5 s before the first non-standing frame after the leave; `nokey` =
                 no movement key held in the 0.3 s before that frame (a fall or a knock-back): both kept as rows,
                 excluded from the shares.
  dest in view   the share of the destination node's length (points every 4 px on its footholds) inside a view.
"""
import bisect
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m6_lib  # noqa: E402
from m6_lib import (CAPS, HELD, OUT, SEEN, VIEWS, edge_dist, inside, load, node_points, pct)  # noqa: E402

GAP = 0.25
BACK = 10.0
FRAME_STEP = 6           # over all frames (C): every 6th frame = 10 a second


def run(name):
    t0 = time.time()
    cp, casts, shot = load(name)
    T, me, cam, place, node, mobs = cp.T, cp.me, cp.cam, cp.place, cp.node, cp.mobs
    n = cp.n
    g = cp.g
    m6_lib.BOUNDS.clear()
    m6_lib.BOUNDS.update(g.bounds)
    STAND, AIR, ROPE = cp.STAND, cp.AIR, cp.ROPE
    print(f"== {name} {CAPS[name]} frames {n} casts {len(casts)} kept {cp.kept} ({time.time() - t0:.0f} s)")

    def held_arr(keys):
        a = np.zeros(n, bool)
        for k in keys:
            for d, u in cp.pr.get(k, []):
                u = u if u is not None else d + 0.1
                a[np.searchsorted(T, d):np.searchsorted(T, u, "right")] = True
        return a
    mv_keys = held_arr(("left", "right", "shift"))
    moving = mv_keys | (place == AIR) | (place == ROPE)
    anykey = held_arr(("left", "right", "shift", "up", "down"))

    def at(t):
        return cp.at(t)

    def feet(i):
        for k in range(0, 20):
            for j in (i - k, i + k):
                if 0 <= j < n and not np.isnan(me[j, 0]):
                    return me[j]
        return me[i]

    def stand_node(i):
        k = i
        while k > 0 and place[k] != STAND and T[i] - T[k] < 5:
            k -= 1
        return int(node[k]) if place[k] == STAND else None

    def mob_at(i, mid):
        for m in mobs[i]:
            if m[0] == mid:
                return m
        return None

    # first seen / first held / last held per mob id; death events; spawns
    first_seen, first_held, last_held, last_pos, first_pos = {}, {}, {}, {}, {}
    for i in range(n):
        for m in mobs[i]:
            mid = m[0]
            if mid not in first_held:
                first_held[mid] = i
                first_pos[mid] = (m[2], m[3])
            if m[5] in SEEN and mid not in first_seen:
                first_seen[mid] = i
            last_held[mid] = i
            last_pos[mid] = (m[2], m[3])
    died = {}
    spawned = {}
    for e in cp.events:
        if e.get("ev") == "mob_died":
            died.setdefault(e["id"], e["t"])
        elif e.get("ev") == "spawn_seen":
            spawned.setdefault(e["id"], e["t"])
    ever_dying = set()
    for i in range(0, n):
        for m in mobs[i]:
            if m[5] == "dying":
                ever_dying.add(m[0])

    tc = [c for c in casts if c.get("ok") and c.get("tg")]
    cast_t = [c["t"] for c in casts if c.get("ok")]

    # ------------------------------------------------------------------ A. target switches
    rows_a = []
    prev = None
    for c in tc:
        tid = c["tg"]["id"]
        if prev is None or prev["tg"]["id"] == tid:
            prev = c
            continue
        old = prev["tg"]["id"]
        t1 = c["t"]
        i1 = at(t1)
        # handover check
        lh = last_held.get(old)
        handover = False
        if lh is not None and old not in ever_dying and old not in died and tid in first_held:
            fh = first_held[tid]
            if 0 <= T[fh] - T[lh] <= 1.0:
                lp, fp = last_pos[old], first_pos[tid]
                handover = abs(lp[0] - fp[0]) <= 60 and abs(lp[1] - fp[1]) <= 60
        # moment 2
        j = i1
        k = i1
        while k >= 0 and T[i1] - T[k] <= GAP and not moving[k]:
            k -= 1
        no_move = not (k >= 0 and T[i1] - T[k] <= GAP)
        clipped = False
        if no_move:
            i2 = i1
        else:
            j = k
            last_mv = k
            while j > 0 and T[i1] - T[j - 1] <= BACK:
                if T[j - 1] <= prev["t"]:
                    clipped = True
                    break
                j -= 1
                if moving[j]:
                    last_mv = j
                elif T[last_mv] - T[j] > GAP:
                    break
            i2 = at(prev["t"]) if clipped else last_mv
        t2 = float(T[i2])
        row = {"t1": round(t1, 3), "t2": round(t2, 3), "lead_s": round(t1 - t2, 3), "old": old, "new": tid,
               "kind": c["kind"], "no_move": no_move, "clipped": clipped, "handover": handover}
        for tag, i in (("m1", i1), ("m2", i2)):
            f = feet(i)
            m = mob_at(i, tid)
            cm = cam[i]
            r = {"state": m[5] if m else None}
            if m is not None and not np.isnan(f[0]) and not np.isnan(cm[0]):
                r.update(dx=round(m[2] - f[0], 1), dy=round(m[3] - f[1], 1), sx=round(m[2] - cm[0], 1),
                         sy=round(m[3] - cm[1], 1), edge=round(edge_dist(m[2], m[3], cm), 1),
                         mob_node=None if m[4] is None else int(m[4]), our_node=stand_node(i))
                r["same_node"] = r["mob_node"] is not None and r["mob_node"] == r["our_node"]
                for v in VIEWS:
                    r["in_" + v] = bool(inside(m[2], m[3], cm, v))
            fs = first_seen.get(tid)
            r["seen_before"] = fs is not None and fs <= i
            r["seen_for_s"] = round(float(T[i] - T[fs]), 2) if r["seen_before"] else None
            row[tag] = r
        # moment 2 class
        r2 = row["m2"]
        if not r2["seen_before"]:
            cls = "not yet seen"
        elif "edge" not in r2:
            cls = "seen, not held at m2"
        elif r2["edge"] < 0:
            cls = "remembered, outside view"
        elif r2["edge"] <= 50:
            cls = "edge 0-50"
        elif r2["edge"] <= 100:
            cls = "edge 50-100"
        elif r2["edge"] <= 200:
            cls = "edge 100-200"
        else:
            cls = "inside >200"
        row["m2_class"] = cls
        # C for unseen targets at m2: where it was (estimated by its first held place) and would 1920 have held it
        if cls in ("not yet seen", "seen, not held at m2", "remembered, outside view"):
            sp = spawned.get(tid)
            fh = first_held.get(tid)
            est = {}
            if sp is not None and sp > t2 + 0.05:
                est["spawned_after_m2_s"] = round(sp - t2, 2)
            if fh is not None:
                fx, fy = first_pos[tid] if cls == "not yet seen" else last_pos_before(mobs, tid, i2)
                cm = cam[i2]
                est.update(est_x=fx, est_y=fy, est_gap_s=round(float(T[fh] - t2), 2) if cls == "not yet seen" else None,
                           est_sx=round(fx - cm[0], 1), est_sy=round(fy - cm[1], 1))
                for v in VIEWS:
                    est["in_" + v] = bool(inside(fx, fy, cm, v))
            row["c_est"] = est
        rows_a.append(row)
        prev = c

    # ------------------------------------------------------------------ B. walk-offs
    vis = []
    for i in range(n):
        if place[i] != STAND:
            continue
        nd = int(node[i])
        if vis and vis[-1][0] == nd:
            vis[-1][2] = i
        else:
            vis.append([nd, i, i])
    vis = [v for v in vis if T[v[2]] - T[v[1]] >= 1.0]
    farmed = sorted({v[0] for v in vis})
    pts = node_points(g)
    sp_node = g.spawn_node
    hp = cp.hp
    rows_b = []
    for v0, v1 in zip(vis, vis[1:]):
        if v0[0] == v1[0]:
            continue
        il = v0[2]
        ia = il + 1
        while ia < n and place[ia] == STAND and int(node[ia]) == v0[0]:
            ia += 1
        ia = min(ia, n - 1)
        # knock-back / no key
        h0 = next((hp[k] for k in range(at(T[ia] - 0.5), ia + 1) if hp[k] is not None), None)
        hfall = any(hp[k] is not None and h0 is not None and hp[k] < h0 for k in range(at(T[ia] - 0.5), ia + 1))
        nokey = not anykey[at(T[ia] - 0.3):ia + 1].any()
        # decision by the keys
        k = ia
        while k > 0 and not anykey[k] and T[ia] - T[k] <= GAP:
            k -= 1
        if anykey[k]:
            last = k
            j = k
            while j > 0 and T[ia] - T[j - 1] <= BACK:
                j -= 1
                if anykey[j]:
                    last = j
                elif T[last] - T[j] > GAP:
                    break
            idec = last
        else:
            idec = il
        lc = bisect.bisect_right(cast_t, T[ia]) - 1
        icast = None
        while lc >= 0 and cast_t[lc] >= T[v0[1]] - 0.5:
            ii = at(cast_t[lc])
            if stand_node(ii) == v0[0]:
                icast = ii
                break
            lc -= 1
        dest = v1[0]
        row = {"node0": v0[0], "node1": dest, "t_leave": round(float(T[il]), 3), "t_dec": round(float(T[idec]), 3),
               "t_lastcast": round(float(T[icast]), 3) if icast is not None else None,
               "knockback": bool(hfall), "nokey": bool(nokey), "visit1_s": round(float(T[v1[2]] - T[v1[1]]), 2),
               "dest_len": round(float(np.sum(np.hypot(*np.diff(pts[dest], axis=0).T))), 0) if dest in pts else None}
        P = pts.get(dest)
        spx, spy = g.spawn_x[sp_node == dest], g.spawn_y[sp_node == dest]
        row["dest_spawns"] = int(len(spx))
        for tag, i in (("dec", idec), ("cast", icast)):
            if i is None or np.isnan(cam[i, 0]):
                row[tag] = None
                continue
            cm = cam[i]
            f = feet(i)
            r = {}
            for v in VIEWS:
                r["share_" + v] = round(float(inside(P[:, 0], P[:, 1], cm, v).mean()), 3) if P is not None else None
                r["spawns_" + v] = int(inside(spx, spy, cm, v).sum())
            ms = [m for m in mobs[i] if m[5] in ("live", "hit", "tentative") and m[4] is not None and int(m[4]) == dest]
            r["mobs_seen"] = len(ms)
            ms_any = [m for m in mobs[i] if m[5] in HELD and m[4] is not None and int(m[4]) == dest]
            r["mobs_held"] = len(ms_any)
            for v in list(VIEWS)[1:]:
                r["mobs_" + v] = sum(1 for m in ms_any if inside(m[2], m[3], cm, v))
            if ms and not np.isnan(f[0]):
                mm = min(ms, key=lambda m: np.hypot(m[2] - f[0], m[3] - f[1]))
                r.update(near_dx=round(mm[2] - f[0], 1), near_dy=round(mm[3] - f[1], 1),
                         near_sx=round(mm[2] - cm[0], 1), near_sy=round(mm[3] - cm[1], 1),
                         near_edge=round(edge_dist(mm[2], mm[3], cm), 1))
            row[tag] = r
        # the first targeted cast after the leave, during the destination visit
        fc = next((c for c in tc if T[il] < c["t"] <= T[v1[2]]), None)
        if fc is None:
            row["first"] = None
        else:
            tid = fc["tg"]["id"]
            ic = at(fc["t"])
            m = mob_at(ic, tid)
            fs = first_seen.get(tid)
            d = row["dec"]
            r = {"t": fc["t"], "id": tid, "node": None if m is None or m[4] is None else int(m[4]),
                 "seen_at_dec": fs is not None and fs <= idec,
                 "first_seen_after_dec_s": round(float(T[fs] - T[idec]), 2) if fs is not None and fs > idec else None}
            r["on_dest"] = r["node"] == dest
            md = mob_at(idec, tid)
            r["state_at_dec"] = md[5] if md else None
            if md is not None:
                r["in_1366_at_dec"] = bool(inside(md[2], md[3], cam[idec], "1366"))
            if not r["seen_at_dec"] and fs is not None:
                fx, fy = first_pos[tid]
                sp = spawned.get(tid)
                r["spawned_after_dec_s"] = round(sp - float(T[idec]), 2) if sp is not None and sp > T[idec] + 0.05 else None
                for v in VIEWS:
                    r["est_in_" + v] = bool(inside(fx, fy, cam[idec], v))
            row["first"] = r
        sh = d["share_1366"] if (d := row["dec"]) else None
        if sh is None:
            cls = "unknown"
        elif sh >= 0.99:
            cls = "full, mob seen" if d["mobs_seen"] else "full, no mob seen"
        elif sh > 0:
            cls = "partly"
        else:
            cls = "out of view"
        row["class"] = cls
        rows_b.append(row)

    # ------------------------------------------------------------------ C. over all frames
    far_mask = np.isin(sp_node, farmed)
    node_ids = [nd for nd in pts]
    allp = np.concatenate([pts[nd] for nd in node_ids])
    owner = np.concatenate([np.full(len(pts[nd]), k) for k, nd in enumerate(node_ids)])
    cnt = np.bincount(owner)
    fr = {v: {"spawn_share": [], "farmed_spawn_share": [], "nodes_half": [], "farmed_nodes_half": []} for v in VIEWS}
    farmed_k = np.array([nd in farmed for nd in node_ids])
    for i in range(0, n, FRAME_STEP):
        cm = cam[i]
        if np.isnan(cm[0]):
            continue
        for v in VIEWS:
            ins = inside(g.spawn_x, g.spawn_y, cm, v)
            fr[v]["spawn_share"].append(ins.mean() if len(ins) else np.nan)
            fr[v]["farmed_spawn_share"].append(ins[far_mask].mean() if far_mask.any() else np.nan)
            ip = inside(allp[:, 0], allp[:, 1], cm, v)
            half = np.bincount(owner, weights=ip, minlength=len(cnt)) / cnt >= 0.5
            fr[v]["nodes_half"].append(int(half.sum()))
            fr[v]["farmed_nodes_half"].append(int((half & farmed_k).sum()))
    c_frames = {v: {k: pct(x, 3) for k, x in d.items()} for v, d in fr.items()}

    # ------------------------------------------------------------------ D. map size, camera range, clamping
    b = g.bounds
    xs = np.concatenate([g.seg_x1, g.seg_x2])
    ys = np.concatenate([g.seg_y1, g.seg_y2])
    ok = ~np.isnan(cam[:, 0])
    cx, cy = cam[ok, 0], cam[ok, 1]
    D = {"map": cp.stay["map"], "name": g.name, "vrBounds": b,
         "width": b.get("right", 0) - b.get("left", 0), "height": b.get("bottom", 0) - b.get("top", 0),
         "footholds_x": [float(xs.min()), float(xs.max())], "footholds_y": [float(ys.min()), float(ys.max())],
         "cam_x": [float(cx.min()), float(cx.max())], "cam_y": [float(cy.min()), float(cy.max())],
         "cam_x_range": float(cx.max() - cx.min()), "cam_y_range": float(cy.max() - cy.min()),
         "frames": int(ok.sum()),
         "at_left": round(float(np.mean(cx <= b["left"] + 1)), 4), "at_right": round(float(np.mean(cx + 1366 >= b["right"] - 1)), 4),
         "at_top": round(float(np.mean(cy <= b["top"] + 1)), 4),
         "at_bottom_768": round(float(np.mean(cy + 768 >= b["bottom"] - 1)), 4),
         "at_bottom_700": round(float(np.mean(cy + 700 >= b["bottom"] - 1)), 4),
         "cam_x_min_count_share": round(float(np.mean(cx <= cx.min() + 1)), 4),
         "cam_x_max_count_share": round(float(np.mean(cx >= cx.max() - 1)), 4),
         "cam_y_min_count_share": round(float(np.mean(cy <= cy.min() + 1)), 4),
         "cam_y_max_count_share": round(float(np.mean(cy >= cy.max() - 1)), 4),
         "our_screen_x": pct((me[ok, 0] - cx).tolist()), "our_screen_y": pct((me[ok, 1] - cy).tolist())}
    D["clamped_x"] = round(float(np.mean((cx <= b["left"] + 1) | (cx + 1366 >= b["right"] - 1))), 4)
    D["clamped_y_768"] = round(float(np.mean((cy <= b["top"] + 1) | (cy + 768 >= b["bottom"] - 1))), 4)

    res = {"name": name, "cap": CAPS[name], "kept": cp.kept, "frames": n, "minutes": round(float(T[-1] - T[0]) / 60, 2),
           "casts": len(casts), "targeted_casts": len(tc), "visits": len(vis), "farmed_nodes": farmed,
           "farmed_spawns": int(far_mask.sum()), "map_spawns": int(len(g.spawn_x)), "floor_nodes": len(pts),
           "D": D, "C_frames": c_frames, "A": rows_a, "B": rows_b}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)),
                                      encoding="utf-8")
    print(f"   switches {len(rows_a)} walk-offs {len(rows_b)} ({time.time() - t0:.0f} s)")


def last_pos_before(mobs, tid, i):
    for k in range(i, -1, -1):
        for m in mobs[k]:
            if m[0] == tid:
                return m[2], m[3]
    return np.nan, np.nan


if __name__ == "__main__":
    names = list(CAPS) if sys.argv[1:] == ["all"] else sys.argv[1:]
    for nm in names:
        run(nm)
