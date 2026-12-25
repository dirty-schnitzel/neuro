"""The style's `rest` part (PLAN-utility B10, step 5) from the user's own 27 rests (measurement 8: rest_h_when.py, rest_h_how.py).

    python tools/brain/rest_fit.py [--dry]      -> styles/user.brain.json gets `rest`: length_ln = the mean and the deviation of ln(seconds) of
    the 27 rests; top_px = our feet under the rope's top in the 25 on a rope; cheapest = how often the cheapest of the near places is taken (decided:
    2 of 3; the user took the nearest rope one can rest on in 14 of 25)
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(r"F:\dev\maple-corpus\work\utility-plan\rest\h")
STYLE = Path(__file__).resolve().parents[2] / "styles" / "user.brain.json"

if __name__ == "__main__":
    ln = np.log([e["s"] for e in json.loads((H / "when.json").read_text(encoding="utf-8"))["episodes"]])
    px = sorted(r["below_top"] for r in json.loads((H / "how.json").read_text(encoding="utf-8"))["rests"] if r["place"] == "rope")
    rest = {"length_ln": [round(float(ln.mean()), 3), round(float(ln.std(ddof=1)), 3)], "top_px": px, "cheapest": 0.667,
            "fitted": {"by": "tools/brain/rest_fit.py", "date": "2026-12-24", "rests": len(ln), "on a rope": len(px)}}
    print(json.dumps(rest))
    if "--dry" not in sys.argv:
        raw = STYLE.read_bytes()
        d = {**json.loads(raw.decode("utf-8")), "rest": rest}
        text = json.dumps(d, indent=1) + ("\n" if raw.endswith(b"\n") else "")
        STYLE.write_text(text, encoding="utf-8", newline="\r\n" if b"\r\n" in raw else "\n")
