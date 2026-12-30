"""The cursor's sprites as the card shows them, and the test's pictures (PLAN-utility step 5b; neuro/perception/hand.py).

    python tools/perc/ld/cut_hands.py CURSOR_DIR      -> assets/cursor_hands.npz, tests/fixtures/cursor_hands.npz

CURSOR_DIR: UI Basic.img/Cursor of the client's export, a PNG a frame (<state>_<frame>.png) and cursor.json (its origin), as export_cursor.ps1 writes them:
F:\\dev\\maple-corpus\\work\\utility-plan\\step5b\\lie\\cursor (2026-12-29). The card sharpens its brightness along the line by both neighbours of a pixel (card/space.py
`card_int`): a sprite's pixel counts only with both neighbours opaque.
The test's pictures: native ones (BGR, 1:1, 120 x 120 px) round the hand out of the bank's recorded Lie Detectors (`PICTURES`: clip, frame, the sprite, its hot spot there
by finder2.py's own grading, grade_grey_<clip>.json beside CURSOR_DIR), and pictures of the same clips with no hand in them.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "perc")]
LIE = Path(r"F:\dev\maple-corpus\lie")
NAMES = ("0_0", "12_0", "5_0", "5_1", "5_2")
CUT = 120


def sprite(d: Path, n: str) -> tuple:
    p = cv2.imread(str(d / f"{n}.png"), -1)
    m = p[..., 3] == 255
    if n == "0_0":                              # its pixels that 1_0 and 1_1 show too, each laid where most of them agree
        for o in ("1_0", "1_1"):
            q = np.pad(cv2.imread(str(d / f"{o}.png"), -1), ((10, 30), (10, 30), (0, 0)))
            m &= max(((q[y:y + p.shape[0], x:x + p.shape[1]] == p).all(2) & (p[..., 3] == 255) for y in range(21) for x in range(21)), key=np.sum)
    return p[..., :3], m


def as_card(bgr, m) -> tuple:
    from neuro.card.space import card_int
    e = np.pad(m, ((0, 0), (1, 1)))
    return card_int(np.ascontiguousarray(bgr[..., ::-1]), 0)[0], m & e[:, :-2] & e[:, 2:]


def pictures(d: Path) -> dict:
    """Of each clip a hand, a pressed hand and a picture with none: the middle one of its kind."""
    import frames as fr
    out = {"cut": [], "name": [], "at": []}
    clips = sorted(p for p in LIE.iterdir() if (p / "lie.json").exists())
    for k, clip in enumerate(clips):
        rows, v = json.loads((d.parent / f"grade_grey_{k}.json").read_text())["rows"], fr.Video(clip)
        for j, name in ((0, "0_0"), (1, "12_0"), (None, "")):
            got = [r for r in rows if (min(q[0] for q in r["r"]) > 30 if j is None else r["r"][j][0] < 0.01 and 60 < r["r"][j][1] < 1240 and 60 < r["r"][j][2] < 640)]
            if not got:
                continue
            r = got[len(got) // 2]
            x, y = (600, 300) if j is None else r["r"][j][1:]
            x0, y0 = x - 40, y - 40
            out["cut"].append(v.frame(r["i"])[y0:y0 + CUT, x0:x0 + CUT])
            out["name"].append(name)
            out["at"].append((x - x0, y - y0))          # the sprite's corner
            print(clip.name, r["i"], name or "none", (x, y))
    return {a: np.array(b) for a, b in out.items()}


def main() -> None:
    d = Path(sys.argv[1])
    origin = {c["name"]: (c["ox"], c["oy"]) for c in json.loads((d / "cursor.json").read_text(encoding="utf-8-sig"))}
    out = {"names": np.array(NAMES)}
    for n in NAMES:
        bgr, m = sprite(d, n)
        out[f"y_{n}"], out[f"m_{n}"] = as_card(bgr, m)
        out[f"hot_{n}"] = np.array(origin[n])
        print(n, bgr.shape[:2], "opaque", int(m.sum()), "compared", int(out[f"m_{n}"].sum()), "hot spot", origin[n])
    np.savez_compressed(ROOT / "assets" / "cursor_hands.npz", **out)
    np.savez_compressed(ROOT / "tests" / "fixtures" / "cursor_hands.npz", **pictures(d), **{f"bgra_{n}": cv2.imread(str(d / f"{n}.png"), -1) for n in ("5_0", "5_1", "5_2")})


if __name__ == "__main__":
    main()
