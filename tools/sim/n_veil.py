"""Letter n: Perion's drifting cloud veil lies over the numbers, so the exact comparison of n_read.py refuses them. For the casts
left with fewer than two numbers, the box over the target is read again with each digit allowed ONE gain (0.35-1) and one offset a
channel: picture = gain x digit + offset; the residual divided by the gain must stay under 30 levels.

    python tools/sim/n_veil.py JJ2 [cast ...]     -> n/numbers_JJ2v.jsonl (n_assign.py reads both files)
"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import n_read as N
from n_lib import *
LIM = 30.


def fit(p, v):
    """rms / gain of p (n, 3) against the glyph's colours v (n, 3): one gain, an offset a channel"""
    vc, pc = v - v.mean(0), p - p.mean(0); g = float((vc * pc).sum() / (vc * vc).sum())
    if not .35 <= g <= 1.08: return 999.
    return float(np.sqrt(((pc - g * vc) ** 2).mean())) / g


def rms(self, img, x, y, free):
    if x < 0 or y < 0 or x + self.w > img.shape[1] or y + self.h > img.shape[0]: return 999., 0
    m = self.m & free[y:y + self.h, x:x + self.w]; n = int(m.sum())
    if n < .33 * self.n: return 999., n
    return fit(img[y:y + self.h, x:x + self.w][m].astype(np.float32), self.var[0][m]), n


def quick(self, img, x, y, free):
    if x < 0 or y < 0 or x + self.w > img.shape[1] or y + self.h > img.shape[0]: return 999.
    m = self.m[::2] & free[y:y + self.h:2, x:x + self.w]
    if m.sum() < .16 * self.n: return 999.
    return fit(img[y:y + self.h:2, x:x + self.w][m].astype(np.float32), self.var[0][::2][m])


class Veil(N.Reader):
    def find(self, crop, gl):
        out = []; G = crop[:, :, 1].astype(np.float32)
        for g in gl:
            if G.shape[0] < g.h or G.shape[1] < g.w: continue
            r = cv2.matchTemplate(G, g.t1, cv2.TM_CCOEFF_NORMED, mask=g.m1); r[~np.isfinite(r)] = 0
            for _ in range(6):
                _, e, _, (x, y) = cv2.minMaxLoc(r)
                if e < .9: break
                out.append((1 - e, g, x, y)); r[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4] = 0
        return sorted(out, key=lambda z: z[0])

    def crop_read(self, f):
        found = [(r[4], r) for _, g, x, y in self.find(f, self.last) if (r := self.chain(f, g, x, y))]; out = []
        for e, r in sorted(found, key=lambda z: z[0]):                       # the best first; nothing over a digit already read
            if not any(abs(x - a) < 9 and abs(y - b) < 9 for q in out for _, a, b in q[5] for _, x, y in r[5]): out.append(r)
        return out


if __name__ == "__main__":
    N.Glyph.rms, N.Glyph.quick = rms, quick
    import n_assign as NA
    s = sys.argv[1]; c, tr, P, own, given, ft = NA.assign(s, veil=False); R = Veil(N.SMALL[s], False); R.tol = (0, LIM)
    ks = list(map(int, sys.argv[2:])) or [k for k in range(len(c.casts)) if k not in own or P[own[k][0]][1] is None]
    fh = open(OUT / f"numbers_{s}v.jsonl", "w", encoding="utf-8")
    for j, k in enumerate(ks):
        cs = c.casts[k]; lag = ft["a"] + ft["b"] * (cs["tdx"] if cs["tdx"] and cs["tdx"] > 0 else 120)
        for i in range(c.at(cs["t"] + lag - .12), c.at(cs["t"] + lag + .42), 3):
            m = c.mob(i, cs["tg"], 90) if cs["tg"] is not None else None
            if not m: continue
            x, y = int(m[1] - c.cam[i][0]), int(m[2] - c.cam[i][1]); x0, y0, y1 = max(x - 75, 0), max(y - 215, 0), min(y - 50, 690)
            f = c.pic(i)
            if y1 - y0 < 40 or f is None: continue
            for v, q, X, Y, e, bx in R.crop_read(f[y0:y1, x0:x + 75]):
                X, Y = X + x0, Y + y0
                fh.write(json.dumps(dict(i=int(i), t=round(float(c.T[i]), 4), v=v, c=q, X=int(X), Y=int(Y), mx=float(X + c.cam[i][0]), my=float(Y + c.cam[i][1]), e=round(e, 1), nd=len(bx), veil=1, k=k)) + "\n")
        if j % 20 == 0: fh.flush(); print(j, "/", len(ks), flush=True)
