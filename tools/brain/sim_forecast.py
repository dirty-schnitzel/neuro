"""THE FORECAST OF A LIVE HUNT, and the simulator's gate (PLAN-movement, the amendment, sections 8 and 9): this checkout's brain and Motor in
the simulator (neuro/sim). No game, no GPU, nothing pressed.

    python tools/brain/sim_forecast.py NAME [--mode roam|marks|gate] [--off] [--set utility.field=value] [--cap N] [--seconds 900] [--seeds 48]
                                       [--procs 8] [--who Neuralz] [--map "Henesys Hunting Ground II"] [--keep] [--rep 0]

--mode   roam: a hunt over the whole map, its ten measures by sim_exam.py's reader; marks: platform mode on two floors (--seconds 120);
         gate: 4 characters x 3 maps x 2 modes, 10 minutes each: Neuralz on Henesys Hunting Ground II 20 seeds, the 11 others 3 (106 runs). Neuralz (level 15) and
         JenkinsJob2 (13) cannot hunt on Ant Tunnel IV - every touch there takes a quarter of their HP, a cast next to nothing - so their hunts there are
         more seeds of Line 1 (the user, 2026-12-28; the old simulator gave everybody 532 HP)
--rep    the gate's repetition: seeds of its own, 20 further each
--off    the walk through the last kill switched off (utility.walk_on)
--set    another config value for these runs
--cap    THE MAP'S FILL, an input: the mobs it is filled up to, from a census (tools/brain/mob_census.py: `fill`); left out: the capacity's formula
--keep   each roam run's folder zipped (sim_exam.py again NAME, sim_clocks.py)
-> F:/dev/maple-corpus/work/movement-plan/sim/<NAME>_<roam|off|marks|gate>.jsonl and its table. The seeds are independent runs: --procs of them at once, at
idle priority (a run of 15 minutes takes about a minute). THE GATE runs while nobody plays or measures; the brain's ms are read from a run alone."""
import argparse
import ast
import ctypes
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tests"), str(ROOT)]
import sim_exam as EX  # noqa: E402

LIVE_CELL = ("Neuralz", "Henesys Hunting Ground II")
MAPS = {"Henesys Hunting Ground II": 10001011, "Line 1": 10003061, "Ant Tunnel IV": 10005063}


WHO = ("Neuralz", "JenkinsJob2", "the reference", "the final state")            # (tests/sim_bot.py knows them)
ALONE = {"Beeperz": ("recorded/Beeperz-2026-12-22", {"live_buffs": True})}       # of a live run, not in the gate's table: Beeperz as in play, his buffs his own to cast


TOO_LOW = ("Neuralz", "JenkinsJob2")             # for Ant Tunnel IV


def cells(a) -> list:
    """[(seed, mode, character, map)] of this forecast's runs."""
    if a.mode != "gate":
        return [(s, a.mode, a.who, a.map) for s in range(1, a.seeds + 1)]
    every = [(s, m, w, at) for s in range(1, 21) for m in ("roam", "marks") for w in WHO for at in MAPS if s <= 3 or (w, at) == LIVE_CELL]
    more = 20 * a.rep
    return [(s + 3 + more, m, w, "Line 1") if at == "Ant Tunnel IV" and w in TOO_LOW else (s + more, m, w, at) for s, m, w, at in every]


def one(a, i: int, cell, out: Path) -> dict:
    import sim_bot as bot
    seed, mode, w, at = cell
    char, kw = ALONE.get(w, (w, {}))
    tune = {s.split("=")[0]: ast.literal_eval(s.split("=")[1]) for s in a.set}
    if a.off:
        tune["utility.walk_on"] = False
    if mode == "marks":
        kw = {**kw, "marks": bot.two_marks(MAPS[at]), **({"drops": 60.0} if a.mode == "gate" else {})}
    f = bot.hunt(char, MAPS[at], seed=seed, fill=a.cap, tune=tune, **kw)
    if mode == "roam" and a.mode == "roam":
        f.film = []
    f.run(a.seconds)
    row = {"seed": seed if a.mode != "gate" else i, "of": seed, "mode": mode, "who": w, "map": at, "cap": f.cap, "seconds": round(f.seconds, 1), "arena": f.floors()}
    row["down_at_end"] = f.let_go()
    if f.film is not None:
        live = [sum(m["state"] in ("live", "hit") for m in r["obs"]["mobs"]) for r in f.film if r["obs"]["me_map"]]
        row["in view"] = round(float(np.mean(live)), 2)
        row["exam"] = EX.simulated(f, keep=out.parent / "runs" / f"{out.stem}_{seed}" if a.keep else None)
    return row


