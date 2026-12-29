"""Movement plan, B2: ONE-WAY SEAMS of a map's floors for the mobs, from the client's footholds alone. A foothold names its left
(prev) and right (next) neighbour; where g is the left neighbour of f but g's right neighbour is not f, a mob on f walking
left goes over to g, a mob on g walking right does not come back to f (and the mirror case). Walls left out.
Found on K3 by mv_b2_cross.py; this is the rule that foretells both of its seams. ONLY where the side they come back to is a
dead end (`dead_end`: g's other neighbour leads nowhere): on Ant Tunnel IV the two unlike links near x 863-870, y 578 have no
dead end, and mobs cross them both ways (mv_b2_valve_check.py on M1: 19 and 19). every=True gives those too.

    valves(map_id) -> [dict(x, y, way "left" / "right" (the way a mob can cross), into: the foothold entered)]
    python tools/brain/mv_b2_valves.py            the recorded maps, and how many maps have any -> B2/valves.json
"""
import json

from mv_b2_lib import L_ROOT, OUT2


def valves(mid, every=False):
    F = {int(k): f for k, f in json.loads((L_ROOT / "assets" / "mcw" / "maps" / str(mid) / "map.json").read_text(encoding="utf-8"))["footholds"].items()}
    out = []
    for i, f in F.items():
        if f["x1"] >= f["x2"]:
            continue
        for way, me, back in (("left", "prev", "next"), ("right", "next", "prev")):
            g = F.get(f[me])
            if g and g["x1"] < g["x2"] and g[back] != i:
                o = F.get(g[back])
                out.append(dict(x=f["x1"] if way == "left" else f["x2"], y=f["y1"] if way == "left" else f["y2"], way=way, out_of=i, into=f[me],
                                the_other_side_goes_to=g[back], dead_end=not o or o["x1"] == o["x2"] or not F.get(o[back])))
    return [v for v in out if every or v["dead_end"]]


if __name__ == "__main__":
    r, n, k = {}, 0, 0
    for f in sorted((L_ROOT / "assets" / "mcw" / "maps").glob("*/map.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        if not m["mobs"]:
            continue
        n += 1
        v = valves(m["id"])
        k += bool(v)
        r[m["id"]] = dict(name=m["name"], valves=v)
        if m["id"] in (10003061, 10003062, 10003111, 10005063) or m["name"] in ("Perion Street Corner", "Henesys Hunting Ground II"):
            print(m["id"], m["name"], len(v), v)
    print("maps with mobs", n, "with one-way seams", k)
    (OUT2 / "valves.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
