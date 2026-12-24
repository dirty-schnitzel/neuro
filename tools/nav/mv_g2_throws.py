"""Movement plan, G2: why a throw by a mob is not flagged. Every throw seen (mv_g_events.knockbacks) with its flag at 30 looks (first wave's
model; 10 px, 2 looks) and what stood round it.

    python tools/nav/mv_g2_throws.py [REF K1 K2 K3 K4 ...]      -> G2/throws.json, the unflagged ones: G2/sheet_throwmiss_<s>.png

  place    before the throw (floor / air), swing = one running at it, how = the detector's kind, hole = our tag hidden at it, s
  reset    the model was flagged or not running in the 0.3 s before the throw (it is then put on the picture and follows it)
  big      the largest gap in 0..0.6 s after; over = looks over 10 px in it; kick = the speed change the detector saw: |dvx|, dvy px/s from
           lines over 4 seen frames before and after
"""
from collections import Counter

import numpy as np

from mv_g2_lib import A, NAMES, V, args, save, track
from mv_g_events import slope


def main():
    for s in args(("REF", "K1", "K2", "K3", "K4")):
        tr, e = track(s)
        T, me, pl = tr.T, tr.me, tr.place
        r = V.look(tr, "30", limit=10.0, runs=2)
        t, F = r["t"], r["t"][r["flag"]]
        rows = []
        for k in e["knock"]:
            if not k["t"]:
                continue
            on = k["t"]
            f = next((x for x in F if -0.03 <= x - on <= 0.6 + (k["hole"] if k["hole"] > 0.04 else 0)), None)
            w = (t >= on - 0.02) & (t <= on + 0.6)
            g = r["gap"][w]
            i = k["frame"]
            pre = [q for q in range(i - 1, max(0, i - 9), -1) if pl[q] >= 0][:4][::-1]
            post = [q for q in range(i, min(tr.n, i + 22)) if pl[q] >= 0][:4]
            v = [slope(T, me[:, a], q[0], q[-1] + 1) if len(q) == 4 else None for q in (pre, post) for a in (0, 1)]
            b = (t >= on - 0.3) & (t < on - 0.02)
            rows.append(dict(t=round(on, 2), how=k["how"], size=k["size"], hole=round(k["hole"], 2), place=NAMES[int(pl[pre[-1]])] if pre else "?",
                             swing=bool(tr.pinned(on - tr.lag)), flag=None if f is None else round(f - on, 3),
                             reset=bool((~np.isfinite(r["gap"][b])).any() or r["flag"][b].any()),
                             big=round(float(np.nanmax(g)), 1) if np.isfinite(g).any() else None, over=int((g > 10).sum()), looks=int(np.isfinite(g).sum()),
                             dvx=None if None in v else round(abs(v[2] - v[0])), dvy=None if None in v else round(v[3] - v[1])))
        ok = [x for x in rows if x["flag"] is not None]
        no = [x for x in rows if x["flag"] is None]
        print(f"== {s}: flagged {len(ok)}/{len(rows)}")
        for key in ("how", "place", "swing", "reset"):
            print("   by", key, {str(v): f"{sum(x[key] == v for x in ok)}/{sum(x[key] == v for x in rows)}" for v in sorted({x[key] for x in rows}, key=str)})
        print("   hidden at the hit", f"{sum(x['hole'] > .04 for x in ok)}/{sum(x['hole'] > .04 for x in rows)}")
        print("   model's flight speed cases: over-counts of the unflagged", Counter(x["over"] for x in no))
        for x in no:
            print("     ", x)
        save("throws", s, rows)
        if no:
            from mv_g2_sheet import panel, sheet
            sheet([panel(tr, x["t"], f"{s} {x['t']} {x['how']} {x['size']:.0f} gap {x['big']}") for x in no], f"sheet_throwmiss_{s}.png")


if __name__ == "__main__":
    main()
