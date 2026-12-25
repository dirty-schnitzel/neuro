"""N: what the client's patches did to a skill's numbers: its table by level in every export of the client on this PC, side by side.

    python tools/sim/n_patch.py [4001003 ...]"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(r"C:\Users\Yoav\dev\cw-data")


def table(export: Path, skill: str) -> dict | None:
    f = export / "Skill" / f"{skill[:3]}.img.xml"
    if not f.exists():
        return None
    root = ET.fromstring(re.sub(rb"&#x?[0-9a-fA-F]+;", b"", f.read_bytes()))
    node = next((n for n in root.iter("imgdir") if n.get("name") == skill), None)
    level = None if node is None else next((n for n in node if n.get("name") == "level"), None)
    if level is None:
        return None
    return {int(lv.get("name")): {q.get("name"): q.get("value") for q in lv if q.get("value") is not None and q.get("name") in ("damage", "mpCon", "x", "y", "z", "bulletCount", "mastery", "prop")}
            for lv in level if (lv.get("name") or "").isdigit()}


def main():
    ex = [p for p in sorted(ROOT.glob("export*")) if p.is_dir()]
    for skill in sys.argv[1:] or ["4001003", "4100000"]:
        t = {p.name: table(p, skill) for p in ex}
        print(skill, {k: None if v is None else len(v) for k, v in t.items()})
        have = {k: v for k, v in t.items() if v}
        for lv in sorted({a for v in have.values() for a in v}):
            rows = {k: v.get(lv) for k, v in have.items()}
            same = len({str(r) for r in rows.values()}) == 1
            print(f"   {lv:2d} {'same   ' if same else 'CHANGED'} " + " | ".join(f"{k}: {r}" for k, r in rows.items()))


if __name__ == "__main__":
    main()
