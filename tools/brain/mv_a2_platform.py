"""Movement plan, measurement A2, K4 (platform mode), the rest of its questions; the stretches are mv_a2_empty.py's.

    python tools/brain/mv_a2_platform.py K4       # -> A2/platform_<cap>.json, prints; A2/outings_<cap>.png

  outings   leaving the home floors until standing on one again: what stood before it (a throw within 0.6 s, the time since a mob of a
            home floor was last in view / since one was shootable, live mobs on the first floor off home), the moves, the casts and
            kills, the way back
  rests     every one with what was in view through it and how it ended
  stands    where the user stands or hangs without a key for 1 s or more inside a home-empty stretch
  arrivals  the mobs that end a home-empty stretch: how many within 0.5 s, whether they were born in view (60 px or more inside the
            screen) or walked / scrolled in; the first key when the user was standing or hanging idle at that moment
  bounds    the stretches gone, the time priced at the average rate of what is left (mv_a_budget's rule), and the
            rate of the two best 5-minute blocks held for the whole recording
"""
import bisect
import collections
import json
import sys

import cv2
import numpy as np

from mv_a2_empty import E, OUT, held, q, qs, runs
from mv_a_cases import panel
from mv_a_lib import LIVE


def main(s):
    sys.stdout.reconfigure(encoding="utf-8")
    e = E(s)
    a, T = e.a, e.a.T
    H = e.stretches(e.hm == 0)
    R = {"home": e.home}
    # ---- outings
    P, out = [], []
    last_home = np.maximum.accumulate(np.where(e.hm > 0, T, -1e9))
    last_sh = np.maximum.accumulate(np.where(a.M["shoot"] > 0, T, -1e9))
    X = a.X
    k = 0
    while k < len(X):
        if X[k]["a"] in e.home and X[k]["b"] not in e.home:
            j = k
            while j + 1 < len(X) and X[j]["b"] not in e.home:
                j += 1
            x, z = X[k], X[j]
            i = x["i0"]
            t0, t1 = x["t0"], z["t1"]
            seen = lambda i, f: sum(m[5] in LIVE and a.rep.get(int(m[4] or 0)) == f and T[i] < e.doomed.get(m[0], 1e9) for m in a.cp.mobs[i])  # noqa: E731
            c = [c for c in a.casts if t0 - .1 <= c["t"] < t1]
            kl = [q_ for q_ in a.kills if q_["cast"] is not None and t0 - .1 <= a.casts[q_["cast"]]["t"] < t1]
            out.append(dict(t=round(t0, 1), s=round(t1 - t0, 1), way=[x["a"]] + [y["b"] for y in X[k:j + 1]], kinds=[y["kind"] for y in X[k:j + 1]],
                            thrown=any(h["onset"] and -.6 <= h["onset"] - t0 <= .3 for h in a.hits), since_home_mob=round(float(T[i] - last_home[i]), 1),
                            since_shootable=round(float(T[i] - last_sh[i]), 1), home_mobs=int(e.hm[i]), first_floor_mobs=seen(i, x["b"]),
                            other_mobs=int(a.M["live"][i]) - int(e.hm[i]), casts=len(c), kills=len(kl), home_mobs_back=int(e.hm[min(z["i1"], a.n - 1)])))
            P.append(panel(a, t0 - 1.0, min(t1 + .3, T[-1]), f"{t0:.0f} s, {t1 - t0:.1f} s, kills {len(kl)}: {'>'.join(str(v) for v in out[-1]['way'])}"[:90]))
            k = j + 1
        else:
            k += 1
    R["outings"] = out
    while len(P) % 4:
        P.append(np.full_like(P[0], 24))
    cv2.imwrite(str(OUT / f"outings_{s}.png"), np.vstack([np.hstack(P[n:n + 4]) for n in range(0, len(P), 4)]))
    # ---- rests
    rs = []
    emp = np.zeros(a.n, bool)
    for i, j in H:
        emp[i:j] = True
    ct = [c["start"] for c in a.casts]
    for x, y, _ in a.rests:
        i, j = a.ix(x), a.ix(y)
        w = a.dt[i:j].sum()
        nx = bisect.bisect_left(ct, y)
        act = collections.Counter()
        for z in set(e.act[i:j]):
            act[str(z)] = round(float(a.dt[i:j][e.act[i:j] == z].sum()), 1)
        m = (i + j) // 2
        rs.append(dict(t=round(float(x), 1), s=round(float(y - x), 1), floor=int(a.floor[m]), place=a.cp.PLACES[a.pl[m]], x=round(float(a.x[m])), y=round(float(a.y[m])),
                       empty_here=round(float(a.dt[i:j][a.M["shoot"][i:j] == 0].sum() / w), 2), empty_home=round(float(a.dt[i:j][e.hm[i:j] == 0].sum() / w), 2),
                       home_mobs=[int(e.hm[i]), round(float(e.hm[i:j].mean()), 1), int(e.hm[j - 1])], all_mobs=round(float(a.M["live"][i:j].mean()), 1), other_player=round(float((a.M["players"][i:j] > 0).mean()), 2),
                       fill=dict(act.most_common(3)), next_cast=round(float(ct[nx] - y), 1) if nx < len(ct) else None))
    R["rests"] = rs
    for nm, z in (("under 10 s", [r for r in rs if r["s"] < 10]), ("over 10 s", [r for r in rs if r["s"] >= 10])):
        w = [r["s"] for r in z]
        R["rests, " + nm] = dict(n=len(z), s=round(sum(w), 1), empty_here=round(float(np.average([r["empty_here"] for r in z], weights=w)), 2),
                                 empty_home=round(float(np.average([r["empty_home"] for r in z], weights=w)), 2), on_a_rope=round(sum(r["s"] for r in z if r["place"] == "rope"), 1))
    # ---- stands
    sp = {f: [float(x) for x, n in zip(a.g.spawn_x, a.g.spawn_node) if a.rep.get(int(n), int(n)) == f] for f in e.home}
    st = []
    for i, j in H:
        for x, y in runs(np.isin(e.act[i:j], ("stand, no key", "rope"))):
            if T[i + y - 1] - T[i + x] >= 1:
                m = i + (x + y) // 2
                f = int(a.floor[m])
                st.append(dict(t=round(float(T[i + x]), 1), s=round(float(T[i + y - 1] - T[i + x]), 1), floor=f, how=str(e.act[m]), x=round(float(a.x[m])), y=round(float(a.y[m])),
                               spawn=round(min(abs(a.x[m] - z) for z in sp[f])) if f in sp else None))
    R["stands"] = st
    R["home floors' spawn points"] = {f: sorted(round(x) for x in v) for f, v in sp.items()}
    # ---- arrivals
    ar = []
    first = {}
    for i, ms in enumerate(a.cp.mobs):
        for m in ms:
            first.setdefault(m[0], (i, m[2], m[3], a.rep.get(int(m[4] or 0))))
    L_, R_ = held(a, "left"), held(a, "right")
    presses = sorted(d for k_ in ("left", "right", "up", "down", "shift", "space") for d, _ in a.cp.pr.get(k_, []))
    for i, j in H:
        if j >= a.n - 40:
            continue
        new = [(w, v) for w, v in first.items() if T[j] - .15 <= T[v[0]] <= T[j] + .5 and v[3] in e.home]
        inside = [v for _, v in new if np.isfinite(a.cp.cam[v[0]][0]) and 60 <= v[1] - a.cp.cam[v[0]][0] <= 1306]
        idle = str(e.act[j - 1]) in ("stand, no key", "rope")
        p = bisect.bisect_left(presses, T[j])
        c = bisect.bisect_left(ct, T[j] - .02)
        ar.append(dict(t=round(float(T[j]), 1), s=round(float(T[j - 1] - T[i]), 1), new=len(new), born_in_view=len(inside), idle=idle,
                       first_key=round(float(presses[p] - T[j]), 2) if p < len(presses) else None, cast=round(float(ct[c] - T[j]), 2) if c < len(ct) else None,
                       walking=bool(L_[j] or R_[j])))
    R["arrivals"] = ar
    pick = lambda z: dict(n=len(z), mobs=q([r["new"] for r in z], 0), born_in_view=sum(r["born_in_view"] > 0 for r in z), first_key=q([r["first_key"] for r in z]), cast=q([r["cast"] for r in z]))  # noqa: E731
    R["arrivals, all"], R["arrivals, the user idle"], R["arrivals, the user busy"] = pick(ar), pick([r for r in ar if r["idle"]]), pick([r for r in ar if not r["idle"]])
    # ---- bounds
    hr = np.zeros(a.n, bool)
    for i, j in e.stretches(a.M["shoot"] == 0):
        hr[i:j] = True
    long_ = np.zeros(a.n, bool)
    for x, y, _ in a.rests:
        if y - x >= 10:
            long_[a.ix(x):a.ix(y)] = True
    B = {}
    for nm, base in (("the whole recording without the chat", ~e.chat), ("rests under 10 s kept", ~e.chat & ~long_), ("all rests cut out", ~e.chat & (a.cl != "rest"))):
        t = float(a.dt[base].sum())
        r = dict(minutes=round(t / 60, 1), exp_h=round(a.exp / t * 3600), kills_min=round(len(a.kills) / t * 60, 1))
        for k_, m in (("nothing shootable from here", hr), ("the home floors empty", emp)):
            z = float(a.dt[base & m].sum())
            r[k_] = dict(s=round(z), share=round(100 * z / t, 1), bound=round(100 * z / (t - z), 1))
        blk = [a.dt[base & (T // 300 == b)].sum() for b in range(6)]
        ex = [sum(x["exp"] for x in a.kills if x["t"] // 300 == b) for b in range(6)]
        r["EXP an hour by 5 min"] = [round(x / max(y, 1) * 3600) for x, y in zip(ex, blk)]
        best = sorted(r["EXP an hour by 5 min"])[-2:]
        r["held at the two best blocks"] = round(100 * (np.mean(best) / r["exp_h"] - 1), 1)
        B[nm] = r
    R["bounds"] = B
    (OUT / f"platform_{s}.json").write_text(json.dumps(R, indent=1, default=lambda z: z.item() if hasattr(z, "item") else str(z)), encoding="utf-8")
    for k_, v in R.items():
        print("##", k_)
        for r in (v if isinstance(v, list) else [v] if not isinstance(v, dict) else [f"{x}: {qs(y) if isinstance(y, dict) and 'p50' in y else y}" for x, y in v.items()]):
            print("  ", r)


if __name__ == "__main__":
    main(sys.argv[1])
