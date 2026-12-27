"""WHERE THE EXP GOES: SW beside CF and K3 by time between casts, what the long gaps hold, the waits under a rope's top one by one, what a hit costs in time.

    python tools/brain/cf_live_exp.py        -> careful/live/exp.txt

RUN       casts at most 1.1 s apart; a LONG GAP = 3 s or more between two casts (the user's rests out)
WAIT      the hunt's log line; over the exit = a living body within 20 px (and its half) of the rope's x, feet within 45 px of its top, at the wait's end; clear after = how long until none was
TIME A HIT COSTS   the next cast after a hit less the median next cast after a cast in the same kind of moment without one: here simply the gap holding the hit less the capture's median gap of the
          kind of shot running (rough)
"""
import collections
import re

import cf_live_lib as V
import cf_live_table as T
import numpy as np

B = V.B
OUT = []


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def main():
    Z = {s: T.load(s) for s in ("SW", "CF", "K3")}
    res = {}
    for s, z in Z.items():
        t = np.array([c["t"] for c in z.casts])
        P = z.play_h * 3600
        G = [(a, b) for a, b in zip(t, t[1:]) if z.play[z.at(a):z.at(b)].all()]
        g = np.array([b - a for a, b in G])
        run = g[g < 1.1]
        res[s] = dict(run_n=len(run) / P * 60, run_mean=run.mean())
        lg = [(a, b) for a, b in G if b - a >= 3]
        lab = collections.Counter()
        for a, b in lg:
            i, j = z.at(a + 0.7), z.at(b)
            for k in range(i, j):
                lab[str(z.lab[k])] += z.dt[k]
        pr(f"\n{s}: gaps under 1.1 s {len(run) / P * 60:.1f}/min, mean {run.mean():.3f} s, {run.sum() / P:.0%} of play; 1.1-3 s {((g >= 1.1) & (g < 3)).sum() / P * 60:.1f}/min, {g[(g >= 1.1) & (g < 3)].sum() / P:.0%}; long {len(lg) / P * 60:.1f}/min, {g[g >= 3].sum() / P:.0%}, p50/90 {np.round(np.percentile(g[g >= 3], [50, 90]), 1)}")
        pr("   in the long gaps, s a minute of play:", "; ".join(f"{k} {v / P * 60:.1f}" for k, v in lab.most_common(9)))
        rp = [e for e in np.flatnonzero(np.diff(np.r_[0, (z.pl == "r").astype(int), 0]) == 1)]
        k = collections.Counter("top" if e["top"] and e["up"] else "off" for e in z.E)
        pr(f"   time on ropes {z.secs.get('on a rope', 0) / P:.1%}; rope exits at the top {k['top'] / z.play_h:.0f}/h, other leaves {k['off'] / z.play_h:.0f}/h; grabs {len(rp) / z.play_h:.0f}/h; standing with no cast within 1.5 s {sum(z.dt[i] for i in np.flatnonzero((z.pl == 's') & (np.abs(z.v) < 15) & z.play) if np.min(np.abs(t - z.T[i])) > 1.5) / P:.1%}")
        # what a hit costs
        d = [t[np.searchsorted(t, h["t"])] - t[np.searchsorted(t, h["t"]) - 1] for h in z.hits if 0 < np.searchsorted(t, h["t"]) < len(t) and h["eye"] in ("JM", "JP", "G")]
        ref = np.median(g[g < 3])
        pr(f"   the gap from the cast before a hit (in a shot or standing) to the next cast p25/50/75 {np.round(np.percentile(d, [25, 50, 75]), 2)} s, n {len(d)}; all gaps under 3 s {ref:.2f}")
    z = Z["SW"]
    pr("\nthe waits under a rope's top")
    t = np.array([c["t"] for c in z.casts])
    tot = collections.Counter()
    ex = [e for e in z.E if e["top"] and e["up"]]
    for end, w, r, why in [(float(a), float(b), int(c), d) for a, b, c, d in re.findall(r"^ *([\d.]+)s waited ([\d.]+) s under the top of rope (-\d+): ([^\n]*)", z.log, re.M)]:
        end -= 0.095                                                    # the log's clock is the arrival's
        k = -r - 1
        x, y = float(z.g.rope_x[k]), float(z.g.rope_top[k])
        over = lambda i: min((max(0.0, abs(m[2] - x) - m[4]) for m in z.mobs[i] if m[5] in B.LIVE and abs(m[3] - y) < 45), default=999.0)  # noqa: E731
        i = z.at(end)
        g0 = over(z.at(end - w / 2))
        free = next((z.T[j] - end for j in range(i, min(len(z.T) - 1, i + 600)) if over(j) > 20), None)
        nx = t[np.searchsorted(t, end)] - end if np.searchsorted(t, end) < len(t) else None
        up = next((e["t"] - end for e in ex if e["t"] > end and e["ropek"] == k), None)
        hit = next((h["n"] for h in z.hits if 0 < h["t"] - end < 2.0), None)
        leap = "leap" in why
        tot["leap" if leap else "free"] += 1
        tot["leap s" if leap else "free s"] += w
        tot["to cast after a leap"] += nx if leap and nx else 0
        pr(f"  {end:7.1f} rope {r} {w:3.1f} s {'LEAP' if leap else 'free'} | at half the wait the nearest body {g0:.0f} px off the exit, at its end {over(i):.0f}, clear {free if free is None else round(free, 1)} s later | next cast {nx and round(nx, 1)} s, up this rope's top {up and round(up, 1)} s later | hit within 2 s {hit}")
    pr(dict(tot), f"= {(tot['leap s'] + tot['free s']) / z.play_h / 3600:.1%} of play waiting, {tot['to cast after a leap'] / z.play_h / 3600:.1%} from a leap to the next cast")
    (V.LIVE_DIR / "exp.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
