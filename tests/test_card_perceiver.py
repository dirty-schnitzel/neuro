"""The whole perception on the card's picture (neuro/card/perceiver.py; PLAN-card-perception step 3) beside the host's on the
same native frames (tests/fixtures/perf_ant4, Ant Tunnel IV), put through the card's exact model with the game window on an
odd and on an even desktop column: the same camera, numbers, hotkeys and tag, nearly every mob, the trackers running.
Needs the scene build (not in git) and a GPU: skipped without."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

torch = pytest.importorskip("torch")
if not torch.cuda.is_available():
    pytest.skip("no GPU", allow_module_level=True)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "perf"))
import bench  # noqa: E402
from neuro.card import space  # noqa: E402
from neuro.card.drops import CardDropFinder  # noqa: E402
from neuro.card.perceiver import CardPerceiver, card_kit, cut  # noqa: E402
from neuro.scene import Scene  # noqa: E402

if not Scene.have(bench.ANT4) or not bench.FIXTURE.exists():
    pytest.skip(f"needs python -m neuro assets scene {bench.ANT4}", allow_module_level=True)


@pytest.fixture(scope="module")
def host():
    per, _, _, rig = bench.build(bench.ANT4)
    frames = [cv2.imread(str(p)) for p in bench.fixture_frames()[:40]]
    looks = []
    for i, f in enumerate(frames):
        obs = per.observe(f, i / 30)
        looks.append((obs, per.facts))
    return per, rig, frames, looks


def _raw(card, f):
    """The window's bytes as the card's frame holds them, cut out at its place."""
    d = np.full((1080, 1920, 3), 90, np.uint8)
    d[142:142 + 768, card.x0:card.x0 + 1366] = f[..., ::-1]
    return cut(space.yuyv(d), card.x0, 142)


@pytest.mark.parametrize("x0", [263, 276])
def test_the_cards_perception_is_the_hosts_on_the_same_frames(host, x0):
    per, rig, frames, looks = host
    card = space.Card(x0)
    dk = CardDropFinder(card)
    dk.warm()
    kit = card_kit(per.kit, card, dk)
    rig.locator.origin = None
    c = CardPerceiver(per.cfg, rig.self_tag, kit, card, lie_detector=rig.lie, locator=rig.locator)
    found = want = extra = 0
    for i, (f, (obs, g)) in enumerate(zip(frames, looks)):
        raw = _raw(card, f)
        o = c.observe(raw, i / 30, keys=[])
        h = c.facts
        assert o.scene_cam == obs.scene_cam, i
        assert (h.hp, h.mp, h.exp_points) == (g.hp, g.mp, g.exp_points), i
        assert set(h.slots) == set(g.slots)                  # (the cursor touches the pixel beside Ctrl on some frames: the
        wrong = {k: v for k, v in h.slots.items() if v != g.slots[k]}     # card mixes it in, the cell is refused)
        assert wrong in ({}, {"ctrl": None}), i
        assert h.lie[0] == g.lie[0]
        assert (h.tag is None) == (g.tag is None) and (g.tag is None or max(abs(h.tag[k] - g.tag[k]) for k in (0, 1)) <= 1), i
        used = set()
        for m in g.fit:
            j = next((j for j, q in enumerate(h.fit) if j not in used and q["type"] == m["type"]
                      and max(abs(q["feet"][0] - m["feet"][0]), abs(q["feet"][1] - m["feet"][1])) <= 2), None)
            want, found = want + 1, found + (j is not None)
            used.add(j)
        extra += len(h.fit) - len(used - {None})
    assert want > 100 and found >= 0.95 * want and extra <= 0.02 * want, (want, found, extra)
    assert c.shadow_error is None and c.mob_tracker is not None and c.ours is not None       # the trackers and the events ran
    assert c.parts["card"] > 0 and c.picture.shape == (768, 1366, 3)
    k = space.k_of(space.yuyv(np.pad(frames[-1][..., ::-1], ((142, 170), (x0, 554 - x0), (0, 0)), constant_values=90)), x0, 142)
    assert np.array_equal(c.K.cpu().numpy(), k)                                  # the bytes became K as space.k_of's


def test_a_map_without_a_scene_keeps_its_kit():
    from neuro.perception.perceiver import MapKit
    kit = MapKit(1, None, {})
    assert card_kit(kit, None) is kit
