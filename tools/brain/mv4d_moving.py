"""PLAN-movement MV-4d g: WHERE A MOVING JUMP-SHOT COMES DOWN beside where the brain foretold it (`x_end`), on the two live hunts of the Swamp, by what our walk was at the choice.

    python tools/brain/mv4d_moving.py        prints

A shot = Combat's choice of one, handed over on that look -> the next jump key within 0.9 s -> our first look on the ground 0.35 s or more after it; those with a hit in between left out.
Error = the landing - x_end, + = further on to the shot's side. OUR WALK by our own speed at the choice: the other way (60 px/s or more), still, the same way"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4d_cause as K  # noqa: E402


def main():
    for h in K.HUNTS:
        R, hits, _ = K.load(h)
        T, got = np.array([r["t"] for r in R]), {}
        jumps = [e["t"] for e in map(json.loads, open(K.ROOT / "runs" / "card_hunt" / K.HUNTS[h][0] / "keys.jsonl", encoding="utf-8")) if e["down"] and e["key"] == "shift"]
        for i, r in enumerate(R):
            if "jump_shot" not in r["acts"] or i < 4 or not r["us"] or r["us"][0] is None or not R[i - 3]["us"] or R[i - 3]["us"][0] is None:
                continue
            for c in r["ch"] or ():
                o = next((o for o in r["opts"] if o["name"] == c.get("chosen")), None) if c.get("goal") == "combat" and (c.get("chosen") or "").startswith("moving") else None
                j = next((t for t in jumps if r["t"] < t < r["t"] + 0.9), None)
                if o is None or j is None:
                    continue
                k = next((q for q in range(int(np.searchsorted(T, j + 0.35)), min(len(R), int(np.searchsorted(T, j + 1.2)))) if R[q]["us"] and R[q]["us"][2] == "stand"), None)
                if k is None or any(j - 0.05 <= q - K.CONTACT_S <= T[k] + 0.05 for q in hits) or abs(R[k]["us"][1] - r["us"][1]) > 60:
                    continue
                v = (r["us"][0] - R[i - 3]["us"][0]) / (r["t"] - R[i - 3]["t"]) * o["side"]
                kind = ("in the air or a swing" if (r["free"] or 0) > r["t"] + 0.07 else "free") + ", our walk " + ("the other way" if v < -60 else "the same way" if v > 60 else "still")
                got.setdefault(kind, []).append((R[k]["us"][0] - o["x_end"]) * o["side"])
        print(f"\n== {h}")
        for kind, v in sorted(got.items()):
            print(f"   {kind:44s} n {len(v):3d}  error p10/50/90 {'/'.join(f'{x:.0f}' for x in np.percentile(v, (10, 50, 90)))}, over 30 px {np.mean(np.abs(v) > 30):.0%}")


if __name__ == "__main__":
    main()
