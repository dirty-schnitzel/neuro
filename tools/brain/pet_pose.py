"""When does the pet look sad? The pet's pose in card recordings, looked at a few times a minute (PLAN-utility step 5c: its offline
gate compares the calculated fullness with the poses seen on video). The bot itself never looks at the pet.

    python tools/brain/pet_pose.py SESSION [SESSION ...] [--every 40] [--pet 5000004] [--out FILE.jsonl]

SESSION = the beginning of a recording's name in the bank (20261229_1201). One line a recording: the minute, the pose, its
error; HUNGRY = the client's own `hungry` picture (the ears down, the body flat).
How: three keyframes (2 s apart) at every place; the standing and the hungry pose matched at half size give the candidates, each is
matched again at full size with every pose, and the best one counts under ERR. Measured 2026-12-29 on five recordings: a true
match 10-13 through the card, no false HUNGRY. The pet is hidden behind grass, mobs and effects on many looks: no line
for a minute says nothing. Reads the video by seeking, at idle priority with 3 workers: about 1.5 places a second.
"""
import argparse
import ctypes
import glob
import json
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools" / "perc")]
import frames as fr  # noqa: E402
from neuro import config  # noqa: E402

PETS = Path("C:/Users/Yoav/dev/cw-data/export/Pet/png")             # the client's pictures (CLAUDE.md, "Client export")
POSES = {"stand0": (0,), "stand1": (1,), "move": (0, 1, 2), "rest0": (0, 2), "jump": (0,), "hungry": (0,), "cry": (0,)}
FIRST = ("stand0", "hungry")        # matched at half size, for the candidates
ERR = 24.0                          # the largest root mean square error of a match, grey levels
W, H, PLAY = 1366, 768, 700         # the picture, the rows above the status bar
CHUNK = 300                         # seconds in one video file
IDLE = 0x40                         # IDLE_PRIORITY_CLASS


def templates(pet: str) -> tuple:
    """([half size, FIRST's poses], [full size, all]) as (pose, picture, mask, the mask's sum), both ways round."""
    half, full = [], []
    for pose, ks in POSES.items():
        for k in ks:
            im = cv2.imread(str(PETS / pet / pose / f"{k}.png"), cv2.IMREAD_UNCHANGED)
            if im is None:
                continue                                            # (not every pet has every pose)
            for j in (im, im[:, ::-1]):
                full.append((pose, *_masked(j)))
                if pose in FIRST:
                    h, w = j.shape[0] // 2 * 2, j.shape[1] // 2 * 2
                    half.append((pose, *_masked(cv2.resize(j[:h, :w], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))))
    if not any(t[0] == "hungry" for t in full):
        raise SystemExit(f"no `hungry` picture of the pet {pet} in {PETS}")
    return half, full


def _masked(im: np.ndarray) -> tuple:
    m = (im[..., 3] > 200).astype(np.float32)
    return im[..., :3].astype(np.float32), cv2.merge([m] * 3), float(m.sum() * 3)


def pose_of(pic: np.ndarray, half: list, full: list) -> tuple | None:
    """(pose, its error) of the pet on a BGR picture's play area, or None: not seen."""
    pic = pic.astype(np.float32)
    small = cv2.resize(pic, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    spots = []
    for _, t, m, _ in half:
        r = cv2.matchTemplate(small, t, cv2.TM_SQDIFF, mask=m)
        for _ in range(4):
            _, _, (x, y), _ = cv2.minMaxLoc(r)
            r[max(0, y - 8):y + 9, max(0, x - 8):x + 9] = 1e12
            if not any(abs(2 * x - p) < 8 and abs(2 * y - q) < 8 for p, q in spots):
                spots.append((2 * x, 2 * y))
    best = None
    for x, y in spots:
        w = pic[max(0, y - 16):y + 70, max(0, x - 16):x + 80]
        for pose, t, m, n in full:
            if w.shape[0] >= t.shape[0] and w.shape[1] >= t.shape[1]:
                e = (max(0.0, float(cv2.matchTemplate(w, t, cv2.TM_SQDIFF, mask=m).min())) / n) ** .5
                if best is None or e < best[1]:
                    best = (pose, round(e, 1))
    return best if best is not None and best[1] < ERR else None


def look(job: tuple) -> tuple:
    file, off, session, t, pet = job
    cv2.setNumThreads(1)
    half, full = templates(pet)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-skip_frame", "nokey", "-ss", str(off), "-i", file, "-frames:v", "3",
                          "-vsync", "0", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, creationflags=IDLE).stdout
    n = W * H * 3
    seen = [pose_of(fr.card_bgr(np.frombuffer(raw, np.uint8, n, i * n).reshape(H, W, 3))[:PLAY], half, full) for i in range(len(raw) // n)]
    return session, t, [s for s in seen if s]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("--every", type=int, default=40, help="seconds between two places")
    ap.add_argument("--pet", default="5000004", help="the pet's id in the client files (5000004 = Black Kitty)")
    ap.add_argument("--out", help="every place's line as JSON, written as it comes")
    a = ap.parse_args()
    k = ctypes.windll.kernel32
    k.SetPriorityClass.argtypes, k.GetCurrentProcess.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.c_void_p
    k.SetPriorityClass(k.GetCurrentProcess(), IDLE)
    bank, jobs = Path(config.CORPUS), []
    for line in (bank / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if d.get("by") != "card" or not d["session"].startswith(tuple(a.sessions)):
            continue
        files = sorted(glob.glob(glob.escape(str(bank / d["path"])) + "/*.mkv"))
        for t in range(2, int(d["minutes"] * 60) - 6, a.every):
            if t // CHUNK < len(files):
                jobs.append((files[t // CHUNK], t % CHUNK, d["seg"], t, a.pet))
    print(f"{len(jobs)} places", flush=True)
    seen, out = defaultdict(list), open(a.out, "w", encoding="utf-8") if a.out else None
    with ProcessPoolExecutor(3) as ex:
        for f in as_completed([ex.submit(look, j) for j in jobs]):
            s, t, poses = f.result()
            seen[s].append((t, poses))
            if out:
                out.write(json.dumps([s, t, poses]) + "\n")
                out.flush()
    if out:
        out.close()
    for s, rows in sorted(seen.items()):
        rows = [(t, p) for t, p in sorted(rows) if p]
        print(f"{s}: seen at {len(rows)} places, sad at {sum(any(q[0] == 'hungry' for q in p) for _, p in rows)}")
        print("  " + "  ".join(f"{t / 60:.1f}:" + ",".join(f"{'HUNGRY' if q == 'hungry' else q}({e:.0f})" for q, e in p) for t, p in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
