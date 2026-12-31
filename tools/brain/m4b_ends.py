"""PLAN-motor M4b: the kill row - each run's first looks (where the killed run before it came to rest) and last looks.

    .venv\\Scripts\\python tools\\brain\\m4b_ends.py RUN [RUN ...]
"""
import json
import sys
from pathlib import Path

for d in sys.argv[1:]:
    r = [json.loads(x) for x in Path(d, "ticks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    first = [x for x in r if x["timings"]["us"]["seen"]][:3]
    print(Path(d).name, f"{len(r)} looks")
    for x in first:
        u = x["timings"]["us"]
        print(f"  first  t {x['obs']['t']:.3f} x {u['x']} y {u['y']} {u['place']}")
    for x in r[-2:]:
        u, tm = x["timings"]["us"], x["timings"]
        print(f"  last   t {x['obs']['t']:.3f} arrival {tm['arrival']} x {u['x']} {u['place']} down {tm['down']} "
              f"phase {tm['check']['phase']} L {tm['L']}")
