"""Letter n, the reader: every damage number (and MISS) the game draws over the mobs in the 0.28-1.35 s after each cast.

    python tools/sim/n_read.py REF [minutes_from minutes_to]     -> n/numbers_REF.jsonl, one line a sighting

A number = one LARGE first digit + smaller ones, each drawn over the one before it, so it is read from right to left: the last
digit's whole opaque part is compared (squared difference, one channel over the box, then all three), then the digit before it on
the part the later ones leave free, until a large digit ends it. Sizes: the normal digits of the export (NoRed / NoCri; MISS =
NoRed0/Miss) at 1:1, the SMALL setting = the same pictures sampled at 0.75 (three_quarters). Card captures are compared in the card's picture K, the
digits sent through the card's own arithmetic (space.sim), both column parities, the glyph's border left out.
A sighting is written for every 2nd frame: {n, t, v (number, -1 = MISS), c (0 normal, 1 critical), X, Y (screen, the large digit's
top-left), mx, my (map), e (rms of the worst digit), dg}. Numbers of other players are read too: whose it is = n_assign.py.
"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from n_lib import *
import time
EFF = Path(r"C:\Users\Yoav\dev\cw-data\export\Effect\png\BasicEff")
SMALL = dict(REF=False, M1=False, M2=False, JJ2=True, K1=True, K4=True, N5=True, K3=True, CF=True)
STEP = 2


# how far right of a digit the next one starts, at normal size (measured on 360 numbers; the small setting: x 0.75, rounded)
ADV = {"NoRed0": (22, 16, 20, 20, 22, 20, 22, 20, 22, 22), "NoRed1": (26, 18, 24, 24, 26, 24, 26, 24, 26, 26),
       "NoCri0": (26, 18, 24, 23, 26, 24, 26, 23, 25, 26), "NoCri1": (30, 20, 28, 28, 30, 27, 30, 28, 29, 30)}


class Glyph:
    def __init__(self, name, rgb, m, card, cover=None):
        self.name, self.col, self.big = name, int("Cri" in name), "1_" in name
        self.d = -1 if name.endswith("Miss") else int(name[-1])
        ys, xs = np.nonzero(m); self.ox, self.oy = xs.min(), ys.min()
        s = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        rgb, m = rgb[s], m[s]; self.solid = m.copy()
        # every pixel the glyph touches, 3 px of border round its solid box: the digit before it is not compared there
        if cover is None: cover = cv2.dilate(np.pad(self.solid.astype(np.uint8), 3), np.ones((3, 3), np.uint8)) > 0
        else: cover = np.pad(cover, 3)[ys.min():ys.max() + 7, xs.min():xs.max() + 7]
        self.cover = cv2.dilate(cover.astype(np.uint8), np.ones((3, 5), np.uint8)) > 0 if card else cover
        if card:
            from neuro.card.space import sim
            f = np.pad(rgb, ((1, 1), (3, 3), (0, 0)), constant_values=0).copy()
            self.var = [sim(f, p)[1:-1, 3:-3].astype(np.float32) for p in (0, 1)]
            m = cv2.erode(np.pad(m.astype(np.uint8), 1), np.ones((1, 5), np.uint8))[1:-1, 1:-1] > 0
        else:
            self.var = [rgb.astype(np.float32)]
        self.m = m; self.h, self.w = m.shape; self.ch = 0 if card else 1
        self.t1 = self.var[0][:, :, self.ch].copy(); self.m1 = m.astype(np.float32); self.n = m.sum()

    def rms(self, img, x, y, free):
        if x < 0 or y < 0 or x + self.w > img.shape[1] or y + self.h > img.shape[0]: return 999., 0
        m = self.m & free[y:y + self.h, x:x + self.w]; n = int(m.sum())
        if n < 0.33 * self.n: return 999., n
        p = img[y:y + self.h, x:x + self.w][m].astype(np.float32)
        return min(float(np.sqrt(((p - v[m]) ** 2).mean())) for v in self.var), n


def three_quarters(P):
    """the client's SMALL digits: the normal picture sampled bilinearly at 0.75, its corner on a whole pixel (JJ2: rms 0.5)"""
    p = P.astype(np.float32); a = p[:, :, 3:] / 255; q = np.dstack([p[:, :, :3] * a, a])
    h, w = int(np.ceil(P.shape[0] * .75)), int(np.ceil(P.shape[1] * .75))
    x, y = np.meshgrid(((np.arange(w) + .5) / .75 - .5).astype(np.float32), ((np.arange(h) + .5) / .75 - .5).astype(np.float32))
    r = cv2.remap(q, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return np.dstack([np.clip(np.rint(r[:, :, :3] / np.maximum(r[:, :, 3:], 1e-3)), 0, 255), np.rint(r[:, :, 3:] * 255)]).astype(np.uint8)


def glyphs(small, card):
    out = []
    for f in [(s, str(d)) for s in ("NoRed0", "NoRed1", "NoCri0", "NoCri1") for d in range(10)] + [("NoRed0", "Miss")]:
        P = cv2.imread(str(EFF / f[0] / f"{f[1]}.png"), -1)
        if small: P = three_quarters(P)
        out.append(Glyph("_".join(f), P[:, :, :3], P[:, :, 3] >= 250, card, P[:, :, 3] > 0))
    return out


def colour(f, card):
    if card:
        return (f[:, :, 2] > 180).astype(np.uint8)
    f = f.astype(np.int16); b, g, r = f[:, :, 0], f[:, :, 1], f[:, :, 2]
    return ((r > 195) & (r - g > 118)).astype(np.uint8)


class Reader:
    def __init__(self, small, card):
        self.g = glyphs(small, card); self.card = card; self.small = small
        self.last = [g for g in self.g if not g.big]; self.big = [g for g in self.g if g.big]
        self.tol = (8., 6.) if card else (4., 4.)             # first look on one channel / all three

    def chain(self, img, g, x, y):
        """the number whose last digit is g at (x, y) -> (value, colour, X, Y, worst rms, boxes) or None"""
        e, _ = g.rms(img, x, y, np.ones(img.shape[:2], bool)) if True else None
        if e > self.tol[1]: return None
        if g.d < 0: return -1, 0, x, y, e, [(g, x, y)]
        free = np.ones(img.shape[:2], bool); dg, boxes, worst = [g.d], [(g, x, y)], e
        cx, cy, cur = x - g.ox, y - g.oy, g
        while not cur.big and len(dg) < 5:
            Y0, X0 = cy + cur.oy, cx + cur.ox
            self.cover(free, cur, X0, Y0)
            # among the digits that fit, the one of which MOST is seen (a digit pushed far under the next one shows few pixels and
            # fits by luck: a critical 5 was read 3 on N5 before this rule)
            L = []
            for q in self.big + self.last:
                if q.col != g.col or q.d < 0: continue
                ad = ADV[q.name[:6]][q.d] * (.75 if self.small else 1)
                for dx in range(int(np.ceil(ad - 1.6)), int(ad + 1.6) + 1):
                    for dy in range(-12, 7):
                        if q.big and dy > 0 or not q.big and abs(dy) > 5: continue
                        if q.quick(img, cx - dx + q.ox, cy + dy + q.oy, free) > self.tol[1] * 1.5: continue
                        a, n = q.rms(img, cx - dx + q.ox, cy + dy + q.oy, free)
                        if a <= self.tol[1] * 1.5: L.append((round(n / q.n, 1), -a, q, cx - dx, cy + dy))
            if not L: return None
            _, e, q, cx, cy = max(L, key=lambda z: z[:2]); e = -e
            worst = max(worst, e); dg.append(q.d); boxes.append((q, cx + q.ox, cy + q.oy)); cur = q
        if not cur.big: return None
        return int("".join(map(str, dg[::-1]))), g.col, cx, cy, worst, boxes

    def read(self, f, prev=()):
        """[(v, c, X, Y, e)] of a picture (BGR, or K of a card); prev = the numbers of the frame before, looked for first"""
        H = 690; f = f[:H]; m = colour(f, self.card); out = []
        for v, c, X, Y, e, bx in prev:                                     # the same number, a little further
            g, x, y = bx[0]
            xa, ya = max(x - 14, 0), max(y - 8, 0); crop = f[ya:y + g.h + 6, xa:x + g.w + 14]
            for (_, _, gx, gy) in self.find(crop, [g]):
                sx, sy = gx + xa - x, gy + ya - y; free = np.ones(f.shape[:2], bool); w = 0; nb = []      # its other digits moved with it
                for h, hx, hy in bx:
                    w = max(w, h.rms(f, hx + sx, hy + sy, free)[0]); nb.append((h, hx + sx, hy + sy)); self.cover(free, h, hx + sx, hy + sy)
                if w <= self.tol[1] * 1.5:
                    r = (v, c, X + sx, Y + sy, w, nb); out.append(r); self.blank(m, r); break
        k = cv2.dilate(m, np.ones((7, 7), np.uint8)); n, _, st, _ = cv2.connectedComponentsWithStats(k)
        for x, y, w, h, a in st[1:]:
            if w < 15 or h < 11 or m[y:y + h, x:x + w].sum() < 45: continue
            xa, ya = max(x - 14, 0), max(y - 12, 0); crop = f[ya:y + h + 28, xa:x + w + 16]
            for e1, g, gx, gy in self.find(crop, self.last):
                X, Y = gx + xa, gy + ya
                if any(abs(X - b[1]) < 9 and abs(Y - b[2]) < 9 for r in out for b in r[5]): continue
                r = self.chain(f, g, X, Y)
                if r: out.append(r)
        return out

    @staticmethod
    def cover(free, g, X0, Y0):
        ya, xa = max(Y0 - 3, 0), max(X0 - 3, 0); q = free[ya:Y0 + g.h + 3, xa:X0 + g.w + 3]
        q &= ~g.cover[ya - Y0 + 3:, xa - X0 + 3:][:q.shape[0], :q.shape[1]]

    def blank(self, m, r):
        for g, x, y in r[5]: m[y:y + g.h, x:x + g.w][g.solid[:m.shape[0] - y]] = 0

    def find(self, crop, gl):
        out = []
        for g in gl:
            if crop.shape[0] < g.h or crop.shape[1] < g.w: continue
            r = cv2.matchTemplate(crop[:, :, g.ch].astype(np.float32), g.t1, cv2.TM_SQDIFF, mask=g.m1); r = np.sqrt(np.maximum(r, 0) / g.n)
            while True:
                e, _, (x, y), _ = cv2.minMaxLoc(r)
                if e > self.tol[0]: break
                out.append((e, g, x, y)); r[max(y - 5, 0):y + 6, max(x - 5, 0):x + 6] = 999
        return sorted(out, key=lambda z: z[0])


def quick(self, img, x, y, free):
    """one channel, every 2nd row"""
    if x < 0 or y < 0 or x + self.w > img.shape[1] or y + self.h > img.shape[0]: return 999.
    m = self.m[::2] & free[y:y + self.h:2, x:x + self.w]; n = m.sum()
    if n < 0.16 * self.n: return 999.
    d = img[y:y + self.h:2, x:x + self.w, self.ch][m] - self.t1[::2][m]
    return float(np.sqrt((d * d).mean()))


Glyph.quick = quick


def main():
    s = sys.argv[1]; c = Cap(s); a, b = (float(z) * 60 for z in sys.argv[2:4]) if len(sys.argv) > 3 else (0, 1e9)
    R = Reader(SMALL[s], bool(c.card)); need = np.zeros(len(c.T), bool)
    for cs in c.casts:
        if a <= cs["t"] < b: need[c.at(cs["t"] + .28):c.at(cs["t"] + 1.35)] = True
    idx = [i for i in np.flatnonzero(need) if i % STEP == 0]
    out = OUT / f"numbers_{s}.jsonl"; done = -1
    if out.exists():
        L = out.read_text(encoding="utf-8").splitlines(); done = json.loads(L[-1])["i"] if L else -1
    t0, prev, li = time.time(), [], -9
    with open(out, "a", encoding="utf-8") as fh:
        for j, i in enumerate(idx):
            if i <= done: continue
            f = c.fr.read(c.clip.run, c.name[i])
            if f is None: prev = []; continue
            prev = R.read(f, prev if i - li <= 2 * STEP else ()); li = i
            cam = c.cam[i]
            for v, k, X, Y, e, bx in prev:
                fh.write(json.dumps(dict(i=int(i), t=round(float(c.T[i]), 4), v=v, c=k, X=int(X), Y=int(Y), mx=float(X + cam[0]), my=float(Y + cam[1]), e=round(e, 1), nd=len(bx))) + "\n")
            if j % 500 == 0:
                fh.write(json.dumps(dict(i=int(i), t=round(float(c.T[i]), 4), v=None)) + "\n"); fh.flush()
                print(s, j, "/", len(idx), f"{time.time() - t0:.0f} s", flush=True)
        fh.write(json.dumps(dict(i=int(idx[-1]), t=1e9, v=None)) + "\n")


if __name__ == "__main__":
    main()
