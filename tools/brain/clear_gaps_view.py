"""SINGLE GAPS, look by look, bot or user, live or simulated: python tools/brain/clear_gaps_view.py H3 "step back" 3 [--first]      (--first: the first shots of visits that came up a rope)"""
import bisect
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_brain as B  # noqa: E402
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_more as M  # noqa: E402

name, what, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
h = G.sim(name) if name == "user" or name.isdigit() else G.live(name)
R = [r for r in B.ticks(name) if r["t"] is not None] if h.live and h.bot else []
RT = [r["t"] for r in R]
rng = np.random.default_rng(7)
if "--first" in sys.argv:
    g = [dict(x, e=x["v"].ta, p=None) for x in M.arrivals(h) if x["way"] == what]
else:
    g = [x for x in G.gaps(h) if x["what"] != "hit" and C.case(x) == what]
for x in [g[i] for i in sorted(rng.choice(len(g), min(n, len(g)), replace=False))]:
    q = x["q"]
    print(f"\n{name} {what}: {'' if x['p'] is None else 'from ' + x['p']['kind'] + ' at mob ' + str(x['p']['target']) + ', '}free {x['e']:.2f}, key {q['t']:.2f} {q['kind']} side {q['side']} at mob {q['target']}, w {x['w']:.2f}")
    a, b = G.at(h, x["e"] - 0.2), G.at(h, q["t"]) + 1
    step = max(1, round(0.066 / np.median(np.diff(h.t[a:b + 2]))))
    was = None
    for i in range(a, b + 1, step):
        down = "".join(k for r, k in (("left", "L"), ("right", "R"), ("up", "U"), ("down", "D"), ("jump", "J"), ("attack", "A"), ("buff", "B")) if any(s <= h.t[i] < u for s, u in h.keys.get(r, ())))
        m = " ".join(f"{o[0]}:{o[1] - h.x[i]:+.0f}{'x' if o[6] else ''}/{o[7]}" for o in sorted(h.mobs[i], key=lambda o: abs(o[1] - h.x[i])) if abs(o[2] - h.y[i]) < 80 and abs(o[1] - h.x[i]) < 520)
        s = ""
        if R:
            r = R[min(len(R) - 1, bisect.bisect_left(RT, h.t[i] - 0.001))]
            s = f"{r['state']} step {r['step']} | " + ("; ".join(f"{o['name'].replace('jump-shot', 'js')}>{o.get('target')} p{o['p']:.2f} touch {o.get('touch')}" for o in r["options"][:5]) if r["state"] != was or any(z["act"] != "go" for z in r["acts"]) else "") + " | " + " ".join(z["act"] + str(z.get("side", "")) for z in r["acts"])
            was = r["state"]
        print(f"  {h.t[i] - x['e']:+.2f} x {h.x[i]:6.0f} {h.place[i]} v {h.vx[i]:+5.0f} keys {down:4s} {m[:110]:110s} {s[:230]}")
