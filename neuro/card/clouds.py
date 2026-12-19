"""The weather clouds in the card's picture (PLAN-card-perception "Design" 4): neuro.perception.clouds.Clouds with the
near-white cloud colour and the expected scene as the card shows them. A cloud is smooth along the row, so its blend and
the card's filter change places within the tolerance: the clouds are FOUND and FOLLOWED on the card's colours by today's
code. They are not undone on the frame (`clear`): the layer is drawn into the expected picture in BGR and goes through
the card with it, exactly; a mob under a cloud changes the picture by (1 - the cloud's alpha) of its own change
(fit.CardFitter, drops.CardDropFinder read CardScene.last_A). Ported from the prototype tools/perc/card/cardclouds.py;
the tolerance of the follower's checks is today's `scene_tol`, as there."""
from __future__ import annotations

from ..perception.clouds import Clouds
from ..scene import PLAY_H


class CardClouds(Clouds):
    def __init__(self, scene, cfg=None, **kw):
        """`scene`: the map's CardScene (its tick's expected picture is read and redrawn)."""
        super().__init__(scene.dev, cfg, **kw)
        self.scene, self.card = scene, scene.card
        self.half_bgr = self.half
        c = self.card
        shown = lambda s: s @ c.M + c.off + c.bias                 # noqa: E731  (a flat colour: the filter does nothing)
        self.col = shown(self.col)
        self.half = [(shown(s).half(), a) for (s, _), (_, a) in zip(self.sprites, self.half)]
        self.white = shown(self.torch.full((1, 3), 253.0, device=self.dev))[0]

    def update(self, f, E, valid, C, t: float) -> list:
        """Clouds.update on this tick's expected picture before its brightness is clipped (the scene's, not `E`: a blend
        over a clipped pixel starts from what the card computed)."""
        self._at = ((int(C[0]), int(C[1])), t)
        return super().update(f, self.scene.last_un, valid, C, t)

    def alpha_hat(self, f, E, valid):
        """The thickness from the brightness; a cloud only where the colour agrees with it."""
        torch = self.torch
        den = self.white[0] - E[..., 0]
        a = (f[..., 0] - E[..., 0]) / den.clamp(min=1)
        uv = (f[..., 1:] - E[..., 1:] - a[..., None] * (self.white[1:] - E[..., 1:])).abs().amax(dim=2)
        expl = (f - E).abs().amax(dim=2) <= self.tol
        usable = valid & (((den >= 40) & (uv <= self.tol)) | expl) & (a > -0.05) & (a < 1.05)
        return torch.where(expl, torch.zeros_like(a), a).clamp(0, 1), usable

    def clear(self, frame, ek):
        P, A = self.layer([(tr["k"], *self._screen(tr, *self._at), tr["o"]) for tr in self.on], self.half_bgr)
        A = A.float()
        thick = A[..., 0] > self.cfg.cloud_thick
        return frame[:PLAY_H], (self.scene.clouded(P.float(), A, self.P.float()), ek[1] & ~thick), thick

    def undo(self, f, amax: float | None = None):
        raise NotImplementedError("the card's frame is not undone: `clear` draws the clouds into the expected picture")
