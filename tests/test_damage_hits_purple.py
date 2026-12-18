"""tools/brain/damage_hits_purple.py: the purple text over us (a damage number or MISS) and its kind.

The fixtures (tests/fixtures/damage_purple/) are real text crops of the D-4 run (runs/v2/damage_d4, source bot-d4),
each with its place on the map and the window's frames (our feet, the camera) of the event it belongs to:
  miss_fog_d4_27   the MISS at 27.30 s (seen by eye): drawn behind the map's front mist, and our jump moved the crop
                   off part of it - today's size 654 px, under MISS_PX 800, so it was `other`
  miss_d4_25       a plain MISS at 25.37 s (1,105 px)
  crit_d4_51/_21   our own critical numbers (pink, over a mob; Lucky Seven 4) - not a touch, must stay `other`
The test pastes the crop into an empty picture at its place for every frame of the window (the camera moves the way it
moved) and sizes the event as the tool does.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "brain"))
import damage_hits_purple as P  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "damage_purple"


def window(name):
    """The event's frames [(img, cam, feet)] with the fixture's text at its map place, and the anchor (our feet at
    the event's first frame)."""
    meta = json.loads((FIX / f"{name}.json").read_text(encoding="utf-8"))
    crop = cv2.imread(str(FIX / f"{name}.png"))
    h, w = crop.shape[:2]
    frames = []
    for f in meta["frames"]:
        img = np.full((768, 1366, 3), 128, np.uint8)
        x0 = int(round(meta["origin_map"][0] - f["cam"][0]))
        y0 = int(round(meta["origin_map"][1] - f["cam"][1]))
        img[y0:y0 + h, x0:x0 + w] = crop
        frames.append((img, tuple(f["cam"]), tuple(f["feet"])))
    return frames, frames[0][2]


def kind(name):
    size, violet = P.size_window(*window(name))
    return P.kind_of(size, violet, None), size, violet


def test_a_miss_behind_the_mist_and_cut_by_our_jump_is_a_miss():
    k, size, violet = kind("miss_fog_d4_27")
    assert k == "miss", (size, violet)


def test_a_plain_miss_stays_a_miss():
    k, size, violet = kind("miss_d4_25")
    assert k == "miss", (size, violet)


@pytest.mark.parametrize("name", ["crit_d4_51", "crit_d4_21"])
def test_our_pink_critical_number_over_a_mob_stays_out(name):
    k, size, violet = kind(name)
    assert k == "other", (size, violet)


def test_a_damage_number_on_us_without_a_hud_fall_is_not_a_miss():
    # the largest number on us seen (JJ2-ref 732.18 / bot-2b1b_2 135.55): purple 335-337, violet up to 313
    assert P.kind_of(337, 313, None) == "other"


def test_a_hud_fall_makes_a_hit_whatever_the_text():
    assert P.kind_of(0, 0, 0.4) == "hit"


def test_a_text_appearing_right_after_an_unread_frame_is_an_event():
    # bot-2b1b_2 468.55-468.68 s (a MISS seen by eye): the frame before the text's first is unread (-1)
    counts = [(468.549, 0), (468.582, -1), (468.616, 0), (468.649, 997), (468.683, 1035)]
    assert P.onset_at(counts, 3)
    assert not P.onset_at(counts, 4)


def test_a_text_already_there_after_a_long_blind_stretch_is_not_an_event():
    counts = [(10.0, 0), (10.033, 0)] + [(10.066 + 0.033 * j, -1) for j in range(30)] + [(11.1, 900)]
    assert not P.onset_at(counts, len(counts) - 1)


def test_the_old_onset_rule_still_holds_on_read_frames():
    assert P.onset_at([(0.0, 0), (0.033, 10), (0.066, 300)], 2)
    assert not P.onset_at([(0.0, 50), (0.033, 10), (0.066, 300)], 2)     # a text there two frames before
    assert not P.onset_at([(0.0, 0), (0.033, 70), (0.066, 300)], 2)      # it grew over two frames
