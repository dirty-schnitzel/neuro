"""A kept replay with some of its frames taken from another replay of the same capture: what the trackers would have done had
the card read THOSE frames as natively (PLAN-card-perception step 3: the buddy list's 4.3 s over the game).

    python tools/perc/card/splice.py SIM_DIR EXACT_DIR OUT_DIR --frames 2925-3182

Rows and bitmaps of the frame numbers in the range come from EXACT_DIR, all others from SIM_DIR; OUT_DIR is new."""
import argparse
import json
import pickle
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sim", type=Path)
    ap.add_argument("exact", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--frames", required=True)
    a = ap.parse_args()
    lo, hi = map(int, a.frames.split("-"))
    if a.out.exists():
        raise SystemExit(f"{a.out} exists: a replay goes into its own new folder")
    a.out.mkdir(parents=True)
    n_of = {"rows": lambda r: r["n"], "bits": lambda r: r[0]}
    for kind, key in n_of.items():
        other = {key(r): r for p in sorted(a.exact.glob(f"{kind}_*.pkl")) for r in pickle.loads(p.read_bytes()) if lo <= key(r) <= hi}
        put = 0
        for p in sorted(a.sim.glob(f"{kind}_*.pkl")):
            R = pickle.loads(p.read_bytes())
            put += sum(key(r) in other for r in R)
            (a.out / p.name).write_bytes(pickle.dumps([other.get(key(r), r) for r in R], protocol=pickle.HIGHEST_PROTOCOL))
        print(f"{kind}: {put} of {hi - lo + 1} frames from {a.exact}")
    m = json.loads((a.sim / "meta.json").read_text(encoding="utf-8"))
    m["spliced"] = {"frames": [lo, hi], "from": str(a.exact)}
    (a.out / "meta.json").write_text(json.dumps(m, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
