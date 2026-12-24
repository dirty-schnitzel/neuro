"""Movement plan, wave 2, R2 question 1: which floors the user plays on, and which kills come from them. Definitions: mv_r2_lib.

    python tools/brain/mv_r2_coverage.py REF K1 K2        -> R2/coverage.json, R2/coverage_<s>.png; REF K1 also floor by floor

time      play time (outside rests) whose last floor stood on is this one; `stand` = only the frames inside its stays (hops back
          onto it included). kills from = cast from it; kills at = the killed mob was on it (the tracker's node; a flyer: the
          floor of the spawn point nearest to where it was shot - its distance is printed).
"""
import collections
import json
import sys

import cv2
import numpy as np

from mv_r2_lib import FLY, OUT, bundle, journeys, qs, world  # noqa: F401


def shares(b):
    W = world(b)
    play = ~b.rest
    tot = b.dt[play].sum()
    fl = sorted(set(W.fl.tolist()))
    time = {f: float(b.dt[play & (b.floor == f)].sum() / tot) for f in fl}
    ins = b.stay >= 0
    stand = {f: float(b.dt[play & ins & (b.floor == f)].sum() / tot) for f in fl}
    frm, at, xy, dist = collections.Counter(), collections.Counter(), [], []
    sp = collections.Counter(b.rep.get(int(n), int(n)) for n in W.pn)
    for k in b.kills:
        if k["cast"] is None:
            continue
        c = b.casts[k["cast"]]
        frm[c["floor"]] += 1
        if k["vic"]:
            x, y = b.x[c["i"]], b.y[c["i"]]
            m = next((m for m in b.mobs[min(c["i"] // 6, len(b.mobs) - 1)] if m[0] == k["vic"][0]), None)
            if m is None:
                continue
            f = k["vic"][4]
            if b.s in FLY:
                d = np.hypot(W.px - m[2], W.py - m[3])
                f = b.rep.get(int(W.pn[d.argmin()]))
                dist.append(float(d.min()))
            at[f] += 1
            xy.append((float(m[2]), float(m[3]), float(x), float(y)))
    n, na = sum(frm.values()), sum(at.values())
    visits = collections.Counter(s["node"] for s in b.S if s["tb"] - s["ta"] >= 0)
    rows = [dict(floor=f, x0=round(b.outl[f][0]), x1=round(b.outl[f][1]), y=round(b.outl[f][2]), points=sp.get(f, 0), time=time[f], stand=stand[f],
                 kills_from=frm.get(f, 0) / n, kills_at=at.get(f, 0) / max(1, na), visits=visits.get(f, 0)) for f in fl]
    return dict(rows=rows, n=n, n_at=na, play=float(tot), xy=xy, fly_dist=dist)


def need(v, share):
    c = np.cumsum(sorted(v, reverse=True))
    return int(np.searchsorted(c, share - 1e-9) + 1)


def heat(v, top):
    a = min(1.0, v / top)
    return (int(235 - 215 * a), int(225 - 150 * a), int(215 + 20 * a))


def picture(b, r):
    """floors drawn as bars, thicker and redder with the share of kills cast from them; time and kills written at each"""
    W = world(b)
    vr = W.vr
    x0, y0 = min(vr["left"], int(W.cx.min())) - 40, min(vr["top"], int(W.cy.min())) - 60
    x1, y1 = max(vr["right"], int(W.cx.max())) + 40, max(vr["bottom"], int(W.cy.max())) + 60
    z = min(1.0, 1900 / (x1 - x0))
    P = lambda x, y: (int((x - x0) * z), int((y - y0) * z) + 50)  # noqa: E731
    im = np.full((int((y1 - y0) * z) + 60, int((x1 - x0) * z), 3), 255, np.uint8)
    for rid in set(W.cn[W.nf:].tolist()):
        c = np.flatnonzero(W.cn == rid)
        cv2.line(im, P(W.cx[c[0]], W.cy[c].min()), P(W.cx[c[0]], W.cy[c].max()), (190, 190, 190), 2)
    for x, y, _, _ in r["xy"]:
        cv2.circle(im, P(x, y - 25), 2, (200, 170, 90), -1, cv2.LINE_AA)
    top = max(q["kills_from"] for q in r["rows"])
    for q in r["rows"]:
        c = np.flatnonzero(W.fl == q["floor"])
        c = c[np.argsort(W.cx[c])]
        pts = np.array([P(W.cx[k], W.cy[k]) for k in c])
        if len(pts) == 1:
            pts = np.array([pts[0] - [8, 0], pts[0] + [8, 0]])
        used = q["kills_from"] > 0 or q["stand"] > 0.001
        cv2.polylines(im, [pts], False, heat(q["kills_from"], top) if used else (170, 170, 170), 9 if used else 2, cv2.LINE_AA)
        m = pts[len(pts) // 2]
        t = f"{q['floor']}: {q['time']:.1%} t, {q['kills_from']:.1%} k" if used else f"{q['floor']}: -"
        w = cv2.getTextSize(t, 0, 0.45, 1)[0][0]
        cv2.putText(im, t, (int(min(max(m[0] - w // 2, 2), im.shape[1] - w - 2)), int(m[1] + 19)), 0, 0.45, (40, 40, 40), 1, cv2.LINE_AA)
    cv2.putText(im, f"{b.s}: share of play time (t) and of the {r['n']} kills cast from each floor (k); dots = where the killed mobs were; "
                "grey = floor never used", (10, 26), 0, 0.6, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(str(OUT / f"coverage_{b.s}.png"), im)


def main(names):
    out = {}
    for s in names:
        b = bundle(s)
        r = shares(b)
        rows = r["rows"]
        picture(b, r)
        kf, ka, st = [x["kills_from"] for x in rows], [x["kills_at"] for x in rows], [x["time"] for x in rows]
        r["need"] = {k: {str(p): need(v, p) for p in (.5, .8, .95)} for k, v in (("kills_from", kf), ("kills_at", ka), ("time", st))}
        never = [x["floor"] for x in rows if x["stand"] == 0]
        r["never_stood"], r["never_stood_with_points"] = never, [x["floor"] for x in rows if x["stand"] == 0 and x["points"]]
        r["no_kill_from"] = [x["floor"] for x in rows if x["kills_from"] == 0]
        r["no_kill_at_with_points"] = [x["floor"] for x in rows if x["kills_at"] == 0 and x["points"]]
        print(f"\n#### {s}: {len(rows)} floors, {sum(1 for x in rows if x['points'])} with spawn points; play {r['play'] / 60:.1f} min; "
              f"{r['n']} kills with a cast, {r['n_at']} with a victim's place")
        print("floors that hold 50 / 80 / 95 %:", r["need"])
        print("never stood on:", never, "| of them with spawn points:", r["never_stood_with_points"])
        print("no kill cast from:", r["no_kill_from"], "| spawn points but no kill at:", r["no_kill_at_with_points"])
        if r["fly_dist"]:
            print("a killed flyer's distance to the nearest spawn point:", qs(r["fly_dist"], 0))
        print("floor     x            y    points visits  time   stand  kills from  at")
        for x in sorted(rows, key=lambda x: -x["kills_from"]):
            print(f"{x['floor']:5d} {x['x0']:6d}..{x['x1']:<6d} {x['y']:5d} {x['points']:5d} {x['visits']:6d}  {x['time']:6.1%} {x['stand']:6.1%}"
                  f" {x['kills_from']:7.1%} {x['kills_at']:7.1%}")
        # the halves of the capture against each other: how far a floor's share moves within one day
        half = b.T[0] + (b.T[-1] - b.T[0]) / 2
        h = [collections.Counter(b.casts[k["cast"]]["floor"] for k in b.kills if k["cast"] is not None and (k["t"] < half) == w) for w in (True, False)]
        fl = [x["floor"] for x in rows]
        p = [np.array([c.get(f, 0) for f in fl], float) for c in h]
        r["halves"] = dict(r=float(np.corrcoef(p[0], p[1])[0, 1]), overlap=float(np.minimum(p[0] / p[0].sum(), p[1] / p[1].sum()).sum()))
        print("kills-from shares, first half against second: r %.2f, overlap %.2f" % (r["halves"]["r"], r["halves"]["overlap"]))
        del r["xy"]
        out[s] = r
    for i, s in enumerate(names):
        for t in names[i + 1:]:
            if bundle(s).map != bundle(t).map:
                continue
            p, z = ({x["floor"]: x for x in out[k]["rows"]} for k in (s, t))
            d = {}
            for key in ("time", "kills_from", "kills_at"):
                u, v = (np.array([y[f][key] for f in p]) for y in (p, z))
                d[key] = dict(r=float(np.corrcoef(u, v)[0, 1]), overlap=float(np.minimum(u, v).sum()))
            out[f"{s} against {t}"] = d
            print(f"\n{s} against {t}, floor by floor:", {k: {a: round(c, 2) for a, c in v.items()} for k, v in d.items()})
            for f in sorted(p, key=lambda f: -(p[f]["kills_from"] + z[f]["kills_from"]))[:25]:
                print(f"{f:5d}  time {p[f]['time']:6.1%} {z[f]['time']:6.1%}   kills from {p[f]['kills_from']:6.1%} {z[f]['kills_from']:6.1%}   "
                      f"at {p[f]['kills_at']:6.1%} {z[f]['kills_at']:6.1%}")
    f = OUT / ("coverage.json" if len(names) > 1 else f"coverage_{names[0]}.json")
    f.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["REF", "K1", "K2"])
