"""The prototype with the game window on an even and on an odd desktop column, on simulated frames of a capture, frame by
frame against the exact replay: fit, HUD numbers, slots, meters, our tag, camera.

    python tools/perc/card/parity.py CAP EXACT_DIR SELF_TAG.npy [--every 20] [--x0 263,276]"""
import argparse
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardperc  # noqa: E402
import frames as rec  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("cap")
ap.add_argument("exact")
ap.add_argument("tag")
ap.add_argument("--every", type=int, default=20)
ap.add_argument("--x0", default="263,276")
a = ap.parse_args()
R = [r for p in sorted(Path(a.exact).glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes())][::a.every]
c = rec.clip(a.cap)
for x0 in map(int, a.x0.split(",")):
    per = cardperc.build(c.map_id, x0, np.load(a.tag))
    ct, bad = Counter(), []
    for r in R:
        if r["C"]:                                   # frames a second apart: the camera starts at the true place +- 3 px
            per.scene_cam.C, per.scene_cam.step = (r["C"][0] + 3, r["C"][1] - 2), (0, 0)
        o = per.observe(per.card.sim(rec.read(c.run, r["frame"])).cpu().numpy(), r["t"])
        f, g = per.facts, r["facts"]
        ct["camera " + ("same" if o.scene_cam == r["C"] else "OTHER")] += 1
        for k, v in (("hp", f.hp), ("mp", f.mp), ("exp_points", f.exp_points)):
            w = g[k]
            s = "same" if v == w or (v is not None and w is not None and v != w and tuple(np.atleast_1d(v)) == tuple(np.atleast_1d(w))) else "unread" if v is None else "extra" if w is None else "WRONG"
            ct[f"{k} {s}"] += 1
            if s == "WRONG":
                bad.append((r["n"], k, v, w))
        for k, w in (g["slots"] or {}).items():
            v = f.slots.get(k)
            ct["slot " + ("same" if (v is None) == (w is None) and (v is None or list(v) == list(w)) else "unread" if v is None else "WRONG")] += 1
        ct["tag " + ("same" if (f.tag is None) == (g["tag"] is None) and (f.tag is None or max(abs(f.tag[0] - g["tag"][0]), abs(f.tag[1] - g["tag"][1])) <= 1) else "unread" if f.tag is None else "OTHER")] += 1
        used = set()
        for m in g["fit"] or []:
            j = next((i for i, q in enumerate(f.fit or []) if i not in used and q["type"] == m["type"] and abs(q["feet"][0] - m["feet"][0]) <= 3 and abs(q["feet"][1] - m["feet"][1]) <= 3), None)
            ct["mob " + ("missed" if j is None else "found")] += 1
            used.add(j)
        ct["mob extra"] += len(f.fit or []) - len(used - {None})
        for m in g["meters"] or []:
            q = next((q for q in f.meters or [] if abs(q[0] - m[0]) <= 1 and abs(q[1] - m[1]) <= 1), None)
            ct["meter " + ("missed" if q is None else "same" if q[2] == m[2] else "fill differs")] += 1
    print(f"x0 {x0}: {len(R)} frames", dict(sorted(ct.items())), bad[:5], flush=True)
