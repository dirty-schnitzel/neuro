"""Where's candidate lists (`where.rows`) of the live hunts, by the tick's number, and the mobs' in-view flag: leave/rows_<s>.pkl {n: (rows, stay, known, options with habit)} for the ticks it was asked on."""
import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_dump as N  # noqa: E402
import stall_dump as D  # noqa: E402

for s, (w, r) in {**N.RUN, **{k: ("movement-build", v) for k, v in D.RUN.items()}}.items():
    out = {}
    for ln in open(N.W / w / "runs" / "card_hunt" / r / "ticks.jsonl", encoding="utf-8"):
        if '"rows"' not in ln:
            continue
        q = json.loads(ln)
        c = ((q["timings"].get("u") or {}).get("goals") or {}).get("combat") or {}
        t = (c.get("terms") or {}).get("where") or {}
        if t.get("rows"):
            out[q["n"]] = (t["rows"], t.get("stay"), t.get("known"), t.get("margin"), q["obs"]["t"])
    pickle.dump(out, open(N.OUT / f"rows_{s}.pkl", "wb"))
    print(s, len(out), next(iter(out.values()))[:3] if out else None)
