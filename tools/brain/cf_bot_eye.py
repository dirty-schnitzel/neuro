"""EVERY HIT OF THE FOUR RECORDINGS AS SEEN BY EYE (all 91 strips of cf_bot_hits.py looked at, 2026-12-27) and the hits by opportunity. The codes are cf_hits_eye.py's, with one class more:

  R a rope: climbing it or jumping for it, into a mob at its top   T rope's top, up to 1 s out of the rope   D landing from another floor (to 0.5 s after)
  JM jump-shot travelling   JP in place   HM hop without a shot, travelling   G standing (shooting or not)   W walking
  O our HEAD in a mob on the floor ABOVE, in a jump from a floor about 125 px lower (JM or JP or a hop: `O`)
  U we went into it, M it came to us, B both       a = within 2.5 s of the hit before

    python tools/brain/cf_bot_eye.py        -> careful/bot/eye.json, eye.txt

OPPORTUNITIES by the user's definitions (cf_hits_eye.opps), a hit counted by its contact:
  climb out   a rope left at its top going up. mob there = 0.45 s before, a live body within 15 px of the rope's x, feet within 40 px of the floor. hit -0.7..+1.0 s round the exit.
  rope tries  climb outs + the grabs thrown back by a hit (the eye's R with no exit within 1 s)
  way down    a flight without a rope to a floor over 5 px lower. mob there = at the landing a live body within 15 px of our x, feet within 40 px. hit -0.4..+0.5 s round the landing.
              unseen = at the take-off the landing point lies under y 700 of the screen
"""
import collections
import json
import sys

import cf_bot_lib as B
import numpy as np

EYE = dict(
    L1="D/B G/M D/U D/U R/U D/M JM/M D/U D/M R/U JM/B G/M O/U D/U T/M W/U O/U",
    HH="T/M JM/U R/U R/U G/B JM/U R/U JM/U R/U G/M W/U G/M JM/U W/M G/M G/M JP/M JM/B D/U D/U G/M JM/U JM/U JM/U JM/B JM/B JM/U JM/U JM/U JM/B JP/M JP/M JM/U JM/B JM/B",
    K1="T/M R/U O/U T/U JM/M T/B R/M JM/M JP/M O/U R/U D/U D/U R/M R/U G/M D/M D/U R/U D/B R/M D/U D/U D/U O/U O/U T/U",
    N5="JM/U HM/U G/M JM/B JM/B JP/B JM/B JM/U D/U JP/M D/U JP/M")
NAME = dict(R="on / at a rope, mob at its top", T="rope's top (to 1 s)", D="landing from another floor", JM="jump-shot travelling", JP="jump-shot in place", O="jump into a mob on the floor above",
            G="standing", W="walking", HM="hop travelling")
RULE = {"on a rope": "R", "rope's top": "T", "landing down": "D", "jump-shot travelling": "JM", "jump-shot in place": "JP", "hop travelling": "H", "hop in place": "H", "standing": "G", "walking": "W"}
OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(v) for v in a))


def load(s):
    z = B.S(s)
    c = EYE[s].split()
    assert len(c) == len(z.hits), (s, len(c), len(z.hits))
    last = -9
    for h, v in zip(z.hits, c):
        h["eye"], h["ewho"] = v.split("/")
        h["after"] = h["t"] - last <= 2.5
        last = h["t"]
    return z


def there(z, i, x, y, gap=15.0):
    return any(m[5] in ("live", "hit", "tentative", "hidden") and abs(m[2] - x) - m[4] <= gap and abs(m[3] - y) < 40 for m in z.mobs[i])


def opps(z):
    T = z.T
    ht = [h["t"] for h in z.hits]
    got = lambda a, b: any(a <= t <= b for t in ht)  # noqa: E731
    o = collections.defaultdict(list)
    for e in z.E:
        if e["top"] and e["up"] and z.play[e["i"]]:
            i = z.at(e["t"] - 0.45)
            near = min((max(0.0, abs(m[2] - e["x"]) - m[4]) for m in z.mobs[i] if m[5] in B.LIVE and abs(m[3] - e["ytop"]) < 40), default=999.0)
            o["climb out"].append(dict(t=e["t"], mob=there(z, i, e["x"], e["ytop"]), gap=near, hit=got(e["t"] - 0.7, e["t"] + 1.0), hang=e["on"]))
    for f in z.F:
        if f["rope"] or f["a"] == f["b"] or f["dy"] <= 5 or f["b"] < 0 or not z.play[f["i0"]]:
            continue
        i, j = f["i0"], f["land"]
        cam = z.cam[i]
        o["way down"].append(dict(t=f["t0"], mob=there(z, j, z.x[j], z.y[j]), land=float(T[j]), hit=got(T[j] - 0.4, T[j] + 0.5), unseen=bool(z.y[j] - cam[1] > 700), dy=f["dy"], shot=f["shot"],
                                  meant=there(z, i, z.x[j], z.y[j])))
    # the hits by eye put to their opportunity: a D hit to the nearest way down within 1.3 s, an R or T hit to the nearest climb out (none: a grab thrown back = one more try)
    for v in o.values():
        for q in v:
            q["hit"] = False
    for h in z.hits:
        k = "way down" if h["eye"] == "D" else "climb out" if h["eye"] in "RT" else None
        if k is None:
            continue
        c = min((q for q in o[k] if not q["hit"] and abs(q.get("land", q["t"]) - h["t"]) < 1.3), key=lambda q: abs(q.get("land", q["t"]) - h["t"]), default=None)
        if c is None:
            c = dict(t=h["t"], mob=True, hang=0.0, grab=True, unseen=False, dy=0, shot=False, meant=False)
            o[k].append(c)
        c["hit"] = True
        c["mob"] = c["mob"] or h["eye"] in "RD"
    return o


