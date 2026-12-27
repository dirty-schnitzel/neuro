"""PLAN-simulator STEP 7, what stands beside the exam itself (python -m neuro sim exam). No game, no GPU. Outputs: simulator-plan/s7/.

    python tools/sim/s7_gate.py written         the forecasts written down BEFORE MV-3's live hunts, by TODAY'S simulator (NOTES.md, "THE TWO FORECASTS"), against the hunts, by the rule written on
                                                2026-12-26: right = the hunt's EXP an hour within 15 % of the forecast's median. Read by c_closed.py's lines -> s7/written.json
    python tools/sim/s7_gate.py readers         the two readers of a hunt (neuro/sim/hunt.py, tools/brain/sim_exam.py) on the live hunts, measure by measure, at the reach the second one takes
    python tools/sim/s7_gate.py kinds           what was killed, live and in the forecasts' own runs: the EXP a kill by the size of each EXP step (the map's kinds have different EXP) -> s7/kinds.json

The forecast of hunt b was computed again on the hunt's own commit, begun before the hunt (docs/plans/movement/step-MV-3.md): the last one before a hunt counts."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools" / "brain"), str(ROOT)]
OUT = Path(r"F:\dev\maple-corpus\work\simulator-plan\s7")
NOTED = {"a": 10140, "b": 40909}            # EXP an hour, NOTES.md, 2026-12-26
WRITTEN = {"a": ("20261226_005614_card_hunt_1", "mv3_fill13_roam"), "b": ("20261226_104311_card_hunt_3", "mv3_line1_roam")}


def written(a) -> None:
    import io
    import zipfile

    import c_closed as C
    out = {}
    for name, (folder, stem) in WRITTEN.items():
        real, runs = C.live(folder), []
        for z in sorted((C.SIM / "runs").glob(f"{stem}_*.zip")):
            with zipfile.ZipFile(z) as q:
                runs.append(C.rates(io.TextIOWrapper(q.open(next(x for x in q.namelist() if x.endswith("ticks.jsonl"))), encoding="utf-8")))
        row = out[name] = {"live": real, "runs": len(runs), "noted on 2026-12-26": NOTED[name]}
        for k in ("exp_h", "kills_h"):
            lo, mid, hi = np.percentile([r[k] for r in runs], (5, 50, 95))
            row[k] = {"median": mid, "5-95 %": [lo, hi], "live against it %": 100 * (real[k] / mid - 1)}
        e = row["exp_h"]
        print(f"hunt {name}: live {real['exp_h']:,.0f} EXP an hour (its own 95 %: {real['exp_h 95 %']}), {real['kills_h']:,.0f} kills, {real['minutes']} min; the forecast's {len(runs)} runs {e['median']:,.0f} "
              f"[{e['5-95 %'][0]:,.0f}-{e['5-95 %'][1]:,.0f}] (noted: {NOTED[name]:,}): {e['live against it %']:+.1f} % -> {'RIGHT' if abs(e['live against it %']) <= 15 else 'WRONG'}; "
              f"kills {row['kills_h']['median']:,.0f}: {row['kills_h']['live against it %']:+.1f} % -> {'RIGHT' if abs(row['kills_h']['live against it %']) <= 15 else 'WRONG'}; two-minute pieces {real['pieces exp_h']}")
    OUT.mkdir(exist_ok=True)
    (OUT / "written.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def _live(q: dict):
    from neuro.sim import exam as X
    from neuro.sim import hunt as H
    from neuro.sim.settings import Settings
    s = Settings.from_dict(q["settings"])
    sheet = X._sheet(s)
    return H.live(Path(X.hunts()["where"]) / q["folder"], X._roles(sheet)), s, sheet


def readers(a) -> None:
    import sim_exam as EX
    from neuro.sim import exam as X
    from neuro.sim import hunt as H
    worst = 0.0
    for q in X.hunts()["hunts"]:
        h, s, sheet = _live(q)
        ours = H.figures(h, s.map, SimpleNamespace(reach=250.0, buffs=sheet.buffs))
        theirs = EX.hunt(Path(X.hunts()["where"]) / q["folder"])
        off = {k: (ours[k], theirs[n]) for k, n in zip(H.TEN, EX.KEYS) if None not in (ours[k], theirs[n])}
        bad = {k: f"{x:.3f} / {y:.3f}" for k, (x, y) in off.items() if abs(x - y) > 1e-3}
        worst = max([worst, *(abs(x / y - 1) for x, y in off.values() if y)])
        print(f"hunt {q['name']}: {len(off) - len(bad)} of {len(off)} the same; else (this reader / sim_exam.py): {bad}")
    print(f"the largest difference {100 * worst:.1f} %")


def kinds(a) -> None:
    from neuro.sim import exam as X
    from neuro.sim import hunt as H
    out = {}
    for q in X.hunts()["hunts"][:4]:
        h, _, _ = _live(q)
        n = Counter(int(v) for _, v in H.lasting(h.t, h.exp, 1))
        out[q["name"]] = {"live": dict(sorted(n.items()))}
        print(q["name"], "live kills by their EXP:", dict(sorted(n.items())))
    OUT.mkdir(exist_ok=True)
    (OUT / "kinds.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["written", "readers", "kinds"])
    a = ap.parse_args()
    {"written": written, "readers": readers, "kinds": kinds}[a.what](a)


if __name__ == "__main__":
    main()
