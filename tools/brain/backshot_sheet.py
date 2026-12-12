"""PLAN-utility step 2a: THE PICTURE SHEET of the backward moving jump-shot - 12 cases of backshot_measure.py's
definition (a backward flight, no knockback): 8 spread over the user's capture for the move (BK), 4 from the plan's
stretches. Each row: four crops of the capture's video (frames.jsonl's t nearest to the moment, key log clock) - at
the jump key-down, the attack key-down, 0.2 s after it, and the landing frame (the tracker's first stand frame) -
our feet marked green, the mob shot at (its reaction, else the nearest in the box in front) red; under the row the
keys from 0.4 s before the jump key-down to 0.45 s after it (L / R walk, J jump, S attack; v down, ^ up).

    python tools/brain/backshot_sheet.py   -> F:/dev/maple-corpus/work/utility-plan/step2a/backshot_sheet.png
"""
import bisect
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "perc"))
from backshot_measure import OUT  # noqa: E402
from capload import Cap  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402
import frames as fr  # noqa: E402

TW, TH = 760, 250          # a tile: the crop around our feet and the mob shot at, 1:1
d = json.loads((OUT / "backshot.json").read_text(encoding="utf-8"))
back = [r for r in d["casts"] if r.get("back_motion")]
bk = [r for r in back if r["name"] == "BK"]
pick = [bk[int(round(k * (len(bk) - 1) / 7))] for k in range(8)]
for st in ("JJ2-3", "REF5", "JJ2-2", "M3"):
    c = [r for r in back if r.get("stretch") == st and r.get("tgt_id") is not None]
    if c:
        pick.append(c[len(c) // 2])
caps, vids = {}, {}
rows_img = []
for r in pick:
    cp = caps.get(r["cap"]) or caps.setdefault(r["cap"], Cap(r["cap"]))
    if r["cap"] not in vids:
        vids[r["cap"]] = fr.Video(stay_dir(r["cap"])[0])
    v = vids[r["cap"]]
    tj, ta = r["tj"], r["t"]
    print(r["stretch"], r["keys"], r.get("tgt_id"))
    moments = [("jump key-down", tj), ("attack key-down", ta), ("attack +0.2 s", ta + 0.2), ("landing", r["landing"])]
    tiles = []
    for lab, t in moments:
        vi = max(0, min(len(v.t) - 1, bisect.bisect_left(v.t, t)))
        if vi > 0 and abs(v.t[vi - 1] - t) < abs(v.t[vi] - t):
            vi -= 1
        img = v.frame(vi)
        i = cp.at(v.t[vi])
        tile = np.full((TH, TW, 3), 40, np.uint8)
        if img is not None and not np.isnan(cp.me[i, 0]) and not np.isnan(cp.cam[i, 0]):
            sx, sy = cp.me[i, 0] - cp.cam[i, 0], cp.me[i, 1] - cp.cam[i, 1]
            m = next((m for m in cp.mobs[i] if m[0] == r.get("tgt_id")), None)
            cx = sx if m is None else (sx + m[2] - cp.cam[i, 0]) / 2       # between us and the mob shot at
            cx = min(max(cx, sx - TW / 2 + 40), sx + TW / 2 - 40)
            x0, y0 = int(cx - TW / 2), int(sy - TH * 0.7)
            H, W = img.shape[:2]
            a0, b0 = max(0, x0), max(0, y0)
            a1, b1 = min(W, x0 + TW), min(H, y0 + TH)
            if a1 > a0 and b1 > b0:
                tile[b0 - y0:b1 - y0, a0 - x0:a1 - x0] = img[b0:b1, a0:a1]
            cv2.circle(tile, (int(sx - x0), int(sy - y0)), 6, (0, 255, 0), 2)
            if m is not None:
                mx, my = m[2] - cp.cam[i, 0] - x0, m[3] - cp.cam[i, 1] - y0
                if 0 <= mx < TW and 0 <= my < TH:
                    cv2.circle(tile, (int(mx), int(my)), 9, (0, 0, 255), 2)
                else:
                    cv2.putText(tile, f"mob {'->' if mx >= TW else '<-'} {abs(m[2] - cp.me[i, 0]):.0f}px", (5, TH - 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
        cv2.rectangle(tile, (0, 0), (TW, 16), (255, 255, 255), -1)
        cv2.putText(tile, f"{lab} {v.t[vi] - tj:+.3f} s  frame {v.n[vi]}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                    (0, 0, 0), 1)
        tiles.append(tile)
    strip = np.hstack([np.pad(t, ((0, 0), (0, 4), (0, 0)), constant_values=255) for t in tiles])
    names = {"left": "L", "right": "R", cp.profile.roles()["jump"]: "J", cp.profile.roles()["attack"]: "S"}
    ev = [f"{e['t'] - tj:+.3f}{names[e['key']]}{'v' if e['down'] else '^'}" for e in cp.keys
          if e["key"] in names and tj - 0.4 <= e["t"] <= tj + 0.45]
    head = np.full((44, strip.shape[1], 3), 255, np.uint8)
    side = "right" if r["f"] == 1 else "left"
    cv2.putText(head, f"{r['stretch']} {r['cap']} t {tj:.2f}: shot {side}, flew {-r['along']:.0f} px the other way; "
                      f"mob shot at {r.get('tgt_before')} -> {r.get('tgt_after')} px; readers: cut jump_shot side A, "
                      f"meas.7 '{r['kind7']}', open loop {r['row']}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1)
    cv2.putText(head, "keys (s from J down): " + " ".join(ev), (4, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (120, 0, 0), 1)
    rows_img += [head, strip, np.full((8, strip.shape[1], 3), 255, np.uint8)]
    print(r["stretch"], round(tj, 2))
sheet = np.vstack(rows_img)
p = OUT / "backshot_sheet.png"
cv2.imwrite(str(p), sheet)
print(p, sheet.shape)
