"""THE HITS OF CF AND K3 AS SEEN BY EYE (all 124 strips of cf_hits.py looked at, 2026-12-27) and the rates of hits per opportunity.

    python tools/brain/cf_hits_eye.py        -> careful/hits_eye.json, careful/hits_eye.txt (prints)

A code a hit: situation / who / the move that would have avoided it.
  R rope (climbing into a mob at the top)   T rope's top (up to 1 s out of the rope)   D landing from another floor (to 0.5 s after)
  JM jump-shot travelling   JP jump-shot in place   HM / HP a hop without a shot, travelling / in place   G on the ground, standing (shooting or not)
  W walking (approach or to an exit)
  U we went into it   M it came to us   B both
  wait = stay on the rope until the mob is off the top   spot = the mob was in view where he landed: another place or moment
  stop = shoot or hop without travelling, the mob ahead was alive and in view   step = a mob in view for 0.5 s or more came: move off it earlier
  none = nothing to see in time (it faded in on us, came out of the grass, or the landing place was below the screen)
OPPORTUNITIES (each side alike; touched = a damage number or MISS, cf_touch.py)
  climb out     a rope left at its top. mob there = 0.45 s before (our head at the floor) a live body within 15 px of the rope's x, feet within 40 px of the
                floor; touched -0.7..+1.0 s round the exit
  way down      a way to a lower floor without a rope. unseen = at the take-off the landing point lies under y 700 of the screen; mob there = a live body within
                15 px of our x at the landing; touched -0.4..+0.5 s round it (the tag is seen again up to 0.3 s after the landing; a mob
                below the screen is not tracked yet, so "mob there" is too low for the unseen ones). A landing hidden in the grass: the take-off + the flight by the game's fall
  jump-shot     a same-floor flight with a cast: travelling = 0.35 of a full jump or more (mv_s2_lib). mob there = the same at the landing meant (the take-off + 0.60 s at most);
                touched from 0.1 s after the take-off to 0.3 s after the landing
"""
import collections
import json

import cf_lib as L
import numpy as np

import cf_hits as CH

EYE = {
    "K3": """JM/U/stop JP/B/step JM/M/step G/M/step W/U/stop R/U/wait D/U/spot JP/M/step R/B/wait JM/U/stop JP/M/step
D/U/spot D/M/none D/M/none R/M/wait G/M/step R/M/wait D/U/spot JM/U/stop D/U/spot R/M/wait
D/M/none R/M/wait JM/U/stop JM/M/step JP/M/step G/M/step R/M/wait G/M/step R/U/wait T/U/spot
JP/M/step JM/U/stop D/U/spot G/M/step D/B/none JM/B/stop JM/U/stop JP/M/step HM/U/step JM/M/step
JM/B/stop D/U/spot JM/U/stop JM/U/stop T/U/stop JP/B/step JP/B/step JM/U/stop R/U/wait JM/U/stop
D/M/none JM/B/step D/M/none JM/M/step JM/U/stop R/M/wait D/M/none D/M/step G/M/step JM/U/stop
G/M/step JM/U/stop D/M/none D/U/spot W/B/step JM/M/step D/M/none G/M/step R/M/wait JM/U/stop
G/M/step D/U/spot JM/M/step JM/U/stop W/B/step D/M/none JM/M/step JM/B/stop R/M/wait D/U/spot
JM/U/stop D/U/spot G/M/none JP/M/none""",
    "CF": """W/U/step JM/U/stop JM/U/stop D/U/spot JM/B/stop JM/M/step HP/M/step JP/M/step JM/U/stop JM/U/stop
D/M/none JP/B/step R/U/wait R/M/wait JM/U/stop D/U/spot HP/M/step T/U/none R/U/wait HM/B/stop
W/U/stop D/U/spot R/M/wait HM/M/step JP/M/step D/M/none JP/M/none JM/U/stop JM/U/stop T/U/spot
JM/M/step JM/M/step HM/U/stop G/M/step R/U/wait T/U/stop D/U/spot JP/U/step JM/U/stop"""}
SIT = dict(R="on a rope", T="rope's top", D="landing down", JM="jump-shot travelling", JP="jump-shot in place", HM="hop travelling", HP="hop in place",
           G="standing", W="walking")
AUTO = {"rope": "R", "rope's top": "T", "landing down": "D", "jump-shot": "J", "hop": "H", "shooting": "G", "standing": "G", "approach": "W", "to the exit": "W"}
OUT = []


def pr(*a):
    print(*a)
    OUT.append(" ".join(str(x) for x in a))


def there(h, i, x, y, gap=15.0):
    return any(m[5] in ("live", "hit", "tentative", "hidden") and abs(m[2] - x) - CH.HALF[m[1]] <= gap and abs(m[3] - y) < 40 for m in h.cp.mobs[i])


