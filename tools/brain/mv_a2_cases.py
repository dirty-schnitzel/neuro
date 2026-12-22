"""Movement plan, measurement A2: the cases behind the classes on a card capture, to be judged by eye. Nothing decoded.

    python tools/brain/mv_a2_cases.py K1 trip approach wait miss [--n 16] [--seed 5]
        -> A2/cases_<cap>_<what>.png and one text line a case (keys, floors, mobs, casts). Runs of 0.1 s or more (wait: all of
        0.3 s or more: a shorter one is a cut piece of a longer stand). Picture legend: mv_a_cases.py's.
    python tools/brain/mv_a2_cases.py K1 approach_all    # every approach run >= 0.1 s: does it go TOWARDS the next cast's mob?
"""
import argparse
import bisect
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a2_lib import OUT, load, q, qs  # noqa: E402
from mv_a_cases import keys_in, panel  # noqa: E402
from mv_a_lib import LIVE  # noqa: E402


def line(a, i, j, extra=""):
    L = a.T[j] - a.T[i]
    nx = next((r for r in a.casts if r["t"] >= a.T[j] - 0.02), None)
    pv = next((r for r in reversed(a.casts) if r["t"] < a.T[i]), None)
    near = [] if np.isnan(a.x[i]) else sorted(((round(float(m[2] - a.x[i])), round(float(m[3] - a.y[i])), m[5][:4]) for m in a.cp.mobs[i]
                                              if m[5] in LIVE and abs(m[2] - a.x[i]) < 700), key=lambda r: abs(r[0]))
    around = ",".join(dict.fromkeys(str(c) for c in a.cl[max(0, i - 30):min(a.n, j + 30)]))
    return (f"{a.T[i]:7.1f} {L:5.2f}s fl {a.floor[i]}>{a.floor[min(j, a.n - 1)]} x {a.x[i]:.0f}>{a.x[j]:.0f} y {a.y[i]:.0f}>{a.y[j]:.0f}"
            f" cast -{a.T[i] - pv['t'] if pv else 0:.1f}/+{nx['t'] - a.T[i] if nx else 0:.1f} on {nx['floor'] if nx else 0} | "
            f"{keys_in(a, a.T[i] - 0.3, a.T[j] + 0.1)} | {near[:5]} | {around} {extra}")


def victim(a, c):
    k = next((k for k in a.kills if k["cast"] is not None and a.casts[k["cast"]] is c), None)
    return k["vic"][0] if k and k["vic"] else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("cap"), p.add_argument("what", nargs="+")
    p.add_argument("--n", type=int, default=16), p.add_argument("--seed", type=int, default=5)
    o = p.parse_args()
    a = load(o.cap)
    rng = np.random.default_rng(o.seed)
    for w in o.what:
        if w == "approach_all":
            tow = same = n = 0
            sec, bad = [0.0, 0.0], []
            st = [r["start"] for r in a.casts]
            for i, j, L in a.events("approach"):
                if L < 0.1:
                    continue
                b = bisect.bisect_left(st, a.T[j - 1] - 0.02)
                v = victim(a, a.casts[b]) if b < len(st) else None
                m0 = next((m for m in a.cp.mobs[i] if m[0] == v), None) if v is not None else None
                if m0 is None:
                    continue
                n += 1
                m1 = next((m for m in a.cp.mobs[j - 1] if m[0] == v), m0)
                d0, d1 = abs(m0[2] - a.x[i]), abs(m1[2] - a.x[j - 1])
                net = a.x[j - 1] - a.x[i]
                ok = np.sign(net) == np.sign(m0[2] - a.x[i]) or abs(net) < 5
                tow += ok
                sec[0 if ok else 1] += L
                if not ok:
                    bad.append((round(float(a.T[i]), 1), round(L, 2), round(float(d0)), round(float(d1))))
            print(f"approach runs >= 0.1 s whose next cast's killed mob was on the screen at the start: {n}; towards it {tow} "
                  f"({100 * tow / n:.0f} %), {sec[0]:.0f} s against {sec[1]:.0f} s away; away (t, s, distance before, after):", bad[:12],
                  "distance:", qs(q([b[2] for b in bad], 0)))
            continue
        if w == "miss":
            ev = [(a.ix(m["t"]), a.ix(m["land"]), m["land"] - m["t"], m) for m in a.miss]
        elif w == "trip":
            ev = [(x["i0"], x["i1"], x["s"], x) for x in a.X]
        else:
            ev = [(i, j - 1, L, None) for k in (("wait0", "wait1") if w == "wait" else (w,)) for i, j, L in a.events(k)
                  if L >= (0.3 if w == "wait" else 0.1)]
        print(f"--- {w}: {len(ev)}, total {sum(e[2] for e in ev):.1f} s")
        P = []
        for k in sorted(rng.permutation(len(ev))[:o.n]):
            i, j, L, d = ev[k]
            ex = ""
            if w == "trip":
                ex = f"{d['kind']} casts {d['casts']} ropes {d['ropes']}"
            if w == "miss":
                ex = (f"rope {d['rope']} x0 {d['x0']:.0f} x1 {d['x1']:.0f} closest {d['closest']:.0f} up {d['up_s']:.2f}s from {d['src']} "
                      f"y {d['y0']:.0f} top reached {d['ymin']:.0f} rope {d['rt']:.0f}..{d['rb']:.0f} regrab {d['regrab']}")
            print(f"[{len(P)}]", line(a, i, j, ex))
            s0 = a.ix(a.T[i] - 0.5)
            while s0 < j and np.isnan(a.x[s0]):
                s0 += 1
            if np.isnan(a.x[s0]):
                P.append(np.full((330, 620, 3), 24, np.uint8))
                continue
            P.append(panel(a, a.T[s0], a.T[j] + 0.6, f"[{len(P)}] {a.T[i]:.1f} {L:.2f}s {ex[:60]}"))
        while len(P) % 4:
            P.append(np.full_like(P[0], 24))
        f = OUT / f"cases_{o.cap}_{w}.png"
        cv2.imwrite(str(f), np.vstack([np.hstack(P[k:k + 4]) for k in range(0, len(P), 4)]))
        print("written", f)


if __name__ == "__main__":
    main()
