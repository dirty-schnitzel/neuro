"""C, the closed loop: KILLS AND EXP AN HOUR of the bot's live hunts on Henesys Hunting Ground II against the simulated runs of the same brain, the same length and each
hunt's own fill (the movement plan's kept runs, made with tools/brain/sim_forecast.py --keep at the time). Both sides are read by the same lines: the EXP number in
ticks.jsonl, rests, lost cameras and the user's own keys cut out (sim_exam.played).

    python tools/sim/c_closed.py
A kill = an EXP step (alone on the map: every step is ours). -> F:/dev/maple-corpus/work/simulator-plan/c/closed.json"""
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "brain"), str(ROOT)]
import sim_exam as EX  # noqa: E402

SIM = Path(r"F:\dev\maple-corpus\work\movement-plan\sim")
LIVE = Path(r"C:\Users\Yoav\dev\neuro\.claude\worktrees\movement-build\runs\card_hunt")
PAIRS = {"hunt 1 (10 min, the walk through the last kill off)": ("20261224_092642_card_hunt_1", "hunt1cam_off", "mv1_off"),
         "hunt 2 (15 min)": ("20261224_094234_card_hunt_2", "hunt2cam_roam", "mv1cam_roam")}


def rates(lines) -> dict:
    t, e = [], []
    for x in lines:
        o = json.loads(x)["obs"]
        if o.get("exp_points") is not None:
            t.append(o["t"])
            e.append(o["exp_points"])
    h, d = (t[-1] - t[0]) / 3600, np.diff(e)
    up = d[d > 0]
    return {"minutes": round(60 * h, 2), "kills": int(len(up)), "exp": int(up.sum()), "kills_h": len(up) / h, "exp_h": up.sum() / h, "exp a kill": up.sum() / max(1, len(up))}


def live(name: str) -> dict:
    d, cut = EX.played(LIVE / name)
    try:
        with open(d / "ticks.jsonl", encoding="utf-8") as f:
            r = rates(f)
        # five pieces: the spread inside one hunt
        rows = [json.loads(x)["obs"] for x in open(d / "ticks.jsonl", encoding="utf-8")]
        t = np.array([o["t"] for o in rows if o.get("exp_points") is not None])
        d_ = np.diff(np.array([o["exp_points"] for o in rows if o.get("exp_points") is not None]), prepend=0)
        d_[0] = 0
        up = np.where(d_ > 0, d_, 0)                                # (the number starts again at a level-up: only its rises count)
        k = np.linspace(t[0], t[-1] + 1e-6, int((t[-1] - t[0]) // 120) + 1)
        r["pieces exp_h"] = [round(float(up[(t >= a) & (t < b)].sum() / (b - a) * 3600)) for a, b in zip(k, k[1:])]
        r["pieces kills_h"] = [round(float((up[(t >= a) & (t < b)] > 0).sum() / (b - a) * 3600)) for a, b in zip(k, k[1:])]
        for what in ("exp_h", "kills_h"):                           # the hunt's own uncertainty: its two-minute pieces drawn again
            v, rng = np.array(r[f"pieces {what}"], float), np.random.default_rng(1)
            m = rng.choice(v, (4000, len(v))).mean(axis=1)
            r[f"{what} 95 %"] = [round(float(x)) for x in np.percentile(m, (2.5, 97.5))]
        return {**r, "s left out": round(cut, 1)}
    finally:
        if d.parent.name.startswith("exam_"):
            shutil.rmtree(d.parent, ignore_errors=True)


def main():
    out = {}
    for name, (folder, *stems) in PAIRS.items():
        real = live(folder)
        row = {"live": real}
        print(f"{name}: live {real['kills_h']:.0f} kills an hour, {real['exp_h']:.0f} EXP an hour, {real['exp a kill']:.2f} EXP a kill ({real['minutes']} min, "
              f"{real['s left out']} s left out); its own 95 %: kills {real['kills_h 95 %']}, EXP {real['exp_h 95 %']}; two-minute pieces {real['pieces exp_h']}")
        for stem in stems:
            runs = []
            for z in sorted((SIM / "runs").glob(f"{stem}_*.zip")):
                with zipfile.ZipFile(z) as q:
                    n = next(x for x in q.namelist() if x.endswith("ticks.jsonl"))
                    runs.append(rates(io.TextIOWrapper(q.open(n), encoding="utf-8")))
            if not runs:
                print(f"   {stem}: no kept runs")
                continue
            q = {}
            for k in ("kills_h", "exp_h", "exp a kill"):
                v = np.array([r[k] for r in runs])
                q[k] = {"median": float(np.median(v)), "mean": float(v.mean()), "p5": float(np.percentile(v, 5)), "p95": float(np.percentile(v, 95)), "sd": float(v.std(ddof=1)),
                        "median against live %": round(100 * (float(np.median(v)) / real[k] - 1), 1)}
            row[stem] = {"runs": len(runs), **q}
            print(f"   {stem} ({len(runs)} runs): kills {q['kills_h']['median']:.0f} [{q['kills_h']['p5']:.0f}-{q['kills_h']['p95']:.0f}] = {q['kills_h']['median against live %']:+.1f} %; EXP "
                  f"{q['exp_h']['median']:.0f} [{q['exp_h']['p5']:.0f}-{q['exp_h']['p95']:.0f}] sd {q['exp_h']['sd']:.0f} = {q['exp_h']['median against live %']:+.1f} %; EXP a kill {q['exp a kill']['median']:.2f}")
        out[name] = row
    (Path(r"F:\dev\maple-corpus\work\simulator-plan\c") / "closed.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
