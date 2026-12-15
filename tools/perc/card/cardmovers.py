"""The moving backgrounds in the card's picture space: neuro.scene.MoverFollow whose sample pixels carry the colours the
card gives them on an even and on an odd desktop column (samples: opaque with their 2 neighbours each way in the row)."""
import torch
from neuro.scene import PLAY_H, W, H, MoverFollow


class CardMovers(MoverFollow):
    def __init__(self, cs, card, cfg=None, tol=3.0, seed=0):
        super().__init__(cs.s, cfg, seed)
        self.card, self.tol = card, tol
        if not self.M:
            return
        n = self.px.shape[1]
        gen = torch.Generator().manual_seed(seed)
        px, py, c2 = [], [], []
        for i in self.idx:
            b, t = self.scene.backs[i]
            per = b["cx"] or t.shape[1]
            t = t[:, :per]
            op = t[..., 3] >= 254.5
            wrap = lambda x, k: torch.roll(x, k, 1)                    # noqa: E731
            ok = op & wrap(op, 1) & wrap(op, -1) & wrap(op, 2) & wrap(op, -2)
            yuv = t[..., :3] @ card.M + card.off
            e = torch.cat([yuv[:, -2:], yuv, yuv[:, :2]], 1)          # the row repeats with its period
            sh = [card.clip(card._filters(e, (card.p + k) & 1, "edge") + card.bias)[:, 2:-2] for k in (0, 1)]
            yy, xx = ok.cpu().nonzero(as_tuple=True)
            pick = torch.randperm(len(yy), generator=gen)[:n]
            yy, xx = yy[pick].to(self.dev), xx[pick].to(self.dev)
            par = xx & 1                                               # column 2 + x of `e` at parity k + x
            even, odd = torch.stack(sh)[par, yy, xx], torch.stack(sh)[1 - par, yy, xx]
            pad = n - len(yy)
            px.append(torch.cat([xx, xx.new_zeros(pad)]))
            py.append(torch.cat([yy, yy.new_full((pad,), -10 ** 6)]))
            c2.append(torch.cat([torch.stack([even, odd], 1), even.new_zeros((pad, 2, 3))]))
        self.px, self.py, self.col = torch.stack(px), torch.stack(py), torch.stack(c2)        # (M, N, 2, 3)
        self._sub = {}

    def _hits(self, f, C, rows, cand):
        from neuro.scene import mover_pos
        sc = self.scene
        h, w = f.shape[:2]
        _, px, py, col, cx = self._subset(rows)
        key = (int(C[1]), rows.tobytes())
        if key not in self._tops:
            if len(self._tops) > 256:
                self._tops.clear()
            self._tops[key] = torch.tensor([mover_pos(sc.backs[self.idx[j]][0], C, 0, sc.hoff)[1] for j in rows],
                                           device=self.dev)
        tops = self._tops[key]
        sx = (cand[:, :, None] - int(C[0]) + px[:, None, :]) % cx[:, None, None]
        sy = (tops[:, None] + py)[:, None, :].expand_as(sx)
        ok = (sx < w) & (sy >= 0) & (sy < h)
        sxc, syc = sx.clamp(max=w - 1), sy.clamp(0, h - 1)
        got = f[syc, sxc].float()
        ax, ay = int(C[0]) - sc.x0 + W, int(C[1]) - sc.y0 + H
        if 0 <= ax <= self.tiles.shape[1] - w and 0 <= ay <= self.tiles.shape[0] - h:
            tiles = self.tiles[ay:ay + h, ax:ax + w]
        else:
            tiles = torch.zeros((h, w), dtype=torch.bool, device=self.dev)
        free = ok & ~tiles[syc, sxc]
        odd = ((sx + self.card.p) & 1).bool()[..., None]
        want = torch.where(odd, col[:, None, :, 1], col[:, None, :, 0])
        hit = free & ((got - want).abs().amax(dim=3) <= self.tol)
        return hit.sum(dim=2).float(), free.sum(dim=2).float()
