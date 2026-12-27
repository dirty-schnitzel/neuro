"""The picture sheets of cf_rope_climbs.py and cf_land_ways.py (their JSON first).

    python tools/brain/cf_rope_sheets.py rope            -> careful/sheet_rope_waits.png   12 waits on CF: the stop begins / its middle / the up key goes down for good / the exit
    python tools/brain/cf_rope_sheets.py rope CF t t ..  -> careful/sheet_rope_<n>.png     the climbs that began at these times
    python tools/brain/cf_rope_sheets.py land            -> careful/sheet_land_mob.png     ways down with a mob at the landing: 1 s before / the take-off / half way / the landing / +0.3 s
    python tools/brain/cf_rope_sheets.py land CF t t ..  -> careful/sheet_land_<n>.png
Red dot = our feet (yellow: our tag not seen, carried), magenta line = the tracked body of every live mob, green line = the rope's top / the landing x.
"""
import json
import sys

import cf_rope_lib as R
import numpy as np

import cv2


def crop(w, t, cx, cy, mark, W=460, HH=300, wide=2.0):
    i = w.cp.at(t)
    img, cam = R.L.frame(w.s, float(w.T[i])).copy(), w.cp.cam[i]
    if np.isnan(cam[0]):
        cam = w.cp.cam[max(0, i - 30)]
    P = lambda x, y: (int(x - cam[0]), int(y - cam[1]))  # noqa: E731
    for k, n in w.at_frame[i]:
        z = w.mobs[k]
        a, b = P(z.x[n] - R.HALF[z.kind], z.y[n] + 4), P(z.x[n] + R.HALF[z.kind], z.y[n] + 4)
        cv2.line(img, a, b, (255, 0, 255), 3)
    m = P(*mark)
    cv2.line(img, (m[0], m[1] - 6), (m[0], m[1] + 14), (0, 255, 0), 3)
    cv2.circle(img, P(w.x[i], w.y[i]), 5, (0, 0, 255) if w.ok[i] else (0, 255, 255), -1)
    ww, hh = int(W / 0.72), int(HH / 0.72)
    p = cv2.copyMakeBorder(img, hh, hh, ww, ww, cv2.BORDER_CONSTANT)
    a, b = P(cx, cy)
    a, b = a + ww, b + hh
    a, b = min(max(a, ww // 2), p.shape[1] - ww // 2), min(max(b, hh // 2), p.shape[0] - hh // 2)
    return cv2.resize(p[b - hh // 2:b + hh // 2, a - ww // 2:a + ww // 2], (W, HH), interpolation=cv2.INTER_AREA)


def row(w, moments, cx, cy, mark, text):
    c = [crop(w, t, cx, cy, mark) for t in moments]
    r = np.hstack(c)
    bar = np.zeros((20, r.shape[1], 3), np.uint8)
    cv2.putText(bar, text, (4, 14), 0, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
    for k, t in enumerate(moments):
        cv2.putText(r, f"{t - moments[0]:+.2f} s", (k * 460 + 6, 18), 0, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, r])


def rope(s, ts, name):
    w = R.W(s)
    Z = json.loads((R.L.CAREFUL / "rope_climbs.json").read_text(encoding="utf-8"))[s]
    if ts:
        Z = [min(Z, key=lambda z: abs(z["t0"] - t)) for t in ts]
    rows = []
    for z in Z:
        S = z["stops"]
        if S:
            a, b = S[0][0], S[-1][0] + S[-1][1]
            m = [a, (a + b) / 2, b, z["t1"]]
        else:
            m = [z["t1"] - 1.0, z["t1"] - 0.75, z["t1"] - 0.4, z["t1"]]
        txt = (f"{s} {z['t0']:.1f} s  rope {z['r']}  waits {z['wait']} s at {[q[2] for q in S]} px under the top; edge of the nearest body from the rope: {z.get('g_stop')} at the stop, "
               f"{z.get('g_go')} at the go, {z['gend']} at the exit; ends {z['end']}  {'HIT' if z['hit'] else 'MISS over us' if z['touched'] else 'not touched'}")
        rows.append(row(w, m, z["rx"], z["top"] + 10, (z["rx"], z["top"]), txt))
    cv2.imwrite(str(R.L.CAREFUL / name), np.vstack(rows))


def land(s, ts, name, extra=()):
    rows = []
    for s, ts in ((s, ts),) + tuple(extra):
        w = R.W(s)
        Z = json.loads((R.L.CAREFUL / "land_ways.json").read_text(encoding="utf-8"))[s]
        for t in ts:
            z = min(Z, key=lambda z: abs(z["t0"] - t))
            m = [z["t0"] - 1.0, z["t0"], (z["t0"] + z["land"]) / 2, z["land"], z["land"] + 0.3]
            txt = (f"{s} {z['t0']:.1f} s  floor {z['a']} -> {z['b']} {z['kind']}  nearest body from the landing point {z['g0']:.0f} px at the take-off, {z['g1']:.0f} at the landing; "
                   f"4 s before: still {z['still']} s, turned {z['turns']}  {'HIT' if z['hit'] else 'MISS over us' if z['touched'] else 'not touched'}")
            rows.append(row(w, m, (z["x0"] + z["xl"]) / 2, z["yl"] - 110, (z["xl"], z["yl"]), txt))
    cv2.imwrite(str(R.L.CAREFUL / name), np.vstack(rows))


if __name__ == "__main__":
    what = sys.argv[1]
    s, ts = (sys.argv[2], [float(v) for v in sys.argv[3:]]) if len(sys.argv) > 2 else (None, None)
    if what == "rope":
        if s:
            rope(s, ts, f"sheet_rope_{s}_{ts[0]:.0f}.png")
        else:
            rope("CF", [22.1, 190.4, 228.1, 242.6, 364.4, 619.0, 675.0, 808.9, 890.6, 947.2, 1159.6, 1193.5], "sheet_rope_waits.png")
    elif s:
        land(s, ts, f"sheet_land_{s}_{ts[0]:.0f}.png")
    else:
        land("CF", [149.5, 401.6, 488.5, 644.5, 1211.8, 1221.7], "sheet_land_mob.png", (("K3", [344.0, 509.3, 845.4, 1021.9, 1347.2, 1465.8]),))
