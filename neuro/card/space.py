"""The card's picture space (PLAN-card-perception, "Words" and "Design"): what the MS2130 makes of an RGB picture.

Two models of one card, each for its use:

EXACT (`card_int`, `sim`): the card's own integer arithmetic, read off P1's test pictures (tools/hw/card_exact.py tells
how; its numbers are the gate of step 1). Brightness Y every byte; colour U / V within 1 level, 99.5-99.9 % exact. For
SIMULATING: a native bank frame -> the bytes the card would have sent.
  0. L = LUT[v] per channel: full range -> 16..235, a measured table.
  1. Y0 = ((3483 R >> 8) + (11718 G >> 8) + (1182 B >> 8) + 8) >> 6           (BT.709 at 2^-14, per-term truncation)
  2. Y = clip(Y0 + ((29 (2 Y0 - Y0[x-1] - Y0[x+1]) + 16) >> 7), 0, 255)          the sharpening; outside the frame: 0
  3. z = ((-1877 R >> 8) + (-6315 G >> 8) + (8192 B >> 8) + 9) >> 6             (Cb; Cr: 8192, -7441, -751)
  4. S = z[x-1] + 2 z[x] + z[x+1] at the even desktop column (the frame's edge replicated), U = 128 + g(S),
     g(S) = (S + 2) >> 2 for S < 0, max(0, (S >> 2) - 1) for S >= 0.
LINEAR (`Card`): the same card as a float linear map (P1's fit, p1_model: within 2.1 levels of the real card on every
pixel of the game frames), for COMPARING: the card is linear, so for a sprite s (alpha a, opacity o) over the scene B
    card(B + o a (s - B)) = card(B) + o L(a (s - B))          L = the card's linear part (no offset)
holds up to the clip of the brightness at 0..255 and the rounding. Ported from the prototype tools/perc/card/cardspace.py
(its `sim` is now the exact model).

THE CARD PICTURE K (uint8 (h, w, 3), the same shape as a BGR frame): channel 0 = Y, 1 = U, 2 = V, each colour sample
repeated over its two pixels. The colour sample of desktop column c sits at column c & ~1, so a window whose left edge is
on an odd desktop column (`x0`) shares its first sample with the column left of it. `k_of(yuyv, x0, y0)` cuts K out of
the card's raw frame.
"""
from __future__ import annotations

import numpy as np

W, H = 1366, 768                                 # the game window
LUT = np.array([int(s) for s in (
    "16,16,17,18,19,20,21,22,22,23,24,25,26,27,28,28,29,30,31,32,33,34,34,35,36,37,38,39,40,40,41,42,43,44,45,46,"
    "47,47,48,49,50,51,52,53,53,54,55,56,57,58,59,59,60,61,62,63,64,65,65,66,67,68,69,70,71,71,72,73,74,75,76,77,"
    "77,78,79,80,81,82,83,83,84,85,86,87,88,89,90,90,91,92,93,94,95,96,96,97,98,99,100,101,102,102,103,104,105,106,"
    "107,108,108,109,110,111,112,113,114,115,115,116,117,118,119,120,121,121,122,123,124,125,126,127,127,128,129,"
    "130,131,132,133,133,134,135,136,137,138,139,139,140,141,142,143,144,145,145,146,147,148,149,150,151,151,152,"
    "153,154,155,156,157,158,158,159,160,161,162,163,164,164,165,166,167,168,169,170,170,171,172,173,174,175,176,"
    "176,177,178,179,180,181,182,183,183,184,185,186,187,188,189,189,190,191,192,193,194,195,195,196,197,198,199,"
    "200,201,201,202,203,204,205,206,207,207,208,209,210,211,212,213,213,214,215,216,217,218,219,219,220,221,222,"
    "223,224,225,226,226,227,228,229,230,231,232,232,233,234,235").split(",")], np.int64)
KY, Y_ROUND = (3483, 11718, 1182), 8
KU, KV, C_ROUND = (-1877, -6315, 8192), (8192, -7441, -751), 9
SHARP, SHARP_ROUND = 29, 16
# the linear model (P1's p1_model fit, F:\dev\maple-corpus\work\second-pc\p1\model.json): per channel R, G, B, offset
MODEL = {"Y": (0.1826436040293042, 0.6149526916669711, 0.06199117348673622, 15.331173689871601),
         "U": (-0.09766372675960198, -0.32892225758978344, 0.4256870578195766, 127.30806452897251),
         "V": (0.42572036678081315, -0.3874088007975483, -0.0390355154866458, 127.2835847874547),
         "gain": 0.22725122864236685}
