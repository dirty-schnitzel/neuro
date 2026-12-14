"""PLAN-wide-view M5: synthetic 1920x1080 frames from real 1366x768 ones (no real wide frame exists yet).

For each chosen frame of a capture (its scene camera C and the movers' places from the kept replay,
CORPUS/work/SESSION#K/track/): the scene model is rendered for a W x (H - 68) view at C' = C - (DXP, DY_PASTE)
(the prototype copy with NEURO_SCREEN=WxH: its WOFF = W / 2, HOFF = 468 + DY_PASTE, so the parallax backgrounds of the
render line up with the pasted frame), and the real frame's play area (1366 x 700) is pasted at (DXP, DY_PASTE),
DXP = (W - 1366) / 2: the centre holds the real mobs, players, effects and us, the border real scenery (no mobs).
The pasted frame's own UI rectangles (minimap, quest helper, quickslots) are replaced by the render first; the UI
goes where the prototype's hud.UI_RECTS put it: the minimap block top-left, the quest helper top-right, the
quickslots and the status bar (rows 700-768) at the bottom left (the bar's columns 812-1366 repeated to fill the
width). Weather clouds are NOT drawn into the border (only the pasted centre has them).

    python tools/wide/m5_synth.py --proto PROTO --cap SESSION#K --tag NAME [--size 1920x1080] [--dy 312]
                                  [--busy 150 --quiet 150] [--every 2]

Writes CORPUS/work/wide-view-plan/m5/frames/<tag>_<W>x<H>_dy<DY>/ (the wide frames) and <tag>_1366x768/ (the same
frames as recorded), each with manifest.json (map, size, hoff, self_tag, per frame: file, t, n, C, run). Frames:
two runs of `--busy` / `--quiet` frames taking every `--every`-th recorded frame (2 = the live bot's 30 a second):
the busy run = the window with the most fit mobs + D's patch area, the quiet one = the fewest, both with a camera
on every frame.
"""
import argparse
import json
import os
import pickle
import sys
from pathlib import Path

