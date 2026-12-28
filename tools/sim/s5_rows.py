"""PLAN-simulator STEP 5: THE BEFORE / AFTER ROW OF A RULE. The bot in the engine, 36 seeds of 600 s a cell; the code is a SNAPSHOT of a commit, so a batch runs on while the next rule is
built, and the row of one rule is the "before" of the next. No game, no GPU; idle priority; at most 2 workers beside a live hunt (stop rule 9). Outputs: simulator-plan/s5/rows/.

    python tools/sim/s5_rows.py snap NAME [COMMIT]                      that commit's code -> s5/snaps/NAME (the assets are this checkout's)
    python tools/sim/s5_rows.py runs NAME [CELL ...] [--seeds 36] [--first 1] [--procs 4]       -> s5/rows/<NAME>_<CELL>.jsonl, a row a run; the ones already there are kept
    python tools/sim/s5_rows.py table NAME NAME ...                     each against the one before it, by cell and pooled -> s5/rows/table.json

CELL: b_speed.CELLS, as the engine plays them by its own defaults."""
import argparse
import io
import json
import math
import subprocess
import sys
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s5")
SNAPS, ROWS = OUT / "snaps", OUT / "rows"
BUFFS = ("Haste", "Claw Booster")
CELLS = {"HHG2": ("Neuralz", 10001011, 13, ()), "L1": ("recorded/Beeperz-2026-12-22", 10003061, None, BUFFS), "AT4": ("recorded/Beeperz-2026-12-22", 10005063, None, BUFFS)}


def snap(a) -> None:
    name, commit = a.args[0], a.args[1] if len(a.args) > 1 else "HEAD"
    to = SNAPS / name
    if to.exists():
        sys.exit(f"{to} is there already")
    to.mkdir(parents=True)
    tar = subprocess.run(["git", "archive", commit, "neuro", "profiles", "styles"], cwd=ROOT, capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(tar)).extractall(to, filter="data")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(to / "assets"), str(ROOT / "assets")], check=True, capture_output=True)
    (to / "commit.txt").write_text(subprocess.run(["git", "rev-parse", commit], cwd=ROOT, capture_output=True, text=True, check=True).stdout, encoding="utf-8")
    print(to, (to / "commit.txt").read_text().strip())


def one(cell: str, seed: int, seconds: float) -> dict:
    from neuro.sim.run import Run
    from neuro.sim.settings import Character, Player, Settings
    who, map_id, fill, buffs = CELLS[cell]
    try:
        r = Run(Settings(map_id, Character(who, buffs=list(buffs)), fill=fill, seed=seed, player=Player("brain", {})))
        r.run(seconds)
    except (KeyError, IndexError, TypeError, ValueError) as e:                  # (a fault of the brain is a row, not the end of the batch)
        return {"seed": seed, "error": repr(e)}
    ev = r.world.events
    row = {"seed": seed, "error": None, "seconds": r.seconds, "kills": r.kills, "exp": r.world.exp, "casts": len(r.casts), "targets": sum(c["target"] is not None for c in r.casts),
           "touches": len(r.touches), "hits": r.hits_taken, "lost": sum(e.lost for e in ev if e.what == "touch"), "drunk": sum(e.what == "drink" for e in ev), "died": r.died, "stop": r.stop,
           "fell": r.fell, "hitting casts": sum(e.casts for e in ev if e.what == "kill"), "alive": len([m for m in r.world.state().mobs if m.state != "dying"])}
    r.close()
    return row


def have(name: str, cell: str) -> dict:
    p = ROWS / f"{name}_{cell}.jsonl"
    return {r["seed"]: r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())} if p.exists() else {}


