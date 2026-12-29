"""Movement plan, S2: ONE RULE FOR STAYING - is the next cast made from the same spot (30 px, the same floor)? One moment = a cast that
hit, with a live mob left on OUR LEVEL (its feet within 40 px of our ground) inside the reach (the target itself when it lives).

    python tools/brain/mv_s2_stay.py       -> S2/stay_rule.json, S2/stay_rule.txt

Inputs (all known to a bot at the swing's end; none says what the user's hands were doing):
  geo    the nearest mob on the level (in reaches: under .25, .25-.5, over .5), mobs on the level (1, 2, 3+), on both sides of us,
         our floor's length (log)
  tough  a mob of 2+ blows among them (its kind's mean hitting casts a kill >= 1.5, this recording's)
  blows  the most casts any of them still takes (log; the kind's mean less the hits it has, not under 1)
  kmax   the most casts a KILL of any of their kinds takes, hits already landed not taken off (log)
  lives  the target is alive
Logit, fitted on every OTHER family of recordings (mv_s2_rule.FAMILY), graded on this one: the share it predicts beside the
real one and its 90 % interval (60-second blocks), the loss, and the loss of the recording's own bare share. Then ONE fit on all.
`kill`: only the moments after a kill (the table of mv_s2_spot.py). K3g / K3r: K3's ground / raised floors; K4: its two platforms.
"""
import json

import numpy as np

import mv_s2_kinds as SK
import mv_s2_lib as L
import mv_s2_rule as RU
import mv_s2_tables as TB

S = ["REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3", "JJ2"]


