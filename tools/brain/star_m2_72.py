"""PLAN-utility 2b-0 (5d): the raised backward box, capture M2 (20261126_202434_4#0) at 72.6 s - what the capture
shows around it: our feet, the floor, the seen live mobs, the user's own attack / jump keys and the stored pairs
(motor/m1b/M2_pairs.json) within 2 s. Read only.

    python tools/brain/star_m2_72.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import star_lib as S  # noqa: E402

CAP = "20261126_202434_4#0"
T0 = 72.6


def main():
    cp = S.cap_cached(CAP)
    jump = cp.profile.roles()["jump"] if cp.profile else "alt"
    print("profile", cp.profile and cp.profile.name, "jump key", jump)
    for t in np.arange(T0 - 1.0, T0 + 1.01, 0.1):
        i, x, y = S.us_at(cp, t)
        fy = S.floor_y(cp, i)
        ms = [(m[0], S.name(m[1]), round(m[2] - x) if x else None, round(m[3] - fy)) for m in cp.mobs[i] if m[5] in S.LIVE
              and x is not None and abs(m[2] - x) < 450]
        print(f"t {t:6.2f} us ({x}, {y}) floor {fy} place {cp.place[i]} mobs (id, kind, dx, feet - floor) {ms}")
    ks = [e for e in cp.keys if abs(e["t"] - T0) <= 2.0 and e["key"] in ("space", jump, "left", "right") ]
    print("keys", [(round(e["t"], 3), e["key"], e["down"]) for e in ks])
    d = json.loads((S.M1B / "M2_pairs.json").read_text(encoding="utf-8"))
    print("pairs", [p for p in d["pairs"] if abs(p["t"] - T0) <= 2.0])


if __name__ == "__main__":
    main()
