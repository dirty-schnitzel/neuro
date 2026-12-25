"""Would the Rest goal pick the user's rope? (PLAN-utility step 5, reported, not gated.) At the last cast before each of the user's 25 rests on a rope
(measurement 8: rest\\h\\when.json, how.json; the captures' light records by rest_s_lib.py) the goal's own places and costs, for that map and that place:
is the user's rope a place, of which kind, and where does it stand among them.

    python tools/brain/rest_pick.py     -> step5/pick.json, a print (about a minute, one process)
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from neuro.brain.utility import safe  # noqa: E402
from neuro.brain.utility.mover import Ways  # noqa: E402
from neuro.brain.utility.places import Places  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.nav.body import Motion  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402
from rest_s_lib import MCW, load  # noqa: E402  (after this checkout's own neuro: it puts another first on the path)

H = Path(r"F:\dev\maple-corpus\work\utility-plan\rest\h")
OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\step5")


def main():
    c = Config().utility
    eps = json.loads((H / "when.json").read_text(encoding="utf-8"))["episodes"]
    how = {r["id"]: r for r in json.loads((H / "how.json").read_text(encoding="utf-8"))["rests"]}
    maps, rows = {}, []
    for e in eps:
        h = next((how[k] for k in (f"{e['cap']}#{n}" for n in e["n"]) if k in how), None)
        if h is None or h["place"] != "rope":
            continue
        d = load(e["cap"])
        if d["map"] not in maps:
            g = Graph.for_map(d["map"], MCW, edges=False)
            f = F.base(Config())
            for k in {int(k) for k in g.spawn_kind}:
                info = json.loads((MCW / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))
                for name in ("jump", "fly"):
                    f.put(f"mob.{k}.{name}", bool(info["frames"].get(name)), "", "mob.json")
                F.add_bodies(f, k, info)
            p = Places(g, c)
            p.cut(300.0)
            maps[d["map"]] = (g, safe.places(g, f, c), Ways(p, Motion(125.0, 125.0, 555.0, 2000.0), Config()))
        g, places, ways = maps[d["map"]]
        t = e["t"] - h["way_s"]                                         # the last cast
        i = int(np.searchsorted(d["T"], t))
        while i and not (d["pl"][i] == 0 and d["nd"][i] > 0):           # ... or the last look before it on a floor
            i -= 1
        cost = {}
        for p in places:
            secs = ways.to(int(d["nd"][i]), float(d["x"][i]), p.node, (p.lo + p.hi) / 2 if p.node < 0 else min(max(float(d["x"][i]), p.lo), p.hi))[1]
            if np.isfinite(secs):
                cost[p.node, round(p.lo)] = (secs + (c.rest_hop_s if p.kind == "hop" else 0.0), p.kind, p.node)
        order = sorted(cost.values())
        mine = [k for k, v in enumerate(order) if v[2] == h["rope"]]
        near = [v for v in order if v[0] < c.rest_near_s]
        rows.append({"rest": h["id"], "map": d["map"], "rope": h["rope"], "kind": order[mine[0]][1] if mine else None, "rank": mine[0] + 1 if mine else None,
                     "of": len(order), "near": len(near), "s": round(order[mine[0]][0], 1) if mine else None, "cheapest": order[0][2] if order else None,
                     "user_way_s": h["way_s"]})
        print(rows[-1], flush=True)
    n = len(rows)
    print(f"{n} rests on a rope: the user's rope is a place in {sum(r['rank'] is not None for r in rows)} "
          f"(safe {sum(r['kind'] == 'safe' for r in rows)}, hop {sum(r['kind'] == 'hop' for r in rows)}); the goal's first {sum(r['rank'] == 1 for r in rows)}, "
          f"first or second {sum((r['rank'] or 9) <= 2 for r in rows)}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pick.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
