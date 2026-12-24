"""neuro/card/source.py: the newest frame and its time; the game window found by itself on the hotkey bar's pixels at any
place and column (PLAN-card-perception step 1: "the window's place right on walk3, farm2 ... even and odd")."""
import subprocess
import time
from pathlib import Path

import numpy as np
import pytest

from neuro.card import source, space
from neuro.perception import slots

P1 = Path(r"F:\dev\maple-corpus\work\second-pc\p1")
WALK = Path(r"F:\dev\maple-corpus\work\second-pc\20261215_card_walk")


def _game(seed: int) -> np.ndarray:
    """A native window (BGR): noise, with the hotkey bar drawn where the client draws it (its opaque pixels)."""
    rng = np.random.default_rng(seed)
    g = rng.integers(0, 256, (768, 1366, 3), dtype=np.uint8)
    pan = slots.pack(2).panel
    region = g[slots.BY:slots.BY + pan.shape[0], slots.BX:slots.BX + pan.shape[1]]
    on = pan[..., 3] == 255
    region[on] = pan[..., :3][on]
    return g


def _card(game: np.ndarray, x: int, y: int, seed: int = 0) -> np.ndarray:
    """The card's frame of a desktop of noise with `game` at (x, y)."""
    rng = np.random.default_rng(seed + 1)
    d = rng.integers(0, 256, (1080, 1920, 3), dtype=np.uint8)
    d[y:y + 768, x:x + 1366] = game[..., ::-1]
    return space.yuyv(d)


@pytest.mark.parametrize("x, y", [(0, 0), (263, 142), (276, 148), (553, 311), (554, 312), (1, 7)])
def test_the_window_is_found_at_its_place_at_any_column(x, y):
    loc = source.Locator()
    f = _card(_game(x), x, y)
    assert loc.find(f) == (x, y)
    sy, suv = loc.check(f, x, y)
    assert sy == 1.0 and suv == 1.0
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):                     # 1 px off: no place (measured 0.70-0.76)
        assert loc.check(f, x + dx, y + dy)[0] < loc.need


def test_no_window_no_place():
    rng = np.random.default_rng(3)
    f = space.yuyv(rng.integers(0, 256, (1080, 1920, 3), dtype=np.uint8))
    assert source.Locator().find(f) is None


def test_the_bar_half_covered_is_no_window_but_a_cursor_over_it_is():
    g = _game(5)
    f = _card(g, 300, 200)
    loc = source.Locator()
    cov = f.copy()
    cov[200 + slots.BY:200 + slots.BY + 12, 300 + slots.BX:300 + slots.BX + 12, 0] = 0    # a cursor's size
    assert loc.find(cov) == (300, 200)
    cov[200 + slots.BY:200 + slots.BY + 114, 300 + slots.BX:300 + slots.BX + 80, 0] = 0   # half the bar
    assert loc.find(cov) is None


def test_the_window_follows_a_drag_and_tells_each_change():
    g = _game(9)
    told = []
    win = source.Window(reader=None, on_change=lambda n, t, at: told.append((n, at)), lose=2)
    a, b = _card(g, 263, 142), _card(g, 100, 50)
    for n, f in enumerate([a, a, b, b, b, b], 1):
        win.look(n, n / 60, f)
    assert told == [(1, (263, 142)), (4, (100, 50))]          # b's first look is a miss, its second the search
    assert win.searches == 3                                  # the first, and one at each of b's two misses


def _dark(game):
    """The window with its bar gone (the Cash Shop, a portal's fade)."""
    g = game.copy()
    g[slots.BY:slots.BY + 114, slots.BX:slots.BX + 151] = 0
    return g


