"""WHAT A CAST HELD ON IS WORTH, by the dice: in the bot's hunts the moment its planted key comes up is DRAWN (the hands' style, `ex`), and whether that lies before the look the next shot is chosen on
decides whether the hold is on offer at all (clear_hold_why.py). So among the holds that end their second cast with a mob in reach, those whose key came up early (no hold possible) and those whose key was
still down (hold possible, taken in about 0.7) differ by the dice alone. First ends only (a chain keeps its draw).

    python tools/brain/clear_hold_worth.py sim:1-40 new:1-40        -> per batch: early | late, late - early [95 %, the hunts drawn again], and the same a cast held on (divided by the share that went on)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_hold_lib as H  # noqa: E402
import numpy as np  # noqa: E402

EARLY, LATE = 0.33, 0.43                        # of the key-up, s after the last cast's start, for a swing of 0.6 s; between: chosen but late, or not (left out)


def ups(r) -> float:
    """The planned key-up, as a share of the swing: of the cast itself, or of the last one of the chain that went on (a keep leaves the share as it was)."""
    h, a = r["h"], r["a"]
    while a + 1 < len(h.casts) and h.casts[a + 1]["kind"] == "hold" and h.casts[a + 1]["held"]:
        a += 1
    c = h.casts[a]
    return (H._up(h, c["t"]) - c["t"]) / c["sw"] * 0.6


def after(r) -> list:
    h, e = r["h"], r["e"]
    C = [c for c in h.casts[r["a"] + 1:r["a"] + 12]]
    q = C[0]["t"] - e if C else 9.0
    second = C[1]["t"] - e if len(C) > 1 else 9.0
    n = lambda v, w: float(((v > e) & (v <= e + w)).sum())                                          # noqa: E731
    T = np.array([x[1] for x in h.events if x[0] == "touch"])
    dry = [c for c in C[:2] if not c["hit"]]
    D = np.array([[k[1], h.exp[k[4]]] for k in h.events if k[0] == "kill"]).reshape(-1, 2)
    gain = lambda w: float(D[(D[:, 0] > e) & (D[:, 0] <= e + w), 1].sum())                          # noqa: E731
    return [float(r["on"]), min(q, 3.0), min(second, 4.0), float(sum(c["t"] < e + 3 for c in C)), n(h.kills, 2.5), n(h.kills, 5.0), gain(2.5), gain(5.0), gain(10.0), n(T, 2.5), n(h.hits, 2.5), float(len(dry))]


NAMES = ("went on", "s to the next key", "s to the second key", "casts in 3 s", "kills in 2.5 s", "kills in 5 s", "EXP in 2.5 s", "EXP in 5 s", "EXP in 10 s", "touches in 2.5 s", "damage taken, times in 2.5 s", "of the next two casts, hit nothing")


def main():
    rng = np.random.default_rng(1)
    for spec in sys.argv[1:]:
        hunts = H.load(spec)
        E, L, no = {}, {}, 0
        for k, h in enumerate(hunts):
            h.exp = {}
            for x in h.events:
                if x[0] == "kill":
                    h.exp[x[4]] = x[5]
            for r in H.rows(h):
                if r["n"] != 1 or not r["play"] or not r["stand"] or not r["tgt"] or r["hit"] and False:
                    continue
                u = ups(r)
                if u < EARLY:
                    E.setdefault(k, []).append(after(r))
                elif u > LATE:
                    L.setdefault(k, []).append(after(r))
                else:
                    no += 1
        K = range(len(hunts))
        a, b = ([np.array(X.get(k, np.zeros((0, len(NAMES))))).reshape(-1, len(NAMES)) for k in K] for X in (E, L))
        A, B = np.concatenate(a), np.concatenate(b)
        print(f"\n{spec}: ends of the second cast with a mob in reach: key up early {len(A)}, still down {len(B)}, between {no}")
        D = []
        for _ in range(2000):
            i = rng.integers(0, len(hunts), len(hunts))
            D.append(np.concatenate([b[j] for j in i]).mean(0) - np.concatenate([a[j] for j in i]).mean(0))
        D = np.array(D)
        up = B[:, 0].mean() - A[:, 0].mean()
        for j, n in enumerate(NAMES):
            lo, hi = np.percentile(D[:, j], [2.5, 97.5])
            d = B[:, j].mean() - A[:, j].mean()
            print(f"  {n:36s} {A[:, j].mean():7.3f} | {B[:, j].mean():7.3f}   {d:+.3f} [{lo:+.3f}, {hi:+.3f}]" + ("" if not j else f"   a cast held on: {d / up:+.3f} [{lo / up:+.3f}, {hi / up:+.3f}]"))


if __name__ == "__main__":
    main()