TOL = 3.0                                        # levels: the one tolerance of every comparison in the card's picture
BIAS = (-0.1, 0.35, -0.2)                        # the roundings' mean, fitted on P1's two game grabs (the prototype's)


# ------------------------------------------------------------------------------------------------------ exact
def _dot(L, k):
    return (k[0] * L[..., 0] >> 8) + (k[1] * L[..., 1] >> 8) + (k[2] * L[..., 2] >> 8)


def _g(S):
    return np.where(S < 0, (S + 2) >> 2, np.maximum(0, (S >> 2) - 1))


def chroma_z(L, k):
    """The 8-bit signed chroma of every pixel, before the filter (step 3)."""
    return (_dot(L, k) + C_ROUND) >> 6


def card_int(rgb: np.ndarray, x0: int = 0) -> tuple:
    """rgb uint8 (h, w, 3) in RGB order, its column 0 at desktop column `x0` -> (Y (h, w), U, V (h, n)) uint8 as the
    card's YUY2 carries them: U / V for the columns j with (x0 + j) even. The outermost columns are filtered as the
    frame's edge."""
    L = LUT[rgb.astype(np.intp)]
    y0 = (_dot(L, KY) + Y_ROUND) >> 6
    p = np.pad(y0, ((0, 0), (1, 1)))
    y = np.clip(y0 + ((SHARP * (2 * y0 - p[:, :-2] - p[:, 2:]) + SHARP_ROUND) >> 7), 0, 255)
    out = [y.astype(np.uint8)]
    for k in (KU, KV):
        p = np.pad(chroma_z(L, k), ((0, 0), (1, 1)), mode="edge")
        S = (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:])[:, x0 % 2::2]
        out.append(np.clip(128 + _g(S), 0, 255).astype(np.uint8))
    return tuple(out)


def sim(bgr: np.ndarray, x0: int, around: int | np.ndarray = 90) -> np.ndarray:
    """K of a native window (uint8 (h, w, 3) BGR) whose left edge is on desktop column `x0`: the card's exact bytes.
    `around`: what lies 2 px left and right of the window on the desktop - a grey level, or (h, 4, 3) BGR (2 columns
    each side): it decides the window's outermost columns."""
    h, w = bgr.shape[:2]
    pad = np.empty((h, w + 4, 3), np.uint8)
    if np.isscalar(around):
        pad[:, :2] = pad[:, -2:] = around
    else:
        pad[:, :2], pad[:, -2:] = around[:, :2], around[:, 2:]
    pad[:, 2:-2] = bgr
    y, u, v = card_int(pad[..., ::-1], x0 - 2)
    cols = np.arange(w) + x0                                     # desktop columns of the window
    s = ((cols & ~1) - (x0 - 2) - ((x0 - 2) & 1)) // 2           # the colour sample of each column in u / v
    return np.ascontiguousarray(np.stack([y[:, 2:-2], u[:, s], v[:, s]], 2))


def yuyv(rgb: np.ndarray) -> np.ndarray:
    """A whole desktop picture (uint8 (H, W, 3) RGB, W even) -> the card's raw frame (H, W, 2): Y0 U Y1 V per pixel pair
    (for tests: what the card would send)."""
    y, u, v = card_int(rgb, 0)
    out = np.empty((*y.shape, 2), np.uint8)
    out[..., 0] = y
    out[:, 0::2, 1], out[:, 1::2, 1] = u, v
    return out


def black(k: np.ndarray, below: float = 1.0) -> bool:
    """Is K a loading screen's frame? runtime/video.py `is_dark` on the card picture: the brightness at the card's black
    (16; the colour sits at 128), every 16th pixel."""
    return float(k[::16, ::16, 0].mean()) < 16 + below


