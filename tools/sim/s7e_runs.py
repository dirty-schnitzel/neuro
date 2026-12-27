"""PLAN-simulator 7e: BEFORE AND AFTER THE ROUND, the turn alone, and the hunts' own bots against the live hunts. No game, no GPU.

    python tools/sim/s7e_runs.py cells VARIANT[,VARIANT ...] [--seeds 1-24] [--seconds 600]     the four cells, this checkout's own bot -> s7e/cells/CELL_VARIANT.jsonl, a row a seed
    python tools/sim/s7e_runs.py hunt NAME [--seeds 1-24]                                       a hunt of data/hunts.json, as long as it was, its own bot (exam.tree_of) -> s7e/runs/NAME_new_SEED.pkl.z
    python tools/sim/s7e_runs.py table | live NAME                                              before / after, paired by seed; that hunt's runs, to be held beside what was read of the live one
    python tools/sim/s7e_runs.py exam ARGS                                                      `neuro sim exam ARGS` with --workers processes
VARIANTS  new: the engine as it is; turn: with the old rule of a turn (at the key; of two in the air the one pressed last); before: the engine, the bot's look and the characters of 78de72ba, in BEFORE (a copy made with
          `git archive`, and assets/mcw): both have the same brain
--workers 14: more than the four of `neuro sim`'s own commands (PLAN-simulator, "Speed first"); a live hunt really on - its files growing - makes them wait.

THE CASTS (as s7/unnoticed/truth.py counts them): one of the bot's log is wasted when its line does not say "hit"; whether its stars hit a mob is the world's word. "The other way": he faced the other side than the bot believed."""
import argparse
import bisect
import json
import math
import os
import re
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7e")
BEFORE = OUT / "before"
CELLS = {"HHG2": {"map": 10001011, "character": {"profile": "Neuralz"}, "fill": 13, "player": {"name": "brain"}},
         "L1": {"map": 10003061, "character": {"profile": "Beeperz"}, "player": {"name": "brain", "options": {"buffs": True}}},
         "AT4": {"map": 10005063, "character": {"profile": "Beeperz"}, "player": {"name": "brain", "options": {"buffs": True}}},
         "Swamp": {"map": 10003111, "character": {"profile": "Beeperz", "changes": {"level": 35}}, "player": {"name": "brain", "options": {"buffs": True}}}}
CAST = re.compile(r"cast at ([\d.]+) s: (.+?) at mob (\S+) -> (.+)")
LIVE = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build\runs\card_hunt")


def many() -> None:
    """The pool with more than four workers, at normal priority, waiting only for a hunt that really runs."""
    from neuro.sim import experiment as X

    def on():
        files = [d / "ticks.jsonl" for d in sorted(LIVE.glob("*_card_hunt_*"))[-3:]]
        return "a hunt" if any(p.exists() and time.time() - p.stat().st_mtime < 30 for p in files) else None
    X.WORKERS, X.IDLE = 16, 0x08000000
    X.live_hunt = on
    X.Gate.__init__.__defaults__ = tuple(on if getattr(v, "__name__", "") == "live_hunt" else v for v in X.Gate.__init__.__defaults__)
    X.pool.__defaults__ = tuple(on if getattr(v, "__name__", "") == "live_hunt" else v for v in X.pool.__defaults__)


