"""PLAN-simulator STEP 5: IS TODAY'S SIMULATOR STILL PLAYABLE IN THE ENGINE? old_rules.OldWorld at this checkout against the engine as it was before step 5 (0685910f with old_rules.Old:
the snapshot r0_step4 of s5_rows.py), fed the same keys: the same events, to the last one. Idle priority.

    python tools/sim/s5_old.py [--seeds 5]        the keys of real brain runs (w/tapes), three cells, with and without each of step 4's two switches -> s5/old.json"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan")
CELLS = {"HHG2": ("Neuralz", 10001011, 13, ()), "L1": ("recorded/Beeperz-2026-12-22", 10003061, None, ("Haste", "Claw Booster")),
         "AT4": ("recorded/Beeperz-2026-12-22", 10005063, None, ("Haste", "Claw Booster"))}
FIELDS = {"birth": 6, "act": 5, "cast": 8, "target": 5, "star": 9, "hit": 5, "kill": 6, "touch": 8, "buff": 3, "drink": 4, "landing": 5, "drop": 2, "death": 1}


def play(root: str, seeds: int) -> list:
    """The digests, by the code under `root`."""
    old = Path(root) / "tools" / "sim" if (Path(root) / "tools").exists() else HERE
    sys.path[:0] = [root, str(old)]
    import neuro
    import old_rules
    from neuro.sim.settings import Character, Mobs, Settings
    from neuro.sim.world import World
    assert Path(neuro.__file__).resolve().is_relative_to(Path(root).resolve()), neuro.__file__
    out = []
    for cell, (who, map_id, fill, buffs) in CELLS.items():
        for switch in ({}, {"mobs": Mobs(hop=True)}, {"mobs": Mobs(follow=False, hop=False)}, {"star_moments": True}):
            if hasattr(old_rules, "OldWorld"):
                moments = switch.pop("star_moments", False)
                s = Settings(map_id, Character(who, buffs=list(buffs)), fill=fill, **({"mobs": Mobs(hop=False)} | switch))
                w = old_rules.OldWorld(s, star_moments=moments)
            else:
                s = Settings(map_id, Character(who, buffs=list(buffs)), fill=fill, **switch)
                w = World(s, sheet=old_rules.Old(who, list(buffs)))
            for seed in range(1, seeds + 1):
                w.reset(seed)
                for k in json.loads((OUT / "w" / "tapes" / f"{cell}_{seed}.json").read_text(encoding="utf-8"))["keys"]:
                    w.key(*k)
                w.run(300.0)
                rows = [[e.what, *[round(v, 6) if isinstance(v, float) else v for v in list(e)[:FIELDS[e.what]]]] for e in w.events if e.what in FIELDS]
                out.append([cell, str(switch), seed, len(rows), hashlib.sha256(json.dumps(rows).encode()).hexdigest()])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--root", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.root:
        print(json.dumps(play(a.root, a.seeds)))
        return
    P = [subprocess.Popen([sys.executable, __file__, "--seeds", str(a.seeds), "--root", r], stdout=subprocess.PIPE, text=True) for r in (str(OUT / "s5" / "snaps" / "r0_step4"), str(HERE.parents[1]))]
    was, now = (json.loads(p.communicate()[0]) for p in P)
    same = [x[3:] == y[3:] for x, y in zip(was, now)]
    print(f"{sum(same)} of {len(same)} runs the same, {min(x[3] for x in was)}-{max(x[3] for x in was)} events a run")
    for x, y, ok in zip(was, now, same):
        if not ok:
            print("  DIFFERENT", x[:4], y[:4])
    (OUT / "s5" / "old.json").write_text(json.dumps({"same": sum(same), "of": len(same), "was": was, "now": now}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
