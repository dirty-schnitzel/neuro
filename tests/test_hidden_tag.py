"""The Perceiver with our name tag hidden (PLAN-tracker "The hidden name tag"), on real native frames (tests/fixtures/perf_ant4, Ant Tunnel IV):
scenery put in front of our tag as the game would draw it - the frame shows it, the scene model knows its layer. Needs the scene build and a GPU."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from neuro.perception import hud
from neuro.perception.selfpos import find_self

ROOT = Path(__file__).resolve().parents[1]


def test_our_tag_in_the_minimized_chats_rectangle_is_read():
    """The Swamp's ground floor and every fall end there (y 630-700): it is game world while the chat is minimized."""
    tpl = np.load(ROOT / "assets" / "self_tag_gray.npy")
    f = cv2.resize(np.random.default_rng(1).integers(60, 150, (77, 137, 3), dtype=np.uint8), (1366, 768), interpolation=cv2.INTER_NEAREST)
    f[650:650 + tpl.shape[0], 500:500 + tpl.shape[1]] = tpl[..., None]
    near = (500 + tpl.shape[1] / 2, 640)
    assert find_self(f, tpl, near=near) is None                          # the whole-screen look keeps leaving the chat's text out
    assert find_self(f, tpl, near=near, chat=True)[:2] == (500, 650)
    m = hud.ui_mask((768, 1366), None, chat=True)
    assert m[650, 500] == 1 and m[720, 500] == 0 and m[650, 1000] == 0 and hud.ui_mask((768, 1366))[650, 500] == 0


@pytest.fixture(scope="module")
def rig():
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("no GPU")
    sys.path.insert(0, str(ROOT / "tools" / "perf"))
    import bench
    from neuro.scene import Scene
    if not Scene.have(bench.ANT4) or not bench.FIXTURE.exists():
        pytest.skip(f"needs python -m neuro assets scene {bench.ANT4}")
    per = bench.build(bench.ANT4)[0]
    return per, [cv2.imread(str(p)) for p in bench.fixture_frames()[:60]]


def test_a_hidden_tag_keeps_our_place_and_costs_no_whole_screen_look(rig):
    per, frames = rig
    looks = []
    for i, f in enumerate(frames):                                        # the truth, and what we look like
        o = per.observe(f, i / 30, keys=[])
        looks.append((per.facts.tag, o.me_map, per.facts.scene_cam))
    good = [i for i, (t, m, c) in enumerate(looks) if t is not None and c is not None]
    assert len(good) > 40 and per.ourselves.law.n > 5
    sc, wide, how, off = per.scene_cam.scene, 0, [], []
    was = {L: a.clone() for L, a in sc.layers.items()}
    try:
        for i, f in enumerate(frames):                                    # again, the tag's right two thirds behind a front object
            t, m, C = looks[i]
            if t is None or C is None:
                continue
            g = f.copy()
            exp = sc.expected(C)[0].round().clamp(0, 255).byte().cpu().numpy()
            x0, y0, x1, y1 = t[0] + 20, t[1] - 8, t[0] + t[2] + 12, min(700, t[1] + 26)
            g[y0:y1, x0:x1] = exp[y0:y1, x0:x1]
            for a in sc.layers.values():
                a[y0 + C[1] - sc.y0:y1 + C[1] - sc.y0, x0 + C[0] - sc.x0:x1 + C[0] - sc.x0] = 255
            o = per.observe(g, 10 + i / 30, keys=[])
            for L, a in was.items():
                sc.layers[L].copy_(a)
            p = per.facts
            assert p.tag is None
            wide += p.tag_look == "wide"
            how.append(p.tag_part and p.tag_part[5])
            if p.tag_part is not None:
                off.append(max(abs(o.me_map[0] - m[0]), abs(o.me_map[1] - m[1])))
                assert o.me is not None and per.us.seen and per.us.tag.src == "part"
    finally:
        for L, a in was.items():
            sc.layers[L].copy_(a)
    assert len(off) >= 0.9 * len(how) and max(off) <= 3, (how, off)
    assert wide <= 1                                                       # (the first look of the second pass: a new time)


def _bare():
    from neuro.config import Config
    from neuro.perception.perceiver import Perceiver
    return Perceiver(Config(), np.load(ROOT / "assets" / "self_tag_gray.npy"))


def test_when_the_whole_screen_is_looked_over():
    per = _bare()
    per.wide_next_t, per.wide_t = 5.2, 4.95                               # (looked over at 4.95, as every 0.25 s)
    assert not per._wide_due(5.0) and per._wide_due(5.2)                  # no map: as before
    per.ourselves = object()
    for src, t, due in (("tag", 5.3, False), ("part", 5.3, False),        # known on the last look: never
                        ("dot", 5.3, False), ("dot", 5.96, True),         # around the minimap's dot: once a second
                        ("tag", 5.6, True)):                              # not known for a while: every 0.25 s
        per.me_src, per.me_t = src, 5.27 if t < 5.5 else 5.93 if src == "dot" else 5.27
        assert per._wide_due(t) == due, (src, t)


