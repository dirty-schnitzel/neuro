"""HOLDING BESIDE THE OTHER SHOTS IN THE SAME SITUATION: after a cast from the ground, a mob the hold could be thrown at in front, no hit in between, the next cast to the same side within 2.5 s: by the kind
of that next cast, the gap (the swing's end -> its key, s), the hits on us in the 2.5 s after the swing's end and the share of these next casts that hit nothing. And the ends that lie between "too
soon" and "on offer" (clear_hold_worth.py), where a hold may be chosen too late.

    python tools/brain/clear_hold_pace.py user=CF,K3 old=H7,H4,H3 new=N3,N1,N2 sim=sim:1-40 newsim=new:1-40"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_hold_lib as H  # noqa: E402
import clear_hold_worth as W  # noqa: E402
import numpy as np  # noqa: E402


def ci(v, rng) -> str:
    v = np.asarray(v, float)
    if len(v) < 5:
        return f"{v.mean() if len(v) else 0:.2f}"
    m = v[rng.integers(0, len(v), (1000, len(v)))].mean(1)
    return f"{v.mean():.3f} [{np.percentile(m, 2.5):.3f}, {np.percentile(m, 97.5):.3f}]"


def dry(h, c) -> float:
    """1: the cast hit nothing; live the bot's log or the reader's word for it (a guess: not known)"""
    if not h.live:
        return float(not c["hit"])
    r = str(c.get("res"))
    return 1.0 if r.startswith(("no ", "dry", "none", "miss", "None")) else 0.0 if r.startswith(("hit", "react", "kill")) else np.nan


def main():
    rng = np.random.default_rng(1)
    for a in sys.argv[1:]:
        n, s = a.split("=")
        hunts = H.load(s)
        R = [r for h in hunts for r in H.rows(h) if r["play"] and r["stand"] and r["tgt"] and not r["hit"]]
        if hunts[0].live:
            from collections import Counter
            print(n, "results in the casts", Counter(str(c.get("res")) for h in hunts for c in h.casts).most_common(6))
        print(f"{n}: a mob for the hold in front, {len(R)} casts from the ground; the next cast there, same side")
        by = defaultdict(list)
        for r in R:
            q = r["q"]
            if q is None or q["side"] != r["p"]["side"]:
                by["other side, or none in 2.5 s"].append(r)
            else:
                by[{"fall": "move"}.get(q["kind"], q["kind"])].append(r)
        for held in (False, True):
            for k in ("hold", "ground", "place", "move", "back"):
                v = [r for r in by[k] if (r["n"] > 0) == held]
                if len(v) < 3:
                    continue
                g = [r["q"]["t"] - r["e"] for r in v]
                t = [float(((r["h"].hits > r["e"]) & (r["h"].hits <= r["e"] + 2.5)).sum()) for r in v]
                d = [x for x in (dry(r["h"], r["q"]) for r in v) if x == x]
                print(f"   after {'a held cast  ' if held else 'a first shot '} {k:7s} n {len(v):5d}  gap mean {ci(g, rng):24s} p10 p50 p90 {np.percentile(g, [10, 50, 90]).round(2)}   hits on us {ci(t, rng):24s} hit nothing {ci(d, rng) if d else '-'} (n {len(d)})")
        t = sum(len(v) for v in by.values())
        print("   shares of the next:", {k: f"{100 * len(v) / t:.0f} %" for k, v in by.items()})
        if not hunts[0].live and n != "simuser":
            z = defaultdict(list)
            for r in R:
                if r["n"] == 1 and r["q"] is not None:
                    u = W.ups(r)
                    z["early, under 0.33" if u < 0.33 else "between, went on" if u <= 0.43 and r["on"] else "0.33-0.38, did not" if u < 0.38 else "0.38-0.43, did not" if u <= 0.43 else "over 0.43, went on" if r["on"] else "over 0.43, did not"].append((r["q"]["t"] - r["e"], r["tgt"][0], r["tgt"][3], r["others"]))
            for k in sorted(z):
                v = np.array(z[k])
                print(f"   the second cast's key-up {k:20s} n {len(v):4d}: gap mean {ci(v[:, 0], rng)}, p50 {np.median(v[:, 0]):.2f}; the mob at {v[:, 1].mean():.0f} px, its blows {v[:, 2].mean():.2f}, others near {v[:, 3].mean():.2f}")


if __name__ == "__main__":
    main()
