"""PLAN-card-perception (rewrite), the damage measurement: the Lie Detector's score on the bank's real Lie Detector
sections (CORPUS/lie/*, frames.py Video) through the card (cardsim_model: `exact`, `p1-lin`, `p1u-lin`).

    python tools/hw/card_damage_lie.py [--every 6] [--variants exact,p1-lin,p1u-lin]

Every `every`-th frame of each section, LieDetector.score (cv2, the same score the GPU look gives) on each variant.
Frames inside lie.json's `seen_frames` = "on"; the rest of the section = "off" (the seconds before / after: the best
false score there is reported beside the replays' frames without one). The bar is config's 0.75.
Output: CARDSIM_ROOT (or card-sim)/lie_scores.json + a printed table (min / p10 / p50 of "on", frames under the bar,
best "off").
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardsim_model as M  # noqa: E402

LIE = Path(r"F:\dev\maple-corpus\lie")
OUT = Path(os.environ.get("CARDSIM_ROOT", r"F:\dev\maple-corpus\work\card-sim"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=int, default=6)
    ap.add_argument("--variants", default="exact,p1-lin,p1u-lin")
    a = ap.parse_args()
    import frames as rec
    from neuro.config import Config
    from neuro.perception.liedetector import LieDetector
    bar = 0.75
    ld = LieDetector.load(ROOT / "assets", min_score=bar, background=False)
    vs = a.variants.split(",")
    res = {"bar": bar, "every": a.every, "sections": {}}
    for d in sorted(p for p in LIE.iterdir() if p.is_dir()):
        meta = json.loads((d / "lie.json").read_text(encoding="utf-8"))
        s0, s1 = meta["seen_frames"]
        v = rec.Video(d)
        sec = {k: {"on": [], "off": []} for k in vs}
        for i in range(0, len(v), a.every):
            img = v.frame(i)
            if img is None:
                continue
            img = rec.unshift(img, rec.xshift(d))
            on = s0 <= v.n[i] <= s1
            for k in vs:
                s, loc = ld.score(M.card(img, k))
                sec[k]["on" if on else "off"].append((v.n[i], round(s, 4), loc))
        res["sections"][d.name] = sec
        for k in vs:
            on = np.array([x[1] for x in sec[k]["on"]])
            off = np.array([x[1] for x in sec[k]["off"]])
            print(f"{d.name[:48]:48s} {k:8s} on n={len(on)} min {on.min():.3f} p10 {np.percentile(on, 10):.3f} "
                  f"p50 {np.median(on):.3f} under {bar}: {int((on < bar).sum())} | off n={len(off)} best "
                  f"{(off.max() if len(off) else float('nan')):.3f}", flush=True)
        v.close()
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "lie_scores.json"
    p.write_text(json.dumps(res), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
