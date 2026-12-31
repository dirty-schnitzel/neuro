"""Measurement E (bot), step 1: which run folders hold trips and moves.

Walks every log.txt + ticks.jsonl under the main folder's runs/ (any depth), and writes one row per run: seconds of
ticks, ticks a second, the map, brain, profile, "travel" / "trip" lines, failures, stucks, ticks with a move.
Run: python tools/nav/mv_ebot_inventory.py            -> <OUT>/inventory.json + a table
"""
import json
import re
import sys
from pathlib import Path

RUNS = Path(r"C:\Users\Yoav\dev\neuro\runs")
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\Ebot")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for log in sorted(RUNS.rglob("log.txt")):
        text = log.read_text(encoding="utf-8", errors="replace")
        n_trav = len(re.findall(r"s travel \S+ x ", text))
        n_trip = len(re.findall(r"s trip: ", text))
        if not n_trav and not n_trip:
            continue
        tk = log.with_name("ticks.jsonl")
        t0 = t1 = None
        n = moves = selfs = 0
        if tk.exists():
            for line in tk.open(encoding="utf-8", errors="replace"):
                m = re.search(r'"t": ([0-9.]+)', line)
                if not m:
                    continue
                t = float(m.group(1))
                t0 = t if t0 is None else t0
                t1 = t
                n += 1
                moves += '"phase": "' in line
                selfs += '"state": "ground", "platform"' in line
        mp = re.search(r"map (\d{7,9}) ", text) or re.search(r"recognised: (\d+)", text)
        rows.append({"run": str(log.parent.relative_to(RUNS)).replace("\\", "/"), "map": mp and mp.group(1),
                     "secs": round((t1 or 0) - (t0 or 0), 1), "ticks": n, "tps": round(n / max((t1 or 0) - (t0 or 0), 1), 1),
                     "travel": n_trav, "goto_trips": n_trip, "failed": len(re.findall(r"trip to \S+ failed", text)),
                     "stuck": len(re.findall(r"failed \(stuck\)", text)), "move_ticks": moves, "self_ticks": selfs,
                     "area": "area" in text and bool(re.search(r"[Pp]latform mode|marked", text))})
    (OUT / "inventory.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    for r in rows:
        print("{run:48s} {map} {secs:7.0f}s tps {tps:5.1f} travel {travel:4d} goto {goto_trips:3d} fail {failed:2d} "
              "stuck {stuck:2d} mt {move_ticks:6d} st {self_ticks:6d} {area}".format(**{**r, "map": r["map"] or "-"}))
    print(len(rows), "runs", sum(r["secs"] for r in rows) / 60, "min", sum(r["travel"] for r in rows), "travel lines")


if __name__ == "__main__":
    sys.exit(main())
