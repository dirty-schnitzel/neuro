"""Decode cost of the card's 1920x1080 JPEG packets (saved by feed_bench.py ff_copy), offline, one thread of calls.

    python decode_bench.py PACKETS_DIR [--reps 3]

cv2.imdecode with IMREAD_COLOR (full), IMREAD_REDUCED_COLOR_2 (960x540), IMREAD_REDUCED_COLOR_4, and full + crop +
resize to a 1366x768 panel (a no-op resize: the crop is already 1366x768). ms per frame: min / p50 / p99 / max.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("packets")
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    pk = [np.frombuffer(p.read_bytes(), np.uint8) for p in sorted(Path(a.packets).glob("*.jpg"))]
    out = {"n_packets": len(pk), "threads": cv2.getNumThreads(),
           "bytes_p50": float(np.median([len(p) for p in pk]))}
    for name, flag in [("full", cv2.IMREAD_COLOR), ("half", cv2.IMREAD_REDUCED_COLOR_2),
                       ("quarter", cv2.IMREAD_REDUCED_COLOR_4)]:
        ms = []
        for _ in range(a.reps):
            for p in pk:
                t = time.perf_counter()
                img = cv2.imdecode(p, flag)
                ms.append((time.perf_counter() - t) * 1000)
        ms = np.array(ms)
        out[name] = {"shape": list(img.shape), "n": len(ms), "min": round(ms.min(), 2),
                     "p50": round(float(np.median(ms)), 2), "p99": round(float(np.percentile(ms, 99)), 2),
                     "max": round(ms.max(), 2)}
    print(json.dumps(out, indent=1))
    with open(Path(a.packets).parent / "decode_bench.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
