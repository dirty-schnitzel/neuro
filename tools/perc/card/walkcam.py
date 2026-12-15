"""The camera and the explained share on a whole card recording, map by map (PLAN-card-perception question 4).

    python tools/perc/card/walkcam.py walk3 [--step 6] [--out NAME]

A stay = the frames between two dark (loading) stretches. Its map: nav.identify on the BGR picture of a few frames (the
minimap must be open; else --maps "0:ID,1:ID"). The camera's first place: the whole map searched; then SceneCamera's
own loop (frame after frame, as live). Per frame: found, share of landmarks, the share of the world's known pixels the
scene explains at tolerance 2 / 3 / 4, the known share. Output work/card-perception/walkcam_<file>.json."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cardperc import ROOT, Card, CardMovers, CardScene  # noqa: E402
import footage  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.nav.identify import MapIdentifier  # noqa: E402
from neuro.nav.localize import find_window  # noqa: E402
from neuro.perception import hud  # noqa: E402
from neuro.scene import PLAY_H, Scene, SceneCamera  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\card-perception")


def first_camera(cs, k, ui, tol):
    s, best = cs.s, None
    for cy in range(s.y0 - 90, s.y0 + max(91, s.meta["h"] - 500), 90):
        for cx in range(s.x0 - 90, s.x0 + max(91, s.meta["w"] - 1100), 90):
            r = cs.register(k, (cx, cy), 48, tol, PLAY_H, ui)
            if r is not None and (best is None or r[1] > best[1]):
                best = r
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--step", type=int, default=6)
    ap.add_argument("--tol", type=float, default=3.0)
    ap.add_argument("--maps", default="")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--n", type=int, default=10 ** 9)
    a = ap.parse_args()
    given = {int(x.split(":")[0]): int(x.split(":")[1]) for x in a.maps.split(",") if x}
    card = Card()
    ident = MapIdentifier.load(ROOT / "assets" / "mcw")
    stays, cur, buf = [], None, []
    n_frames = {"walk3": 50738, "farm2": 21780}[a.file]
    for n, K in footage.frames(a.file, a.first, min(a.n, (n_frames - a.first) // a.step), a.step):
        dark = K[:700, :, 0].mean() < 30
        if dark:
            cur = None
            continue
        if cur is None:
            cur = {"first": n, "map": None, "rows": [], "tries": 0}
            stays.append(cur)
            cs = cam = None
            if len(stays) - 1 in given:
                cur["map"] = given[len(stays) - 1]
        cur["last"] = n
        k = torch.from_numpy(K).cuda()
        if cur["map"] is None:
            if cur["tries"] > 400 or (n // a.step) % 3:
                continue
            cur["tries"] += 1
            m = ident.identify([card.to_bgr_gpu(k).cpu().numpy()])
            if m is None or m.map_id is None:
                continue
            cur["map"] = int(m.map_id)
            print(len(stays) - 1, "from", n, "map", cur["map"], flush=True)
        if cs is None:
            if not Scene.have(cur["map"]):
                cur["why"] = "no scene"
                continue
            sc = Scene.load(cur["map"])
            cs = CardScene(sc, card)
            cur["clean"], cur["cloud"] = bool(sc.clean), sc.meta.get("cloud", 0)
            mv = CardMovers(cs, card, Config().perception, a.tol) if any(b.get("mover") is not None for b, _ in sc.backs) else None
            cam = SceneCamera(cs, tol=a.tol)
        win = find_window(card.to_bgr_gpu(k[:260, :420]).cpu().numpy()) if n % 60 == 0 or "mm" not in cur else None
        if win is not None:
            cur["mm"] = hud.minimap_rect(win)
        uin = hud.ui_mask((768, 1366), cur.get("mm"))
        ui = torch.from_numpy(uin[:PLAY_H] > 0).cuda()
        if cam.C is None:
            r = first_camera(cs, k, ui, a.tol)
            cur.setdefault("first_tries", []).append((n, None if r is None else round(r[1], 3)))
            if r is None or r[1] < 0.2:
                continue
            cam.C = r[0]
        C = cam.update(k, mask=uin)
        if C is None:
            cur["rows"].append((n, None, None, None, None, None, None))
            continue
        X = mv.update(k, C, n / 60.0) if mv is not None else None
        EK, known = cs.expected(C, X=X)
        d = (k[:PLAY_H].float() - EK).abs().amax(2)
        w = known & ui
        tot = float(w.sum())
        ex = [round(float(((d <= t) & w).sum()) / max(1, tot), 4) for t in (2, 3, 4)]
        cur["rows"].append((n, C, round(cam.share, 3), *ex, round(tot / float(ui.sum()), 4)))
    for i, s in enumerate(stays):
        R = [r for r in s["rows"] if r[1] is not None]
        line = f"stay {i:2d} s {s['first'] / 60:6.1f}-{s['last'] / 60:6.1f} map {s['map']} clean {s.get('clean')} cloud {s.get('cloud')} "
        if R:
            sh, e3, kn = (np.array([r[j] for r in R]) for j in (2, 4, 6))
            line += (f"frames {len(s['rows'])} found {len(R)} share p1/p50 {np.percentile(sh, 1):.2f}/{np.median(sh):.2f} "
                     f"explained@3 p1/p50 {np.percentile(e3, 1):.3f}/{np.median(e3):.3f} known p50 {np.median(kn):.3f}")
        print(line, s.get("why", ""), (s.get("first_tries") or [])[:4])
    (OUT / f"walkcam_{a.file}.json").write_text(json.dumps(stays, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
