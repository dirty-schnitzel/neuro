"""2b-2's offline pass, item `lip`: THE CASE - on arena runs, the casts whose target the arena's game (tests/arena.py
`_in_band`) fixes otherwise than THE LIP (the registry's `us.throw_lip`, PLAN-damage D-5; the brain's own `lip_pen`
on the graph's `outline` is taken as the fact's reference here) says it would.

    python tools/brain/b2_lip_case.py [--seconds 600] [--seeds 1 2 3] [--procs 5] [--out DIR]

Every call of `_in_band` (one a cast, where the game takes the attack key) is wrapped: beside the game's own answer,
the mobs whose body overlaps the band in front (written out as the arena does), nearest first, each with the lip's
verdict (its floor more than lip[2] px above ours at our x, and the line from lip[0] px above our feet to its body's
middle less than -lip[1] px over the ground of our floor). Then:
  game        the arena's answer (the mob it fixes as the target, or none)
  band        the nearest in the band, the lip not asked (today's game)
  lip         the nearest in the band the lip does not hide (the brain's box: `Situation.in_band`)
  blocked     none when the nearest in the band is hidden (the other reading: the star stops at the ground)
A case = `game` differs from `lip`. Written: `case.txt` (counts a character a seed, the examples) and `case.json`.
-> F:/dev/maple-corpus/work/utility-plan/step2b2/offline/lip/case (`--out`: elsewhere)
"""
import argparse
import json
import os
import statistics
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools" / "brain"))
import arena as A  # noqa: E402
from arena_gate import WHO  # noqa: E402

from neuro.brain.utility.situation import lip_pen  # noqa: E402
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "utility-plan" / "step2b2" / "offline" / "lip" / "case"


def judged(ar, facing):
    """The band's mobs in front, nearest first: [(mob, |d|, hidden, pen, its floor above ours)] (the module's text)."""
    me = ar.sim.b
    x0, x1, up, half, widen = ar.reg["us.throw_band"]
    hand, theta, higher = ar.reg["us.throw_lip"]
    ol = ar.graph.outline(ar.node)
    ours = float(np.interp(me.x, ol[0], ol[1], left=np.nan, right=np.nan))
    ours = ar._floor_y(me.x) if np.isnan(ours) else ours
    out = []
    for m in ar.mobs:
        if m["state"] == "dying":
            continue
        d = (m["x"] - me.x) * facing
        left, top, right = m["body"]
        lo, hi = (d + left, d + right) if facing > 0 else (d - right, d - left)
        if hi < x0 or lo > x1:
            continue
        h = half + widen * (min(hi, x1) - x0)
        floor = ar._floor_y(m["x"])
        feet = floor - me.y
        if not (feet + top <= -up + h and feet >= -up - h):
            continue
        pen = float(lip_pen(ol[0], ol[1], me.x, me.y - hand, m["x"], floor + top / 2.0, ol[2])[0])
        above = ours - floor
        out.append((m, abs(d), bool(above > higher and pen > theta), pen, above))
    return sorted(out, key=lambda r: r[1])


def one(job):
    who, seed, seconds = job
    rows = []
    orig = A.Arena._in_band

    def wrapped(self, facing):
        got = orig(self, facing)
        j = judged(self, facing)
        me = self.sim.b
        band = j[0][0]["id"] if j else None
        lip = next((r[0]["id"] for r in j if not r[2]), None)
        blocked = None if (j and j[0][2]) else band
        rows.append({"t": round(self.wt, 3), "x": round(me.x, 1), "y": round(me.y, 1), "air": me.state != "ground",
                     "rise": round(self._floor_y(me.x) - me.y, 1), "facing": facing,
                     "game": None if got is None else got[0]["id"], "band": band, "lip": lip, "blocked": blocked,
                     "mobs": [{"id": r[0]["id"], "x": round(r[0]["x"], 1), "d": round(r[1], 1), "hidden": r[2],
                               "pen": round(r[3], 2), "above": round(r[4], 1)} for r in j]})
        return got

    A.Arena._in_band = wrapped
    ar = WHO[who](seed=seed)
    r = ar.run(seconds).report()
    return {"who": who, "seed": seed, "casts": r["casts"], "kills": r["kills"], "touches": r["touches"], "takes": rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--procs", type=int, default=min(5, os.cpu_count() or 1))
    ap.add_argument("--out")
    a = ap.parse_args()
    out = Path(a.out) if a.out else OUT
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(who, s, a.seconds) for who in WHO for s in a.seeds]
    with ProcessPoolExecutor(a.procs) as ex:
        res = list(ex.map(one, jobs))
    lines, keep = [], []
    for who in WHO:
        allpen, n_all = [], Counter()
        for r in (r for r in res if r["who"] == who):
            tk = r["takes"]
            c = Counter()
            for x in tk:
                c["takes"] += 1
                c["game hit"] += x["game"] is not None
                c["game = band"] += x["game"] == x["band"]
                c["a mob hidden in the band"] += any(m["hidden"] for m in x["mobs"])
                if x["game"] != x["lip"]:
                    c["CASE: game != lip"] += 1
                    hid = next(m for m in x["mobs"] if m["id"] == x["game"]) if x["game"] is not None else None
                    if x["game"] is not None and hid is not None and hid["hidden"]:
                        c["  the game hits a mob the lip hides"] += 1
                        c["    -> the lip: another mob" if x["lip"] is not None else "    -> the lip: no hit"] += 1
                        allpen.append(hid["pen"])
                    elif x["game"] is None:
                        c["  the game misses where the lip hits"] += 1
                    else:
                        c["  other"] += 1
                    keep.append({"who": who, "seed": r["seed"], **x})
                if x["lip"] != x["blocked"]:
                    c["(the two readings differ: lip != blocked)"] += 1
            n_all.update(c)
            lines.append(f"[{who}, seed {r['seed']}] casts {r['casts']}, kills {r['kills']}, touches {r['touches']}: "
                         + "; ".join(f"{k.strip()} {v}" for k, v in c.items()))
        if allpen:
            lines.append(f"   {who}, seeds together: {dict(n_all)}; the hidden targets' pen (px under the line's "
                         f"threshold scale): n {len(allpen)}, min {min(allpen):.2f}, median "
                         f"{statistics.median(allpen):.2f}, max {max(allpen):.2f}")
        else:
            lines.append(f"   {who}, seeds together: {dict(n_all)}")
    lines.append("EXAMPLES (the first 4 cases of each character):")
    for who in WHO:
        for x in [k for k in keep if k["who"] == who][:4]:
            lines.append(f"   {who} seed {x['seed']} t {x['t']}: us x {x['x']} feet {x['y']} (rise {x['rise']}, "
                         f"{'air' if x['air'] else 'ground'}, facing {x['facing']}); game {x['game']}, lip {x['lip']}, "
                         f"blocked {x['blocked']}; band: " + ", ".join(
                             f"mob {m['id']} x {m['x']} d {m['d']} floor +{m['above']} pen {m['pen']}"
                             f"{' HIDDEN' if m['hidden'] else ''}" for m in x["mobs"]))
    text = "\n".join(lines)
    print(text)
    (out / "case.txt").write_text(text + "\n", encoding="utf-8")
    (out / "case.json").write_text(json.dumps(keep, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
