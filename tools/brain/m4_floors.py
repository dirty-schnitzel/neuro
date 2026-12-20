"""Where motor-check's list fits: every level stretch >= 400 px of a map's floors, and whether `motor_check._settle`
would accept it (PLAN-motor M4 amendment lookup, 2026-12-19; reads assets/mcw only, nothing pressed).

    .venv\\Scripts\\python tools\\brain\\m4_floors.py [MAPID ...]     (default: 10001011 10001070 10001060 10004040)

Method: the map's graph (track/graph.Graph, edges off): a node = a chain of footholds; the level stretches of a node =
`motor_check.level_stretches` (5 px samples, runs of one height to 0.5 px) - the very function the live check uses.
The list's room, from `_settle` with the config MotorCheck defaults and walk 150 px/s, hop 85 px (air_s 0.563 gives 84.5):
far = max(walk*(3*1.08+0.1), drift + most) = 568.5 px to the first side, near = far - least = 238.5 px to the other;
a stretch (lo, hi) FITS when hi - lo >= 807 (far + near). The start x is clamped to [lo+a+m, hi-b-m], m = min(spare/2,
0.3*walk=45); `_settle` then REFUSES when start-a < floor_left + edge_px (60) or start+b > floor_right - edge_px, where
floor_left/right are the ends of the CHAIN (node), not the stretch: a stretch that touches its chain's end has m <= 45
< 60 and is refused. `back` (part, in the whole list) also refuses a chain shorter than back_reach + 120 (back_reach =
1117.5 px at the defaults, so 1237.5). Both are reported: `accept` = the first rule and the edge rule, `back_ok` = the
second. The standing x range = the x on the stretch from which `_settle`'s clamp lands on an accepted start (5 px grid).
Outputs: F:\\dev\\maple-corpus\\work\\utility-plan\\m4-amend\\floors\\floors.json and <id>.png.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from neuro.runtime.motor_check import level_stretches  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\floors")
ASSETS = ROOT / "assets" / "mcw"
if not ASSETS.exists():
    ASSETS = Path(r"C:\Users\Yoav\dev\neuro\assets\mcw")
WALK, HOP = 150.0, 85.0
EDGE, LEAD, WJ, WMORE, WS = 60.0, (0.5, 0.7), 3, 1.08, 3.0
DRIFT = WALK * (WS * (WMORE - 1) + 0.1)
MOST = WALK * (LEAD[1] + 0.3) + WJ * (HOP + WALK * 0.25)
LEAST = WALK * LEAD[0] + WJ * HOP
FAR = max(WALK * (WS * WMORE + 0.1), DRIFT + MOST)
NEAR = DRIFT + MOST - LEAST
BACK = 3 * (HOP + WALK * 0.35) + 3 * (HOP + WALK * (LEAD[1] + 0.3))


def settle(lo, hi, fl, fr, vx):
    """motor_check._settle's choice from standing x `vx`: (fits, start_x, first, refused)."""
    best = None
    for first in ("left", "right"):
        a, b = (NEAR, FAR) if first == "right" else (FAR, NEAR)
        fits = lo + a <= hi - b
        m = min((hi - b - lo - a) / 2, 0.3 * WALK)
        x = min(max(vx, lo + a + m), hi - b - m) if fits else (lo + hi) / 2 + (a - b) / 2
        if best is None or (fits, -abs(x - vx)) > (best[0], -abs(best[1] - vx)):
            best = (fits, x, first, a, b)
    fits, x, first, a, b = best
    refused = x - a < fl + EDGE or x + b > fr - EDGE
    return fits, x, first, refused


def mob_info(mid):
    p = ASSETS / "mobs" / str(mid) / "mob.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    i = d.get("info", {})
    return {"name": d.get("name"), "level": i.get("level"), "touch_PADamage": i.get("PADamage"),
            "bodyAttack": i.get("bodyAttack"), "speed": i.get("speed"), "maxHP": i.get("maxHP")}


