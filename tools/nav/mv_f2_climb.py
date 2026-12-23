"""Movement plan, measurement F2: where the seconds of a rope up go beyond the REF price, part by part (after mv_f2_graph.py).

    python tools/nav/mv_f2_climb.py REF K1 K2 K3 M3        # -> F2/climb.json

Moves: rope_up from a jump, on one rope, real (no flag). Parts, seconds lost against the price's picture of the move:
  late   the jump key -> on the rope, less 0.37 (REF's median)
  low    caught lower than 78 px up: the px short / the climb speed
  climb  hanging time less the px climbed / the climb speed
  off    the last rope frame -> standing on the floor, less 0.02
HELD = up was down from the catch to 0.1 s before the top without a break. SPEED = a line through y over the middle of a held climb of
80 px or more, as a share of the facts' climb speed; TOP = px from the rope's top to the floor above it.
"""
import json
import sys

import numpy as np

import mv_f2_graph as F

out = {}
fmt = lambda v, k=2: "-" if not len(v) else f"n{len(v)} " + "/".join(f"{x:.{k}f}" for x in (min(v), *np.percentile(v, (10, 50, 90)), max(v)))  # noqa: E731
for c in sys.argv[1:]:
    u, D = F.load(c), json.loads((F.OUT / f"{c}.json").read_text(encoding="utf-8"))
    F.relabel(u, F.Graph.for_map(u.c.stay["map"], F.ROOT / "assets" / "mcw", edges=False))
    mv = {(m["a"], m["b"]): m for m in u.moves}
    rows = []
    for r in D["price"]:
        if r["group"] != "rope_up" or r["price"] is None or r["art"]:
            continue
        m = mv[(r["a"], r["b"])]
        i0, i1 = m["steps"][0]["b"], m["steps"][-1]["a"]
        t0, t1, v = u.T[i0], u.T[i1], r["climb_v"]
        held = any(d <= t0 + 0.05 and up >= t1 - 0.1 for d, up in u.pr.get("up", []))
        rp = u.g.ropes[-1 - r["ropes"][0]]
        sp = None
        if held and r["climb_px"] >= 80:
            k = np.arange(i0 + 10, i1 - 8)
            k = k[u.ok[k]]
            sp = -float(np.polyfit(u.T[k], u.y[k], 1)[0]) / v
        rows.append(dict(t=r["t"], rope=r["ropes"][0], ladder=rp.ladder, err=r["err"], far=abs(r["to_rope"]), late=r["to_grab"] - 0.37,
                         low=(78 - r["grab_rise"]) / v, climb=r["rope_s"] - r["climb_px"] / v, off=r["leave_s"] - 0.02, held=held, speed=sp,
                         px=r["climb_px"], top=rp.top - r["y1"]))
    out[c] = rows
    print(f"\n{c}: n {len(rows)}, ladders {sum(r['ladder'] for r in rows)}, held {sum(r['held'] for r in rows)}, |error| p50 {np.median([abs(r['err']) for r in rows]):.3f}")
    for nm, w in (("all", rows), ("held", [r for r in rows if r["held"]]), ("held, < 70 px", [r for r in rows if r["held"] and r["far"] < 70]),
                  ("up let go or late", [r for r in rows if not r["held"]])):
        if w:
            print(f"  {nm:18s} err", fmt([r["err"] for r in w]), "| lost: late", fmt([r["late"] for r in w]), "| low", fmt([r["low"] for r in w]),
                  "| climb", fmt([r["climb"] for r in w]), "| off", fmt([r["off"] for r in w]))
    print("  speed of a held climb, share of the facts'", fmt([r["speed"] for r in rows if r["speed"]], 3), "| px climbed", fmt([r["px"] for r in rows], 0),
          "| rope's top under its floor", fmt([r["top"] for r in rows], 0))
(F.OUT / "climb.json").write_text(json.dumps(out, default=F.js), encoding="utf-8")
