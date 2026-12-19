"""neuro/card/drops.py (PLAN-card-perception step 2): the drop pass in the card's picture, on the synthetic fixture of
tests/test_drops.py (tests/fixtures/synth_drops) put through the card's exact model, the window on an odd and on an even
desktop column: against the fixture's truth, and every picture of the catalogue pasted alone."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs CUDA (the drop pass is a CUDA graph)")

from neuro.card import space  # noqa: E402
from neuro.card.scene import CardScene  # noqa: E402
from test_drops import FIX, meta  # noqa: E402, F401  (meta: the fixture; tools/loot on the path)
from test_scene import _world  # noqa: E402


@pytest.fixture(scope="module", params=[263, 276])
def finder(request):
    from neuro import gamedata
    if not (gamedata.ROOT / "items" / "items.npz").exists():
        pytest.skip("assets/mcw/items not built")
    from neuro.card.drops import CardDropFinder
    card = space.Card(request.param)
    cs = CardScene(_world()[0], card)                    # only `through` is used: the fixture has its own pictures
    cs.dev = card.dev
    fz = CardDropFinder(card)
    fz.warm()
    fz.cscene = cs
    return fz


def _run(meta, fz, seen, expected, frame_inputs):        # noqa: F811
    """frame name -> {"drops": the finder's}: `seen(frame)` what it is given, `expected(E, known)` -> what it compares with."""
    from lootlib import PLAY_H, SW
    masks, mf = np.load(FIX / "masks.npz"), np.load(FIX / "masks_fit.npz")
    out = {}
    T = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(fz.dev)           # noqa: E731
    for name, f in meta["frames"].items():
        img, exp, known, world, front = frame_inputs(FIX, name, f, True, {}, masks)
        x0, y0, x1, y1 = f["window"]
        taken = np.zeros((PLAY_H, SW), bool)
        taken[y0:y1, x0:x1] = np.unpackbits(mf[f"{name}_taken"])[:(y1 - y0) * (x1 - x0)].reshape(y1 - y0, x1 - x0)
        fz.set_map(f["map"], getattr(fz, "cscene", None))
        ek, kn = expected(T(exp), T(known))
        fz.launch(T(seen(img)), tuple(f["C"]), ek, kn, T(world), front={L: T(p) for L, p in front.items()})
        out[name] = {"drops": fz.fetch(taken, f.get("chars") or [])}
    return out


@pytest.fixture(scope="module")
def runs(meta, finder):                                  # noqa: F811
    from synth_find import frame_inputs
    return _run(meta, finder, lambda img: space.sim(img, finder.card.x0), finder.cscene.through, frame_inputs)


@pytest.fixture(scope="module")
def native(meta, finder):                                # noqa: F811
    """Today's finder on the same frames, not through the card."""
    from drop_eval import evaluate
    from neuro.perception.drops import DropFinder
    from synth_find import frame_inputs
    fz = DropFinder(items=finder.items)
    return evaluate(meta, _run(meta, fz, lambda img: img, lambda e, k: (e, k), frame_inputs), finder.items)


def test_the_fixtures_drops_through_the_card(meta, runs, native, finder):        # noqa: F811
    from drop_eval import evaluate
    ev = evaluate(meta, runs, finder.items)
    assert not [k for k in ev["false"] if k[1] == "rest"], ev["falses"]
    assert not ev["wrong"]
    assert set(ev["pos"]) == {(0, 0)}
    for n, f in meta["frames"].items():
        if f["case"] == "free":
            assert runs[n]["drops"] == [], n
    n, none = (sum(c[k] for c in ev["recall"].values()) for k in ("n", "none"))
    n0, none0 = (sum(c[k] for c in native["recall"].values()) for k in ("n", "none"))
    assert n == n0 and n - none >= 0.965 * (n0 - none0), (n, none, none0, ev["misses"])      # the plan's gate: of today's


# thin pictures with fewer than 16 features the vote can use (the settings are the prototype's: PLAN-card-perception, step 2)
NOT_FOUND = {1002213: "Blossom Antennae", 1002214: "Moonlight Antennae", 1302000: "Sword", 1402006: "Lionheart",
             1452001: "Composite Bow", 2070002: "Mokbi Throwing Stars"}


def test_every_catalogue_picture_is_found_alone_but_six_thin_ones(finder):
    """As natively: each picture alone, 48 a frame, on a plain known scene, its bottom on a foothold."""
    from neuro.perception.drops import Footholds, PLAY_H, SW
    fz, dev = finder, finder.dev
    bg = np.array([23, 41, 67], np.uint8)
    rows = {str(r): {"x1": 0, "y1": 100 + 116 * r, "x2": SW, "y2": 100 + 116 * r, "layerId": 1} for r in range(6)}
    fz.map = SimpleNamespace(fh=Footholds({"footholds": rows}), slot_of={}, planes=None, x0=0, y0=0)
    exp = torch.from_numpy(np.broadcast_to(bg, (PLAY_H, SW, 3)).astype(np.float32).copy()).to(dev)
    known = torch.ones((PLAY_H, SW), dtype=torch.bool, device=dev)
    missed, n = [], len(fz.poses)
    for s in range(0, n, 48):
        img = np.broadcast_to(bg, (768, SW, 3)).copy()
        want = {}
        for k, gi in enumerate(range(s, min(n, s + 48))):
            p = fz.poses[gi].pic
            h, w = p.shape[:2]
            fx, fy = 85 + 170 * (k % 8) + (k & 1), 100 + 116 * (k // 8)          # both parities of the picture's column
            x, y = fx - w // 2, fy - h
            a = p[..., 3:4].astype(np.float64) / 255
            img[y:y + h, x:x + w] = np.floor(img[y:y + h, x:x + w] * (1 - a) + p[..., :3] * a + 0.5).astype(np.uint8)
            want[(x, y, w, h)] = fz.meta[gi]
        ek, kn = fz.cscene.through(exp, known)
        fz.launch(torch.from_numpy(space.sim(img, fz.card.x0)).to(dev), (0, 0), ek, kn, known)
        got = {tuple(d["box"]): ((d["item"], d["f"]), d["kind"]) for d in fz.fetch()}
        missed += [(m, box) for box, m in want.items() if got.get(box) != (m, "rest")]
    assert {m[0] for m, _ in missed} <= set(NOT_FOUND), f"{len(missed)} of {n} not found REST alone: {missed[:10]}"
