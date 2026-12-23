"""Movement plan, item 0: the step in the key delay of every card capture by mv_i0_card.split, beside what delay.json holds. Reads only.

    python tools/brain/mv_i0_split.py
"""
import json

import numpy as np

import mv_i0_card as I

I._clean_cap()
known = json.loads((I.OUT / "delay.json").read_text(encoding="utf-8"))
for s in I.CARD:
    z, T = I.jump_lags(s)
    b = I.split(z, T)
    print(s, len(z), "jumps", json.dumps({k: np.round(v, 2).tolist() for k, v in b.items()}), "| in use:", known.get(s))
    if s in ("K2", "K4"):                                    # three sets of jumps: fitted, all level ones, any jump's first rising frame
        import amend_move_lib as L
        from capload import Cap
        k = Cap(I.CARD[s])
        c = L.C.__new__(L.C)
        c.T, c.me, c.place, c.node, c.n, c.STAND, c.AIR, c.ROPE = k.T, k.me, k.place, k.node, k.n, k.STAND, k.AIR, k.ROPE
        c.pr = {a: sorted([x, y if y is not None else x + 0.1] for x, y in v) for a, v in k.pr.items()}
        J = c.jumps()
        y, first = k.me[:, 1], []
        for j in J:
            if j.get("kind") != "jump" or j["to_raw"] > 0.22:
                continue
            i = c.at(j["t"])
            if i < 6 or (k.place[i - 5:i + 1] != k.STAND).any() or np.isnan(y[i - 5:i + 1]).any():
                continue
            # the rise read back to its start: y = y0 - v t + g t2 / 2 through the first 8 frames in the air, v and g the game's
            m = np.arange(i, min(i + 24, k.n))
            up = m[np.isfinite(y[m]) & (y[m] <= y[i] - 6)]
            if len(up) < 4:
                continue
            up = up[:4]
            h = y[i] - y[up]
            v, g = 551.0, 1950.0
            t0 = np.median(k.T[up] - (v - np.sqrt(np.maximum(v * v - 2 * g * h, 0))) / g)
            if -0.02 < t0 - j["t"] < 0.25:
                first.append((j["t"], t0 - j["t"]))
        for nm, w in (("fitted, any RMS", [(j["t"], j["to_fit"]) for j in J if j.get("fit") and j["to_fit"] > -.02]), ("rise read back", first)):
            w = np.array(w)
            b = I.split(w, k.T)
            print("   ", nm, len(w), json.dumps({q: np.round(v, 2).tolist() for q, v in b.items()}))
            a0 = {"K2": 1500, "K4": 1180}[s]
            print("       20 s medians, ms (n):", [(a0 + 20 * m, round(float(np.median(w[q, 1])) * 1000), int(q.sum())) for m in range(12)
                                              for q in [(w[:, 0] >= a0 + 20 * m) & (w[:, 0] < a0 + 20 * m + 20)] if q.any()])
