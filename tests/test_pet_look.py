"""The look for our pet (neuro/perception/pet.py; PLAN-utility step 5c): the pet as one more type of the map's mob fit, on one look every
`Perception.pet_every_s`; what it finds is taken out of the mobs before anything reads them, and the map's own fit goes on as if it had looked itself.
Frames: tests/fixtures/perf_ant4 (Ant Tunnel IV) with the client's own pictures of the cat drawn on them, as the host shows them and through the
card's exact model. Needs the scene build (not in git) and a GPU: skipped without."""
import dataclasses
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
from neuro import profile  # noqa: E402
from neuro.card import space  # noqa: E402
from neuro.card.perceiver import CardPerceiver, card_kit, cut  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.perception import pet as P  # noqa: E402
from neuro.perception.perceiver import Perceiver  # noqa: E402
from neuro.scene import Scene  # noqa: E402

if not Scene.have(bench.ANT4) or not bench.FIXTURE.exists():
    pytest.skip(f"needs python -m neuro assets scene {bench.ANT4}", allow_module_level=True)
KITTY, EVERY = 5000004, Config().perception.pet_every_s
HOST, CARD = "host", "card"


def character(name="Black Kitty"):
    p = profile.load("recorded/Beeperz-2026-12-22")
    return dataclasses.replace(p, pet=dataclasses.replace(p.pet, name=name), items=p.items + (profile.Item("Pet Food", "pagedown", "pet"),))


@pytest.fixture(scope="module", params=[HOST, CARD])
def rig(request):
    """(make() -> a fresh Perceiver, feed(a BGR frame) -> what `observe` takes, the frames, the kit with the pet's look)"""
    per, _, _, r = bench.build(bench.ANT4)
    frames = [cv2.imread(str(p)) for p in bench.fixture_frames()[:12]]
    if request.param == HOST:
        kit = dataclasses.replace(per.kit)
        P.give(kit, character())
        return lambda k=kit: Perceiver(per.cfg, r.self_tag, k, lie_detector=r.lie, locator=r.locator), lambda f: f, frames, kit
    card = space.Card(263)
    kit = card_kit(per.kit, card)
    P.give(kit, character())

    def raw(f):
        d = np.full((1080, 1920, 3), 90, np.uint8)
        d[142:142 + 768, card.x0:card.x0 + 1366] = f[..., ::-1]
        return cut(space.yuyv(d), card.x0, 142)
    return lambda k=kit: CardPerceiver(per.cfg, r.self_tag, k, card, lie_detector=r.lie, locator=r.locator), raw, frames, kit


def with_cat(kit, frame, tag, pose, dx=60, dy=0, facing="left"):
    """The cat drawn beside our name tag, as the client draws it."""
    p = next(p for p in kit.pet.fitter.poses if p.type == KITTY and p.pose == pose and p.facing == facing)
    x, y = int(tag[0] + tag[2] / 2) + dx, int(tag[1]) + dy
    out, (h, w) = frame.copy(), p.pic.shape[:2]
    a = p.pic[..., 3:].astype(np.float32) / 255
    at = (slice(y - p.oy, y - p.oy + h), slice(x - p.ox, x - p.ox + w))
    out[at] = np.round(out[at] * (1 - a) + p.pic[..., :3] * a).astype(np.uint8)
    return out, (x, y)


def tag_of(rig):
    make, feed, frames, _ = rig
    per = make()
    for i, f in enumerate(frames):
        per.observe(feed(f), i / 30, keys=[])
        if per.facts.tag is not None and per.facts.scene_cam is not None and per.facts.fit:
            return i, per.facts.tag
    pytest.skip("no frame with our tag and mobs")


@pytest.mark.parametrize("pose, sad", [("hungry_0", True), ("stand0_0", False), ("move_1", False)])
@pytest.mark.parametrize("facing", ["left", "right"])
def test_the_cat_beside_us_is_found_and_named_and_is_no_mob(rig, pose, sad, facing):
    make, feed, frames, kit = rig
    i, tag = tag_of(rig)
    f, feet = with_cat(kit, frames[i], tag, pose, facing=facing)
    plain, per = make(), make()
    per.pet_from = 0.0
    plain.observe(feed(f), 1.0, keys=[])
    per.observe(feed(f), 1.0, keys=[])
    (cat,) = per.facts.pet
    assert P.is_sad(per.facts.pet) is sad and cat[3] is True
    assert abs(cat[1] - 60) <= 1 and abs(cat[2]) <= 1 and cat[0].rsplit("_", 1)[0] == pose.rsplit("_", 1)[0]
    assert plain.facts.pet is None                                    # nobody asked: not looked for
    key = lambda ms: sorted((m["type"], m["pose"], *m["feet"]) for m in ms)                  # noqa: E731
    assert per.facts.fit and key(per.facts.fit) == key(plain.facts.fit)      # the mobs as without it, the cat none of them
    assert all(h["mob"] != KITTY for h in per.facts.fit_hints or ())
    assert [tr["id"] if isinstance(tr, dict) else tr for tr in per.facts.patches or []] == [tr for tr in plain.facts.patches or []]


