"""PLAN-movement step MV-1's ARENA gate: the utility brain on whole maps (tests/arena_floors.py: the real brain, Door and
Motor on a fake clock, today's physics, every floor, rope and spawn point) with FOUR characters' facts - Neuralz,
JenkinsJob2's reference, the reference's (Beeperz with Haste and the Booster) and the final state's (Speed 140, Jump
120) - on the graphs of three maps. No game, no GPU, nothing pressed. Its kills and EXP an hour are never reported as a
result (stop rules 9 and M1).

    python tools/brain/where_arena.py [--mode roam marks] [--seconds 600] [--seeds 1 2 ...] [--who ...] [--maps ...]
                                      [--procs 4] [--out DIR]

The gate's rows:
  roam     kills from 3 or more grounds in every run; 0 `stuck` (10 s of nothing with a mob known, standing by choice too);
           no fall out of the map, no stop
  marks    platform mode on two grounds (`arena_floors.two_marks`), the floor taken away under us each 60 s: 0 `go` and 0
           approaches to an unmarked place, and home again within the leash + the way foretold + 15 s after every time off
           the marks
  reported beside them: `go` by kind, failed links by name, times on the marks' dry line, the brain's ms a tick (read it
  from a run alone on the machine: `--procs 1`)
-> F:/dev/maple-corpus/work/movement-plan/mv1/where_arena_<mode>.json
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from arena import final_profile  # noqa: E402
from arena_floors import Floors, two_marks  # noqa: E402

from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "movement-plan" / "mv1"
BOTH = ("Haste", "Claw Booster")
WHO = {"Neuralz": lambda **kw: Floors("Neuralz", **kw),
       "JenkinsJob2": lambda **kw: Floors("recorded/JenkinsJob2-2026-12-10", power=48, **kw),
       "the reference": lambda **kw: Floors("recorded/Beeperz-2026-12-10", power=200, active=BOTH, **kw),
       "the final state": lambda **kw: Floors(final_profile(), power=200, active=BOTH, **kw)}
MAPS = {"Henesys Hunting Ground II": 10001011, "Line 1": 10003061, "Ant Tunnel IV": 10005063}
GROUNDS = 3


def calm() -> None:
    """A worker at idle priority: other sessions and the game go first."""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def one(job) -> dict:
    mode, who, where, seed, seconds = job
    t0 = time.perf_counter()
    kw = {"marks": two_marks(MAPS[where]), "drops": 60.0} if mode == "marks" else {}
    f = WHO[who](map_id=MAPS[where], seed=seed, **kw).run(seconds)
    return {"mode": mode, "who": who, "map": where, "seed": seed, **f.floors(), "wall": round(time.perf_counter() - t0, 1)}


def misses(r: dict) -> list:
    """What a run misses of its gate."""
    out = [k for k in ("fell", "stop") if r[k]]
    if r["stuck"]:
        out.append(f"stuck {r['stuck']}")
    if r["mode"] == "roam" and len(r["grounds"]) < GROUNDS:
        out.append(f"kills from {len(r['grounds'])} grounds")
    if r["wrong_n"]:
        out.append(f"{r['wrong_n']} to an unmarked place")
    if r["late_home"]:
        out.append(f"late home {r['late_home']}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mode", nargs="+", default=["roam", "marks"], choices=["roam", "marks"])
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--who", nargs="+", default=list(WHO), choices=list(WHO))
    ap.add_argument("--maps", nargs="+", default=list(MAPS), choices=list(MAPS))
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    bad = 0
    jobs = [(mode, w, m, s, a.seconds) for s in a.seeds for w in a.who for m in a.maps for mode in a.mode]
    with ProcessPoolExecutor(min(a.procs, len(jobs)), initializer=calm) as ex:
        every = []
        for r in ex.map(one, jobs):             # in the jobs' order; a miss is told as soon as its run is in
            every.append(r)
            if misses(r) or len(every) % 24 == 0:
                print(f"{len(every)} of {len(jobs)}" + (f"   MISSED {r['mode']} {r['who']}, {r['map']}, seed {r['seed']}: "
                                                        + "; ".join(misses(r)) if misses(r) else ""), flush=True)
    for mode in a.mode:
        rows = [r for r in every if r["mode"] == mode]
        (a.out / f"where_arena_{mode}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
        print(f"== {mode}: {len(rows)} runs of {a.seconds:.0f} s")
        for w in a.who:
            for m in a.maps:
                rs = [r for r in rows if (r["who"], r["map"]) == (w, m)]
                go, links = Counter(), Counter()
                for r in rs:
                    go.update(r["go"])
                    links.update(r["failed"])
                mid = sorted(r["ms"][0] for r in rs)[len(rs) // 2]
                home = [x[1] for r in rs for x in r["away"] if x[1] is not None]
                off = sum(bool(misses(r)) for r in rs)
                bad += off
                print(f"{w:15s} {m:25s} grounds {min(len(r['grounds']) for r in rs)}-{max(len(r['grounds']) for r in rs)}"
                      f"  stuck {sum(r['stuck'] for r in rs)}  kills {min(r['kills'] for r in rs)}-{max(r['kills'] for r in rs)}"
                      f"  touches/kill {sum(r['touches'] for r in rs) / max(1, sum(r['kills'] for r in rs)):.2f}  go {dict(go)}"
                      f"  p50 {mid:.2f} ms" + (f"  drops {sum(r['drops'] for r in rs)}, off the marks {len(home)}, home after "
                                               f"{max(home, default=0):.0f} s at most, dry lines {sum(r['dry_lines'] for r in rs)}"
                                               if mode == "marks" else ""))
                if links:
                    print("      links failed: " + ", ".join(f"{k} {n}" for k, n in links.most_common(6)))
                for r in rs:
                    if misses(r):
                        print(f"      MISSED seed {r['seed']}: " + "; ".join(misses(r)))
    print("GATE " + (f"MISSED by {bad} runs" if bad else "MET"))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
