"""Two kept replays of the same frames, every fact of every look compared (a port is the prototype only when none differs).

    python tools/perc/card/samefacts.py DIR_A DIR_B [--ignore slots,...]        folders with rows_*.pkl

Prints the looks compared and, per fact, on how many it differs with the first three places. Left out: the times (`*_ms`)."""
import argparse
import pickle
from collections import defaultdict
from pathlib import Path


def rows(d) -> dict:
    return {r["n"]: r for p in sorted(Path(d).glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--ignore", default="")
    a = ap.parse_args()
    skip = set(a.ignore.split(","))
    A, B = rows(a.a), rows(a.b)
    both = sorted(set(A) & set(B))
    diff = defaultdict(list)
    for n in both:
        x, y = A[n], B[n]
        fx, fy = {**x.pop("facts"), **x}, {**y.pop("facts"), **y}
        for k in sorted(set(fx) | set(fy)):
            if k in skip or k == "ms" or k.endswith("_ms") or k == "ev_check":
                continue
            if fx.get(k) != fy.get(k):
                diff[k].append((n, fx.get(k), fy.get(k)))
    print(f"{a.a}\n{a.b}\n  {len(both)} looks in both ({len(A)}, {len(B)}); facts that differ: {len(diff)}")
    for k, v in diff.items():
        print(f"  {k}: {len(v)} looks; " + "; ".join(f"{n}: {str(p)[:160]} | {str(q)[:160]}" for n, p, q in v[:3]))


if __name__ == "__main__":
    main()
