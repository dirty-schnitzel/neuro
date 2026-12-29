"""PLAN-simulator 7d B: THE JOINTS OF A MAP'S FLOORS THAT THE CLIENT LINKS ONE WAY (docs/game_rules.md C3), and what mobs did there on the recordings. No game, no GPU; idle priority.

    python tools/sim/s7d_joint.py kinds                 every such joint of the 243 maps with mobs, by its kind -> s7d/joints.json
    python tools/sim/s7d_joint.py beside SOURCE ...     how many mobs stand on each 100 px of The Murky Swamp II's joined floors while those are in the picture, and how many cross a minute: recordings, live
                                                        hunts (s7d_unseen.py's sources) and simulated runs (s7d_runs.py's: `swamp_new` = all of them, each run a repetition)
    python tools/sim/s7d_joint.py seen CAPTURE ...      what the mobs of a kept replay did at each of its map's: over it from the floor that ends there, back on to it, or on along the other floor

THE WORDS  floor f ends at x0 with a link on to a foothold of floor g, and g's own neighbour there is another one than f's. `beyond`: g from x0 on. `beside`: g on f's side of x0 (a stub of some px, a stretch
with f over it, or nothing). "dead": the way back along g ends within one foothold of the joint; "alive": g goes on there."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "brain"), str(ROOT)]
from h_lib import idle  # noqa: E402
from neuro.track.graph import Graph  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7d")
CLEAR, ON = 15.0, 14.0


def links(m: dict) -> tuple:
    g = Graph(m, edges=False)
    F = {int(k): v for k, v in m["footholds"].items()}
    walk = lambda i: i in F and F[i]["x1"] < F[i]["x2"]                                 # noqa: E731
    of = {i: c for c in g.chains for i in c}
    points, out = Counter(int(n) for n in g.spawn_node), []
    for c in g.chains:
        for way, e, on, back in ((-1, c[0], "prev", "next"), (1, c[-1], "next", "prev")):
            i = F[e][on]
            if not walk(i) or of[i] is c:
                continue
            to, o = of[i], F[i][back]
            x0 = F[e]["x2" if way > 0 else "x1"]
            line = lambda q: ([F[j]["x1"] for j in q] + [F[q[-1]]["x2"]], [F[j]["y1"] for j in q] + [F[q[-1]]["y2"]])                                                          # noqa: E731
            gx = line(to)[0]
            out.append(dict(map=m["id"], name=m["name"], f=c[0], g=to[0], way=way, x=x0, y=F[e]["y2" if way > 0 else "y1"], off=(F[i]["x1" if way > 0 else "x2"] - x0, F[i]["y1" if way > 0 else "y2"] - F[e]["y2" if way > 0 else "y1"]),
                            dead=not walk(o) or not walk(F[o][back]), beside=(x0 - gx[0]) if way > 0 else gx[-1] - x0, length=line(c)[0][-1] - line(c)[0][0], points=(points[c[0]], points[to[0]]), lines=(line(c), line(to))))
    return g, out


def map_file(i: int) -> dict:
    return json.loads((ROOT / "assets/mcw/maps" / str(i) / "map.json").read_text(encoding="utf-8"))


def kinds() -> None:
    every, n = [], 0
    for p in sorted((ROOT / "assets/mcw/maps").glob("*/map.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        if m["mobs"]:
            n += 1
            every += links(m)[1]
    (OUT / "joints.json").write_text(json.dumps(every), encoding="utf-8")
    print(f"{len(every)} joints linked one way on {len({q['map'] for q in every})} of {n} maps; not at one point: {sum(q['off'] != (0, 0) for q in every)}")
    for name, v in (("a dead end beside", [q for q in every if q["dead"]]), ("the other floor goes on beside", [q for q in every if not q["dead"]])):
        w = [q for q in v if q["points"][0]]
        print(f"  {name}: {len(v)} on {len({q['map'] for q in v})} maps; the floor that ends there has spawn points: {len(w)} on {len({q['map'] for q in w})} maps; both ends of it: "
              f"{sum(1 for k in Counter((q['map'], q['f']) for q in w).values() if k > 1)} floors; its length {np.percentile([q['length'] for q in w], (0, 50, 100)).round()} px; "
              f"the stretch beside {np.percentile([q['beside'] for q in w], (0, 50, 100)).round()} px")


def seen(caps) -> None:
    import mv_i0_card as I
    from capload import Cap
    from t_scan import IDS
    I._clean_cap()
    all_ = defaultdict(Counter)
    for cap in caps:
        c = Cap(IDS.get(cap, cap))
        g = c.g
        tr = defaultdict(list)
        for i in range(0, len(c.T), 2):
            for m in c.mobs[i]:
                if m[5] == "live":
                    tr[m[0]].append((c.T[i], m[2], m[3]))
        for q in links(map_file(int(g.map_id if hasattr(g, "map_id") else c.stay["map"])))[1]:
            n, w, (fl, gl) = Counter(), q["way"], q["lines"]
            for v in tr.values():
                v = np.array(v)
                d = (v[:, 1] - q["x"]) * w                                  # px beyond the joint
                on_f = (v[:, 1] >= fl[0][0]) & (v[:, 1] <= fl[0][-1]) & (abs(np.interp(v[:, 1], *fl) - v[:, 2]) <= ON) & (d < -CLEAR)
                on_g = (v[:, 1] >= gl[0][0]) & (v[:, 1] <= gl[0][-1]) & (abs(np.interp(v[:, 1], *gl) - v[:, 2]) <= ON)
                apart = abs(np.interp(v[:, 1], *fl) - np.interp(v[:, 1], *gl)) > 10
                near = abs(d) < 250
                s = np.where(~near, 0, np.where(on_g & (d > CLEAR), 2, np.where(on_f & (apart | ~on_g), 1, np.where(on_g & (d < -CLEAR) & apart, 3, 0))))
                k = np.flatnonzero(s)
                for a, b in zip(k, k[1:]):
                    if s[a] != s[b] and v[b, 0] - v[a, 0] < 2.5:
                        n[{1: "f", 2: "beyond", 3: "beside"}[int(s[a])] + " -> " + {1: "f", 2: "beyond", 3: "beside"}[int(s[b])]] += 1
                # to within 25 px of it and back
                for side, name in ((1, "f"), (2, "beyond")):
                    close = False
                    for a, b in zip(k, k[1:]):
                        if s[a] != side or s[b] != side:
                            close = False
                            continue
                        close |= abs(d[b]) < 45
                        if close and abs(d[b]) > 80:
                            n[f"turned on {name}"] += 1
                            close = False
                n["on f, looks"] += int((s == 1).sum())
                n["beyond, looks"] += int((s == 2).sum())
            if n["on f, looks"] + n["beyond, looks"] > 300:
                key = (q["name"], q["f"], q["g"], "right" if w > 0 else "left", q["x"], "dead" if q["dead"] else "alive", round(q["beside"]), round(q["length"]), q["points"])
                all_[key].update(n)
                print(f"  {cap}: {key} {dict(n)}")
    print("TOGETHER")
    for k, n in all_.items():
        print(" ", k, dict(n))


PAIRS = ((83, 47, 1, 318.0), (100, 96, -1, 1044.0))


def standing(name: str) -> dict:
    """{floor: mobs a 100 px}, {pair: (over, back) a minute}: of the told ones, a floor's 100 px counted only while they are in the picture."""
    import s7d_unseen as U
    d = U.load(name)
    m = map_file(10003111)
    lines = {}
    for q in links(m)[1]:
        if (q["f"], q["g"]) in [p[:2] for p in PAIRS]:
            lines[q["f"]], lines[q["g"]] = q["lines"]
    n, looks_, side, over = Counter(), Counter(), {}, Counter()
    for i in range(0, len(d.T), 3):
        x0, y0 = d.cam[i]
        if not np.isfinite(x0):
            continue
        cells = {}
        for f, (xs, ys) in lines.items():
            for a in np.arange(xs[0], xs[-1] - 50, 100.0):
                y = float(np.interp(a + 50, xs, ys)) - 20
                if x0 + 10 <= a and a + 100 <= x0 + 1356 and y0 <= y < y0 + 700 and not (a < x0 + 215 and y < y0 + 195):
                    cells[f, a] = 1
                    looks_[f] += 1
        for z in d.mobs[i]:
            if not z[5] or z[4] not in U.ALIVE:
                continue
            for f, g, way, at in PAIRS:
                k = (z[2] - at) * way
                f_ = f if k <= 0 else g
                if abs(k) < 750 and lines[f_][0][0] <= z[2] <= lines[f_][0][-1] and abs(np.interp(z[2], *lines[f_]) - z[3]) < 14:
                    if any(c[0] == f_ and c[1] <= z[2] < c[1] + 100 for c in cells):
                        n[f_] += 1
                    s_ = 0 if abs(k) < 25 else 1 if k > 0 else -1
                    if s_:
                        was = side.get((z[0], f), s_)
                        if was != s_:
                            over[f, g, "over" if s_ > 0 else "back"] += 1
                        side[z[0], f] = s_
    minutes = float(d.T[-1] - d.T[0]) / 60
    return {"mobs": {f: n[f] / max(1, looks_[f]) for f in lines}, "a minute": {f"{f} -> {g}": (over[f, g, "over"] / minutes, over[f, g, "back"] / minutes) for f, g, _, _ in PAIRS}, "minutes": minutes}


def beside(names) -> None:
    for name in names:
        runs = sorted(q.name[:-6] for q in (OUT / "runs").glob(f"{name}_*.pkl.z")) or [name]
        v = [standing(q) for q in runs]
        say = lambda x: f"{np.mean(x):.2f}" + (f" [{min(x):.2f}-{max(x):.2f}]" if len(x) > 1 else "")                          # noqa: E731
        print(f"{name}: {len(v)} x {v[0]['minutes']:.0f} min; mobs a 100 px of the floor: " + ", ".join(f"{f} {say([q['mobs'][f] for q in v])}" for f in (83, 47, 100, 96)))
        print("      crossings a minute, over / back: " + ", ".join(f"{p} {say([q['a minute'][p][0] for q in v])} / {say([q['a minute'][p][1] for q in v])}" for p in v[0]["a minute"]))


if __name__ == "__main__":
    idle()
    if sys.argv[1:2] == ["beside"]:
        beside(sys.argv[2:])
        sys.exit()
    kinds() if sys.argv[1:2] == ["kinds"] else seen(sys.argv[2:])
