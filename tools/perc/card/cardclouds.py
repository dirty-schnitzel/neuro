"""The weather clouds in the card's picture space: neuro.perception.clouds.Clouds with the near-white cloud colour and the
expected scene as the card shows them (a cloud's alpha is smooth along the row: its blend and the card's filter change
places, within the tolerance). The frame is not undone: the clouds are drawn into the EXPECTED picture in BGR and go
through the card with it, exactly; a mob under a cloud: its change times (1 - the cloud's alpha) (cardfit.CardFitter).
"""
from neuro.perception.clouds import Clouds
from neuro.scene import PLAY_H, W as SW


class CardClouds(Clouds):
    def __init__(self, dev, card, cfg=None):
        super().__init__(dev, cfg)
        self.card = card
        self.half_bgr = list(self.half)
        k = lambda s: s @ card.M + card.off + card.bias            # noqa: E731  (flat colour: no filter)
        self.col = k(self.col)
        self.half = [(k(s).half(), a) for (s, _), (_, a) in zip(self.sprites, self.half)]
        self.white = k(self.torch.full((1, 3), 253.0, device=dev))[0]
        self.cscene = None

    def update(self, f, E, valid, C, t):
        on = super().update(f, self.cscene.last_un, valid, C, t)
        return on

    def alpha_hat(self, f, E, valid):
        torch = self.torch
        den = self.white[0] - E[..., 0]
        a = (f[..., 0] - E[..., 0]) / den.clamp(min=1)
        uv = (f[..., 1:] - E[..., 1:] - a[..., None] * (self.white[1:] - E[..., 1:])).abs().amax(dim=2)
        expl = (f - E).abs().amax(dim=2) <= self.tol
        usable = valid & (((den >= 40) & (uv <= self.tol)) | expl) & (a > -0.05) & (a < 1.05)
        return torch.where(expl, torch.zeros_like(a), a).clamp(0, 1), usable

    def undo(self, f, amax=None):
        cs = self.cscene
        amax = self.cfg.cloud_thick if amax is None else amax
        half, self.half = self.half, self.half_bgr
        P, A = self.layer([(tr["k"], *self._screen(tr, self._C, self._t), tr["o"]) for tr in self.on])
        self.half = half
        P, A = P.float(), A.float()
        ek = cs.last_ek                                            # the tensor the Perceiver holds: filled in place
        cs.last_un = self.card.expected(cs.last_bgr * (1 - A) + P)
        ek.copy_(self.card.clip(cs.last_un))
        cs.last_A, cs.last_P = A, self.P.float()
        return f[:PLAY_H], A[..., 0] > amax

    def _screen(self, tr, C, t):
        self._C, self._t = C, t
        return super()._screen(tr, C, t)
