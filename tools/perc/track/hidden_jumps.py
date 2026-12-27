"""The hidden name tag: every answer of hidden_replay.py's run that does not fit its neighbours - the wrong places a random sample misses.

    python tools/perc/track/hidden_jumps.py K1 K2 ...
An answer is ODD when it lies more than 15 px (either axis) from what the answers before AND after it (within 0.2 s, itself left out) say: from
the straight line between them, and from each of them moved by up to 25 px a look; or, one of them being farther off in time (up to 1.5 s), when
no body moves from it to there: more than 800 px a second + 20 px (a fall: 670). Printed with its evidence: r, the share of the tag visible."""
import sys

import numpy as np

import hidden_cache as H
import hidden_replay as P


def odd(s):
    R, new = H.load(s)["rows"], P.load(s)
    rows = []
    for k, tag, part, look, ev, _ in new:
        z, C = tag or part, R[k]["C"]
        if z and C:
            rows.append((R[k]["t"], z[0] + z[2] // 2 + C[0], z[1] + C[1], "exact" if tag else part[5], k, float(z[4]), (ev or {}).get("visible")))
    out = []
    for i in range(1, len(rows) - 1):
        t, x, y, how, k, r, vis = rows[i]
        if how == "exact":
            continue
        a, b = rows[i - 1], rows[i + 1]
        if t - a[0] > 0.2 or b[0] - t > 0.2:
            v = [max(abs(q[1] - x), abs(q[2] - y)) - 800 * abs(q[0] - t) - 20 for q in (a, b) if abs(q[0] - t) <= 1.5]
            if v and max(v) > 0:
                out.append((k, round(t, 2), how, "no way to", round(r, 2), None if vis is None else round(vis, 2), a[3], b[3]))
            continue
        u = (t - a[0]) / (b[0] - a[0])
        d = max(abs(a[1] + (b[1] - a[1]) * u - x), abs(a[2] + (b[2] - a[2]) * u - y))
        far = min(max(abs(q[1] - x), abs(q[2] - y)) - 25 * abs(q[0] - t) * 30 for q in (a, b))
        if d > 15 and far > 0:
            out.append((k, round(t, 2), how, round(d), round(r, 2), None if vis is None else round(vis, 2), a[3], b[3]))
    return out, sum(q[3] != "exact" for q in rows)


if __name__ == "__main__":
    H.idle()
    for s in sys.argv[1:]:
        o, n = odd(s)
        print(f"== {s}: {len(o)} odd of {n} answers without the whole tag ({len(o) / max(1, n):.2%})")
        for q in o:
            print("   ", *q)
