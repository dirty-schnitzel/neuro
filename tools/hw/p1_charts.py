"""PLAN-second-pc P1: the test pictures the user opens full screen (Chrome, F11) on the second PC.

    python tools/hw/p1_charts.py OUT [--repo MAIN_FOLDER]

Writes 1920x1080 PNGs, each with its number as a barcode in its top-left and bottom-left corners (p1_grab.py knows by
it which picture the card is showing):
  1_colours.png    16x16 px flat patches: a 17-level cube of colours, every grey, every level of R, G and B alone
  2_edges.png      1 px lines and checkers, coloured 1 px stripes, colour steps at even and odd x, text, 1 px noise
  3_game_even.png  a native game frame with its left edge on an EVEN column
  4_game_odd.png   another native game frame on an ODD column (263, 142: where the window was on 2026-12-15)
  5_motion.png     an animated PNG, 60 pictures a second: a 10-bit frame counter drawn at five heights
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

W, H = 1920, 1080
CELL = 16
GAME = {3: ("20261126_202434_4#0", 5000, (276, 148)), 4: ("20261121_000219_2#0", 40000, (263, 142))}
MOTION_N = 600
BANDS = (100, 300, 520, 740, 940)        # the tops of the counter's five copies
BIT_W, BAND_H = 120, 60


def mark(img: np.ndarray, n: int) -> None:
    """8 cells: white black white black, then n as 4 bits."""
    bits = [1, 0, 1, 0] + [(n >> k) & 1 for k in (3, 2, 1, 0)]
    for y in (0, H - CELL):
        for i, b in enumerate(bits):
            img[y:y + CELL, i * CELL:(i + 1) * CELL] = 255 if b else 0


def read_mark(Y: np.ndarray) -> int | None:
    """The picture's number from a luma plane; None when the two marks are not there or disagree."""
    got = []
    for y in (0, H - CELL):
        v = [int(np.median(Y[y + 5:y + 11, i * CELL + 5:i * CELL + 11])) for i in range(8)]
        if any(60 < x < 190 for x in v):
            return None
        b = [x > 128 for x in v]
        if b[:4] != [True, False, True, False]:
            return None
        got.append(sum(int(x) << k for x, k in zip(b[4:], (3, 2, 1, 0))))
    return got[0] if got[0] == got[1] and got[0] else None


def colours() -> np.ndarray:
    lv = np.r_[np.arange(0, 256, 16), 255]
    cube = np.stack(np.meshgrid(lv, lv, lv, indexing="ij"), -1).reshape(-1, 3)
    r = np.arange(256)
    z = np.zeros(256, int)
    c = np.concatenate([cube, np.stack([r, r, r], 1), np.stack([r, z, z], 1), np.stack([z, r, z], 1),
                        np.stack([z, z, r], 1)])
    rng = np.random.default_rng(1)
    rows, cols = (H - 3 * CELL) // CELL, W // CELL
    n = rows * cols
    c = np.concatenate([c, rng.integers(0, 256, (n - len(c), 3))])[:n]
    c = c[rng.permutation(n)].astype(np.uint8).reshape(rows, cols, 3)
    img = np.zeros((H, W, 3), np.uint8)
    img[CELL:CELL + rows * CELL] = np.repeat(np.repeat(c, CELL, 0), CELL, 1)
    return img


