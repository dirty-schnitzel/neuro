"""Node / edge counts of the tracker's graph (track/graph.py) and navmap's links for a few maps (read only, CPU).

usage: python graph_stats.py OUT_JSON [MAP_NAME_SUBSTRING ...]
Run from the utility-build worktree's root (sys.path[0] = its folder is inserted).
"""
import json, sys, time
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\utility-build")
sys.path.insert(0, str(ROOT))
from neuro.config import Nav, Track  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

MCW = Path(r"C:\Users\Yoav\dev\neuro\assets\mcw")


def main():
    out = sys.argv[1]
    want = sys.argv[2:] or ["Perion Street Corner"]
    names = {}
    for d in (MCW / "maps").iterdir():
        p = d / "map.json"
        if p.exists():
            m = json.loads(p.read_text(encoding="utf-8"))
            names[int(m["id"])] = (m.get("streetName", "") + " / " + m.get("name", ""), m)
    res, allstats = [], []
    for mid, (nm, m) in sorted(names.items()):
        hit = any(w.lower() in nm.lower() for w in want)
        t = time.perf_counter()
        g = Graph(m, Nav(), Track(), edges=hit)
        nodes = len(g.ids)
        if not hit:
            allstats.append((nodes, g.n_chains, len(g.ropes)))
            continue
        e = g.edges
        links = e.nav.links
        kinds = Counter(k.kind for k in links)
        pairs = {(k.src, k.dst) for k in links}
        res.append({"map": mid, "name": nm, "nodes": nodes, "floor_chains": g.n_chains, "floors": g.n_floors,
                    "ropes": len(g.ropes), "footholds": int(len(g.seg_fh)), "links": len(links),
                    "distinct_node_pairs": len(pairs), "link_kinds": dict(kinds),
                    "seconds_table": list(e.seconds.shape), "build_s": round(time.perf_counter() - t, 2),
                    "spawn_points": g.map_facts["spawn_points"]})
        print(res[-1])
    import numpy as np
    a = np.array(allstats + [(r["nodes"], r["floor_chains"], r["ropes"]) for r in res])
    summ = {"maps": int(len(a)), "nodes_p50": float(np.median(a[:, 0])), "nodes_min": int(a[:, 0].min()),
            "nodes_max": int(a[:, 0].max()), "nodes_p90": float(np.percentile(a[:, 0], 90))}
    print("all maps:", summ)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps({"maps": res, "all": summ}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
