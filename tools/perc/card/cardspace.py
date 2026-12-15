"""The card's picture space (PLAN-card-perception, the planner's prototype): the card applied to the EXPECTED picture
instead of undone on the incoming one.

The MS2130's two filters (tools/hw/p1_model.py: brightness sharpened along the row, colour 1/4 1/2 1/4 at the even
desktop pixel) are linear, so for a sprite s (alpha a, opacity o) drawn over the scene B
    card(B + o a (s - B)) = card(B) + o L(a (s - B))        L = the card's linear part (no offset)
holds up to the clip of the brightness at 0..255 and the rounding: the sprite's edge needs no special case. The picture
compared is K (h, w, 3): Y, U, V with each colour sample repeated over its pixel pair (footage.py) - the same shape as a
BGR frame.

Card(x0): the game window's left edge at desktop column x0 (its parity decides which columns carry the colour sample).
  lin(q)        L of a BGR float picture (..., h, w, 3) whose first column is window column `col0`
  expected(E)   card(E) unclipped, as float, with the rounding's mean offset: compare clip(it) with K
  sim(bgr)      p1_model.card on the window (surroundings flat grey 90) -> K uint8: the simulated card
  to_bgr(K)     a BGR picture (the brightness's sharpening undone when asked) for the CPU readers
"""
import json
from pathlib import Path

import numpy as np

MODEL = Path(r"F:\dev\maple-corpus\work\second-pc\p1\model.json")
W, H = 1366, 768
BIAS = (-0.1, 0.35, -0.2)                   # the model's roundings, fitted on the two game grabs (p1 pictures 3, 4)


class Card:
    def __init__(self, x0: int = 263, dev="cuda", model: Path = MODEL):
        import torch
        self.torch, self.dev, self.x0, self.p = torch, dev, x0, x0 & 1
        m = json.loads(Path(model).read_text(encoding="utf-8"))
        self.m, self.g = m, m["gain"]
        rgb = np.array([m[k][:3] for k in "YUV"])                        # (YUV, RGB)
        self.off_np = np.array([m[k][3] for k in "YUV"])
        self.M_np = rgb[:, ::-1].copy()                                  # (YUV, BGR)
        self.M = torch.tensor(self.M_np.T, dtype=torch.float32, device=dev)            # q (.., BGR) @ M -> (.., YUV)
        self.off = torch.tensor(self.off_np, dtype=torch.float32, device=dev)
        self.bias = torch.tensor(BIAS, dtype=torch.float32, device=dev)
        self._inv = None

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
        """The card's bytes for a native window (uint8 (h, w, 3) BGR, array or tensor) -> K uint8 tensor."""
        torch = self.torch
        t = bgr if torch.is_tensor(bgr) else torch.from_numpy(np.ascontiguousarray(bgr)).to(self.dev)
        h, w = t.shape[:2]
        full = torch.full((h, w + 4, 3), float(gray), device=self.dev, dtype=torch.float64)
        full[:, 2:2 + w] = t.double()
        c = full @ torch.tensor(self.M_np.T, dtype=torch.float64, device=self.dev) \
            + torch.tensor(self.off_np, dtype=torch.float64, device=self.dev)
        y = torch.round(c[..., 0])
        y2 = torch.clamp(torch.floor(y[:, 1:-1] + self.g * (2 * y[:, 1:-1] - y[:, :-2] - y[:, 2:])), 0, 255)
        uv = torch.floor(c[..., 1:])
        f = torch.clamp(torch.floor(0.25 * uv[:, :-2] + 0.5 * uv[:, 1:-1] + 0.25 * uv[:, 2:] + 0.75), 0, 255)
        x = torch.arange(1, w + 1, device=self.dev)                       # window columns in y2 / f (first = -1)
        s = x - ((x - 1 + self.p) & 1)
        return torch.cat([y2[:, x][..., None], f[:, s]], 2).to(torch.uint8)

    # ---- back to BGR for the readers of drawn text
    def to_bgr(self, K, undo: bool = True):
        """K uint8 (h, w, 3) numpy -> BGR uint8 numpy."""
        k = np.asarray(K, np.float32)
        y, uv = k[..., 0] + 0.5, k[..., 1:] + 0.25
        if undo:
            if self._inv is None or self._inv.shape[0] != k.shape[1]:
                w = k.shape[1]
                A = np.diag(np.full(w, 1 + 2 * self.g)) - self.g * (np.eye(w, k=1) + np.eye(w, k=-1))
                self._inv = np.linalg.inv(A).astype(np.float32)
            y = y @ self._inv.T
        c = np.concatenate([y[..., None], uv], 2) - self.off_np.astype(np.float32)
        out = c @ np.linalg.inv(self.M_np).T.astype(np.float32)
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)

    def to_bgr_gpu(self, K, undo: bool = True):
        """to_bgr on the GPU: K uint8 tensor -> BGR uint8 tensor."""
        torch = self.torch
        k = K.float() - self.bias
        y = k[..., 0]
        if undo:
            if getattr(self, "_inv_t", None) is None or self._inv_t.shape[0] != K.shape[1]:
                w = K.shape[1]
                A = np.diag(np.full(w, 1 + 2 * self.g)) - self.g * (np.eye(w, k=1) + np.eye(w, k=-1))
                self._inv_t = torch.tensor(np.linalg.inv(A), dtype=torch.float32, device=self.dev)
                self._Minv = torch.tensor(np.linalg.inv(self.M_np).T, dtype=torch.float32, device=self.dev)
            y = y @ self._inv_t
        c = torch.cat([y[..., None], k[..., 1:]], 2) - self.off
        return (c @ self._Minv).round_().clamp_(0, 255).to(torch.uint8)
