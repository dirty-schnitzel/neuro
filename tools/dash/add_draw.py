"""A card hunt recorded before its looks held the bot's boxes (`timings.draw`, PLAN-dashboard step 5) -> a copy that holds
them, made by the bot's own neuro/dash/draw.py from what the record has: for the replayer (tools/dash/replay.py --card), no
measurement of the bot. The run itself is only read.

    .venv\\Scripts\\python tools\\dash\\add_draw.py RUN OUT --character NAME

From the record: us (timings.track.us: [x, y, place, facing]), the mobs' places and states (timings.track), the camera,
the brain's log, the keys sent (timings.keys). NOT in it, so rebuilt here: a mob's pose (the look's fit sighting of its kind
nearest to it, within 40 px; else its last one), the floor under us (the map's graph: the surface under our feet), the end
of the way (the brain's last `go` act while its state is "go"). The throw area by draw.py's rule: from our feet, for config
Events.throw_show_s after a key-down of the character's attack key (its profile's); a held key's casts again (the
Situation's `casts`) are not in the record, so they show none here. Reported: the cost a look and how much longer the
ticks file became."""
import argparse
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro import profile  # noqa: E402
from neuro.config import Config  # noqa: E402
from neuro.dash.draw import Drawing  # noqa: E402
from neuro.track import facts as F  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

ASSETS = ROOT / "assets" / "mcw"


def floor_under(graph, chains, x, y) -> int:
    """The first surface at or under (x, y); 5 px of grace."""
    best = (1e9, 0)
    for node, ol in chains:
        if ol[3][0] <= x <= ol[3][-1]:
            d = float(graph.surface_y([node], [x])[0]) - y
            if -5 <= d < best[0]:
                best = (d, node)
    return best[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--character", required=True)
    a = ap.parse_args()
    map_id = next(int(x.split()[1]) for x in (a.run / "log.txt").read_text("utf-8").splitlines() if x.startswith("map "))
    graph = Graph(json.loads((ASSETS / "maps" / str(map_id) / "map.json").read_text(encoding="utf-8")))
    chains = [(n, graph.outline(n)) for n in graph.index if graph.outline(n) is not None]
    reg = F.base(Config())
    F.add_profile(reg, profile.load(a.character))
    band, attack = tuple(reg.get("us.throw_band")), reg.get("key.role.attack")
    rows = [json.loads(x) for x in (a.run / "ticks.jsonl").read_text(encoding="utf-8").splitlines()]
    kinds = {m[1] for r in rows for m in ((r["timings"].get("track") or {}).get("mobs") or ())}
    info = {k: json.loads((ASSETS / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8")) for k in kinds}
    fall = {k: (v["frames"].get("stand") or v["frames"].get("move") or v["frames"]["fly"])[0] for k, v in info.items()}
    tracker = NS(records=[], kinds={k: NS(lt=f["lt"], rb=f["rb"]) for k, f in fall.items()})
    per = NS(kit=NS(mobs=info, graph=graph), mob_tracker=tracker, parts={}, us=None, cfg=Config())
    drawing, poses, way, ms, before, after, keys = Drawing(per), {}, None, [], 0, 0, []
    a.out.mkdir(parents=True, exist_ok=True)
    for name in ("log.txt", "keys.jsonl", "numbers.json"):
        shutil.copyfile(a.run / name, a.out / name)
    with open(a.out / "ticks.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            tm, cam = r["timings"], r["obs"]["scene_cam"]
            before += len(json.dumps(r))
            tr, u = tm.get("track"), tm.get("u")
            keys += [{"t": t, "key": k, "down": down} for t, k, down in tm.get("keys") or ()]   # (a look with no list:
            if tr and u and cam:                                                                 # to the next one's)
                fits = [(m["type"], m["feet"][0] + cam[0], m["feet"][1] + cam[1], m["pose"], m["facing"])
                        for m in (r.get("facts") or {}).get("fit") or ()]
                tracker.records = []
                for mid, kind, x, y, _, state, seen in tr["mobs"]:
                    near = min(((abs(m[1] - x) + abs(m[2] - y), m) for m in fits if m[0] == kind), default=(99, None))
                    if seen and near[0] <= 40:
                        poses[mid] = near[1][3], 1 if near[1][4] == "right" else -1
                    pose, facing = poses.get(mid, ("stand_0", -1))
                    tracker.records.append(NS(id=mid, kind=kind, x=x, y=y, state=state, seen=seen, confirmed=True, pose=pose,
                                              facing=facing))
                us = tr["us"]
                floor = floor_under(graph, chains, us[0], us[1]) if us else 0
                s = NS(seen=us is not None, x=us and us[0], y=us and us[1], facing=us[3] if us else 0, floor=floor,
                       casts=(), f=NS(band=band, attack_key=attack))
                t = (u["goals"].get("combat") or {}).get("terms") or {}
                go = [x for x in u["acts"] if x["act"] == "go"]
                way = NS(node=go[-1]["to"], x=go[-1]["x"]) if go else way if t.get("state") == "go" else None
                p = (t.get("where") or {}).get("pick")
                brain = NS(situation=s, log=u, combat=NS(way=way, pick=p and NS(node=p[1], x=p[2]), approach=t.get("approach"),
                                                         walk=t.get("walk") or 0))
                per.parts = {}
                tm["draw"] = drawing.look(NS(scene_cam=cam, t=r["obs"]["t"]), brain, keys)
                keys = []
                tm["parts"]["draw"] = per.parts["draw"]
                ms.append(per.parts["draw"])
                if drawing.off:
                    return 1
            line = json.dumps(r)
            after += len(line)
            f.write(line + "\n")
    ms.sort()
    print(f"{len(ms)} of {len(rows)} looks with their boxes -> {a.out}; a look's list p50 / p99 / max {ms[len(ms) // 2]} / "
          f"{ms[int(.99 * len(ms))]} / {ms[-1]} ms; the ticks file {before / len(rows):.0f} -> {after / len(rows):.0f} bytes a "
          f"tick (+{100 * (after - before) / before:.1f} %)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
