"""PLAN-card-perception step 2 (first cut), a diagnostic of the scene camera on card-model frames: the share of the
scene model's landmarks that match at the TRUE camera (the exact kept replay's C), per variant and per tolerance -
Scene.register called directly (radius 0 = the true camera only; radius 12 = the best offset near it and how far off).

    python tools/hw/cardsim_landmarks.py [CAP] [--n 60] [--variants a,b,...] [--kept NAME]

--kept: the exact replay whose C is the true camera (default `track`; a card-sim dump NAME: its folder under SIM).

Nothing in the Perceiver is changed or run: this only says how far the landmark test is from its min_share (0.2) on
these frames, and at which tolerance it would hold. No UI mask (the play area, rows 0-699, minimap included).
Output: CORPUS/work/card-sim/landmarks_<cap>.json + a printed table.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "track"))
sys.path.insert(0, str(ROOT / "tools" / "perc" / "replay"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cardsim_model as M  # noqa: E402
from cardsim_dump import SIM  # noqa: E402

TOLS = (4, 6, 8, 12, 16, 24, 30)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap", nargs="?", default="20261126_202434_4#0")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--variants", default=None)
    ap.add_argument("--kept", default="track")
    a = ap.parse_args()
    import dump
    import frames as rec
    import run as replay
    from cardsim_dump import kept_dir
    if a.kept != "track":
        dump.KEPT = str(kept_dir(a.kept, a.cap))
    c = rec.clip(a.cap)
    rows = [r for r in dump.rows(a.cap) if r["C"] is not None]
    pick = [rows[i] for i in np.linspace(0, len(rows) - 1, a.n).round().astype(int)]
    per = replay.bench_module().build(c.map_id)[0]
    scene = per.scene_cam.scene
    vs = ["exact"] + (a.variants.split(",") if a.variants else M.variants())
    res = {"cap": a.cap, "frames": [r["n"] for r in pick], "v": {}}
    print(f"{a.cap}: {len(pick)} frames with a camera; share of landmarks matching at the true camera "
          f"(p10 / p50 / p90), then radius 12: best share p50, frames whose best offset != the true one")
    for v in vs:
        out = {t: {"true": [], "best": [], "off": 0} for t in TOLS}
        for r in pick:
            img = M.card(rec.read(c.run, r["frame"]), v)
            for t in TOLS:
                x = scene.register(img, r["C"], radius=0, tol=t)
                out[t]["true"].append(None if x is None else x[1])
                y = scene.register(img, r["C"], radius=12, tol=t)
                out[t]["best"].append(None if y is None else y[1])
                if y is not None and tuple(y[0]) != tuple(r["C"]):
                    out[t]["off"] += 1
        line = []
        for t in TOLS:
            tr = np.array([s for s in out[t]["true"] if s is not None])
            be = np.array([s for s in out[t]["best"] if s is not None])
            out[t]["true_p10_50_90"] = [round(float(np.percentile(tr, q)), 3) for q in (10, 50, 90)]
            out[t]["true_min"] = round(float(tr.min()), 3)
            out[t]["below_0.2"] = int((tr < 0.2).sum())
            out[t]["best_p50"] = round(float(np.median(be)), 3)
            line.append(f"tol {t}: {out[t]['true_p10_50_90']} <0.2:{out[t]['below_0.2']} off:{out[t]['off']}")
        res["v"][v] = {str(t): {k: w for k, w in d.items() if k not in ("true", "best")} for t, d in out.items()}
        print(f"{v:18s} " + " | ".join(line[:4]), flush=True)
        print(f"{'':18s} " + " | ".join(line[4:]), flush=True)
    p = SIM / f"landmarks_{a.cap.replace('#', '_')}{'' if a.kept == 'track' else '_' + a.kept}.json"
    p.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("->", p)


if __name__ == "__main__":
    main()
