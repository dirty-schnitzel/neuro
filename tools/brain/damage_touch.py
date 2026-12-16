"""PLAN-damage: is the fit's `touch_s` PINNED BY THE DATA, or does it ride the edge of its search? (the user's question
of 2026-12-14: it doubled at each refit, 0.64 -> 1.28 -> 2.56). Reads only: replay_combat's own decisions (the user's
choices among the shots offered at their decision moments) on the FIT and the GRADE stretches; writes the cache and
the tables to F:/dev/maple-corpus/work/utility-plan/damage/touch/. No GPU, nothing pressed.

    python tools/brain/damage_touch.py            -> touch.txt (the profiles), recs.pkl (the choices, kept)

replay_combat.fit searches a coarse grid (tau_s to 4, touch_s to 4), then refines it TWICE by factors of at most 1.7
(tau_s) and 1.6 (touch_s) around the best point: the farthest it can go from a coarse point g is g x 1.7^2, g x 1.6^2.
Here: the log likelihood over a wide grid of its own, in the terms the choice rule really reads,
    u = (gain0 / rho - secs) / tau_s - (touch_s / tau_s) x touch + kappa x log habit,
so `price` = touch_s / tau_s (what one touch costs in u) is profiled apart from tau_s; the fit's rule and habit table
(the same: built on FIT, judged on both). An interval = the values within 1.92 of the best log likelihood (95 %).
`pairs` = how many choices hold two offered shots that differ in `touch` (only they say anything of it), and what the
user chose in them.
"""
import math
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_combat as rc  # noqa: E402
from neuro.brain.utility import style as styles  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "touch"
TAU = [0.5, 1, 2, 4, 6, 8, 11.56, 16, 24, 40, 80, 160, 1e6]
PRICE = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.33, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5, 2.0, 3.0]
KAPPA = [0.7, 0.85, 1.0, 1.15, 1.3]


def choices(specs, style, hands):
    out = []
    for spec in specs:
        casts, _ = rc.decisions(spec, style, hands)
        for r in casts:
            if not r["ok"] or r["kind"] not in rc.ROWS or "opts" not in r:
                continue
            mine = rc.user_option(r)
            if mine is not None:
                out.append((spec, {"opts": r["opts"], "rho": r["rho"], "facing": r["facing"], "t": r["t"]},
                            r["opts"].index(mine)))
    return out


def arrays(recs, th, keep):
    """Per choice: the value part gain0 / rho - secs, the touches, log(habit / the best), which is the user's."""
    out = []
    for _, r, k in recs:
        mine = r["opts"][k]
        shots = [o for o in r["opts"] if o["do"] == "shot"]
        kh = [th(o) for o in shots]
        tops = {sd: max(h for o, h in zip(shots, kh) if o["side"] == sd) for sd in {o["side"] for o in shots}}
        hs = np.array([(1.0 if not r["facing"] else (1.0 - keep if o["turn"] else keep)) * h / tops[o["side"]]
                       for o, h in zip(shots, kh)])
        rho = max(r["rho"], 1e-9)
        out.append((np.array([o["gain0"] / rho - o["secs"] for o in shots]), np.array([float(o["touch"]) for o in shots]),
                    np.log(np.maximum(hs / hs.max(), 1e-9)), next(i for i, o in enumerate(shots) if o is mine)))
    return out


def ll(arr, tau, price, kappa) -> float:
    tot = 0.0
    for v, n, h, k in arr:
        u = v / tau - price * n + kappa * h
        m = u.max()
        tot += u[k] - m - math.log(np.exp(u - m).sum())
    return tot


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hands = rc.hands_lib()
    st = styles.load("user")
    cache = OUT / "recs.pkl"
    if cache.exists():
        data = pickle.loads(cache.read_bytes())
    else:
        data = {n: choices(specs, st, hands) for n, specs in (("fit", rc.FIT), ("grade", rc.GRADE))}
        cache.write_bytes(pickle.dumps(data))

    def th(o):
        prev, mov, first, band = o["ctx"].split("|")
        return st.habit(o["row"], prev, mov, first, int(band))

    keep = st.combat["keep"]
    lines = []
    say = lambda s="": (lines.append(s), print(s))      # noqa: E731
    say(f"the style in use: tau_s {st.choice['combat']['tau_s']}, kappa {st.choice['combat']['kappa']}, touch_s "
        f"{st.combat['touch_s']} -> price {st.combat['touch_s'] / st.choice['combat']['tau_s']:.3f} a touch")
    for name, recs in data.items():
        arr = arrays(recs, th, keep)
        n = len(arr)
        g = {(t, p, k): ll(arr, t, p, k) for t in TAU for p in PRICE for k in KAPPA}
        top = max(g, key=g.get)
        say(f"\n== {name}: {n} choices; the best of the wide grid: tau_s {top[0]:g}, price {top[1]:g}, kappa {top[2]:g}: "
            f"LL {g[top]:.1f}; the style's own point {ll(arr, st.choice['combat']['tau_s'], st.combat['touch_s'] / st.choice['combat']['tau_s'], st.choice['combat']['kappa']):.1f}")
        for lab, axis, vals in (("tau_s", 0, TAU), ("price (touch_s / tau_s)", 1, PRICE), ("kappa", 2, KAPPA)):
            prof = {v: max(x for key, x in g.items() if key[axis] == v) for v in vals}
            ok = [v for v in vals if prof[v] >= g[top] - 1.92]
            say(f"  {lab}: " + "  ".join(f"{v:g}:{prof[v] - g[top]:+.1f}" for v in vals))
            say(f"     within 1.92: {min(ok):g} .. {max(ok):g}")
        diff = [(v, t, h, k) for v, t, h, k in arr if t.min() != t.max()]
        took = Counter("fewest touches" if t[k] == t.min() else "more" for _, t, _, k in diff)
        say(f"  choices whose offered shots differ in touches: {len(diff)} of {n}; the user took {dict(took)}; chosen by "
            f"the habit alone (kappa 1): {sum(math.exp(h[k] + 0) / np.exp(h).sum() for _, _, h, k in diff):.1f} expected matches")
        exp_few = sum(np.exp(h)[t == t.min()].sum() / np.exp(h).sum() for _, t, h, _ in diff)
        say(f"     the habit alone would take the fewest touches on {exp_few:.1f} of them")
        per = defaultdict(Counter)
        for (spec, r, k), (v, t, h, kk) in zip(recs, arr):
            if t.min() != t.max():
                per[spec]["fewest" if t[kk] == t.min() else "more"] += 1
        say("     by stretch: " + "; ".join(f"{s} {dict(c)}" for s, c in per.items()))
    (OUT / "touch.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
