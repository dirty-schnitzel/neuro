"""PLAN-motor M4 amendment: recording 1's jump take-offs on the card's 60 frames a second (no GPU, no perception run).

    python tools/brain/m4_lag_60.py          (after m4_lag.py) -> OUT/lag60.json, OUT/hist_rec1_jump60.png

For every jump of m4_lag.py's `jump` row on recording 1 (class "jump": standing, free, every look seen, a real flight)
the kept replay gives two even frames: the last standing look (n_prev) and the first air look (n_air). The odd frame
between them (n_air - 1) was never perceived. Here our name tag is cut from n_prev's frame (the card's picture turned
back to BGR on the CPU, gray) at the kept look's exact tag box, and matched (cv2 TM_SQDIFF_NORMED) in the odd frame and
in n_air within +-24 px across, -60..+8 px down. The tag's rise on a frame = its screen y on n_prev less its y there,
less the scene camera's own rise (the kept looks' C; the odd frame takes the mean of its two neighbours). The take-off
frame at 60 a second = the odd frame when it shows a rise >= 3 px (the graph's stand tolerance), else n_air. Its lag =
that frame's arrival time - the key-down. Check: the rise found on n_air against the kept look's (map y difference).
"""
import json
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "perc"))
import frames as rec  # noqa: E402
from neuro.card.space import Card  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m4_lag import hist, stats  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\m4-amend\lag")
RUN = Path(r"F:\dev\maple-corpus\card\20261219_002407_card")
RISE = 3


def main():
    R = json.loads((OUT / "lag.json").read_text(encoding="utf-8"))["rec1"]
    L = {r["n"]: r for r in pickle.loads((OUT / "looks_rec1.pkl").read_bytes())["looks"]}
    v = rec.video(RUN)
    x0 = json.loads((RUN / "window.jsonl").read_text(encoding="utf-8").splitlines()[0])["x"]
    card = Card(x0, "cpu")
    gray = lambda n: cv2.cvtColor(card.to_bgr(v.frame(v.at[n])), cv2.COLOR_BGR2GRAY)
    out, lag60, bad = [], [], []
    for c in R["cases"]["jump"]:
        if c.get("class") != "jump":
            continue
        a, b = L[c["n_prev"]], L[c["n_air"]]
        if b["n"] - a["n"] != 2 or a["tag"] is None:
            bad.append((c["t"], "the two looks are not two frames apart / no tag"))
            continue
        tx, ty, tw, th = (int(q) for q in a["tag"][:4])
        G0 = gray(a["n"])
        tpl = G0[ty:ty + th, tx:tx + tw]

        def find(n):
            G = gray(n)
            ya, yb, xa, xb = max(0, ty - 60), min(G.shape[0], ty + th + 8), max(0, tx - 24), min(G.shape[1], tx + tw + 24)
            r = cv2.matchTemplate(G[ya:yb, xa:xb], tpl, cv2.TM_SQDIFF_NORMED)
            mn, _, loc, _ = cv2.minMaxLoc(r)
            return ya + loc[1], float(mn)

        yo, so = find(a["n"] + 1)
        yb_, sb = find(b["n"])
        cy0, cy2 = a["C"][1], b["C"][1]
        rise_odd = (ty - yo) + (cy0 - (cy0 + cy2) / 2)      # map y = screen y + C's y: rise = less map y
        rise_air = (ty - yb_) + (cy0 - cy2)
        kept_rise = a["y"] - b["y"]
        odd_t = v.t[v.at[a["n"] + 1]]
        t60 = odd_t if rise_odd >= RISE else b["t"]
        lag60.append(t60 - c["t"])
        out.append({"t": c["t"], "lag30": c["lag"], "lag60": round(t60 - c["t"], 4), "rise_odd": rise_odd,
                    "rise_air": rise_air, "kept_rise": kept_rise, "sq_odd": round(so, 3), "sq_air": round(sb, 3)})
    agree = sum(abs(o["rise_air"] - o["kept_rise"]) <= 2 for o in out)
    res = {"n": len(out), "left_out": bad, "lag60": stats(lag60), "lag30_same": stats([o["lag30"] for o in out]),
           "odd_frame_already_up": sum(o["rise_odd"] >= RISE for o in out),
           "check_rise_air_within_2px_of_kept": f"{agree} of {len(out)}",
           "worst_match_sqdiff": max([o["sq_odd"] for o in out] + [0]), "cases": out}
    (OUT / "lag60.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    hist(lag60, OUT / "hist_rec1_jump60.png", f"rec1 jump at 60 frames a second: n {len(out)}")
    print({k: v_ for k, v_ in res.items() if k != "cases"})
    for o in sorted(out, key=lambda o: o["lag60"])[:4] + sorted(out, key=lambda o: o["lag60"])[-4:]:
        print(o)


if __name__ == "__main__":
    main()
