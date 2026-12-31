"""STILL STRETCHES one can see: feet on the ground, |speed| <= 40 px/s, no swing, no buff's action, no key down but a chord's own first 0.1 s - a run of them, whatever began it; each named by the last
thing before it (0.6 s back at most from its start): hit | rope's top | another floor | after a jump-shot / hop | a swing on the ground | a walk of ours; and whether a mob was there to shoot.

    python tools/brain/stall_still.py            how many a minute of 0.2 / 0.3 / 0.5 / 1.0 s or more, seconds a minute, bot and user; after a hit the longest one in 2 s
    python tools/brain/stall_still.py sheet      -> stalls/sheet_<s>.png: the longest of each kind on the frames (its start, middle, end)
"""
import json
import sys

import numpy as np

import stall_lib as Z
from stall_moments import events, grid, pc

FROM = ("hit", "rope's top", "another floor", "after a jump-shot", "after a hop", "swing on the ground", "a walk")


def still(z):
    g = grid(z)
    m = g.play & np.isin(g.c, ("stand+", "stand-")) & (np.abs(g.v) <= 40)
    d = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0]))
    ev = events(z)
    marks = [(t, k) for k in ("hit", "rope's top", "another floor", "after a jump-shot", "after a hop") for t, _ in ev[k]] + [(c[0] + c[1], "swing on the ground") for c in z.C if c[2] == "ground"]
    tm = {k: np.array(sorted(t for t, q in marks if q == k)) for k in FROM[:-1]}
    out = []
    for a, b in zip(d[::2], d[1::2]):
        t0, s = g.t[a], (b - a) / 60
        nm = "a walk"
        for k in FROM[:-1]:
            w = 1.3 if k == "hit" else 0.3
            v = tm[k]
            i = np.searchsorted(v, t0 + 0.08) - 1
            if len(v) and i >= 0 and t0 - v[i] < w:
                nm = k
                break
        out.append(dict(t=float(t0), s=s, why=nm, shoot=float(g.shoot[a:b].mean())))
    return out


def frames(z):
    """t of the reader -> the picture: the stay's folder and its frame times on the reader's clock"""
    import dump  # noqa: F401
    import frames as F
    from capload import load_keys, presses, stay_dir
    import capload
    import mv_i0_card as I
    I.allow_card_clips()
    cap = {"H7": "20261227_144405_card#0", "H3": "20261227_235209_card#0", "CF": I.CARD.get("CF", "20261226_233516_card#0"), "K3": I.CARD["K3"]}[z.s]
    d = stay_dir(cap)[0]
    T = np.array([json.loads(x)["t"] for x in open(d / "frames.jsonl", encoding="utf-8")])
    o = 0.0
    if z.isbot:
        a = np.array([x[0] for x in presses(load_keys(d)).get("shift", [])])
        b = np.array([x[0] for x in z.pr["shift"]])
        hit = lambda o: (np.abs(a[np.clip(np.searchsorted(a, b + o), 0, len(a) - 1)] - b - o) < 0.006).sum()   # noqa: E731
        o = max(np.arange(-6, 14, 0.004), key=hit)
        print(z.s, "offset", round(o, 3), "pairs", hit(o), "of", len(b))
        o += 0.077 - z.lag                          # (a key shows 0.077 s later on the recording, `lag` on the hunt's clock)
    return lambda t: F.picture(d, f"{int(np.argmin(np.abs(T - t - o))):06d}.png")


def sheet(s, n=2):
    import cv2
    z = Z.load(s)
    pic = frames(z)
    v = still(z)
    rows = []
    for k in FROM[:-1]:
        for q in sorted([q for q in v if q["why"] == k and q["shoot"] > 0.5], key=lambda q: -q["s"])[:n]:
            tiles = []
            for t in (q["t"] - 0.15, q["t"] + 0.05, q["t"] + q["s"] / 2, q["t"] + q["s"], q["t"] + q["s"] + 0.25):
                im = pic(t)
                i = z.at(t)
                sx, sy = z.x[i] - z.cam[i][0], z.y[i] - z.cam[i][1]
                if np.isnan(sx):
                    sx, sy = 683, 400
                a, b = int(np.clip(sx - 260, 0, 1366 - 520)), int(np.clip(sy - 200, 0, 768 - 300))
                w = im[b:b + 300, a:a + 520].copy()
                cv2.putText(w, f"{t:.2f}", (6, 18), 0, 0.55, (0, 255, 255), 2)
                tiles.append(w)
            tiles[0][-24:] = 0
            cv2.putText(tiles[0], f"{s} {k}: still {q['s']:.2f} s from {q['t']:.2f}", (4, 293), 0, 0.5, (255, 255, 255), 1)
            rows.append(np.hstack(tiles))
            print(s, k, q)
    cv2.imwrite(str(Z.OUT / f"sheet_{s}.png"), cv2.resize(np.vstack(rows), None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "sheet" in sys.argv:
        sys.path[:0] = [str(Z.B.ROOT / "tools" / "perc"), str(Z.B.ROOT / "tools" / "perc" / "track")]
        for s in sys.argv[2:] or ("H3", "H7"):
            sheet(s)
        return
    A = {s: still(Z.load(s)) for s in Z.BOTS + Z.USERS}
    print("still stretches a minute of play: all | with a mob to shoot most of the time;  >=0.2 >=0.3 >=0.5 >=1.0 s, seconds a minute")
    for s, v in A.items():
        m = Z.load(s).min
        f = lambda v: " ".join(f"{sum(q['s'] >= x for q in v) / m:6.2f}" for x in (0.2, 0.3, 0.5, 1.0)) + f"  {sum(q['s'] for q in v) / m:5.2f}"     # noqa: E731
        print(f"  {s} {f(v)} | {f([q for q in v if q['shoot'] > 0.5])}")
    print("by what came before (a minute of play): >=0.2 >=0.3 >=0.5 s, seconds a minute, the longest")
    for k in FROM:
        print(k)
        for s, v in A.items():
            m = Z.load(s).min
            w = [q for q in v if q["why"] == k]
            print(f"   {s} " + " ".join(f"{sum(q['s'] >= x for q in w) / m:6.2f}" for x in (0.2, 0.3, 0.5)) + f"  {sum(q['s'] for q in w) / m:5.2f}  {max([q['s'] for q in w], default=0):.2f}")
    print("after a hit (not on a rope): the longest still stretch that begins in 2 s: p50 p75 p90 | share with 0.2 / 0.3 / 0.5 s or more; [95 % of the 0.3 share]")
    rng = np.random.default_rng(0)
    for s, v in A.items():
        z = Z.load(s)
        for nm, f in (("all", lambda i: True), ("two or more near", lambda i: i["mobs"] > 1)):
            r = np.array([max([q["s"] for q in v if t <= q["t"] < t + 2.0], default=0.0) for t, i in events(z)["hit"] if not i["rope"] and f(i)])
            b = [np.mean(rng.choice(r, len(r)) >= 0.3) for _ in range(1000)]
            print(f"   {s} {nm:18s} n {len(r):3d} | " + " ".join(f"{x:.2f}" for x in np.percentile(r, [50, 75, 90])) + " | " + " ".join(f"{np.mean(r >= x):.2f}" for x in (0.2, 0.3, 0.5)) + f" [{np.percentile(b, 2.5):.2f} {np.percentile(b, 97.5):.2f}]")
    json.dump(A, open(Z.OUT / "still.json", "w"))


if __name__ == "__main__":
    main()
