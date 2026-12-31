"""The expected scene, the camera and the moving backgrounds in the card's picture (PLAN-card-perception "Design"): the
EXPECTED picture goes through the card's filter (space.Card) and is compared with K there; nothing is undone on the
incoming frame. Ported from the prototype tools/perc/card/cardscene.py and cardmovers.py (step 2).

CardScene   neuro.scene.Scene of the same map (its pictures shared, not copied). `expected(C, X)` -> (the card's picture
            of the expected scene, clipped as the card clips; known = the pixels whose card value depends on known pixels
            only: 2 px each way along the row). `marks` / `register`: today's landmarks with the two colours the card
            gives each, on an even and on an odd desktop column. `locate`, `diff`, the drawing: Scene's own.
            THIS TICK'S EXPECTED PICTURE is kept in the forms the fit, the drops and the clouds need beside it:
              last_bgr   the expected scene in BGR, without the weather clouds
              last_un    its card picture before the brightness is clipped, the clouds drawn in
              last_A     the clouds' alpha (h, w, 1) (0 without clouds), last_P their colour part in the card's picture
CardMovers  neuro.scene.MoverFollow whose sample pixels carry the same two colours."""
from __future__ import annotations

from ..scene import PLAY_H, W, MoverFollow, Scene


class CardScene(Scene):
    def __init__(self, scene: Scene, card):
        self.__dict__.update(scene.__dict__)
        self.card = card
        self._marks = {}
        self.last_bgr = self.last_un = self.last_A = self.last_P = self._no_cloud = None

    def through(self, E, known):
        """An expected BGR picture `E` (float (h, w, 3)) without clouds and its known pixels -> the same two in the card's
        picture; kept as this tick's."""
        if self._no_cloud is None or self._no_cloud.shape[:2] != E.shape[:2]:
            self._no_cloud = self.torch.zeros((*E.shape[:2], 1), device=E.device)
        self.last_bgr, self.last_A, self.last_P = E, self._no_cloud, None
        self.last_un = self.card.expected(E)
        return self.card.clip(self.last_un), self.card.spread(known)

    def clouded(self, P, A, P_card):
        """The clouds (premultiplied BGR `P`, alpha `A`; `P_card`: the same layer in the card's colours) drawn into this
        tick's expected picture -> its card picture."""
        self.last_un = self.card.expected(self.last_bgr * (1 - A) + P)
        self.last_A, self.last_P = A, P_card
        return self.card.clip(self.last_un)

    def expected(self, C, w: int = W, h: int = PLAY_H, pre: bool = True, X: dict | None = None) -> tuple:
        return self.through(*super().expected(C, w, h, pre, X))

    def marks(self, C, w: int = W, h: int = PLAY_H, n: int = 6000, margin: int = 48):
        """Scene.marks' rule - the strongest brightness edge of every 16 x 16 cell - on pixels whose 2 neighbours each way
        along the row and 1 up / down are opaque -> (map places (N, 2), colours (N, 2, 3): [:, 0] where the place falls
        on an even desktop column, [:, 1] on an odd one)."""
        torch, c = self.torch, self.card
        key = (int(C[0]) // margin, int(C[1]) // margin, w, h, n)
        if key in self._marks:
            return self._marks[key]
        base = (key[0] * margin, key[1] * margin)
        big = self._crop((base[0] - margin, base[1] - margin), w + 3 * margin, h + 3 * margin)
        op = big[..., 3] == 255
        both = torch.stack(c.both(big[..., :3].float()))
        g = both[0][..., 0]
        edge = torch.zeros_like(g)
        edge[1:-1, 1:-1] = (g[1:-1, 2:] - g[1:-1, :-2]).abs() + (g[2:, 1:-1] - g[:-2, 1:-1]).abs()
        solid = c.spread(op)
        solid[1:-1] &= op[2:] & op[:-2]
        edge = torch.where(solid, edge, torch.zeros_like(edge))
        cell = 16
        hh, ww = (edge.shape[0] // cell) * cell, (edge.shape[1] // cell) * cell
        e = edge[:hh, :ww].reshape(hh // cell, cell, ww // cell, cell).permute(0, 2, 1, 3).reshape(hh // cell, ww // cell, -1)
        val, idx = e.max(dim=2)
        cy, cx = torch.meshgrid(torch.arange(hh // cell, device=self.dev), torch.arange(ww // cell, device=self.dev),
                                indexing="ij")
        py, px = cy * cell + idx // cell, cx * cell + idx % cell
        keep = val > 10                                                # (one brightness; Scene.marks: > 30 on B + G + R)
        py, px, val = py[keep], px[keep], val[keep]
        if len(val) > n:
            top = val.topk(n).indices
            py, px = py[top], px[top]
        pts = torch.stack([px + base[0] - margin, py + base[1] - margin], dim=1)
        out = (pts, c.by_parity(both, py, px))
        if len(self._marks) > 64:
            self._marks.clear()
        self._marks[key] = out
        return out

    def _mark_seen(self, got, col, xx, tol):
        odd = ((xx + self.card.p) & 1).bool()[..., None]
        want = self.torch.where(odd, col[:, None, None, 1], col[:, None, None, 0])
        return (got - want).abs().amax(dim=3) <= tol


class CardMovers(MoverFollow):
    def __init__(self, scene: CardScene, cfg=None, seed: int = 0):
        super().__init__(scene, cfg, seed)
        from .space import TOL
        self.card, self.tol = scene.card, TOL
        if not self.M:
            return
        torch, c, n = self.torch, self.card, self.px.shape[1]
        gen = torch.Generator().manual_seed(seed)
        px, py, col = [], [], []
        for i in self.idx:
            b, t = self.scene.backs[i]
            t = t[:, :b["cx"] or t.shape[1]]                           # the row repeats with its period
            op = t[..., 3] >= 254.5
            ok = op.clone()
            for d in (1, -1, 2, -2):                                   # opaque with its 2 neighbours each way
                ok &= torch.roll(op, d, 1)
            both = torch.stack(c.both(torch.cat([t[:, -2:, :3], t[..., :3], t[:, :2, :3]], 1)))
            yy, xx = ok.cpu().nonzero(as_tuple=True)
            pick = torch.randperm(len(yy), generator=gen)[:n]
            yy, xx = yy[pick].to(self.dev), xx[pick].to(self.dev)
            pad = n - len(yy)                                          # padded far above the screen, as MoverFollow
            px.append(torch.cat([xx, xx.new_zeros(pad)]))
            py.append(torch.cat([yy, yy.new_full((pad,), -10 ** 6)]))
            two = c.by_parity(both, yy, xx + 2)
            col.append(torch.cat([two, two.new_zeros((pad, 2, 3))]))
        self.px, self.py, self.col = torch.stack(px), torch.stack(py), torch.stack(col)        # (M, N), (M, N), (M, N, 2, 3)
        self._sub = {}

    def _sample_seen(self, got, col, sx):
        odd = ((sx + self.card.p) & 1).bool()[..., None]
        want = self.torch.where(odd, col[:, None, :, 1], col[:, None, :, 0])
        return (got - want).abs().amax(dim=3) <= self.tol
