"""Movement plan, measurement F2: floors the client marks forbidFallDown (down + jump does nothing there), from which navmap's
builder still makes drop links (it does not read the flag). Every map of assets/mcw; no capture needed.

    python tools/nav/mv_f2_nodrop.py          # -> F2/nodrop.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.nav.navmap import NavMap, _samples  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

rows, n = [], 0
for f in sorted((ROOT / "assets" / "mcw" / "maps").glob("*/map.json")):
    m = json.loads(f.read_text(encoding="utf-8"))
    try:
        g = Graph(m, edges=False)
    except Exception as e:                              # a map with no footholds
        print("skipped", f.parent.name, repr(e))
        continue
    n += 1
    nm = NavMap(g.platforms, g.ropes, g.walls)
    for i, p in g.platforms.items():
        seg = [j for j in range(len(g.seg_x1)) if g.seg_node[j] == i and (g.seg_forbid[j] or g.seg_cant[j])]
        if not seg:
            continue
        under = {w.id for j in seg for x in _samples(g.seg_x1[j], g.seg_x2[j]) if (w := nm.below(x, p.y_at(x) + 4)) is not None}
        if under:
            rows.append(dict(map=g.map_id, name=g.name, floor=i, spawns=int((g.spawn_node == i).sum()), under=sorted(under)))
sp = [r for r in rows if r["spawns"]]
print(n, "maps;", len({r["map"] for r in rows}), "have a no-drop floor with a floor under it;", len({r["map"] for r in sp}),
      "of them with mobs spawning on that floor:", len(sp), "floors")
for r in sp[:40]:
    print("  ", r["map"], r["name"], r["floor"], "spawns", r["spawns"], "->", r["under"][:8])
(Path(r"F:\dev\maple-corpus\work\movement-plan\F2") / "nodrop.json").write_text(json.dumps(rows), encoding="utf-8")