OUT = Path(r"F:\dev\maple-corpus\work\wide-view-plan\m5\frames")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proto", required=True, type=Path)
    ap.add_argument("--cap", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--dy", type=int, default=None, help="rows above the pasted 700 (default: H - 768 = bottom)")
    ap.add_argument("--busy", type=int, default=150)
    ap.add_argument("--quiet", type=int, default=150)
    ap.add_argument("--every", type=int, default=2)
    ap.add_argument("--chunks", type=int, default=6, help="kept-replay chunks searched for the runs")
    a = ap.parse_args()
    W, H = (int(v) for v in a.size.lower().split("x"))
    dy = (H - 768) if a.dy is None else a.dy
    dxp = (W - 1366) // 2
    os.environ["NEURO_SCREEN"] = a.size
    os.environ["NEURO_HOFF"] = str(468 + dy)
    sys.path.insert(0, str(a.proto))
    sys.path.insert(0, str(a.proto / "tools" / "perc"))
    import cv2
    import numpy as np
    import torch
    import frames as rec
    from neuro import screen
    from neuro.perception import hud
    from neuro.scene import Scene
    from neuro.nav.localize import MinimapLocator
    from neuro.config import Config
    assert (screen.W, screen.H, screen.HOFF) == (W, H, 468 + dy), (screen.W, screen.H, screen.HOFF)
    PH = H - 68

    c = rec.clip(a.cap, False, "wide/m5_synth.py")
    kept = c.out / "track"
    meta = json.loads((kept / "meta.json").read_text(encoding="utf-8"))
    summ = []                                   # (n, frame, t, C, score, movers X)
    for k in range(min(a.chunks, meta["chunks"])):
        for r in pickle.loads((kept / f"rows_{k:03d}.pkl").read_bytes()):
            f = r["facts"]
            area = sum(p[4] for p in (f.get("patches") or []))
            X = {int(m[0]): m[1] for m in (f.get("movers") or [])}
            summ.append((r["n"], r["frame"], r["t"], r["C"], len(f.get("fit") or []) + area / 20000.0, X))
    span = max(a.busy, a.quiet) * a.every
    sc = np.array([s[4] for s in summ])
    okc = np.array([s[3] is not None for s in summ], float)
    win = np.convolve(sc, np.ones(span), "valid") / span
    full = np.convolve(okc, np.ones(span), "valid") >= span - 0.5
    # consecutive frame numbers (no hole) inside the window
    ns = np.array([s[0] for s in summ])
    cont = (ns[span - 1:] - ns[:len(ns) - span + 1]) == span - 1
    good = full & cont
    ib = int(np.argmax(np.where(good, win, -1e9)))
    far = np.abs(np.arange(len(win)) - ib) > span                     # the quiet run elsewhere
    iq = int(np.argmin(np.where(good & far, win, 1e9)))
    runs = [("busy", ib, a.busy), ("quiet", iq, a.quiet)]
    print(f"{a.cap}: busy run from frame {summ[ib][0]} (mean score {win[ib]:.2f}), quiet from {summ[iq][0]} "
          f"(mean {win[iq]:.2f})", flush=True)

    scene = Scene.load(c.map_id)
    assert (scene.woff, scene.hoff) == (screen.WOFF, screen.HOFF)
    cfg = Config()
    loc = MinimapLocator.for_map(c.map_id, Path(a.proto) / "assets" / "mcw", cfg.nav) \
        if hasattr(MinimapLocator, "for_map") else None
    tag = a.tag
    dw = OUT / f"{tag}_{W}x{H}_dy{dy}"
    dn = OUT / f"{tag}_1366x768"
    dw.mkdir(parents=True, exist_ok=True)
    dn.mkdir(parents=True, exist_ok=True)
    selftag = c.out / "self_tag_gray.npy"
    man_w = {"map": c.map_id, "cap": a.cap, "size": [W, H], "hoff": 468 + dy, "dy_paste": dy, "dx_paste": dxp,
             "self_tag": str(selftag) if selftag.exists() else None, "frames": []}
    man_n = {"map": c.map_id, "cap": a.cap, "size": [1366, 768], "hoff": 468, "self_tag": man_w["self_tag"],
             "frames": []}
    mm = None
    i = 0
    for name, start, count in runs:
        for j in range(count):
            n, fname, t, C, _, X = summ[start + j * a.every]
            img = rec.read(c.run, fname, rec.xshift(c.run))
            if mm is None:                                                # the minimap's rectangle, once
                if loc is not None and loc.calibrate(img) and loc.window is not None:
                    mm = hud.minimap_rect(loc.window)
                else:
                    mm = (0, 0, 215, 195)
                man_w["minimap"] = man_n["minimap"] = list(mm)
                print(f"  minimap rect {mm}", flush=True)
            Cw = (C[0] - dxp, C[1] - dy)
            exp, _known = scene.expected(Cw, w=W, h=PH, X=X)
            ren = exp.round().clamp(0, 255).to(torch.uint8).cpu().numpy()
            out = np.zeros((H, W, 3), np.uint8)
            out[:PH] = ren
            P = img[:700].copy()
            for x0, y0, x1, y1 in (mm, (1140, 45, 1366, 160), (930, 620, 1085, 700)):
                P[y0:y1, x0:x1] = ren[y0 + dy:y1 + dy, x0 + dxp:x1 + dxp]
            out[dy:dy + 700, dxp:dxp + 1366] = P
            x1, y1 = mm[2], mm[3]
            out[:y1, :x1] = img[:y1, :x1]                                 # the minimap block, top-left
            out[45:160, W - 226:W] = img[45:160, 1140:1366]               # the quest helper, top-right
            DY = H - 768
            out[620 + DY:705 + DY, 930:1085] = img[620:705, 930:1085]     # the quickslots
            out[H - 68:H, :1366] = img[700:768]                           # the status bar ...
            fill = img[700:768, 812:1366]
            x = 1366
            while x < W:
                w = min(W - x, fill.shape[1])
                out[H - 68:H, x:x + w] = fill[:, :w]
                x += w
            fn = f"{i:04d}_{n}.png"
            cv2.imwrite(str(dw / fn), out, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            cv2.imwrite(str(dn / fn), img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            row = {"file": fn, "t": t, "n": n, "C": list(C), "run": name}
            man_n["frames"].append(row)
            man_w["frames"].append({**row, "C": [Cw[0], Cw[1]]})
            i += 1
        print(f"  {name}: {count} frames", flush=True)
    for d, m in ((dw, man_w), (dn, man_n)):
        (d / "manifest.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(f"-> {dw}\n-> {dn}")


if __name__ == "__main__":
    main()
