"""PLAN-damage, the throw on slopes: THE DRAWN NUMBERS of a user capture, frame by frame - close_look.py's `lines`
(every red / violet damage line the game draws; its docstring holds the definitions) run over the capture's video,
written to this measurement's own folder (never step2b1's). No GPU: the video is decoded on the CPU (13,000 frames ~
4 minutes).

    python tools/brain/damage_slope_look.py CAP [--every N]
        -> CORPUS/work/utility-plan/damage/slope/<cap>_lines.pkl   [(frame n, t, [(colour, x0, y0, x1, y1, glyphs,
           area)])] - refuses to overwrite an existing file

The capture must have a kept replay (dump.py) for damage_slope.py to read the mobs; this script needs only the video.
"""
import argparse
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import close_lib as L  # noqa: E402  (sys.path for tools/perc, BRAIN_NOCACHE)
import close_look as CL  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "damage" / "slope"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("--every", type=int, default=1)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{a.cap.replace('#', '_')}_lines.pkl"
    if p.exists():
        sys.exit(f"{p} exists: not overwritten")
    res = CL.run_cap(a.cap, 0.0, 1e9, a.every)
    p.write_bytes(pickle.dumps(res, protocol=pickle.HIGHEST_PROTOCOL))
    print(f"{len(res)} frames, {sum(len(x[2] or []) for x in res)} lines -> {p}")


if __name__ == "__main__":
    main()