def test_the_near_look_is_narrow_only_while_the_last_look_knew_our_place():
    per = _bare()
    r, s = per.cfg.hidden.near_look
    per.me_near = (500.0, 400.0)
    for own, src, me_t, last, t, want in ((None, "tag", 5.0, 5.0, 5.03, 220),            # no map: as before
                                          (object(), None, -1e9, 5.0, 5.03, 220),
                                          (object(), "tag", 5.0, 5.0, 5.03, r), (object(), "part", 5.0, 5.0, 5.03, r),
                                          (object(), "dot", 5.0, 5.0, 5.03, 220),        # the minimap's place: 45 px off or more
                                          (object(), "tag", 5.0, 5.03, 5.06, 220),       # missed on the last look
                                          (object(), "tag", 5.0, 5.0, 5.0 + s + 0.01, 220), (object(), "tag", 5.0, 5.0, 4.0, 220)):
        per.ourselves, per.me_src, per.me_t, per.last_t = own, src, me_t, last
        assert per._near_radius(t) == want, (src, me_t, last, t)


def test_a_tag_out_of_the_narrow_looks_reach_is_read_on_the_next_look():
    per = _bare()
    per.ourselves = object()
    f = cv2.resize(np.random.default_rng(1).integers(60, 150, (77, 137, 3), dtype=np.uint8), (1366, 768), interpolation=cv2.INTER_NEAREST)
    h, w = per.tpl.shape

    def look(x, t):
        g = f.copy()
        g[400:400 + h, x:x + w] = per.tpl[..., None]
        per.observe(g, t)
        return per.facts.tag and per.facts.tag[:2]
    per.me_near = (520.0, 400.0)
    assert look(500, 1.0) == (500, 400) and per.me_src == "tag"
    assert look(530, 1.033) == (530, 400)                                  # 30 px in a look: faster than we ever move
    assert look(680, 1.066) is None                                        # 150 px: a teleport
    assert look(680, 1.1) == (680, 400)


def test_an_error_in_it_ends_it_not_the_hunt(capsys):
    per = _bare()
    per.ourselves = object()
    assert per._own(lambda: 1 / 0) is None and per.ourselves is None
    assert "ZeroDivisionError" in capsys.readouterr().err
    assert per._own(lambda a, b=0: a + b, 2, b=3) == 5


def test_nothing_of_us_seen_the_next_look_goes_to_the_minimaps_place(rig):
    per, frames = rig
    o = [per.observe(f, 20 + i / 30, keys=[]) for i, f in enumerate(frames[:5])][-1]
    assert o.me is not None and per.me_src == "tag"
    f, C = frames[5].copy(), o.scene_cam
    x, y = (int(v) for v in o.me)
    exp = per.scene_cam.scene.expected(C)[0].round().clamp(0, 255).byte().cpu().numpy()
    y0, y1, x0, x1 = max(0, y - 130), min(700, y + 60), x - 90, x + 90
    f[y0:y1, x0:x1] = exp[y0:y1, x0:x1]                                    # we are gone from the picture
    o = per.observe(f, 20 + 5 / 30, keys=[])
    assert o.me is None and per.facts.tag_part is None and per.me_src == "dot" and per.facts.tag_look == "near"
    assert abs(per.me_near[0] - x) <= 40 and abs(per.me_near[1] - y) <= 60
    o = per.observe(frames[5], 20 + 6 / 30, keys=[])
    assert per.facts.tag is not None and per.me_src == "tag"


def test_the_next_perceiver_knows_what_we_look_like(rig):
    from neuro.config import Config
    from neuro.perception.perceiver import Perceiver
    per, _ = rig
    cfg, tag = Config(), per.tpl.copy()
    tag[0, 0] ^= 1                                                         # (nobody else's in this process)
    a, b = (Perceiver(cfg, tag, per.kit, locator=per.locator) for _ in range(2))
    assert a.ourselves is not b.ourselves and a.ourselves.pictures is b.ourselves.pictures
    cfg.hidden.keep = False
    assert Perceiver(cfg, tag, per.kit, locator=per.locator).ourselves.pictures is not a.ourselves.pictures
    cfg.hidden.keep = True
    a._own(lambda: 1 / 0)                                                  # an error in it: the next one starts from nothing
    assert Perceiver(cfg, tag, per.kit, locator=per.locator).ourselves.pictures is not b.ourselves.pictures
    assert per.ourselves.pictures is not b.ourselves.pictures and not per.cfg.hidden.keep       # a replay's
