"""Measurement P: what draws the arc at a throw - Lucky Seven's own `effect` (orange in the files) or the weapon's afterimage (swordOL)? Every candidate picture is laid
on the game at its own origin (our feet) and explained as background + opacity x picture: frames of the same throw before the arc are the background. Prints the opacity
(least squares) and the share of the change explained. Also sheet_arc.png. Run: .venv python tools/sim/p_arc.py"""
import json, sys
sys.path[:0] = ["tools/sim", "tools/perc", "."]
import cv2, numpy as np
import frames as fr
from p_look import ROOT, Look
from p_sheets import SEEN, put
OUT = ROOT.parent; j = lambda f: json.loads((ROOT / f"{f}.json").read_text(encoding="utf-8"))
A = j("Afterimage/swordOL"); S = j("Skill/4001003"); cand = [(f"L7 effect/{k}", v) for k, v in S["effect"].items() if v["$c"][0] > 1]


def walk(d, path):
    for k, v in d.items():
        if isinstance(v, dict):
            if "$c" in v: cand.append((path + "/" + k, v))
            else: walk(v, path + "/" + k)


walk(A, "swordOL"); print(len(cand), "pictures", {k: [a for a in v] for k, v in A.items()}.get("0"))
crops = json.loads((OUT / "crops/crops.json").read_text()); rows = {(r["tag"], r["dt"]): r["file"] for r in crops}
lk = Look(SEEN); shape = {s: lk.frame("swingO1", 2) for s in "L"}; best = []
clip = fr.clip("20261222_163004_card#0", card=True)
idx = {(r["tag"], r["dt"]): r for r in crops}; show = []
for tag, right in (("throw1", False), ("throw2", True)):
    bg = cv2.imread(str(OUT / "crops" / rows[tag, .4])).astype(float)          # another camera place: only where the scene stands still is it a background
    r65 = idx[tag, .4]
    for i in range(idx[tag, .45]["i"] - 2, idx[tag, .65]["i"] + 14, 2):
        pic = fr.picture(clip.run, f"{i:06d}.png"); near = min((r for r in crops if r["tag"] == tag), key=lambda r: abs(r["i"] - i)); x, y = near["feet"]
        # the scene's own place: register the crop to the reference's by its lower rows (the train / the floor), +-12 px
        ref = cv2.cvtColor(bg.astype(np.uint8), cv2.COLOR_BGR2GRAY)[134:178]; big = cv2.cvtColor(pic[y - 142:y + 62, x - 112:x + 112], cv2.COLOR_BGR2GRAY)
        m = cv2.matchTemplate(big, ref, cv2.TM_SQDIFF); _, _, (mx, my), _ = cv2.minMaxLoc(m)
        c = pic[y - 142 + my - 134:y - 142 + my - 134 + 180, x - 112 + mx:x - 112 + mx + 200].astype(float); p = shape["L"]; p = p.flip() if right else p
        d = c - bg; mask = np.zeros(d.shape[:2], bool); mask[40:128, 5:195] = True
        body = np.zeros_like(mask); yy, xx = np.nonzero(p.px[..., 3] > 0); body[np.clip(yy + 129 - p.feet[1], 0, 179), np.clip(xx + 99 - p.feet[0], 0, 199)] = True
        q = lk.frame("swingO1", 1); q = q.flip() if right else q; yy, xx = np.nonzero(q.px[..., 3] > 0); body[yy + 129 - q.feet[1], xx + 99 - q.feet[0]] = True
        mask &= ~cv2.dilate(body.astype(np.uint8), np.ones((3, 3))).astype(bool); res = []
        for n, f in cand:
            a = cv2.imread(str(ROOT / f["$c"][2]), -1); ox, oy = f["origin"]; a, ox = (a[:, ::-1], a.shape[1] - ox) if right else (a, ox)
            v = np.zeros((180, 200, 4)); h, w = a.shape[:2]; x0, y0 = 99 - ox, 129 - oy; xa, ya, xb, yb = max(0, x0), max(0, y0), min(200, x0 + w), min(180, y0 + h)
            if xb <= xa or yb <= ya: continue
            v[ya:yb, xa:xb] = a[ya - y0:yb - y0, xa - x0:xb - x0]; al = v[..., 3:] / 255; e = al * (v[..., :3] - bg)        # what the picture adds at opacity 1
            u = e[mask]; t = d[mask]; k = float((u * t).sum() / max((u * u).sum(), 1)); res.append((float(1 - ((t - k * u) ** 2).sum() / (t * t).sum()), round(k, 2), n))
        res.sort(reverse=True); print(tag, i, f"change {np.abs(d[mask]).mean():.1f}", [(round(a, 2), k, n) for a, k, n in res[:3]]); show.append(c[40:140])
cv2.imwrite(str(OUT / "sheet_arc.png"), cv2.resize(np.vstack([np.hstack(show[k:k + 6]) for k in range(0, len(show) - 5, 6)]).astype(np.uint8), None, fx=2, fy=2, interpolation=0))
