"""PLAN-movement, measurement H, wave 2: "already walking when the last mob in reach dies" beside "already LEAVING": the walk that
goes on 0.4 s, or the down key (a drop, a rope down) or the up key (a rope up) held 0.1 s - a user who leaves by a drop has no walk key.

    python tools/brain/mv_h2_leave.py      -> <H2>/leave.json      (after mv_h2_features.py K1 K2 K3 K4 N5)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_test as T  # noqa: E402
import mv_h2_features as F2  # noqa: E402
import mv_h2_test as M  # noqa: E402

CARD = ["K1", "K2", "K3", "K4", "N5"]
G = {**{c: [c] for c in ["REF"] + CARD}, "M1-M3": ["M1", "M2", "M3"], "JJ2": ["JJ2"], "SP+PL1": ["SP", "SP2", "PL1"], "PA1": ["PA1"],
     "utility": M.UT, "v2 claw": ["v2CLa", "v2CLb", "v2CLc"], "v2 spear": T.BOTS["v2spear"], "v2 Ant": list(F2.ANT)}


def main():
    out = {}
    for g, ss in G.items():
        w, v = [], []
        for n in ss:
            s = F2.stream(n, CARD, True)
            ud = s.D | s.U
            for e in F2.events(s)["go"]:
                i, a = int(e[0]), 6.0 if np.isnan(e[1]) else float(e[1])
                b = next(((q - i) * H.DT for q in range(i, i + 120) if q + 2 <= len(ud) and ud[q:q + 2].all()), 6.0)
                w.append(a)
                v.append(min(a, b))
        w, v = np.array(w), np.array(v)
        out[g] = dict(n=len(w), walking=M.r2((w == 0).mean()), leaving=M.r2((v == 0).mean()), leaving_03=M.r2((v <= 0.3 + 1e-9).mean()),
                      walking_03=M.r2((w <= 0.3 + 1e-9).mean()), leaving_over1=M.r2((v > 1).mean()), p50=M.r2(np.median(v)), p90=M.r2(np.percentile(v, 90)))
        print(f"{g:9s}", out[g])
    (M.OUT / "leave.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