def figures(d: dict) -> dict:
    ev, m = d["events"], d["seconds"] / 60
    cast = [(e[1], e[2]) for e in ev if e[0] == "cast"]
    T, struck = [t for t, _ in cast], {e[2] for e in ev if e[0] == "star" and not e[5]}
    said = [(float(q[1]), q[4].strip()) for s in d["log"].splitlines() if (q := CAST.search(s))]

    def near(t):
        i = bisect.bisect_left(T, t)
        return min((k for k in (i - 1, i) if 0 <= k < len(T)), key=lambda k: abs(T[k] - t))
    off = statistics.median([T[near(t)] - t for t, _ in said]) if said else 0.0
    n, told = dict.fromkeys(("wasted", "no reaction, hit", "no mob in the box, hit", "other, hit", "nobody hit"), 0), 0
    for t, res in said:
        k = near(t + off)
        if abs(T[k] - t - off) > 0.12:
            continue
        told += 1
        if res == "hit":
            continue
        n["wasted"] += 1
        hit = cast[k][1] in struck
        n["nobody hit" if not hit else "no reaction, hit" if res.startswith("no reac") else "no mob in the box, hit" if res.startswith("no mob") else "other, hit"] += 1
    touch, kills = [e for e in ev if e[0] == "touch"], sum(e[0] == "kill" for e in ev)
    p = lambda v: 100 * v / max(1, told)                                                            # noqa: E731
    return {"minutes": m, "EXP an hour": 60 * sum(x for _, x in d["exp"]) / m, "kills a minute": kills / m, "casts a kill": len(cast) / max(1, kills), "wasted by the log, %": p(n["wasted"]),
            "though a mob was hit, %": p(n["wasted"] - n["nobody hit"]), "... no reaction, %": p(n["no reaction, hit"]), "... no mob in the box, %": p(n["no mob in the box, hit"]), "nobody hit, %": p(n["nobody hit"]),
            "the other way, %": None if d.get("wrong") is None else 100 * d["wrong"] / max(1, len(cast)), "contacts a minute": len(touch) / m, "hits a minute": sum(bool(e[4]) for e in touch) / m,
            "failed moves in 10 minutes": 10 * sum(bool(re.search(r"go: .*planned again", s)) for s in d["log"].splitlines()) / m, "lateness stop": float(bool(d.get("late"))), "died": float(d["died"] is not None)}


# ---- the cells --------------------------------------------------------------------------------------------------------------
def old_turn(self, t):
    if self._t >= self.swing_until:
        right, left = "right" in self.down, "left" in self.down
        if right != left:
            self.facing = 1 if right else -1
        elif right and self.body.mode == 1:             # (body.AIR)
            self.facing = 1 if self._walk_last == "right" else -1


def work() -> None:
    from neuro.nav.body import AIR
    from neuro.sim import world as W
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    assert AIR == 1
    for line in sys.stdin:
        j = json.loads(line)
        if j["variant"] == "turn":
            assert hasattr(W.World, "_face")
            W.World._face = old_turn
        r = Run(Settings.from_dict(j["settings"])).run()
        d = {"events": [(e.what, *e) for e in r.world.events], "seconds": r.seconds, "log": "\n".join(x for _, x in r.lines + r.events_log), "exp": r.exp_steps, "died": r.died, "late": r.late_stop,
             "wrong": sum(1 for c in r.casts if c["belief"] != c["facing"])}
        print("ROW", json.dumps({"seed": j["settings"]["seed"], "stop": r.stop, **figures(d)}, default=float), flush=True)
        r.close()


def cells(a) -> None:
    from neuro.sim.experiment import pool
    (OUT / "cells").mkdir(parents=True, exist_ok=True)
    for v in a.args[0].split(","):                      # (one variant a pool: a worker keeps its patch)
        jobs = []
        for seed in a.seeds:
            for cell, s in CELLS.items():
                f = OUT / "cells" / f"{cell}_{v}.jsonl"
                have = {json.loads(x)["seed"] for x in f.read_text(encoding="utf-8").splitlines()} if f.exists() else set()
                if seed not in have:
                    jobs.append((f, f"{cell} {v} {seed}", {"variant": v, "settings": {**s, "seed": seed, "seconds": a.seconds}}))

        def done(f, row):
            with open(f, "a", encoding="utf-8") as o:
                o.write(json.dumps(row) + "\n")
        pool(jobs, done, "s7e_runs", BEFORE if v == "before" else ROOT, a.workers, True)
        print(v, len(jobs), "runs", flush=True)


