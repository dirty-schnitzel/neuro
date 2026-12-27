"""PLAN-simulator STEP 7, what stands beside the exam itself (python -m neuro sim exam). No game, no GPU. Outputs: simulator-plan/s7/.

    python tools/sim/s7_gate.py written         the forecasts written down BEFORE MV-3's live hunts, by TODAY'S simulator (NOTES.md, "THE TWO FORECASTS"), against the hunts, by the rule written on
                                                2026-12-26: right = the hunt's EXP an hour within 15 % of the forecast's median. Read by c_closed.py's lines -> s7/written.json
    python tools/sim/s7_gate.py readers         the two readers of a hunt (neuro/sim/hunt.py, tools/brain/sim_exam.py) on the live hunts, measure by measure, at the reach the second one takes
    python tools/sim/s7_gate.py others          were other players there? Deaths with no EXP of ours, kills that paid a part, by five minutes (not the gate: the hunts are read whole) -> s7/others.json
    python tools/sim/s7_gate.py speed           the speed gate, both engines turn about, three times a cell -> s7/speed.jsonl

The forecast of hunt b was computed again on the hunt's own commit, begun before the hunt (docs/plans/movement/step-MV-3.md): the last one before a hunt counts."""
import argparse
import json
import sys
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


NEAR_S = 0.7                                # a mob seen dying this near one of our EXP steps is ours


def others(a) -> None:
    """From the bot's own log: the deaths it saw that paid us nothing, and the kills that paid us a part (the EXP goes by the damage done)."""
    from neuro.sim import exam as X
    from neuro.sim import hunt as H
    out = {}
    for q in X.hunts()["hunts"][:4]:
        T, exp, seen = [], [], {}
        for r in map(json.loads, open(Path(X.hunts()["where"]) / q["folder"] / "ticks.jsonl", encoding="utf-8")):
            if r["mode"] in H.OUTSIDE:
                continue
            t = r["obs"]["t"]
            T.append(t)
            exp.append(r["obs"].get("exp_points"))
            for m in r["obs"]["mobs"]:
                if m.get("kind", "mob") == "mob":
                    v = seen.setdefault(m["id"], [0, None, m["mob"]])
                    v[0] += m["state"] in ("live", "hit")
                    if m["state"] == "dying" and v[1] is None:
                        v[1] = t
        kills = H.lasting(np.array(T), exp, 1)
        at = np.array([t for t, _ in kills])
        full = {int(json.loads((ROOT / "assets" / "mcw" / "mobs" / str(k) / "mob.json").read_text(encoding="utf-8"))["info"].get("exp") or 0) for k in {v[2] for v in seen.values()}}
        dead = [v[1] for v in seen.values() if v[1] is not None and v[0] >= 6]                              # (seen alive on six looks or more: no flicker of the finder)
        foreign, part = [t for t in dead if np.abs(at - t).min() > NEAR_S], [t for t, e in kills if int(e) not in full]
        print(f"hunt {q['name']}: {len(kills)} kills, {len(part)} of them paid a part of the EXP; {len(dead)} deaths seen, {len(foreign)} with no EXP of ours")
        row = out[q["name"]] = []
        for a0 in range(0, int(T[-1]) - 60, 300):
            n = lambda v: int(sum(a0 <= t < a0 + 300 for t in v))                                           # noqa: E731,B023
            row.append({"from, min": a0 / 60, "kills": n(at), "a part of the EXP": n(part), "deaths not ours": n(foreign), "deaths seen": n(dead)})
            print("   ", row[-1])
    OUT.mkdir(exist_ok=True)
    (OUT / "others.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")


def speed(a) -> None:
    import s3_gate
    s3_gate.OUT = OUT
    OUT.mkdir(exist_ok=True)
    s3_gate.speed(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["written", "readers", "others", "speed"])
    ap.add_argument("cells", nargs="*")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    {"written": written, "readers": readers, "others": others, "speed": speed}[a.what](a)


if __name__ == "__main__":
    main()
