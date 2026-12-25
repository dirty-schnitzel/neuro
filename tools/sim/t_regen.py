"""T: WHAT COMES BACK BY ITSELF. The clock of the +3 MP (its period and its phase), the larger MP rises beside it, and at every beat of that clock whether HP rose by 10, against how long
we had stood still (feet within 2 px), where (stand / rope), since the last cast, hit and key. One thread, the kept replays only.

    python tools/sim/t_regen.py      -> t/regen.json"""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
import ctypes  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
from collections import Counter  # noqa: E402

ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
sys.path[:0] = ["tools/sim", "tools/brain", "tools/perc", "."]
import numpy as np  # noqa: E402
from capload import Cap  # noqa: E402
from t_lib import OUT  # noqa: E402
from t_scan import IDS, filled  # noqa: E402


def steps(T, v):
    a = np.array([np.nan if q is None else q for q in v], float)
    ok = np.flatnonzero(np.isfinite(a))
    d = np.diff(a[ok])
    return [(float(T[ok[j + 1]]), float(d[j]), float(a[ok[j + 1]]), int(ok[j + 1])) for j in np.flatnonzero(d)]


def main():
    out, rows = {}, []
    for s in sys.argv[1:] or [k for k in IDS if not k.startswith("12") and k != "M3"]:
        try:
            c = Cap(IDS[s])
        except Exception as e:  # noqa: BLE001
            print(s, "not loaded", repr(e)[:150], flush=True)
            continue
        T, me = c.T, filled(c.T, c.me)
        H, M = steps(T, c.hp), steps(T, c.mp)
        hmax = c.hp_max[len(T) // 2]
        cost = Counter(int(-z[1]) for z in M if z[1] < 0).most_common(1)[0][0]
        beat = [z for z in M if z[1] in (3, 3 + cost)]
        tb = np.array([z[0] for z in beat])
        k = np.concatenate([[0], np.cumsum(np.round(np.diff(tb) / 10.0))])
        per = np.polyfit(k, tb, 1)
        res = tb - np.polyval(per, k)
        gaps = np.diff(tb)
        g = gaps[(gaps > 8) & (gaps < 12)]
        extra = []
        for z in M:
            if z[1] == 3 + cost:
                b = [q for q in M if 0 < z[0] - q[0] <= 0.6 and q[1] == -cost]
                a = [q for q in M if 0 < q[0] - z[0] <= 0.6 and q[1] == -cost]
                extra.append((bool(b), bool(a)))
        ticks = np.polyval(per, np.arange(-1, T[-1] / per[0] + 1))
        kk = sorted([(p[0], p[1] if p[1] is not None else 1e9) for v in c.pr.values() for p in v])
        casts, falls = [z[0] for z in M if z[1] in (-cost, 3 - cost)], [z[0] for z in H if z[1] < 0]
        for tk in ticks:
            i = int(np.searchsorted(T, tk))
            if not 60 < i < len(T) - 60:
                continue
            j = i
            while j > 0 and np.isfinite(me[j, 0]) and abs(me[j] - me[i]).max() <= 2:
                j -= 1
            h = c.hp[max(0, i - 40)]
            before = lambda v: round(min([tk - q for q in v if q <= tk], default=999.0), 1)  # noqa: E731
            rows.append(dict(s=s, t=round(float(tk), 2), still=round(float(T[i] - T[j]), 1), place=int(c.place[i]), hp=h, max=hmax, up=[z[1] for z in H if abs(z[0] - tk) <= 0.5],
                             cast=before(casts), hit=before(falls), key=before([a for a, _ in kk]), held=any(a < tk < b for a, b in kk)))
        tens = [z for z in H if z[1] == 10]
        out[s] = dict(beats=len(beat), of=float(T[-1] / 10), period=float(per[0]), residual_sd=float(res.std()), gap=[float(g.min()), float(np.median(g)), float(g.max())], cost=cost,
                      rises=dict(Counter(int(z[1]) for z in M if z[1] < 40 and z[1] > 0)), refunds=len(extra), before=sum(e[0] for e in extra), after=sum(e[1] for e in extra),
                      tens=len(tens), tens_off=[round(float(min(abs(z[0] - q) for q in ticks)), 2) for z in tens], maxima=sorted({(a, b) for a, b in zip(c.hp_max, c.mp_max) if a and b}))
        o = out[s]
        print(f"{s:6s} beats {o['beats']:4d} of {o['of']:.0f}; period {o['period']:.4f} (sd {o['residual_sd']:.2f}; gaps {np.round(o['gap'], 2)}); cast {cost}; MP rises < 40 {o['rises']}; +{3 + cost}: {len(extra)}, "
              f"a -{cost} within 0.6 s before {o['before']} / after {o['after']}; +10 HP {len(tens)} off the beat {o['tens_off'][:6]}; maxima {o['maxima']}", flush=True)
    low = [r for r in rows if r["hp"] is not None and r["hp"] <= r["max"] - 10]
    print("\nbeats with HP 10 or more under the maximum:", len(low))
    for a, b in ((0, 1), (1, 3), (3, 5), (5, 8), (8, 10), (10, 12), (12, 20), (20, 9999)):
        for pl in sorted({r["place"] for r in low}):
            q = [r for r in low if a <= r["still"] < b and r["place"] == pl]
            if q:
                print(f"  still {a}-{b} s, place {pl} (0 stand 1 air 3 rope): beats {len(q)}, with +10 HP {sum(10 in r['up'] for r in q)}", dict(Counter(r["s"] for r in q)))
    out["rows"] = rows
    (OUT / "regen.json").write_text(json.dumps(out, default=float), encoding="utf-8")
    for r in rows:
        if 10 in r["up"] or (r["still"] >= 5 and r["hp"] is not None and r["hp"] <= r["max"] - 10):
            print("   ", r)


if __name__ == "__main__":
    main()
