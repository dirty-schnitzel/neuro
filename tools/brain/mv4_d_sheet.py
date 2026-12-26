"""PLAN-movement MV-4, measurement D: WHAT THE USER'S PACING LOOKS LIKE - x over time of the stretches with both marked platforms empty, each act in
its colour, the movement keys under it.   python tools/brain/mv4_d_sheet.py [--every]     -> mv4/d/pacing.png (12 of K4, 4 of A1; seed 4)
--every: all the stretches of 1.5 s or more, 16 a sheet -> mv4/d/all_<n>.png, for checking the acts by eye
"""
import sys

import cv2
import numpy as np

from mv4_d_acts import D, HOME, LIVE, OUT, ROPE_X

COL = dict(walk=(120, 220, 120), hops=(80, 220, 255), change=(255, 160, 40), stand=(255, 255, 255), hang=(40, 110, 220), climb=(200, 130, 160), hop0=(255, 0, 255),
           buff=(255, 90, 255), shot=(0, 170, 0), land=(0, 110, 0), knock=(60, 60, 255), off=(60, 60, 255), unseen=(90, 90, 90))
NAME = dict(walk="walk", hops="running hops", change="change of platform", stand="stand", hang="hang on the rope", climb="on the rope, same platform", hop0="hop in place", buff="buff",
            shot="cast", land="landing of a jump-shot")
W, H, Y0, Y1 = 900, 330, 34, 232


def panel(d, r):
    a, T = d.a, d.a.T
    t0, t1 = r["t"] - 1.5, r["t"] + r["s"] + 1.5
    im = np.full((H, W, 3), 26, np.uint8)
    X = lambda t: int(70 + (t - t0) / (t1 - t0) * (W - 80))  # noqa: E731
    lo, hi = -930, -80
    Y = lambda x: int(Y1 - (np.clip(x, lo, hi) - lo) / (hi - lo) * (Y1 - Y0))  # noqa: E731
    cv2.rectangle(im, (X(r["t"]), Y0), (X(r["t"] + r["s"]), Y1), (52, 52, 52), -1)
    cv2.line(im, (70, Y(ROPE_X)), (W - 10, Y(ROPE_X)), (40, 80, 130), 1)
    cv2.putText(im, "rope", (4, Y(ROPE_X) + 4), 0, .4, (70, 130, 200), 1, cv2.LINE_AA)
    i0, i1 = a.ix(t0), a.ix(t1)
    for i in range(i0, i1, 2):                                          # the ends of the platform under the user; his platform: the bar on top
        f = int(a.floor[i])
        if f in HOME:
            for z in a.outl[f][:2]:
                cv2.circle(im, (X(T[i]), Y(z)), 1, (120, 120, 60) if f == HOME[1] else (60, 120, 120), -1)
            cv2.line(im, (X(T[i]), Y0 - 6), (X(T[i]), Y0 - 3), (220, 200, 60) if f == HOME[1] else (60, 200, 200), 1)
    for i in range(i0, i1, 4):
        for m in a.cp.mobs[i]:
            if m[5] in LIVE and a.rep.get(int(m[4] or 0)) in HOME and T[i] < d.e.doomed.get(m[0], 1e9):
                cv2.circle(im, (X(T[i]), Y(m[2])), 2, (90, 90, 255) if a.rep.get(int(m[4])) == a.floor[i] else (60, 60, 130), -1)
    acts = [z for z in d.acts if z["id"] == r["id"]]
    for i in range(i0, i1):
        z = next((z for z in acts if z["t"] <= T[i] < z["t"] + z["s"]), None)
        cv2.circle(im, (X(T[i]), Y(a.x[i])), 3 if z else 1, COL[z["act"]] if z else (150, 150, 150), -1)
    for c in a.casts:
        if t0 < c["t"] < t1:
            cv2.circle(im, (X(c["t"]), Y(a.x[c["i"]])), 7, (0, 255, 0), 1)
    for n, k in enumerate(("left", "right", "up", "down", "shift")):
        y = Y1 + 16 + n * 13
        cv2.putText(im, "jump" if k == "shift" else k, (22, y + 4), 0, .38, (180, 180, 180), 1, cv2.LINE_AA)
        for p, q in a.cp.pr.get(k, []):
            q = q if q is not None else p + .1
            if q > t0 and p < t1:
                cv2.rectangle(im, (X(max(p, t0)), y - 4), (max(X(min(q, t1)), X(max(p, t0)) + 1), y + 4), (220, 200, 120), -1)
    step = 1 if t1 - t0 < 22 else 5
    for t in np.arange(0, t1 - r["t"], step):
        cv2.line(im, (X(r["t"] + t), Y1), (X(r["t"] + t), Y1 + 5), (150, 150, 150), 1)
        cv2.putText(im, f"{t:.0f}", (X(r["t"] + t) - 4, H - 6), 0, .36, (150, 150, 150), 1, cv2.LINE_AA)
    cv2.putText(im, f"{r['cap']}  {r['t']:.1f} s, empty for {r['s']:.1f} s, on {r['floor']}: " + " > ".join(z["act"] for z in acts), (70, 18), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    return im


def sheet(P, f):
    leg = np.full((58, 2 * W, 3), 26, np.uint8)
    x = 10
    for k, v in NAME.items():
        cv2.rectangle(leg, (x, 8), (x + 14, 20), COL[k], -1)
        cv2.putText(leg, v, (x + 18, 20), 0, .46, (230, 230, 230), 1, cv2.LINE_AA)
        x += 40 + 9 * len(v)
    cv2.putText(leg, "up = right on the map; grey box = nothing to shoot on either platform; bar on top: blue = upper platform (231), yellow = lower (194); red dots = live mobs (dark: on the other "
                "platform); dotted lines = the platform's ends; green ring = a cast; seconds below", (10, 46), 0, .44, (200, 200, 200), 1, cv2.LINE_AA)
    if len(P) % 2:
        P.append(np.full_like(P[0], 26))
    cv2.imwrite(str(f), np.vstack([leg] + [np.hstack(P[k:k + 2]) for k in range(0, len(P), 2)]))
    print("written", f)


if __name__ == "__main__":
    ds = {s: D(s) for s in ("K4", "A1")}
    if "--every" in sys.argv:
        L = [(d, r) for d in ds.values() for r in d.st if r["kind"] == "both" and r["s"] >= 1.5]
        for n in range(0, len(L), 16):
            sheet([panel(d, r) for d, r in L[n:n + 16]], OUT / f"all_{n // 16 + 1}.png")
    else:
        rng = np.random.default_rng(4)
        z = [r for r in ds["K4"].st if r["kind"] == "both" and r["s"] >= 2]
        pick = sorted(rng.permutation(len(z))[:12])
        w = sorted(sorted([r for r in ds["A1"].st if r["kind"] == "both"], key=lambda r: -r["s"])[:4], key=lambda r: r["t"])
        sheet([panel(ds["K4"], z[k]) for k in pick] + [panel(ds["A1"], r) for r in w], OUT / "pacing.png")
