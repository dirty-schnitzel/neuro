"""T: a sheet of the pictures of text events (t/crops), each with its time, purple / violet px and what t_hits.py made of it, for the eye.
    python tools/sim/t_sheet.py OUT.png NAME[:lo-hi] ...     (lo-hi: only events of this violet range)"""
import json, sys  # noqa: E401
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from pathlib import Path  # noqa: E402
O = Path(r"F:\dev\maple-corpus\work\simulator-plan\t")
H = json.loads((O / "hits.json").read_text(encoding="utf-8"))
cells = []
for a in sys.argv[2:]:
    s, _, r = a.partition(":")
    lo, hi = map(int, r.split("-")) if r else (0, 9999)
    for e in json.loads((O / f"text_{s}.json").read_text(encoding="utf-8"))["events"]:
        if not lo <= e["violet"] < hi:
            continue
        im = cv2.imread(str(O / "crops" / f"{s}_{e['t']:.2f}.jpg"))
        z = np.zeros((172, 224, 3), np.uint8)
        if im is not None:
            im = im[20:190, :220]
            z[:im.shape[0], :im.shape[1]] = im
        w = next((q["what"] + (f" {q['size']:.0f}" if q["what"] == "hit" else "") for q in H if q["s"] == s and abs(q["t"] - e["t"]) < 0.02), "-")
        cv2.putText(z, f"{s} {e['t']:.1f} {e['size']}/{e['violet']} {w}", (2, 168), 0, 0.42, (255, 255, 255), 1)
        cells.append(z)
cells = cells[:56]
n = 8
cells += [np.zeros((172, 224, 3), np.uint8)] * (-len(cells) % n)
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(cells[i:i + n]) for i in range(0, len(cells), n)]))
print(len(cells))