def table(a) -> None:
    import numpy as np
    from neuro.sim.experiment import t_limit
    rows = lambda c, v: {q["seed"]: q for q in map(json.loads, (OUT / "cells" / f"{c}_{v}.jsonl").read_text(encoding="utf-8").splitlines())}        # noqa: E731
    h = lambda d: t_limit(len(d) - 1) * d.std(ddof=1) / math.sqrt(len(d))                          # noqa: E731
    for cell in CELLS:
        new, old, turn = (rows(cell, v) for v in ("new", "before", "turn"))
        seeds = sorted(set(new) & set(old) & set(turn))
        print(f"{cell}, {len(seeds)} paired seeds: before -> after, the round's difference [95 %]; the turn's alone (after less after with the old turn)")
        for k in new[seeds[0]]:
            if k in ("seed", "stop", "minutes") or new[seeds[0]][k] is None:
                continue
            x, y, z = (np.array([q[i][k] for i in seeds], float) for q in (old, new, turn))
            n = 0 if k == "EXP an hour" else 2
            share = f"({100 * (y - x).mean() / x.mean():+.1f} %)" if x.mean() else ""
            print(f"    {k:28s}{x.mean():10,.{n}f} -> {y.mean():10,.{n}f}   {(y - x).mean():+9,.{n}f} +-{h(y - x):<7,.{n}f}{share:12s} the turn {(y - z).mean():+9,.{n}f} +-{h(y - z):,.{n}f}")


# ---- the hunts with their own bots ------------------------------------------------------------------------------------------
def hunt(a) -> None:
    from neuro.sim import exam as X
    from neuro.sim.experiment import pool
    q = next(q for q in X.hunts()["hunts"] if q["name"] == a.args[0])
    (OUT / "runs").mkdir(parents=True, exist_ok=True)
    jobs = [(f.name, f.name, {"settings": q["settings"], "seed": seed, "seconds": q["settings"]["seconds"], "variant": "new", "file": str(f)}) for seed in a.seeds
            if not (f := OUT / "runs" / f"{a.args[0]}_new_{seed}.pkl.z").exists()]
    pool(jobs, lambda name, row: print(name, row["kills"], row["touches"], row["hits"], row["stop"], flush=True), "s7d_runs", X.tree_of(q["commit"]), a.workers, True)


def live(a) -> None:
    import pickle
    import zlib

    import numpy as np
    for name in a.args:
        got = [figures(pickle.loads(zlib.decompress(f.read_bytes()))) for f in sorted((OUT / "runs").glob(f"{name}_new_*.pkl.z"))]
        print(f"{name}: {len(got)} runs, {sum(q['minutes'] for q in got):.0f} minutes; the mean +- 1 se [5-95 % of the runs]")
        for k in got[0]:
            v = [q[k] for q in got if q[k] is not None]
            if v:
                print(f"    {k:28s}{np.mean(v):10,.2f} +-{np.std(v, ddof=1) / math.sqrt(len(v)):.2f}   [{np.percentile(v, 5):,.2f}-{np.percentile(v, 95):,.2f}]")


def exam(a) -> None:
    from neuro.sim import exam as X
    X.main([*a.args, "--workers", str(a.workers), "--beside-a-hunt"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("cells", "table", "hunt", "live", "exam"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--hunt", action="append", default=[])
    ap.add_argument("--seeds", default="1-24")
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    a.seeds = list(range(int(lo), int(hi or lo) + 1))
    a.args += [x for h in a.hunt for x in ("--hunt", h)]
    sys.path[:0] = [str(HERE), str(ROOT)]
    os.environ["PYTHONPATH"] = str(HERE)                # (a worker's own folder, the tree it runs in, comes first: neuro/ is that one's, this file and s7d_runs.py are these)
    many()
    {"cells": cells, "table": table, "hunt": hunt, "live": live, "exam": exam}[a.what](a)


if __name__ == "__main__":
    main()
