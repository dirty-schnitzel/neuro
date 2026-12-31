"""PLAN-utility 2b-0 (2): the band's EDGES at set distances - what the casts pin down even where the numbers trade off
(c, h0 and k move together). From the bootstrap fits (OUT/boot.json) and meowdb's; plus the fit with k beyond the
main grid's 0.4 (k up to 0.75) at the same reference.

    python tools/brain/star_edges.py     -> OUT/edges.txt
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_eval as E  # noqa: E402
import star_fit as F  # noqa: E402
import star_lib as S  # noqa: E402

XS = (70, 100, 150, 200, 300, 330, 400)


def edges(p, x):
    xs = max(x, p["x0"])
    if p.get("s"):
        xs = p["x0"] + np.floor((xs - p["x0"]) / p["s"]) * p["s"]
    h = p["h0"] + p["k"] * (xs - p["x0"])
    return -p["c"] - h, -p["c"] + h          # y down: top (negative = above our feet), bottom


def main():
    b = json.loads((S.OUT / "boot.json").read_text(encoding="utf-8"))
    L = [f"2b-0 band edges (y down from our feet: - above, + below) at the reference o {b['o']} {b['ref']}, step {b['s']}"]
    L.append("  x px | meowdb top / bottom | bootstrap fits (n %d): top p5 / p50 / p95 | bottom p5 / p50 / p95" % b["n"])
    for x in XS:
        mt, mb = edges(S.MEOW_STEP, x)
        tops, bots = zip(*[edges(dict(f, s=b["s"]), x) for f in b["fits"]])
        L.append(f"  {x:4d} | {mt:7.1f} / {mb:6.1f} | {np.percentile(tops, 5):7.1f} / {np.median(tops):7.1f} / "
                 f"{np.percentile(tops, 95):7.1f} | {np.percentile(bots, 5):6.1f} / {np.median(bots):6.1f} / "
                 f"{np.percentile(bots, 95):6.1f}")
    cases = E.load()
    fit, _ = F.parts(cases)
    fs = F.Fast(fit, b["o"], b["ref"])
    G = dict(F.GRID, k=[0.25, 0.3, 0.4, 0.5, 0.6, 0.75])
    res = F.search(fs, G, dict(S.MEOW, s=b["s"]))
    L.append("")
    L.append("the fit with k up to 0.75 (top 8):")
    for r in res[:8]:
        L.append(f"  {r[0]:.4f} {({k: r[1][k] for k in G})} {F.fmt(r[2])}")
    (S.OUT / "edges.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
