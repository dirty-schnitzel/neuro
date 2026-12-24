"""Movement plan, measurement B: the respawn ROUNDS of a capture and, at every round, each spawn point's state.

A round = the instant the new mobs of one wave start to fade in: the births "faded in" cluster (gap > 1.5 s apart); a
round with no birth in view is put evenly between its neighbours (the period ~7.09 s is steady to 0.1 s a round).
In view = the point's feet on the play area (x 50-1316, the body's centre 25 px over the feet at y 20-690), outside the
minimap and the other UI rectangles, at the round and 0.8 s later (the fade).

    from mv_b_rounds import table
    d, R, rows = table("REF")
    rows: dicts r (round), t, p (point), state, age, spawn, near (the nearest live mob of the point's own kind, px), near_other (of another kind),
          alive_view (live mobs seen on screen), ready_view ...
      state: "alive" its last mob seen born there still lives (its track runs), "dead" that mob died and the point was in
             view at every round since, "unknown" no such knowledge (never seen, or a round missed out of view)
      age:   seconds from the death to this round (state dead)

    python tools/brain/mv_b_rounds.py          the tables of questions 1-3 -> OUT/rounds.json
"""
import json
import sys
from collections import Counter, defaultdict

import numpy as np

from mv_b_data import CAPS, OUT, load

P = 7.09


def rounds(d):
    t = np.sort([b["t"] for b in d["births"].values() if b["how"] == "faded in"])
    cl = np.split(t, np.where(np.diff(t) > 1.5)[0] + 1)
    c = [x[0] for x in cl]
    R = [c[0]]
    for a in c[1:]:
        k = max(1, int(round((a - R[-1]) / P)))
        R += list(np.linspace(R[-1], a, k + 1)[1:])
    while R[0] - P > d["T"][0]:
        R.insert(0, R[0] - P)
    while R[-1] + P < d["T"][-1]:
        R.append(R[-1] + P)
    return np.array(R)


def ui_of(d):
    from replay_players import minimap_ui
    return [tuple(r) for r in minimap_ui(d["cap"])[0]]


def on_screen(d, i, x, y, ui):
    """The place (map px, feet) seen at frame i?"""
    sx, sy = np.asarray(x) - d["cam"][i, 0], np.asarray(y) - d["cam"][i, 1] - 25
    ok = (sx >= 50) & (sx <= 1316) & (sy >= 20) & (sy <= 690)
    for x0, y0, x1, y1 in ui:
        ok = ok & ~((sx >= x0 - 20) & (sx <= x1 + 20) & (sy >= y0 - 10) & (sy <= y1 + 25))
    return ok


def alive_at(d, i):
    """The live mobs (confirmed, by the tracker's memory too) at frame i: [(id, x, y, seen)]."""
    out = []
    for m, (f, x, y, seen, st) in d["tr"].items():
        if f[0] <= i <= f[-1]:
            k = min(int(np.searchsorted(f, i)), len(f) - 1)
            if st[k] != 1 and m in d["births"]:
                out.append((m, x[k], y[k], seen[k]))
    return out


def table(name):
    d = load(name)
    R, ui, T = rounds(d), ui_of(d), d["T"]
    px, py = np.array([p["x"] for p in d["pts"]]), np.array([p["y"] for p in d["pts"]])
    num = {p["i"]: k for k, p in enumerate(d["pts"])}
    dead_t = {x["id"]: x["t"] for x in d["deaths"]}
    by_round = defaultdict(dict)
    for b in d["births"].values():
        if b["point"] is not None:
            by_round[int(np.argmin(np.abs(R - b["t"])))][num[b["point"]]] = b["id"]
    last = [None] * len(px)                         # the point's last mob, while known
    rows = []
    view = np.zeros((len(R), len(px)), bool)
    for r, t in enumerate(R):
        i, j = (min(int(np.searchsorted(T, t + a)), len(T) - 1) for a in (0.0, 0.8))
        v = on_screen(d, i, px, py, ui) & on_screen(d, j, px, py, ui)
        view[r] = v
        al = alive_at(d, max(0, i - 1))
        new = by_round.get(r, {})
        al = [a for a in al if a[0] not in new.values()]
        seen = [a for a in al if a[3]]
        for p in range(len(px)):
            m = last[p]
            st, age = "unknown", None
            if m is not None:
                if m in dead_t and dead_t[m] <= t:
                    st, age = "dead", t - dead_t[m]
                elif d["T"][d["tr"][m][0][-1]] >= t:
                    st = "alive"
                else:
                    last[p] = None                   # the track ended otherwise: not known
            if v[p]:
                q = [(np.hypot(a[1] - px[p], a[2] - py[p]), a[0] == m, d["births"][a[0]]["kind"] == d["pts"][p]["kind"])
                     for a in al]
                own = [z[0] for z in q if z[1]]
                rows.append(dict(cap=name, r=r, t=t, p=p, state=st, age=age, spawn=p in new,
                                 near=min([z[0] for z in q if z[2]], default=9e9),
                                 near_other=min([z[0] for z in q if not z[2]], default=9e9), own=own[0] if own else None,
                                 alive_view=len(seen), new_view=len(new), nview=int(v.sum()), node=d["pts"][p]["node"]))
            elif st == "dead":
                last[p] = None                       # a round not watched: it may have refilled
            if p in new:
                last[p] = new[p]
    return d, R, view, rows


def main():
    res = {}
    for n in CAPS:
        d, R, view, rows = table(n)
        print(f"== {n}: {len(R)} rounds, points in view a round p10/50/90 "
              f"{np.percentile(view.sum(1), [10, 50, 90])} of {len(d['pts'])}")
        for st in ("unknown", "alive", "dead"):
            q = [x for x in rows if x["state"] == st]
            print(f"   {st}: {len(q)} point-rounds, spawns {sum(x['spawn'] for x in q)} = "
                  f"{np.mean([x['spawn'] for x in q]) if q else 0:.3f}")
        q = [x for x in rows if x["state"] == "dead"]
        for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7.1), (7.1, 14.2), (14.2, 21.3), (21.3, 35), (35, 60), (60, 999)):
            z = [x for x in q if lo <= x["age"] < hi]
            zn = [x for x in z if x["near"] < 100]
            zf = [x for x in z if x["near"] >= 100]
            print(f"     age {lo}-{hi}: {sum(x['spawn'] for x in z)}/{len(z)}; a mob within 100: "
                  f"{sum(x['spawn'] for x in zn)}/{len(zn)}; none: {sum(x['spawn'] for x in zf)}/{len(zf)}")
        # every point-round: by the nearest live mob
        for lo, hi in ((0, 25), (25, 50), (50, 75), (75, 100), (100, 125), (125, 150), (150, 200), (200, 300), (300, 1e10)):
            z = [x for x in rows if x["state"] != "alive" and lo <= x["near"] < hi]
            print(f"     nearest live mob {lo}-{hi:.0f}: {sum(x['spawn'] for x in z)}/{len(z)} = {np.mean([x['spawn'] for x in z]) if z else 0:.3f}")
        res[n] = rows
    (OUT / "rounds.json").write_text(json.dumps(res, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
