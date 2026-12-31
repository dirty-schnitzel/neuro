"""The hunt's own correction of L (neuro/card/lateness.py) run on finished card hunts: their looks and the bot's keys, as
the hunt hands them over. Reads only (PLAN-card-hunt step 2b).

    python tools/card_hunt/late_replay.py RUN_DIR_OR_PARENT ... [--start MS] [-v]

Per hunt: its jump keys, the cases and their median, the L reached from `--start` (default 65), the keys left out by
reason, and when a stop would have ended it. The looks of L's start jumps (mode LATE, the hunts up to step 2) are left
out; Control and the looks after the end too. `-v`: every judged key.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.card.lateness import Lateness  # noqa: E402
from neuro.config import MotorCheck  # noqa: E402


def lines(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def replay(run: Path, L0: float, jump="shift", swing=0.75):
    """-> (the Lateness at the hunt's end, the stops [(arrival, why)], L by look)."""
    c = MotorCheck()
    late, keys, n, stops, Ls = Lateness(c, L0, jump, lambda: swing), lines(run / "keys.jsonl"), 0, [], []
    for r in lines(run / "ticks.jsonl"):
        tm = r["timings"]
        a = tm.get("arrival")
        late.step()
        if a is None:
            continue
        got = []
        while n < len(keys) and keys[n]["t"] <= a - late.L:
            got.append(keys[n])
            n += 1
        if r["mode"] in ("LATE", "CONTROL", "AFTER", "END"):
            late.clear()
            continue
        us = (tm.get("track") or {}).get("us")
        x = us if us and us[3] else (None, None, None, 0)
        why = late.look(a, got, bool(x[3]), x[2], x[1], r["obs"].get("hp_now"))
        Ls.append(late.L)
        if why:
            stops.append((round(a, 2), why))
            late.dead = 0
    return late, stops, Ls


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--start", type=float, default=65.0)
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    runs = [d for r in a.runs for d in ([r] if (r / "ticks.jsonl").exists() else sorted(r.glob("**/*_card_hunt_*")))]
    n_all, dead_all, stops_all = 0, 0, 0
    for d in runs:
        if not (d / "ticks.jsonl").exists() or not (d / "keys.jsonl").exists():
            continue
        late, stops, _ = replay(d, a.start / 1000)
        n_all, stops_all = n_all + len(late.values), stops_all + len(stops)
        dead_all += late.left["no take-off"]
        print(f"{d.parent.name}/{d.name}: {late.line()}")
        for s in stops:
            print("    WOULD STOP", *s)
        if a.v:
            for j in late.jumps:
                print("   ", j)
    print(f"\n{len(runs)} hunts: {n_all} cases, {dead_all} keys with no take-off and no hit, {stops_all} stops")


if __name__ == "__main__":
    main()
