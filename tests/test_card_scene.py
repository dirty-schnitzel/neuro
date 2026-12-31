"""neuro/card/scene.py + clouds.py (PLAN-card-perception step 2): the expected scene, the camera, the moving backgrounds
and the weather clouds in the card's picture - on small made-up maps (tests/test_scene.py's) put through the card's exact
model (space.sim), with the game window on an odd and on an even desktop column."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")
from neuro import scene as sc  # noqa: E402
from neuro.card import space  # noqa: E402
from neuro.card.scene import CardMovers, CardScene  # noqa: E402
from neuro.config import Perception  # noqa: E402
from test_scene import _back, _frame, _mover_frames, _mover_world, _world  # noqa: E402

X0 = [263, 276]                                          # the two parities (P1's two places)


def _soft(s):
    """`s` with its tiles' noise at 30 % contrast: a single-pixel noise at full contrast clips the card's brightness on
    most pixels, which no scenery does."""
    c = s.canvas
    c[..., :3] = torch.where(c[..., 3:] > 0, 90 + (c[..., :3].float() - 128) * 0.3, c[..., :3].float()).to(torch.uint8)
    s._marks.clear()
    return s


def _card(s, x0):
    return CardScene(s, space.Card(x0, "cpu"))


@pytest.mark.parametrize("x0", X0)
def test_the_expected_scene_is_what_the_card_shows_of_it(x0):
    s = _soft(_world()[0])
    cs = _card(s, x0)
    C = (37, 61)
    ek, known = cs.expected(C, w=640, h=420)
    k = space.sim(_frame(s, C, clutter=0), x0)
    assert known.all()
    d = (torch.from_numpy(k).float() - ek).abs().amax(2)[:, 2:-2]                # (the columns beside the window: not ours)
    assert float((d <= space.TOL).float().mean()) == 1.0, float(d.max())
    assert float(ek[..., 0].min()) >= 0 and float(ek[..., 0].max()) <= 255       # clipped as the card clips


def test_a_pixel_is_known_only_when_the_two_beside_it_are():
    s, canvas, _ = _world(backs=[_back(type=4, known=0)])                        # known = the opaque tiles only
    _, k0 = s.expected((0, 0), w=400, h=300)
    _, k = _card(s, 263).expected((0, 0), w=400, h=300)
    k0, k = k0.numpy(), k.numpy()
    want = k0.copy()
    for d in (1, 2):
        want[:, d:] &= k0[:, :-d]
        want[:, :-d] &= k0[:, d:]
    assert (k == want).all() and 0 < k.sum() < k0.sum()


@pytest.mark.parametrize("x0", X0)
def test_the_camera_is_found_to_the_pixel_in_the_cards_picture(x0):
    s = _soft(_world()[0])
    cs = _card(s, x0)
    for C, guess in (((37, 61), (30, 66)), ((120, 200), (131, 190)), ((0, 0), (-12, 12)), ((36, 61), (37, 61))):
        k = torch.from_numpy(space.sim(_frame(s, C), x0))
        got, share, n = cs.register(k, guess, radius=12, h=420)
        assert got == C and share > 0.6 and n > 200
    cam = sc.SceneCamera(cs, tol=space.TOL, h=420)
    for i in range(6):                                                           # followed, odd and even steps
        C = (40 + 7 * i, 60 + 3 * i)
        assert cam.update(torch.from_numpy(space.sim(_frame(s, C), x0)), seed=(35, 66) if i == 0 else None) == C
    assert cs.locate(torch.from_numpy(space.sim(_frame(s, (150, 150)), x0)), (20, 20), h=420) is None    # lost: none


def test_the_host_scene_is_untouched_by_the_cards():
    """Both can hold the same map: the card's landmarks and state are its own."""
    s = _soft(_world()[0])
    cs = _card(s, 263)
    f = _frame(s, (37, 61))
    a = s.register(f, (30, 66), h=420)
    cs.register(torch.from_numpy(space.sim(f, 263)), (30, 66), h=420)
    cs.expected((37, 61), w=640, h=420)
    assert s.register(f, (30, 66), h=420) == a and cs._marks is not s._marks


@pytest.mark.parametrize("x0", X0)
def test_a_moving_background_is_found_and_followed_through_the_card(x0):
    s = _soft(_mover_world())
    pic = s.backs[1][1]
    pic[..., :3] = 90 + (pic[..., :3] - 128) * 0.3                               # (its texture softened like the tiles)
    s.groups = {f: s._compose(f) for f in (0, 1)}
    cs = _card(s, x0)
    fol = CardMovers(cs, Perception(mover_samples=1500))
    for k, (t, C, X, f) in enumerate(_mover_frames(s, 123.0, -30.0, (20, 10), 40)):
        got = fol.update(torch.from_numpy(space.sim(f.numpy(), x0)), C, t)[1]
        assert fol.found[0] and abs(((got - X + 150) % 300) - 150) <= 0.5, (k, got, X)
    assert fol.fulls == 1


# ------------------------------------------------------------------------------------------------ the weather clouds
@pytest.mark.parametrize("x0", X0)
def test_a_cloud_is_followed_and_drawn_into_the_expected_picture(x0):
    if not (sc.ROOT / "clouds" / "clouds.json").exists():
        pytest.skip("needs python -m neuro assets scene (assets/scene/clouds)")
    from neuro.card.clouds import CardClouds
    from test_clouds import _frame as _clouded, _scene as _blocks
    E, valid = _blocks()
    cs = _card(_world()[0], x0)
    cl = CardClouds(cs, Perception())
    C, v, o, k = (100, 50), 30.0, 0.72, 3
    for n in range(20):
        t = n / 60
        x = int(round(400 + v * t))
        K = torch.from_numpy(space.sim(_clouded(cl, E, [(k, x, 200, o)]).numpy(), x0))
        ek = cs.through(E, valid)
        on = cl.update(K, ek[0], ek[1], C, t)
        assert len(on) == 1 and on[0]["k"] == k and abs(on[0]["o"] - o) < 0.03
        assert abs(on[0]["mx"] - C[0] - x) <= 1 and on[0]["my"] - C[1] == 200
        if n < 5:
            continue
        before = float(((K.float() - ek[0]).abs().amax(2) > space.TOL).float().mean())
        f, ek2, thick = cl.clear(K, ek)
        assert f is K or (f == K).all()                                          # the frame is left as it came
        d = (K.float() - ek2[0]).abs().amax(2)[:, 2:-2]                          # (the columns beside the window: not ours)
        assert before > 0.03 and float((d > space.TOL).float().mean()) < 0.001   # the cloud is in the expected picture
        assert (ek2[1] == (ek[1] & ~thick)).all()
        assert (cs.last_bgr == E).all() and float(cs.last_A.max()) > 0.5         # the fit draws a mob UNDER the cloud
    assert abs(cl.tracks[0]["vx"] - v) < 2
