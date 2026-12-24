"""Rest (PLAN-utility step 5), the planner's prototype of the SCHEDULE: when a rest falls due and how long it is. No game,
no capture is read: only the list of the user's 27 rests that rest_h_when.py wrote (rest\\h\\when.json).

    python tools/brain/rest_p_schedule.py            # -> rest\\p\\schedule.json, prints (about 20 s)

THE USER'S LENGTHS: a lognormal (ln mean, ln sd) of the 27 rests; drawn between LO and the cap, DRAWN AGAIN when outside -
never cut, which would leave three rests in ten at exactly the cap.
THE BANK (proposed): the hunt's time outside rests - play and waits alike - fills it at p / (1 - p) seconds of rest a second,
    p = the share aimed at now, drawn from 5-9 % and drawn again every 30-60 minutes. The next rest's length L is drawn ahead;
    it falls due when the bank holds L x u, u drawn from NOISE, and not before DEAD s of PLAY (`wait` = the share of the time
    outside rests that is waiting: on empty marks). It starts `late` s later (the lull, the way: the bank goes on filling); one in
    `CUT` is cut short by a hit, anywhere in its length. What was rested is taken out of the bank.
THE CHANCE CLOCK (the alternative): a rest after DEAD s + an exponential wait, at the user's own mean play between rests.
BROKEN BOTS for the gate's power: never rests; a clock of 10 minutes +-5 %; every rest 45 s; lengths cut at the cap; twice the
    rate; half the rate.
"""
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(r"F:\dev\maple-corpus\work\utility-plan\rest")
OUT = ROOT / "p"
LO, CAP = 8.0, 90.0
DEAD = 80.0                     # the user's shortest play between two rests: 81.5 s (n 19)
NOISE = (0.3, 1.7)              # wide enough that play and the next length go together as loosely as the user's (rho 0.61; 0.46)
BAND = (0.05, 0.09)
WAY = 5.0                       # s a rest costs beside its length (rest_c)
R = np.random.default_rng(5)


def spearman(a, b):
    ra, rb = (np.argsort(np.argsort(v)).astype(float) for v in (a, b))
    return float(np.corrcoef(ra, rb)[0, 1])


def ks(v, m, s, n=4000):
    """The chance that a sample of this size from N(m, s) lies as far from it as `v` (Kolmogorov-Smirnov, simulated)."""
    phi = lambda x: 0.5 * (1 + np.vectorize(math.erf)((x - m) / s / math.sqrt(2)))           # noqa: E731

    def far(x):
        c, k = phi(np.sort(x)), len(x)
        return max((np.arange(1, k + 1) / k - c).max(), (c - np.arange(k) / k).max())
    d = far(v)
    return float(np.mean([far(R.normal(m, s, len(v))) >= d for _ in range(n)]))


def lengths(n, mu, sd, cap=CAP, cut=False):
    if cut:
        return np.clip(np.exp(R.normal(mu, sd, n)), LO, cap)
    out = np.empty(0)
    while len(out) < n:
        v = np.exp(R.normal(mu, sd, 2 * n + 8))
        out = np.r_[out, v[(v >= LO) & (v <= cap)]]
    return out[:n]


CUT = 0.05                      # rests cut short: more than the user's 1 hit in 27
LATE = 25.0                     # s from due to still, at most (drawn evenly)


def hunt(T, mu, sd, kind="bank", play_mean=529.0, wait=0.0):
    """One hunt of T s -> [(start, length, play before it)]."""
    L = lengths(80, mu, sd, cut=kind == "cut")
    if kind == "same":
        L[:] = 45.0
    t, out, k = 0.0, [], 0
    if kind == "never":
        return out
    p, p_until, bank = R.uniform(*BAND), R.uniform(1800, 3600), 0.0
    f = {"double": 2.0, "half": 0.5}.get(kind, 1.0)
    while t < T and k < len(L):
        if kind == "clock":
            play = 600.0 * R.uniform(0.95, 1.05)
        elif kind == "chance":
            play = DEAD + R.exponential(play_mean - DEAD)
        else:
            want, play = L[k] * R.uniform(*NOISE), 0.0
            while True:                                 # the bank fills, the share aimed at may change on the way
                rate = f * p / (1 - p)
                need = max((want - bank) / rate, 0.0)
                if t + play + need <= p_until:
                    bank += need * rate
                    play += need
                    break
                bank += max(p_until - t - play, 0.0) * rate
                play = max(p_until - t, play)
                p, p_until = R.uniform(*BAND), p_until + R.uniform(1800, 3600)
            dead = DEAD / (1 - wait)
            if play < dead:
                bank += (dead - play) * f * p / (1 - p)
                play = dead
            late = R.uniform(0, LATE)
            bank += late * f * p / (1 - p)
            play += late
            if R.random() < CUT:
                L[k] *= R.random()
            bank -= L[k]
        t += play
        if t + L[k] > T:
            break
        out.append((t, float(L[k]), float(play)))
        t += L[k] + WAY
        k += 1
    return out


def share(h, a, b):
    return sum(max(0.0, min(b, t + l) - max(a, t)) for t, l, _ in h) / (b - a)


def q(v, *p):
    return [round(float(x), 3) for x in np.percentile(v, p or (5, 50, 95))]


