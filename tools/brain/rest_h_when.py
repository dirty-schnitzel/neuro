"""PLAN-utility step 5 (Rest), measurement H: the classes (rule, then by eye), when the rests come, what could trigger them,
which ropes. Needs rest_h_stops.py, rest_h_more.py.        python tools/brain/rest_h_when.py    # -> classes.json, when.json, ropes.json

CLASS (by hand from the rows and the sheets; the rule beside it, `rule()`, is graded against it):
  rest     hands off the game in a place no mob touches, mobs there left alone
  busy     a menu, the mouse, the chat, a party invite, potions; M3 1 = a Lie Detector answered with the mouse, hanging on a rope
  wait     nothing to shoot on the floors hunted, 8 s or less
  beat     a stand of 2-5 s in the middle of a fight, mostly just after a throw
  end      the last seconds of the recording
  unclear  rest or wait
EPISODES of rest: stops with no cast between and under 10 s apart are one. Triggers: the value of a feature at the last cast before
an episode, as its rank among ALL casts of that capture (0..1; ties at the middle); by chance the mean rank is 0.5 +- 0.289 / sqrt(n).
A second baseline: only casts followed by 2 s or more without a cast and a floor change (the user leaving a floor anyway).
"""
import bisect
import json

import numpy as np

import rest_h_more as M
import rest_h_stops as L

OUT = L.OUT
HAND = {
    "rest": "REF 4 5 6 7 10 16 19 20 21 23|K1 1 3 4|K2 0 2 3 4|K3 0 1 2 3|K4 13 16 19|N5 0|JJ2 1 2 4 5 6|SP 1 2 7",
    "busy": "REF 0 1 2 3 8 9 15 22|K1 0|K2 6|K4 2 6 8 9 10 11 12 14|N5 1|JJ2 0|SP 0 5|M3 0 1",
    "wait": "K4 0 1 3 4 5 15 17 20 21 22 23 24",
    "beat": "REF 11 12 13 14 17 18|K1 2 5|K2 1 5|JJ2 3 7|SP 3 6 8 9",
    "end": "REF 25|K1 6|K2 7|K3 4|K4 25|N5 2|SP 11",
    "unclear": "REF 24|K4 7 18|JJ2 8|SP 4 10"}


def classes():
    return {f"{p.split()[0]}#{n}": k for k, v in HAND.items() for p in v.split("|") for n in p.split()[1:]}


def rule(r, m):
    """what a program could say: end, busy (menu / chat key or the mouse moving 20 % of it), rest = 5 s or more with a mob there
    left alone or 10 s or more on a rope / chair / ledge under 160 px, the others under 10 s: beat when a mob was there at the
    start or the last cast was under 0.5 s before, else wait"""
    if r["edge"] == "end":
        return "end"
    odd = [k for _, k in r["keys_in"] if k not in L.PLAY and k not in ("4", "ctrl", "pageup")]
    pots = [k for k in odd if k in ("end", "home", "delete", "insert", "pagedown")]
    odd = [k for k in odd if k not in pots] + (pots if len(pots) >= 5 else [])
    if r["chat"] or odd or (r["mouse"] and r["mouse"][1] >= 0.2):
        return "busy"
    if m["there_s"] >= 5 or (r["s"] >= 10 and (r["place"] == "rope" or min(r.get("from_ends") or [999]) < 100)):
        return "rest"
    return "beat" if m["avail0"] or r["since_cast"] is not None and r["since_cast"] < 0.5 else "wait"


def feats(c, R):
    """per cast of the capture outside its stops"""
    T, cs = c["T"], np.array(c["casts"])
    inside = np.zeros(len(cs), bool)
    kt = [k[0] for k in c["kills"]]
    ht = [h[0] for h in c["hits"]]
    pot = sorted(t0 for k in ("delete", "end", "home", "insert", "pagedown") for t0, _ in c["pr"].get(k, []))
    F = {}
    for q, t in enumerate(cs):
        i, j = L.ix(c, t + 1.2), min(np.searchsorted(c["t6"], t + 1.2), len(c["t6"]) - 1)
        a, b = L.ix(c, t - 5), L.ix(c, t + 1)
        J = M.joined(c, int(c["floor"][i]))
        bl = L.buff_left(c, t)
        F.setdefault("live mobs in reach 1.2 s later", []).append(M.avail(c, j, None))
        F.setdefault("live mobs in view", []).append(c["F"][j, 2])
        F.setdefault("HP share", []).append(c["hp"][i] / c["hpm"][i])
        F.setdefault("MP share", []).append(c["mp"][i] / c["mpm"][i])
        F.setdefault("seconds left of Haste", []).append(bl.get("haste", 0) if bl else np.nan)
        F.setdefault("kills in the last 60 s", []).append(bisect.bisect(kt, t) - bisect.bisect(kt, t - 60))
        F.setdefault("kills in the last 300 s", []).append(bisect.bisect(kt, t) - bisect.bisect(kt, t - 300))
        F.setdefault("other players in view", []).append(np.nan if c["players"] is None else np.nanmax(c["players"][a:b + 1]))
        F.setdefault("hits on us in the last 15 s", []).append(np.nan if not ht else bisect.bisect(ht, t) - bisect.bisect(ht, t - 15))
        F.setdefault("potion keys in the last 15 s", []).append(bisect.bisect(pot, t) - bisect.bisect(pot, t - 15))
        F.setdefault("px to the nearest rope of our floor", []).append(min((abs(z[1] - c["lx"][i]) for z in J), default=np.nan))
        lu = [z for z in c["levelups"] if z <= t]
        F.setdefault("seconds since a level-up", []).append(t - lu[-1] if lu else np.nan)
        inside[q] = any(r["t"] <= t <= r["t"] + r["s"] for r in R)
    fl = np.array([c["floor"][L.ix(c, t)] for t in cs])
    leave = np.append((np.diff(cs) >= 2) & (fl[1:] != fl[:-1]), False)
    return cs, {k: np.array(v, float) for k, v in F.items()}, leave


