"""PLAN-wide-view M4 (read only): the scene camera's range on kept replays against the map's vrBounds.
    python tools/wide/m4_cam.py CAP [CAP ...]   -> F:/dev/maple-corpus/work/wide-view-plan/m4/cam.json"""
import json, pickle, sys
from pathlib import Path
CORPUS = Path("F:/dev/maple-corpus")
MCW = Path(__file__).resolve().parents[2] / "assets" / "mcw" / "maps"
out = {}
for cap in sys.argv[1:]:
    d = CORPUS / "work" / cap / "track"
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    xs, ys = [], []
    for k in range(m["chunks"]):
        for r in pickle.loads((d / f"rows_{k:03d}.pkl").read_bytes()):
            if r.get("C") is not None:
                xs.append(r["C"][0]); ys.append(r["C"][1])
    b = json.loads((MCW / str(m["map"]) / "map.json").read_text(encoding="utf-8")).get("vrBounds")
    o = {"map": m["map"], "frames_with_C": len(xs), "Cx": [min(xs), max(xs)], "Cy": [min(ys), max(ys)],
         "view_x": [min(xs), max(xs) + 1366], "view_y": [min(ys), max(ys) + 768], "vrBounds": b}
    out[cap] = o
    print(cap, o)
p = CORPUS / "work" / "wide-view-plan" / "m4" / "cam.json"
old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
p.write_text(json.dumps({**old, **out}, indent=1), encoding="utf-8")