def runs(a) -> None:
    name, cells = a.args[0], a.args[1:] or list(CELLS)
    todo = [(c, s) for s in range(a.first, a.first + a.seeds) for c in cells if s not in have(name, c)]
    if a.worker is None:
        ROWS.mkdir(parents=True, exist_ok=True)
        t = time.time()
        P = [subprocess.Popen([sys.executable, __file__, "runs", name, *cells, "--seeds", str(a.seeds), "--first", str(a.first), "--seconds", str(a.seconds), "--worker", str(i), str(a.procs)]) for i in range(a.procs)]
        bad = [p.wait() for p in P]
        print(name, {c: len(have(name, c)) for c in cells}, round(time.time() - t), "s", "A WORKER FAILED" if any(bad) else "", flush=True)
        return
    sys.path[:0] = [str(HERE)]
    from b_quiet import hunting
    from w_tapes import idle
    idle()
    sys.path[:] = [str(SNAPS / name)] + [p for p in sys.path if p not in (str(ROOT), str(ROOT / "tests"), str(ROOT / "tools" / "brain"))]
    for k in [k for k in sys.modules if k.split(".")[0] == "neuro"]:
        del sys.modules[k]
    import neuro
    assert str(SNAPS / name) in neuro.__file__, neuro.__file__
    asked = 0.0
    for cell, seed in todo[a.worker[0]::a.worker[1]]:
        while time.time() - asked > 20:
            if hunting() and a.worker[0] >= 1:                                  # (one goes on beside a live hunt: the second place is for who builds the next rule)
                time.sleep(60)
                continue
            asked = time.time()
        row = json.dumps(one(cell, seed, a.seconds), default=float) + "\n"
        with open(ROWS / f"{name}_{cell}.jsonl", "a", encoding="utf-8") as f:
            f.write(row)


PER = {"kills an hour": lambda r: r["kills"] / r["seconds"] * 3600, "EXP an hour": lambda r: r["exp"] / r["seconds"] * 3600, "casts a kill": lambda r: r["casts"] / max(1, r["kills"]),
       "dry casts": lambda r: 1 - r["targets"] / max(1, r["casts"]), "touches a kill": lambda r: r["touches"] / max(1, r["kills"]), "hits a minute": lambda r: r["hits"] / r["seconds"] * 60,
       "HP lost a minute": lambda r: r["lost"] / r["seconds"] * 60}


def table(a) -> None:
    import numpy as np
    out = []
    for was, name in zip([None, *a.args], a.args):
        for cell in CELLS:
            q = {n: {s: r for s, r in have(n, cell).items() if r["error"] is None and r["seconds"] > 0} for n in (was, name) if n}
            row, text = {"rule": name, "cell": cell, "n": len(q[name]), "errors": len(have(name, cell)) - len(q[name]), "stops": sum(r["stop"] is not None for r in q[name].values()),
                         "deaths": sum(r["died"] is not None for r in q[name].values())}, []
            for k, f in PER.items():
                v = np.array([f(r) for r in q[name].values()], float)
                row[k] = [float(v.mean()), float(v.std(ddof=1)), float(v.min()), float(v.max())]
                if was:
                    seeds = sorted(set(q[was]) & set(q[name]))
                    d = np.array([f(q[name][s]) - f(q[was][s]) for s in seeds], float)
                    base = float(np.mean([f(q[was][s]) for s in seeds]))
                    row[k] += [float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d))), base]
                    text.append(f"{k} {v.mean():.4g} ({100 * d.mean() / base:+.1f} +- {100 * row[k][5] / base:.1f} %)" if "dry" not in k else f"{k} {v.mean():.3f} ({d.mean():+.3f})")
                else:
                    text.append(f"{k} {v.mean():.4g} (sd {v.std(ddof=1):.3g})")
            out.append(row)
            print(f"{name:12s}{cell:5s} n {row['n']} " + ", ".join(text) + f"; stops {row['stops']} deaths {row['deaths']} errors {row['errors']}")
        if was:
            for k in ("kills an hour", "EXP an hour"):                          # the three cells pooled: the mean of their relative differences
                r = [x[k] for x in out if x["rule"] == name and x["cell"] in CELLS]
                d, se = np.mean([x[4] / x[6] for x in r]), math.sqrt(sum((x[5] / x[6]) ** 2 for x in r)) / 3
                print(f"{name:12s}pooled {k} {100 * d:+.1f} % [{100 * (d - 1.96 * se):+.1f}, {100 * (d + 1.96 * se):+.1f}]")
                out.append({"rule": name, "cell": "pooled", k: [float(d), se]})
    (ROWS / "table.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["snap", "runs", "table"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--seeds", type=int, default=36)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--worker", type=int, nargs=2, help=argparse.SUPPRESS)
    a = ap.parse_args()
    {"snap": snap, "runs": runs, "table": table}[a.what](a)


if __name__ == "__main__":
    main()
