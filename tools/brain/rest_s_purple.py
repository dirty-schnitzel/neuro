"""Rest brief, part S, question 5: the purple number / MISS over us, read in pieces of a capture (processor only, held to 4 logical cores).

    python tools/brain/rest_s_purple.py K1 [K2 ...]     -> rest/s/purple_<name>.json: dict(rows = [(t, purple px, violet px)] every 3rd frame (0.05 s),
                                                        pieces = [(t0, t1, what)]: hit = 1.3 s before to 0.2 after every hit, rest = the rests of
                                                        2 s or more, sample = 12 stretches of 8 s drawn at random (seed 1), whatever is in them)

The counts are damage_hits_purple.text_counts' (x +- 90, 40-260 px over our feet). tools/brain/rest_s_notice.py makes the events of them.
"""
import ctypes
import sys

from rest_s_lib import OUT, json, load, np
import rest_s_sheet as S
import frames as F
from keys_anatomy import stay_dir
from damage_hits_purple import box


def text_counts(k, cx, cy):
    """damage_hits_purple.text_counts on a card picture K: its crop alone turned to BGR (BT.709, 16-235; the sharpening left in)"""
    b = box(int(cx), int(cy), k.shape)
    if b is None:
        return None
    c = k[b[0]:b[1], b[2]:b[3]].astype(np.float32)
    y, u, v = 1.164 * (c[..., 0] - 16), c[..., 1] - 128, c[..., 2] - 128
    r, g, b = (np.clip(q, 0, 255) for q in (y + 1.793 * v, y - 0.213 * u - 0.533 * v, y + 2.112 * u))
    return int(((r > 150) & (b > 130) & (g < 90)).sum()), int(((b > r + 30) & (b - g > 100) & (b > 150)).sum())


from rest_s_ropes import real_hits

ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(0xF0))
rng = np.random.default_rng(1)
for s in sys.argv[1:]:
    d = load(s)
    run = stay_dir(d["cap"])[0]
    T, out = d["T"], []
    W = [(h["t"] - 1.3, h["t"] + 0.2, "hit") for h in real_hits(d)] + [(a, b, "rest") for a, b, _ in d["rests"]]
    W += [(float(t), float(t) + 8, "sample") for t in rng.uniform(T[0], T[-1] - 9, 12)]
    use = np.zeros(len(T), bool)
    for a, b, _ in W:
        use[np.searchsorted(T, a):np.searchsorted(T, b)] = True
    for i in np.flatnonzero(use):
        if i % 3:
            continue
        x, y, c = d["x"][i], d["y"][i], d["cam"][i]
        if not np.isfinite(x) or not np.isfinite(c[0]):
            continue
        v = text_counts(F.read(run, f"{i:06d}.png"), x - c[0], y - c[1])
        if v:
            out.append((round(float(T[i]), 3), v[0], v[1]))
    (OUT / f"purple_{s}.json").write_text(json.dumps(dict(rows=out, pieces=W), default=float), encoding="utf-8")
    print(s, len(out), sum(v[1] > 60 for v in out), flush=True)