def main():
    Z = {s: load(s) for s in ("L1", "K1", "HH", "N5")}
    res = {}
    for s, z in Z.items():
        ag = [RULE.get(h["sit"], "?")[0] == h["eye"][0] for h in z.hits]
        pr(f"{s} {B.WHO[s]:22} play {60 * z.play_h:5.1f} min  hits {len(z.hits)} = {len(z.hits) / z.play_h:.1f}/h  HP/h {sum(h['size'] for h in z.hits) / z.play_h:.0f}  EXP steps {len(z.exp)} = {len(z.exp) / z.play_h / 60:.1f}/min  hits a step {len(z.hits) / len(z.exp):.3f}"
           f"  HP a hit {np.mean([h['size'] for h in z.hits]):.0f}  hidden by a potion {sum(bool(h['hidden']) for h in z.hits)}  rule = eye {sum(ag)}/{len(ag)}")
        res[s] = dict(play_min=60 * z.play_h, hits=[{k: v for k, v in h.items()} for h in z.hits], steps=len(z.exp))
    pr(f"\n{'situation (by eye)':36}" + "".join(f"{s + ' n  /h  HP/h':>20}" for s in Z))
    for k, nm in NAME.items():
        pr(f"{nm:36}" + "".join(f"{sum(h['eye'] == k for h in z.hits):8}{sum(h['eye'] == k for h in z.hits) / z.play_h:6.1f}{sum(h['size'] for h in z.hits if h['eye'] == k) / z.play_h:6.0f}" for z in Z.values()))
    for w in "UMB":
        pr(f"who {w:32}" + "".join(f"{sum(h['ewho'] == w for h in z.hits):8}{sum(h['ewho'] == w for h in z.hits) / z.play_h:6.1f}      " for z in Z.values()))
    pr(f"{'within 2.5 s of the hit before':36}" + "".join(f"{sum(h['after'] for h in z.hits):8}{'':12}" for z in Z.values()))
    five = {s: [sum(1 for h in z.hits if a <= h["t"] / 60 < a + 5) for a in range(0, int(z.T[-1] / 60) + 1, 5)] for s, z in Z.items()}
    pr("hits by 5 minutes of the clock", five)
    pr("")
    for s, z in Z.items():
        o = opps(z)
        res[s]["opps"] = o
        grabs = sum(bool(q.get("grab")) for q in o["climb out"])
        n = lambda v: f"{sum(q['hit'] for q in v)} of {len(v)}" + (f" ({sum(q['hit'] for q in v) / len(v):.0%})" if v else "")  # noqa: E731
        v = o["climb out"]
        pr(f"{s} climb out: all {n(v)}; mob there {n([q for q in v if q['mob']])}; not {n([q for q in v if not q['mob']])}; grabs thrown back by a hit, no exit: {grabs}; {len(v) / z.play_h:.0f} exits/h; seconds on the rope p50/90/max {np.round(np.percentile([q['hang'] for q in v], [50, 90, 100]), 2)}"
           f"; with a mob there {np.round(np.percentile([q['hang'] for q in v if q['mob']] or [0], [50, 90, 100]), 2)}")
        v = o["way down"]
        pr(f"{s} way down: all {n(v)}; mob there {n([q for q in v if q['mob']])}; not {n([q for q in v if not q['mob']])}; landing unseen at the take-off {n([q for q in v if q['unseen']])}, in view {n([q for q in v if not q['unseen']])}; {len(v) / z.play_h:.0f}/h"
           f"; over 100 px down {n([q for q in v if q['dy'] > 100])}; with a shot in the flight {n([q for q in v if q['shot']])}; a mob already at the landing place at the take-off {n([q for q in v if q['meant'] and not q['unseen']])}")
    (B.OUT / "eye.json").write_text(json.dumps(res, indent=1, default=lambda q: q.item() if hasattr(q, "item") else str(q)), encoding="utf-8")
    (B.OUT / "eye.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
