"""A REPAIR OF clear_pace_fix.py TRIED on stored hunts: each is played again from its seed with the patch around its arm's frozen code, and laid beside the stored run.

    python tools/brain/clear_pace_try.py --side SIDE --fix NAME[,NAME] BATCH:ARM:SEED[-SEED] ...      -> a line a run, and OUT\\try.jsonl (a run that is there is not played again)

`same`: the events the same as the stored run's to a millionth, and the second of the first other one; `stretches`: clear_pace.py's (20 s and more without a kill, 6 turns and more) before -> after; `wrong`: seconds in which the model's
middle copy held a climb key our log had up; EXP an hour before -> after."""
import argparse
import json
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clear_pace as C  # noqa: E402
import clear_pace_fix as X  # noqa: E402
import clear_pace_play as P  # noqa: E402
import clear_runs as R  # noqa: E402


def told(e) -> str:
    """An event with its numbers to a millionth: our place added up in another order differs in the 13th figure, and that is the same hunt."""
    return repr([told(x) if isinstance(x, tuple) else round(x, 6) if isinstance(x, float) else x for x in e])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--tune", action="append", default=[], help="part.name=value, more than once: on top of the arm's; the side may be another than the arm's")
    ap.add_argument("--side", required=True), ap.add_argument("--fix", default=""), ap.add_argument("--new", action="store_true", help="another side than the arm's: the repairs as built")
    a = ap.parse_args()
    P.load(C.CLEAR / "sides" / a.side)
    from neuro.sim.run import Run
    from neuro.sim.settings import Settings
    for f in filter(None, a.fix.split(",")):
        getattr(X, f)()
    said, out = [], C.OUT / "try.jsonl"
    P.watch_forecasts(said)
    have = {tuple(json.loads(x)["key"]) for x in out.read_text().splitlines()} if out.exists() else set()
    for z in a.runs:
        batch, arm, seeds = z.split(":")
        for seed in R.seeds_of(seeds):
            key = (batch, arm, seed, a.fix or " ".join(a.tune), *([a.side] if a.new else []))
            if key in have:
                continue
            while R.hunt_on():
                time.sleep(30)
            side, settings, runs = P.arm_of(batch, arm, None)
            assert side.name == a.side or a.new, f"{arm} is of {side.name}"
            if a.tune:
                o = settings["player"]["options"]
                o["tune"] = {**o.get("tune", {}), **R.tuned(a.tune)}
            r = Run(Settings.from_dict({**settings, "seed": seed})).watch()
            said.clear()
            wrong = bad = 0
            while r.goes_on(r.settings.seconds):
                r.step()
                k = P.stuck_keys(r.brain.combat.where.model)
                wrong += any(x in ("up", "down") for x in k)
                bad += bool(k)
            d = pickle.load(open(runs / f"{arm}_{seed}.pkl", "rb"))
            now = [(e.what, *e) for e in r.world.events]
            n = next((i for i, (x, y) in enumerate(zip(d["events"], now)) if told(x) != told(y)), min(len(now), len(d["events"])))
            same = n == len(now) == len(d["events"])
            other = [(i, x, y) for i, (x, y) in enumerate(zip(d["events"], now)) if told(x) != told(y)]
            q = r.eye.track
            S = [[(s["a"], round(s["b"] - s["a"]), s["turns"]) for s in C.stretches(e) if s["b"] - s["a"] >= 20 and s["turns"] >= 6]
                 for e in (d, {"looks": [tuple(x) for x in q.looks], "events": now, "keys": q.keys, "lines": r.lines})]
            was = next(json.loads(x) for x in (runs.parent / "rows.jsonl").read_text(encoding="utf-8").splitlines() if json.loads(x)["arm"] == arm and json.loads(x)["seed"] == seed)
            row = {"key": key, "same": same, "first": None if same else now[min(n, len(now) - 1)][1], "others": [len(other), len(d["events"]), len(now)], "stop": r.stop, "seconds": r.seconds, "exp": [was["figures"]["EXP an hour"], r.measures()["figures"]["EXP an hour"]], "stretches": S,
                   "wrong": wrong / 30, "bad": bad / 30, "no": sum(x.startswith("NO") for _, x in said), "flags": r.brain.combat.where.model.flags}
            with open(out, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(row) + "\n")
            print(f"{arm} {seed} [{a.fix or ' '.join(a.tune) or 'nothing'}]: {'THE SAME RUN' if same else 'other from %.1f s (%d of %d events)' % (row['first'], len(other), len(now))}; EXP {row['exp'][0]:.0f} -> {row['exp'][1]:.0f}; stretches {S[0]} -> {S[1]}; a climb key wrong {wrong / 30:.1f} s, any {bad / 30:.1f} s; "
                  f"takes refused {row['no']}, flags {row['flags']}; stop {r.stop}", flush=True)
            if other and len(other) < len(now) / 4:
                print("   ", *(f"{x} | {y}" for _, x, y in other[:3]), sep="\n    ", flush=True)
            for t, x in r.lines:
                if "refused by its forecast" in x:
                    print(f"    {t:.1f} s {x}", flush=True)
            r.close()


if __name__ == "__main__":
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    main()
