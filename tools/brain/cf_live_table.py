"""THE HITS OF THE BOT'S HUNT (SW) BESIDE THE USER'S (CF, K3): by situation (by eye), kind of mob, who came to whom, floor; the shots and their hit rate; rope exits and ways down; the time.

    python tools/brain/cf_live_table.py       -> careful/live/table.txt, table.json

EYE     all 73 strips looked at (cf_live_hits.py), cf_hits_eye.py's codes. R T D JM JP HM HP G W / U M B. JM and JP for SW: the flight's own sideways speed (`go`, cf_bot_shots.py)
SHOTS   cf_bot_shots.shots, the three alike: flights with a cast that start and end on one floor (or were cut by a hit); d = the forecast gap at the take-off to the nearest surviving body
        at the landing, g = the real one; ground shots = casts with no flight
"""
import collections
import json

import cf_live_hits as H
import cf_live_lib as V
import numpy as np

import cf_bot_eye as E
import cf_bot_shots as SH

B = V.B
SWEYE = """D/B JM/U JM/U JM/B G/M G/M T/M JP/U JM/U JM/U G/M JP/U JP/M JM/U JP/U JM/M G/M G/M D/U JM/U W/U JP/M JM/U JP/M JM/U G/M D/U G/M D/U JP/U
JM/U JP/M JP/M R/M JP/M JM/U JM/M JM/U JM/U D/U D/U JM/U JM/U JP/M JM/U R/M JM/U G/M D/U JP/U T/U G/M W/B T/M JP/M JM/U JM/U T/U JM/U JM/M
JP/B JM/U JP/U JM/M JM/U T/U D/U JM/U JM/M JM/U JM/U JM/U JM/M""".split()
JOIN = {60: 17, 83: 47, 100: 96}
FL = {17: "ground", 50: "50", 47: "47 (dead end)", 96: "96", 37: "37", 43: "43 top"}
NAME = dict(R="on a rope, mob at its top", T="rope's top (first second)", D="landing from another floor", JM="jump-shot travelling", JP="jump-shot in place", HM="hop travelling", HP="hop in place", G="standing", W="walking")
OUT = []
_z = {}


def pr(*a):
    print(*a, flush=True)
    OUT.append(" ".join(str(v) for v in a))


def load(s):
    if s not in _z:
        z = H.load() if s == "SW" else V.S(s)
        if s == "SW":
            assert len(SWEYE) == len(z.hits), (len(SWEYE), len(z.hits))
            for h, c in zip(z.hits, SWEYE):
                h["eye"], h["ewho"] = c.split("/")
        else:
            for h in z.hits:
                i = z.at(h["t"])
                h["floor"] = next((int(z.fl[q]) for q in range(i, max(0, i - 180), -1) if z.fl[q] >= 0), -1)
        last = -9
        for h in z.hits:
            h["fl"] = JOIN.get(h["floor"], h["floor"])
            h["after"] = h["t"] - last <= 2.5
            last = h["t"]
        z.fj = np.array([JOIN.get(int(f), int(f)) for f in z.fl])
        k = -1
        z.cur = np.empty(len(z.fj), int)
        for i, f in enumerate(z.fj):                       # the floor last stood on
            k = f if f >= 0 else k
            z.cur[i] = k
        z.dt = np.diff(np.r_[z.T, z.T[-1]])
        z.dt[(z.dt > 0.5) | ~z.play] = 0
        _z[s] = z
    return _z[s]


E.load = load


def rate(z, v):
    return f"{len(v):5}{len(v) / z.play_h:7.1f}{sum(h['size'] for h in v) / z.play_h:7.0f}"


