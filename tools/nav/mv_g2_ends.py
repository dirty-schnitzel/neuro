"""Movement plan, G2 questions 1 and 2: where a jump ends, told 2 frames after its take-off (the first wave's test, mv_g_eval
cmd_gap / cmd_miss, nothing refitted), at 60 and at 30 looks a second; a missed rope foretold.

    python tools/nav/mv_g2_ends.py [REF K1 K2 ...] [--behind]     -> G2/ends.json (--behind: ends_behind.json, a trial rule)

A jump = a jump key-down from a floor or rope with air within 6 frames of key + lag, in normal play (no throw by a mob), no
second jump key in the flight. The body is copied after the take-off's 2nd air frame (30 looks: after the first look at or
after that frame) and flown on with the user's true keys. Right = the same rope / the same floor (or a floor within 5 px of the
landing height). "says no catch" on a flight that caught = a catch wrongly called a miss.
"""
import sys

import numpy as np

from mv_g2_lib import A, NAMES, R, S, V, args, extra, fly, part, pc, reach_behind, same_end, save, track, txt


def jumps(tr, ok_at, pl):
    """-> [(key-down, first air frame, last air frame + 1)]"""
    out = []
    c = tr.c
    for d, u in c.pr["shift"]:
        i = c.at(d + tr.lag)
        k = next((q for q in range(i, min(tr.n, i + 6)) if pl[q] == A), None)
        if k is None or pl[max(0, i - 1)] not in (S, R) or not ok_at(k + 1):
            continue
        e = k + 1
        while e < tr.n - 1 and pl[e] in (A, -1) and tr.T[e] - tr.T[k + 1] < 2.0:
            e += 1
        if any(tr.T[k + 1] < x + tr.lag < tr.T[e] for x, _ in c.pr["shift"]):
            continue
        if pl[e] not in (S, R):
            continue
        out.append((d, k, e))
    return out


def cleaned(tr):
    """the tracker's place without its false ropes: `rope` for <= 12 frames, then air, with no jump key-down on it = we flew or
    dropped past (its rule is "within 7 px of a rope with up / down held"). Used by the runs tagged `clean`."""
    pl = tr.place.copy()
    e = np.flatnonzero(np.diff(np.concatenate([[0], (pl == R).astype(int), [0]])))
    n = 0
    for p, q in zip(e[::2], e[1::2]):
        if q - p > 12 or q >= tr.n - 3 or p == 0:
            continue
        nx = next((int(v) for v in pl[q:q + 6] if v >= 0), -1)
        if nx != A or any(tr.T[p] - 0.03 < d + tr.lag < tr.T[q] + 0.03 for d, _ in tr.c.pr["shift"]) and pl[p - 1] != S:
            continue
        pl[p:q] = A
        n += 1
    return pl, n


