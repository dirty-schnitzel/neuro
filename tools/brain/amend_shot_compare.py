"""Amendment, the shot: the comparison across JJ2, M1, M2, M3, REF from amend_shot.py's JSON files - every distance
in px and divided by R, overall and within the "casts the target needs" class (1 / 2+), each median with a bootstrap
90 % interval, and the M1-M2 difference as the floor.

    python tools/brain/amend_shot_compare.py   -> shot/compare.json, printed tables
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from amend_shot import OUT  # noqa: E402

NAMES = ["JJ2", "M1", "M2", "M3", "REF"]
rng = np.random.default_rng(0)


def stat(v):
    v = np.asarray([x for x in v if x is not None], float)
    if len(v) < 5:
        return {"n": len(v)}
    bs = np.median(rng.choice(v, (2000, len(v))), axis=1)
    return {"n": len(v), "p10": round(float(np.percentile(v, 10)), 2), "p50": round(float(np.median(v)), 2),
            "p90": round(float(np.percentile(v, 90)), 2), "ci": [round(float(np.percentile(bs, 5)), 2),
                                                                 round(float(np.percentile(bs, 95)), 2)]}


def main():
    D = {n: json.loads((OUT / f"{n}.json").read_text(encoding="utf-8")) for n in NAMES if (OUT / f"{n}.json").exists()}
    out = {}
    for d in D.values():                    # the opening cast: no cast in the 1.5 s before it
        cs = d["_casts"]
        for k, c in enumerate(cs):
            c["open"] = k == 0 or c["t"] - cs[k - 1]["t"] >= 1.5
    rows = {
        "opening cast: nearest in front": lambda c: c["near"] if c["open"] else None,
        "opening cast: target dx": lambda c: c["tg"]["dx"] if c["open"] and c["tg"] and c["tg"]["dx"] > 0 else None,
        "target dx": lambda c: c["tg"]["dx"] if c["tg"] and c["tg"]["dx"] > 0 else None,
        "nearest live in front (band)": lambda c: c["near"],
        "ground cast: nearest in front": lambda c: c["near"] if c["kind"] == "ground" else None,
        "moving jump: target dx": lambda c: c["tg"]["dx"] if c["tg"] and c["tg"]["dx"] > 0 and c["kind"] == "moving jump" else None,
        "in place: target dx": lambda c: c["tg"]["dx"] if c["tg"] and c["tg"]["dx"] > 0 and c["kind"] == "jump in place" else None,
    }
    for cls in (None, 1, 2):
        for rname, fn in rows.items():
            for unit in ("px", "R"):
                key = f"{rname} [{unit}]" + ("" if cls is None else " need=1" if cls == 1 else " need=2+")
                out[key] = {}
                for n, d in D.items():
                    R = d["R"]
                    v = []
                    for c in d["_casts"]:
                        if not c["ok"]:
                            continue
                        if cls == 1 and c["need"] != 1:
                            continue
                        if cls == 2 and not (c["need"] or 0) >= 2:
                            continue
                        x = fn(c)
                        if x is not None:
                            v.append(x if unit == "px" else x / R)
                    out[key][n] = stat(v)
    for key, per in out.items():
        cells = []
        for n in NAMES:
            s = per.get(n, {})
            cells.append(f"{n} n{s.get('n', 0)} {s.get('p10', '-')}/{s.get('p50', '-')}/{s.get('p90', '-')} ci{s.get('ci', '-')}")
        print(f"{key}: " + " | ".join(cells))
    # shares of kinds and other scalars side by side
    print()
    for n, d in D.items():
        k = d["kinds"]
        need = {kk: v for kk, v in d["kind_by_need"].items()}
        print(n, "kinds", {kk: v[1] for kk, v in k.items()}, "need classes", {kk: v["n"] for kk, v in need.items()})
    (OUT / "compare.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