def main():
    R = json.loads((OUT / "stops.json").read_text(encoding="utf-8"))
    X = json.loads((OUT / "more.json").read_text(encoding="utf-8"))
    C = classes()
    ids = [f"{r['cap']}#{r['n']}" for r in R]
    assert sorted(ids) == sorted(C), set(ids) ^ set(C)
    rules = {q: rule(r, X[q]) for q, r in zip(ids, R)}
    lab = {q: C[q] + ("" if rules[q] == C[q] else f" (rule: {rules[q]})") for q in ids}
    (OUT / "classes.json").write_text(json.dumps(lab, indent=0), encoding="utf-8")
    print("class: stops, seconds, lengths; the rule agrees")
    for k in HAND:
        v = [r["s"] for q, r in zip(ids, R) if C[q] == k]
        print(f"  {k:8} {len(v):3} {sum(v):7.1f} s  min/p50/max {min(v):.1f} {np.median(v):.1f} {max(v):.1f}  rule {sum(rules[q] == k for q in ids if C[q] == k)}")
    print("  rule differs:", [f"{q} {C[q]}->{rules[q]}" for q in ids if C[q] != rules[q]])
    ep, W, rank, rank2, ropes = [], {}, {}, {}, []
    for s in L.NAMES:
        c = L.load(s)
        RR = [r for r in R if r["cap"] == s]
        E = {}
        for r in RR:
            if C[f"{s}#{r['n']}"] == "rest":
                E.setdefault(r["episode"], []).append(r)
        stop_s = lambda a, b: sum(max(0, min(b, q["t"] + q["s"]) - max(a, q["t"])) for q in RR)  # noqa: E731
        prev, T0, T1 = float(c["T"][0]), float(c["T"][0]), float(c["T"][-1])
        iv = []
        for e, v in sorted(E.items()):
            a, b = v[0]["t"], v[-1]["t"] + v[-1]["s"]
            iv.append(dict(cap=s, n=[r["n"] for r in v], t=a, s=round(b - a, 1), play=round(a - prev - stop_s(prev, a), 1), first=not iv))
            prev = b
        play = T1 - T0 - stop_s(T0, T1)
        W[s] = dict(play_min=round(play / 60, 1), rests=len(iv), rest_s=round(sum(z["s"] for z in iv), 1), per_hour=round(len(iv) / play * 3600, 1),
                    tail_play=round(T1 - prev - stop_s(prev, T1), 1), share=round(sum(z["s"] for z in iv) / (T1 - T0), 3))
        ep += iv
        cs, F, leave = feats(c, RR)
        for z in iv:
            q = np.searchsorted(cs, z["t"] + 0.1) - 1
            if q < 0:
                continue
            for k, v in F.items():
                for base, dst in ((np.ones(len(cs), bool), rank), (leave, rank2)):
                    w = v[base & np.isfinite(v)]
                    if np.isfinite(v[q]) and len(w) > 10 and np.ptp(w) > 0:
                        dst.setdefault(k, []).append((float(((w < v[q]).mean() + (w <= v[q]).mean()) / 2), f"{s}#{z['n'][0]}", round(float(v[q]), 2)))
        G = M.grabs(c)
        kind = lambda i, r: "foot" if c["ly"][i] > r[3] - 40 else "top" if c["ly"][i] < r[2] + 40 else "side"  # noqa: E731
        for r in c["ropes"]:
            g = [i for i in G if c["nd"][i] == r[0]]
            on = (c["pl"] == c["P"]["ROPE"]) & (c["nd"] == r[0])
            hit = sum(on[L.ix(c, h[0]) - 6:L.ix(c, h[0]) + 1].any() for h in c["hits"]) if len(g) else 0
            n = sum(1 for q in RR if q["place"] == "rope" and q["node"] == r[0] and C[f"{s}#{q['n']}"] in ("rest", "unclear", "end", "busy"))
            ropes.append(dict(cap=s, rope=r[0], x=r[1], top=r[2], foot=r[3], length=round(r[3] - r[2]), grabs=len(g), stops=n, hits_on_it=int(hit),
                              on_s=round(float(on.sum() / 60), 1), entry={k: sum(kind(i, r) == k for i in g) for k in ("foot", "side", "top")}))
    print("\nrests:", len(ep))
    for z in ep:
        print("  ", z)
    print(json.dumps(W, indent=0).replace("\n", " ").replace("} ,", "},\n"))
    lens = np.sort([z["s"] for z in ep])
    lg = np.log(lens)
    print("lengths", lens, "ln mean/sd", lg.mean().round(2), lg.std(ddof=1).round(2))
    # one family? the largest gap between neighbours in ln, against samples of a lognormal of the same n
    rng = np.random.default_rng(1)
    gap = np.diff(lg)[2:-2].max()
    sim = np.sort(rng.normal(lg.mean(), lg.std(ddof=1), (20000, len(lg))), axis=1)
    print("largest inner gap (ln)", round(float(gap), 2), "as large by chance in one lognormal", round(float((np.diff(sim, axis=1)[:, 2:-2].max(1) >= gap).mean()), 2))
    # a clock or chance: full intervals; the gamma shape with the ends censored, one rate a capture group
    full = np.array([z["play"] for z in ep if not z["first"]])
    print("play between two rests: n", len(full), np.sort(full), "p50", np.median(full), "mean", full.mean().round(0), "cv", (full.std(ddof=1) / full.mean()).round(2))
    sim = rng.exponential(1, (20000, len(full)))
    cv = sim.std(axis=1, ddof=1) / sim.mean(axis=1)
    print("cv of an exponential with this n: p5/p50/p95", np.percentile(cv, [5, 50, 95]).round(2), "a gamma of shape 4 (a loose clock):",
          np.percentile((lambda g: g.std(axis=1, ddof=1) / g.mean(axis=1))(rng.gamma(4, 1, (20000, len(full)))), [5, 50, 95]).round(2))
    ref = np.array([z["play"] for z in ep if not z["first"] and z["cap"] == "REF"])
    print("REF alone", ref, "cv", (ref.std(ddof=1) / ref.mean()).round(2))
    mu = full.mean()
    print("no interval under", full.min(), "s: by chance at a constant rate", round(float(np.exp(-len(full) * full.min() / mu)), 3))
    wide = []                                                # every episode of 10 s or more, whatever its class (chat and the ends out)
    for s in L.NAMES:
        prev = None
        for r in [q for q in R if q["cap"] == s and not q["chat"] and q["edge"] != "end" and q["s"] >= 10]:
            if prev is not None and r["episode"] != prev["episode"]:
                wide.append(r["play_since"])
            prev = r
    print("play between any two stops of 10 s or more", np.sort(wide), "n", len(wide), "cv", round(float(np.std(wide, ddof=1) / np.mean(wide)), 2))
    a = [z for z in ep if not z["first"]]
    prevlen = [ep[ep.index(z) - 1]["s"] for z in a]

    def spearmanr(x, y):
        x, y = (np.argsort(np.argsort(v)).astype(float) for v in (x, y))
        r = np.corrcoef(x, y)[0, 1]
        p = np.mean([abs(np.corrcoef(rng.permutation(x), y)[0, 1]) >= abs(r) for _ in range(5000)])
        return f"rho {r:.2f} p {p:.2f}"
    print("rest length against the play before it", spearmanr([z["play"] for z in a], [z["s"] for z in a]), "play after against the rest's length", spearmanr(prevlen, [z["play"] for z in a]))
    print("\ntrigger: n, mean rank among all casts (0.5 = chance), z | among the casts before leaving a floor")
    tab = {}
    for k in rank:
        o = []
        for d in (rank, rank2):
            u = np.array([z[0] for z in d.get(k, [])])
            o.append((len(u), round(float(u.mean()), 2), round(float((u.mean() - 0.5) / (0.289 / np.sqrt(len(u)))), 1)) if len(u) else None)
        tab[k] = dict(all=o[0], leaving=o[1], cases=rank[k])
        print(f"  {k:38} {o[0]} | {o[1]}  values {sorted(z[2] for z in rank[k])}")
    (OUT / "when.json").write_text(json.dumps(dict(episodes=ep, captures=W, triggers=tab), indent=0), encoding="utf-8")
    (OUT / "ropes.json").write_text(json.dumps(ropes, indent=0), encoding="utf-8")
    print("\nropes used 5 times or more or stopped on")
    for r in ropes:
        if r["grabs"] >= 5 or r["stops"]:
            print("  ", r["cap"], r["rope"], "x", round(r["x"]), "length", r["length"], "grabs", r["grabs"], r["entry"], "stops", r["stops"], "hits on it", r["hits_on_it"], "s on it", r["on_s"])


if __name__ == "__main__":
    main()