def k_of(frame: np.ndarray, x0: int, y0: int, w: int = W, h: int = H) -> np.ndarray:
    """The card picture K (h, w, 3) of the window at desktop (x0, y0) in a raw YUYV frame (H, W, 2) (or its flat
    buffer of 1920 x 1080)."""
    f = np.asarray(frame, np.uint8)
    if f.ndim == 1:
        f = f.reshape(1080, -1, 2)
    e = x0 & ~1
    c = f[y0:y0 + h, e:e + w + 2]                                 # whole pixel pairs around the window
    k = np.empty((h, c.shape[1], 3), np.uint8)
    k[..., 0] = c[..., 0]
    k[:, 0::2, 1] = k[:, 1::2, 1] = c[:, 0::2, 1]
    k[:, 0::2, 2] = k[:, 1::2, 2] = c[:, 1::2, 1]
    o = x0 & 1
    return np.ascontiguousarray(k[:, o:o + w])


# ------------------------------------------------------------------------------------------------------ linear
class Card:
    """The card's linear model for comparing, on the GPU (torch). `x0`: the window's desktop column (its parity decides
    which columns carry the colour sample).
      lin(q)        L of a BGR float picture (..., h, w, 3) whose first column is window column `col0`
      expected(E)   card(E) unclipped, as float, with the rounding's mean offset: compare clip(it) with K
      both(s)       a picture's two card pictures: its column 0 on an even, on an odd desktop column (`by_parity` reads
                    a pixel's two colours out of them)
      sim(bgr)      the EXACT card on the window (surroundings flat grey 90) -> K uint8 tensor
      to_bgr(K)     a BGR picture (the brightness's sharpening undone when asked) for the CPU readers"""

    def __init__(self, x0: int = 263, dev="cuda"):
        import torch
        self.torch, self.dev, self.x0, self.p = torch, dev, x0, x0 & 1
        self.g = MODEL["gain"]
        rgb = np.array([MODEL[k][:3] for k in "YUV"])                    # (YUV, RGB)
        self.off_np = np.array([MODEL[k][3] for k in "YUV"])
        self.M_np = rgb[:, ::-1].copy()                                  # (YUV, BGR)
        self.M = torch.tensor(self.M_np.T, dtype=torch.float32, device=dev)            # q (.., BGR) @ M -> (.., YUV)
        self.off = torch.tensor(self.off_np, dtype=torch.float32, device=dev)
        self.bias = torch.tensor(BIAS, dtype=torch.float32, device=dev)
        self._inv = None
        self._inv_t = None

    def _filters(self, c, col0, pad_mode: str):
        """c (..., w, 3) YUV before the filters -> after; neighbours outside: 0 (`zero`) or the edge (`edge`)."""
        torch = self.torch
        if pad_mode == "edge":
            l = torch.cat([c[..., :1, :], c[..., :-1, :]], -2)
            r = torch.cat([c[..., 1:, :], c[..., -1:, :]], -2)
        else:
            z = torch.zeros_like(c[..., :1, :])
            l, r = torch.cat([z, c[..., :-1, :]], -2), torch.cat([c[..., 1:, :], z], -2)
        y = c[..., 0] * (1 + 2 * self.g) - self.g * (l[..., 0] + r[..., 0])
        uv = 0.5 * c[..., 1:] + 0.25 * (l[..., 1:] + r[..., 1:])
        # the sample of window column x sits at x when the desktop column is even, else at x - 1
        prev = torch.cat([uv[..., :1, :], uv[..., :-1, :]], -2)
        w = c.shape[-2]
        odd = (torch.arange(w, device=c.device) + self.p)
        if torch.is_tensor(col0):                                        # (n,) per box: c (n, h, w, 3)
            odd = ((odd[None] + col0[:, None]) & 1).bool()[:, None, :, None]
        else:
            odd = ((odd + col0) & 1).bool()[:, None]
        return torch.cat([y[..., None], torch.where(odd, prev, uv)], -1)

    def lin(self, q, col0=0):
        return self._filters(q @ self.M, col0, "zero")

    def expected(self, E):
        return self._filters(E @ self.M + self.off, 0, "edge") + self.bias

    def both(self, s):
        """A BGR float picture (h, w, 3) -> [its card picture with column 0 on an even desktop column, on an odd one],
        clipped."""
        c = s @ self.M + self.off
        return [self.clip(self._filters(c, (self.p + k) & 1, "edge") + self.bias) for k in (0, 1)]

    def by_parity(self, both, y, x):
        """Pixels (y, x) of a picture in `both`'s stack (2, h, w, 3) -> (n, 2, 3): their colours when THEY fall on an even
        desktop column, and on an odd one."""
        par = x & 1                                                      # picture k has column 0 at parity k
        return self.torch.stack([both[par, y, x], both[1 - par, y, x]], 1)

    def spread(self, ok):
        """bool (h, w): the pixels whose card value depends on `ok` pixels only (2 px each way along the row)."""
        F = self.torch.nn.functional
        x = (~ok)[None, None].half()
        return ~(F.max_pool2d(x, (1, 5), 1, (0, 2))[0, 0] > 0)

    def spread_boxes(self, ok):
        """(n, h, w) bool, the same along the last axis."""
        F = self.torch.nn.functional
        return ~(F.max_pool2d((~ok).float(), (1, 5), 1, (0, 2)) > 0)

    def clip(self, k):
        out = k.clone()
        out[..., 0].clamp_(0, 255)
        return out

    def sim(self, bgr, gray: int = 90):
        """The card's exact bytes for a native window (uint8 (h, w, 3) BGR, array or tensor) -> K uint8 tensor: `sim`'s
        integer arithmetic on this device (2 ms a frame on the GPU, `sim` 145)."""
        torch = self.torch
        t = bgr if torch.is_tensor(bgr) else torch.from_numpy(np.ascontiguousarray(bgr))
        h, w = t.shape[:2]
        pad = torch.full((h, w + 4, 3), gray, dtype=torch.long, device=self.dev)           # 2 px of desktop each side
        pad[:, 2:-2] = t.to(self.dev).long()
        L = torch.from_numpy(LUT).to(self.dev)[pad.flip(2)]                                # RGB, as `card_int`
        dot = lambda k: (k[0] * L[..., 0] >> 8) + (k[1] * L[..., 1] >> 8) + (k[2] * L[..., 2] >> 8)      # noqa: E731
        y0 = (dot(KY) + Y_ROUND) >> 6
        m = y0[:, 2:-2]
        out = [(m + ((SHARP * (2 * m - y0[:, 1:-3] - y0[:, 3:-1]) + SHARP_ROUND) >> 7)).clamp(0, 255)]
        at = torch.arange(w, device=self.dev)
        at = at + 2 - ((at + self.p) & 1)                                                  # each column's colour sample
        for k in (KU, KV):
            z = (dot(k) + C_ROUND) >> 6
            S = z[:, at - 1] + 2 * z[:, at] + z[:, at + 1]
            out.append((128 + torch.where(S < 0, (S + 2) >> 2, ((S >> 2) - 1).clamp(min=0))).clamp(0, 255))
        return torch.stack(out, 2).to(torch.uint8)

    def _undo(self, w: int) -> np.ndarray:
        A = np.diag(np.full(w, 1 + 2 * self.g)) - self.g * (np.eye(w, k=1) + np.eye(w, k=-1))
        return np.linalg.inv(A)

    def to_bgr(self, K, undo: bool = True):
        """K uint8 (h, w, 3) numpy -> BGR uint8 numpy."""
        k = np.asarray(K, np.float32)
        y, uv = k[..., 0] + 0.5, k[..., 1:] + 0.25
        if undo:
            if self._inv is None or self._inv.shape[0] != k.shape[1]:
                self._inv = self._undo(k.shape[1]).astype(np.float32)
            y = y @ self._inv.T
        c = np.concatenate([y[..., None], uv], 2) - self.off_np.astype(np.float32)
        out = c @ np.linalg.inv(self.M_np).T.astype(np.float32)
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)

    def to_bgr_gpu(self, K, undo: bool = True):
        """to_bgr on the GPU: K uint8 tensor -> BGR uint8 tensor."""
        torch = self.torch
        k = K.float() - self.bias
        y = k[..., 0]
        if self._inv_t is None or self._inv_t.shape[0] != K.shape[1]:
            self._inv_t = torch.tensor(self._undo(K.shape[1]), dtype=torch.float32, device=self.dev)
            self._Minv = torch.tensor(np.linalg.inv(self.M_np).T, dtype=torch.float32, device=self.dev)
        if undo:
            y = y @ self._inv_t
        c = torch.cat([y[..., None], k[..., 1:]], 2) - self.off
        return (c @ self._Minv).round_().clamp_(0, 255).to(torch.uint8)
