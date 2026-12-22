"""Movement plan, measurement A: the cases behind the classes of mv_a_lib.py, to be checked by eye. Nothing decoded.

    python tools/brain/mv_a_cases.py text [CAP] [N]     # N random runs of every class, with keys, floors and mobs
    python tools/brain/mv_a_cases.py failures           # -> failures_REF.png: missed ropes, unmeant falls, hits
    python tools/brain/mv_a_cases.py strip T0 T1 [CAP]  # -> strip_<CAP>_<T0>.png: a stretch, height over time, by class
In the pictures: grey = floors, brown = ropes, the line = our feet (green on a floor, white in the air, orange on a
rope), a yellow dot = UP down, a cyan ring = a cast's key, red = a live mob at the start.
"""
import collections
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mv_a_lib import A, CLASSES, OUT, LIVE  # noqa: E402

COL = {"rest": (90, 90, 90), "knock": (0, 0, 255), "unmeant": (80, 80, 255), "redo": (180, 80, 255),
       "buff": (255, 0, 255), "trip+": (255, 200, 0), "trip-": (255, 120, 0), "shoot": (0, 200, 0),
       "loot": (0, 220, 255), "runup": (200, 160, 90), "pass": (140, 110, 60), "approach": (120, 255, 160),
       "search": (0, 140, 255), "wait0": (255, 255, 255), "wait1": (200, 200, 255), "lost": (60, 60, 60)}


def keys_in(a, t0, t1):
    out = []
    for k, v in a.cp.pr.items():
        for d, u in v:
            if d <= t1 and (u or d + .1) >= t0:
                out.append((round(d - t0, 2), k, round((u or d + .1) - d, 2)))
    return " ".join(f"{k}@{d}({l})" for d, k, l in sorted(out)[:12])


def text(a, n):
    rng = np.random.default_rng(3)
    for c in CLASSES:
        ev = [e for e in a.events(c) if e[2] >= 0.1]
        print(f"--- {c}: {len(ev)} of 0.1 s or more")
        for k in sorted(rng.permutation(len(ev))[:n]):
            i, j, L = ev[k]
            nx = next((r for r in a.casts if r["t"] >= a.T[j - 1] - 0.02), None)
            pv = next((r for r in reversed(a.casts) if r["t"] < a.T[i]), None)
            near = sorted((round(float(m[2] - a.x[i])), round(float(m[3] - a.y[i])), m[5][:4]) for m in a.cp.mobs[i]
                          if m[5] in LIVE and abs(m[2] - a.x[i]) < 700) if not np.isnan(a.x[i]) else []
            print(f"  {a.T[i]:7.1f} {L:5.2f}s floor {a.floor[i]}->{a.floor[min(j, a.n - 1)]} x {a.x[i]:.0f}->"
                  f"{a.x[j - 1]:.0f} y {a.y[i]:.0f}->{a.y[j - 1]:.0f} cast -{a.T[i] - pv['t'] if pv else 0:.1f}/+"
                  f"{nx['t'] - a.T[i] if nx else 0:.1f} on {nx['floor'] if nx else 0} | {keys_in(a, a.T[i], a.T[j - 1])}"
                  f" | mobs {near[:7]}")


