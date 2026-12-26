"""MV-4 T: the user's turns round (K1, REF, N5) with what the mobs and the body tell: per class of mv4_t_keys - where we were at the second key (stand / air / rope), the
live mobs in the reach on each side then, what came next within 1.5 s (a shot, a rope caught, a jump, nothing), the px walked on the first key; the taps' share
(the first key held under 0.25 s), bot beside it.  -> t\\user.json     python tools/brain/mv4_t_user.py K1 REF N5 [cases]"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_keys as Y
import mv_i0_card as I
K.idle()
from neuro.track.us import ROPE
REACH = {"N5": 250}
def mobs_of(cap, i): return [m for m in cap.mobs[i] if m[6] is not None and m[5] is not None] if False else cap.mobs[i]
out = {}
show = "cases" in sys.argv
for s in [a for a in sys.argv[1:] if a != "cases"]:
    if s != "REF": I.register(s, align=False)
    from capload import Cap
    cap = Cap("20261210_103325_2#0" if s == "REF" else I.CARD[s])
    pr = {k: [(p[0], p[1]) for p in cap.pr.get(k, [])] for k in ("left", "right", "up", "down", "space", "shift")}
    T = Y.sort_turns(pr); R = REACH.get(s, 400); lag = 0 if s == "REF" else .05
    t = np.asarray(cap.T); t = t - 0
    atk = np.array([p[0] for p in pr["space"]]); jmp = np.array([p[0] for p in pr["shift"]])
    at = lambda x: min(int(np.searchsorted(t, x + .08 + lag)), len(t) - 1)
    rows = []
    for x in T:
        t1, t2 = x["t"], x["t"] + x["dt"]
        i1, i2 = at(t1), at(t2); me1, me2 = cap.me[i1], cap.me[i2]
        live = [m for m in cap.mobs[i2] if m[6 - 1] in ("live", "hit", "tentative")]
        dx = [(m[2] - me2[0]) * -x["s1"] for m in live if abs(m[3] - me2[1]) < 130]       # + : on the side turned to
        near = min([d for d in dx if 0 < d <= R], default=None); back = min([-d for d in dx if -R <= d <= 0], default=None)
        j = min(int(np.searchsorted(t, t2 + 1.5)), len(t) - 1)
        rope = any(int(p) == ROPE for p in cap.place[i2:j:6])
        nxt = "shot" if Y.between(atk, t2, t2 + 1.) else "rope" if rope else "jump" if Y.between(jmp, t2, t2 + 1.) else "walk"
        # the way before the first key: the walk key before it
        rows.append(dict(cls=x["cls"], t=round(t1, 2), dt=round(x["dt"], 2), held=round(x["held"], 2), place=str(cap.place[i2]), moved=None if np.isnan(me1[0]) or np.isnan(me2[0]) else round(float((me2[0] - me1[0]) * x["s1"]), 0), near=near, back=back, nxt=nxt))
    out[s] = rows
    print("==", s, "n", len(rows))
    for c in Y.CLS:
        X = [r for r in rows if r["cls"] == c]
        if not X: continue
        print(f"  {c:12s} n{len(X):3d} tap<.25 {np.mean([r['held'] < .25 for r in X]):.2f} | place", dict(Counter(r["place"] for r in X)), "| then", dict(Counter(r["nxt"] for r in X)), "| a mob in reach: turned to %.2f, left %.2f, only turned to %.2f, none %.2f" % tuple(np.mean(v) for v in ([r["near"] is not None for r in X], [r["back"] is not None for r in X], [r["near"] is not None and r["back"] is None for r in X], [r["near"] is None and r["back"] is None for r in X])), "| px on the first key", Y.q([r["moved"] for r in X if r["moved"] is not None]))
        if show:
            for r in X[:: max(1, len(X) // 7)][:7]: print("        ", r)
for n in ("L1", "HH"):
    T = Y.sort_turns(Y.bot(n)[0]); print(n, {c: (len(X := [x for x in T if x["cls"] == c]), round(float(np.mean([x["held"] < .25 for x in X])), 2)) for c in Y.CLS if any(x["cls"] == c for x in T)}, "all", round(np.mean([x["held"] < .25 for x in T]), 2))
for s, X in out.items(): print(s, "all taps", round(np.mean([x["held"] < .25 for x in X]), 2), "held", Y.q([x["held"] for x in X]))
json.dump(out, open(K.OUT / "user.json", "w"))
