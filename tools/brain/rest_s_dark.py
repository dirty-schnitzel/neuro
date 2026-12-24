"""Rest brief, part S, question 4: DARK SIGHT on the footage (key 4, K2 and K4; no other capture has a press).

    python tools/brain/rest_s_dark.py     -> rest/s/dark.json, dark.png + a print

The buff's icon (cut from K2 1522.30, top right of the screen) is looked for every 0.25 s from 1 s before each press on, until it is gone for 1 s:
the time it shows = Dark Sight on. In it: our keys, MP steps, place, how far we moved, and the TOUCHES: runs of frames in which a live mob's body box
crosses our body line (rest_s_rule's 55 px, joined under 0.5 s), with whether HP fell 0.1-0.9 s after its frames.
"""
import collections

import cv2

from rest_s_lib import OUT, json, load, np
from rest_s_mobs import info
from rest_s_ropes import LIVE, real_hits
import rest_s_sheet as S

d2 = load("K2")
p = S.pic(d2, S.ix(d2, 1522.3))
ICON = p[4:30, 1366 - 30:1366 - 4]
cv2.imwrite(str(OUT / "dark_icon.png"), cv2.resize(p[0:40, 1246:1366], None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))


def shown(p):
    r = cv2.matchTemplate(p[0:40, 1000:1366], ICON, cv2.TM_CCOEFF_NORMED)
    return float(r.max())


out, P = [], []
for s in ("K2", "K4"):
    d = load(s)
    T = d["T"]
    ht = np.array([h["t"] for h in real_hits(d)])
    done = -1.0
    for a, b in d["pr"]["4"]:
        t, on, off, sc = a - 1, None, None, []
        if a < done:
            print(s, a, "pressed while it was on")
        while t < T[-1]:
            v = shown(S.pic(d, S.ix(d, t)))
            sc.append((round(t, 2), round(v, 2)))
            if v > 0.8:
                on, off = on or t, t
            if (on and t - off > 1) or (not on and t > a + 2.3):
                break
            t += 0.25
        r = dict(s=s, press=a, on=on, off=off, scores=sc[:16] + sc[-6:], mp=[(round(z[1] - a, 2), z[2]) for z in d["mpch"] if a - 0.1 < z[1] < (off or a) + 1])
        if on:
            done = off
            i, j = S.ix(d, on), S.ix(d, off + 0.1)
            r["keys"] = sorted((round(q[0] - on, 2), k) for k, v in d["pr"].items() for q in v if on - 1 < q[0] < off + 1)
            r["place_s"] = {n: round(float((d["pl"][i:j] == c).sum() / 60), 1) for n, c in (("stand", 0), ("air", 1), ("rope", 3))}
            r["moved"] = [float(np.nanmax(d[c][i:j]) - np.nanmin(d[c][i:j])) for c in ("x", "y")]
            runs = {}
            R = []
            for q in range(i, j):
                x, y = d["x"][q], d["y"][q]
                for m in d["mobs"][q]:
                    bx = info(m[1])["fly_box"] or info(m[1])["walk_box"]
                    if m[5] in LIVE and m[2] is not None and abs(m[2] - x) <= bx[0] - 4 and m[3] - bx[1] + 4 <= y and y - 55 <= m[3] - bx[2] - 4:
                        z = runs.get(m[0])
                        if z and T[q] - z[1] < 0.5:
                            z[1], z[2] = float(T[q]), z[2] + 1
                        else:
                            runs[m[0]] = z = [float(T[q]), float(T[q]), 1, int(d["pl"][q])]
                            R.append(z)
            r["touches"] = [dict(t=z[0], s=round(z[1] - z[0], 2), frames=z[2], place=z[3], hit=bool(((ht > z[0] + 0.1) & (ht < z[1] + 0.9)).any())) for z in R]
            r["hits_in_it"] = [float(v) for v in ht if on <= v <= off]
            for t in [a - 0.3, on + 0.5] + [z["t"] + 0.1 for z in r["touches"][:4]] + [off, off + 0.6]:
                P.append(S.crop(d, S.ix(d, t), f"{s} {t:.2f} ({t - on:+.1f} s)"))
        else:
            for t in (a - 0.3, a + 0.3, a + 0.5, a + 0.7, a + 1.2):
                P.append(S.crop(d, S.ix(d, t), f"{s} {t:.2f} NO ICON"))
        while len(P) % 8:
            P.append(np.zeros_like(P[0]))
        out.append(r)
        print({k: v for k, v in r.items() if k != "scores"}, "\n   ", r["scores"][:12], r["scores"][-6:], flush=True)
(OUT / "dark.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
S.sheet(P, 8, "dark.png")