def analyse(mid):
    m = json.loads((ASSETS / "maps" / str(mid) / "map.json").read_text(encoding="utf-8"))
    g = Graph(m, edges=False)
    fh = {int(k): v for k, v in m["footholds"].items()}
    walls = [(f["x1"], min(f["y1"], f["y2"]), max(f["y1"], f["y2"])) for f in fh.values() if f["x1"] == f["x2"]]
    spawns = [s for s in m.get("mobs", []) if not s.get("hidden")]
    per_chain = Counter(g.chain_of.get(s.get("footholdId")) for s in spawns)
    rows = []
    for k in range(g.n_chains):
        nid, fl, fr = int(g.ids[k]), float(g.left[k]), float(g.right[k])
        for lo, hi in level_stretches(g, nid):
            if hi - lo < 400:
                continue
            y = float(g.surface_y(np.array([nid]), np.array([(lo + hi) / 2]))[0])
            fits0 = hi - lo >= FAR + NEAR
            ok_x = []
            for vx in np.arange(lo, hi + 0.1, 5.0):
                fits, x, first, ref = settle(lo, hi, fl, fr, float(vx))
                if fits and not ref:
                    ok_x.append(float(vx))
            starts = []
            for first in ("left", "right"):
                a, b = (NEAR, FAR) if first == "right" else (FAR, NEAR)
                m_ = min((hi - lo - a - b) / 2, 0.3 * WALK)
                if fits0:
                    starts.append((first, round(max(lo + a + m_, fl + EDGE + a), 1), round(min(hi - b - m_, fr - EDGE - b), 1)))
            ends = {}
            for side, x, cend in (("left", lo, fl), ("right", hi, fr)):
                at_chain_end = abs(x - cend) <= 5.0
                e = {"x": x, "chain_end": at_chain_end}
                if at_chain_end:
                    wall = [w for w in walls if abs(w[0] - cend) <= 2 and w[1] - 3 <= y and w[2] >= y - 120]
                    joined = [r for r in g.joints if (abs(r[2] - cend) <= 2 and abs(r[3] - y) <= 150)]
                    opened = bool(g.open_left[k] if side == "left" else g.open_right[k])
                    e["what"] = ("wall" if wall else "joint to another chain" if joined else "drop" if opened else "map edge/closed")
                else:
                    xs = np.array([x + (6 if side == "left" else -6) * 0 + (-5 if side == "left" else 5) * d for d in (1, 4)])
                    ys = g.surface_y(np.full(len(xs), nid), xs)
                    dy = ys[-1] - y
                    e["what"] = "slope (screen y %+.0f px over 20 px: %s)" % (dy, "down" if dy > 0 else "up")
                e["ropes_within_40px"] = [{"x": r["x"], "y1": r["y1"], "y2": r["y2"], "ladder": r["isLadder"]}
                                          for r in m.get("ladderRopes", [])
                                          if abs(r["x"] - x) <= 40 and min(r["y1"], r["y2"]) - 10 <= y <= max(r["y1"], r["y2"]) + 10]
                ends[side] = e
            rows.append({"node": nid, "chain": [round(fl), round(fr)], "chain_len": round(fr - fl), "y": round(y, 1),
                         "from": lo, "to": hi, "length": hi - lo, "fits_807": fits0, "accept": bool(ok_x),
                         "standing_x_ok": [min(ok_x), max(ok_x)] if ok_x else None,
                         "start_x_range": starts, "back_ok": (fr - fl) >= BACK + 2 * EDGE,
                         "spawns_on_chain": per_chain.get(nid, 0), "ends": ends})
    rows.sort(key=lambda r: -r["length"])
    kinds = Counter(s["id"] for s in spawns)
    mobs = {int(k): {"spawns": n, **(mob_info(k) or {"missing": True})} for k, n in kinds.items()}
    out = {"map": mid, "name": m.get("name"), "street": m.get("streetName"), "stretches": rows, "mobs": mobs,
           "room": {"far": FAR, "near": NEAR, "need": FAR + NEAR, "back_reach": BACK, "back_chain_need": BACK + 2 * EDGE}}
    draw(mid, m, g, rows)
    return out


def draw(mid, m, g, rows):
    import cv2
    b = m["vrBounds"]
    xs = [(f["x1"], f["x2"], f["y1"], f["y2"]) for f in m["footholds"].values()]
    x0, x1 = min(min(a, c) for a, c, *_ in xs) - 40, max(max(a, c) for a, c, *_ in xs) + 40
    y0, y1 = min(min(a, c) for *_, a, c in xs) - 60, max(max(a, c) for *_, a, c in xs) + 60
    s = min(1800 / (x1 - x0), 1000 / (y1 - y0))
    img = np.full((int((y1 - y0) * s) + 1, int((x1 - x0) * s) + 1, 3), 255, np.uint8)
    P = lambda x, y: (int((x - x0) * s), int((y - y0) * s))
    for f in m["footholds"].values():
        cv2.line(img, P(f["x1"], f["y1"]), P(f["x2"], f["y2"]), (150, 150, 150), 1)
    for r in m.get("ladderRopes", []):
        cv2.line(img, P(r["x"], r["y1"]), P(r["x"], r["y2"]), (60, 160, 60), 1)
    for r in rows:
        col = (0, 160, 0) if r["accept"] else (0, 0, 220) if not r["fits_807"] else (0, 140, 255)
        cv2.line(img, P(r["from"], r["y"]), P(r["to"], r["y"]), col, 4)
        cv2.putText(img, f"{r['length']:.0f}", P((r["from"] + r["to"]) / 2, r["y"] - 8), 0, 0.5, col, 1)
    cv2.putText(img, f"{mid} {m.get('name')}: green = accepted, orange = fits but refused at chain end, red = too short",
                (10, 20), 0, 0.55, (0, 0, 0), 1)
    cv2.imencode(".png", img)[1].tofile(str(OUT / f"{mid}.png"))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ids = [int(a) for a in sys.argv[1:]] or [10001011, 10001070, 10001060, 10004040]
    res = [analyse(i) for i in ids]
    (OUT / "floors.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for r in res:
        print(r["map"], r["name"], r["room"])
        for s in r["stretches"]:
            print(f"  y {s['y']:7.1f} x {s['from']:7.0f}..{s['to']:7.0f} len {s['length']:5.0f} chain {s['chain']} "
                  f"accept={s['accept']} stand={s['standing_x_ok']} back_ok={s['back_ok']} "
                  f"L:{s['ends']['left']['what']} R:{s['ends']['right']['what']}")
        for k, v in r["mobs"].items():
            print("   mob", k, v)
