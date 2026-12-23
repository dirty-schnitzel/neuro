"""Movement plan, G2: four questions K4 raised, on every capture given.

    python tools/nav/mv_g2_four.py [REF K1 K2 K3 K4]      -> G2/four.json

  slide    a landing with a swing running from before it to 0.25 s after: how far the feet slide on in the flight's direction in 0.25 s, by the
           ground under them (down = falling away in the flight's direction, slope over 15 %; up; flat), beside the model's own slide
  drop     "wrong" drops: frames the tracker says `floor` on the floor being dropped through, after the take-off (a false landing)
  throw    from the throw's first frame to the landing, s: flagged against unflagged throws; the flag's limit 6 / 8 / 10 px: false a minute, throws
  133      key code 133's presses: where we were, whether a flight followed
"""
import numpy as np

from mv_g2_lib import A, R, S, V, args, pc, save, track, txt
from mv_g_model import y_at


def main():
    for s in args(("REF", "K1", "K2", "K3", "K4")):
        tr, e = track(s)
        T, me, pl, c = tr.T, tr.me, tr.place, tr.c
        out = {}
        ok = V.normal(tr, e, T)
        sl = {k: [] for k in ("down", "flat", "up")}
        mod = {k: [] for k in ("down", "flat", "up")}
        for i in range(12, tr.n - 20):
            if not (pl[i] == S and (pl[i - 8:i] == A).all() and (pl[i:i + 16] == S).all() and ok[i - 8:i + 16].all()):
                continue
            if not all(tr.pinned(T[i] - tr.lag + z) for z in (-0.03, 0.05, 0.12, 0.2, 0.25)):
                continue
            nd = tr.byid.get(int(tr.node[i]))
            v = (me[i - 1, 0] - me[i - 7, 0]) / (T[i - 1] - T[i - 7])
            if nd is None or abs(v) < 60:
                continue
            g = np.sign(v)
            x = me[i, 0]
            q = (y_at(nd, x + 8 * g) - y_at(nd, x - 2 * g)) / 10
            k = "down" if q > 0.15 else "up" if q < -0.15 else "flat"
            sl[k].append((me[i + 15, 0] - x) * g)
            u = abs(v) * 0.5
            mod[k].append(u * u / 1600 if u < 200 else 0)
        out["slide"] = {k: dict(seen=pc(sl[k], 1), model=pc(mod[k], 1)) for k in sl}
        for k in sl:
            print(f"{s} slide after a landing in a swing, ground {k}: px {txt(pc(sl[k], 1))}; the model's p50 {pc(mod[k], 1).get('p50')}")
        d = {}
        for a, _ in c.pr["shift"]:
            i = c.at(a + tr.lag)
            if not c.held(a, "down") or pl[max(0, i - 2)] != S:
                continue
            k = next((q for q in range(i - 1, min(tr.n, i + 8)) if pl[q] == A), None)
            if k is None:
                continue
            fl = int(tr.node[max(0, i - 2)])
            m = k
            while m < tr.n - 1 and pl[m] in (A, -1):
                m += 1
            if pl[m] == S and int(tr.node[m]) == fl and T[m] - T[k] < 0.35:
                n = m
                while n < tr.n - 1 and pl[n] == S:
                    n += 1
                d[round(float(T[k]), 2)] = (n - m, round(float(np.nanmax(me[m:min(tr.n, n + 20), 1]) - me[k - 1, 1])))
        out["false landings of drops"] = {str(k): v for k, v in d.items()}
        print(f"{s} drops that `land` on their own floor: {len(d)} (time: frames on it, px fallen below it within 0.33 s after)", d)
        r = V.look(tr, "30", limit=10.0, runs=2)
        F = r["t"][r["flag"]]
        z = {"flagged": [], "unflagged": []}
        for k in e["knock"]:
            if not k["t"] or k["hole"] > 0.04:
                continue
            i = k["frame"]
            m = next((q for q in range(i + 1, min(tr.n, i + 130)) if pl[q] in (S, R)), None)
            f = any(-0.03 <= x - k["t"] <= 0.6 for x in F)
            if m:
                z["flagged" if f else "unflagged"].append(float(T[m] - k["t"]))
        out["throw to landing"] = {k: pc(v) for k, v in z.items()}
        print(f"{s} s from the throw to the landing: flagged {txt(pc(z['flagged']))}; unflagged {txt(pc(z['unflagged']))}")
        out["limits"] = {}
        for lim in (6.0, 8.0, 10.0):
            fa, m, lags, hid = V.judge(tr, e, V.look(tr, "30", limit=lim, runs=2))
            out["limits"][lim] = [round(fa, 2), V.say(lags)]
        print(f"{s} the flag's limit:", out["limits"])
        odd, down = [], None
        for k in getattr(tr.cap, "odd_keys", []):
            if k["key"] == 133 and k["down"]:
                i = c.at(k["t"] + tr.lag)
                odd.append((round(float(T[i]), 2), int(pl[max(0, i - 2)]), bool((pl[i:i + 8] == A).any()), bool(tr.pinned(k["t"]))))
        out["133"] = odd
        print(f"{s} key 133 downs (t, place before, a flight after, in a swing):", odd)
        save("four", s, out)


if __name__ == "__main__":
    main()