@pytest.mark.parametrize("back", [(263, 142), (100, 50)])
def test_a_lost_window_keeps_its_held_place_until_it_is_found_again(back):
    """PLAN-dashboard step 11 A: `held` = the last place found, `where` = seen now, exactly as before."""
    g = _game(9)
    win, told = source.Window(reader=None, on_change=lambda n, t, at: told.append(at)), []
    seen, gone, again = _card(g, 263, 142), _card(_dark(g), 263, 142), _card(g, *back)
    empty = _card(_dark(g), 0, 0)
    assert win.held is None
    win.look(1, 0.0, empty)
    assert win.held is None and win.where is None             # before the first find: no place at all
    win.look(2, 0.25, seen)
    assert win.held == win.where == (263, 142)
    got = []
    for n in range(3, 11):
        win.look(n, n / 4, gone)
        got.append((win.where, win.held))
    assert got[:2] == [((263, 142), (263, 142))] * 2          # two misses do not count, as before
    assert got[2:] == [(None, (263, 142))] * 6                # the third: not seen, its place held
    win.look(11, 11 / 4, again)
    assert win.where == win.held == back
    assert told == [(263, 142), None, back]


def test_a_moved_window_is_held_at_its_new_place_at_the_first_look_that_sees_it():
    """A drag with the bar uncovered: the hole follows at the first look (<= 0.25 s); `where` waits its three."""
    g = _game(9)
    win = source.Window(reader=None)
    a, b = _card(g, 263, 142), _card(g, 100, 50)
    win.look(1, 0.0, a)
    got = []
    for n in (2, 3, 4):
        win.look(n, n / 4, b)
        got.append((win.where, win.held))
    assert got == [((263, 142), (100, 50)), ((263, 142), (100, 50)), ((100, 50), (100, 50))]


def test_a_search_that_fails_keeps_the_held_place():
    class Loc(source.Locator):
        broken = False

        def check(self, *a):
            if self.broken:
                raise ValueError("a bad frame")
            return super().check(*a)
    f = _card(_game(9), 263, 142)
    r = source.Reader(iter(()))
    r._last = (1, 0.0, f)
    win = source.Window(r, every_s=0.01, locator=Loc()).start()
    end = time.perf_counter() + 5
    while win.where is None and time.perf_counter() < end:
        time.sleep(0.005)
    win.loc.broken = True
    r._last = (2, 0.1, f)
    while win.where is not None and time.perf_counter() < end:
        time.sleep(0.005)
    win.close()
    assert win.where is None and win.held == (263, 142)


def test_the_reader_keeps_only_the_newest_frame_and_each_is_taken_once():
    frames = [(i / 60, np.full(8, i, np.uint8)) for i in range(5)]
    tapped = []
    r = source.Reader(iter(frames), [lambda n, t, f: tapped.append(n)]).start()
    r.thread.join(2)
    assert tapped == [1, 2, 3, 4, 5] and r.ended
    n, t, f = r.take()
    assert n == 5 and t == pytest.approx(4 / 60) and f[0] == 4
    assert r.take() is None and r.latest()[0] == 5


@pytest.mark.parametrize("n, at", [(3, (276, 148)), (4, (263, 142))])
def test_p1s_game_pictures_window_is_found(n, at):
    z = P1 / "grab" / f"{n}_yuy2.npz"
    if not z.exists():
        pytest.skip("P1's grabs are not on this machine")
    z = np.load(z)
    f = np.empty((1080, 1920, 2), np.uint8)
    f[..., 0] = z["Y"]
    f[:, 0::2, 1], f[:, 1::2, 1] = z["U"], z["V"]
    loc = source.Locator()
    assert loc.find(f) == at
    assert min(loc.check(f, *at)) >= 0.99


def _mkv_frame(name: str, second: float) -> np.ndarray:
    """One whole frame of a card recording (H.264 lossless yuv422p = the card's planes) as the card's YUYV."""
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{second}", "-i", str(WALK / f"{name}.mkv"), "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "yuyv422", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(1080, 1920, 2)


@pytest.mark.parametrize("name, second", [("farm2", 100), ("farm2", 300), ("walk3", 300), ("walk3", 800)])
def test_the_real_card_recordings_window_is_found_at_its_place(name, second):
    if not (WALK / f"{name}.mkv").exists():
        pytest.skip("the card recordings are not on this machine")
    f = _mkv_frame(name, second)
    t = time.perf_counter()
    assert source.Locator().find(f) == (263, 142)
    assert time.perf_counter() - t < 1.0
