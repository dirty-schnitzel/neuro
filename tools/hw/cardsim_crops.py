"""PLAN-card-perception step 2 (first cut): example crops, the exact frame beside the card-model frame (and their error).

    python tools/hw/cardsim_crops.py CAP VARIANT OUT.png  N:X,Y,W,H[:label]  [N:X,Y,W,H[:label] ...]  [--zoom 4]

Each crop is one row: exact | simulated | |difference| x 8 (max over channels), zoomed (nearest). Screen px.
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardsim_model as M  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("variant")
    ap.add_argument("out")
    ap.add_argument("crops", nargs="+")
    ap.add_argument("--zoom", type=int, default=4)
    a = ap.parse_args()
    import frames as rec
    c = rec.clip(a.cap)
    rows = []
    for spec in a.crops:
        parts = spec.split(":")
        n = int(parts[0])
        x, y, w, h = (int(v) for v in parts[1].split(","))
        label = parts[2] if len(parts) > 2 else ""
        img = rec.read(c.run, rec.name_of(n))
        sim = M.card_np(img, a.variant)
        x0, y0 = max(0, x), max(0, y)
        e, s = img[y0:y + h, x0:x + w], sim[y0:y + h, x0:x + w]
        d = np.clip(np.abs(e.astype(int) - s.astype(int)).max(axis=2) * 8, 0, 255).astype(np.uint8)
        d = cv2.cvtColor(d, cv2.COLOR_GRAY2BGR)
        sep = np.full((e.shape[0], 2, 3), (0, 0, 255), np.uint8)
        row = np.hstack([e, sep, s, sep, d])
        row = cv2.resize(row, None, fx=a.zoom, fy=a.zoom, interpolation=cv2.INTER_NEAREST)
        bar = np.zeros((18, row.shape[1], 3), np.uint8)
        cv2.putText(bar, f"frame {n} ({x},{y},{w},{h}) {label} | exact | {a.variant} | err x8", (3, 13),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        rows.append(np.vstack([bar, row]))
    wmax = max(r.shape[1] for r in rows)
    rows = [np.hstack([r, np.zeros((r.shape[0], wmax - r.shape[1], 3), np.uint8)]) for r in rows]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(a.out, np.vstack(rows))
    print("->", a.out)


if __name__ == "__main__":
    main()
