"""PLAN-card-perception step 2 (first cut): the per-pixel error of every card-model variant against the exact frame.

    python tools/hw/cardsim_pixel.py [CAP] [--n 200]

N frames spread evenly over the capture; per variant (cardsim_model.variants()) and per channel (R, G, B): the
absolute error's mean / p99 / max, over all pixels and split by the pixel's horizontal neighbourhood in the EXACT
frame: "flat" = both horizontal neighbours within 2 levels in every channel, "edge" = one of them differs by > 16 in
some channel (the rest is "mid"). Also the share of pixels changed at all, changed by > 4 in some channel (the scene
model's tolerance, `scene_tol` / the fit's tol = 4) and > 8, and per frame the share > 4 (min / max, which frame).
Output: CORPUS/work/card-sim/pixel_<cap>.json + a printed table.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardsim_model as M  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\card-sim")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap", nargs="?", default="20261126_202434_4#0")
    ap.add_argument("--n", type=int, default=200)
    a = ap.parse_args()
    import frames as rec
    c = rec.clip(a.cap)
    fr = c.frames()
    idx = np.linspace(0, len(fr) - 1, a.n).round().astype(int)
    dev = torch.device("cuda")
    vs = M.variants()
    # per variant, per region (all / flat / mid / edge), per channel: a histogram of the error 0..255
    hist = {v: np.zeros((4, 3, 256), np.int64) for v in vs}
    per_frame = {v: [] for v in vs}
    regions = ("all", "flat", "mid", "edge")
    nreg = np.zeros(4, np.int64)
    for i in idx:
        img = rec.read(c.run, fr[i][1])
        t = torch.from_numpy(img).to(dev)
        ti = t.to(torch.int16)
        dl = torch.zeros_like(ti)
        dr = torch.zeros_like(ti)
        dl[:, 1:] = (ti[:, 1:] - ti[:, :-1]).abs()
        dr[:, :-1] = (ti[:, :-1] - ti[:, 1:]).abs()
        nb = torch.maximum(dl, dr).amax(dim=2)
        masks = [torch.ones_like(nb, dtype=torch.bool), nb <= 2, (nb > 2) & (nb <= 16), nb > 16]
        nreg += np.array([int(m.sum()) for m in masks])
        for v in vs:
            e = (M.card_torch(t, v).to(torch.int16) - ti).abs()          # (H, W, 3) BGR
            for k, m in enumerate(masks):
                ee = e[m]                                                 # (n, 3)
                for ch in range(3):
                    hist[v][k, 2 - ch] += torch.bincount(ee[:, ch].to(torch.int64), minlength=256).cpu().numpy()
            per_frame[v].append(float((e.amax(dim=2) > 4).float().mean()))

    def stats(h):
        n = h.sum()
        cdf = np.cumsum(h) / n
        return {"mean": float((h * np.arange(256)).sum() / n), "p99": int(np.searchsorted(cdf, 0.99)),
                "max": int(np.nonzero(h)[0].max())}
    res = {"cap": a.cap, "frames": [int(fr[i][0]) for i in idx], "pixels": dict(zip(regions, nreg.tolist())), "v": {}}
    for v in vs:
        h = hist[v]
        d = {reg: {ch: stats(h[k, j]) for j, ch in enumerate("RGB")} for k, reg in enumerate(regions)}
        pf = np.array(per_frame[v])
        d["share_gt4_frame"] = {"mean": float(pf.mean()), "min": float(pf.min()), "max": float(pf.max()),
                                "min_frame": int(fr[idx[pf.argmin()]][0]), "max_frame": int(fr[idx[pf.argmax()]][0])}
        res["v"][v] = d
    # the "changed at all / > 4 / > 8" shares need the max over channels: one more pass on a subset (every 4th frame)
    for v in vs:
        ch0 = g4 = g8 = tot = 0
        for i in idx[::4]:
            img = rec.read(c.run, fr[i][1])
            t = torch.from_numpy(img).to(dev)
            e = (M.card_torch(t, v).to(torch.int16) - t.to(torch.int16)).abs().amax(dim=2)
            ch0 += int((e > 0).sum()); g4 += int((e > 4).sum()); g8 += int((e > 8).sum()); tot += e.numel()
        res["v"][v]["share_changed"] = ch0 / tot
        res["v"][v]["share_gt4"] = g4 / tot
        res["v"][v]["share_gt8"] = g8 / tot
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"pixel_{a.cap.replace('#', '_')}.json"
    p.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{a.cap}: {len(idx)} frames; pixels flat {nreg[1] / nreg[0]:.1%}, mid {nreg[2] / nreg[0]:.1%}, "
          f"edge {nreg[3] / nreg[0]:.1%}")
    print(f"{'variant':22s} {'chg':>6s} {'>4':>6s} {'>8':>6s}  " + "  ".join(
        f"{reg}:R/G/B mean|p99|max" for reg in ("flat", "edge")) + "   >4/frame min..max")
    for v in vs:
        d = res["v"][v]

        def cell(reg):
            return " ".join(f"{d[reg][ch]['mean']:.2f}|{d[reg][ch]['p99']}|{d[reg][ch]['max']}" for ch in "RGB")
        pf = d["share_gt4_frame"]
        print(f"{v:22s} {d['share_changed']:6.1%} {d['share_gt4']:6.2%} {d['share_gt8']:6.2%}  {cell('flat'):30s}  "
              f"{cell('edge'):36s}  {pf['min']:.2%}..{pf['max']:.2%}")
    print("->", p)


if __name__ == "__main__":
    main()
