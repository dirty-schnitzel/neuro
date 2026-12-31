"""Native 1:1 Lie Detector title templates, cut from the client's own windows (PLAN-perception.md step 2.8).

The client draws the small gold "LIE DETECTOR" title into two windows (AntiMacro.img lieDetectorStandBy/back = the
"N sec until the Lie Detector mini-game starts" panel, lieDetector/back1 = the mini-game) and a larger yellow-green
one into the sound kind (soundLieDetector/stanby/backgrnd, not seen live yet). The title bar is see-through (alpha
170-187 around the letters; letters 204-255), so the scenery behind changes the picture a little: each candidate
(crop x backing grey) is graded over real native scenery, not over one backing.

Graded on the GPU (liedetector.GpuLieLook = cv2's scores):
  synthetic  each window alpha-blended onto native frames at random places (what the client draws at native)
  real       the saved Lie Detector frames (runs/*/lie*.png; FHD captures resized to 1366x768 as capture.normalize
             does - stretched pictures, so these are a floor, not the native score)
  false      the best score on every native PNG frame of the 2026-11-16 recordings (no Lie Detector in them)

    python tools/perc/ld/cut_native.py                 grade the candidates
    python tools/perc/ld/cut_native.py --write         write the chosen ones (CHOICE) to assets/ + tests/fixtures/

2026-11-16, 8641 native frames, 150 synthetic per window (the full table: HANDOFF "Step 2 state" 2.8):
  candidate         false max | synthetic min / p5: standby, game, sound | real (stretched) >= 0.75, best
  game m1 96        0.496     | 0.970 0.981 | 0.978 0.988 | -           | 36 / 90, 0.942   <- lie_detector_title
  sound m2 96       0.434     | -           | -           | 0.995 0.998 | (none seen yet)  <- lie_detector_sound
  today's panel     0.671     | 0.677 0.762 | 0.767 0.779 | -           | 35 / 90, 0.915
  today's game      0.651     | 0.780 0.882 | 0.886 0.898 | -           | 36 / 90, 0.976
Darker backings and tighter crops score higher over real scenery (m1 = the letters + 1-2 px).

The client changed both windows by the export of 2026-11-28 (the user's screenshot of 2026-12-08, Perion Street
Corner: not caught, best 0.48): the panel is now "LIE DETECTOR GUIDE" and the mini-game "LIE DETECTOR", both black
letters (0) on an opaque white bar (255) at (9, 10) of the window, 63 x 5 px - the same font as the gold ones, the
contrast reversed, so the gold template scores ~0.45 on them. The two windows are identical around "LIE DETECTOR"
up to the bar's borders, so one template serves both ("guide" = the new panel, "game2" = the new mini-game). The
old art is kept in tests/fixtures/lie_client_{standby,game}.png (the gold templates are cut from it, bit for bit);
the sound window is unchanged.

2026-12-08 (the new windows, the same 8641 native frames, 150 synthetic per window; real = the user's screenshot,
a desktop grab at 1:1 - its title bar equals the client's art bit for bit - `--real ...new_ld_screen.png`):
  candidate         false max | synthetic min: standby, game, sound, guide, game2 | the screenshot
  game2 m1          0.563     | 0.369 0.369 0.353 1.000 1.000                     | 1.000   <- lie_detector_black_title
  game2 m2          0.578     | 0.393 0.375 0.343 1.000 1.000                     | 1.000
  game2 m4          0.568     | 0.349 0.358 0.324 0.987 1.000                     | 0.987   (its right margin meets "GUIDE")
  game2 bar         0.641     | 0.366 0.385 0.317 1.000 1.000                     | 1.000
  gold title        0.496     | 0.965 0.963 0.430 0.415 0.437                     | 0.452
The window is opaque, so a new window scores 1.000 over any scenery. On the bank (bank_false.py, 14,556 frames of
71 stays) the black title's best is 0.563 too: the ITEM INVENTORY window's title, the same style (black on white).

Needs the client export (tools/cwdata/export.ps1, section "the Lie Detector's windows").
"""
import argparse
import glob
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
UI = Path(r"C:\Users\Yoav\dev\cw-data\export\UI\png\AntiMacro")
FX = ROOT / "tests" / "fixtures"
GOLD = (63, 5)                                    # the gold letters: 63 x 5 px (rows 8..12); sound: 80 x 9
SOUND = (80, 9)
BLACK = (63, 5)                                   # the black letters of 2026-11-28 (rows 10..14)
# name: (the window's picture, the letters' top-left in it, the letters' size)
WINDOWS = {"standby": (FX / "lie_client_standby.png", (105, 8), GOLD),     # the client before 2026-11-28
           "game": (FX / "lie_client_game.png", (188, 8), GOLD),
           "sound": (UI / "soundLieDetector/stanby/backgrnd.png", (14, 12), SOUND),
           "guide": (UI / "lieDetectorStandBy/back.png", (9, 10), BLACK),  # the client since 2026-11-28
           "game2": (UI / "lieDetector/back1.png", (9, 10), BLACK)}
# the new windows, copied beside the tests (tests/test_perception.py pastes them on native frames)
NEW_FIXTURES = {"guide": "lie_client_guide.png", "game2": "lie_client_game2.png"}
SAME_AS = {"standby": "game", "guide": "game2"}   # the same letters: not graded twice
# crops around the letters: (left, top, right, bottom) margins; "bar" = the white bar with its grey borders
# (the right margin stops before "GUIDE")
CROPS = {"m4": (6, 4, 5, 3), "m2": (2, 2, 2, 2), "m1": (1, 1, 1, 2), "bar": (5, 8, 4, 5)}
BACKS = (0, 96, 160, 255)
CHOICE = {"lie_detector_title.npy": ("game", "m1", 96), "lie_detector_sound.npy": ("sound", "m2", 96),
          "lie_detector_black_title.npy": ("game2", "m1", 96)}


