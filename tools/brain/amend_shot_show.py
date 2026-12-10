"""Amendment, the shot: print the per-capture tables of amend_shot.py's JSON files side by side.

    python tools/brain/amend_shot_show.py [KEY ...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_shot import OUT  # noqa: E402

NAMES = ["JJ2", "M1", "M2", "M3", "REF"]
D = {n: json.loads((OUT / f"{n}.json").read_text(encoding="utf-8")) for n in NAMES}
keys = sys.argv[1:] or [k for k in D["M1"] if not k.startswith("_") and k not in ("kinds",)]
for k in keys:
    print(f"--- {k}")
    for n in NAMES:
        print(f"  {n}: {json.dumps(D[n].get(k), default=str)[:900]}")
