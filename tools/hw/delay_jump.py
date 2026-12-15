"""PLAN-second-pc P4's d: a jump press -> the first card frame with the character off the floor, from a run of
`delay.py jump`.

    python tools/hw/delay_jump.py STEM --shot SECOND OUT.png          one frame, to read the name tag's place from
    python tools/hw/delay_jump.py STEM --tag SECOND X Y W H [--scan N]   the numbers

STEM: the run's path without its ending. The character's name tag (its box on one frame, by eye, the character
standing) is looked for in the whole game window on every frame around each press, by its own picture, so the character
may walk. A press counts when the tag's height was at rest in the 0.15 s before it and rose 20 px or more within 0.4 s; the take-off is the first frame with the tag 2 px or more above its
rest, its time that frame's arrival on this PC. `--scan`: the jump key's scan code (default: the key pressed most often).
The presses' time is the hook's call: forward's own part is inside the number, as it is for the player.
"""
import argparse
import collections
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from delay import line  # noqa: E402

W, H = 1920, 1080
GX, GY, GW, GH = 262, 142, 1368, 640                # the game window on the second PC's desktop, without its bottom bars


def luma(path: Path, vf: str, w: int, h: int, start: float = 0.0, n: int = 0):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{start:.5f}"] if start else []) + [
        "-i", str(path), "-vf", vf, "-fps_mode", "passthrough"] + (["-frames:v", str(n)] if n else []) + [
        "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=w * h * 8)
    try:
        while len(b := p.stdout.read(w * h)) == w * h:
            yield np.frombuffer(b, np.uint8).reshape(h, w)
    finally:
        p.kill()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("stem")
    ap.add_argument("--shot", nargs=2, metavar=("SECOND", "OUT.png"))
    ap.add_argument("--tag", nargs=5, type=float, metavar=("SECOND", "X", "Y", "W", "H"))
    ap.add_argument("--scan", type=int, default=0)
    a = ap.parse_args()
    mkv = Path(a.stem + ".mkv")
    if a.shot:
        cv2.imwrite(a.shot[1], next(luma(mkv, "extractplanes=y", W, H, float(a.shot[0]), 1)))
        return 0
    times = np.load(a.stem + ".times.npy")
    d = json.loads(Path(a.stem + ".json").read_text(encoding="utf-8"))
    downs = [c for c in d["hook"] if c[4] and not c[3]]
    scan = a.scan or collections.Counter(c[2] for c in downs).most_common(1)[0][0]
    held, presses = False, []
    for t, _, sc, up, sw in d["hook"]:                # an auto-repeat is a down with the key already down
        if sc == scan and sw:
            if not up and not held:
                presses.append(t)
            held = not up
    sec, x, y, tw, th = a.tag
    x, y, tw, th = int(x), int(y), int(tw), int(th)
    tpl = next(luma(mkv, "extractplanes=y", W, H, sec, 1))[y:y + th, x:x + tw]
    near = np.zeros(len(times) + 60, bool)            # only the frames around a press are looked at
    for t in presses:
        i = int(np.searchsorted(times, t))
        near[max(0, i - 9):i + 24] = True
    ys, score = [], []
    for i, g in enumerate(luma(mkv, f"extractplanes=y,crop={GW}:{GH}:{GX}:{GY}:exact=1", GW, GH)):
        if i >= len(near) or not near[i]:
            ys.append(-1)
            continue
        _, s, _, at = cv2.minMaxLoc(cv2.matchTemplate(g, tpl, cv2.TM_CCOEFF_NORMED))
        ys.append(at[1] if s > 0.6 else -1)
        score.append(s)
    ys, n = np.array(ys), min(len(ys), len(times))
    ys, times = ys[:n], times[:n]
    out, why = [], collections.Counter()
    for t in presses:
        i = int(np.searchsorted(times, t))
        before, after = ys[max(0, i - 9):i], ys[i:i + 24]
        if len(before) < 9 or len(after) < 24 or (before < 0).any() or np.ptp(before) > 1:
            why["not at rest before, or the tag not seen"] += 1
            continue
        rest = int(np.median(before))
        rise = rest - after
        ok = after >= 0
        if not (ok & (rise >= 20)).any():
            why["no jump followed"] += 1
            continue
        k = int(np.argmax(ok & (rise >= 2)))
        out.append((t, times[i + k] - t, int(rise[k])))
    print(f"the key with scan code {scan:#x}: {len(presses)} presses, {len(out)} jumps timed; left out: {dict(why)}; the "
          f"tag's match p10 {np.percentile(score, 10):.2f}")
    print("the hook called -> the take-off frame arrived  " + line([o[1] for o in out]))
    print("the tag's rise on that frame, px: p10 / p50 / p90", np.percentile([o[2] for o in out], (10, 50, 90)))
    Path(a.stem + ".takeoff.json").write_text(json.dumps(out), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
