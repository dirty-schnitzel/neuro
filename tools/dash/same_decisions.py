"""G1.2 (PLAN-dashboard step 1): do two runs of the open loop and the arena gate hold the same decisions? Everything
the two tools wrote is compared to the digit but the clock's own figures (the brain's ms, how long a replay took) and
the folder's name.

    python tools/dash/same_decisions.py BASE_DIR NEW_DIR      (each: open_loop/, arena/ - replay_combat.py grade --out,
                                                               arena_gate.py --seconds 600 --seeds 1 2 3 --out)
"""
import json
import sys
from pathlib import Path

CLOCK = {"p50_ms", "p90_ms", "max_ms", "took_s", "ms", "style"}


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in CLOCK}
    return [strip(v) for v in x] if isinstance(x, list) else x


def main():
    a, b = Path(sys.argv[1]), Path(sys.argv[2])
    bad = 0
    for f in sorted(p.relative_to(a) for p in a.rglob("*.json")):
        same = (b / f).exists() and strip(json.loads((a / f).read_text("utf-8"))) == strip(json.loads((b / f).read_text("utf-8")))
        bad += not same
        print("same     " if same else "DIFFERENT", f)
    arena = json.loads((b / "arena" / "arena.json").read_text("utf-8"))
    print("the arena's runs:", {k: (v["casts"], v["kills"], v["air"]["share"]) for k, v in arena.items() if "casts" in v})
    print("NO DECISION CHANGED" if not bad else f"{bad} file(s) DIFFER")
    return bad


if __name__ == "__main__":
    sys.exit(main())
