"""Our place while our name tag cannot be read whole (PLAN-tracker "The hidden name tag"): from what is VISIBLE of the tag and of our body.

selfpos.py reads the whole tag, exactly, or not at all. Grass, a ladder's top, a lever in front of us, the hotkey bar, a mob or another
player over the tag: it read nothing, and the bot did not know where it was (67 s on a ladder). The scene model says of every pixel what
the map draws there, and what it draws in FRONT of us: so the hidden pixels are known, and only the others are asked.

    o = Ourselves(tag picture, floors, dev, cfg.hidden, looks=kept(tag picture, cfg.hidden))
    o.exact(t, tag, C, dot)                 every look whose tag was read whole: our motion, our layer, the dot's usual offset
    if o.due(t, tag): o.learn(view, t, tag, C)      ... now and then what we look like is learned from it (on a thread: `run`)
    o.find(view, t, C, dot)                 the tag not read -> (x, y, w, h, score, how) of the whole tag on the screen, or None

WHAT WE LOOK LIKE is learned ONLY from looks whose tag was read whole, never from a place found here (it would drift onto the scenery):
  Pictures   our body, one picture a pose and side: the pixels right above the tag that the scene does not explain, in one piece. It
             counts once it was seen again from another place or after another picture; what did not agree (the pet beside us, a mob, a
             number) falls out of it.
  TagLaw     how the tag is drawn: its box lets the scenery through, its letters do not: grey = c + b x the scene behind it, per pixel.
  Looks      the two together, KEPT in the process' memory for the next Ourselves (`kept`): a Perceiver is made anew at every hunt's start and
             end and on every map. Our place, motion and layer are not: they are one run's. Without `looks` (a replay, a test): from nothing.
ONE PIXEL of such a picture put at a place is INFORMATIVE where the picture and the scene differ; of those SEEN = the frame shows the
picture, ABSENT = it shows the scene. HIDDEN pixels do not count: the frame shows scenery of a layer above ours there, or it is UI.

THE RULE (`_decide`), in this order:
  "tag"    the visible part of the tag correlates with the tag's picture by `r_sure`; or by `r_alone`, or less of it visible (`visible` at least),
           when its pixels also have the values the tag's law gives them (`law`): a strip of something else can be LIKE the tag, not equal to
           it. Wherever in the window it is. But a strip under `few` (a share of the letters; or one of the tag, `near_px` beside our motion) is a
           place only right where our motion puts us (`few_px`): between two blades of grass ours fits a letter or two further as well (8 to 18 px), and
           the first rows of the pet's tag ARE equal to ours.
  "both"   the body fits (`share` of its informative pixels seen) and the visible part of the tag, asked THERE, agrees by `r_both` (a small
           part: with the tag's values; `few` of it at least)
  "body"   the body alone, only where the tag CAN be hidden: under `visible` of it could be seen, or something that moves is over it (`bare`:
           next to nothing of its box shows the bare scenery), and only
             where our own motion puts us (`loose_px`; `near_px` when it fits for certain), sideways no farther from the last place the TAG gave (`_tied`); or
             near the minimap's dot (`dot_near`), our motion known or not, when it fits for CERTAIN: `sure` of it, and no other place nearly as
             well; or where we were for certain last (`held`), for as long as that is near the dot.
A body alone proves little more: in a throw it stands up to 25 px beside its tag, and the same head and robe are in other poses without that
(a pose not learned yet fits another one, mostly 5 to 13 px off). Of 8,348 looks with 92 % of the tag and 60 % of the body behind grass, best
fits near the dot: 12 % of those with a share of 0.8 to 0.95 were over 10 px off, 0.3 % of the certain ones. A wrong place is worse than none:
then None.

THE WINDOW: from our last place to where our motion of the last looks puts us (a floor may have stopped us since); not known for `track_s`:
around the minimap's dot (its place is up to 25 px off, 50 in a fall). A place far from the dot is refused.
OUR LAYER = that of the floor we stood on last (the client draws us after its tiles and objects).
"""
from __future__ import annotations

from collections import deque

import cv2
import numpy as np

from ..config import Hidden
from .selfpos import SIGMA

GRAY = (0.114, 0.587, 0.299)                            # BGR -> grey, cv2's weights
KNOWN, HIDDEN, SHOWS, RIM = 1, 2, 4, 8                  # a pixel: known scenery / nothing of us can be seen there / the frame shows the scene /
                                                        # the rim of what hides us, mixed with us: the body is not asked there
PLAY = (1366, 700)                                      # the play area: the scene model's part of the screen


