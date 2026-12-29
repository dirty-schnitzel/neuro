"""PLAN-movement MV-4d e: THE SAFE TIME AFTER A HIT (1.45 s: docs/game_rules.md B3 on sim-build): what the user does with it on The Murky Swamp II (CF careful, K3 normal), beside the bot (SW).

    python tools/brain/mv4d_safe.py        prints

For every hit whose next SAFE_S s are play on one floor's height: BESIDE = at the contact + SAFE_S a living body (of our height, alive 0.3 s later still) is under NEAR_PX from us, by its half body.
Between the two: casts begun; how far we went from where the throw put us down; THROUGH = we ended on the other side of the mob that hit us (the nearest body at the contact), AWAY = further on
the same side, BY IT = within 60 px of its body still; AGAIN = the next contact within 2.5 s"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
SAFE_S, NEAR_PX, LIVE = 1.45, 30.0, ("live", "hit", "tentative")


def main():
    import cf_live_lib as V
    for s in ("CF", "K3", "SW"):
        z = V.S(s)
        H, n, out = sorted(h["t"] for h in z.hits), Counter(), []
        for k, t in enumerate(H):
            i, j = z.at(t), z.at(t + SAFE_S)
            if not z.play[i] or j >= len(z.T) - 2 or z.pl[j] == "r":
                n["on a rope or not play"] += 1
                continue
            body = [(max(0.0, abs(m[2] - z.x[i]) - m[4]), m) for m in z.mobs[i] if m[5] in LIVE and abs(m[3] - z.y[i]) < 90]
            now = [(max(0.0, abs(m[2] - z.x[j]) - m[4]), m) for m in z.mobs[j] if m[5] in LIVE and abs(m[3] - z.y[j]) < 60 and z.die.get(m[0], 1e9) > t + SAFE_S + 0.3]
            it = min(body, key=lambda q: q[0])[1] if body else None
            e = None if it is None else next((m for m in z.mobs[j] if m[0] == it[0]), None)
            died = it is not None and z.die.get(it[0], 1e9) <= t + SAFE_S
            q = z.at(t + 0.55)
            how = "it died" if died else "lost" if e is None else "by it" if abs(e[2] - z.x[j]) - e[4] < 60 else "through" if (e[2] - z.x[j]) * (it[2] - z.x[i]) < 0 else "away"
            out.append({"beside": any(g < NEAR_PX for g, _ in now), "how": how, "casts": sum(t < c["t"] < t + SAFE_S for c in z.casts), "went": abs(z.x[j] - z.x[q]), "again": k + 1 < len(H) and H[k + 1] - t < 2.5,
                        "gap": min((g for g, _ in now), default=999.0)})
        N = len(out)
        p = lambda f: f"{sum(map(f, out)) / N:.0%}"                                                 # noqa: E731
        print(f"== {V.B.WHO[s]}: {len(H)} hits, {N} read ({dict(n)}); beside a mob as the safe time ends {p(lambda o: o['beside'])}; again within 2.5 s {p(lambda o: o['again'])} "
              f"(beside {np.mean([o['again'] for o in out if o['beside']] or [0]):.0%}, clear {np.mean([o['again'] for o in out if not o['beside']] or [0]):.0%})")
        print(f"   the mob that hit us: {', '.join(f'{k} {v / N:.0%}' for k, v in Counter(o['how'] for o in out).most_common())}; casts meanwhile {np.mean([o['casts'] for o in out]):.2f} "
              f"(none {p(lambda o: not o['casts'])}); px from the landing on, p25/50/75 {np.round(np.percentile([o['went'] for o in out], (25, 50, 75)))}; gap to the nearest body then p25/50 {np.round(np.percentile([o['gap'] for o in out], (25, 50)))}")
        for c in (0, 1, 2):
            v = [o for o in out if o["casts"] == c]
            if v:
                print(f"     {c} casts: {len(v)}, beside then {np.mean([o['beside'] for o in v]):.0%}, again {np.mean([o['again'] for o in v]):.0%}, went {np.median([o['went'] for o in v]):.0f} px")


if __name__ == "__main__":
    main()
