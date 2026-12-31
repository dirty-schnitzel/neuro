"""THE STEPS AWAY and the other cases of clear_gaps_cases.py against the brain's own log, live: which option it was, what else was on offer, how the time of the gap splits.

    python tools/brain/clear_gaps_steps.py H7,H4,H3"""
import bisect
import statistics as S
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_brain as B  # noqa: E402
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_why as W  # noqa: E402

kills, tab, sec, rows, n_shots = 0, defaultdict(lambda: defaultdict(float)), defaultdict(list), [], 0
for n in sys.argv[1].split(","):
    h, R = G.live(n), [r for r in B.ticks(n) if r["t"] is not None]
    T = [r["t"] for r in R]
    V = G.visits(h)
    kills += sum(v.kills for v in V)
    n_shots += sum(len(v.casts) for v in V)
    for g in G.gaps(h):
        if g["what"] == "hit":
            continue
        c, how, given = W.tell(h, g, R, T)
        k = C.case(g)
        for a, s in c.items():
            tab[k][a] += s
        sec[k].append(g["w"])
        # every choice of a step in the gap or in the swing before it
        for i in range(bisect.bisect_left(T, g["p"]["t"] + 0.05), bisect.bisect_right(T, g["q"]["t"])):
            for ch in R[i]["choices"]:
                if ch.get("goal") == "combat" and ch.get("chosen", "").split(" ")[0] in ("step", "cross"):
                    o = {q["name"]: q for q in R[i]["options"]}
                    st = o[ch["chosen"]]
                    sh = [q for q in R[i]["options"] if W.is_shot(q["name"])]
                    best = max(sh, key=lambda q: q["p"], default=None)
                    j = G.at(h, T[i])
                    m = next((m for m in h.mobs[j] if m[0] == st["target"]), None)
                    rows.append(dict(n=n, t=T[i], g=g, k=k, step=st, shots=sh, best=best, d=None if m is None else m[1] - h.x[j], side=st["side"], free=R[i]["free_at"] - T[i], chain=ch))
print(f"{sys.argv[1]}: kills {kills}, shots {n_shots}")
for k in C.CASES:
    if sec[k]:
        print(f"{k:12s} n {len(sec[k]):5d} {sum(sec[k]) / kills:.3f} s a kill: " + ", ".join(f"{a} {s / kills:.3f}" for a, s in sorted(tab[k].items(), key=lambda q: -q[1]) if s / kills >= 0.002))
print(f"\nchoices of a step or a crossing: {len(rows)}; the case of their gap {Counter(r['k'] for r in rows)}")
a = [r for r in rows if r["best"] is None]
b = [r for r in rows if r["best"] is not None]
print(f"no shot on offer: {len(a)}; a shot on offer and the step chosen: {len(b)}")
q = lambda v: " ".join(f"{x:.2f}" for x in np.percentile(v, [10, 50, 90])) if len(v) else "-"      # noqa: E731
print("   its probability p10 50 90:", q([r["step"]["p"] for r in b]), "| the likeliest shot:", Counter(r["best"]["name"].rsplit(" ", 1)[0] for r in b), "priced with a touch:", sum(r["best"]["touch"] > 0 for r in b), "| V step, V of the best V shot:",
      q([r["step"]["V"] for r in b]), "|", q([max(s["V"] for s in r["shots"]) for r in b]), "| V of the best shot over the step's:", sum(max(s["V"] for s in r["shots"]) > r["step"]["V"] for r in b))
print("   best shot free of a touch:", sum(any(s["touch"] == 0 for s in r["shots"]) for r in b), " all priced with a touch:", sum(all(s["touch"] > 0 for s in r["shots"]) for r in b))
for nme, v in (("none on offer", a), ("on offer", b)):
    d = [abs(r["d"]) for r in v if r["d"] is not None]
    print(f"   {nme}: the mob it steps from, |dx| p10 50 90 {q(d)}; under 60: {sum(x < 60 for x in d)}, 60-100: {sum(60 <= x < 100 for x in d)}, over 100: {sum(x >= 100 for x in d)}; step's length by its x_end - x {q([abs(r['step']['x_end'] - r['g']['h'].x[G.at(r['g']['h'], r['t'])]) for r in v])}; chosen before free {q([r['free'] for r in v])}; the gap {q([r['g']['w'] for r in v])}")
# what became of the shot after the step
dt = [(r["g"]["q"]["t"] - max(r["g"]["e"], r["t"])) for r in rows]
print("from the later of the swing's end and the choice to the key:", q(dt), S.mean(dt) if dt else "")
