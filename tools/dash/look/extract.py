"""Native frames for the dashboard's palette (PLAN-dashboard, the look): N frames spread evenly over each capture,
read through tools/perc/frames.py (the column error undone), written as PNG to
F:\\dev\\maple-corpus\\work\\dashboard-plan\\look\\frames\\<capture with # as _>_<frame>.png. Reads the bank only.

    .venv\\Scripts\\python tools\\dash\\look\\extract.py [--n 12] [CAPTURE ...]
"""
import argparse
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import frames as fr  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\dashboard-plan\look\frames")
CAPS = ["20261210_001917_1#0", "20261210_103325_2#0", "20261121_000219_2#0", "20261128_194822_4#0"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caps", nargs="*", default=CAPS)
    ap.add_argument("--n", type=int, default=12)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for cap in a.caps:
        c = fr.clip(cap, tool="dash-look")
        names = fr.saved(c.run)
        step = max(1, len(names) // a.n)
        picks = names[step // 2::step][:a.n]
        for _n, nm, _t in picks:
            p = OUT / f"{cap.replace('#', '_')}_{Path(nm).stem}.png"
            if p.exists():
                continue
            img = fr.read(c.run, nm)
            if img is None or img.shape[:2] != (768, 1366):
                print("skip", cap, nm, None if img is None else img.shape)
                continue
            cv2.imwrite(str(p), img)
        print(cap, len(names), "frames; took", len(picks))


if __name__ == "__main__":
    main()
