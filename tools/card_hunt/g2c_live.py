"""PLAN-card-hunt step 2c, gate G2c's live rows, read from the folder of `neuro play` (runs/card_hunt). Reads only.

    python tools/card_hunt/g2c_live.py OUT [--since 20261221_120000] [--json FILE]

Per program (one board.jsonl and one _program.log a start): the switches, the overlaps, the keys down at the end, what the
board refused, every PC View line, "the game window ..." and "LOST" line with its time, Win / Tab / Backspace events by
the user, how it ended. Per hunt: its length, its status, the late ticks, the looks around each PC View opening and
closing (the longest gap within 1 s of it) - did the hunt go on after each? Now: the neuro processes that are alive.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from neuro.card.hands import check_board  # noqa: E402
from neuro.forward import KEYS  # noqa: E402

THREE = {KEYS[(0x5B, True)]: "lwin", KEYS[(0x5C, True)]: "rwin", KEYS[(0x0F, False)]: "tab", KEYS[(0x0E, False)]: "backspace"}
WORDS = ("PC View", "the game window", "waiting for the game window", "BOARD IS LOST", "the card:", "Exit", "keys ->", "hunt ")


def jsonl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--since", default="")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res, says = {"programs": [], "hunts": []}, []
    for p in sorted(x for x in a.out.glob("*_board.jsonl") if x.name >= a.since):
        lines = jsonl(p)
        t0 = lines[0]["t"] if lines else 0.0
        says += [(r["t"], r["say"]) for r in lines if "say" in r]
        keys: dict = {}
        for r in lines:
            if r.get("op") in ("D", "U") and r.get("by") == "user" and r.get("a") in THREE:
                keys.setdefault(THREE[r["a"]], [0, 0])[r["op"] == "U"] += 1
        c = check_board(lines)
        res["programs"].append({
            "board": p.name, **{k: len(v) if isinstance(v, list) else v for k, v in c.items()},
            "news": [r for r in lines if "board" in r], "win_tab_backspace_down_up": keys,
            "said": [f"{r['t'] - t0:7.1f}s {r['say']}"[:170] for r in lines if any(w in r.get("say", "") for w in WORDS)],
            "last": [r.get("say", "")[:150] for r in lines if "say" in r][-4:]})
    for r in sorted(x for x in a.out.glob("*_card_hunt_*") if x.is_dir() and x.name >= a.since):
        ticks = jsonl(r / "ticks.jsonl")
        n = json.loads((r / "numbers.json").read_text(encoding="utf-8")) if (r / "numbers.json").exists() else {}
        log = (r / "log.txt").read_text(encoding="utf-8")
        t0 = n.get("t0_perf")
        ats = [t["timings"]["arrival"] for t in ticks if t["mode"] not in ("AFTER",) and t["timings"].get("arrival")]
        views = []
        for t, s in says:
            if t0 is not None and ats and "PC View" in s and ats[0] <= t - t0 <= ats[-1]:
                near = [q - p for p, q in zip(ats, ats[1:]) if abs(q - (t - t0)) <= 1.0]
                views.append({"t": round(t - t0, 1), "what": s[:40], "longest_gap_ms": round(1000 * max(near, default=0), 1),
                              "the_hunt_went_on_s": round(ats[-1] - (t - t0), 1)})
        gaps = [1000 * (q - p) for p, q in zip(ats, ats[1:])]
        res["hunts"].append({"run": r.name, "status": n.get("status"), "secs": round(ats[-1] - ats[0], 1) if ats else 0,
                             "late_ticks": (re.findall(r"late ticks (\d+) of (\d+)", log) or [None])[-1],
                             "gaps_over_40_ms": sum(g > 40 for g in gaps), "controls": n.get("controls"),
                             "pc_view": views})
    got = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.Name -like "
                          "'python*' -and $_.CommandLine -match '-m neuro' } | ForEach-Object { \"$($_.ProcessId) "
                          "$($_.CommandLine)\" }"], capture_output=True, text=True)
    res["neuro_processes_now"] = [x for x in got.stdout.splitlines() if x.strip()]
    print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
