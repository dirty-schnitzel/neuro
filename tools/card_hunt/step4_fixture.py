"""G4's tests on real card frames: 6 whole-desktop frames (the card's YUYV bytes) of the full-desktop recording
`20261222_101349_card` (Henesys Hunting Ground II, the game window at an odd column), kept in the plan's work folder - the
recording itself is cut, filed and deleted by step 4 (C11's answer 3), the tests keep working on these.

    python tools/card_hunt/step4_fixture.py [REC] [--out FILE]   -> work\\card-hunt-plan\\step4\\fixture_101349.npz
                                                                    (raw (6, 1080, 1920, 2) uint8, at (x, y), frames)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))

import frames as fr                                                  # noqa: E402

REC = Path(r"F:\dev\maple-corpus\card\20261222_101349_card")
FIXTURE = Path(r"F:\dev\maple-corpus\work\card-hunt-plan\step4\fixture_101349.npz")
PICK = (0, 600, 1500, 2700, 4200, 5500)                              # frames across the recording (different pictures)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rec", nargs="?", default=str(REC))
    ap.add_argument("--out", default=str(FIXTURE))
    a = ap.parse_args()
    v = fr.Video(Path(a.rec))
    raw = np.stack([v.raw(i) for i in PICK])
    at = v.card.window(v.n[PICK[0]])
    v.close()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out, raw=raw, at=np.array(at), frames=np.array(PICK))
    print(f"{len(PICK)} frames, the window at {at} -> {a.out} ({Path(a.out).stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
