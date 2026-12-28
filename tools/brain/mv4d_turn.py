"""PLAN-movement MV-4d d: WHERE A TURNING JUMP-SHOT "IN PLACE" COMES DOWN beside where the brain foretold it (`x_end`), on the two live hunts; its walk key against its jump key as sent.

    python tools/brain/mv4d_turn.py            prints

A shot = Combat's choice of one, handed over on that look -> the next jump key within 0.9 s -> our first look on the ground 0.35 s or more after it. Those with a hit from the jump key to the landing are left out.
Along the side turned to (+ = that way): travel = the landing - our place at the choice; foretold = x_end - our place at the choice; error = the landing - x_end.
HELD: the turn's walk key was still down at the jump key + the kick's moment (`game.kick_s`): it hops; else let go before it"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import mv4d_cause as K  # noqa: E402

KICK_S = 0.03


def main():
    for h in K.HUNTS:
        R, hits, _ = K.load(h)
        T = np.array([r["t"] for r in R])
        keys = [json.loads(x) for x in open(K.ROOT / "runs" / "card_hunt" / K.HUNTS[h][0] / "keys.jsonl", encoding="utf-8")]
        jumps = [e for e in keys if e["down"] and e["key"] == "shift"]
        got = {}
        for r in R:
            if "jump_shot" not in r["acts"]:                # (chosen in a swing: it waits for its end and is chosen anew)
                continue
            for c in r["ch"] or ():
                if c.get("goal") != "combat" or not (c.get("chosen") or "").startswith("jump-shot in place"):
                    continue
                o = next((o for o in r["opts"] if o["name"] == c["chosen"]), None)
                j = next((e for e in jumps if r["t"] < e["t"] < r["t"] + 0.9), None)
                if o is None or j is None or not r["us"] or r["us"][0] is None:
                    continue
                side, key = o["side"], "right" if o["side"] > 0 else "left"
                k = next((i for i in range(int(np.searchsorted(T, j["t"] + 0.35)), min(len(R), int(np.searchsorted(T, j["t"] + 1.2)))) if R[i]["us"] and R[i]["us"][2] == "stand"), None)
                if k is None or any(j["t"] - 0.05 <= q - K.CONTACT_S <= T[k] + 0.05 for q in hits):
                    continue
                d = [e for e in keys if e["key"] == key and j["t"] - 0.6 < e["t"] < j["t"] + 0.5]
                down = next((e["t"] for e in reversed(d) if e["down"] and e["t"] <= j["t"] + 0.1), None)
                up = None if down is None else next((e["t"] for e in d if not e["down"] and e["t"] > down), None)
                held = down is not None and (up is None or up > j["t"] + KICK_S)
                kind = "turning, " + ("held through the jump" if held else "let go before it") if o.get("turn") else "as faced"
                x0 = R[int(np.searchsorted(T, r["t"]))]["us"][0]
                got.setdefault(kind, []).append(((R[k]["us"][0] - x0) * side, (o["x_end"] - x0) * side, (R[k]["us"][0] - o["x_end"]) * side,
                                                 np.nan if down is None else j["t"] - down, np.nan if up is None else up - j["t"], (o["x_end"] - o["x"]) * side, j["t"] - r["t"], r["t"]))
        print(f"\n== {h}")
        for kind, v in sorted(got.items()):
            v = np.array(v, float)
            q = lambda c: "/".join(f"{x:.0f}" for x in np.nanpercentile(v[:, c], (10, 50, 90)))     # noqa: E731,B023
            print(f"   {kind:34s} n {len(v):4d} | travel {q(0):>14s} | foretold {q(1):>14s} | error {q(2):>14s}, over 30 px {np.mean(np.abs(v[:, 2]) > 30):4.0%} | key before the jump {np.nanmedian(v[:, 3]):.3f} s, up after {np.nanmedian(v[:, 4]):.3f} s")
            if "-v" in sys.argv and kind != "as faced":
                for w in sorted(v.tolist(), key=lambda w: w[2])[::4]:
                    print("        t %7.2f travel %4.0f foretold %4.0f error %4.0f, lead %.3f up %+.3f, jump %.2f s after" % (w[7], w[0], w[1], w[2], w[3], w[4], w[6]))


if __name__ == "__main__":
    main()