def edges() -> np.ndarray:
    img = np.full((H, W, 3), 128, np.uint8)
    x = np.arange(W)
    y = np.arange(H)[:, None]
    img[20:80] = np.where(x % 2, 255, 0)[None, :, None]                         # 1 px vertical lines
    img[90:150] = np.where(y[90:150] % 2, 255, 0)[:, :, None]                   # 1 px horizontal lines
    img[160:220] = np.where((x[None] + y[160:220]) % 2, 255, 0)[:, :, None]     # 1 px checker
    img[230:260] = np.where((x % 2)[None, :, None], (0, 0, 255), (255, 0, 0))   # red / blue by pixel
    img[270:300] = np.where(((x // 2) % 2)[None, :, None], (0, 0, 255), (255, 0, 0))        # pairs, even
    img[310:340] = np.where((((x + 1) // 2) % 2)[None, :, None], (0, 0, 255), (255, 0, 0))  # pairs, odd
    cols = [(0, 0, 255), (0, 255, 0), (255, 0, 0), (255, 255, 0), (255, 0, 255), (0, 255, 255), (255, 255, 255),
            (0, 0, 0), (60, 60, 60), (200, 200, 200)]
    for row, off in ((350, 0), (390, 1)):                                       # steps at even / odd columns
        for k in range(W // 24):
            img[row:row + 30, k * 24 + off:(k + 1) * 24 + off] = cols[(k * 3) % 10]
    for i, (fg, bg) in enumerate((((255, 255, 255), (0, 0, 0)), ((0, 0, 0), (255, 255, 255)),
                                  ((0, 0, 255), (40, 40, 40)), ((0, 255, 255), (120, 60, 20)))):
        img[430 + i * 50:480 + i * 50] = bg
        for j, s in enumerate((0.35, 0.45, 0.6)):
            cv2.putText(img, "HP[240/466] MP[380/380] EXP 291[12.33%] neuro 0123456789", (10 + j * 610, 462 + i * 50),
                        cv2.FONT_HERSHEY_SIMPLEX, s, fg, 1, cv2.LINE_8)
    rng = np.random.default_rng(2)
    img[640:840] = rng.integers(0, 256, (200, W, 1))                            # grey noise, every pixel its own
    img[850:1050] = rng.integers(0, 256, (200, W, 3))                           # colour noise
    return img


def game(repo: Path, n: int) -> np.ndarray:
    sys.path.insert(0, str(repo / "tools" / "perc"))
    import frames as fr
    cap, i, (x, y) = GAME[n]
    c = fr.clip(cap)
    f = c.read(c.frames()[i][1])
    assert f is not None and f.shape[:2] == (768, 1366), None if f is None else f.shape
    img = np.full((H, W, 3), 90, np.uint8)
    img[y:y + 768, x:x + 1366] = f[:, :, :3]
    return img


def motion(path: Path) -> None:
    pics = []
    for k in range(MOTION_N):
        a = np.full((H, W), 128, np.uint8)
        for y in BANDS:
            for b in range(10):
                a[y:y + BAND_H, 100 + b * BIT_W:100 + (b + 1) * BIT_W] = 255 if (k ^ (k >> 1)) >> (9 - b) & 1 else 0
        x = (k * 8) % (W - 40)
        a[:, 1400 + x % 400:1404 + x % 400] = 255                               # a moving line: tearing by eye
        m = np.repeat(a[:, :, None], 3, 2)
        mark(m, 5)
        pics.append(Image.fromarray(m[:, :, 0]))
    pics[0].save(path, save_all=True, append_images=pics[1:], duration=1000 / 60, loop=0, default_image=False)


def read_counter(Y: np.ndarray) -> list:
    """The counter at the five heights (a torn picture shows two values); -1 = a bit not readable."""
    out = []
    for y in BANDS:
        v = [int(np.median(Y[y + 20:y + 40, 100 + b * BIT_W + 40:100 + b * BIT_W + 80])) for b in range(10)]
        if any(60 < x < 190 for x in v):
            out.append(-1)
            continue
        g = 0
        for x in v:
            g = g << 1 | int(x > 128)
        n = 0
        while g:
            n ^= g
            g >>= 1
        out.append(n)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for n, name, make in ((1, "1_colours", colours), (2, "2_edges", edges), (3, "3_game_even", lambda: game(a.repo, 3)),
                          (4, "4_game_odd", lambda: game(a.repo, 4))):
        img = make()
        mark(img, n)
        cv2.imwrite(str(a.out / f"{name}.png"), img)
        assert read_mark(img[:, :, 1]) == n
    motion(a.out / "5_motion.png")
    for f in sorted(a.out.glob("*.png")):
        print(f.name, f.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