class View:
    """This look as Ourselves needs it: `cut(x, y, w, h, layer)` -> (I, E, flags) of a rectangle of the screen, float32 / float32 / uint8 arrays
    (h, w): the grey frame, the grey expected scene, KNOWN | HIDDEN | SHOWS | RIM; what lies off the play area is hidden. One transfer from the GPU."""

    def __init__(self, gray, frame, exp, known, scene_bgr, tol, ui, scene, C, valid=None):
        """`gray` (h, w) uint8 on the CPU; `frame` and its expected picture `exp` in one colour space (BGR or the card's), `known`: on the
        GPU, as Scene.diff compares them by `tol`; `scene_bgr`: the expected scene in BGR; `ui` 1 = world (hud.ui_mask); `scene` its layers'
        front alphas; `valid`: known and not behind a front BACKGROUND (None: the map has none)."""
        self.gray, self.frame, self.exp, self.known, self.scene_bgr = gray, frame, exp, known, scene_bgr
        self.tol, self.ui, self.scene, self.C, self.valid = tol, ui, scene, C, valid

    def cut(self, x, y, w, h, layer):
        torch, sc = self.scene.torch, self.scene
        I, E = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        fl = np.full((h, w), HIDDEN, np.uint8)
        x0, y0, x1, y1 = max(0, x), max(0, y), min(PLAY[0], x + w), min(PLAY[1], y + h)
        if x1 <= x0 or y1 <= y0:
            return I, E, fl
        on = (slice(y0, y1), slice(x0, x1))
        known, FRONT = self.known[on], 8
        shows = ((self.frame[on].float() - self.exp[on]).abs_().amax(dim=2) <= self.tol) & known
        bits = known.to(torch.uint8) | shows.to(torch.uint8) << 2
        front = sc.layers.get(layer)                     # the alpha of the tiles and objects of the layers above ours, map coordinates
        ax, ay = x0 + int(self.C[0]) - sc.x0, y0 + int(self.C[1]) - sc.y0
        if front is not None and ay + y1 - y0 > 0 and ax + x1 - x0 > 0:
            sy, sx = max(0, -ay), max(0, -ax)
            f = front[ay + sy:ay + y1 - y0, ax + sx:ax + x1 - x0] >= 128
            bits[sy:sy + f.shape[0], sx:sx + f.shape[1]] |= f.to(torch.uint8) << 3
        if self.valid is not None:                       # behind a front background: like behind a front object
            bits |= (known & ~self.valid[on]).to(torch.uint8) << 3
        g = self.scene_bgr[on].float() @ torch.tensor(GRAY, device=bits.device)
        e, b = torch.stack([g.round_().clamp_(0, 255).to(torch.uint8), bits]).cpu().numpy()
        here = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
        E[here], I[here] = e, self.gray[on]
        hid = (b & (FRONT | SHOWS) == FRONT | SHOWS).astype(np.uint8)
        # (a front pixel that shows something else, farther from it, may be us: had we the wrong layer. And the tag's letters are few: it is asked
        # on the rim too, or a strip of it fits a letter further)
        rim = (b & FRONT > 0) & cv2.dilate(hid, np.ones((3, 3), np.uint8))
        hid |= self.ui[on] == 0
        # beside what hides us a pixel is a mix of both (the card's sharpening along the row, a blade's soft edge): it says nothing either
        side = np.ones((1, 3), np.uint8)
        fl[here] = b & (KNOWN | SHOWS) | cv2.dilate(hid, side) * np.uint8(HIDDEN) | cv2.dilate(rim, side) * np.uint8(RIM)
        return I, E, fl


class TagLaw:
    """How our tag is drawn: grey = c + b x the scene behind it, per pixel, least squares over the exact looks (b a little drawn to `PRIOR`
    while the scenery behind it has not changed)."""
    PRIOR, WEIGHT = 0.3, 25.0

    def __init__(self, w, h):
        self.s = np.zeros((5, h, w))                     # n, scene, picture, scene^2, scene x picture
        self.b = self.c = None
        self.n = 0

    def learn(self, I, E, fl):
        m = ((fl & (KNOWN | HIDDEN)) == KNOWN).astype(np.float64)
        if self.b is not None and self.n > 5:
            m *= np.abs(self.c + self.b * E - I) <= 25   # a mob, a number over the tag
        self.s += np.stack([m, m * E, m * I, m * E * E, m * E * I])
        n, e, i, ee, ei = self.s
        n = n + 1e-6
        var, cov = ee / n - (e / n) ** 2, ei / n - e * i / n / n
        self.b = np.clip((cov + self.PRIOR * self.WEIGHT) / (var + self.WEIGHT), 0, 1).astype(np.float32)
        self.c = (i / n - self.b * e / n).astype(np.float32)
        self.n += 1


