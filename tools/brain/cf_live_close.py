"""CLOSE TO A MOB: how the bot and the user come within 60 px of a living body on their height, what they do there, how it ends.

    python tools/brain/cf_live_close.py        -> careful/live/close.txt

EPISODE   a living mob's body (its centre less its half) within 60 px of our x, its feet within 60 px of our floor's height (the last floor stood on), us not on a rope; holes and stays apart
          under 0.4 s are joined; ends when it is over 60 px off, dead or gone. Two mobs at once = one episode
came by   the situation (cf_bot_lib._label) of the look it began: us = our part of the closing in the 0.3 s before is the larger one
"""
import collections

import cf_live_lib as V
import cf_live_table as T
import numpy as np

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def episodes(z):
    n = len(z.T)
    gap = np.full(n, 999.0)
    who = np.full(n, -1)
    yf = 0.0
    for i in range(n):
        if z.pl[i] == "s":
            yf = z.y[i]
        if z.pl[i] == "r" or not z.play[i]:
            continue
        for m in z.mobs[i]:
            if m[5] in B.LIVE and abs(m[3] - yf) < 60 and abs(z.y[i] - yf) < 130:
                g = max(0.0, abs(m[2] - z.x[i]) - m[4])
                if g < gap[i]:
                    gap[i], who[i] = g, m[0]
    on = gap < 60
    E = []
    i = 0
    while i < n:
        if not on[i]:
            i += 1
            continue
        j = last = i
        while j < n and z.T[j] - z.T[last] < 0.4:
            if on[j]:
                last = j
            j += 1
        if z.T[last] - z.T[i] >= 0.1:
            E.append((i, last, int(who[i])))
        i = j
    return E, gap, who


def main():
    for s in ("SW", "CF", "K3"):
        z = T.load(s)
        E, gap, who = episodes(z)
        ct = np.array([c["t"] for c in z.casts])
        rows = []
        for i, j, m in E:
            t0, t1 = z.T[i], z.T[j]
            a = z.at(t0 - 0.3)
            p = next((q for q in z.mobs[a] if q[0] == m), None)
            q = next((q for q in z.mobs[i] if q[0] == m), None)
            us = None
            if p and q:
                sd = np.sign(p[2] - z.x[a]) or 1
                u, v = max(0, (z.x[i] - z.x[a]) * sd), max(0, -(q[2] - p[2]) * sd)
                us = None if u + v < 3 else bool(u > v)
            end = "died" if any(m2 in z.die and t0 <= z.die[m2] <= t1 + 0.6 for m2 in {int(w) for w in who[i:j + 1] if w >= 0}) else "left"
            H = [h for h in z.hits if t0 - 0.1 <= h["t"] <= t1 + 0.2]
            fa = [f for f in z.F if t0 <= f["t0"] <= t1 and not f["rope"]]
            rows.append(dict(t=t0, s=t1 - t0, lab=str(z.lab[i]), new=p is None, us=us, end=end, hits=len(H), casts=int(((ct >= t0) & (ct <= t1)).sum()), jumps=len(fa), hops=sum(not f["shot"] for f in fa)))
        h = z.play_h
        pr(f"\n{s}: {len(rows) / h:.0f} episodes an hour, {sum(r['s'] for r in rows) / h / 36:.1f} % of play; length s p50/90/max {np.round(np.percentile([r['s'] for r in rows], [50, 90, 100]), 1)}; with a hit {sum(r['hits'] > 0 for r in rows)} = {sum(r['hits'] > 0 for r in rows) / len(rows):.0%}; "
           f"hits in them {sum(r['hits'] for r in rows)} of {len(z.hits)}; a minute inside {sum(r['hits'] for r in rows) / sum(r['s'] for r in rows) * 60:.1f}; casts inside {sum(r['casts'] for r in rows)} = {sum(r['casts'] for r in rows) / sum(r['s'] for r in rows):.2f}/s; two or more hits in {sum(r['hits'] > 1 for r in rows)}")
        c = collections.Counter(r["lab"] for r in rows)
        pr("   came by:", "; ".join(f"{k} {v / h:.0f}/h ({sum(r['hits'] > 0 for r in rows if r['lab'] == k) / v:.0%} hit)" for k, v in c.most_common()))
        k = [r for r in rows if r["us"] is not None]
        pr(f"   we closed the gap in {sum(r['us'] for r in k) / len(k):.0%} of {len(k)}; the mob was not there 0.3 s before in {sum(r['new'] for r in rows)}")
        for a, b in ((0, 0.5), (0.5, 1), (1, 2), (2, 4), (4, 99)):
            v = [r for r in rows if a <= r["s"] < b]
            pr(f"   length {a}-{b} s: {len(v) / h:5.0f}/h, with a hit {sum(r['hits'] > 0 for r in v) / max(1, len(v)):.0%}, ended by its death {sum(r['end'] == 'died' for r in v) / max(1, len(v)):.0%}, casts in it {np.mean([r['casts'] for r in v] or [0]):.1f}, hops without a shot {np.mean([r['hops'] for r in v] or [0]):.2f}")
        ex = collections.Counter()
        for i, j, m in E:
            if not any(z.T[i] - 0.1 <= h2["t"] <= z.T[j] + 0.2 for h2 in z.hits):
                ex[str(z.lab[min(j + 1, len(z.T) - 1)])] += 1
        pr("   the ones without a hit ended while:", "; ".join(f"{k} {v / h:.0f}/h" for k, v in ex.most_common(8)))
    (V.LIVE_DIR / "close.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
