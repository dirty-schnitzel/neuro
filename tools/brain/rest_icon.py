"""Dark Sight's icon, cut from K2 (`20261222_173034_card#0`, 1522.30 s) for perception/icons.py, and the picture's corner around the five recorded casts
for its test (PLAN-utility step 5; the casts: rest_s_dark.py).

    python tools/brain/rest_icon.py      -> assets/hide_icon.npy, tests/fixtures/hide_icon.npz (corners, their moments, is it shown by eye: rest_s_dark's
                                            on .. off), and every corner's score printed
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "perc"), str(ROOT)]
import frames as fr  # noqa: E402

CAPS = {"K2": "20261222_173034_card#0", "K4": "20261222_230306_card#0"}
ICON = ("K2", 1522.30)
SHOWN = {"K2": (920.0, 930.0, 1407.4, 1450.0, 1522.3, 1536.0), "K4": (330.0, 345.0, 352.0, 1781.2)}
NOT = {"K2": (100.0, 600.0, 915.9, 938.0, 1404.3, 1406.2, 1540.0), "K4": (50.0, 326.5, 355.0, 900.0, 1779.5)}

if __name__ == "__main__":
    from neuro.perception import icons
    y0, y1, x0, x1 = icons.CORNER
    got = {}
    for cap, name in CAPS.items():
        c = fr.clip(name, card=True, tool="rest_icon")
        want = sorted((*SHOWN[cap], *NOT[cap]))
        fs = c.frames()
        ts = np.array([t for _, _, t in fs])
        for t in want:
            got[cap, t] = c.read(fs[int(np.argmin(abs(ts - t)))][1])[y0:y1, x0:x1, 0].copy()
    icon = got[ICON][4:30, -30:-4]
    np.save(ROOT / "assets" / "hide_icon.npy", icon)
    icons.template.cache_clear()
    keys = sorted(got)
    np.savez_compressed(ROOT / "tests" / "fixtures" / "hide_icon.npz", corners=np.array([got[k] for k in keys]),
                        shown=np.array([k[1] in SHOWN[k[0]] for k in keys]), at=np.array([f"{a} {t}" for a, t in keys]))
    for k in keys:
        print(*k, "shown" if k[1] in SHOWN[k[0]] else "-", round(icons.score(got[k]), 3))
