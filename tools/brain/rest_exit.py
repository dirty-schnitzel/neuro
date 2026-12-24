"""The exit's two windows, cut from the user's recordings of 2026-12-24 (PLAN-utility step 5: Esc, Up, Enter, Enter; `20261224_173555_card#0`,
`_173648_card#0`, `_173748_card#0`, the card picture's brightness).

    python tools/brain/rest_exit.py cut      -> assets/exit_menu.npy (its lines, without the marks), assets/exit_box.npy, from the first recording
    python tools/brain/rest_exit.py grade    every frame of the three read by runtime/exit_game.read: when each window is seen, beside the keys
"""
import json
import sys
from itertools import groupby
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "perc"), str(ROOT)]
import frames as fr  # noqa: E402

CAPS = ("20261224_173555_card", "20261224_173648_card", "20261224_173748_card")
SESSIONS = Path(r"F:\dev\maple-corpus\sessions")


def pictures(cap):
    c = fr.clip(f"{cap}#0", card=True, tool="rest_exit")
    for _, name, t in c.frames():
        k = c.read(name)
        if k is not None:
            yield t, k[..., 0]


if __name__ == "__main__":
    from neuro.runtime import exit_game as X
    if sys.argv[1:] == ["cut"]:
        got = {}
        for t, y in pictures(CAPS[0]):
            for name, at in (("menu", 1.8), ("box", 2.4)):
                if name not in got and t >= at:
                    (x0, y0, x1, y1) = X.AT[name]
                    got[name] = y[y0:y1, x0:x1].copy()
        for name, v in got.items():
            np.save(ROOT / "assets" / f"exit_{name}.npy", v)
            print(name, v.shape)
    else:
        for cap in CAPS:
            keys = [json.loads(x) for x in (SESSIONS / cap / "keys.jsonl").read_text(encoding="utf-8").splitlines()]
            print(cap, "keys", [(k["key"], round(k["t"], 2)) for k in keys if k.get("down")])
            seen = [(X.read(y), t) for t, y in pictures(cap)]
            for what, v in groupby(seen, key=lambda z: z[0]):
                v = list(v)
                print(f"    {what or '-':5} {v[0][1]:.2f} .. {v[-1][1]:.2f}  ({len(v)} frames)")