class _Picture:
    __slots__ = ("m", "v", "t0", "t", "n", "at", "hits", "good", "few")

    def __init__(self, t, n, at, m, v):
        self.m, self.v, self.t0, self.t, self.n, self.at = m, v, t, t, n, at       # `n`: the look it was seen on last
        self.hits, self.good, self.few = 0, False, None

    def sample(self, n=200):
        if self.few is None:
            j = np.nonzero(self.m.ravel())[0]
            j = j[::max(1, len(j) // n)]
            self.few = (j, self.v.ravel()[j])
        return self.few


class Pictures:
    """Our body's pictures (the module's docstring). Arrays (H, W) = the window above the tag: row H is the tag's top, column W // 2 its middle."""

    def __init__(self, cfg: Hidden):
        self.c, (self.W, self.H) = cfg, cfg.body
        self.all, self.now, self.n = [], None, 0          # `n`: the looks learned from
        self.version = 0                                 # changes with the good ones
        self.packed = (-1, None)

    def learn(self, I, E, fl, t, at) -> None:
        """One exact look's window; `at`: our place on the map."""
        c, H, X = self.c, self.H, self.W // 2
        vis, known = (fl & (KNOWN | HIDDEN | RIM)) == KNOWN, fl & KNOWN > 0
        mid = (slice(H - 70, H), slice(X - 22, X + 22))
        if (fl[mid] & HIDDEN > 0).mean() > 0.08 or known[mid].mean() < 0.9:
            return                                       # partly hidden ourselves
        un = known & (fl & SHOWS == 0)
        _, lab, _, _ = cv2.connectedComponentsWithStats(un.astype(np.uint8), connectivity=8)
        core = lab[H - 45:H - 5, X - 8:X + 8]            # right above the tag: there we stand, whatever stands beside us
        n = np.bincount(core.ravel(), minlength=2)
        n[0] = 0
        if n.max() < 0.6 * core.size:
            return
        m = lab == int(n.argmax())
        self.n += 1
        best, Ir, Er, vr = None, I.ravel(), E.ravel(), vis.ravel()
        rough = np.zeros(len(self.all))
        for k, p in enumerate(self.all):                 # a sample of every picture's pixels, then the best three with all
            j, v = p.sample()
            inf = vr[j] & (np.abs(v - Er[j]) > c.inform)
            rough[k] = (inf & (np.abs(v - Ir[j]) <= c.tol)).sum() / max(1, inf.sum())
        for k in np.argsort(-rough)[:3]:
            p = self.all[k]
            use, same = p.m & vis, np.abs(p.v - I) <= c.tol
            inf = use & (np.abs(p.v - E) > c.inform)
            fits, covers = (inf & same).sum() / max(1, inf.sum()), (m & use & same).sum() / max(1, m.sum())
            if best is None or fits > best[0]:
                best = (fits, covers, p, same | ~inf)
        if best is not None and best[0] >= c.same[0] and best[1] >= c.same[1]:
            p = best[2]
            anew = max(abs(at[0] - p.at[0]), abs(at[1] - p.at[1])) > 8 or self.now is not p and abs(t - p.t) > 0.3
            if anew:
                if p.hits < 6:                           # what did not agree is not ours
                    p.m = p.m & best[3]
                    p.few = None
                    self.version += p.good
                p.hits, p.at = p.hits + 1, at
                if p.hits >= 2 and not p.good:
                    p.good = True
                    self.version += 1
            p.t, p.n, self.now = t, self.n, p
            return
        p = self.now = _Picture(t, self.n, at, m, I.copy())
        self.all.append(p)
        if len(self.all) > c.pictures:
            old = min(self.all, key=lambda q: (min(q.hits, 3), q.n))
            self.all.remove(old)
            self.version += old.good

    def pack(self):
        """The good pictures as arrays: (dx, dy, value) of `sample` pixels of each (N, S), of all (N, M) with their count (N,); dx, dy from the tag's
        middle top. None: no good picture yet."""
        if self.packed[0] != self.version:
            good = [p for p in self.all if p.good]
            out = None
            if good:
                pts = []
                for p in good:
                    ys, xs = np.nonzero(p.m)
                    pts.append((xs - self.W // 2, ys - self.H, p.v[ys, xs]))
                n = np.array([len(q[0]) for q in pts])
                rng, S = np.random.default_rng(0), self.c.sample
                few = [rng.integers(0, k, S) for k in n]
                full = np.zeros((3, len(good), n.max()), np.float32)
                for i, q in enumerate(pts):
                    full[:, i, :n[i]] = q
                out = (np.stack([[q[a][f] for q, f in zip(pts, few)] for a in range(3)]).astype(np.float32), full, n)
            self.packed = (self.version, out)
        return self.packed[1]


class Looks:
    """What we look like, whatever the map and the run: `pictures`, `law`, the minimap's dot against our tag (`off`), and the learning that runs
    on a thread (`job`: a future)."""

    def __init__(self, cfg: Hidden, w: int, h: int):
        self.pictures, self.law, self.off, self.job = Pictures(cfg), TagLaw(w, h), None, None

    def ready(self) -> bool:
        """The last learning has ended, and well: another Ourselves may go on with these."""
        try:
            if self.job is not None and not self.job.cancelled():
                self.job.result(timeout=1.0)
        except Exception:                                # noqa: BLE001 (an error in it: said where it was learned)
            return False
        self.job = None
        return True


_kept: dict[bytes, Looks] = {}                           # this process' characters, each by its tag's picture


def kept(tag_picture, cfg: Hidden) -> Looks:
    """The looks of this tag's character as the process knows them so far. A Perceiver is made anew at every hunt's start and end and on every map:
    without this each began as if it had never seen us."""
    key = repr(tag_picture.shape).encode() + tag_picture.tobytes()
    if key not in _kept or not _kept[key].ready():
        _kept[key] = Looks(cfg, tag_picture.shape[1], tag_picture.shape[0])
    return _kept[key]


def forget(looks: Looks) -> None:
    """(an error came out of them)"""
    for k in [k for k, v in _kept.items() if v is looks]:
        del _kept[k]


class Ourselves:
    def __init__(self, tag_picture, floors, dev, cfg: Hidden | None = None, looks: Looks | None = None):
        """`tag_picture`: our tag's grey picture (selfpos.find_self's template); `floors` (n, 5): the map's footholds x1, y1, x2, y2 (x1 < x2), layer
        (fit.Fitter.fh); `dev`: the torch device of the body's search; `looks`: what is known of us already (`kept`), None: nothing."""
        self.c, self.dev = cfg or Hidden(), dev
        t = tag_picture.astype(np.float32)
        self.h, self.w = t.shape
        self.letters = t > (np.percentile(t, 5) + np.percentile(t, 99.5)) / 2
        self.t = t - cv2.GaussianBlur(t, (0, 0), SIGMA)
        self.t2 = self.t * self.t
        self.looks = k = looks or Looks(self.c, self.w, self.h)
        self.law, self.pictures = k.law, k.pictures
        self.floors = np.asarray(floors, float).reshape(-1, 5)
        self.path = deque()                              # (t, x, y) map px of our tag's middle top, the last `track_s`
        self.told = deque()                              # (t, x) of it where the TAG told the place (read whole, "tag", "both"): the last 0.12 s of them
        self.held = None                                 # (x, y) of the last place that was certain: the tag's, or the body's that fits for certain
        self.off = deque([] if k.off is None else [k.off], maxlen=31)     # the minimap's place - ours
        self.layer = self._on = None                     # our layer; the floor's layer under our feet on the last look
        self.next_t = self.learned_t = -1e9              # the next look to learn from, the last one
        self.up = (None, None)                           # the pictures on the device: (their arrays, tensors)
        self.last = None                                 # what the last `find` saw: for a tool

    @property
    def job(self):
        """The learning that runs on a thread (a future), None: none."""
        return self.looks.job

    @job.setter
    def job(self, v):
        self.looks.job = v

    # ---- the looks whose tag was read whole
    def exact(self, t, tag, C, dot=None) -> None:
        x, y = tag[0] + tag[2] // 2 + C[0], tag[1] + C[1]
        if dot is not None:
            self.off.append((dot[0] - x, dot[1] - y))
            self.looks.off = tuple(np.median(self.off, axis=0))
        self._moved(t, x, y)

    def due(self, t, tag) -> bool:
        return t >= self.next_t and tag[4] >= self.c.learn_score and (self.job is None or self.job.done())

    def learn(self, view: View, t, tag, C, run=None) -> None:
        """What we look like, from this exact look. `run(fn, *args)` -> a future (an executor's submit); None: here and now. The next one soon
        after a pose not known well yet, else later (config `learn_s`)."""
        if self.job is not None:
            self.job.result()                            # (`due`: it is done) an error in it is not lost
        p, x, y = self.pictures, tag[0] + tag[2] // 2, tag[1]
        got = view.cut(x - p.W // 2, y - p.H, p.W, p.H + self.h, self._our_layer(x + C[0], y + C[1]))
        args = (*got, t, (x + C[0], y + C[1]))
        self.learned_t, self.next_t = t, t + self.c.learn_s[0]
        if run is None:
            self._learn(*args)
        else:
            self.job = run(self._learn, *args)

    def _learn(self, I, E, fl, t, at):
        p, l = self.pictures, self.pictures.W // 2 - self.w // 2
        q = (slice(p.H, p.H + self.h), slice(l, l + self.w))
        self.law.learn(I[q], E[q], fl[q])
        p.learn(I[:p.H], E[:p.H], fl[:p.H], t, at)
        p.pack()
        if self.law.n > 20 and p.now is not None and p.now.hits >= 6:
            self.next_t = t + self.c.learn_s[1]          # (a float written once: the main thread reads the old one or the new)

    # ---- our motion, our layer
    def _moved(self, t, x, y, by_tag=True):
        if by_tag:
            self.held = x, y
            q = self.told
            while q and not 0 < t - q[0][0] <= 0.12:
                q.popleft()
            q.append((t, x))
        q = self.path
        while q and (t - q[0][0] > self.c.track_s or q[0][0] >= t):
            q.popleft()
        q.append((t, x, y))
        f = self.floors
        on = f[(f[:, 0] <= x) & (f[:, 2] >= x)]
        if len(on):
            ys = on[:, 1] + (x - on[:, 0]) * (on[:, 3] - on[:, 1]) / (on[:, 2] - on[:, 0])
            k = int(np.argmin(np.abs(ys - y)))
            now = int(on[k, 4]) if abs(ys[k] - y) <= 4 else None
            if now is not None and (now == self._on or self.layer is None):
                self.layer = now                         # stood on it two looks running (a jump passes others)
            self._on = now

    def _our_layer(self, x, y) -> int:
        """The floor's we stood on last; none yet: that of the nearest floor within `dot_floor` of (x, y) - the minimap's place, it may be under our
        floor - else of the nearest one below."""
        if self.layer is not None:
            return self.layer
        f = self.floors
        on = f[(f[:, 0] <= x) & (f[:, 2] >= x)]
        if len(on):
            ys = on[:, 1] + (x - on[:, 0]) * (on[:, 3] - on[:, 1]) / (on[:, 2] - on[:, 0])
            k = int(np.argmin(np.abs(ys - y)))
            if abs(ys[k] - y) <= self.c.dot_floor:
                return int(on[k, 4])
            if (ys >= y).any():
                return int(on[ys >= y][np.argmin(ys[ys >= y]), 4])
        return 0

    def ahead(self, t):
        """Where our motion puts us at t (map px): the last place + the speed over the last 0.12 s; None: not seen for `track_s`."""
        q = self.path
        if not q or not 0 <= t - q[-1][0] < self.c.track_s:
            return None
        t1, x1, y1 = q[-1]
        t0, x0, y0 = next(p for p in q if t1 - p[0] < 0.12)
        d = t1 - t0
        vx, vy = ((x1 - x0) / d, (y1 - y0) / d) if d > 0.03 else (0.0, 0.0)
        return x1 + vx * (t - t1), y1 + vy * (t - t1)

    def _tied(self, t):
        """The range of x (map px) where the body alone may put us: from where the tag was last, to where we would be had we moved on as then
        (up to `tied_s`), `near_px` around. Without it 10 px from the last answer each time was 20 px off after a few throws."""
        if not self.told:
            return None
        (t0, x0), (t1, x1) = self.told[0], self.told[-1]
        v = (x1 - x0) / (t1 - t0) if t1 - t0 > 0.03 else 0.0
        x = x1 + v * min(t - t1, self.c.tied_s)
        return min(x, x1) - self.c.near_px, max(x, x1) + self.c.near_px

    def by_dot(self, dot):
        """The minimap's place as our tag's (map px): the dot less its usual offset. None: no dot."""
        if dot is None:
            return None
        off = np.median(self.off, axis=0) if self.off else (0.0, 0.0)
        return dot[0] - off[0], dot[1] - off[1]

    # ---- the tag not read
    def find(self, view: View, t, C, dot=None):
        """-> (x, y, w, h, score, how): the whole tag's box on the screen (it may reach behind the UI or off the screen), the correlation of its
        visible part ("tag", "both") or the body's share ("body"); None: not known."""
        c, p = self.c, self.pictures
        if self.job is not None:                         # (the last exact look's learning)
            self.job.result()
            self.job = None
        want, near = self.ahead(t), self.by_dot(dot)
        if want is not None:
            t1, x1, y1 = self.path[-1]                    # from there to `want`: stopped on the way or not
            half = abs(want[0] - x1) / 2, abs(want[1] - y1) / 2
            mid = (want[0] + x1) / 2, (want[1] + y1) / 2
            rx, ry = (int(a + b * (t - t1) + d) for a, b, d in zip(c.track_px, c.track_v, half))
        elif near is not None:
            mid, (rx, ry), half = near, c.lost_px, None
        else:
            self.last = None
            return None
        cx, cy = int(round(mid[0] - C[0])), int(round(mid[1] - C[1]))
        M = 6                                            # px around the tag for the high-pass
        L, T = p.W // 2 + rx + M, p.H + ry + M            # the cut's middle top of the window, inside it
        W, H_ = 2 * L, T + ry + self.h + M
        I, E, fl = view.cut(cx - L, cy - T, W, H_, self._our_layer(*mid))
        r, n = self._visible(I, fl, L - rx, T - ry, 2 * rx + 1, 2 * ry + 1)
        k = int(np.argmax(r))
        j, i = divmod(k, r.shape[1])                     # the place: (L - rx + i, T - ry + j) inside the cut
        ans = None
        self.last = {"r": float(r[j, i]), "visible": float(n[j, i]), "body": None, "cut": (cx - L + C[0], cy - T + C[1])}
        if r[j, i] >= c.r_sure[0] and n[j, i] >= c.r_sure[1] or r[j, i] >= c.r_alone and self._equal(I, E, fl, L - rx + i, T - ry + j):
            self.last["letters"] = self._letters(fl, L - rx + i, T - ry + j)
            at = cx - rx + i + C[0], cy - ry + j + C[1]
            enough = self.last["letters"] >= c.few[0] or want is not None and n[j, i] >= c.few[1] and abs(i - rx) - half[0] <= c.near_px
            if enough or want is not None and min(max(abs(at[0] - q[0]), abs(at[1] - q[1])) for q in (want, self.path[-1][1:])) <= c.few_px:
                ans = (L - rx + i, T - ry + j, float(r[j, i]), "tag")            # (else some tag's edge: ours a letter further, or the pet's)
        if ans is None and self.pictures.packed[1] is not None and self.law.n >= 5:
            tied = None if want is None else self._tied(t)
            ans = self._body(I, E, fl, L, T, rx, ry, r, n, None if tied is None else half,
                             None if tied is None else tuple(q - C[0] - cx + L for q in tied),
                             *(None if q is None else (q[0] - C[0] - cx + L, q[1] - C[1] - cy + T) for q in (near, self.held)))
        if ans is None:
            return None
        x, y = ans[0] + cx - L, ans[1] + cy - T            # on the screen
        if near is not None and (abs(x + C[0] - near[0]) > c.dot_px[0] or abs(y + C[1] - near[1]) > c.dot_px[1]):
            return None
        self._moved(t, x + C[0], y + C[1], ans[3] == "both" or ans[3] == "tag" and enough)
        if ans[3] == "body" and self.last["sure"]:
            self.held = x + C[0], y + C[1]
        return x - self.w // 2, y, self.w, self.h, ans[2], ans[3]

    def _visible(self, I, fl, x0, y0, nx, ny):
        """The correlation of the tag's picture with the high-passed grey over its visible pixels only, its middle top at (x0 + i, y0 + j) -> (r (ny, nx),
        the share of the tag visible); r -1: too little of it, or flat."""
        w, h, M = self.w, self.h, 6
        q = (slice(y0 - M, y0 + ny + h + M), slice(x0 - w // 2 - M, x0 - w // 2 + nx + w + M))
        m = ((fl[q] & HIDDEN) == 0).astype(np.float32)
        g = I[q] * m
        blur = cv2.GaussianBlur(m, (0, 0), SIGMA)        # high-pass by the visible pixels alone
        a = (I[q] - cv2.GaussianBlur(g, (0, 0), SIGMA) / np.maximum(blur, 1e-3)) * m
        inner = (slice(M, M + ny + h - 1), slice(M, M + nx + w - 1))
        a, m = a[inner], m[inner]
        box = lambda z: cv2.boxFilter(z, cv2.CV_64F, (w, h), anchor=(0, 0), normalize=False,                    # noqa: E731
                                      borderType=cv2.BORDER_CONSTANT)[:ny, :nx]
        corr = lambda z, t: cv2.matchTemplate(z, t, cv2.TM_CCORR)                                               # noqa: E731
        n = np.maximum(box(m), 1e-3)
        ma, mt = box(a) / n, corr(m, self.t) / n
        va, vt = box(a * a) / n - ma ** 2, corr(m, self.t2) / n - mt ** 2
        r = (corr(a, self.t) / n - ma * mt) / np.sqrt(np.maximum(va, 1e-3) * np.maximum(vt, 1e-3))
        r[(va < 9) | (n < self.c.visible * w * h)] = -1  # flat (selfpos.MIN_STD), or next to nothing of it
        return r, n / (w * h)

    def _body(self, I, E, fl, L, T, rx, ry, r, n, half, tied, dot, held):
        """The body's best places in the window, each with what the tag says there -> (x, y, score, how) inside the cut, or None. (L, T): the
        window's middle; `half`: how far from it along x, y our motion's places reach (None: our motion is not known); `tied`: `_tied`, `dot`,
        `held`: the minimap's place, our last certain one there."""
        import torch
        c, dev = self.c, self.dev
        if self.up[0] is not self.pictures.packed[1]:
            few, full, count = a = self.pictures.packed[1]
            self.up = (a, [torch.from_numpy(z).to(dev) for z in (few, full, count)])
        few, full, count = self.up[1]
        W = I.shape[1]
        use = ((fl & (KNOWN | HIDDEN | RIM)) == KNOWN).astype(np.int32)
        one = I.astype(np.int32) | E.astype(np.int32) << 8 | use << 16 | (fl & SHOWS > 0).astype(np.int32) << 17
        pix = torch.from_numpy(one.ravel()).to(dev)

        def counts(idx, v, ok=None):
            q = pix[idx]
            i, e = (q & 255).float(), (q >> 8 & 255).float()
            inf = ((v - e).abs() > c.inform) & (q & 1 << 16 > 0)
            if ok is not None:
                inf &= ok
            seen = inf & ((v - i).abs() <= c.tol)
            return inf.sum(-1), seen.sum(-1), (inf & ~seen & (q & 1 << 17 > 0)).sum(-1)
        score = lambda inf, seen, absent: 1.5 * seen - 0.5 * absent - 0.5 * inf                                 # noqa: E731
        xs, ys = np.arange(L - rx, L + rx + 1, 2), np.arange(T - ry, T + ry + 1, 2)
        gy, gx = (q.ravel() for q in np.meshgrid(ys, xs, indexing="ij"))
        base = torch.from_numpy(gy * W + gx).to(dev)
        off = (few[1] * W + few[0]).long()
        z = score(*counts(base[None, :, None] + off[:, None, :], few[2][:, None, :])) * (count[:, None] / few.shape[2])
        z = z.cpu().numpy()                              # (pictures, places)
        top, ask = z.max(0), []
        for _ in range(c.places):                        # the best places, more than 4 px from each other, their best three pictures
            k = int(np.argmax(top))
            if top[k] < 200:
                break
            ask += [(int(p), gx[k], gy[k], len(ask) // 3) for p in np.argsort(-z[:, k])[:3]]
            while len(ask) % 3:
                ask.append(ask[-1])
            top[np.maximum(np.abs(gx - gx[k]), np.abs(gy - gy[k])) <= 4] = -np.inf
        if not ask:
            return None
        a = np.array(ask)                                # every pixel of them, and the 8 places around each
        ax, ay = np.tile([-1, 0, 1], 3), np.repeat([-1, 0, 1], 3)
        at = torch.from_numpy((a[:, 2:3] + ay) * W + a[:, 1:2] + ax).to(dev)
        pick = torch.from_numpy(a[:, 0]).to(dev)
        f = full[:, pick]
        ok = torch.arange(f.shape[2], device=dev)[None] < count[pick][:, None]
        got = torch.stack(counts(at[:, :, None] + (f[1] * W + f[0]).long()[:, None], f[2][:, None], ok[:, None])).cpu().numpy()
        s = score(*got)
        cand = []
        for g in range(a[-1, 3] + 1):
            rows = np.nonzero(a[:, 3] == g)[0]
            i, k = divmod(int(np.argmax(s[rows])), 9)
            i = rows[i]
            inf, seen, _ = (int(q[i, k]) for q in got)
            cand.append((float(s[i, k]), int(a[i, 1] + ax[k]), int(a[i, 2] + ay[k]), seen / max(1, inf), seen))
        cand.sort(reverse=True)
        return self._decide(I, E, fl, cand, (L, T), (rx, ry), r, n, half, tied, dot, held)

    def _decide(self, I, E, fl, cand, mid, reach, r, n, half, tied, dot, held):
        """The rule's "both" and "body" (the module's docstring). `cand`: [(score, x, y, share, seen pixels)], the best first."""
        c, x0, y0 = self.c, mid[0] - reach[0], mid[1] - reach[1]
        by_dot = lambda x, y: dot is not None and abs(x - dot[0]) <= c.dot_near[0] and abs(y - dot[1]) <= c.dot_near[1]             # noqa: E731
        if held is not None and not by_dot(*held):
            held = None                                  # we have left it
        both, alone, said = [], [], []
        for s, x, y, share, seen in cand:
            if share < c.share or seen < c.seen or s < 0.75 * cand[0][0]:
                continue
            i, j = x - x0, y - y0
            q = (slice(max(0, j - 2), j + 3), slice(max(0, i - 2), i + 3))
            k = np.unravel_index(int(np.argmax(r[q])), r[q].shape)
            rr, vis = float(r[q][k]), float(n[q][k])
            off = None if half is None else round(max(abs(x - mid[0]) - half[0], abs(y - mid[1]) - half[1], 0), 1)
            said.append((x, y, round(share, 2), seen, round(rr, 2), round(vis, 2), off))
            bx, by = q[1].start + int(k[1]) + x0, q[0].start + int(k[0]) + y0
            if rr >= c.r_both and vis >= c.few[1] and (vis >= c.r_sure[1] or self._equal(I, E, fl, bx, by)):
                both.append((rr, bx, by))
            else:
                dx, dy = (max(abs(p - q) - h, 0) for p, q, h in zip((x, y), mid, half or (0, 0)))
                d = max(dx, dy)
                sure = share >= c.sure and not any(q[0] >= c.sure * s and max(abs(q[1] - x), abs(q[2] - y)) > 4 for q in cand)
                here = half is not None and (d <= c.near_px if sure else dx <= c.loose_px[0] and dy <= c.loose_px[1]) and tied[0] <= x <= tied[1] or \
                    sure and by_dot(x, y) or held is not None and max(abs(x - held[0]), abs(y - held[1])) <= c.loose_px[0]
                if here and (vis < c.visible or not self._bare(I, E, fl, x, y)):
                    alone.append((s, d, x, y, share, sure))
        self.last["body"] = said
        if both:
            rr, x, y = max(both)
            return x, y, rr, "both"
        if alone:
            top = max(alone)[0]                          # nearly equal fits (only the head shows): the one our motion says
            _, _, x, y, share, self.last["sure"] = min((a for a in alone if a[0] >= 0.9 * top), key=lambda a: (a[1], -a[0]))
            return x, y, share, "body"
        return None

    def _letters(self, fl, x, y) -> float:
        """The share of the tag's letters that can be seen, its middle top at (x, y) of the cut."""
        q = fl[y:y + self.h, x - self.w // 2:x - self.w // 2 + self.w]
        return float((self.letters & (q & HIDDEN == 0)).sum() / self.letters.sum())

    def _values(self, I, E, fl, x, y):
        """The tag's middle top at (x, y) of the cut -> its visible pixels that say something, those with the values of the tag's law, those that
        show the bare scenery (bool arrays)."""
        q = (slice(y, y + self.h), slice(x - self.w // 2, x - self.w // 2 + self.w))
        e, f = E[q], fl[q]
        v = self.law.c + self.law.b * e
        inf = ((f & (KNOWN | HIDDEN)) == KNOWN) & (np.abs(v - e) > self.c.inform)
        ours = np.abs(v - I[q]) <= self.c.tol
        return inf, inf & ours, inf & ~ours & (f & SHOWS > 0)

    def _equal(self, I, E, fl, x, y) -> bool:
        """The visible pixels there have the tag's own values, not only its pattern (True while the law is not learned yet)."""
        if self.law.n < 5:
            return True
        inf, ours, _ = self._values(I, E, fl, x, y)
        return bool(ours.sum() >= max(self.c.law[1], self.c.law[0] * inf.sum()))

    def _bare(self, I, E, fl, x, y) -> bool:
        """The tag's middle top at (x, y) of the cut: the bare scenery shows where the tag would be drawn, so it is not there."""
        inf, _, bare = self._values(I, E, fl, x, y)
        return bool(bare.sum() > max(self.c.bare[1], self.c.bare[0] * inf.sum()))
