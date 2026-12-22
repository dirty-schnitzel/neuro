"""Movement plan, measurement B: which map coordinates the guide's capacity formula (docs/meowdb.md section 2) means -
footholds with the walls, footholds without the walls, or the VR bounds - checked against the six solo capacities the
page lists, then computed for our maps.

    python tools/brain/mv_b_capacity.py
"""
import json
import math
from pathlib import Path

A = Path(__file__).resolve().parents[2] / "assets" / "mcw" / "maps"
PAGE = {"Sleepy Dungeon IV": 18, "Dangerous Croko I": 29, "Henesys Hunting Ground I": 18, "Henesys Hunting Ground II": 15,
        "Construction Site North of Kerning City": 17, "Ant Tunnel III": 26}
OURS = ("Line 1 <Area 1>", "Ant Tunnel IV", "Perion Street Corner", "The Murky Swamp II")


def cap(l, r, t, b, rate):
    w, h = max(800, r - l - 40), max(600, b - t + 330 - 450)
    return max(1, min(40, math.floor(w * h * rate / 128000 + 1e-6))), w, h


def forms(m):
    F = list(m["footholds"].values())
    fl = [f for f in F if f["x1"] != f["x2"]]
    out = {}
    for name, S in (("footholds, walls too", F), ("footholds, no walls", fl)):
        if S:
            x = [f[k] for f in S for k in ("x1", "x2")]
            y = [f[k] for f in S for k in ("y1", "y2")]
            out[name] = cap(min(x), max(x), min(y), max(y), m["mobRate"])
    v = m.get("vrBounds")
    if v:
        out["VR bounds"] = cap(v["left"], v["right"], v["top"], v["bottom"], m["mobRate"])
    return out


if __name__ == "__main__":
    for f in A.glob("*/map.json"):
        m = json.loads(f.read_text(encoding="utf-8"))
        if m["name"] in PAGE or m["name"] in OURS:
            print(m["id"], m["name"], f"rate {m['mobRate']:.2f} points {len(m['mobs'])} page says {PAGE.get(m['name'], '-')}")
            for k, v in forms(m).items():
                print(f"     {k:22s} capacity {v[0]:3d}   (W {v[1]:.0f}, H - 450 = {v[2]:.0f})")
