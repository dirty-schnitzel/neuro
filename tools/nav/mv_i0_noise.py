"""Movement plan, item 0, question 3: how noisy our position is, a host capture against the card captures.

    python tools/nav/mv_i0_noise.py          -> I0/noise.json, prints

  still      standing, no key down for 0.5 s and no hit within 1 s: the share of frames whose x or y differs from the frame
             before; the range of x and y over 1 s windows
  walk       amend_move_lib.C.walk_segments (one walk key held, level floor, no swing, >= 0.3 s): RMS around a line at
             constant speed; the speed itself
  jump       amend_move_lib.C.jumps, level jumps: RMS of y around a parabola, of x around a line
  teleport   |dx| > 8 or |dy| > 15 px from one placed frame to the next at a normal frame gap (the fastest things we do:
             a leap 3.5 px, a fall 11.2 px a frame); `lone` = the next frame is back
  missing    no position (our name tag not read): share by the place before the hole; the share of holes that begin within
             0.8 s of an attack / buff key or 0.6 s of an HP fall; the holes' lengths; the map cells of 60 x 60 px where
             it happens (a cell missing in >= 20 % of its frames), and whether REF's cells are K1's
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brain"))
import mv_i0_card as I  # noqa: E402

I.register("K1", "K2", align=False)
from amend_move_lib import C, q  # noqa: E402


def runs(m):
    e = np.flatnonzero(np.diff(np.r_[0, np.asarray(m).astype(int), 0]))
    return list(zip(e[::2], e[1::2]))


def main():
    res, cells = {}, {}
    for s in ("REF", "K1", "K2"):
        c = C(s)
        T, x, y, pl, n = c.T, c.me[:, 0], c.me[:, 1], c.place, c.n
        mins = c.dur / 60
        r = res[s] = {}
        # ---- still
        busy = np.zeros(n, bool)
        for k, v in c.pr.items():
            for a, b in v:
                busy[np.searchsorted(T, a):np.searchsorted(T, b + 0.5)] = True
        for h in c.hpch:
            if h[2] < 0:
                busy[max(0, h[3] - 60):h[3] + 60] = True
        for nm, code in (("stand", c.STAND), ("rope", c.ROPE)):
            st = runs(~busy & (pl == code) & np.isfinite(x))
            dx = np.concatenate([np.diff(x[a:b]) for a, b in st] or [[]])
            dy = np.concatenate([np.diff(y[a:b]) for a, b in st] or [[]])
            w = [(np.ptp(x[i:i + 60]), np.ptp(y[i:i + 60])) for a, b in st for i in range(a, b - 60, 60)]
            r["still " + nm] = dict(frames=len(dx), seconds=round(len(dx) / 60, 1), x_changes=round(float((dx != 0).mean()), 5) if len(dx) else None,
                                    y_changes=round(float((dy != 0).mean()), 5) if len(dy) else None,
                                    x_range_1s=q([a for a, _ in w], 1), y_range_1s=q([b for _, b in w], 1),
                                    windows_moving=round(float(np.mean([a > 0 or b > 0 for a, b in w])), 3) if w else None)
        # ---- walking
        sw = np.zeros(n, bool)
        for t, _, _ in c.simulate():
            sw[np.searchsorted(T, t):np.searchsorted(T, t + 1.0)] = True
        for k in ("1", "2", "c"):
            for a, _ in c.pr.get(k, []):
                sw[np.searchsorted(T, a):np.searchsorted(T, a + 0.9)] = True
        segs = [g for g in c.walk_segments(sw) if abs(g["v"]) > 120]
        r["walk_rms"] = q([g["rms"] for g in segs], 3)
        for nm, f in (("plain", False), ("haste", True)):
            r["walk_v " + nm] = q([abs(g["v"]) for g in segs if c.up("haste", g["t"]) == f and g["dur"] > 0.6], 1)
        cl = c.climb_segments()
        r["climb_rms"] = q([g["rms"] for v in cl.values() for g in v if abs(g["v"]) > 80], 3)
        for d in ("up", "down"):
            for nm, f in (("plain", False), ("haste", True)):
                r[f"climb_v {d} {nm}"] = q([abs(g["v"]) for g in cl[d] if c.up("haste", g["t"]) == f and abs(g["v"]) > 80 and g["dur"] > .4], 1)
        # ---- jumps
        J = [j for j in c.jumps() if j.get("fit")]
        r["jump_rms_y"] = q([j["rms"] for j in J], 3)
        rx = []
        for j in J:
            a, b = j["ik"], j["il"]
            ok = np.isfinite(x[a:b])
            if ok.sum() > 12:
                t = T[a:b][ok] - T[a]
                rx.append(float(np.sqrt(np.mean((x[a:b][ok] - np.polyval(np.polyfit(t, x[a:b][ok], 1), t)) ** 2))))
        r["jump_rms_x"] = q(rx, 3)
        good = [j for j in J if j["rms"] < 1.5]
        for nm, f in (("plain", False), ("haste", True)):
            for key in ("apex_fit", "apex_raw", "air_fit", "g"):
                r[f"{key} {nm}"] = q([j[key] for j in good if c.up("haste", j["t"]) == f], 3)
        # ---- teleports
        d = np.abs(np.diff(c.me, axis=0))
        t = np.flatnonzero((d[:, 0] > 8) | (d[:, 1] > 15))
        t = [int(i) + 1 for i in t if T[i + 1] - T[i] < 0.03]
        lone = [i for i in t if i + 1 < n and np.isfinite(x[i + 1]) and abs(x[i + 1] - x[i - 1]) <= 8 and abs(y[i + 1] - y[i - 1]) <= 25]
        r["teleports"] = dict(n=len(t), a_min=round(len(t) / mins, 2), lone=len(lone), size=q([float(d[i - 1].max()) for i in t], 0),
                              cases=[(round(float(T[i]), 2), [int(v) for v in c.me[i - 1]], [int(v) for v in c.me[i]]) for i in t[:25]])
        # ---- missing
        miss = np.isnan(x)
        hol = runs(miss)
        pr = [int(pl[a - 1]) if a else -1 for a, _ in hol]
        nm = {c.STAND: "stand", c.AIR: "air", c.ROPE: "rope", -1: "?"}
        base = {nm[k]: int((pl == k).sum()) for k in nm}
        sec = Counter()
        for (a, b), p in zip(hol, pr):
            sec[nm.get(p, "?")] += b - a
        att = np.array(sorted(a for k in ("space", "c") for a, _ in c.pr.get(k, [])))
        buf = np.array(sorted(a for k in ("1", "2") for a, _ in c.pr.get(k, [])))
        hit = np.array([h[1] for h in c.hpch if h[2] < 0 and abs(h[2] + 30) > 3])

        def near(t, arr, before, after):
            j = np.searchsorted(arr, t - before)
            return j < len(arr) and arr[j] <= t + after
        why, whys = Counter(), Counter()
        for a, b in hol:
            t0 = T[a]
            w = "hit" if near(t0, hit, 0.6, 0.8) else "buff" if near(t0, buf, 1.8, 0) else "attack" if near(t0, att, 0.9, 0) else "nothing"
            why[w] += 1
            whys[w] += b - a
        # chance: how much of all frames lies in each of these windows
        r["missing"] = dict(share=round(float(miss.mean()), 4), holes=len(hol), holes_a_min=round(len(hol) / mins, 1),
                            length_s=q([(b - a) / 60 for a, b in hol], 3), over_1s=sum(b - a > 60 for a, b in hol),
                            share_by_place={k: round(sec[k] / (sec[k] + base[k]), 4) for k in ("stand", "air", "rope")},
                            frames_by_place={k: round(v / miss.sum(), 3) for k, v in sec.items()},
                            holes_by_cause={k: round(v / len(hol), 3) for k, v in why.items()},
                            frames_by_cause={k: round(v / miss.sum(), 3) for k, v in whys.items()})
        # the cells
        ok = ~miss
        fx, fy = np.interp(np.arange(n), np.flatnonzero(ok), x[ok]), np.interp(np.arange(n), np.flatnonzero(ok), y[ok])
        tot, ms = Counter(), Counter()
        for i in range(0, n):
            k = (int(fx[i] // 60), int(fy[i] // 60))
            tot[k] += 1
            ms[k] += bool(miss[i])
        cells[s] = {k: (v, ms[k] / v) for k, v in tot.items() if v >= 90}
        bad = sorted(((ms[k], k, round(ms[k] / v, 2)) for k, v in tot.items()), reverse=True)[:12]
        r["cells"] = dict(cells=len(cells[s]), over_20=sum(v[1] >= 0.2 for v in cells[s].values()),
                          top=[dict(x=k[0] * 60, y=k[1] * 60, frames=a, share=b) for a, k, b in bad],
                          top12_share=round(sum(a for a, _, _ in bad) / miss.sum(), 3))
        # the median speed of the fall just before a hole in the air
        va = [abs(y[a - 1] - y[a - 4]) / (T[a - 1] - T[a - 4]) for (a, b), p in zip(hol, pr) if p == c.AIR and a > 4 and np.isfinite(y[a - 4])]
        r["missing"]["air: |vy| before"] = q(va, 0)
        r["missing"]["share of air frames over 500 px/s"] = None
        vy = np.abs(np.r_[np.nan, np.nan, np.nan, (y[3:] - y[:-3]) / (T[3:] - T[:-3])])
        r["missing"]["share of air frames over 500 px/s"] = round(float((vy[(pl == c.AIR) & np.isfinite(vy)] > 500).mean()), 3)
        r["missing"]["share of air holes over 500 px/s"] = round(float((np.array(va) > 500).mean()), 3)
    both = [k for k in cells["REF"] if k in cells["K1"]]
    a, b = np.array([cells["REF"][k][1] for k in both]), np.array([cells["K1"][k][1] for k in both])
    res["cells REF ~ K1"] = dict(cells=len(both), corr=round(float(np.corrcoef(a, b)[0, 1]), 3), bad_in_ref=int((a > .2).sum()),
                                 bad_in_both=int(((a > .2) & (b > .2)).sum()), bad_in_k1=int((b > .2).sum()))
    res = json.loads(json.dumps(res, default=float))
    (I.OUT / "noise.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    short = lambda v: f"n {v['n']} " + " ".join(f"{k} {v[k]}" for k in ("min", "p10", "p50", "p90", "max")) if isinstance(v, dict) and v.get("n") and "p50" in v else v  # noqa: E731
    keys = list(res["REF"])
    for k in keys:
        print("--", k)
        for s in ("REF", "K1", "K2"):
            v = res[s][k]
            print("   ", s, short(v) if not isinstance(v, dict) or "p50" in v else {a: short(b) for a, b in v.items()})
    print(res["cells REF ~ K1"])


if __name__ == "__main__":
    main()
