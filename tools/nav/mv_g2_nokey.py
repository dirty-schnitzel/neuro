"""Movement plan, G2: jumps in the picture with no jump key in the log - a full jump's rise from a floor (upward speed 380-640 px/s
over the first 6 air frames) with no jump key-down in the 0.30 s before the take-off's key time (+0.05 s) and none held through it. Prints the odd (int)
key events around each, and the raw key lines.

    python tools/nav/mv_g2_nokey.py [REF K1 K2 ...]     -> G2/nokey.json
"""
import numpy as np

from mv_g2_lib import A, S, args, extra, save, track


def main():
    for s in args():
        tr, e = track(s)
        T, pl, c = tr.T, tr.place, tr.c
        jd = np.array([a for a, _ in c.pr["shift"]])
        rows, n = [], 0
        for k in range(8, tr.n - 10):
            if not (pl[k] == A and pl[k - 1] == S and pl[k - 2] == S and (pl[k:k + 7] == A).all()):
                continue
            vy = np.polyfit(T[k:k + 6] - T[k], tr.me[k:k + 6, 1], 1)[0]
            if not -640 < vy < -380:
                continue
            n += 1
            tk = T[k] - tr.lag
            if ((jd > tk - 0.30) & (jd < tk + 0.05)).any() or c.held(tk, "shift"):
                continue
            hit = any(abs(h["t"] - T[k]) < 0.15 for h in e["knock"] if h["t"])
            odd = [(ev["key"], ev["down"], round(ev["t"] - tk, 2)) for ev in tr.cap.odd_keys if abs(ev["t"] - tk) < 0.5] if hasattr(tr.cap, "odd_keys") else None
            near = sorted((round(a - tk, 2), round(b - tk, 2)) for a, b in c.pr["shift"] if abs(a - tk) < 1.5)
            rows.append(dict(t=round(float(T[k]), 2), raw_key_t=round(float(tk - extra(s, tk)), 2), vy=round(float(vy)), hit=hit, odd=odd, near=near))
        print(f"== {s}: rises like a jump {n}, with no jump key {len(rows)}; odd (int) events in the whole capture",
              len(getattr(tr.cap, "odd_keys", [])), sorted({str(ev['key']) for ev in getattr(tr.cap, "odd_keys", [])}))
        for r in rows:
            print("  ", r)
        save("nokey", s, dict(jumps=n, rows=rows))


if __name__ == "__main__":
    main()
