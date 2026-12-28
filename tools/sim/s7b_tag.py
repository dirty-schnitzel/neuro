"""WHERE THE TRACKER LOSES US (PLAN-simulator, the repair 7b, D), with the reader that takes what is seen of the tag and of our body (neuro/perception/ourselves.py): neuro/sim/data/tag_holes.json,
"part". No game, no GPU: out of what PLAN-tracker's measurement kept.

    python tools/sim/s7b_tag.py say                 by recording: the share of the looks with no place, how the holes are, and what one recording of a map says of the other
    python tools/sim/s7b_tag.py write               -> the data file (its other half, "whole", the reader of before, stays)

FROM  <corpus>\\work\\track-plan\\hidden-tag\\real, the real perceiver at 30 looks a second (tools/perc/track/hidden_replay.py), with hidden_cache's camera and times: K1 and the live hunt b (Line 1), K2 (Transfer
Area), K3 (The Murky Swamp II), K4 (Ant Tunnel IV), N5 and the bot's hunt 2 (Henesys Hunting Ground II); and the kept replay track_tag of his second recording on The Murky Swamp II, S2 (every second frame).
A HOLE = two looks and more running with neither the whole tag nor a part; one look alone is a BLINK. Its cell (60 px) is where we were seen last. A VISIT = our looks in one cell, running.
WRITTEN for a map: for each cell with a hole [visits, the seconds of its holes], the seconds of all of them, and the share of the looks that blink, in the air and else."""
import argparse
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "perc" / "track"), str(ROOT)]
DATA = ROOT / "neuro" / "sim" / "data" / "tag_holes.json"
WORK = Path(r"F:\dev\maple-corpus\work")
MAPS = {"10003061": ("K1", "B1"), "10003062": ("K2",), "10003111": ("K3", "S2"), "10005063": ("K4",), "10001011": ("N5", "H2")}
S2 = "20261226_233516_card#0"
CELL = 60


def looks(name: str) -> list:
    """[(t, (x, y) on the map or None, does it follow the look before)]: the tag's middle and top, whole or by its part."""
    out = []
    if name == S2 or name == "S2":
        n = 0
        for f in sorted((WORK / S2 / "track_tag").glob("rows_*.pkl")):
            for r in pickle.loads(f.read_bytes()):
                n += 1
                if n % 2 and r.get("cam") is not None:
                    z = r["facts"].get("tag") or r["facts"].get("tag_part")
                    out.append((r["t"], z and (z[0] + z[2] / 2 + r["cam"][0], z[1] + r["cam"][1])))
        return out
    import hidden_cache as H
    rows = H.load(name)["rows"]
    seen = {}
    for f in sorted((H.OUT / "real").glob(f"{name}_*.pkl")):
        for q in pickle.loads(f.read_bytes()):
            seen[q[0]] = q[1] or q[2]
    for k in sorted(seen):
        c, z = rows[k]["C"], seen[k]
        if c is not None:
            out.append((rows[k]["t"], z and (z[0] + z[2] / 2 + c[0], z[1] + c[1])))
    return out


def holes(name: str, graph) -> dict:
    """What a recording says: {"looks", "lost", "visits": {cell: n}, "holes": [(cell, seconds)], "blinks": [air: (looks, blinks), else]}"""
    v = looks(name)
    visits, found, blink, at, last, i = defaultdict(int), [], [[0, 0], [0, 0]], None, None, 0
    ys = {}

    def air(p) -> int:
        """Is that place off the floors (feet = the tag's top)?"""
        k = int(p[0]) // 8, int(p[1]) // 4
        if k not in ys:
            ys[k] = min((abs(f.y(p[0]) - p[1]) for f in graph.floors.values() if f.left <= p[0] <= f.right), default=99.0) > 6
        return 0 if ys[k] else 1
    while i < len(v):
        t, p = v[i]
        if i and t - v[i - 1][0] > 0.2:                         # (a gap of the recording: another stretch)
            at = last = None
        if p is not None:
            c = int(p[0] // CELL), int(p[1] // CELL)
            if c != at:
                at = c
                visits[c] += 1
            last = p
            blink[air(p)][0] += 1
            i += 1
            continue
        j = i
        while j < len(v) and v[j][1] is None and (j == i or v[j][0] - v[j - 1][0] <= 0.2):
            j += 1
        if last is not None:
            if j - i == 1:
                blink[air(last)][1] += 1
            else:
                found.append((at, round((j - i) / 30, 3)))
        i = j
    return {"looks": len(v), "lost": sum(p is None for _, p in v), "visits": dict(visits), "holes": found, "blinks": blink}


def together(names, graph) -> dict:
    visits, by, secs, blink = defaultdict(int), defaultdict(list), [], np.zeros((2, 2))
    for q in (holes(n, graph) for n in names):
        for c, n in q["visits"].items():
            visits[c] += n
        for c, s in q["holes"]:
            by[c].append(s)
            secs.append(s)
        blink += np.array(q["blinks"])
    return {"from": list(names), "cells": {f"{c[0]},{c[1]}": [visits[c], sorted(s)] for c, s in sorted(by.items())}, "seconds": sorted(secs),
            "blink": {"air": round(blink[0, 1] / max(1, blink[0, 0]), 5), "else": round(blink[1, 1] / max(1, blink[1, 0]), 5)}}


def terrain(map_id: str):
    from neuro.sim.world import map_of
    return map_of(int(map_id)).terrain


def say(a) -> None:
    for m, names in MAPS.items():
        q = {n: holes(n, terrain(m)) for n in names}
        for n, h in q.items():
            s = [x for _, x in h["holes"]]
            print(f"{m} {n}: {h['looks']} looks, no place on {100 * h['lost'] / h['looks']:.2f} %; {len(s)} holes" + (f", {np.median(s):.2f} s [{min(s):.2f}-{max(s):.2f}], {sum(s):.1f} s together, in {len({c for c, _ in h['holes']})} cells" if s else "")
                  + f"; blinks in the air {100 * h['blinks'][0][1] / max(1, h['blinks'][0][0]):.2f} %, else {100 * h['blinks'][1][1] / max(1, h['blinks'][1][0]):.2f} %", flush=True)
        if len(names) == 2:
            for a_, b in (names, names[::-1]):
                w = together([a_], terrain(m))
                told = sum(n * sum(w["cells"][k][1]) / w["cells"][k][0] for c, n in q[b]["visits"].items() if (k := f"{c[0]},{c[1]}") in w["cells"])
                print(f"    {a_}'s cells on {b}'s way: {told:.1f} s lost in holes, really {sum(s for _, s in q[b]['holes']):.1f} s of {q[b]['looks'] / 30:.0f}")


def write(a) -> None:
    d = json.loads(DATA.read_text(encoding="utf-8"))
    d = {"what": "Where our name tag was lost on recordings (look.py), by the reader the bot's code has. whole: the whole tag or nothing (until 2026-12-26): cells of 60 px [looks, lost], the holes' seconds. "
                 "part: what is seen of the tag and of our body too (neuro/perception/ourselves.py): cells [visits, the seconds of their holes]; tools/sim/s7b_tag.py wrote it",
         "whole": d.get("whole", d), "part": {m: together(n, terrain(m)) for m, n in MAPS.items()}}
    DATA.write_text(json.dumps(d) + "\n", encoding="utf-8", newline="\n")
    print({m: (len(q["cells"]), len(q["seconds"]), q["blink"]) for m, q in d["part"].items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["say", "write"])
    a = ap.parse_args()
    {"say": say, "write": write}[a.what](a)
