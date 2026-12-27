"""WHEN A MOB'S HP METER TELLS A CAST: the first fault step 7's exam found in the engine (reported, not mended there). No game, no GPU.

    python tools/sim/s7_meter.py read [CAPTURE ...]         on the kept replays: the steps of the meter of the mob a cast hit, up to 1.15 s after its key; casts with another at the same mob within 0.9 s
                                                            are left out
    python tools/sim/s7_meter.py whatif HUNT SEED ...       a DIAGNOSIS, not the gate: the runs of that hunt's forecast (neuro/sim/data/hunts.json) once more, the meter told as the recordings have it
                                                            -> simulator-plan/s7/whatif_HUNT.jsonl
    python tools/sim/s7_meter.py table HUNT                 ... live | the forecast as it is | with that meter, the same seeds

WHAT THE RECORDINGS SAY (2026-12-27; nine of them): the meter falls in ONE step a cast, 0.05-0.2 s BEFORE the mob's hit pose, and a mob that a cast kills shows no step at all before it falls. The game
settles both stars at once. WHAT THE ENGINE TELLS (look.py): what each star leaves, when it lands: between the two stars of a killing cast, 0.12 s, the bot reads that the mob lives with less, takes
its star for landed and throws once more at a mob that is about to fall."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7")
BEFORE_S = 0.18                             # H2's and N5's median: the meter's step before the hit pose
ALONE_S, WINDOW_S = 0.9, 1.15


def read(caps) -> None:
    sys.path[:0] = [str(HERE), str(ROOT)]
    import c_windows as W
    for cap in caps or ("H2", "N5", "JJ2", "K1", "K4", "M1", "M2"):
        q, told = W.Tape(cap), {}
        for t, ms in zip(q.T, q.cp.mobs):
            for m in ms:
                told.setdefault(q.rid(m[0]), []).append((float(t), m[6] if len(m) > 6 else None, m[5]))
        n, first = Counter(), []
        for c in q.casts:
            if c["dry"] or c["how"] not in ("kill", "react") or c["tg"] not in told or c.get("held") or any(o is not c and o["tg"] == c["tg"] and abs(o["t"] - c["t"]) < ALONE_S for o in q.casts):
                continue
            v = [x for x in told[c["tg"]] if c["t"] - 0.05 <= x[0] <= c["t"] + WINDOW_S]
            pose, fell = next((t for t, _, s in v if s in ("hit", "dying")), None), next((t for t, _, s in v if s == "dying"), None)
            steps = [t for (_, a, _), (t, b, _) in zip(v, v[1:]) if b is not None and b != a and (fell is None or t < fell)]
            n["it falls" if fell else "it lives", len(steps)] += 1
            if steps and pose and not fell:
                first.append(steps[0] - pose)
        say = {w: {k: n[w, k] for (x, k) in sorted(n) if x == w} for w in ("it falls", "it lives")}
        print(f"{cap}: the meter's steps before a mob falls {say['it falls']}, of one that lives {say['it lives']}" + (
            f"; the step less the hit pose, s: p10 / 50 / 90 {np.percentile(first, (10, 50, 90)).round(3).tolist()}" if len(first) > 9 else ""), flush=True)


def whatif(hunt: str, seeds: list) -> None:
    """In the hunt's own tree (exam.tree_of), a process of its own."""
    sys.path.insert(0, str(ROOT))
    from neuro.sim import exam as X
    q = next(h for h in X.hunts()["hunts"] if h["name"] == hunt)
    OUT.mkdir(exist_ok=True)
    with open(OUT / f"whatif_{hunt}.jsonl", "a", encoding="utf-8") as f:
        code = (f"import json, runpy; play = runpy.run_path(r'{Path(__file__).resolve()}')['play']\n"
                f"for r in play({q['settings']!r}, {seeds!r}): print(json.dumps(r, default=float), flush=True)")
        p = subprocess.Popen([sys.executable, "-c", code], cwd=X.tree_of(q["commit"]), stdout=subprocess.PIPE, text=True)
        for line in p.stdout:
            f.write(line)
            f.flush()
        if p.wait():
            sys.exit("it ended with a fault")


def play(settings: dict, seeds: list):
    from neuro.sim import exam as X
    from neuro.sim import look, world
    from neuro.sim.settings import Settings
    due = world.World._due

    def remembered(self, m, star, lands):
        blows = due(self, m, star, lands)
        self.__dict__.setdefault("told", {}).setdefault((self.seed, m.id), []).append((lands[0] - BEFORE_S, sum(n or 0 for n, _ in blows)))
        return blows

    def mob(self, m, t, view):
        gone = 0
        for since, n in self.w.__dict__.get("told", {}).get((self.w.seed, m.id), ()):
            if since <= t and gone + n < m.hp_max:                      # (the cast that kills shows nothing)
                gone += n
        seen = look.in_view(m.x, m.y - look.MIDDLE_PX, view)
        state = m.state if seen else "offscreen"
        return look.Mob(m.id, m.kind, m.x, m.y, m.node, state, seen and state in ("live", "hit"), 1 - gone / m.hp_max if gone else None)
    world.World._due, look.Look._mob = remembered, mob
    for s in seeds:
        yield X.played(Settings.from_dict({**settings, "seed": s}).to_dict())


def table(hunt: str) -> None:
    sys.path.insert(0, str(ROOT))
    from neuro.sim import exam as X
    from neuro.sim import hunt as H
    from neuro.sim.settings import Settings
    q = next(h for h in X.hunts()["hunts"] if h["name"] == hunt)
    s = Settings.from_dict(q["settings"])
    sheet = X._sheet(s)
    live = H.figures(H.live(Path(X.hunts()["where"]) / q["folder"], X._roles(sheet)), s.map, sheet)
    rows = lambda p: {r["seed"]: r["read"] for r in map(json.loads, p.read_text(encoding="utf-8").splitlines()) if not r["error"]}      # noqa: E731
    now, was = rows(OUT / f"whatif_{hunt}.jsonl"), rows(X.folder() / "forecasts" / f"{hunt}_{X.fingerprint()}" / "runs.jsonl")
    both = sorted(set(now) & set(was))
    print(f"hunt {hunt}, {len(both)} seeds, the medians: live | the forecast | with the meter as recorded | the mean change")
    for k in H.RATES + H.TEN + H.SAID:
        a, b = (np.array([r[i][k] for i in both], float) for r in (was, now))
        d = 100 * (b - a) / a.mean() if a.mean() else 0 * a
        print(f"   {k:42s}{live[k]:10.2f} | {np.median(a):9.2f} | {np.median(b):9.2f} | {d.mean():+.1f} % +- {d.std(ddof=1) / len(d) ** 0.5:.1f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["read", "whatif", "table"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.what == "read":
        read(a.args)
    elif a.what == "whatif":
        whatif(a.args[0], [int(s) for s in a.args[1:]])
    else:
        table(a.args[0])


if __name__ == "__main__":
    main()
