"""Dark Sight's icon in the picture's top right corner (PLAN-utility step 5, B10): the only thing that shows that it runs - the client gives it no length, and
another key press, an attack or a hit in its first moment ends it. `hidden(corner)`: is it there; `corner_of(picture)`: the part to hand over (`CORNER`) as
brightness - of a BGR picture, or of the card picture K, whose first channel it is.
Read by correlation with the icon cut from the capture K2 (assets/hide_icon.npy, tools/brain/rest_icon.py), anywhere in the corner: the running buffs' icons
stand in a row. On K2 and K4: 0.99 and more while it is shown, 0.49 at most when not. Looked at only while the Rest goal asks (rest.Rest.wants_icon).
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

CORNER = (0, 40, 1000, 1366)            # y0, y1, x0, x1
SEEN = 0.8
GREY = np.array([0.114, 0.587, 0.299], np.float32)


@lru_cache(None)
def template() -> np.ndarray:
    return np.load(Path(__file__).resolve().parents[2] / "assets" / "hide_icon.npy")


def corner_of(picture, card: bool = False) -> np.ndarray:
    y0, y1, x0, x1 = CORNER
    part = picture[y0:y1, x0:x1]
    return part[..., 0] if card else (part @ GREY).astype(np.uint8)


def score(corner) -> float:
    import cv2
    return float(cv2.matchTemplate(np.ascontiguousarray(corner), template(), cv2.TM_CCOEFF_NORMED).max())


def hidden(corner) -> bool:
    return score(corner) >= SEEN
