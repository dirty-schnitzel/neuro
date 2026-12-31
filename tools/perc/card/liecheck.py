"""The Lie Detector on the bank's real sections (CORPUS/lie), natively and through the card, look by look.

    python tools/perc/card/liecheck.py [--every 6]

Each picture's best title score by the live look (liedetector.GpuLieLook) on the native frame, and on the BGR made back from
the card's exact picture of it (neuro/card/perceiver.py's way), at both window parities. Frames inside lie.json's
`seen_frames` = on. Printed per section: the lowest score while on, how many looks under the bar, the best score while off,
the looks on which the card's answer (seen / not seen) is another than the native one's."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardperc  # noqa: E402  (puts the repo's tool folders on sys.path)
import frames as rec  # noqa: E402

LIE = Path(r"F:\dev\maple-corpus\lie")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=int, default=6)
    a = ap.parse_args()
    import torch
    from neuro.perception.liedetector import LieDetector
    ld = LieDetector.load(cardperc.ROOT / "assets", background=False)
    ld.use_gpu(torch.device("cuda"))
    cards = {x: cardperc.Card(x) for x in (263, 276)}
    tot = {}
    for d in sorted(p for p in LIE.iterdir() if p.is_dir()):
        s0, s1 = json.loads((d / "lie.json").read_text(encoding="utf-8"))["seen_frames"]
        v = rec.Video(d)
        S = {"native": [], 263: [], 276: []}
        on = []
        for i in range(0, len(v), a.every):
            img = v.frame(i)
            if img is None or img.shape[:2] != (768, 1366):
                continue
            img = np.ascontiguousarray(rec.unshift(img, rec.xshift(d)))
            on.append(s0 <= v.n[i] <= s1)
            S["native"].append(ld.gpu.look(torch.from_numpy(img).cuda())[0])
            for x, c in cards.items():
                S[x].append(ld.gpu.look(c.to_bgr_gpu(c.sim(img)))[0])
        v.close()
        on, nat = np.array(on), np.array(S["native"])
        for k, s in S.items():
            s = np.array(s)
            other = int(((s >= ld.min_score) != (nat >= ld.min_score)).sum())
            tot[k] = tot.get(k, 0) + other
            print(f"{d.name[:44]:44s} {str(k):6s} on {int(on.sum()):3d}: min {s[on].min():.3f} p50 {np.median(s[on]):.3f} under "
                  f"{ld.min_score}: {int((s[on] < ld.min_score).sum())} | off {int((~on).sum()):3d}: best "
                  f"{s[~on].max() if (~on).any() else float('nan'):.3f} | another answer than native: {other}", flush=True)
    print("looks with another answer than native:", tot)


if __name__ == "__main__":
    main()