def main():
    Z = {s: load(s) for s in ("SW", "CF", "K3")}
    res = {}
    for s, z in Z.items():
        ex = sum(e for _, e in z.exp)
        pr(f"{s} {B.WHO[s]:14} play {z.play_h * 60:.1f} min, hits {len(z.hits)} = {len(z.hits) / z.play_h:.0f}/h, a kill {len(z.hits) / len(z.exp):.3f}; HP lost/h {sum(h['size'] for h in z.hits) / z.play_h:.0f}; kills {len(z.exp)} = {len(z.exp) / z.play_h / 60:.1f}/min; "
           f"EXP/h {ex / z.play_h:.0f}; casts {len(z.casts)} = {len(z.casts) / z.play_h / 60:.1f}/min; EXP a cast {ex / len(z.casts):.1f}; hits per 100 casts {100 * len(z.hits) / len(z.casts):.1f}")
        five = [sum(1 for h in z.hits if a <= h["t"] / 60 < a + 5) for a in range(0, int(z.T[-1] / 60) + 1, 5)]
        pr("   hits by 5 minutes", five, "within 2.5 s of the one before", sum(h["after"] for h in z.hits))
    pr(f"\n{'by eye: n, an hour, HP an hour':34}" + "".join(f"{s:>19}" for s in Z))
    for k, nm in NAME.items():
        pr(f"{nm:34}" + "".join(rate(z, [h for h in z.hits if h["eye"] == k]) for z in Z.values()))
    pr(f"{'in the air of a shot (JM + JP)':34}" + "".join(rate(z, [h for h in z.hits if h["eye"] in ("JM", "JP")]) for z in Z.values()))
    for w, nm in (("U", "we went into it"), ("M", "it came to us"), ("B", "both")):
        pr(f"{nm:34}" + "".join(rate(z, [h for h in z.hits if h["ewho"] == w]) for z in Z.values()))
    for k in (29, 18):
        pr(f"{V.KIND[k]:34}" + "".join(rate(z, [h for h in z.hits if h["ekind"] == k]) for z in Z.values()))
    pr("\nfloor: share of play %, casts, hits, hits an hour OF ITS OWN time")
    for f, nm in FL.items():
        c = []
        for z in Z.values():
            t = z.dt[z.cur == f].sum()
            n = sum(h["fl"] == f for h in z.hits)
            m = sum(z.cur[z.at(q["t"])] == f for q in z.casts)
            c.append(f"{100 * t / z.dt.sum():6.0f}%{m:5}{n:4}{n / max(t, 1) * 3600:6.0f}")
        pr(f"{nm:16}" + "   ".join(c))
    pr("\nshots")
    for s in Z:
        z, Q = SH.shots(s)
        G, P = [q for q in Q if q["go"]], [q for q in Q if not q["go"]]
        z.Q = Q
        n = len(z.casts)
        gr = sum(c["kind"] == "ground" for c in z.casts)
        m = z.play_h * 60
        pr(f"{s}: a minute: travelling {len(G) / m:.1f} (backward {sum(q['back'] for q in G) / m:.1f}), in place {len(P) / m:.1f}, ground {gr / m:.1f}, others {(n - len(G) - len(P) - gr) / m:.1f}; share {len(G) / n:.0%} / {len(P) / n:.0%} / {gr / n:.0%}; "
           f"hits a shot: travelling {sum(q['hit'] for q in G)} of {len(G)} = {sum(q['hit'] for q in G) / len(G):.1%}, in place {sum(q['hit'] for q in P)} of {len(P)} = {sum(q['hit'] for q in P) / len(P):.1%}")
        for nm, v in (("travelling", G), ("in place", P)):
            for a, b, t in ((0, 30, "<30"), (30, 60, "30-60"), (60, 100, "60-100"), (100, 1e9, ">100")):
                w = [q for q in v if a <= q["d"] < b]
                r = [q for q in v if a <= q["g"] < b]
                pr(f"     {nm:10} gap {t:7} forecast {len(w):4} = {len(w) / len(v):4.0%}, hit {sum(q['hit'] for q in w):3} = {sum(q['hit'] for q in w) / max(1, len(w)):4.0%} | real {len(r):4} = {len(r) / len(v):4.0%}, hit {sum(q['hit'] for q in r):3} = {sum(q['hit'] for q in r) / max(1, len(r)):4.0%}")
        pr("     not matched to a shot:", [(h.get("n"), round(h["t"], 1), h["eye"]) for h in z.hits if h["eye"] in ("JM", "JP") and not h.get("used")])
        res[s] = dict(G=len(G), P=len(P), hG=sum(q["hit"] for q in G), hP=sum(q["hit"] for q in P))
    pr("\nrope exits and ways down (cf_bot_eye.opps)")
    for s, z in Z.items():
        o = E.opps(z)
        n = lambda v: f"{sum(q['hit'] for q in v)} of {len(v)}" + (f" ({sum(q['hit'] for q in v) / len(v):.0%})" if v else "")  # noqa: E731
        for k in ("climb out", "way down"):
            v = o[k]
            pr(f"{s} {k}: {len(v) / z.play_h:.0f}/h; hit {n(v)}; mob there {n([q for q in v if q['mob']])} = {sum(q['mob'] for q in v) / z.play_h:.0f}/h; none there {n([q for q in v if not q['mob']])}")
        v = o["way down"]
        pr(f"{s}    way down, landing under the picture at the take-off {n([q for q in v if q['unseen']])}, in view {n([q for q in v if not q['unseen']])}; hang on the rope s p50/90/max {np.round(np.percentile([q['hang'] for q in o['climb out']], [50, 90, 100]), 1)}")
    pr("\ntime: seconds a minute of play in each situation (cf_bot_lib._label)")
    for k in sorted({k for z in Z.values() for k in z.secs}, key=lambda k: -Z["SW"].secs.get(k, 0)):
        pr(f"{k:22}" + "".join(f"{z.secs.get(k, 0) / z.play_h / 60:8.2f}" for z in Z.values()))
    (V.LIVE_DIR / "table.txt").write_text("\n".join(OUT), encoding="utf-8")
    (V.LIVE_DIR / "hits.json").write_text(json.dumps({s: [{k: v for k, v in h.items()} for h in z.hits] for s, z in Z.items()}, default=lambda q: q.item() if hasattr(q, "item") else str(q), indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
