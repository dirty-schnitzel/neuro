"""Movement plan, G2: when a swing on the ground lets go of us - the walk key and the jump key.

    python tools/nav/mv_g2_free.py [N5 REF K1 K2 K3 K4 M1 M2 ...]      -> G2/free.json

walk   a throw begun standing (or landing while it runs), a walk key down without a break from <= 0.15 s before the model's end of the swing to 0.2 s after
       it, no jump key and no new cast until 0.15 s after; the feet standing all along: the first look with x moved >= 2 px, less the model's end of the swing
       (on the picture's clock), less the 0.053 s the walk needs for 2 px from standing (sqrt(2 x 2 / 1400)). - = the feet are free BEFORE the model's end.
jump   the jump key pressed 0..60 ms before the model's end, by 10 ms: taken / presses (air within 0.12 s).
"""
import numpy as np

from mv_g2_lib import A, S, args, pc, save, track, txt


def main():
    for s in args(("N5", "REF", "K1", "K2", "K3", "K4", "M1", "M2")):
        tr, e = track(s)
        T, x, pl, c = tr.T, tr.me[:, 0], tr.place, tr.c
        buffs = [t for v in c.buff.values() for t in v]
        pins = [p for p in tr.pins if not any(abs(p[0] - b) < 0.01 for b in buffs)]
        starts = np.array([p[0] for p in tr.pins])
        jd = np.array(tr.shift0)
        free, share = [], []
        for a, b in pins:
            if ((starts > a + 0.01) & (starts < b + 0.15)).any() or ((jd > b - 0.25) & (jd < b + 0.15)).any():
                continue
            w = next((k for k in ("left", "right") if all(c.held(t, k) for t in np.arange(b - 0.15, b + 0.2, 0.025))), None)
            if w is None or any(c.held(b, k) for k in ("up", "down", "left" if w == "right" else "right")):
                continue
            i, j = c.at(b + tr.lag - 0.25), c.at(b + tr.lag + 0.25)
            if j >= tr.n - 1 or not (pl[i:j] == S).all() or np.isnan(x[i:j + 1]).any():
                continue
            sg = 1 if w == "right" else -1
            k0 = max(i, next((k for k in range(i, j) if x[k + 3] == x[k]), i))            # standing still first
            k = next((k for k in range(k0 + 1, j + 1) if (x[k] - x[k0]) * sg >= 2), None)
            if k is None or x[k0 + 3] != x[k0]:
                continue
            free.append(float(T[k] - tr.lag - b - 0.053))
            share.append((free[-1] + b - a) / (b - a))
        tab = {}
        ends = np.array([p[1] for p in pins])
        for d in jd:
            m = int(np.argmin(abs(ends - d))) if len(ends) else None
            if m is None:
                break
            left = ends[m] - d
            i = c.at(d + tr.lag)
            if not -0.01 <= left < 0.06 or i + 9 >= tr.n or not (pl[max(0, i - 2):i] == S).all() or c.held(d, "down"):
                continue
            q = tab.setdefault(int(left * 100 // 1) * 10, [0, 0])
            q[0] += bool((pl[i:i + 8] == A).any())
            q[1] += 1
        tab = dict(sorted(tab.items()))
        res = dict(walk_free=pc(free), as_share_of_swing=pc(share, 2), jump={str(k): v for k, v in tab.items()}, swing=round(c.swing(float(T[tr.n // 2])), 3))
        print(f"{s} (swing {res['swing']} s): the walk free, s after the model's end {txt(res['walk_free'])}; as a share of the swing {txt(res['as_share_of_swing'])}\n"
              f"     jump pressed ms before the end: [taken, presses] {tab}", flush=True)
        save("free", s, res)


if __name__ == "__main__":
    main()
