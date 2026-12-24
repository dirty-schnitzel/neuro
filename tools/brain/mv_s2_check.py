"""Movement plan, S2: the casts looked at by eye. Per case three crops round us - the key + 0.05 s, + 0.25 s, and the
moment the star arrives (0.70 s + 1.3 ms a px) - with our feet (green), the target the lib gave (red ring; magenta = a guess), other live
mobs (yellow), the kind, the target's distance and height, and how it was found.

    python tools/brain/mv_s2_check.py K1 [N] [--dry] [--seed S]     -> S2/check_K1.png (_dry: only casts that hit nothing)
"""
import sys

import cv2
import numpy as np

import mv_s2_lib as L
import mv_i0_card as I

args = [a for a in sys.argv[1:] if not a.startswith("--")]
s, N = args[0], int(args[1]) if len(args) > 1 else 16
dry = "--dry" in sys.argv
seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
if "--seed" in sys.argv:
    N = int(args[1]) if len(args) > 2 else 16
d = L.load(s)
I.allow_card_clips()
import frames as F  # noqa: E402
from keys_anatomy import stay_dir  # noqa: E402
run, _ = stay_dir(d.a.cp.cap)
FR = [n for n, _, _ in F.clip(d.a.cp.cap, False, "mv_s2_check").frames()]      # a stay's frames keep the session's numbers
assert len(FR) == d.a.n, (len(FR), d.a.n)
cp, a = d.a.cp, d.a
rng = np.random.default_rng(seed)
pool = [c for c in d.casts if c["ok"] and c["dry"] == dry]
if dry:
    pick = [pool[i] for i in rng.permutation(len(pool))[:N]]
else:
    pick = []
    for k in L.KINDS:                                       # at least two of every kind, the rest by their share
        p = [c for c in pool if c["kind"] == k]
        pick += [p[i] for i in rng.permutation(len(p))[:2]]
    rest = [c for c in pool if not any(c is z for z in pick)]
    pick += [rest[i] for i in rng.permutation(len(rest))[:max(0, N - len(pick))]]
pick.sort(key=lambda c: c["t"])
W, H = 620, 300
rows = []
for n, c in enumerate(pick):
    tiles = []
    hit = 0.62 + 0.0013 * abs(c["tdx"] or 100) + 0.08           # the star's arrival, the number just out
    for off in (0.05, 0.25, hit):
        i = a.ix(c["t"] + off)
        p = F.picture(run, f"{FR[min(i, a.n - 1)]:06d}.png").copy()
        cam = cp.cam[i]
        ax, ay = c["x"], c["gy"]
        P = lambda x, y: (int(x - cam[0]), int(y - cam[1]))  # noqa: E731
        for m in cp.mobs[i]:
            r = d.root.get(m[0], m[0])
            tgt = r == c["tg"]
            if m[5] in L.LIVE or tgt:
                col = ((255, 0, 255) if c["how"] == "guess" else (0, 0, 255)) if tgt else (0, 255, 255)
                cv2.circle(p, P(m[2], m[3] - 15), 26, col, 2)
        if np.isfinite(a.x[i]):
            cv2.circle(p, P(a.x[i], a.y[i]), 4, (0, 255, 0), -1)
        x, y = P(ax, ay) if not np.isnan(cam[0]) else (683, 400)
        q = cv2.copyMakeBorder(p, 500, 500, 700, 700, cv2.BORDER_CONSTANT)
        q = q[y + 500 - 290:y + 500 + 130, x + 700 - 434:x + 700 + 434]
        tiles.append(cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA))
    t = np.hstack(tiles)
    k = "" if c["tdx"] is None else f" dx {c['tdx']:.0f} up {c['tdy']:.0f}"
    cv2.putText(t, f"{n + 1}: {s} {c['t']:.2f} {c['kind']} / {c['how']}{k} face {'R' if c['f'] > 0 else 'L'} "
                f"{'moving' if c['moving'] else 'still'} jdx {0 if c['dx_j'] is None else c['dx_j']:.0f}", (6, 18), 0, .6, (255, 255, 255), 2)
    rows.append(t)
    print(n + 1, round(c["t"], 2), c["kind"], c["how"], c["tdx"], c["tdy"])
for part in range(0, len(rows), 6):
    f = L.OUT / f"check_{s}{'_dry' if dry else ''}_{part // 6 + 1}.png"
    cv2.imwrite(str(f), np.vstack(rows[part:part + 6]))
    print(f)