def main():
    if "--behind" in sys.argv:
        reach_behind()
    for s in args():
        tr, e = track(s)
        a, b = part(s)
        res = {}
        lo, hi = tr.T[0] + a * (tr.T[-1] - tr.T[0]), tr.T[0] + b * (tr.T[-1] - tr.T[0])
        okf = V.normal(tr, e, tr.T) & (tr.T >= lo) & (tr.T <= hi)
        raw_pl = tr.place
        cl, nfalse = cleaned(tr)
        for tag, pl, way, lim in (("60", raw_pl, "60", 8.0), ("30", raw_pl, "30", 10.0), ("60 clean", cl, "60", 8.0), ("30 clean", cl, "30", 10.0)):
            tr.place = raw_pl
            J = [j for j in jumps(tr, lambda i: i < tr.n and okf[i], pl) if okf[j[1] + 1:j[2] + 1].all()]
            print(f"== {s} {a}-{b} {tag}: lag {tr.lag:.4f} + {extra(s, 0):.4f}; jumps {len(J)}; false ropes taken off {nfalse}")
            i0 = np.searchsorted(tr.T, lo)
            step = 1 if way == "60" else 2
            tick = {n: int(-(-(k + 1 - i0) // step)) for n, (_, k, _) in enumerate(J)}
            snaps = {t: None for t in tick.values()}
            r = V.look(tr, way, a, b, limit=lim, snaps=snaps)
            tr.place = pl                                      # the truth from here on; the model saw the tracker's own
            right = {"floor": [0, 0], "rope": [0, 0]}
            lost, wrong, dt, when, kinds = [], [], [], [], {}
            for n, (d, k, end) in enumerate(J):
                bd = snaps[tick[n]]
                kind = "rope" if tr.place[end] == R else "floor"
                frm = "rope" if tr.place[k - 1] == R else "drop" if tr.c.held(d, "down") else "floor"
                if bd is None or bd.mode != A:
                    lost.append((round(d, 2), kind, frm, None if bd is None else NAMES[bd.mode]))
                    continue
                t0 = float(tr.T[r["idx"][tick[n]]])
                bd, t = fly(V.M.clone(bd), t0)
                good = bool(same_end(bd, tr, end))
                right[kind][0] += good
                right[kind][1] += 1
                q = kinds.setdefault(f"{frm} -> {kind}", [0, 0])
                q[0] += good
                q[1] += 1
                when.append(t0 - d + extra(s, d))
                if good:
                    dt.append(t - tr.T[end])
                else:
                    wrong.append(dict(t=round(float(tr.T[k + 1]), 2), end=kind, frm=frm, says=NAMES[bd.mode], node=int(bd.node),
                                      true=int(tr.node[end]), dx=round(float(bd.x - tr.me[end, 0])), dt=round(float(t - tr.T[end]), 2),
                                      dy=round(float(bd.y - tr.me[end, 1] + tr.off))))
            res[tag] = dict(right=right, kinds=kinds, not_started=len(lost), lost=lost, dt=pc(dt), told_after_key=pc(when), wrong=wrong)
            print(f"  {tag}: floors {right['floor']}, ropes {right['rope']}, body not in the air at the copy {len(lost)}; "
                  f"kinds {kinds}\n     the moment, s off {txt(pc(dt))}; told s after the recorded key {txt(pc(when))}")
            print("     catches called a miss:", sum(w["end"] == "rope" and w["says"] != "rope" for w in wrong), " another rope:",
                  sum(w["end"] == "rope" and w["says"] == "rope" for w in wrong), " floors called a catch:",
                  sum(w["end"] == "floor" and w["says"] == "rope" for w in wrong))
            for w in wrong:
                print("      ", w)
        tr.place = raw_pl
        # question 2: the misses of the events file, told 2 frames after their flight's start
        rows = []
        for k in e["missed"]:
            i = im = int(np.searchsorted(tr.T, k["t"]))
            while i > 0 and tr.place[i - 1] in (A, R, -1) and tr.T[im] - tr.T[i] < 0.9:
                i -= 1
            row = dict(k, start=float(tr.T[i]), before=NAMES[int(tr.place[max(0, i - 1)])])
            for way in ("60", "30"):
                i0 = int(np.searchsorted(tr.T, tr.T[i] - 1.5))
                j = i + 2 - i0 if way == "60" else -(-(i + 2 - i0) // 2)
                snaps = {j: None}
                r = V.look(tr, way, lo=tr.T[i0], hi=tr.T[i] + 0.3, limit=8.0 if way == "60" else 10.0, snaps=snaps)
                bd = snaps[j]
                if bd is None or bd.mode != A:
                    row[way] = "not started" if bd is None else "body on a " + NAMES[bd.mode]
                    continue
                bd, t = fly(V.M.clone(bd), float(tr.T[r["idx"][j]]))
                row[way] = "says CATCH" if bd.mode == R else "says no catch"
                row[way + " before landing"] = round(k["ti"] - float(tr.T[r["idx"][j]]), 2)
            rows.append(row)
        res["missed"], res["caught"] = rows, e["caught"]
        print(f"  missed ropes {len(rows)} (caught from the air {e['caught']})")
        for w in rows:
            print("     ", {q: (round(v, 2) if isinstance(v, float) else v) for q, v in w.items()})
        save("ends_behind" if "--behind" in sys.argv else "ends", s, res)


if __name__ == "__main__":
    main()
