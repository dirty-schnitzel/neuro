"""THE SAME RUNS (PLAN-simulator step 11): a change that must change nothing of the engine's runs, shown. No game, no GPU, nothing pressed. Outputs: simulator-plan/s11/.

    python tools/sim/s11_gate.py NAME        the engine with its normal settings: Neuralz and Beeperz on the three cells and The Murky Swamp II, buffs always on or cast by himself, marks, rests,
                                            6 seeds a set, 300 s -> same_NAME.jsonl (a digest of every event and key, the figures); compared with every other same_*.jsonl there

(This file also held the old simulator and the new one beside each other - the 106 hunts, one floor, the exam's hunts, the Swamp: git, until 2026-12-28; the rows: simulator-plan/s11/.)"""
import argparse
import ctypes
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.config import corpus_root  # noqa: E402

OUT = corpus_root() / "work" / "simulator-plan" / "s11"
BOTH = ("Haste", "Claw Booster")
MOST = 9                                        # workers: 10 processes at once are the user's limit for all jobs together (2026-12-28)


def sets() -> dict:
    from neuro.sim.settings import Character, Drops, Player, Settings
    P = lambda **o: Player("brain", o)                                                              # noqa: E731
    return {"HHG2": lambda s: Settings(10001011, Character("Neuralz"), fill=13, seed=s, player=P()),
            "L1": lambda s: Settings(10003061, Character("Beeperz", buffs=list(BOTH)), seed=s, player=P()),
            "AT4": lambda s: Settings(10005063, Character("Beeperz", buffs=list(BOTH)), seed=s, player=P()),
            "SWAMP, own buffs": lambda s: Settings(10003111, Character("Beeperz"), seed=s, player=P(buffs=True)),
            "SWAMP, own buffs, rests": lambda s: Settings(10003111, Character("Beeperz"), seed=s, player=P(buffs=True, rests=True)),
            "HHG2, marks, drops": lambda s: Settings(10001011, Character("recorded/JenkinsJob2-2026-12-10"), seed=s, start=16, drops=Drops(60.0, [16, 58]), player=P(marks=[16, 58]))}


def digest(job) -> dict:
    from neuro.sim.run import Run
    name, seed = job
    r = Run(sets()[name](seed)).watch().run(300.0)
    out = {"set": name, "seed": seed, "events": len(r.world.events), "keys": len(r.sent), "kills": r.kills, "seconds": r.seconds, "stop": r.stop, "digest": r.digest(),
           "figures": json.loads(json.dumps({k: v for k, v in r.measures()["figures"].items()}, default=float))}
    r.close()
    return out


def same(a) -> None:
    name = a.name
    with ProcessPoolExecutor(a.procs) as ex:
        got = list(ex.map(digest, [(k, s) for k in sets() for s in range(1, 7)]))
    (OUT / f"same_{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in got), encoding="utf-8")
    print(name, len(got), "runs,", sum(r["events"] for r in got), "events,", sum(r["keys"] for r in got), "keys")
    for p in sorted(OUT.glob("same_*.jsonl")):
        if p.stem != f"same_{name}":
            q = {(r["set"], r["seed"]): r for r in map(json.loads, p.read_text(encoding="utf-8").splitlines())}
            apart = [(r["set"], r["seed"]) for r in got if q[r["set"], r["seed"]]["digest"] != r["digest"] or q[r["set"], r["seed"]]["figures"] != r["figures"]]
            print(f"   beside {p.stem}: {len(got) - len(apart)} of {len(got)} the same to the last event, key and figure", apart)


def idle() -> None:
    """The user's own programs come first (and the workers take it over from us)."""
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x40)


def main():
    idle()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("name")
    ap.add_argument("--procs", type=int, default=MOST)
    a = ap.parse_args()
    a.procs = min(a.procs, MOST)
    OUT.mkdir(parents=True, exist_ok=True)
    same(a)


if __name__ == "__main__":
    main()
