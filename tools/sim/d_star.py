"""Letter d: the star's flight as the game draws it: each picture of 0.35-0.95 s after a cast's key less the static part (the median of the strip), cut between us and the mob.
    python tools/sim/d_star.py K1 CAST ...   -> d/star_<cap>_<cast>.png"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import Cap, cv2, np
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\d")
c = Cap(sys.argv[1])
for k in map(int, sys.argv[2:]):
    q = c.casts[k]; a = c.at(q["t"] + .30); b = c.at(q["t"] + 1.0); me = c.me[a]; f = q["f"]; far = q["tdx"] + 60; rows = []; S = []
    x0, x1 = (me[0] - 70, me[0] + far) if f > 0 else (me[0] - far, me[0] + 70)
    for i in range(a, b, 2):
        p, (cx, cy) = c.pic(i), c.cam[i]; u, v = int(x0 - cx), int(me[1] - 75 - cy)
        w = int(x1 - x0); S.append((c.T[i] - q["t"], p[v:v + 75, u:u + w].astype(np.float32) if u >= 0 and u + w <= 1366 else None))
        t = p[max(0, v):v + 75, max(0, u):int(x1 - cx)].copy(); cv2.putText(t, f"{c.T[i] - q['t']:.3f}", (2, 12), 0, .4, (0, 255, 255), 1); rows.append(t)
    w = min(r.shape[1] for r in rows); rows = [r[:, :w] for r in rows]; n = (len(rows) + 2) // 3
    rows += [np.zeros_like(rows[0])] * (3 * n - len(rows))
    cv2.imwrite(str(OUT / f"star_{sys.argv[1]}_{k}.png"), np.hstack([np.vstack(rows[j * n:(j + 1) * n]) for j in range(3)])); print(k, q["tdx"], q["f"], q["kind"], q["sw"], q["rc"], q["t"])

    ok = [x for x in S if x[1] is not None]; med = np.median([x[1] for x in ok], 0)
    D = [np.clip((x[1] - med) * 4 + 128, 0, 255).astype(np.uint8) for x in ok]
    for x, z in zip(ok, D): cv2.putText(z, f"{x[0]:.3f}", (2, 12), 0, .4, (0, 255, 255), 1)
    n = (len(D) + 1) // 2; D += [np.zeros_like(D[0])] * (2 * n - len(D)); cv2.imwrite(str(OUT / f"stardiff_{sys.argv[1]}_{k}.png"), cv2.resize(np.hstack([np.vstack(D[j * n:(j + 1) * n]) for j in range(2)]), None, fx=2, fy=2, interpolation=0))