def rgba(name):
    return cv2.imread(str(WINDOWS[name][0]), cv2.IMREAD_UNCHANGED)


def blend(bg, fg, x, y):
    """fg (h, w, 4) over bg at (x, y), rounded - the client's alpha blend (to +-1)."""
    out = bg.copy()
    h, w = fg.shape[:2]
    a = fg[..., 3:4].astype(np.float32) / 255
    out[y:y + h, x:x + w] = np.round(fg[..., :3] * a + bg[y:y + h, x:x + w] * (1 - a)).astype(np.uint8)
    return out


def cut(name, crop, back):
    im = rgba(name)
    (lx, ly), (w, h) = WINDOWS[name][1], WINDOWS[name][2]
    l, t, r, b = CROPS[crop]
    x0, y0 = lx - l, max(0, ly - t)
    piece = im[y0:ly + h + b, x0:lx + w + r]
    flat = np.full(piece.shape[:2] + (3,), back, np.uint8)
    return cv2.cvtColor(blend(flat, piece, 0, 0), cv2.COLOR_BGR2GRAY), (x0, y0)


def native_frames(step=1):
    out = []
    for d in sorted(glob.glob(str(ROOT / "runs" / "play" / "20261116_*" / "frames"))):
        out += sorted(glob.glob(d + "/*.png"))[::step]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=int, default=1, help="every n-th native frame for the false scores")
    ap.add_argument("--synth", type=int, default=150, help="native frames to paste each window onto")
    ap.add_argument("--write", action="store_true", help="write CHOICE's templates (no grading)")
    ap.add_argument("--real", nargs="*", default=[], help="more real Lie Detector pictures, scored as they are "
                    "(1:1 grabs of any size, e.g. a desktop screenshot)")
    a = ap.parse_args()
    if a.write:
        for n, k in CHOICE.items():
            for d in (ROOT / "assets", FX):
                np.save(d / n, cut(*k)[0])
            print("wrote", n, k, cut(*k)[0].shape)
        for w, n in NEW_FIXTURES.items():
            cv2.imwrite(str(FX / n), rgba(w))
            print("wrote", n, rgba(w).shape)
        return
    import torch
    from neuro.perception.liedetector import NAMES, GpuLieLook
    dev = torch.device("cuda")
    cands = {}
    for name in WINDOWS:
        if name in SAME_AS:
            continue                                   # standby: stripes differ from game by <= 17 levels; guide = game2
        for crop in CROPS:
            if crop == "bar" and name != "game2":
                continue
            # the new title bar is opaque (alpha 255 on every crop): the backing changes nothing
            for back in ((96,) if name in NEW_FIXTURES else BACKS):
                cands[(name, crop, back)] = cut(name, crop, back)[0]
    old = {n: np.load(ROOT / "assets" / n) for n in NAMES}
    keys = list(cands) + list(old)
    tpls = [cands[k] if k in cands else old[k] for k in keys]
    look = GpuLieLook(tpls, dev)

    def scores(img):
        u8 = torch.from_numpy(np.ascontiguousarray(img)).to(dev)
        r = look.looks(u8)
        return {keys[j]: (s, loc) for s, loc, j in r}

    rng = np.random.default_rng(7)
    frames = native_frames(a.step)
    print(f"{len(cands)} candidates + {len(old)} of today's; {len(frames)} native frames")
    false = {k: 0.0 for k in keys}
    synth = {k: {w: [] for w in WINDOWS} for k in keys}
    pick = set(rng.choice(len(frames), size=min(a.synth, len(frames)), replace=False).tolist())
    wins = {w: rgba(w) for w in WINDOWS}
    for i, p in enumerate(frames):
        img = cv2.imread(p)
        for k, (s, _) in scores(img).items():
            false[k] = max(false[k], s)
        if i in pick:
            for w, fg in wins.items():
                x = int(rng.integers(0, img.shape[1] - fg.shape[1]))
                y = int(rng.integers(0, img.shape[0] - fg.shape[0]))
                for k, (s, _) in scores(blend(img, fg, x, y)).items():
                    synth[k][w].append(s)
        if i % 500 == 0:
            print(f"  {i}/{len(frames)}", flush=True)
    real = {k: [] for k in keys}
    for p in sorted(glob.glob(str(ROOT / "runs" / "*" / "lie*.png"))):
        img = cv2.imread(p)
        if img.shape[:2] != (768, 1366):
            img = cv2.resize(img, (1366, 768), interpolation=cv2.INTER_AREA)
        for k, (s, _) in scores(img).items():
            real[k].append(s)
    for p in a.real:
        for k, (s, loc) in scores(cv2.imread(p)).items():
            real[k].append(s)
            if k in cands:
                print(f"  real {Path(p).name}: {k} {s:.3f} at {loc}")

    def q(v, f):
        return f"{f(v):.3f}" if v else "  -  "
    print("\ncandidate                    false max | synthetic min / p5 / p50 per window (standby, game, sound)"
          " | real: n >= 0.75, best")
    for k in keys:
        cols = " | ".join(f"{q(synth[k][w], min)} {q(synth[k][w], lambda v: np.percentile(v, 5))} "
                          f"{q(synth[k][w], np.median)}" for w in WINDOWS)
        print(f"{str(k):28s} {false[k]:.3f}    | {cols} | {sum(s >= 0.75 for s in real[k])} / {len(real[k])}, "
              f"{max(real[k]):.3f}")


if __name__ == "__main__":
    main()
