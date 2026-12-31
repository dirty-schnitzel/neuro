"""Are the alternative's answers a human's? The answers of the simulated bot (some seeds pooled), base and changed, beside the live bot's and the user's: p5 p10 p50 p90, the least, the share under
the user's own 5th percentile. Run in a side's folder: neuro is the side's.
    cd SIDE; python .../tools/brain/stall_dist.py 91 92 93 94 95 96"""
import contextlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import neuro.sim.run as X  # noqa: E402
from neuro.sim.players import record as R  # noqa: E402
from neuro.sim.settings import Settings  # noqa: E402

sys.path.insert(1, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import mv4d_runs as V  # noqa: E402
import stall_runs as W  # noqa: E402
import stall_lib as Z  # noqa: E402
import stall_moments as M  # noqa: E402
from stall_cycles import gaps  # noqa: E402

R.Record = W._record()
T3 = {"utility.stall_turn": True, "utility.stall_top": True, "utility.stall_plant": True}


def read(z):
    q = [x for x in gaps(z) if x["k"] == "run"]
    f = lambda v: [x["cyc"] - max(x["sw"], x["land"] or 0) for x in v]                                  # noqa: E731
    top = [M.answer(z, t) for t, _ in M.events(z)["rope's top"]]
    from stall_cycles import kind
    held = [x["gap"] for x in gaps(z) if x["a"] in ("ground", "hold") and x["b"] in ("ground", "hold") and abs(x["gap"]) < 0.03]
    return {"turn": f([x for x in q if not x["side"]]), "same side": f([x for x in q if x["side"]]), "rope's top": [a["cast"] for a in top if a["shoot"]], "held a minute": [len(held) / z.min]}


def main():
    D = {}
    for s in Z.BOTS + Z.USERS:
        if s != "SIM":
            r = read(Z.load(s))
            for k in ("bot, live",) if s in ("H7", "H4", "H3") else (s, "user"):
                for a, v in r.items():
                    D.setdefault(k, {}).setdefault(a, []).extend(v)
    for nm, tune in (("sim, base", {}), ("sim, three", T3)):
        for seed in map(int, sys.argv[1:]):
            c = V.CELLS["swamp"]
            r = X.Run(Settings.from_dict({**c, "player": {"name": "brain", "options": {**c["player"]["options"], "tune": tune}}, "seed": seed, "seconds": 600.0})).watch().run()
            for a, v in read(W.reader(r)).items():
                D.setdefault(nm, {}).setdefault(a, []).extend(v)
            r.close()
    for a in ("turn", "rope's top", "same side"):
        lo = np.percentile(D["user"][a], 5)
        print(a, f"(the user's 5th percentile {lo:.3f} s)")
        for k in ("user", "CF", "K3", "bot, live", "sim, base", "sim, three"):
            v = np.array(D[k][a])
            print(f"   {k:11s} n {len(v):5d}  min {v.min():.3f}  p5 10 50 90: " + " ".join(f"{x:.3f}" for x in np.percentile(v, [5, 10, 50, 90])) + f"  under it {100 * np.mean(v < lo):.1f} %")
    print("held casts a minute (a ground or held shot, the next within 0.03 s of its swing's end):", {k: round(float(np.mean(D[k]["held a minute"])), 2) for k in D})
    json.dump(D, open(Z.OUT / "dist.json", "w"), default=float)


if __name__ == "__main__":
    main()
