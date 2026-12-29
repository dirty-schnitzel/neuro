"""The hidden name tag: crops of the picture around us, with what the scene model says of every pixel, so that candidates are compared on
the CPU in seconds. Run hidden_cache.py first.

    python tools/perc/track/hidden_crops.py K3 H2 ...      -> OUT/crops/<short>_<video chunk>.npz-like pairs (.npy + .pkl); 4 processes at most

HOLE looks (kind 1): every second frame of every hole of 0.2 s or more, 240 x 250, its middle by the minimap's dot (its usual offset taken
off, 5 frames' median), drawn to the straight line between the hole's ends near them. VISIBLE looks (kind 0): 3 a second + every second
frame of the 0.4 s on both sides of a hole, 200 x 190, on the exact tag. The crop's own top-left on the screen is kept (`at`).
Per pixel 7 bytes: K (Y, U, V: the card's picture), E (B, G, R: the expected scene), bits = 1 known scenery | 2 the picture shows the scene
there (within the card's tolerance) | the highest layer drawn there << 2 (0-7; 0 also where nothing is drawn).
"""
import json
import pickle
import subprocess
import sys
import time

import numpy as np

import hidden_cache as H

sys.path[:0] = [str(H.ROOT / "tools" / "perc"), str(H.ROOT)]
OUT = H.OUT / "crops"
HOLE, SEEN = (240, 250, 120, 180), (200, 190, 100, 130)          # w, h, the tag's middle top inside


def scene(map_id, x0):
    """CardScene of the map on the CPU whose picture can be asked for a part of the screen: `part(C, x, y, w, h)`"""
    import torch
    import neuro.scene as S
    from neuro.card.scene import CardScene
    from neuro.card.space import TOL, Card
    off, back_pos, mover_pos = [0, 0], S.back_pos, S.mover_pos
    S.back_pos = lambda b, C, *a: tuple(p - o for p, o in zip(back_pos(b, C, *a), off))
    S.mover_pos = lambda b, C, *a: tuple(p - o for p, o in zip(mover_pos(b, C, *a), off))

    class Part(S.Scene):
        def _shift(self, rx, ry, C):
            return tuple(p - o for p, o in zip(super()._shift(rx, ry, C), off))
    base = Part.load(map_id, device="cpu")
    card = Card(x0, dev="cpu")
    fr = {L: a.numpy() for L, a in base.layers.items()}

    def part(C, K, x, y, w, h, X=None):
        """the crop's (K, E, bits); off the screen: zeros"""
        off[:] = x, y
        acc, unk = torch.zeros((h, w, 4)), torch.zeros((h, w), dtype=torch.bool)
        base._backs(C, w, h, 0, acc, unk, X=X)
        off[:] = 0, 0
        C2 = (C[0] + x, C[1] + y)
        sc = base._crop(C2, w, h).float()
        a = sc[..., 3:4] / 255.0
        acc.mul_(1 - a).add_(torch.cat([sc[..., :3], a], dim=2))
        unk &= a[..., 0] < 0.98
        an = base._anim(C2, w, h)
        if an is not None:
            unk |= an
        E, known = acc[..., :3].contiguous(), (acc[..., 3] > 0.98) & ~unk
        card.p = (x0 + x) & 1
        ek, kn = card.clip(card.expected(E)), card.spread(known).numpy()
        big = np.zeros((h, w, 3), np.uint8)
        ys, xs = max(0, y), max(0, x)
        ye, xe = min(700, y + h), min(1366, x + w)
        on = np.zeros((h, w), bool)
        if ye > ys and xe > xs:
            big[ys - y:ye - y, xs - x:xe - x] = K[ys:ye, xs:xe]
            on[ys - y:ye - y, xs - x:xe - x] = True
        kn = kn & on
        shows = kn & (np.abs(big - ek.numpy()).max(2) <= TOL)
        top = np.zeros((h, w), np.uint8)
        for L in sorted(fr):                             # front plane of L = the layers above it: the highest L that is still covered + 1
            f = fr[L]
            ay, ax = C2[1] - base.y0, C2[0] - base.x0
            sy, sx, ey, ex = max(0, ay), max(0, ax), min(f.shape[0], ay + h), min(f.shape[1], ax + w)
            if ey > sy and ex > sx:
                c = f[sy:ey, sx:ex] >= 128
                top[sy - ay:ey - ay, sx - ax:ex - ax][c] = L + 1
        bits = kn.astype(np.uint8) | (shows.astype(np.uint8) << 1) | (top << 2)
        return np.concatenate([big, E.round().clamp(0, 255).numpy().astype(np.uint8), bits[..., None]], 2)
    return part


