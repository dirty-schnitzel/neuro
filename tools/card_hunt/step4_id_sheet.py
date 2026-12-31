"""G4's first row, by eye: per card recording two looks the identifier named (step4_identify.py's way: K back to BGR)
and every look it named nothing or not the recording's usual map - the frame at a third of its size with the minimap
corner 1:1 and what was named.

    python tools/card_hunt/step4_id_sheet.py [--every 10] [--out DIR] [REC ...]   -> OUT/id_sheet_<k>.png
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

import corpus                                                        # noqa: E402
import frames as fr                                                  # noqa: E402
from neuro.card.space import Card                                    # noqa: E402
from neuro.nav.identify import MapIdentifier                         # noqa: E402

CARD = Path(r"F:\dev\maple-corpus\card")


def tile(bgr, text):
    small = cv2.resize(bgr, (455, 256), interpolation=cv2.INTER_AREA)
    corner = bgr[:256, :300]
    t = np.zeros((256, 455 + 300, 3), np.uint8)
    t[:, :455], t[:, 455:] = small, corner
    cv2.rectangle(t, (0, 0), (754, 16), (0, 0, 0), -1)
    cv2.putText(t, text[:110], (4, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recs", nargs="*")
    ap.add_argument("--every", type=float, default=10.0)
    ap.add_argument("--out", default=r"F:\dev\maple-corpus\work\card-hunt-plan\step4")
    a = ap.parse_args()
    out = Path(a.out)
    ident = MapIdentifier.load(ROOT / "assets" / "mcw")
    card = Card(0, dev="cpu")
    recs = [Path(r) for r in a.recs] or sorted(p for p in CARD.iterdir() if p.is_dir())
    tiles = []
    for run in recs:
        if not json.loads((run / "video.json").read_text(encoding="utf-8")).get("closed"):
            continue
        v = fr.Video(run)
        got = []
        for i in range(0, len(v), max(1, round(a.every * 60))):
            k = v.frame(i)
            if k is not None:
                bgr = card.to_bgr(k)
                got.append((i, bgr, ident.identify([bgr]).map_id))
        v.close()
        usual = Counter(m for _, _, m in got if m is not None).most_common(1)
        usual = usual[0][0] if usual else None
        named = [g for g in got if g[2] == usual]
        pick = named[:1] + named[-1:] + [g for g in got if g[2] != usual]
        for i, bgr, m in pick:
            tiles.append(tile(bgr, f"{run.name} video frame {i}: {m} {corpus.map_name(m) if m else 'NO NAME'}"))
    for k in range(0, len(tiles), 8):
        cv2.imwrite(str(out / f"id_sheet_{k // 8}.png"), np.vstack(tiles[k:k + 8]))
    print(len(tiles), "tiles ->", out)


if __name__ == "__main__":
    main()
