"""Today's Perceiver on the card's picture: the scene parts (camera, D, fit, drops, clouds, the tracker's evidence) in the
card's picture space - neuro/card/ since PLAN-card-perception's step 2 - and the readers of drawn text (cardreaders.py,
still the prototype's: step 3 ports them and this file) on a BGR picture made back from it. The trackers, the brain's
facts and every rule are today's code.

    per = build(map_id, x0, self_tag)        a CardPerceiver
    per.observe(K, t)                        K = the card picture of the game window (footage.frames / Card.sim)
"""
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT, ROOT / "tools" / "perc", ROOT / "tools" / "perc" / "replay", Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import cardreaders  # noqa: E402
from neuro.card.clouds import CardClouds  # noqa: E402
from neuro.card.drops import CardDropConfig, CardDropFinder  # noqa: E402
from neuro.card.fit import CardFitConfig, CardFitter  # noqa: E402, F401
from neuro.card.scene import CardMovers, CardScene  # noqa: E402
from neuro.card.space import TOL, Card  # noqa: E402
from neuro.perception import perceiver  # noqa: E402
from neuro.perception.perceiver import Perceiver  # noqa: E402

_drops = {}


class CardPerceiver(Perceiver):
    def observe(self, K, t, cursor=None):
        """K: the card picture (768, 1366, 3) uint8, or the raw YUY2 window (768, 1368, 2) from the even column."""
        torch, p = self.torch, self.card.p
        t0 = time.perf_counter()
        if not torch.is_tensor(K) and K.shape[2] == 2:
            w = torch.from_numpy(K).to(self.dev)                # Y on every pixel, U on the even and V on the odd ones
            uv = w[..., 1].reshape(w.shape[0], -1, 2).repeat_interleave(2, 1)
            self.K = torch.cat([w[..., :1], uv], 2)[:, p:p + 1366].contiguous()
        else:
            self.K = torch.from_numpy(np.ascontiguousarray(K)).to(self.dev) if not torch.is_tensor(K) else K
        # back for the CPU readers, through pinned memory: the BGR picture, the tags' glyph mask; the hotkey bar of K
        if getattr(self, "_pin", None) is None:
            self._pin = (torch.zeros((768, 1366, 3), dtype=torch.uint8).pin_memory(),
                         torch.zeros((768, 1366), dtype=torch.uint8).pin_memory(),
                         torch.zeros((120, 160, 3), dtype=torch.uint8).pin_memory())
        k = self.K
        glyph = (k[..., 0] > 195) & ((k[..., 1:].short() - 127).abs().amax(2) < 16)
        for d, src in zip(self._pin, (self.card.to_bgr_gpu(k), glyph.to(torch.uint8), k[588:708, 930:1090])):
            d.copy_(src, non_blocking=True)
        torch.cuda.synchronize()
        bgr, cardreaders.GLYPH, self.bar = self._pin[0].numpy(), self._pin[1].numpy(), self._pin[2].numpy()
        ms = round(1000 * (time.perf_counter() - t0), 1)
        obs = super().observe(bgr, t, cursor)
        self.parts["card"] = ms
        return obs

    def _read_hud(self, frame, cursor):
        hp, mp, pts, slots, _ = super()._read_hud(frame, cursor)
        self.cslots.update(self.bar, 930, 588)
        return hp, mp, pts, slots, self.cslots.facts()

    def _track(self, frame, obs, me, tags):
        keep, self.frame_u8 = self.frame_u8, self.K             # the scene parts look at the card's own picture
        try:
            super()._track(frame, obs, me, tags)
        finally:
            self.frame_u8 = keep


def build(map_id: int, x0: int = 263, self_tag=None, tol: float = TOL, drops: bool = True, types=None):
    import run as replay
    from neuro.gamedata import ROOT as MCW
    per = replay.bench_module().build(map_id, self_tag=self_tag)[0]
    card = per_card = Card(x0)
    cs = CardScene(per.scene_cam.scene, card)
    per.__class__ = CardPerceiver
    per.card = per_card
    per.scene_cam.scene, per.scene_cam.tol = cs, tol
    fz = CardFitter(cs, map_id, MCW, CardFitConfig(tol=tol), types)
    per.fitter = per.kit.fitter = fz
    if per.evidence is not None:
        per.evidence.__init__(fz, tol)
    if per.drops is not None:
        if drops:
            if x0 & 1 not in _drops:
                _drops[x0 & 1] = CardDropFinder(card, cfg=CardDropConfig(tol=tol))
            per.drops = per.kit.drops = _drops[x0 & 1]
            per.drops.set_map(map_id, cs)
        else:
            per.drops = None
    if per.clouds is not None:
        per.clouds = CardClouds(cs, per.cfg.perception)
    if per.movers is not None:
        per.movers = CardMovers(cs, per.cfg.perception)
    per.cscene = cs
    per.slot_reader = None
    per.cslots = cardreaders.CardSlots(card, tol)
    if per.meters is not None:
        per.meters = cardreaders.CardMeters(per.kit.mobs, per.cfg.perception.meter_tol, per.cfg.perception.meter_tie)
    perceiver.find_tags = cardreaders.find_tags
    return per
