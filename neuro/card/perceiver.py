"""Frame -> Observation on the capture card's picture (PLAN-card-perception "Design"; step 3): neuro.perception.perceiver's
Perceiver with the card's parts in its hooks. The facts, the memory, the trackers, the events and every rule are today's.

    kit = card_kit(kit, card)                       the map's kit (runtime/runner._load_map) with the card's scene, fit, drops
    per = CardPerceiver(cfg, self_tag, kit, card, lie_detector=..., locator=...)
    per.observe(raw, t, keys=...)                   raw = the game window's bytes of the card's frame (`cut`), or K itself

THE FRAME (`observe`): the window's raw YUY2 goes to the GPU and becomes K there (space.py: Y, U, V of every pixel). Three
things come back for the CPU readers, in pinned memory, in one wait:
  - the BGR picture made back from K (the sharpening undone, each colour sample repeated over its two pixels: an
    interpolation misreads MP): today's readers of the HUD's numbers, our tag, the minimap, the HP meters' bands
  - the name tags' light letters, read on K (readers.glyphs)
  - the hotkey bar's part of K (readers.CardSlots)
`frame_u8` is that BGR picture on the GPU for the Lie Detector's look and our tag's whole-screen look; from `_track` on -
the scene camera, the movers, the clouds, D, the fit, the drops, the trackers' evidence - it is K itself (scene.py, fit.py,
drops.py, clouds.py). What a part costs: `parts["card"]` = the bytes to K, back and ready.

The window's column on the desktop matters only by its parity (which columns carry the colour samples): a window dragged to
the other parity needs its own Card, kit and Perceiver (live.py)."""
from __future__ import annotations

import time
from dataclasses import replace

import numpy as np

from ..perception.perceiver import MapKit, Perceiver
from ..perception.tags import find_tags
from . import space
from .readers import CardMeters, CardSlots, glyphs

BAR = (930, 588, 1090, 708)                             # the hotkey bar's part of the window (x0, y0, x1, y1)


def cut(frame, x0: int, y0: int) -> np.ndarray:
    """The game window at desktop (x0, y0) out of a raw card frame (H, W, 2) -> (768, 1368, 2): whole pixel pairs, from
    the even column at or left of x0."""
    e = x0 & ~1
    return np.ascontiguousarray(frame[y0:y0 + space.H, e:e + space.W + 2])


def card_kit(kit: MapKit, card, drops=None, assets=None) -> MapKit:
    """The map's kit for the card: its scene, fit and drop pass in the card's picture. `drops`: the process' one
    CardDropFinder of this parity (None: the kit's own pass is left out). A map without a clean scene stays as it is."""
    if not kit.perceive:
        return kit
    from ..gamedata import ROOT
    from .fit import CardFitter
    from .scene import CardScene
    cs = CardScene(kit.scene, card)
    return replace(kit, scene=cs, fitter=CardFitter(cs, kit.map_id, assets or ROOT), drops=drops, pet=None)


class _Bar:
    """The Perceiver's hotkey reader on this tick's bar of K (today's reader takes the BGR frame: not looked at)."""

    def __init__(self, per, slots: CardSlots):
        self.per, self.slots = per, slots

    def update(self, frame) -> None:
        self.slots.update(self.per.bar, *BAR[:2], t=self.per.last_t)

    def facts(self) -> dict:
        return self.slots.facts()


class CardPerceiver(Perceiver):
    def __init__(self, cfg, self_template, kit, card, lie_detector=None, locator=None):
        self.card = card
        super().__init__(cfg, self_template, kit, lie_detector=lie_detector, locator=locator)
        if self.dev is None:
            raise RuntimeError("the card's perception needs the GPU (torch with CUDA)")
        self.K = self._bgr = None                       # this tick's card picture and the BGR made back, on the GPU
        self.bar = self.light = None                    # its hotkey bar, the tags' light letters, on the CPU
        pin = lambda *s: self.torch.zeros(s, dtype=self.torch.uint8).pin_memory()          # noqa: E731
        x0, y0, x1, y1 = BAR
        self._pin = (pin(space.H, space.W, 3), pin(space.H, space.W), pin(y1 - y0, x1 - x0, 3))

    # ---- the card's own parts
    def _new_slots(self):
        return _Bar(self, CardSlots(self.card))

    def _new_camera(self, kit):
        from ..scene import SceneCamera
        p = self.cfg.perception
        return SceneCamera(kit.scene, tol=space.TOL, reach=p.scene_reach, sure=p.scene_sure)

    def _new_movers(self, kit):
        from .scene import CardMovers
        return CardMovers(kit.scene, self.cfg.perception)

    def _new_clouds(self, kit):
        from .clouds import CardClouds
        return CardClouds(kit.scene, self.cfg.perception)

    def _new_meters(self, kit):
        return CardMeters(kit.mobs, self.cfg.perception.meter_tol, self.cfg.perception.meter_tie)

    def _upload(self, frame):
        return self._bgr

    def _find_tags(self, frame, minimap) -> list:
        return find_tags(frame, None, minimap, text=self.light)

    # ---- the frame
    def _to_k(self, frame):
        """(768, 1368, 2) raw bytes (`cut`) or K (768, 1366, 3), array or tensor -> K on the GPU."""
        torch = self.torch
        if torch.is_tensor(frame):
            return frame.to(self.dev)
        w = torch.from_numpy(np.ascontiguousarray(frame)).to(self.dev)
        if w.shape[2] == 3:
            return w
        uv = w[..., 1].reshape(w.shape[0], -1, 2).repeat_interleave(2, 1)                  # U on the even, V on the odd
        p = self.card.p
        return torch.cat([w[..., :1], uv], 2)[:, p:p + space.W].contiguous()

    def observe(self, frame, t: float, cursor=None, keys=None):
        a = time.perf_counter()
        for fut in self._pending:                       # (a tick that raised: its readers still read the last buffers)
            fut.exception()
        k = self.K = self._to_k(frame)
        self._bgr = self.card.to_bgr_gpu(k)
        x0, y0, x1, y1 = BAR
        for d, src in zip(self._pin, (self._bgr, glyphs(k), k[y0:y1, x0:x1])):
            d.copy_(src, non_blocking=True)
        self.torch.cuda.synchronize()
        bgr, self.light, self.bar = (p.numpy() for p in self._pin)
        ms = round(1000 * (time.perf_counter() - a), 1)
        obs = super().observe(bgr, t, cursor, keys)
        self.parts["card"] = ms
        return obs

    def _track(self, frame, obs, me, tags):
        self.frame_u8 = self.K                          # the scene parts look at the card's own picture
        try:
            super()._track(frame, obs, me, tags)
        finally:
            self.frame_u8 = self._bgr

    @property
    def picture(self) -> np.ndarray:
        """This tick's BGR picture made back from the card's (the buffer is the next tick's too: copy to keep)."""
        return self._pin[0].numpy()