def plan(s):
    """[(row, kind, x, y)] = every look to cut, the crop's top-left on the screen"""
    from hidden_strip import holes
    R = H.load(s)["rows"]
    T = np.array([r["t"] for r in R])
    seen = np.array([r["tag"] is not None and r["C"] is not None for r in R])
    d = np.array([(r["map_pos"][0] - r["tag"][0] - r["tag"][2] / 2 - r["C"][0], r["map_pos"][1] - r["tag"][1] - r["C"][1])
                  for r in R if r["tag"] and r["C"] and r["map_pos"]])
    bias = np.median(d, 0)
    me = np.array([(r["tag"][0] + r["tag"][2] / 2 + r["C"][0], r["tag"][1] + r["C"][1]) if k else (np.nan, np.nan) for r, k in zip(R, seen)])
    want = {}
    last = -9
    for i in np.where(seen)[0]:
        if T[i] - last >= 0.33:
            want[i], last = 0, T[i]
    for i, j in holes(R):
        if i == 0 or j >= len(R) or T[j] - T[i - 1] < 0.2:
            continue
        for k in [*range(i - 1, max(0, i - 25), -2), *range(j, min(len(R), j + 24), 2)]:
            if seen[k]:
                want[k] = 0
        dots = np.array([np.subtract(R[k]["map_pos"], bias) if R[k]["map_pos"] else (np.nan, np.nan) for k in range(i, j)])
        for k in range(i, j, 2):
            q = dots[max(0, k - i - 2):k - i + 3]
            u = (T[k] - T[i - 1]) / (T[j] - T[i - 1])
            line = me[i - 1] + (me[j] - me[i - 1]) * u
            p = np.nanmedian(q, 0) if np.isfinite(q).any() else line
            near = min(T[k] - T[i - 1], T[j] - T[k])
            w = max(0.0, 1 - near / 0.15) if np.abs(me[j] - me[i - 1]).max() > 40 else 0.5
            want[k] = 1
            me[k] = p * (1 - w) + line * w
    out = []
    for k in sorted(want):
        C = R[k]["C"]
        if C is None or not np.isfinite(me[k][0]):
            continue
        w, h, cx, cy = HOLE if want[k] else SEEN
        out.append((int(k), want[k], int(round(me[k][0] - C[0])) - cx, int(round(me[k][1] - C[1])) - cy))
    return R, out


def one(s, chunk):
    H.idle()
    import torch
    torch.set_num_threads(1)
    import frames as rec
    R, todo = plan(s)
    cl = rec.clip(H.CAPS[s], False, "hidden_crops", card=True)
    v = rec.video(cl.run)
    at = json.loads(open(cl.run / "frames.jsonl", encoding="utf-8").readline())["at"]
    part = scene(cl.map_id, at[0] & 1)
    mine = [q for q in todo if v.where(v.index(R[q[0]]["frame"]))[0] == chunk]
    f = {k: open(OUT / f"{s}_{chunk}_{k}.raw", "wb") for k in (0, 1)}
    idx, n, t0 = {0: [], 1: []}, {0: 0, 1: 0}, time.perf_counter()
    for k, kind, x, y in mine:
        w, h = (HOLE if kind else SEEN)[:2]
        a = part(R[k]["C"], rec.read(cl.run, R[k]["frame"]), x, y, w, h, R[k].get("X"))
        f[kind].write(a.tobytes())
        idx[kind].append((k, x, y))
    for q in f.values():
        q.close()
    (OUT / f"{s}_{chunk}.pkl").write_bytes(pickle.dumps(dict(idx=idx, par=at[0] & 1, map=cl.map_id)))
    print(s, chunk, {k: len(q) for k, q in idx.items()}, f"{time.perf_counter() - t0:.0f} s", flush=True)


def load(s, kind):
    """([(row, x, y)], [memmap per look (h, w, 7)], parity, map)"""
    w, h = (HOLE if kind else SEEN)[:2]
    idx, pics, m = [], [], None
    for p in sorted(OUT.glob(f"{s}_*.pkl"), key=lambda q: int(q.stem.split("_")[1])):
        m = pickle.loads(p.read_bytes())
        if m["idx"][kind]:
            a = np.memmap(p.with_name(f"{p.stem}_{kind}.raw"), np.uint8, "r").reshape(-1, h, w, 7)
            idx += m["idx"][kind]
            pics += list(a)
    return idx, pics, m["par"], m["map"]


def main():
    if sys.argv[1] == "--one":
        return one(sys.argv[2], int(sys.argv[3]))
    OUT.mkdir(parents=True, exist_ok=True)
    import frames as rec
    todo, live = [], []
    for s in sys.argv[1:]:
        v = rec.video(rec.clip(H.CAPS[s], False, "hidden_crops", card=True).run)
        todo += [(s, k) for k in range(v.where(len(v) - 1)[0] + 1) if not (OUT / f"{s}_{k}.pkl").exists()]
    while todo or live:
        while todo and len(live) < 4:
            s, k = todo.pop(0)
            live.append(subprocess.Popen([sys.executable, __file__, "--one", s, str(k)], cwd=H.ROOT))
        live = [p for p in live if p.poll() is None]
        time.sleep(0.5)


if __name__ == "__main__":
    main()
