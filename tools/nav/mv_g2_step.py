"""Movement plan, G2: a real step of the delay looked at closely: the running median of the last N level jumps (30 looks) - every time it is over
half the step, before and after the step, and when it is over it for good.

    python tools/nav/mv_g2_step.py [K2 K4]      -> G2/step.json
"""
import numpy as np

from mv_g2_delay import measured
from mv_g2_lib import I, args, save, track

for s in args(("K2", "K4")):
    tr, _ = track(s)
    J = measured(tr, s, 2)
    t, v = np.array([j[1] for j in J]), np.array([j[2] for j in J]) * 1000
    cut = I.delay(s)[1][0]
    a, b = np.median(v[t < cut]), np.median(v[t >= cut])
    half = (a + b) / 2
    out = dict(before=round(a, 1), after=round(b, 1))
    bl = [(int(x), int(((t >= x) & (t < x + 60)).sum()), round(float(np.median(v[(t >= x) & (t < x + 60)])), 1)) for x in np.arange(cut - 480, cut + 300, 60)
          if ((t >= x) & (t < x + 60)).sum() >= 4]
    print(s, "step", cut, f"{a:.1f} -> {b:.1f} ms, half {half:.1f}; medians by minute (start, jumps, ms)", bl)
    out["minutes"] = bl
    for n in (5, 10, 20, 40):
        m = np.array([np.median(v[max(0, i + 1 - n):i + 1]) for i in range(len(v))])
        over = m >= half
        over[:n] = False
        e = np.flatnonzero(np.diff(np.concatenate([[0], over.astype(int), [0]])))
        ep = [(round(float(t[p]), 1), round(float(t[q - 1]), 1), int(q - p)) for p, q in zip(e[::2], e[1::2])]
        for_good = ep[-1] if ep and over[-1] else None
        pre = float(over[(t < cut) & (np.arange(len(t)) >= n)].mean())
        j = int(np.searchsorted(t, cut))
        k = next((i for i in range(j, len(v)) if m[i:i + 5].min() >= half), None)
        out[n] = dict(before_share=round(pre, 3), after=None if k is None else [k - j + 1, round(float(t[k] - cut), 1)], after_share=round(float(over[j:].mean()), 3),
                      crossings_before=sum(x[0] < cut for x in ep), last=ep[-4:])
        print(f"   last {n}: over half already {100 * pre:.1f} % of the time before the step ({out[n]['crossings_before']} times); from the step on {100 * over[j:].mean():.0f} %; "
              f"over it and staying 5 jumps from (jumps, s after) {out[n]['after']}; last episodes {ep[-4:]}")
    save("step", s, out)
