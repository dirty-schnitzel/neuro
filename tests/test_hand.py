"""The user's mouse in the card's picture (perception/hand.py; PLAN-utility step 5b): on pictures cut out of the bank's recorded Lie Detectors, sent through the card's own filter
(tools/perc/ld/cut_hands.py), and the rule for what counts as the user's hand. Which window is up, the announcement or the game: perception/liedetector.py `is_game`."""
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from neuro.card.space import card_int
from neuro.perception.hand import HIDDEN_LOOKS, HandFinder, UserHand, sprites
from neuro.perception.liedetector import NAMES, LieDetector

FIX = np.load(Path(__file__).resolve().parent / "fixtures" / "cursor_hands.npz")
HOT = {n: hot for n, _, _, hot in sprites()}
NOISE = np.random.default_rng(5).integers(16, 235, (768, 1366), np.uint8)


@lru_cache
def finder():
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("no GPU")
    return HandFinder(torch.device("cuda"))


def look(plane):
    return finder().look(finder().torch.from_numpy(np.ascontiguousarray(plane)).cuda())


def placed(bgr, x0, y0):
    p = NOISE.copy()
    y = card_int(np.ascontiguousarray(bgr[..., ::-1]), 0)[0]
    p[y0:y0 + y.shape[0], x0:x0 + y.shape[1]] = y
    return p


@pytest.mark.parametrize("k", range(len(FIX["cut"])))
def test_the_hand_is_read_off_recorded_pictures_and_off_nothing_else(k):
    name, (sx, sy) = str(FIX["name"][k]), FIX["at"][k]
    got = look(placed(FIX["cut"][k], 301, 200))
    if not name:
        assert got is None
    else:
        assert got == (name, 301 + sx + HOT[name][0], 200 + sy + HOT[name][1])
    assert {str(n) for n in FIX["name"]} == {"", "0_0", "12_0"}


@pytest.mark.parametrize("name", ["5_0", "5_1", "5_2"])
def test_the_open_and_the_closed_hands_are_found_at_their_own_hot_spots(name):
    """(No recording shows one: the client's sprite drawn on a recorded picture.)"""
    s, back = FIX[f"bgra_{name}"], next(FIX["cut"][k].copy() for k in range(len(FIX["cut"])) if not str(FIX["name"][k]))
    h, w = s.shape[:2]
    a = s[..., 3:] / 255.0
    back[30:30 + h, 40:40 + w] = np.rint(s[..., :3] * a + back[30:30 + h, 40:40 + w] * (1 - a)).astype(np.uint8)
    assert look(placed(back, 700, 400)) == (name, 740 + HOT[name][0], 430 + HOT[name][1])


def rule(*found):
    u = UserHand()
    return [u.look(f) for f in found]


def test_what_is_the_users_hand_and_what_is_not():
    at = lambda x, y, n="0_0": (n, x, y)                                            # noqa: E731
    assert rule(at(500, 300), at(500, 300), at(503, 303), at(504, 304)) == [None] * 4       # at rest: the hand with the little mouse stands 3 px off
    assert rule(at(500, 300), at(500, 300, "5_0"), at(500, 300, "5_2")) == [None] * 3       # another sprite in place
    assert rule(at(500, 300), at(500, 300, "12_0"))[-1] == "a click" == rule(at(500, 300, "12_0"))[0]
    slow = rule(*[at(500 + k, 300) for k in range(8)])
    assert slow[:6] == [None] * 6 and slow[6] == "the mouse"                        # from the resting place, not from look to look
    assert rule(None, None, at(500, 300))[-1] == "the mouse"                        # hidden, it appears
    assert rule(at(500, 300), None, at(500, 300)) == [None] * 3                     # one look that missed it
    assert rule(at(500, 300), *[None] * HIDDEN_LOOKS, at(500, 300))[-1] == "the mouse"
    assert rule(None, None, None) == [None] * 3


@pytest.mark.parametrize("name, at, game", [("lie_detector_blue_title.npy", (1101, 489), False), ("lie_detector_blue_title.npy", (375, 97), True),
                                            ("lie_detector_sound.npy", (910, 389), False), ("lie_detector_sound_quiz.npy", (305, 83), True),
                                            ("lie_detector_black_title.npy", (471, 241), True), ("lie_detector_question.npy", (600, 400), True),
                                            ("lie_detector_title.npy", (700, 320), True)])
def test_the_announcement_and_the_game_are_told_apart_by_the_titles_place(name, at, game):
    """The places of the bank's five recordings, "Question in" anywhere, and a title between the two."""
    root = Path(__file__).resolve().parents[1] / "assets"
    frame = np.random.default_rng(1).integers(0, 60, (768, 1366), np.uint8)
    t = np.load(root / name)
    frame[at[1]:at[1] + t.shape[0], at[0]:at[0] + t.shape[1]] = t
    d = LieDetector.load(root, background=False)
    assert not d.is_game()
    there, _, loc = d.check(frame, 0.0, gray=frame)
    assert there and loc == at and NAMES[d.which] == name and d.is_game() == game