def misses(x: dict) -> list:
    r = x["arena"]
    return [n for n, f in (("stuck", r["stuck"]), ("fell out", r["fell"]), ("stop", r["stop"] or r["late_stop"]), ("died", r["died"] is not None),
                           ("a key down at the end", x["down_at_end"]), ("kills from under 3 floors", x["mode"] == "roam" and len(r["grounds"]) < 3),
                           ("went to an unmarked place", x["mode"] == "marks" and r["wrong_n"]), ("home late", x["mode"] == "marks" and r["late_home"]),
                           ("home late or not: not known", r["late_home"] is None)) if f]


def table(a, rows) -> None:
    off = [y[1] or 0 for x in rows for y in x["arena"]["away"]]
    if a.mode == "roam":
        v = [x["exam"] for x in rows]
        print(f"{len(v)} runs of {a.seconds:.0f} s, the map filled to {rows[0]['cap']}{', the walk through the last kill off' if a.off else ''}{' ' + str(a.set) if a.set else ''}; "
              f"live mobs in view {np.mean([x['in view'] for x in rows]):.2f}; last kills a run {np.median([x['cases'] for x in v]):.0f}")
        for k in EX.KEYS:
            print("   {:40s} {:.2f} [{:.2f}-{:.2f}]".format(k, *np.array(EX.span(v, k))[[1, 0, 2]]))
        for k in ("the most failures of one link", "longest stay on small steps, s"):
            print(f"   {k}: at most {max(x[k] for x in v)}")
        for k in (x for x in EX.MOVES if x in v[0]):
            print("   {:40s} {:.3f} [{:.3f}-{:.3f}]".format(k, *np.array(EX.span(v, k))[[1, 0, 2]]))
        print(f"   five long floors with a kill in {sum(x['long floors with a kill'] >= 5 for x in v)}; the other rows missed: {[(x['of'], misses(x)) for x in rows if misses(x)]}")
    elif a.mode == "marks":
        print(f"{len(rows)} stays of {a.seconds:.0f} s: gate rows passed in {sum(not misses(x) for x in rows)}; times off the marks a stay {len(off) / len(rows):.2f}, the longest way "
              f"home {max(off, default=0)} s; kills a minute {np.mean([60 * x['arena']['kills'] / x['seconds'] for x in rows]):.1f}")
    else:
        live = [x for x in rows if (x["who"], x["map"]) == LIVE_CELL]
        rest = [x for x in rows if (x["who"], x["map"]) != LIVE_CELL]
        good = sum(not misses(x) for x in live), sum(not misses(x) for x in rest)
        print(f"THE GATE, {len(rows)} runs of {a.seconds:.0f} s: {' on '.join(LIVE_CELL)} {good[0]} of {len(live)} (all of them); the other characters and maps {good[1]} of {len(rest)} "
              f"(at most 3 misses) -> {'MET' if good[0] == len(live) and len(rest) - good[1] <= 3 else 'MISSED'}")
        for x in rows:
            if misses(x):
                print(f"   {x['who']} | {x['map']} | {x['mode']} | seed {x['of']} | {', '.join(misses(x))} | ways home {x['arena']['away'] if x['mode'] == 'marks' else '-'}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("name")
    ap.add_argument("--mode", default="roam", choices=["roam", "marks", "gate"])
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--cap", type=int, default=None)
    ap.add_argument("--seconds", type=float, default=900.0)
    ap.add_argument("--seeds", type=int, default=48)
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--who", default=LIVE_CELL[0])
    ap.add_argument("--map", default=LIVE_CELL[1], choices=MAPS)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--rep", type=int, default=0)
    ap.add_argument("--worker", type=int, nargs=2, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.mode == "gate":
        a.seconds = 600.0
    out = EX.OUT / f"{a.name}_{'off' if a.off else a.mode}.jsonl"
    if a.worker is not None:
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)            # idle
        for i, cell in list(enumerate(cells(a), 1))[a.worker[0]::a.worker[1]]:
            row = one(a, i, cell, out)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, default=float) + "\n")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    n = min(a.procs, len(cells(a)))
    P = [subprocess.Popen([sys.executable, __file__, *(sys.argv[1:] if argv is None else argv), "--worker", str(i), str(n)]) for i in range(n)]
    if any([p.wait() for p in P]):
        sys.exit("a worker failed: no forecast")
    rows = sorted((json.loads(x) for x in open(out, encoding="utf-8")), key=lambda r: r["seed"])
    out.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    table(a, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