def opps(h):
    a, cp, T = h.a, h.cp, h.T
    tch = [(e["t"], e["kind"]) for e in h.touch if e["kind"] in ("hit", "miss")]
    seen = {e[0] for e in tch}
    # a hit with no number read: by its time
    tch += [(z["t"], "hit") for z in h.hits if z["by"] != "number" and not any(abs(z["t"] - t) < 0.5 for t in seen)]

    def got(t0, t1):
        k = [k for t, k in tch if t0 <= t <= t1]
        return dict(touched=bool(k), hit="hit" in k)
    tops = {-1 - k: float(v) for k, v in enumerate(a.g.rope_top)}
    xs = {-1 - k: float(v) for k, v in enumerate(a.g.rope_x)}
    R = collections.defaultdict(list)
    for z in h.ex:
        if z["top"]:
            i = cp.at(z["t"] - 0.45)
            R["climb out"].append(dict(t=z["t"], mob=there(h, i, xs[z["rope"]], tops[z["rope"]]), **got(z["t"] - 0.7, z["t"] + 1.0)))
    for x in a.X:
        if x["ropes"] or x["dy"] <= 5:
            continue
        i0 = x["i0"]
        land = x["t1"]
        if x["b"] == L.GROUND or x["s"] > 1.4:
            land = min(land, x["t0"] + CH.flight_s(x["dy"], x["kind"].startswith("jump")) + 0.05)
        j = cp.at(land)
        yl = float(h.y[x["i1"]])
        cam = cp.cam[i0]
        R["way down"].append(dict(t=x["t0"], land=float(land), unseen=bool(yl - cam[1] > 700), kind=x["kind"], a=x["a"], b=x["b"],
                                  mob=there(h, j, float(h.x[j]), yl), **got(land - 0.4, land + 0.5)))
    for c in h.d.casts:
        if c["kind"] in ("jump", "place") and c.get("flight"):
            t = min(c["flight"][1], c["flight"][0] + 0.60)         # a hit in the air throws us on: the landing meant
            j = cp.at(t)
            R["jump-shot travelling" if c["kind"] == "jump" else "jump-shot in place"].append(
                dict(t=c["t"], mob=there(h, j, float(h.x[j]), float(h.y[j])), **got(c["flight"][0] + 0.1, t + 0.3)))
    return R


def main():
    res = {}
    HS = {s: CH.H(s) for s in ("K3", "CF")}
    play = {}
    for s, h in HS.items():
        code = [c.split("/") for c in EYE[s].split()]
        assert len(code) == len(h.hits), (s, len(code), len(h.hits))
        play[s] = float(h.a.dt[h.d.play].sum()) / 3600
        prev = -9.0
        for z, c in zip(h.hits, code):
            z["eye"], z["ewho"], z["move"] = c
            z["after"] = z["t"] - prev <= 2.5
            prev = z["t"]
        same = [(z["eye"][0] == AUTO.get(z["base"], "?")) for z in h.hits]
        pr(f"{s}: the rule's situation agrees with the eye on {sum(same)} of {len(same)}")
        res[s] = dict(play_h=play[s], hits=[{k: v for k, v in z.items() if k != "pages"} for z in h.hits])
    pr(f"\n{'situation (by eye)':24}{'K3 n share /h HP/h':>28}{'CF n share /h HP/h':>30}   ratio /h")
    for k, nm in SIT.items():
        v = {s: [z for z in HS[s].hits if z["eye"] == k] for s in HS}
        r = {s: len(v[s]) / play[s] for s in HS}
        pr(f"{nm:24}" + "".join(f"{len(v[s]):8} {len(v[s]) / len(HS[s].hits):5.0%} {r[s]:6.1f} {sum(z['size'] for z in v[s]) / play[s]:7.0f}" for s in HS)
           + f"   {r['CF'] / r['K3'] if r['K3'] else float('nan'):.2f}")
    for key, names in (("ewho", "U M B"), ("move", "wait spot stop step none"), ("after", None), ("kind", None)):
        pr("")
        for k in names.split() if names else sorted({z[key] for h in HS.values() for z in h.hits}):
            n = {s: sum(z[key] == k for z in HS[s].hits) for s in HS}
            pr(f"{key} {k!s:6}" + "".join(f"   {s} {n[s]:3} {n[s] / len(HS[s].hits):4.0%} {n[s] / play[s]:5.1f}/h" for s in HS))
    for s, h in HS.items():
        pr(f"\n{s} situation x mob kind x move", dict(collections.Counter((z["eye"], "Lig" if z["kind"] == 29 else "Nec", z["move"]) for z in h.hits).most_common()))
        for w in ("U", "M", "B"):
            v = [z["near"] for z in h.hits if z["ewho"] == w and z["near"] is not None]
            u = [z["seen"] for z in h.hits if z["ewho"] == w and z["seen"] is not None]
            pr(f"  {s} who {w}: near before the hit p10/50/90 {np.round(np.percentile(v, [10, 50, 90]), 2)}  seen {np.round(np.percentile(u, [10, 50, 90]), 2)} (cut at 12 s) n {len(v)}")
    pr("")
    for s, h in HS.items():
        R = opps(h)
        res[s]["opps"] = R
        for k in ("climb out", "way down", "jump-shot travelling", "jump-shot in place"):
            v = R[k]
            for nm, w in [("all", v), ("mob there", [z for z in v if z["mob"]]), ("no mob there", [z for z in v if not z["mob"]])] + (
                    [("from the top floor 43", [z for z in v if z["a"] == 43]), ("  from 43, mob there", [z for z in v if z["a"] == 43 and z["mob"]]), ("landing unseen at the take-off", [z for z in v if z["unseen"]]), ("  unseen, mob there", [z for z in v if z["unseen"] and z["mob"]]),
                     ("landing in view", [z for z in v if not z["unseen"]]), ("  in view, mob there", [z for z in v if not z["unseen"] and z["mob"]])] if k == "way down" else []):
                n = len(w)
                pr(f"{s} {k:21} {nm:31} n {n:4} ({n / play[s]:6.1f}/h)  touched {sum(z['touched'] for z in w):3} {sum(z['touched'] for z in w) / max(1, n):6.1%}"
                   f"  hit {sum(z['hit'] for z in w):3} {sum(z['hit'] for z in w) / max(1, n):6.1%}")
        pr(f"{s} ways down by kind", dict(collections.Counter(z["kind"] for z in R["way down"])), "to", dict(collections.Counter(z["b"] for z in R["way down"])))
    (L.CAREFUL / "hits_eye.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    (L.CAREFUL / "hits_eye.txt").write_text("\n".join(OUT), encoding="utf-8")


if __name__ == "__main__":
    main()
