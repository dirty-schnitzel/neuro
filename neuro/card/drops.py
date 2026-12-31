"""The drop pass in the card's picture (PLAN-card-perception "Design" 3): neuro.perception.drops.DropFinder with the
vote's feature (fit.CardVoter: a colour pair x 2 rows of the icon's own card picture, two keys a block) and the check
(clip(card(B) + L(a (s - B)))) replaced; the fixed shapes, the CUDA graph on its own stream, the pick and the REST rule are
today's. Ported from the prototype tools/perc/card/carddrops.py.

A picture's border pixels mix with whatever lies beside them, which need not be the scene (another drop, a mob): they
count as the icon's pixels only where they read SEEN or the scene shows; the inside pixels always count.

ONE per process and window parity, as today's: `set_map(map_id, scene)` with the map's CardScene, whose `expected` ran
for the frame that is launched."""
from __future__ import annotations

from dataclasses import dataclass

from ..perception.drops import M, DropConfig, DropFinder
from ..perception.vote import PLAY_H, SW
from .fit import CardVoter
from .space import TOL


@dataclass
class CardDropConfig(DropConfig):
    tol: float = TOL
    NF: int = 32768             # blocks a frame (two keys each)
    NF2: int = 8192
    step: int = 8               # the feature's quantisation, levels


class CardDropFinder(DropFinder):
    def __init__(self, card, items=None, cfg: CardDropConfig | None = None, assets=None):
        self.card, self.cscene = card, None
        super().__init__(items, card.dev, cfg or CardDropConfig(), assets)
        torch = self.torch
        self.alpha = torch.zeros((len(self.poses), self.K, self.K, 1), device=self.dev)
        for i, p in enumerate(self.poses):
            h, w = p.pic.shape[:2]
            self.alpha[i, M:M + h, M:M + w, 0] = torch.from_numpy(p.pic[..., 3].copy()).to(self.dev).float() / 255.0
        self.col = self.col.float()
        self.inner = card.spread_boxes(self.op)                       # opaque with its 2 neighbours each way in the row
        self.s_un = torch.zeros((PLAY_H, SW, 3), device=self.dev)     # the graph's static inputs: CardScene's forms
        self.s_bgr = torch.zeros((PLAY_H, SW, 3), device=self.dev)
        self.s_T = torch.ones((PLAY_H, SW, 1), device=self.dev)

    def leave_maps(self):
        super().leave_maps()
        self.cscene = None

    def set_map(self, map_id: int, scene=None):
        super().set_map(map_id, scene)
        self.cscene = scene

    def _voter(self, poses, device):
        return CardVoter(poses, self.card, self.cfg.max_entries, step=self.cfg.step, fades=False)

    def _blocks(self) -> tuple:
        return (SW - self.card.p) // 2, 2 * self.cfg.NF

    def _features(self, expl):
        v = self.voter
        at, nfeat = self._first(v.pairs(~expl & self.s_ui).reshape(-1))
        y, x = at // self.W1, (at % self.W1) * 2 + self.card.p
        pix = (y * v.WW + x)[:, None].expand(-1, 2).reshape(-1)
        return v.keys(v.values(self.s_f, y, x).long()).reshape(-1), pix, (self.g_slot // 2) < nfeat, nfeat

    def _looked(self, g, Rc, Qc, x0, okb, cl):
        torch = self.torch
        q = self.card.lin(self.alpha[g] * (self.col[g] - self.s_bgr[Rc, Qc]) * self.s_T[Rc, Qc], x0 & 1)
        want = self.s_un[Rc, Qc] + q
        want = torch.cat([want[..., :1].clamp(0, 255), want[..., 1:]], -1)
        op = self.op[g] & okb
        seen = op & ((self.s_f[Rc, Qc].float() - want).abs().amax(dim=3) <= self.cfg.tol)
        return op & (self.inner[g] | seen | cl), seen

    def _more_inputs(self) -> tuple:
        s = self.cscene
        self.s_un.copy_(s.last_un)
        self.s_bgr.copy_(s.last_bgr)
        self.s_T.copy_(1 - s.last_A)
        return s.last_un, s.last_bgr, s.last_A
