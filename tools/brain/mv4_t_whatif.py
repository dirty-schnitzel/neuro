"""MV-4 T, follow-up, question 5: COUNT ON THE LINE 1 LIVE LOG - how many turns fall away if (a) shots behind us / only-backward shots were taken at the user's rate, (b) the
choice of a place held the direction by w seconds of travel.   python tools/brain/mv4_t_whatif.py     (after mv4_t_behind.py)   -> t\\whatif.json
(a) Each bot shot that answered such an episode (mv4_t_behind) is left out with the chance 1 - user's rate / bot's rate of its class (K1 + REF pooled, a cast to that side within 1.5 s;
    an offer of backward shots only: the backward shot's own rate, or - `any` - any cast to that side); its own walk keys go, every other key stays; mean of 300 draws.
(b) The second key's choice of a turn (S, N answered by a way, W): the first side's best place, u + w s, beats the one chosen -> the key keeps the first side. Rows are logged for some only."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_attr as A, mv4_t_causes as C, mv4_t_behind as B
K.idle()
Z = json.load(open(K.OUT / "behind.json")); rng = np.random.default_rng(1)
cls = lambda e: "above, only backward" if e["only_back"] else "above" if e["dy"] < -25 else "below" if e["dy"] > 25 else "own floor"
yes = lambda e: e["ans"] is not None and e["ans"][2] == e["side"]
isb = lambda e: yes(e) and e["ans"][1] == "back"
rate, U = {}, [e for s in ("K1", "REF") for e in Z[s]["E"]]
for c in ("above, only backward", "above", "below", "own floor"):
    u, b = [e for e in U if cls(e) == c], [e for e in Z["L1"]["E"] if cls(e) == c]
    rate[c] = (np.mean([yes(e) for e in u]), np.mean([yes(e) for e in b]), len(u), len(b))
u, b = Z["K1"]["B"] + Z["REF"]["B"], Z["L1"]["B"]
rate["back"] = (np.mean([isb(e) for e in u]), np.mean([isb(e) for e in b]), len(u), len(b)); rate["back any"] = (np.mean([yes(e) for e in u]), np.mean([yes(e) for e in b]), len(u), len(b))
print("rates (user, bot, n, n)", {k: [round(float(x), 2) for x in v] for k, v in rate.items()})
R, D, _ = A.load("L1")
shots = [(r["a"], r["i"]) for r in R for a in r["acts"] if a["act"] in ("back_shot", "jump_shot", "ground_shot", "held_shot")]
st = np.array([s[0] for s in shots])
def tick(t, ans): j = np.searchsorted(st, t + ans[0]) - 1; return shots[j][1]
def drops(variant, which):
    p = {}
    if which != "back only":
        for e in Z["L1"]["E"]:
            if yes(e) and not (which == "behind, no backward" and e["only_back"]):
                a = rate["back" if e["only_back"] and variant == "strict" else "back any" if e["only_back"] else cls(e)]; p[tick(e["t"], e["ans"])] = max(0, 1 - a[0] / a[1])
    if which in ("back only", "both"):
        for e in Z["L1"]["B"]:
            if isb(e): a = rate["back" if variant == "strict" else "back any"]; p[tick(e["t"], e["ans"])] = max(0, 1 - a[0] / a[1])
    return p
own = lambda d: d.tick if d.src.startswith(("shot", "back")) else None
orig = K.turns; keep = {}
for near in (.6, 2.):
    K.turns = lambda v, n=near: orig(v, n)
    T = C.run("L1")[2]; keep[near] = T
    Y = [x for x in T if x.get("rows")]; cand = [x for x in T if x["cause"][0] in "SW" or x["cause"].startswith("N.go")]
    print(f"window {near}: {len(T)} turns; of a place's choice {len(cand)}, with rows {len(Y)}, a place on the first side {sum(x['rows']['on'] is not None for x in Y)}; flipped by w:",
          {w: sum(x["rows"]["d_s"] is not None and x["rows"]["d_s"] < w for x in Y) for w in (.09, .2, .3, .56, .7, 1., 1.5, 2.)}, "and with the margin on top", {w: sum(x["rows"]["d_s"] is not None and x["rows"]["d_s"] < w + x["rows"]["margin"] for x in Y) for w in (0, .3, .56, .7)})
K.turns = orig
def flips(w):
    """keys turned back to the first side: from the 2 s list (it holds the 0.6 s one's)"""
    return {x["i"] + 1 for x in keep[2.] if x.get("rows") and x["rows"]["d_s"] is not None and x["rows"]["d_s"] < w}
def count(gone, fl):
    v, last = [], None
    for i, d in enumerate(D):
        if own(d) in gone: continue
        v.append((d.t, -d.side if i in fl else d.side))
    return len(orig(v, .6)), len(orig(v, 2.))
base = count(set(), set()); out = {}
print("base", base)
def show(nm, p, fl):
    n = 300 if p else 1
    q = np.array([count({k for k, v in p.items() if rng.random() < v}, fl) for _ in range(n)]); m = q.mean(0)
    out[nm] = dict(shots=float(sum(p.values())), turns=m.tolist())
    print(f"  {nm:52s} shots left out {sum(p.values()):5.1f} | <0.6 s {m[0]:.0f} (-{base[0] - m[0]:.0f}, {m[0] / .335:.0f}/h) | <2 s {m[1]:.0f} (-{base[1] - m[1]:.0f}, {m[1] / .335:.0f}/h)")
for v in ("strict", "any"):
    for which in ("back only", "behind", "behind, no backward", "both"): show(f"(a) {which}, {v}", drops(v, which), set())
for w in (.3, .56, .7, 1.): show(f"(b) w {w}", {}, flips(w))
for w in (.3, .7): show(f"(a) both strict + (b) w {w}", drops("strict", "both"), flips(w))
show("every backward shot out", {r["i"]: 1. for r in R for a in r["acts"] if a["act"] == "back_shot"}, set())
json.dump(out, open(K.OUT / "whatif.json", "w"))