def rows(hs, T):
    """The numbers the tests would gate, over a set of hunts."""
    pl = np.array([x[2] for h in hs for x in h[1:]])
    ln = np.array([x[1] for h in hs for x in h])
    s = np.array([share(h, 0, T) for h in hs])
    return {"share of a hunt p5/50/95": q(s), "hunts inside 5-9 %": round(float(((s >= .05) & (s <= .09)).mean()), 3),
            "rests an hour": round(len(ln) / len(hs) / (T / 3600), 2),
            "play between p5/50/95": q(pl) if len(pl) else None, "cv of it": round(float(pl.std() / pl.mean()), 2) if len(pl) else None,
            "length p5/50/95": q(ln) if len(ln) else None, "mean": round(float(ln.mean()), 1) if len(ln) else None,
            "sd of ln length": round(float(np.log(ln).std()), 2) if len(ln) else None,
            "at the cap +-0.5 s": round(float((ln > CAP - .5).mean()), 3) if len(ln) else None,
            "rho(play, next length)": round(spearman(pl, np.array([x[1] for h in hs for x in h[1:]])), 2) if len(pl) else None}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = json.load(open(ROOT / "h" / "when.json", encoding="utf-8"))
    ep = d["episodes"]
    ln = np.array([e["s"] for e in ep])
    cap = np.array([e["cap"] for e in ep])
    mu, sd = np.log(ln).mean(), np.log(ln).std(ddof=1)
    res = {"n": len(ln), "ln mean, sd": [round(mu, 3), round(sd, 3)]}
    # ---- the user's own rhythm with the cap: what share does it give
    play_h = sum(c["play_min"] for c in d["captures"].values()) / 60
    rate = len(ln) / play_h
    keep = ln[ln <= CAP]
    drawn = lengths(200000, mu, sd)
    res["the user"] = {"rests an hour of play": round(rate, 2), "mean play a rest, s": round(3600 / rate), "mean length": round(float(ln.mean()), 1),
                       "share": round(float(ln.sum() / (ln.sum() + play_h * 3600)), 3), "lengths over the cap": int((ln > CAP).sum()),
                       "mean of those under it": round(float(keep.mean()), 1), "mean drawn under it": round(float(drawn.mean()), 1),
                       "share at the user's rate with drawn lengths": round(float(drawn.mean() * rate / (3600 + drawn.mean() * rate)), 3)}
    for c in (60, 90, 120, 180, 430):
        m = lengths(200000, mu, sd, cap=c).mean()
        res["the user"][f"cap {c}: mean length, share at the user's rate"] = [round(float(m), 1), round(float(m * rate / (3600 + m * rate)), 3)]
    # ---- fitted on some captures, graded on the others
    host = np.isin(cap, ("REF", "JJ2", "SP"))
    for a, b, name in ((host, ~host, "host -> card"), (~host, host, "card -> host")):
        m, s = np.log(ln[a]).mean(), np.log(ln[a]).std(ddof=1)
        res[f"lengths, {name}"] = {"n": [int(a.sum()), int(b.sum())], "ln mean, sd": [round(m, 2), round(s, 2)], "KS p on the others": round(ks(np.log(ln[b]), m, s), 2)}
    # ---- the hunts
    T = 165 * 60.0
    for kind in ("bank", "chance", "never", "clock", "same", "cut", "double", "half"):
        hs = [hunt(T, mu, sd, kind, 3600 / rate) for _ in range(1500)]
        r = rows(hs, T)
        r["share of its hours p5/50/95"] = q([share(h, a * 3600, (a + 1) * 3600) for h in hs for a in (0, 1)])
        res[f"{kind}, 165 min"] = r
    for w in (0.5, 0.8):
        r = rows([hunt(T, mu, sd, wait=w) for _ in range(1500)], T)
        res[f"bank, 165 min, {w:.0%} of the time waiting"] = {k: r[k] for k in ("share of a hunt p5/50/95", "hunts inside 5-9 %", "rests an hour")}
    res["the simulator's row: 8 hunts of 60 min pooled inside 5-9 %"] = {
        k: round(float(np.mean([.05 <= np.mean([share(hunt(3600.0, mu, sd, k), 0, 3600) for _ in range(8)]) <= .09 for _ in range(400)])), 3)
        for k in ("bank", "double", "half", "never")}
    # ---- what a short live run holds
    for m in (10, 20, 60):
        hs = [hunt(m * 60.0, mu, sd) for _ in range(3000)]
        n = np.array([len(h) for h in hs])
        s = np.array([share(h, 0, m * 60) for h in hs])
        res[f"live {m} min"] = {"rests p5/50/95": q(n), "no rest at all": round(float((n == 0).mean()), 3),
                                "share inside 5-9 %": round(float(((s >= .05) & (s <= .09)).mean()), 3),
                                **{f"{k}: share inside 5-9 %": round(float(np.mean([.05 <= share(hunt(m * 60.0, mu, sd, k), 0, m * 60) <= .09
                                                                                   for _ in range(1500)])), 3) for k in ("double", "half", "clock")}}
    # ---- the user's own windows in the band
    res["the user's captures inside 5-9 %"] = {k: round(v["share"], 3) for k, v in d["captures"].items()}
    json.dump(res, open(OUT / "schedule.json", "w", encoding="utf-8"), indent=1)
    for k, v in res.items():
        print(k)
        for a, b in (v.items() if isinstance(v, dict) else [("", v)]):
            print("    ", a, b)


if __name__ == "__main__":
    main()