def panel(a, t0, t1, title, w=620, h=330):
    i0, i1 = a.ix(t0), a.ix(t1)
    x, y = a.x[i0:i1], a.y[i0:i1]
    cx, cy = np.nanmean([np.nanmin(x), np.nanmax(x)]), np.nanmean([np.nanmin(y), np.nanmax(y)])
    s = min(1.0, (w - 40) / max(1, np.nanmax(x) - np.nanmin(x) + 160), (h - 60) / max(1, np.nanmax(y) - np.nanmin(y) + 100))
    im = np.full((h, w, 3), 24, np.uint8)

    def P(px, py):
        return int((px - cx) * s + w / 2), int((py - cy) * s + h / 2 + 12)
    for f, _ in a.outl.items():
        o = a.g.outline(f)
        cv2.polylines(im, [np.array([P(u, v) for u, v in zip(o[0], o[1])], np.int32)], False, (120, 120, 120), 2)
        cv2.putText(im, str(f), P(float(np.clip(cx, o[0][0], o[0][-1])), float(np.median(o[1])) + 14), 0, .4, (120, 120, 120), 1)
    for k in range(len(a.g.rope_x)):
        cv2.line(im, P(a.g.rope_x[k], a.g.rope_top[k]), P(a.g.rope_x[k], a.g.rope_bottom[k]), (40, 90, 150), 2)
    for m in a.cp.mobs[i0]:
        if m[5] in LIVE:
            cv2.circle(im, P(m[2], m[3] - 15), 6, (60, 60, 230), 1)
    up = a.c.heldarr["up"]
    pc = {a.cp.STAND: (90, 220, 90), a.cp.AIR: (240, 240, 240), a.cp.ROPE: (0, 150, 255)}
    for i in range(i0, min(i1, a.n - 1)):
        if np.isnan(a.x[i]) or np.isnan(a.x[i + 1]):
            continue
        cv2.line(im, P(a.x[i], a.y[i]), P(a.x[i + 1], a.y[i + 1]), pc.get(int(a.pl[i]), (90, 90, 90)), 1, cv2.LINE_AA)
        if i < len(up) and up[i] and i % 2 == 0:
            cv2.circle(im, P(a.x[i], a.y[i]), 2, (0, 255, 255), -1)
    cv2.drawMarker(im, P(a.x[i0], a.y[i0]), (255, 255, 0), cv2.MARKER_TRIANGLE_UP, 10, 2)
    for c in a.casts:
        if t0 <= c["t"] <= t1 and not np.isnan(a.x[c["i"]]):
            cv2.circle(im, P(a.x[c["i"]], a.y[c["i"]]), 7, (255, 255, 0), 1)
    cv2.putText(im, title, (8, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
    return im


def failures(a):
    P = []
    sel = [m for m in a.miss if m["rope"] == -3 and m["src"] == "stand"][:4]
    P += [panel(a, m["t"] - 0.3, m["land"] + 0.8, f"{m['t']:.1f}: missed rope {m['rope']} (never got it)") for m in sel]
    sel = [m for m in a.miss if m["regrab"] and m["cost"] > 0.45][:7]
    P += [panel(a, m["t"] - 0.6, m["regrab"] + 0.3, f"{m['t']:.1f}: rope {m['rope']} lost, again +{m['cost']:.1f} s")
          for m in sel]
    P += [panel(a, u["t0"] - 0.5, u["t1"] + 0.3, f"{u['t0']:.1f}: unmeant {u['a']} > {u['via']}, {u['s']:.1f} s"
                f"{' (hit)' if u['hit'] else ''}") for u in a.unmeant]
    P += [panel(a, h["onset"] - 0.4, h["back"] + 0.8, f"{h['onset']:.1f}: hit, thrown {h['f0']} > {h['f1']}")
          for h in a.hits if h["onset"] and h["f0"] != h["f1"]][:4]
    while len(P) % 4:
        P.append(np.full_like(P[0], 24))
    img = np.vstack([np.hstack(P[i:i + 4]) for i in range(0, len(P), 4)])
    cv2.imwrite(str(OUT / f"failures_{a.s}.png"), img)
    print("written", OUT / f"failures_{a.s}.png", len(P))


def strip(a, t0, t1):
    pps, rows = 40, []
    row = 45.0
    ys = a.y[a.ix(t0):a.ix(t1)]
    y0, y1 = np.nanmin(ys) - 30, np.nanmax(ys) + 30
    H = 230
    for s0 in np.arange(t0, t1, row):
        im = np.full((H + 34, int(row * pps), 3), 24, np.uint8)

        def Y(v):
            return int(4 + (v - y0) / (y1 - y0) * (H - 8))
        i0, i1 = a.ix(s0), a.ix(min(s0 + row, t1))
        for i in range(i0, i1):
            X = int((a.T[i] - s0) * pps)
            c = COL[str(a.cl[i])]
            cv2.line(im, (X, H + 2), (X, H + 16), c, 1)
            if not np.isnan(a.y[i]):
                im[max(0, Y(a.y[i]) - 1):Y(a.y[i]) + 2, X:X + 1] = c
        for c in a.casts:
            if s0 <= c["t"] < s0 + row and not np.isnan(a.y[c["i"]]):
                cv2.circle(im, (int((c["t"] - s0) * pps), Y(a.y[c["i"]])), 5, (0, 255, 0) if c["exp"] else (0, 0, 255), 1)
        for t in range(int(s0), int(s0 + row), 5):
            cv2.putText(im, str(t), (int((t - s0) * pps), H + 30), 0, .4, (200, 200, 200), 1)
        rows.append(im)
    leg = np.full((26, rows[0].shape[1], 3), 24, np.uint8)
    x = 6
    for k, c in COL.items():
        cv2.rectangle(leg, (x, 6), (x + 14, 20), c, -1)
        cv2.putText(leg, k, (x + 18, 18), 0, .45, (230, 230, 230), 1, cv2.LINE_AA)
        x += 108
    p = OUT / f"strip_{a.s}_{int(t0)}.png"
    cv2.imwrite(str(p), np.vstack([leg] + rows))
    print("written", p)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    m = sys.argv[1]
    if m == "text":
        text(A(sys.argv[2] if len(sys.argv) > 2 else "REF"), int(sys.argv[3]) if len(sys.argv) > 3 else 12)
    elif m == "failures":
        failures(A("REF"))
    else:
        strip(A(sys.argv[4] if len(sys.argv) > 4 else "REF"), float(sys.argv[2]), float(sys.argv[3]))
