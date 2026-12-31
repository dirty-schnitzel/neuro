"""Movement plan, measurement G: picture sheets of the events' cases. One panel a case, 1.4 s long: our tracked feet as
dots (x blue, y red, px from the panel's first; y up is up), the model's middle copy as thin lines, the event's onset a
black line, the first flag after it green, the HP step orange; the keys down as bars below (left, right, up, shift, space).

    python tools/nav/mv_g_sheet.py knock|missed|ignored|false [REF|JJ2] [n]      -> <out>/G/sheet_<kind>_<cap>.png
"""
import sys

import cv2
import numpy as np

from mv_g_eval import OUT, look, normal, track

W, H, BAR = 460, 300, 60
KEYS = ("left", "right", "up", "shift", "space")


def panel(tr, t0, on, title, r, hp=None):
    im = np.full((H, W, 3), 255, np.uint8)
    t1 = t0 + 1.4
    i0, i1 = np.searchsorted(tr.T, (t0, t1))
    X = lambda t: int((t - t0) / 1.4 * (W - 1))  # noqa: E731
    me = tr.me[i0:i1]
    base = me[np.isfinite(me[:, 0])][0] if np.isfinite(me[:, 0]).any() else (0, 0)
    vals = np.concatenate([me[:, 0] - base[0], base[1] - me[:, 1]])
    lo, hi = np.nanmin(vals) - 5, np.nanmax(vals) + 5
    ph = H - BAR - 24
    Y = lambda v: int(24 + ph - (v - lo) / max(20.0, hi - lo) * ph)  # noqa: E731
    cv2.line(im, (X(on), 20), (X(on), H - BAR), (0, 0, 0), 1)
    if hp:
        cv2.line(im, (X(hp), 20), (X(hp), H - BAR), (0, 160, 255), 1)
    f = [t for t in r["t"][r["flag"]] if t >= on - 0.03]
    if f:
        cv2.line(im, (X(f[0]), 20), (X(f[0]), H - BAR), (0, 170, 0), 2)
        title += f" | flag +{f[0] - on:.3f}"
    sel = (r["t"] >= t0) & (r["t"] < t1) & np.isfinite(r["gx"])
    for t, i, gx, gy in zip(r["t"][sel], r["idx"][sel], r["gx"][sel], r["gy"][sel]):
        im[max(0, min(H - 1, Y(tr.me[i, 0] - gx - base[0]))), X(t)] = (255, 160, 90)
        im[max(0, min(H - 1, Y(base[1] - tr.me[i, 1] + gy))), X(t)] = (120, 120, 255)
    for t, (x, y) in zip(tr.T[i0:i1], me):
        if np.isfinite(x):
            cv2.circle(im, (X(t), Y(x - base[0])), 2, (200, 60, 0), -1)
            cv2.circle(im, (X(t), Y(base[1] - y)), 2, (0, 0, 210), -1)
    for q, k in enumerate(KEYS):
        yk = H - BAR + 4 + q * 11
        cv2.putText(im, k[:2], (1, yk + 8), 0, 0.3, (0, 0, 0), 1)
        for a, b in tr.c.pr.get(k, []):
            a, b = a + tr.lag, b + tr.lag
            if b > t0 and a < t1:
                cv2.rectangle(im, (max(16, X(max(a, t0))), yk), (X(min(b, t1)), yk + 8), (150, 150, 150), -1)
    cv2.putText(im, title, (3, 13), 0, 0.38, (0, 0, 0), 1)
    cv2.rectangle(im, (0, 0), (W - 1, H - 1), (180, 180, 180), 1)
    return im


def main():
    kind = sys.argv[1]
    s = sys.argv[2] if len(sys.argv) > 2 else "REF"
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    tr, e = track(s)
    rng = np.random.default_rng(3)
    cases = []
    if kind == "knock":
        cases = [(k["t"] - 0.5, k["t"], f"{s} {k['t']:.2f} {k['how']} HP {k['size']:.0f}", {}, k["hp_t"])
                 for k in e["knock"] if k["t"]]
    elif kind == "missed":
        cases = [(k["t"] - 0.5, k["t"], f"{s} {k['t']:.2f} dx {k['dx']:.0f} {k['why'][:22]}", {"naive": k["t"] - 0.01},
                  None) for k in e["missed"]]
    elif kind == "ignored":
        cases = [(k["t"] - 0.5, k["t"], f"{s} {k['t']:.2f} {k['kind']} {k['why']}", {"naive": k["t"] - 0.03}, None)
                 for k in e["ignored"]]
    else:
        r = look(tr, "60", limit=8.0)
        ok = normal(tr, e, r["t"])
        cases = [(r["t"][f] - 0.8, r["t"][f], f"{s} {r['t'][f]:.2f} {r['why'][f]}", {}, None)
                 for f in np.nonzero(r["flag"])[0] if ok[f]]
    pick = sorted(rng.permutation(len(cases))[:n])
    ims = []
    for q in pick:
        t0, on, title, kw, hp = cases[q]
        ims.append(panel(tr, t0, on, title, look(tr, "60", lo=on - 1.5, hi=on + 1.2, limit=8.0, **kw), hp))
    while len(ims) % 4:
        ims.append(np.full((H, W, 3), 255, np.uint8))
    out = OUT / f"sheet_{kind}_{s}.png"
    cv2.imwrite(str(out), np.vstack([np.hstack(ims[i:i + 4]) for i in range(0, len(ims), 4)]))
    print(out, len(pick), "of", len(cases))


if __name__ == "__main__":
    main()
