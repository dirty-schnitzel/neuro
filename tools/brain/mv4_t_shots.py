"""MV-4 T: the shots against the way, by the keys, one rule for bot and user (attack presses 0.25 s apart at least): the walk key before the attack (S, pressed up to 0.6 s
before it; the backward shot's: its side key up to 0.03 s after), the one before that (W, up to 3 s before S), the one after it (N, before the next attack, within 2 s).
 turned    S != W, S pressed within 0.6 s before the attack; there and back: ... and N = W;  on: N = S
 Also the time from the attack to N, and the cost in way of the place on the first key's side (causes_L1.json).    -> printed"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_keys as Y
K.idle()
PLAY = dict(REF=62.3, K1=24.9, N5=9.7, K2=27.7, K3=28.3, K4=25.0)
for s in ("L1", "HH", "REF", "K1", "K2", "K3", "K4", "N5"):
    pr, dur, _ = (Y.bot if s in K.HUNTS else Y.user)(s); h = PLAY[s] / 60 if s in PLAY else dur / 3600
    v = sorted([(p[0], -1 if k == "left" else 1) for k in ("left", "right") for p in pr[k]])
    a = [p[0] for p in pr["space"]]; a = [x for i, x in enumerate(a) if not i or x - a[i - 1] > .25]
    vt = [x[0] for x in v]; n = turned = back = 0; tn = []; second = 0
    for i, x in enumerate(a):
        j = np.searchsorted(vt, x + .03) - 1
        if j < 1: continue
        n += 1
        if x - vt[j] < .6 and v[j][1] != v[j - 1][1] and vt[j] - vt[j - 1] < 3:
            turned += 1
            nx = v[j + 1] if j + 1 < len(v) else None
            na = a[i + 1] if i + 1 < len(a) else 1e9
            if nx and nx[0] < min(na, x + 2) and nx[1] == v[j - 1][1]: back += 1; tn.append(nx[0] - vt[j])
    T = len(K.turns(v))
    print(f"{s}: shots {n} ({n / h / 60:.1f} a play min), turned to within 0.6 s {turned / n:.2f} ({turned / h:.0f}/h), there and back {back / n:.3f} ({back / h:.0f}/h), S -> N s {Y.q(tn)} | turns<0.6 a play hour {T / h:.0f}, <2 s {len(K.turns(v, 2.)) / h:.0f}, a 100 shots {100 * T / n:.0f} / {100 * len(K.turns(v, 2.)) / n:.0f}")
for n in ("L1", "HH"):
    T = json.load(open(K.OUT / f"causes_{n}.json"))
    for pre in ("S.new", "S.same", "N.go", "W"):
        X = [x["rows"] for x in T if x["cause"].startswith(pre) and x.get("rows") and x["rows"]["on"]]
        print(n, pre, "the way to the place on the first key's side less the chosen one's, s", Y.q([x["on"][2] - x["way"] for x in X]), "| u behind, in s of travel", Y.q([x["d_s"] for x in X]))
