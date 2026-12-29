"""cf_swamp_shot's rows at the price the bot now plays with (4.8 s, commit 6b4f6a21): the ONE NUMBER `care` on a moving jump-shot found at that price, both halves of CFt, and what it does elsewhere.
    python tools/brain/cf_swamp_shot48.py     -> prints, careful/swamp/shot48.json"""
import json

import cf_swamp_plan as PL
import numpy as np

import cf_swamp_shot as S
from cf_swamp_shot import F, H, T, styles

PRICE = 4.8
for k in ("K3t", "CFt"):
    F.FAMILY[k] = 4
D = {s: S.load(s) for s in (*F.S, "K3t", "CFt")}
F.S = [*F.S, "K3t", "CFt"]
d = json.loads(styles.path_of("user").read_text(encoding="utf-8"))
d["combat"]["touch_s"] = PRICE
st = styles.parse(d)
c = st.choice["combat"]
use = np.array([1 / c["tau_s"], PRICE / c["tau_s"], c["kappa"]])
hab = H.Brains(st)
out = {}


def probs(R):
    return [(F.probs(r, hab, use, None, None), np.array([o["ri"] == 0 for o in r["shots"]])) for r in R]


def cared(P, care):
    v = [q * np.exp(-care * j) for q, j in P]
    return [q / q.sum() for q in v]


def find(R):
    P, u, lo, hi = probs(R), np.mean([r["kind"] == "jump" for r in R]), 0.0, 3.0
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if np.mean([q[j].sum() for q, (_, j) in zip(cared(P, m), P)]) > u else (lo, m)
    return m


def grade(name, s, R, care):
    m = T.measures(R, cared(probs(R), care), T.cal(D, F.FAMILY[s]))
    out[f"{name} {s}"] = dict(care=care, n=m["n"], kind=m["miss4"], expected=m["mix"], user=m["real"], own_spot=m["free"]["spot"], spot=m["spot"], hop=m["hop"])
    print(f"{name:14} {s:4} care {care:.2f} n {m['n']:4} kind {m['miss4']:.3f} expected {[round(x) for x in m['mix']]} user {[round(x) for x in m['real']]} spot {m['spot']} own {m['free']['spot']} hops onto a survivor user {m['hop'][1]} -> {m['hop'][2]:.0f} of {m['hop'][0]}")


R = {s: [r for r in D[s] if r["shots"]] for s in ("CFt", "K3t", "K1", "K2", "K4", "N5")}
for s in R:
    grade("as it plays", s, R[s], 0.0)
v = R["CFt"]
h = [v[:len(v) // 2], v[len(v) // 2:]]
for i in (0, 1):
    grade(f"from half {i + 1}", "CFt", h[1 - i], find(h[i]))
w = find(v)
grade("whole", "CFt", v, w)
for s in ("K3t", "K1", "K4", "N5"):
    grade("whole", s, R[s], w)
(PL.SW / "shot48.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
