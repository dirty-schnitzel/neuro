"""The look for our pet (PLAN-utility step 5c): is it SAD? Under fullness 30 the client shows a standing pet in its `hungry` pose, until it is fed; while it
walks or jumps it looks as always. Nothing else on the screen tells its fullness.

THE CAT IS ONE MORE TYPE OF THE MAP'S MOB FIT, in a second fitter made of the map's own one (`give`: its class, scene and settings; the host's and the
card's alike): the map's mobs AND the pet. With every pose of the pet that `assets build` takes - with the sad one alone a walking cat is taken for a sad
one. One look every config Perception.pet_every_s uses it INSTEAD of the first (perceiver.py `_fit_mobs`); all others cost what they cost without a pet.
AFTER SUCH A LOOK (`PetLook.fit`) the pet is out of the list before anything reads it, and the first fitter holds the look as its own - the frame, the
pixels its mobs explained (the pet's not among them) -: the looks at lost tracks, the trackers' evidence and the drops ask that one.
OURS is the one whose feet are within `NEAR` of our name tag: another player's pet of the same kind stands by its own master. Without our tag there is no look.

FrameFacts `pet`: [[pose, dx, dy, ours], ...], the pets of our pet's kind on this look, their feet from our tag (its middle, its top); None: no look."""
import time

import numpy as np

from ..gamedata import ROOT, load_pets
from .vote import PLAY_H, SW

SAD = "hungry"
NEAR = (200, 110)               # px: 88 sad looks of 20261229_174959_card had the cat within 134 x 84 of our tag; it follows us when we walk off, and then it is not sad


def ids_of(name: str, assets=ROOT) -> tuple:
    """The client's ids of the pets of that name (it has two Huskies: either may be the one)."""
    return tuple(sorted(int(i) for i, p in load_pets(assets).items() if p["name"] == name))


def is_sad(seen) -> bool:
    """Does FrameFacts `pet` show ours sad?"""
    return any(ours and pose.startswith(SAD) for pose, _, _, ours in seen or ())


class PetLook:
    def __init__(self, base, map_id: int, ids: tuple, assets=ROOT):
        """`base`: the map's fitter."""
        t = time.perf_counter()
        self.ids = tuple(ids)
        self.fitter = type(base)(base.scene, map_id, assets, base.cfg, sorted({p.type for p in base.poses}), pets=self.ids)
        self.fitter.front_a = base.front_a              # (the same planes: once on the GPU)
        self.fitter.warm()
        self.build_s = time.perf_counter() - t

    def fit(self, base, me_s, *args, **kw) -> tuple:
        """`base.fit(*args, **kw)` with the pet among the types -> (the mobs, FrameFacts `pet`); `me_s`: our tag's (middle, top) on the screen."""
        fz = self.fitter
        found = fz.fit(*args, **kw)
        mobs = [m for m in found if m.type not in self.ids]
        base._last, base._cloud, base.taken = fz._last, fz._cloud, None
        base.ms = dict(fz.ms)
        if fz.taken is not None:
            P = max(base.KH, base.KW)
            base.taken = np.zeros((PLAY_H + 2 * P, SW + 2 * P), bool)
            for m, (fy, fx, px, _) in zip(found, fz._px):
                if m.type not in self.ids:
                    y, x = np.nonzero(px)
                    y, x = y + fy - fz.T + P, x + fx - fz.L + P
                    ok = (y >= 0) & (x >= 0) & (y < base.taken.shape[0]) & (x < base.taken.shape[1])
                    base.taken[y[ok], x[ok]] = True
        seen = []
        for m in found:
            if m.type in self.ids:
                dx, dy = int(round(m.feet[0] - me_s[0])), int(round(m.feet[1] - me_s[1]))
                seen.append([m.pose, dx, dy, abs(dx) <= NEAR[0] and abs(dy) <= NEAR[1]])
        return mobs, seen


def give(kit, prof, assets=ROOT, say=None) -> None:
    """The map's kit gets the look for this character's pet (`kit.pet`), or none: no `[pet]` with a name, no food on a key, no fit on this map. Made once for a
    map and a pet."""
    ids = ids_of(prof.pet.name, assets) if prof.feeds and kit.perceive else ()
    if not ids:
        kit.pet = None
    elif kit.pet is None or kit.pet.ids != ids:
        kit.pet = PetLook(kit.fitter, kit.map_id, ids, assets)
        if say is not None:
            say(f"the look for the pet {prof.pet.name}: {kit.pet.fitter.G - kit.fitter.G} poses beside the mobs' {kit.fitter.G}; built in {kit.pet.build_s:.2f} s")
