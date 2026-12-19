"""neuro/card/space.py: the card's exact model (the gate of PLAN-card-perception step 1 on P1's pictures 3 and 4), the
card picture K cut from the raw frame, and the linear model against the exact one."""
from pathlib import Path

import numpy as np
import pytest

from neuro.card import space

P1 = Path(r"F:\dev\maple-corpus\work\second-pc\p1")
WINDOW = {3: (276, 148), 4: (263, 142)}          # the game window's corner in P1's pictures 3 (even) and 4 (odd)


def _desktop(seed: int) -> np.ndarray:
    """A 1920x1080 RGB picture with sharp edges and every level: noise blocks of random sizes."""
    rng = np.random.default_rng(seed)
    a = rng.integers(0, 256, (1080 // 4, 1920 // 2, 3), dtype=np.uint8)
    return np.ascontiguousarray(np.repeat(np.repeat(a, 4, 0), 2, 1) ^ rng.integers(0, 2, (1080, 1920, 3), np.uint8))


@pytest.mark.parametrize("x0", [2, 263, 276, 551, 552])
def test_a_window_through_the_card_is_the_whole_desktop_through_the_card_cut_at_its_place(x0):
    rgb = _desktop(x0)
    y0, h, w = 100, 40, 1366
    full = space.yuyv(rgb)
    win = rgb[y0:y0 + h, x0:x0 + w, ::-1]                                    # BGR
    around = np.concatenate([rgb[y0:y0 + h, x0 - 2:x0, ::-1], rgb[y0:y0 + h, x0 + w:x0 + w + 2, ::-1]], 1)
    got = space.sim(np.ascontiguousarray(win), x0, around)
    want = space.k_of(full, x0, y0, w, h)
    assert got.shape == (h, w, 3)
    assert (got == want).all()


def test_k_repeats_each_colour_sample_over_its_pixel_pair_at_the_desktop_parity():
    f = np.zeros((1080, 1920, 2), np.uint8)
    f[..., 0] = np.arange(1920) % 251
    f[:, 0::2, 1] = (np.arange(960) % 200)[None]                             # U of pair p = p
    f[:, 1::2, 1] = (np.arange(960) % 200 + 50)[None]                        # V of pair p = p + 50
    k = space.k_of(f, 263, 142)
    assert k.shape == (768, 1366, 3)
    assert (k[0, :, 0] == np.arange(263, 263 + 1366) % 251).all()
    assert k[0, 0, 1] == 131 and k[0, 1, 1] == 132 and k[0, 2, 1] == 132    # 262 / 263 share pair 131
    assert k[0, 0, 2] == 181
    k = space.k_of(f, 276, 148)
    assert k[0, 0, 1] == 138 and k[0, 1, 1] == 138 and k[0, 2, 1] == 139
    assert (space.k_of(f.reshape(-1), 263, 142) == space.k_of(f, 263, 142)).all()


def _p1(n: int):
    import cv2
    if not (P1 / "grab" / f"{n}_yuy2.npz").exists():
        pytest.skip("P1's grabs are not on this machine")
    rgb = cv2.imread(str(P1 / "charts" / {3: "3_game_even.png", 4: "4_game_odd.png"}[n]))[:, :, ::-1]
    z = np.load(P1 / "grab" / f"{n}_yuy2.npz")
    f = np.empty((1080, 1920, 2), np.uint8)
    f[..., 0] = z["Y"]
    f[:, 0::2, 1], f[:, 1::2, 1] = z["U"], z["V"]
    return np.ascontiguousarray(rgb), f


@pytest.mark.parametrize("n", [3, 4])
def test_the_model_is_the_cards_bytes_on_p1s_game_pictures(n):
    """The gate of step 1: Y 100 %, U / V 100 % within 1 - on the game window of the pictures not used to fit it."""
    rgb, f = _p1(n)
    x0, y0 = WINDOW[n]
    win = np.ascontiguousarray(rgb[y0:y0 + 768, x0:x0 + 1366, ::-1])
    around = np.concatenate([rgb[y0:y0 + 768, x0 - 2:x0, ::-1], rgb[y0:y0 + 768, x0 + 1366:x0 + 1368, ::-1]], 1)
    want = space.k_of(f, x0, y0).astype(int)
    got = space.sim(win, x0, around).astype(int)
    assert (got[..., 0] == want[..., 0]).all()
    d = np.abs(got[..., 1:] - want[..., 1:])
    assert d.max() <= 1
    assert (d == 0).mean() > 0.99


@pytest.mark.parametrize("n", [3, 4])
def test_the_linear_model_stays_within_the_prototypes_levels_of_the_card(n):
    """Finding 2: the linear model's prediction is within 2.1 levels of the card on every pixel of these frames."""
    torch = pytest.importorskip("torch")
    rgb, f = _p1(n)
    x0, y0 = WINDOW[n]
    card = space.Card(x0, "cpu")
    E = torch.from_numpy(np.ascontiguousarray(rgb[y0:y0 + 768, x0:x0 + 1366, ::-1]).astype(np.float32))
    got = card.clip(card.expected(E)).numpy()
    d = np.abs(got - space.k_of(f, x0, y0))[:, 2:-2]                         # (the edge columns: the desktop beside)
    assert d.max() <= 2.5


@pytest.mark.parametrize("n", [3, 4])
def test_the_card_picture_made_back_to_bgr_is_close_to_the_native_frame(n):
    """For the readers of drawn text (finding 4): the sharpening undone, each colour sample over its two pixels. A guard
    on the port, not a gate: the median difference measured 3 (picture 3) and 2 (picture 4) when it was ported."""
    rgb, f = _p1(n)
    x0, y0 = WINDOW[n]
    back = space.Card(x0, "cpu").to_bgr(space.k_of(f, x0, y0)).astype(int)
    d = np.abs(back - rgb[y0:y0 + 768, x0:x0 + 1366, ::-1])
    assert np.median(d) <= 3


@pytest.mark.parametrize("x0", [263, 276])
def test_the_gpu_simulation_is_the_exact_model_byte_for_byte(x0):
    torch = pytest.importorskip("torch")
    win = np.ascontiguousarray(_desktop(5)[:768, :1366, ::-1])
    for dev in ["cpu"] + (["cuda"] if torch.cuda.is_available() else []):
        got = space.Card(x0, dev).sim(win)
        assert got.dtype == torch.uint8 and (got.cpu().numpy() == space.sim(win, x0)).all(), dev
        assert (space.Card(x0, dev).sim(torch.from_numpy(win).to(dev), gray=0).cpu().numpy() == space.sim(win, x0, 0)).all()
