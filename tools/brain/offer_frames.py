"""The real frames of offer_refusals.py's not-offered cases, at the decision tick and at the cast: unpacked into
F:/dev/maple-corpus/work/utility-plan/step2a/offer/frames/<capture>/NNNNNN.png (tools/data/unpack.py), and the frame
numbers into frames.json beside them.

    python tools/brain/offer_frames.py
"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import replay_brain as rb  # noqa: E402

W = Path("F:/dev/maple-corpus/work/utility-plan/step2a/offer")
rows = json.loads((W / "offer_cases.json").read_text(encoding="utf-8"))
want, out = defaultdict(set), {}
for r in rows:
    if r["offered"]:
        continue
    cp = rb.cap_of(r["spec"].partition(":")[0])
    nd, nc = cp.at(r["dec"]["t_tick"]), cp.at(r["t"])
    want[cp.cap] |= {nd, nc}
    out[f"{r['spec']}@{r['t']}"] = {"cap": cp.cap, "dec": nd, "cast": nc, "cam_dec": list(map(float, cp.cam[nd])),
                                    "cam_cast": list(map(float, cp.cam[nc]))}
for cap, ns in want.items():
    d = W / "frames" / cap.replace("#", "_")
    subprocess.run([sys.executable, str(ROOT / "tools" / "data" / "unpack.py"), cap, *map(str, sorted(ns)),
                    "--out", str(d)], check=True)
(W / "frames.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
