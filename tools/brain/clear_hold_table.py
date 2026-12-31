"""WHEN THE KEY STAYS DOWN AND WHEN IT COMES UP, bot beside user (clear_hold_lib.py: the rows). No hit between the two casts; every floor.

    python tools/brain/clear_hold_table.py user=CF,K3 old=H7,H4,H3 new=N3,N1,N2 sim=sim:1-40 newsim=new:1-40"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_hold_lib as H  # noqa: E402
import numpy as np  # noqa: E402


def state(r) -> str:
    return "its mob alive, in reach" if r["live"] and r["same"] else "its mob alive, another nearer" if r["live"] and r["tgt"] else "its mob alive, out of reach" if r["live"] else "its mob dead, another in reach" if r["tgt"] else "nobody in reach"


def main():
    S = {n: [r for h in H.load(s) for r in H.rows(h) if r["play"] and r["stand"] and not r["hit"]] for n, s in (a.split("=") for a in sys.argv[1:])}
    share = {}
    for a in sys.argv[1:]:
        n, s = a.split("=")
        C = [c for h in H.load(s) for c in h.casts if H._play(h, c["t"])]
        share[n] = H.wilson(sum(c["kind"] == "hold" for c in C), len(C)) + f"; from the ground, first {H.wilson(sum(c['kind'] == 'ground' for c in C), len(C))}"
    cut = {"all": lambda r: "all", "how things stand": state,
           "in reach: its distance": lambda r: None if not r["tgt"] else next(k for k, hi in (("0-100", 100), ("100-150", 150), ("150-200", 200), ("200-300", 300), ("300+", 1e9)) if r["tgt"][0] < hi),
           "in reach: its blows left": lambda r: r["tgt"] and f"{r['tgt'][3]}", "in reach: its kind": lambda r: r["tgt"] and {29: "Ligator", 18: "snake"}.get(r["tgt"][2], "?"),
           "in reach: the nearest other mob at our height": lambda r: r["tgt"] and next(k for k, hi in (("under 60", 60), ("60-100", 100), ("100-200", 200), ("200-400", 401), ("none", 1e9)) if r["close"] < hi),
           "in reach: mobs behind us": lambda r: r["tgt"] and f"{min(2, r['behind'])}", "in reach: the ground": lambda r: r["tgt"] and r["floor"],
           "in reach: how many held already": lambda r: r["tgt"] and (str(r["n"]) if r["n"] < 4 else "4+")}
    for n in S:
        print(f"{n}: held casts of all {share[n]}")
    for k, f in cut.items():
        print(f"\n{k}: the key stays down for the next cast, after a FIRST ground shot | after a HELD cast")
        keys = sorted({f(r) for v in S.values() for r in v} - {None, False}, key=str)
        for q in keys:
            print(f"  {q}")
            for n, v in S.items():
                a, b = ([r["on"] for r in v if f(r) == q and (r["n"] > 0) == w] for w in (False, True))
                print(f"     {n:8s} {H.wilson(sum(a), len(a)):26s} | {H.wilson(sum(b), len(b))}")
    print("\nheld casts a chain (a chain: a first ground shot and at least one held)")
    for n, v in S.items():
        run, last = Counter(), {}
        for r in v:
            if r["n"] and not r["on"]:
                run[r["n"]] += 1
        t = sum(run.values())
        print(f"  {n:8s} chains {t}, mean {sum(k * x for k, x in run.items()) / max(1, t):.2f}; " + ", ".join(f"{k}: {x}" for k, x in sorted(run.items())))
    print("\nwhat came after a held cast that ended with a mob in reach: the next cast's kind; s from the swing's end to its key, p25 p50 p75")
    for n, v in S.items():
        E = [r for r in v if r["n"] and not r["on"] and r["tgt"]]
        w = [r["q"]["t"] - r["e"] for r in E if r["q"]]
        print(f"  {n:8s} n {len(E)}: {dict(Counter(r['q']['kind'] if r['q'] else 'none' for r in E).most_common())}; same side {np.mean([r['q']['side'] == r['p']['side'] for r in E if r['q']] or [0]):.2f}; {np.percentile(w or [0], [25, 50, 75]).round(2)}")
    print("\nthe key-up, s after the last cast's key-down (its swing 0.6 / 0.7), of a hold that ended: p10 p50 p90")
    for n, v in S.items():
        w = [r["up"] - r["p"]["t"] for r in v if r["n"] and not r["on"] and r["up"] == r["up"]]
        print(f"  {n:8s} n {len(w)} {np.percentile(w or [0], [10, 50, 90]).round(2)}; after the swing's end already: {np.mean([r['up'] > r['e'] for r in v if r['n'] and not r['on']] or [0]):.2f}")


if __name__ == "__main__":
    main()
