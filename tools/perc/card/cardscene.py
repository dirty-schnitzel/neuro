"""The scene model, the camera and D in the card's picture space (cardspace.py): today's Scene / SceneCamera code with the
expected side passed through the card. Prototype of PLAN-card-perception: nothing in neuro/ changes.

CardScene(scene, card) wraps a built neuro.scene.Scene:
  expected(C, X)   -> (EK float (h, w, 3): the card's picture of the expected scene, clipped as the card clips; known:
                   only pixels whose card value depends on known pixels alone). Keeps `last_bgr` (the BGR expected
                   scene) and `last_un` (EK unclipped) for the fit.
  register(...)    today's landmarks; their colours as the card shows them, one set per colour parity of the place
  diff             Scene.diff unchanged on K and EK
"""
import numpy as np

from neuro.scene import PLAY_H, W, Scene


class CardScene:
    def __init__(self, scene: Scene, card, tol: float = 4.0):
        self.s, self.card, self.torch, self.dev = scene, card, scene.torch, scene.dev
        self._marks = {}
        self.last_bgr = self.last_un = self.last_known = self.last_ek = None
        self.last_A = self.torch.zeros((PLAY_H, W, 1), device=self.dev)       # the clouds' alpha and card(colour part)
        self._noA, self.last_P = self.last_A, None

    def __getattr__(self, k):                          # everything else: the scene's own
        return getattr(self.__dict__["s"], k)

    def expected(self, C, w: int = W, h: int = PLAY_H, pre: bool = True, X=None):
        E, known = self.s.expected(C, w, h, pre, X)
        self.last_bgr, self.last_known = E, known
        self.last_un, self.last_A = self.card.expected(E), self._noA
        self.last_ek = self.card.clip(self.last_un)
        return self.last_ek, self.card.spread(known)

    diff = Scene.diff
    locate = Scene.locate

    def marks(self, C, w: int = W, h: int = PLAY_H, n: int = 6000, margin: int = 48):
        """Scene.marks' rule (the strongest brightness edge of every 16 x 16 cell), on pixels whose 2 neighbours each way
        along the row (and 1 up / down) are opaque -> (map places, colours (2, N, 3): [0] where the place falls on an
        even desktop column, [1] on an odd one)."""
        torch = self.torch
        key = (int(C[0]) // margin, int(C[1]) // margin, w, h, n)
        if key in self._marks:
            return self._marks[key]
        base = (key[0] * margin, key[1] * margin)
        big = self.s._crop((base[0] - margin, base[1] - margin), w + 3 * margin, h + 3 * margin)
        col = big[..., :3].float()
        op = big[..., 3] == 255
        c = self.card
        yuv = col @ c.M + c.off
        both = torch.stack([c.clip(c._filters(yuv, (c.p + k) & 1, "edge") + c.bias) for k in (0, 1)])  # col0 that makes
        g = both[0][..., 0]                                            # column 0 even (0) / odd (1) on the desktop
        edge = torch.zeros_like(g)
        edge[1:-1, 1:-1] = (g[1:-1, 2:] - g[1:-1, :-2]).abs() + (g[2:, 1:-1] - g[:-2, 1:-1]).abs()
        solid = c.spread(op)
        solid[1:-1] &= op[2:] & op[:-2]
        edge = torch.where(solid, edge, torch.zeros_like(edge))
        cell = 16
        hh, ww = (edge.shape[0] // cell) * cell, (edge.shape[1] // cell) * cell
        e = edge[:hh, :ww].reshape(hh // cell, cell, ww // cell, cell).permute(0, 2, 1, 3).reshape(hh // cell, ww // cell, -1)
        val, idx = e.max(dim=2)
        cy, cx = torch.meshgrid(torch.arange(hh // cell, device=self.dev), torch.arange(ww // cell, device=self.dev), indexing="ij")
        py, px = cy * cell + idx // cell, cx * cell + idx % cell
        keep = val > 10
        py, px, val = py[keep], px[keep], val[keep]
        if len(val) > n:
            top = val.topk(n).indices
            py, px = py[top], px[top]
        # the picture both[k] has column 0 at desktop parity k: place px is at parity (px + k) & 1
        par = px & 1
        even = both[par, py, px]                                      # k = par -> desktop parity 0
        odd = both[1 - par, py, px]
        pts = torch.stack([px + base[0] - margin, py + base[1] - margin], dim=1)
        out = (pts, torch.stack([even, odd]))
        if len(self._marks) > 64:
            self._marks.clear()
        self._marks[key] = out
        return out

    def register(self, frame, C_guess, radius: int = 12, tol: int = 4, h: int = PLAY_H, mask=None):
        torch = self.torch
        f = frame[:h]
        w = f.shape[1]
        gx, gy = int(round(C_guess[0])), int(round(C_guess[1]))
        pts, col = self.marks((gx, gy), w, h)
        sx, sy = pts[:, 0] - gx, pts[:, 1] - gy
        inside = (sx >= radius) & (sx < w - radius) & (sy >= radius) & (sy < h - radius)
        if mask is not None:
            inside &= mask[sy.clamp(0, h - 1), sx.clamp(0, w - 1)]
        sx, sy, col = sx[inside], sy[inside], col[:, inside]
        if len(sx) < 200:
            return None
        cap = max(400, 3_000_000 // (2 * radius + 1) ** 2)
        if len(sx) > cap:
            pick = torch.linspace(0, len(sx) - 1, cap, device=self.dev).long()
            sx, sy, col = sx[pick], sy[pick], col[:, pick]
        d = torch.arange(-radius, radius + 1, device=self.dev)
        yy = (sy[:, None, None] - d[None, :, None]).expand(-1, -1, len(d))
        xx = (sx[:, None, None] - d[None, None, :]).expand(-1, len(d), -1)
        got = f[yy, xx].float()                                       # (N, D, D, 3)
        par = (sx[:, None] - d[None] + self.card.p) & 1                # (N, D): the place's desktop parity
        want = torch.where(par[..., None].bool(), col[1][:, None], col[0][:, None])        # (N, D, 3)
        ok = ((got - want[:, None]).abs().amax(dim=3) <= tol).float().mean(dim=0)
        best = int(ok.argmax())
        iy, ix = divmod(best, len(d))
        return (gx + int(d[ix]), gy + int(d[iy])), float(ok[iy, ix]), int(len(sx))
