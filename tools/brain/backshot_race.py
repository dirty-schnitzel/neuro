"""PLAN-utility step 2a: the race of the turning key and the jump key - the KB casts (backshot_measure.py: B down at
the jump key-down, A pressed after B) whose A key-down came BEFORE the jump key-down: which flew back and which
stayed in place, against A's lead on the jump key, B's up and the time from the take-off frame back to the jump key.

    python tools/brain/backshot_race.py       -> prints; F:/dev/maple-corpus/work/utility-plan/step2a/race.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backshot_measure import OUT, stats  # noqa: E402

d = json.loads((OUT / "backshot.json").read_text(encoding="utf-8"))
rows = [r for r in d["casts"] if r.get("keys") == "KB" and r.get("motion") in ("back", "place", "fwd")
        and not r.get("hp_fall")]
out = {}
for m in ("back", "place", "fwd"):
    rs = [r for r in rows if r["motion"] == m]
    early = [r for r in rs if r["km"]["A_down"] < 0]
    out[m] = {"n": len(rs), "A_before_jump": len(early),
              "A_down": stats([r["km"]["A_down"] for r in rs]),
              "A_down_if_before": stats([r["km"]["A_down"] for r in early]),
              "B_up_if_A_before": stats([r["km"].get("B_up") for r in early]),
              "takeoff_minus_tj": stats([r["takeoff"] - r["tj"] for r in rs]),
              "by_stretch": sorted({r["stretch"] for r in early})}
    print(m, json.dumps(out[m]))
# the sharpest cut: A's key-down before the jump key-down by more than X s -> place?
for x in (0.0, 0.01, 0.02, 0.03, 0.04, 0.05):
    b = sum(1 for r in rows if r["motion"] == "back" and r["km"]["A_down"] < -x)
    p = sum(1 for r in rows if r["motion"] == "place" and r["km"]["A_down"] < -x)
    pb = sum(1 for r in rows if r["motion"] == "place" and r["km"]["A_down"] >= -x)
    print(f"A down earlier than -{x:.2f} s: back {b}, place {p}; place with A later: {pb}")
(OUT / "race.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
