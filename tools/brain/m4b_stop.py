"""PLAN-motor M4b: a card run's stop row (F8, the serial cable, the HDMI cable).

    .venv\\Scripts\\python tools\\brain\\m4b_stop.py RUN

The moment of the stop (the log line `stopped ...`, on the run's clock = the looks' arrival clock), the keys' last events, and our x on every look from the stop on (arrival - stop)."""
import json
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])
log = (d / "log.txt").read_text(encoding="utf-8")
m = re.search(r"^\s*([0-9.]+)s (stopped[^\n]*?)( -> 3 s more|$)", log, re.M)
stop = float(m.group(1))
print(d.name, "| stop at", stop, "|", m.group(2)[:110])
keys = [json.loads(x) for x in (d / "keys.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
print("  keys after stop - 1 s:", [(k["t"], k["key"], k["down"]) for k in keys if k["t"] > stop - 1.0])
r = [json.loads(x) for x in (d / "ticks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
before = [x for x in r if x["timings"]["arrival"] <= stop][-3:]
after = [x for x in r if x["timings"]["arrival"] > stop]
for x in before:
    print(f"  before {x['timings']['arrival'] - stop:+.3f} x {x['timings']['us']['x']} down {x['timings']['down']}")
xs = [(round(x["timings"]["arrival"] - stop, 3), x["timings"]["us"]["x"], x["timings"]["us"]["seen"]) for x in after]
print("  after (s from the stop, x, seen):", xs[:6], "...", xs[-2:])
win = [x for s, x, seen in xs if 0.5 <= s <= 2.5 and seen]
unseen = sum(1 for s, x, seen in xs if 0.5 <= s <= 2.5 and not seen)
if win:
    print(f"  0.5-2.5 s after: {len(win)} looks seen ({unseen} not), x {min(win)}..{max(win)} -> moved {max(win) - min(win)} px")
moving = [s for (s, x, _), (s2, x2, _) in zip(xs, xs[1:]) if x2 != x]
print("  the last look with movement after the stop:", moving[-1] if moving else None, "s")