def moments(s):
    d, _, _, doomed = SK.prepare(s, False)
    a, cp = d.a, d.a.cp
    rid = lambda k: d.root.get(k, k)  # noqa: E731
    K = {}
    for i in d.info["KD"]:
        z = [k["sure"] for k in d.kills if k["mob"] is not None and k["chain"] and k["ekind"] == i]
        K[i] = float(np.mean(z)) if z else 1.0
    had, out = {}, []
    for c in d.casts:
        if c["how"] in ("kill", "react"):
            had[c["tg"]] = had.get(c["tg"], 0) + 1
        e = c["nx"]
        if not c["on"] or e is None or not e["ok"] or c["how"] not in ("kill", "react"):
            continue
        i = a.ix(min(c["t"] + c["sw"], e["t"]))
        if not np.isfinite(a.x[i]):
            continue
        lv = [m for m in cp.mobs[i] if m[5] in L.LIVE and doomed.get(rid(m[0]), 1e9) > c["t"] + 1e-6 and abs(m[2] - a.x[i]) <= d.R
              and abs(m[3] - c["gy"]) <= 40]
        if not lv:
            continue
        dx = [(m[2] - a.x[i]) / d.R for m in lv]
        o = a.outl.get(c["floor"], (0, 600))
        out.append(dict(y=int(c["spot"]), blk=int(c["t"] // 60), near=min(map(abs, dx)), n=len(lv), both=int(min(dx) < 0 < max(dx)), len=np.log(max(o[1] - o[0], 100) / 600),
                        tough=int(any(K[m[1]] >= 1.5 for m in lv)), blows=float(np.log(max(max(1.0, K[m[1]] - had.get(rid(m[0]), 0)) for m in lv))),
                        kmax=float(np.log(max(K[m[1]] for m in lv))),
                        lives=int(c.get("kill") is None), floor=c["floor"], t=c["t"], s=s))
    return out


def X(R, what):
    f = [[1, r["near"] < .25, .25 <= r["near"] < .5, r["n"] == 2, r["n"] >= 3, r["both"], r["len"]] for r in R]
    for k in what:
        f = [v + [r[k]] for v, r in zip(f, R)]
    return np.array(f, float)


def fit(x, y, w, l2=1.0):
    mu, sd = x.mean(0), x.std(0)
    mu[0], sd[0] = 0, 1
    sd[sd < 1e-6] = 1
    z, b = (x - mu) / sd, np.zeros(x.shape[1])
    w = w / w.sum() * len(y)
    R = np.eye(len(b)) * l2
    R[0, 0] = 0
    for _ in range(50):
        p = 1 / (1 + np.exp(-z @ b))
        g = z.T @ (w * (p - y)) + R @ b
        b -= np.linalg.solve((z * (w * p * (1 - p))[:, None]).T @ z + R + 1e-9 * np.eye(len(b)), g)
    raw = b / sd
    raw[0] = b[0] - (b[1:] * mu[1:] / sd[1:]).sum()
    return raw


prob = lambda x, b: 1 / (1 + np.exp(-x @ b))  # noqa: E731
loss = lambda p, y: float(-(y * np.log(np.clip(p, .02, .98)) + (1 - y) * np.log(1 - np.clip(p, .02, .98))).mean())  # noqa: E731


def main():
    txt, out = [], {}

    def say(t):
        txt.append(t)
        print(t)
    D = {s: moments(s) for s in S}
    D["K4"] = [r for r in D["K4"] if r["floor"] in TB.KEEP["K4"]]
    G = {**{s: D[s] for s in S}, "K3g": [r for r in D["K3"] if r["floor"] == TB.GROUND["K3"]], "K3r": [r for r in D["K3"] if r["floor"] != TB.GROUND["K3"]]}
    W = {"geo": (), "geo+tough": ("tough",), "geo+blows": ("blows",), "geo+kmax": ("kmax",), "kmax+lives": ("kmax", "lives"), "geo+tough+lives": ("tough", "lives"), "geo+blows+lives": ("blows", "lives")}
    for pop, ok in (("kill", lambda r: not r["lives"]), ("every hit", lambda r: True)):
        say(f"\n== after {pop}: the next cast from the same spot, % (fitted on the other families)")
        for g, R in G.items():
            R = [r for r in R if ok(r)]
            if len(R) < 12:
                continue
            s = g[:2] if g[:2] == "K3" else g
            y = np.array([r["y"] for r in R])
            T = [r for z in S if RU.FAMILY[z] != RU.FAMILY[s] for r in D[z] if ok(r)]
            nz = {z: sum(ok(r) for r in D[z]) for z in S}
            w = np.array([1 / np.sqrt(nz[r["s"]]) for r in T])
            yt = np.array([r["y"] for r in T], float)
            line = f"  {g:4s} n {len(R):4d} real {100 * y.mean():3.0f} {SK.ci(y, [r['blk'] for r in R])}  bare loss {loss(np.full(len(y), y.mean()), y):.3f} |"
            res = dict(n=len(R), real=round(100 * float(y.mean()), 1), ci=SK.ci(y, [r["blk"] for r in R]))
            for k, f in W.items():
                if pop == "kill" and "lives" in f:
                    continue
                p = prob(X(R, f), fit(X(T, f), yt, w))
                res[k] = dict(pred=round(100 * float(p.mean()), 1), loss=round(loss(p, y), 3))
                line += f" {k} {100 * p.mean():.0f} ({loss(p, y):.3f})"
            out[f"{pop} {g}"] = res
            say(line)
        say("  ONE fit on all of them:")
        A = [r for s in S for r in D[s] if ok(r)]
        nz = {z: sum(ok(r) for r in D[z]) for z in S}
        w = np.array([1 / np.sqrt(nz[r["s"]]) for r in A])
        ya = np.array([r["y"] for r in A], float)
        for k, f in W.items():
            if pop == "kill" and "lives" in f:
                continue
            b = fit(X(A, f), ya, w)
            names = ["1", "near<.25", "near .25-.5", "2 mobs", "3+ mobs", "both sides", "log(floor/600)", *f]
            say(f"   {k:16s} " + ", ".join(f"{n} {v:+.2f}" for n, v in zip(names, b)))
            say("                    " + "  ".join(f"{g} {100 * np.mean([r['y'] for r in R if ok(r)]):.0f}->{100 * prob(X([r for r in R if ok(r)], f), b).mean():.0f}"
                                                   for g, R in G.items() if sum(ok(r) for r in R) >= 12))
            out[f"{pop} all {k}"] = dict(zip(names, np.round(b, 3).tolist()))
    # K4's middle: by what is left on the level, the blows it still needs
    say("\n== after a KILL, by the most casts a mob left on the level still takes (its kind's mean less its hits)")
    for g, R in G.items():
        line = f"  {g:4s}"
        for lab, lo, hi in (("under 1.5", 0, 1.5), ("1.5-2.5", 1.5, 2.5), ("over 2.5", 2.5, 99)):
            z = [r for r in R if not r["lives"] and lo <= np.exp(r["blows"]) < hi]
            if len(z) >= 8:
                line += f" | {lab}: {100 * np.mean([r['y'] for r in z]):.0f} {SK.ci([r['y'] for r in z], [r['blk'] for r in z])} n {len(z)}"
        say(line)
    (L.OUT / "stay_rule.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (L.OUT / "stay_rule.txt").write_text("\n".join(txt), encoding="utf-8")


if __name__ == "__main__":
    main()
