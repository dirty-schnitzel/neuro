"""PLAN-card-perception (rewrite), the damage measurement: where in a capture is the fighting? Per 10 s of the
capture's kept replay (`track`): frames with an HP meter, mobs the fit found (mean), frames with a damage cue.

    python tools/hw/card_damage_pick.py CAP [--win 90]

Prints the best window of WIN seconds by meter frames (the HP meter shows on a mob we hit).
"""
import argparse, json, pickle, sys
from pathlib import Path
import numpy as np
W = Path(r"F:\dev\maple-corpus\work")
ap = argparse.ArgumentParser(); ap.add_argument("cap"); ap.add_argument("--win", type=float, default=90)
a = ap.parse_args()
d = W / a.cap / "track"
m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
print("meta self_tag:", m.get("self_tag"), "frames", m["frames"], "t", m["t"])
bins = {}
for k in range(m["chunks"]):
    for r in pickle.loads((d / f"rows_{k:03d}.pkl").read_bytes()):
        b = int(r["t"] // 10)
        x = bins.setdefault(b, [0, 0, 0, 0])
        f = r["facts"]
        x[0] += 1; x[1] += bool(f.get("meters")); x[2] += len(f.get("fit") or []); x[3] += len(f.get("drops") or [])
ks = sorted(bins)
for b in ks:
    n, mt, ft, dr = bins[b]
    print(f"{b*10:5d}s  frames {n:4d} meter {mt:4d} fit/frame {ft/n:5.2f} drops/frame {dr/n:4.2f}")
nw = int(a.win // 10)
best = max(ks[:len(ks) - nw + 1], key=lambda b: sum(bins.get(b + i, [0, 0])[1] for i in range(nw)))
print("best window by meter frames:", best * 10, "-", best * 10 + a.win)
