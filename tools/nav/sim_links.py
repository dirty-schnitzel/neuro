"""EVERY LINK OF THE MAPS MADE BY THE MOVER (PLAN-movement MV-3, the amendment, section 8): one try each, the mover alone in tests/mover_world.py - the real
Motor with the user's hands, our place by the real tracker from a late picture. No game, no GPU, nothing pressed.

    python tools/nav/sim_links.py [--vary] [--errors FILE.json] [--maps "Line 1" ...] [--who Neuralz ...] [--seeds 1] [--procs 4] [--out FILE.jsonl] [--list]

A TRY: we stand on the link's ground (hang on its rope) somewhere near its window, at rest; the mover is told to take this very link; it counts as landed when
the first move it makes comes down on the ground - or is caught on the rope - that the link names. `stuck`: nothing made within 12 s (done with no move:
the tracker named us on the link's far floor from the start - two floors that cross where we stood).
--vary     the body is not the mover's own model (mover_world.Vary)
--errors   ... and each flight has a recorded flight's error [[dx, dy], ...] on it
"""
import argparse
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv3")
MAPS = {"Line 1": 10003061, "Transfer Area": 10003062, "The Murky Swamp II": 10003111, "Ant Tunnel IV": 10005063, "Henesys Hunting Ground II": 10001011}
BOTH = ("Haste", "Claw Booster")
WHO = ("Neuralz", "JenkinsJob2", "Beeperz", "the final state")


def character(who: str) -> tuple:
    from arena import final_profile
    return {"Neuralz": ("Neuralz", ()), "JenkinsJob2": ("recorded/JenkinsJob2-2026-12-10", ()), "Beeperz": ("recorded/Beeperz-2026-12-22", BOTH),
            "the final state": (final_profile(), BOTH)}[who]


def cell(where: str, who: str, seed: int, vary: bool, errors) -> list:
    """One row a link."""
    from mover_world import Vary, World
    from neuro.track.graph import Graph
    g = Graph.for_map(MAPS[where], ROOT / "assets" / "mcw", edges=False)
    prof, active = character(who)
    r, out = random.Random(f"{where}{who}{seed}"), []
    first = World(g, prof, active=active)
    net, floors, ropes = first.ways.net, first.ways.map.floors, first.ways.map.ropes
    for i, k in enumerate(net.links):
        if k.kind == "walk" or not k.fast or k.slides:              # (no way counts on these)
            continue
        w = World(g, prof, active=active, seed=1000 * seed + i, tracker=True, L=0.067, vary=Vary(1000 * seed + i, errors) if vary else None)
        if k.src > 0:
            q = floors[k.src]
            w.put(k.src, min(max(r.uniform(k.lo - 200, k.hi + 200), q.left + 3), q.right - 3))
        else:
            q = ropes[-1 - k.src]
            w.put(k.src, r.uniform(q.top + 4, max(q.top + 5, q.bottom - 1)))
        w.rest(0.4)
        w.go(k.dst, float(k.at[len(k.at) // 2]))
        w.m._force([(k, None)])
        end = w.now + 12.0
        while not w.m.moves and w.now < end and w.m.status == "run":
            w.look()
        m = w.m.moves[0] if w.m.moves else None
        out.append({"map": where, "who": who, "seed": seed, "link": f"{k.kind} {k.src}>{k.dst} side {k.side}", "kind": k.kind, "window": round(k.hi - k.lo, 1), "ok": bool(m and m["ok"]),
                    "stuck": m is None and w.m.status != "done", "why": None if m is None else m.get("why"), "redraws": w.m.redraws, "secs": None if m is None else round(m["over"] - 0.4, 2), "x": None if m is None else m["x"],
                    "said": None if m is None else m["said"], "lag": round(w.model.lag, 3)})
    return out


def say(rows, listed=False) -> dict:
    kinds = Counter(x["kind"] for x in rows)
    good = Counter(x["kind"] for x in rows if x["ok"])
    print(f"{len(rows)} links tried, one try each; stuck {sum(x['stuck'] for x in rows)}; draws thrown away {sum(x['redraws'] for x in rows)}")
    for k, n in kinds.most_common():
        print(f"   {k:6s} {good[k]:5d} of {n:5d} = {100 * good[k] / n:5.1f} %")
    ropes = [x for x in rows if x["kind"] in ("grab", "hold", "down", "leap", "top", "off")]
    for name, v in (("jumps, drops, falls", [x for x in rows if x not in ropes]), ("ropes", ropes)):
        if v:
            print(f"   {name}: {100 * sum(x['ok'] for x in v) / len(v):.1f} % of {len(v)}")
    if listed:
        for x in rows:
            if not x["ok"]:
                print("  ", x)
    return {k: good[k] / n for k, n in kinds.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--vary", action="store_true")
    ap.add_argument("--errors", type=Path, default=None)
    ap.add_argument("--maps", nargs="*", default=list(MAPS), choices=list(MAPS))
    ap.add_argument("--who", nargs="*", default=list(WHO), choices=WHO)
    ap.add_argument("--seeds", type=int, default=1)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--out", type=Path, default=OUT / "links.jsonl")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--worker", type=int, nargs=2, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    cells = [(m, c, s) for s in range(1, a.seeds + 1) for m in a.maps for c in a.who]
    errors = [] if a.errors is None else json.loads(a.errors.read_text(encoding="utf-8"))
    if a.worker is not None:
        for m, c, s in cells[a.worker[0]::a.worker[1]]:
            rows = cell(m, c, s, a.vary or bool(errors), errors)
            with open(a.out, "a", encoding="utf-8") as f:
                f.write("".join(json.dumps(x) + "\n" for x in rows))
        return 0
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.unlink(missing_ok=True)
    n = min(a.procs, len(cells))
    P = [subprocess.Popen([sys.executable, __file__, *(sys.argv[1:] if argv is None else argv), "--worker", str(i), str(n)]) for i in range(n)]
    if any([p.wait() for p in P]):
        sys.exit("a worker failed")
    say([json.loads(x) for x in open(a.out, encoding="utf-8")], a.list)
    return 0


if __name__ == "__main__":
    sys.exit(main())
