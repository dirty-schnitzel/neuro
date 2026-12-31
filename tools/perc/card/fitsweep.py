"""The card fit's settings against the exact fit on the same frames (simulated card), no tracker: missed / false by group.

    python tools/perc/card/fitsweep.py CAP EXACT_DIR [--n 240] name=value[,value..] ...     one setting swept at a time
settings: votes, tol, inf, step, cellmin, strong (fade_cands), amin (the lowest opacity searched), range, tie (near_tie);
the base = CardFitConfig"""
import argparse
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cardperc import ROOT, Card, CardFitConfig, CardFitter, CardScene  # noqa: E402
import frames as rec  # noqa: E402
from neuro.perception import hud  # noqa: E402
from neuro.scene import Scene  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("exact")
    ap.add_argument("--n", type=int, default=240)
    ap.add_argument("sweep", nargs="*")
    a = ap.parse_args()
    rows = [r for p in sorted(Path(a.exact).glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes()) if r["C"]]
    rows = [rows[i] for i in np.linspace(0, len(rows) - 1, a.n).round().astype(int)]
    c = rec.clip(a.cap)
    card = Card()
    cs = CardScene(Scene.load(c.map_id), card)
    uia = hud.ui_mask((768, 1366), (0, 0, 235, 212))[:700] > 0          # Ant Tunnel IV's minimap window
    uia[630:700, 285:850] = True
    ui = torch.from_numpy(uia).cuda()
    Ks = [card.sim(rec.read(c.run, r["frame"])) for r in rows]

    def run(**kw):
        names = {"votes": ("cand_votes", int), "cellmin": ("fade_cell_min", int), "tol": ("tol", float), "inf": ("inf", float),
                 "step": ("step", int), "strong": ("fade_cands", int), "range": ("min_range", int), "tie": ("near_tie", float),
                 "amin": ("fade_alphas", lambda v: (v, 0.985, 0.02))}
        fz = CardFitter(cs, c.map_id, ROOT / "assets" / "mcw", CardFitConfig(**{names[k][0]: names[k][1](v) for k, v in kw.items()}))
        tot, miss, ex, cand = Counter(), Counter(), 0, 0
        for r, K in zip(rows, Ks):
            EK, known = cs.expected(r["C"])
            me = r["me"]
            mb = None if me is None else (me[0] - 40, me[1] - 85, me[0] + 40, me[1] + 30)
            got = fz.fit(K, r["C"], EK, known, ui, mb)
            cand += fz.ms["cands"]
            used = set()
            for m in r["facts"]["fit"]:
                g = ("fade<.3" if m["opacity"] < .3 else "fade.3-.6" if m["opacity"] < .6 else "fade.6-1" if m["opacity"] <= .97
                     else "px<200" if m["n_seen"] < 200 else "px200+")
                j = next((i for i, q in enumerate(got) if i not in used and abs(q.feet[0] - m["feet"][0]) <= 5
                          and abs(q.feet[1] - m["feet"][1]) <= 5), None)
                tot[g] += 1
                miss[g] += j is None
                if j is not None:
                    used.add(j)
            ex += len(got) - len(used)
        print(kw or "base", " ".join(f"{g} {miss[g]}/{tot[g]}" for g in sorted(tot)), "all", f"{sum(miss.values())}/{sum(tot.values())}",
              "extra", ex, "cands a frame", round(cand / len(rows), 1), flush=True)
    run()
    for s in a.sweep:
        k, vs = s.split("=")
        for v in vs.split(","):
            run(**{k: float(v)})


if __name__ == "__main__":
    main()
