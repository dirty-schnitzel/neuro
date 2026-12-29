"""Letter d: key -> the target's hit pose / die pose against its distance at the key, per capture and swing length, from the movement plan's casts (S2/casts_*.pkl; new presses only,
targets known). A robust line (Theil-Sen).  python tools/sim/d_flight.py -> d/flight.json"""
import json, pickle
from pathlib import Path
import numpy as np
S2 = Path(r"F:\dev\maple-corpus\work\movement-plan\S2"); OUT = []
for s in ("REF", "K1", "K4", "M1", "M2", "N5", "JJ2"):
    D = pickle.loads((S2 / f"casts_{s}.pkl").read_bytes())["casts"]
    for sw in sorted({round(q["sw"], 2) for q in D}):
        for what in ("hit", "dying"):
            R = [(q["tdx"], r[2] - q["t"]) for q in D if not q["dry"] and not q["held"] and q.get("tdx") is not None and round(q["sw"], 2) == sw for r in q["rc"][:9] if r[0] == what and r[1] == q["tg"]]
            R = np.array([r for r in R if .2 < r[1] < 1.4])
            if len(R) < 12: continue
            i, j = np.triu_indices(len(R), 1); m = np.abs(R[i, 0] - R[j, 0]) > 30
            b = float(np.median((R[j, 1] - R[i, 1])[m] / (R[j, 0] - R[i, 0])[m])); a = float(np.median(R[:, 1] - b * R[:, 0])); e = R[:, 1] - a - b * R[:, 0]
            OUT.append(dict(capture=s, swing=sw, what=what, n=len(R), a=round(a, 3), ms_a_px=round(b * 1000, 2), resid_p5_p95=[round(float(v), 3) for v in np.percentile(e, (5, 95))], world=round(.57 * sw + (0 if what == "hit" else .15 * sw), 3)))
            print(OUT[-1])
Path(r"F:\dev\maple-corpus\work\simulator-plan\d\flight.json").write_text(json.dumps(OUT, indent=1))
