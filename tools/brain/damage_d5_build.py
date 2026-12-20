"""PLAN-damage, step D-5's build, the offline row: THE LIP AS BUILT (neuro/brain/utility/situation.py `Situation.lip`,
the registry's `us.throw_lip`) on the same casts the measurement graded (damage_slope.py's labels, nothing re-built):

    python tools/brain/damage_d5_build.py [--labels d5 v3] [--out NAME]
        -> OUT/NAME/build.txt (the rows), OUT/NAME/casts.tsv (every judged slope / platform cast, both verdicts)

OUT = CORPUS/work/utility-plan/damage/d5. Nothing is overwritten (OUT/NAME must not exist).

A cast is judged as damage_slope_grade judges it (`prep`, `verdict`): right = a hit's mob inside / an over with NO live
mob inside. Inside = the measurement's band (damage_slope_grade.inside, meowdb's numbers) AND not hidden by the lip -
"meas": the measurement's own rule (`v_pen("pen_hm", -3, above_only=True)`: the chain's surface by union-find, the
mob's floor by the footholds); "built": the brain's (`Situation.lip` on the map's graph: our floor = the node the
graph places our feet on, the mob's = the node it places its feet on, each node's outline). The two are compared
cast by cast and mob by mob; the rows are the ones the prompt names: the capture's dry casts up the slope explained
and its hits lost, the bot's dry casts up a slope explained and its hits up a slope kept, and every family's "all".
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import damage_slope as D  # noqa: E402
import damage_slope_grade as G  # noqa: E402
import pickle  # noqa: E402

from neuro.brain.utility.situation import OurFacts, Situation  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

OUT = D.OUT.parent / "d5"
_G = {}


def graph(mid):
    if mid not in _G:
        _G[mid] = Graph.for_map(int(mid), D.S.ROOT / "assets" / "mcw", edges=False)
    return _G[mid]


def node_of(g, x, y):
    return int(g.place(np.array([x], float), np.array([y], float)).node[0])


def built_hidden(c):
    """{mob id: hidden by the built lip} for one prepared cast."""
    g = graph(c["map"])
    x, y = c["us"]
    ms = c["mobs"]
    if not ms:
        return {}
    mx = np.array([x + m["d_c"] * c["f"] for m in ms])
    my = np.array([y + m["v"] for m in ms])
    s = Situation(t=0.0, f=OurFacts(lip=F.THROW_LIP), ground=g, floor=node_of(g, x, y), floor_y=y,
                  mob_x=mx, mob_y=my, mob_node=np.array([node_of(g, a, b) for a, b in zip(mx, my)], np.int64),
                  mob_body=np.array([(0.0, m["top"], 0.0) for m in ms]))
    s.set_lip()
    hid = s.lip(np.arange(len(ms)), float(x), float(y))
    return {m["id"]: bool(h) for m, h in zip(ms, hid)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", nargs="+", default=["d5", "v3"])
    ap.add_argument("--out", default="build")
    a = ap.parse_args()
    out = OUT / a.out
    if out.exists():
        sys.exit(f"{out} exists: not overwritten")
    theta = F.THROW_LIP[1]
    meas = G.v_pen("pen_hm", theta, True)
    L, rows = [], []
    W = L.append
    W(f"THE LIP AS BUILT: us.throw_lip = {F.THROW_LIP}; the measurement's rule: band + pen_hm_above > {theta}")
    for label in a.labels:
        cs, left = G.prep(pickle.load(open(D.OUT / label / "casts.pkl", "rb")))
        band = G.v_band()
        mob_diff, verdict_diff = Counter(), []
        res = {}
        for c in cs:
            hid = built_hidden(c)
            for m in c["mobs"]:
                if G.inside(m, G.MEOW) and hid[m["id"]] != (not meas(c, m)):
                    mob_diff[(c["fam"], "target" if m["id"] == c["target"] else "other")] += 1
            built = lambda c_, m_, h=hid: G.inside(m_, G.MEOW) and not h[m_["id"]]       # noqa: E731
            vb, vm, vn = G.verdict(c, band), G.verdict(c, meas), G.verdict(c, built)
            res[id(c)] = (vb, vm, vn)
            if vm != vn:
                verdict_diff.append(c)
            if c["cls"] not in ("flat", "?") and c["fam"] != "pairs":
                g = c["tg"] or {}
                rows.append((label, c["fam"], c["cap"], f"{c['t']:.2f}", c["cls"], c["outcome"], c["kind"],
                             f"{g.get('d_c', 0):.0f}", f"{g.get('v', 0):+.0f}", f"{g.get('pen_hm', 0):+.2f}",
                             "R" if vb else "W", "R" if vm else "W", "R" if vn else "W"))
        W("")
        W(f"=== label {label}: {len(cs)} casts judged (left out {dict(left)})")
        W(f"  mobs in the band where the built lip and the measurement's differ: {dict(mob_diff) or 'none'}")
        W(f"  casts whose verdict differs: {len(verdict_diff)}"
          + "".join(f"\n    {c['fam']} {c['cap']} {c['t']:.2f} {c['outcome']} {c['cls']}" for c in verdict_diff))
        W(f"  {'family / class':24s} | {'band':>17s} | {'band + lip (meas)':>17s} | {'band + lip (built)':>18s}"
          f"   (hits right / hits  overs explained / overs)")
        for fam in sorted({c["fam"] for c in cs}):
            for cls in ("all", "slope up", "slope down", "slope level", "platform up", "flat"):
                sub = [c for c in cs if c["fam"] == fam and (cls == "all" or c["cls"] == cls)
                       and c["outcome"] != "hit-trk"]
                if not sub:
                    continue
                sc = [(sum(res[id(c)][k] for c in sub if c["outcome"] != "over"), sum(c["outcome"] != "over" for c in sub),
                       sum(res[id(c)][k] for c in sub if c["outcome"] == "over"), sum(c["outcome"] == "over" for c in sub))
                      for k in range(3)]
                W(f"  {fam + ' / ' + cls:24s} | {G.fmt(sc[0]):>17s} | {G.fmt(sc[1]):>17s} | {G.fmt(sc[2]):>18s}")
        trk = [c for c in cs if c["outcome"] == "hit-trk"]
        W(f"  hit-trk casts (graded apart): {len(trk)}; built keeps {sum(res[id(c)][2] for c in trk)}, the band "
          f"{sum(res[id(c)][0] for c in trk)}")
        lost = [c for c in cs if c["outcome"] != "over" and res[id(c)][0] and not res[id(c)][2]]
        W(f"  hits the built lip loses ({len(lost)}):" + "".join(
            f"\n    {c['fam']} {c['cap']} {c['t']:.2f} {c['cls']} pen_hm {c['tg']['pen_hm']:+.2f}" for c in lost))
    out.mkdir(parents=True)
    (out / "build.txt").write_text("\n".join(L), encoding="utf-8")
    with open(out / "casts.tsv", "w", encoding="utf-8") as fh:
        fh.write("label\tfam\tcap\tt\tcls\toutcome\tkind\td_c\tv\tpen_hm\tband\tlip_meas\tlip_built\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    print("\n".join(L))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
