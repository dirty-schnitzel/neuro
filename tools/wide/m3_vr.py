"""M3 of PLAN-wide-view: how many maps' vrBounds (the client's camera limits) are narrower / lower than a view
of 1366x768 and of 1920x1080 (read only: assets/mcw/maps/*/map.json). A map narrower than the view cannot be
clamped as on a wide map: what the client shows then is not known from the data.

    .venv\\Scripts\\python.exe tools\\wide\\m3_vr.py
-> stdout + F:/dev/maple-corpus/work/wide-view-plan/m3/vrbounds.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path("F:/dev/maple-corpus/work/wide-view-plan/m3")


def main():
    rows = []
    for p in sorted((ROOT / "assets" / "mcw" / "maps").glob("*/map.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        vr = m.get("vrBounds") or {}
        if not all(k in vr for k in ("left", "right", "top", "bottom")):
            rows.append(dict(id=p.parent.name, name=m.get("name", ""), w=None, h=None))
            continue
        rows.append(dict(id=p.parent.name, name=m.get("name", ""), w=vr["right"] - vr["left"],
                         h=vr["bottom"] - vr["top"]))
    ok = [r for r in rows if r["w"] is not None]
    clean = {d.name for d in (ROOT / "assets" / "scene").iterdir() if d.is_dir()} if (ROOT / "assets" / "scene").exists() else set()
    def cnt(sel, f):
        return sum(1 for r in sel if f(r))
    for label, sel in (("all maps", ok), ("maps with assets/scene", [r for r in ok if r["id"] in clean])):
        print(f"{label}: {len(sel)} with vrBounds")
        print(f"  w < 1366: {cnt(sel, lambda r: r['w'] < 1366)}   w < 1920: {cnt(sel, lambda r: r['w'] < 1920)}")
        print(f"  h < 768:  {cnt(sel, lambda r: r['h'] < 768)}   h < 1080: {cnt(sel, lambda r: r['h'] < 1080)}")
    print("no vrBounds:", len(rows) - len(ok))
    for mid in ("102000003", "102000000", "1000000", "105070001", "105070000", "103000000"):
        r = next((r for r in rows if r["id"] == mid), None)
        if r:
            print(mid, r)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "vrbounds.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
