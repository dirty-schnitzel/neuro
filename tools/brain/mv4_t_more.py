"""MV-4 T: the decisions behind the large causes and the two maps beside each other.  python tools/brain/mv4_t_more.py  -> t\\more.json
 back      every choice of a backward jump-shot: what else was on offer, its chance, the target's place (dx, dy), what was under way
 geste     every shot handed over: the side against the walk key then down / the last walk key; what was left (a way, an approach, nothing)
 walk-on   every walk through the last kill: its side against the last shot's side; the way's seconds
 minutes   the hunt by blocks: casts, kills (EXP steps), mobs in view, turns by cause
 chains    the causes of the runs of two turns or more"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv4_t_count as K, mv4_t_attr as A, mv4_t_causes as C, mv4_t_keys as Y
q = C.q
K.idle(); OUT = {}
for n in ("L1", "HH"):
    R, D, T = C.run(n); h = (R[-1]["a"] - R[0]["a"]) / 3600
    print("=====", n, "hours %.3f" % h)
    B, G = [], []
    for r in R:
        for c in r["choices"]:
            if c["goal"] != "combat" or "shot" not in c["chosen"] and "hold" not in c["chosen"]: continue
            kind = c["chosen"].rsplit(" ", 1)
            if not [a for a in r["acts"] if a["act"] in ("back_shot", "jump_shot", "ground_shot", "held_shot")]: continue
            side = 1 if kind[1] == "right" else -1
            m = next((m for m in r["mobs"] if m[0] == c["target"]), None)
            o = {x["name"]: x for x in c["options"]}
            d = [x for x in D if x.t <= r["a"]]
            held = d[-1].side if d and (d[-1].up is None or d[-1].up > r["a"]) else 0
            alt = [x for x in c["options"] if x["name"] != c["chosen"] and ("shot" in x["name"])]
            z = dict(t=r["a"], kind=kind[0], side=side, held=held, lastkey=d[-1].side if d else 0, p=o[c["chosen"]]["p"], u=o[c["chosen"]]["u"], alts=[(x["name"], x["p"], x["u"]) for x in alt],
                     dx=None if m is None or not r["us"] else (m[2] - r["us"][0]) * side, dy=None if m is None or not r["us"] else m[3] - r["us"][1], halt=any(a["act"] == "halt" for a in r["acts"]),
                     state=r["terms"].get("state"), prevopts=None)
            G.append(z)
            if kind[0].startswith("backward"): B.append(z)
    print("shots handed over", len(G), Counter(z["kind"] for z in G))
    print("  against the walk key down then: same", sum(z["held"] == z["side"] for z in G), "other", sum(z["held"] == -z["side"] for z in G), "none", sum(z["held"] == 0 for z in G), "| against the LAST walk key: other", sum(z["lastkey"] == -z["side"] for z in G), "| a way left for it", sum(z["halt"] for z in G))
    O = [z for z in G if z["held"] == -z["side"] and not z["kind"].startswith("back")]
    print("  shots against the key held:", len(O), "a same-side shot was offered too:", sum(any(a[0].endswith("right" if z["side"] < 0 else "left") for a in z["alts"]) for z in O), "on our floor |dy|<20:", sum(z["dy"] is not None and abs(z["dy"]) < 20 for z in O), "dx", q([z["dx"] for z in O]))
    print("back shots", len(B), "alone (no other shot on offer)", sum(not z["alts"] for z in B), "p", q([z["p"] for z in B]), "dx", q([z["dx"] for z in B]), "dy", q([z["dy"] for z in B]), "same floor", sum(z["dy"] is not None and abs(z["dy"]) < 20 for z in B),
          "| key held away", sum(z["held"] == -z["side"] for z in B), "toward", sum(z["held"] == z["side"] for z in B), "none", sum(z["held"] == 0 for z in B), "| state", Counter(z["state"] for z in B), "way left", sum(z["halt"] for z in B))
    print("   above", sum((z["dy"] or 0) < -20 for z in B), "below", sum((z["dy"] or 0) > 20 for z in B), "| best alternative's kind", Counter(max(z["alts"], key=lambda a: a[2])[0].rsplit(" ", 1)[0] if z["alts"] else None for z in B), "du to it", q([z["u"] - max(a[2] for a in z["alts"]) for z in B if z["alts"]]))
    W = []
    lastshot = None
    pl = [z for z in G]
    for r in R:
        for a in r["acts"]:
            if a["act"] == "walk" and a["side"] and not r["choices"]:
                s = [z for z in pl if z["t"] <= r["a"]]
                if s and r["a"] - s[-1]["t"] < 2: W.append((a["side"] == s[-1]["side"], (r["terms"].get("free_at") or 0) - r["a"], s[-1]["kind"]))
    print("walk-ons after a shot", len(W), "/h %.0f" % (len(W) / h), "new key to the shot's side", sum(w[0] for w in W), "to the other", sum(not w[0] for w in W), "| before the body is free by s", q([w[1] for w in W if not w[0]]))
    casts = sum(1 for _ in G)
    mv = [sum(1 for m in r["mobs"] if m[6] and m[5] == "live") for r in R]
    ex, kills = [], 0
    for r0, r1 in zip(R, R[1:]):
        if r0["exp"] is not None and r1["exp"] is not None and r1["exp"] > r0["exp"]: ex.append((r1["a"], r1["exp"] - r0["exp"]))
    gos = [r for r in R for c in r["choices"] if c["chosen"].startswith("go ")]
    ways = [z["way"] for r in R for z in (C.wt(r).get("rows") or [])[:1]]
    print("casts/min %.1f exp steps/min %.1f | live mobs seen %.2f | way of the best place s" % (casts / h / 60, len(ex) / h / 60, np.mean(mv)), q(ways), "go choices/min %.1f" % (len(gos) / h / 60), "fg", Counter(r["fg"] for r in R))
    # gap between the best two places
    gap = []
    for r in R:
        rows = C.wt(r).get("rows") or []
        if len(rows) > 1: gap.append((rows[0]["u"] - rows[1]["u"]) / 1.2)
    print("best against second place, s", q(gap), "| places in rows", q([len(C.wt(r)["rows"]) for r in R if C.wt(r).get("rows")]))
    t0 = R[0]["a"]
    cut = [0, 4, 20] if n == "HH" else [0, 5, 10, 15, 21]
    for a, b in zip(cut, cut[1:]):
        X = [x for x in T if a * 60 <= x["t"] < b * 60]; mins = min(b * 60, R[-1]["a"]) / 60 - a
        zz = [m for r, m in zip(R, mv) if a * 60 <= r["a"] < b * 60]
        print(f"  min {a}-{b}: turns/h {len(X) / mins * 60:.0f} (n{len(X)}) casts/min {sum(a * 60 <= z['t'] < b * 60 for z in G) / mins:.1f} exp steps/min {sum(a * 60 <= e[0] < b * 60 for e in ex) / mins:.1f} mobs {np.mean(zz):.2f}", dict((k, round(v / mins * 60)) for k, v in Counter(x["cause"].split(".")[0] for x in X).most_common()))
    ix = [x["i"] for x in T]; by = {x["i"]: x for x in T}
    ch, run = [], []
    for i in ix:
        if run and i != run[-1] + 1: ch.append(run); run = []
        run.append(i)
    ch.append(run)
    L = [c for c in ch if len(c) > 1]
    print("chains of 2+ turns", len(L), "/h %.0f" % (len(L) / h), Counter(len(c) for c in L), "length s", q([D[c[-1] + 1].t - D[c[0]].t for c in L]))
    print("  ", Counter(" > ".join(by[i]["cause"] for i in c) for c in L).most_common(14))
    OUT[n] = dict(back=B, chains=[[by[i]["t"], [by[k]["cause"] for k in c]] for c in L for i in c[:1]])
json.dump(OUT, open(K.OUT / "more.json", "w"), default=float)
