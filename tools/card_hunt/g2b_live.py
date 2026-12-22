"""PLAN-card-hunt step 2b, gate G2b's live rows, read from one program's folder (`serve --card --arduino PORT --brain
utility` OUT). Reads only; the x_cast row and the board's file by g2_live.py's method.

    python tools/card_hunt/g2b_live.py OUT [--since 20261221_120000] [--json FILE]

Per hunt: F7 (board.jsonl's "hunt (F7)" line) -> the brain's first step (its look taken, the work done); the jump keys
before that step; L at the start, at the end, by 30 s; its largest step between two looks; a time handed on going back;
the jumps in play, their median and the final L's distance from it; the start against the hunt before's end; late ticks.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro import profile  # noqa: E402
from neuro.card.hands import check_board  # noqa: E402


def jsonl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--since", default="")
    ap.add_argument("--character", default="Neuralz")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    jump = profile.load(a.character).roles().get("jump")
    boards = [p for p in sorted(a.out.glob("*_board.jsonl")) if p.name >= a.since]
    lines = {p.name: jsonl(p) for p in boards}
    res = {"board": [{"file": n, **{k: len(v) if isinstance(v, list) else v for k, v in check_board(b).items()}}
                     for n, b in lines.items()], "hunts": []}
    f7 = sorted(r["t"] for b in lines.values() for r in b if "the hunt starts" in r.get("say", ""))
    before = None
    for r in sorted(p for p in a.out.glob("*_card_hunt_*") if p.is_dir() and p.name >= a.since):
        ticks, keys = jsonl(r / "ticks.jsonl"), jsonl(r / "keys.jsonl")
        n = json.loads((r / "numbers.json").read_text(encoding="utf-8")) if (r / "numbers.json").exists() else {}
        brain = [t for t in ticks if t["mode"] not in ("LATE", "CONTROL", "AFTER")]
        if not brain or "t0_perf" not in n:
            res["hunts"].append({"run": r.name, "status": n.get("status", "?"), "brain_looks": len(brain)})
            continue
        tm = brain[0]["timings"]
        first = tm["arrival"] + (tm["age_ms"] + tm["total_ms"]) / 1000
        asked = [t for t in f7 if t <= n["t0_perf"] + 0.1]
        Ls = [(t["timings"]["arrival"], t["timings"]["L"]) for t in ticks if t["timings"].get("L")] or [(0.0, 0.0)] * 2
        ts = [t["obs"]["t"] for t in ticks]
        late = n.get("late") or {}
        log = (r / "log.txt").read_text(encoding="utf-8")
        med, L = late.get("median"), n.get("L")
        jumps = [k["t"] for k in keys if k["key"] == jump and k["down"]]
        res["hunts"].append({
            "run": r.name, "status": n["status"], "secs": round(brain[-1]["timings"]["arrival"], 1),
            "f7_to_first_brain_step_s": round(n["t0_perf"] + first - asked[-1], 3) if asked else None,
            "jump_keys_before_it": sum(t < first for t in jumps), "first_jump_key_s": jumps[0] if jumps else None,
            "L_start_ms": None if "start" not in late else round(1000 * late["start"], 2), "L_final_ms": None if L is None else round(1000 * L, 2),
            "start_is_the_last_final": None if before is None or "start" not in late else abs(late["start"] - before) < 1e-4,
            "cases": late.get("cases"), "median_ms": None if med is None else round(1000 * med, 1),
            "final_from_median_ms": None if med is None else round(1000 * abs(L - med), 1),
            "left_out": late.get("left_out"),
            "L_by_30_s": [round(1000 * next(v for t, v in reversed(Ls) if t <= s), 1)
                          for s in range(30, int(Ls[-1][0]) + 1, 30)],
            "max_step_ms": round(1000 * max(abs(q[1] - p[1]) for p, q in zip(Ls, Ls[1:])), 2),
            "times_back": sum(q <= p for p, q in zip(ts, ts[1:])),
            "tracker_lags_s": n.get("lags"),
            "late_ticks": (re.findall(r"late ticks (\d+) of (\d+)", log) or [None])[-1], "controls": n.get("controls")})
        before = L
    runs = [str(p) for p in a.out.glob("*_card_hunt_*") if p.is_dir() and p.name >= a.since and (p / "numbers.json").exists()]
    res["x_cast"] = {}
    for r in runs:
        got = subprocess.run([sys.executable, str(Path(__file__).with_name("g2_live.py")), r, "--host", "--character",
                              a.character], capture_output=True, text=True, encoding="utf-8")
        res["x_cast"][Path(r).name] = json.loads(got.stdout)["x_cast"] if got.returncode == 0 else got.stderr[-300:]
    print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
