"""Where each exported status bar picture is drawn in a native frame (PLAN-dashboard, the look): every PNG under
look\\export\\ (tools\\dash\\look\\export_statusbar.ps1) is searched over the frame's bottom (y 560..768, x 260..1100)
by its fully opaque pixels (alpha 255); a hit = the place where those pixels differ least from the frame. Writes
look\\locate.json: picture -> {xy, n_opaque, mean_abs_diff, exact_share} for the pictures whose best place has
exact_share >= 0.9, sorted by exact_share.

    .venv\\Scripts\\python tools\\dash\\look\\locate.py [FRAME.png ...]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

LOOK = Path(r"F:\dev\maple-corpus\work\dashboard-plan\look")
X0, Y0, X1, Y1 = 260, 560, 1100, 768
DEFAULT = ["20261210_103325_2_0_230413.png", "20261210_001917_1_0_002476.png", "20261128_194822_4_0_000920.png"]


def main():
    frames = sys.argv[1:] or DEFAULT
    out = {}
    for fn in frames:
        img = cv2.imread(str(LOOK / "frames" / fn))[Y0:Y1, X0:X1].astype(np.float32)
        for p in sorted((LOOK / "export").rglob("*.png")):
            a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
            if a is None or a.ndim != 3 or a.shape[2] != 4:
                continue
            h, w = a.shape[:2]
            op = a[..., 3] == 255
            if op.sum() < 12 or h > img.shape[0] or w > img.shape[1]:
                continue
            mask = np.repeat(op[..., None], 3, 2).astype(np.float32)
            r = cv2.matchTemplate(img, a[..., :3].astype(np.float32), cv2.TM_SQDIFF, mask=mask)
            r[~np.isfinite(r)] = np.inf
            _, _, mn, _ = cv2.minMaxLoc(r)
            x, y = mn
            crop = img[y:y + h, x:x + w]
            d = np.abs(crop - a[..., :3].astype(np.float32))[op]
            exact = float((d.max(1) == 0).mean())
            key = str(p.relative_to(LOOK / "export")).replace("\\", "/")
            if exact >= 0.9 and (key not in out or exact > out[key]["exact_share"]):
                out[key] = {"xy": [X0 + x, Y0 + y], "wh": [w, h], "n_opaque": int(op.sum()),
                            "mean_abs_diff": round(float(d.mean()), 3), "exact_share": round(exact, 4), "frame": fn}
        print(fn, len(out))
    out = dict(sorted(out.items(), key=lambda kv: (-kv[1]["exact_share"], -kv[1]["n_opaque"])))
    (LOOK / "locate.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out.items():
        if v["n_opaque"] >= 40:
            print(f"{v['exact_share']:.4f} {v['n_opaque']:6d} {v['xy']} {v['wh']} {k}")


if __name__ == "__main__":
    main()