def test_the_maps_own_fit_goes_on_as_if_it_had_looked_itself(rig):
    """What the trackers, the drops and the looks at lost tracks read off the fit of the tick."""
    make, feed, frames, kit = rig
    i, tag = tag_of(rig)
    f, _ = with_cat(kit, frames[i], tag, "hungry_0")
    got = {}
    for name, look_from in (("without", None), ("with", 0.0)):
        per = make()
        per.pet_from = look_from
        per.observe(feed(f), 1.0, keys=[])
        fz = per.fitter
        assert fz is kit.fitter                                       # (the drops, the evidence and the looks hold this one)
        got[name] = (fz.taken.copy(), fz._last[1], fz._last[0].cpu().numpy().copy(), fz._last[3].cpu().numpy().copy(), sorted(fz.ms))
    a, b = got["without"], got["with"]
    assert a[0].shape == b[0].shape and np.array_equal(a[0], b[0]) and a[0].any()
    assert a[1] == b[1] and np.array_equal(a[2], b[2]) and np.array_equal(a[3], b[3]) and a[4] == b[4]


def test_one_look_every_period_and_only_from_the_time_it_is_wanted(rig):
    make, feed, frames, _ = rig
    i, _ = tag_of(rig)
    per, at = make(), []
    per.pet_from = 1.0
    for k in range(int(30 * 3.2 * EVERY)):
        per.observe(feed(frames[i]), k / 30, keys=[])
        if per.facts.pet is not None:
            at.append(k / 30)
    assert at[0] == pytest.approx(1.0, abs=0.04) and len(at) == 3 and np.allclose(np.diff(at), EVERY, atol=0.04)
    per.pet_from = None
    for k in range(int(30 * 1.5 * EVERY)):
        per.observe(feed(frames[i]), 20 + k / 30, keys=[])
        assert per.facts.pet is None


def test_our_tag_not_read_the_look_waits_for_it(rig):
    make, feed, frames, kit = rig
    i, tag = tag_of(rig)
    f, _ = with_cat(kit, frames[i], tag, "hungry_0")
    per = make()
    per.observe(feed(f), 0.0, keys=[])                                # (the camera is known)
    per.pet_from = 0.0
    real, per._find_self = per.ourselves, None
    per.ourselves, tpl = None, per._read_self
    per._read_self = lambda *a, **k: (tpl(*a, **k)[0], None)
    per._wide_tag = lambda *a, **k: None
    per.observe(feed(f), 1.0, keys=[])
    assert per.facts.scene_cam is not None and per.facts.tag is None and per.facts.pet is None
    per._read_self, per.ourselves = tpl, real
    per.observe(feed(f), 1.04, keys=[])                               # ... and is not put off by a period
    assert P.is_sad(per.facts.pet)


def test_another_players_sad_cat_is_not_ours(rig):
    make, feed, frames, kit = rig
    i, tag = tag_of(rig)
    far = P.NEAR[0] + 60
    side = -1 if tag[0] > 700 else 1
    f, _ = with_cat(kit, frames[i], tag, "hungry_0", dx=side * far)
    per = make()
    per.pet_from = 0.0
    per.observe(feed(f), 1.0, keys=[])
    assert [c[3] for c in per.facts.pet] in ([False], []) and not P.is_sad(per.facts.pet)


def test_the_look_is_made_once_a_map_and_taken_away_with_the_pet(rig):
    _, _, _, kit = rig
    was = kit.pet
    P.give(kit, character())
    assert kit.pet is was and kit.pet.fitter is not kit.fitter
    try:
        P.give(kit, dataclasses.replace(character(), items=()))        # no food on a key: no look
        assert kit.pet is None
    finally:
        kit.pet = was
