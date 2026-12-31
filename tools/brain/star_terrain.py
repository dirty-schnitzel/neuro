"""PLAN-utility 2b-0: DOES TERRAIN EXPLAIN WHAT THE SHAPES DO NOT? meowdb (5b): the game checks "an invisible line to
the enemy": a wall on it blocks; platforms are one-way (the line passes upward, is blocked downward). Here: the line
from our hand (our feet - 30 px) at the band's moment to the mob's middle (its feet - half its body height), against
the map's footholds (assets/mcw/maps/<map>/map.json; depth_measure.py's `crosses`):
  any   any foothold or wall crosses it
  down  a wall (vertical foothold) crosses it, or the line goes from a floor's upper side to its lower side (meowdb's
        "blocked downward")
Cross-tab against each shape's verdict (star_cases.rows) for the recording, the bot runs and the pairs.

    python tools/brain/star_terrain.py [O]    -> OUT/terrain_<O>.txt
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_cases as SC  # noqa: E402
import star_eval as E  # noqa: E402
import star_lib as S  # noqa: E402

MAPS = {"20261213_101643_2#0": None, "JJ2": None, "M1": None, "M2": None, "M3": None, "REF": None}
CAPS = {"JJ2": "20261210_001917_1#0", "M1": "20261126_200826_2#0", "M2": "20261126_202434_4#0",
        "M3": "20261127_235920_1#2", "REF": "20261210_103325_2#0"}


def map_id(cap):
    run = S.RUNS / cap
    if run.exists():
        import re
        log = (run / "log.txt").read_text(encoding="utf-8", errors="replace")
        m = re.search(r"map recognised: (\d+)", log) or re.search(r"\bmap (\d+) ", log)
        if m:
            return int(m.group(1))
        return 10004040
    from keys_anatomy import stay_dir
    return int(stay_dir(CAPS.get(cap, cap))[1]["map"])


_SEG = {}


def segs(mid):
    if mid not in _SEG:
        m = json.loads((S.ROOT / "assets" / "mcw" / "maps" / str(mid) / "map.json").read_text(encoding="utf-8"))
        _SEG[mid] = np.array([(f["x1"], f["y1"], f["x2"], f["y2"]) for f in m["footholds"].values()], float)
    return _SEG[mid]


def blocked(S_, a, b):
    """-> (any, down)."""
    (ax, ay), (bx, by) = a, b
    anyb = downb = False
    for x1, y1, x2, y2 in S_:
        d = (bx - ax) * (y2 - y1) - (by - ay) * (x2 - x1)
        if abs(d) < 1e-9:
            continue
        t = ((x1 - ax) * (y2 - y1) - (y1 - ay) * (x2 - x1)) / d
        u = ((x1 - ax) * (by - ay) - (y1 - ay) * (bx - ax)) / d
        if 0 < t < 1 and 0 <= u <= 1:
            anyb = True
            if x1 == x2:
                downb = True
            else:
                if x1 > x2:
                    x1, y1, x2, y2 = x2, y2, x1, y1
                side_a = (x2 - x1) * (ay - y1) - (y2 - y1) * (ax - x1)     # < 0: above the floor (y down)
                if side_a < 0:
                    downb = True
    return anyb, downb


def main():
    o = float(sys.argv[1]) if len(sys.argv) > 1 else 0.017
    cases = E.load()
    idx = {(c["cap"], round(c["t"], 3)): c for g in ("rec", "bot", "pairs") for c in cases[g]}
    rs = SC.rows(cases, o)
    tab = defaultdict(Counter)
    lists = defaultdict(list)
    mids = {}
    for r in rs:
        c = idx.get((r["cap"], round(r["t"], 3)))
        s = c["snap"].get(o) if c else None
        if s is None:
            continue
        m = next((m for m in s[2] if m[0] == r["mob"]), None)
        if m is None:
            continue
        cap = c["cap"]
        if cap not in mids:
            mids[cap] = map_id(cap)
        top = S.body(m[1])[1]
        anyb, downb = blocked(segs(mids[cap]), (s[0], s[1] - 30.0), (m[2], m[3] + top / 2))
        h = "hit" if r["outcome"] != "over" else "over"
        grp = "pairs" if c["src"] == "pairs" else c["src"]
        for sh in ("A", "B"):
            ok = r["ok" + sh]
            tab[(grp, sh, h, ok)][("any" if anyb else "-") + "/" + ("down" if downb else "-")] += 1
        if h == "over" and not r["okB"] and not r["okA"]:
            lists[grp].append((cap, r["t"], anyb, downb, r["geoB"]))
    L = [f"2b-0 terrain (star_terrain.py {o}): the line hand -> the mob's middle at the key-down + {o}; maps {mids}",
         "rows: (source, shape, outcome, the shape right?) -> line crossed by: any foothold / a downward crossing or wall"]
    for k in sorted(tab, key=str):
        L.append(f"  {k}: {dict(tab[k])}")
    L.append("")
    L.append("overs BOTH shapes call hits (the mob judged = the target):")
    for g, v in lists.items():
        for x in v:
            L.append(f"  {g} {x[0][-17:]} {x[1]:8.2f} any {x[2]!s:5} down {x[3]!s:5} {x[4]}")
    (S.OUT / f"terrain_{o}.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
