"""Movement plan, B2, question 5: do mobs come towards us? Every mob seen, each 0.5 s step: its velocity along x (and y)
against the direction to our feet, by the distance, by whether it was ever hit (a "hit" pose earlier in its track), and
by its age since a fade-in seen. Control: the same with OUR place 60 s later (same map, no cause).

    python tools/brain/mv_b2_follow.py K1 K2 REF       -> B2/follow.json
"""
import numpy as np

import mv_b2_lib as L

NAMES = L.args()
import mv_b_data as B  # noqa: E402

for n in NAMES:
    d = B.load(n)
    T, me = d["T"], d["me"]
    late = int(60 * 60)
    rows = []
    for i, (f, x, y, s, st) in d["tr"].items():
        if i not in d["births"] or len(f) < 60:
            continue
        b = d["births"][i]
        hit = np.maximum.accumulate(st == 2)                  # 2 = neither live, dying nor plain "hit" (ST maps hit -> 0)
        for j in range(0, len(f) - 30, 30):
            if s[j] and s[j + 30] and f[j + 30] - f[j] == 30 and st[j] != 1 and st[j + 30] != 1:
                k = f[j]
                m = me[k]
                q = me[min(k + late, len(T) - 1)] if k + late < len(T) else (np.nan, np.nan)
                rows.append((i, T[k], x[j], y[j], (x[j + 30] - x[j]) * 2, (y[j + 30] - y[j]) * 2, m[0], m[1], q[0], q[1],
                             T[k] - b["t"] if b["how"] == "faded in" else np.nan, hit[j]))
    r = np.array(rows, float)
    dx, vx, vy, dy = r[:, 6] - r[:, 2], r[:, 4], r[:, 5], r[:, 7] - r[:, 3]
    qx = r[:, 8] - r[:, 2]
    out = dict(steps=len(r), mobs=len(set(r[:, 0])), vx_abs=L.pc(np.abs(vx)), vy_abs=L.pc(np.abs(vy)))
    mv = np.abs(vx) > 40
    for a, b in ((0, 60), (60, 120), (120, 200), (200, 300), (300, 450), (450, 700), (700, 1300)):
        m = mv & (np.abs(dx) >= a) & (np.abs(dx) < b)
        c = mv & (np.abs(qx) >= a) & (np.abs(qx) < b)
        w = m & (np.abs(dy) < 60)
        o = m & (np.abs(dy) >= 60)
        sh = lambda z, e: [round(float((np.sign(vx[z]) == np.sign(e[z])).mean()), 3), int(z.sum())] if z.sum() else None  # noqa: E731
        out[f"moving towards us, |dx| {a}-{b}"] = dict(all=sh(m, dx), our_height=sh(w, dx), other_height=sh(o, dx), control_us_60_s_later=sh(c, qx))
    mvy = np.abs(vy) > 30
    for a, b in ((30, 100), (100, 250), (250, 700)):
        m = mvy & (np.abs(dy) >= a) & (np.abs(dy) < b)
        out[f"towards us in y, |dy| {a}-{b}"] = [round(float((np.sign(vy[m]) == np.sign(dy[m])).mean()), 3), int(m.sum())]
    for a, b in ((0, 1), (1, 2), (2, 4), (4, 8), (8, 30)):
        m = mv & (r[:, 10] >= a) & (r[:, 10] < b) & (np.abs(dx) > 100)
        out[f"by age {a}-{b} s, |dx| > 100"] = [round(float((np.sign(vx[m]) == np.sign(dx[m])).mean()), 3), int(m.sum())] if m.sum() else None
    D = np.hypot(dx, dy)
    for a in (0.0, 2, 4, 8, 12):
        m = np.abs(r[:, 10] - a) < .5
        out[f"distance to us at age {a}"] = [L.pc(D[m]), int(m.sum())] if m.sum() else None
    print("==", n)
    for k, v in out.items():
        print("  ", k, v)
    L.save("follow", n, out)
