"""`Combat._walk_on` at the last shot of every visit to a raised platform (live hunts): did it fire, and if not which of its conditions refused it; and what the bot was doing from the swing's end on.
Every look with arrival (= the Situation's `now`) in [free_at - walk_on_s, free_at) after the last cast's key is judged by the function's own list, from the tick record."""
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_leave_lib as L  # noqa: E402

W, EDGE, CLEAR = 0.45, 0.4, 1.0
VW = 162.0
D = L.cache()


def look(z, r, i, g_ends):
    """one look of the window -> (why not / fired)"""
    c, w = r["terms"], r["where"]
    walks = [a for a in r["acts"] or [] if a.get("act") == "walk"]
    names = [o[0] for o in r["opts"]]
    if r["fg"] != "combat":
        return "a buff has the body" if r["fg"] == "buff" else f"goal {r['fg']}"
    if r["place"] is None or not r["us"]:
        return "we are not seen"
    if r["place"] == "rope":
        return "on a rope"
    if c.get("state") == "go":
        return "a way is under way"
    if c.get("step"):
        return "a step away under way"
    if c.get("approach"):
        return "an approach under way"
    if any(a.get("act") in ("play", "keep", "go") for a in r["acts"] or []):
        return "a gesture handed over on this look"
    if any(not n.startswith(("go ", "linger", "approach", "wait", "out")) for n in names):
        return "a shot, step or crossing on offer"
    if walks and walks[0].get("side"):
        return "FIRED"
    if c.get("walk"):
        return "its key is down already"
    side = np.sign((w.get("pick") or [0, 0, 0])[2] - r["us"][0]) if w.get("pick") else 0
    x = r["xc"] if r["xc"] is not None else r["us"][0]
    for s in ((side,) if side else (-1, 1)):
        if (g_ends[1] - x if s > 0 else x - g_ends[0]) < EDGE * VW:
            return "asked: the floor's end within 0.4 s of walk (or no place)"
    return "asked: no place, no side, or a mob in the way"


def visit(s, z, v):
    raw = v["c"][-1][3]["t"]
    i0 = z.at(raw + 0.02)
    out, free = [], None
    for i in range(i0, min(v["n"], len(z.R))):
        r = z.R[i]
        f = r["terms"].get("free_at")
        if f is None or r["arrival"] is None:
            continue
        if f <= r["arrival"]:
            if out or r["t"] > raw + 1.2:
                break
            continue
        free = f
        if f - r["arrival"] <= W:
            out.append((round(f - r["arrival"], 2), look(z, r, i, z.ends(z.fl[v["a"]]) if z.fl[v["a"]] >= 0 else (-1e9, 1e9))))
    return out, free


if __name__ == "__main__":
    for name, H in (("H7 H4 H3", L.BOT), ("N1 .. N6", L.NEW)):
        cls, d, sec, used = Counter(), defaultdict(list), Counter(), 0
        last, kinds = Counter(), Counter()
        for s in H:
            z = L.load(s)
            for v in D[s]:
                if not v["c"]:
                    continue
                used += 1
                q, free = visit(s, z, v)
                why = [w for _, w in q]
                if not q:
                    k = "no look in its window"
                elif "FIRED" in why:
                    k = "FIRED"
                elif why[-1] == "its key is down already" or "its key is down already" in why:
                    k = "its key is down already"
                else:
                    k = why[-1]
                cls[k] += 1
                d[k].append((v["P"]["first still"], v["after"], bool(v["keys"]), max([a for a, w in q if w == "FIRED"], default=np.nan), v["P"]["walk away"], v["s"], v["e"]))
                for i in range(v["ie"], v["b"]):
                    r = z.R[i]
                    p, st = r["where"].get("pick"), r["terms"].get("state")
                    t = r["fg"] if r["fg"] != "combat" else ("go: off the platform" if p and not p[4] else "go: a place on it" if p else "go") if st == "go" else st
                    if r["terms"].get("step"):
                        t = "a step away"
                    sec[t] += z.dt[i]
        kl = sum(v["nk"] for s in H for v in D[s])
        print(f"\n{name}: {used} visits with a shot")
        for k, n in cls.most_common():
            a = np.array([x[:5] for x in d[k]], float)
            print(f"  {k:62s} {n:4d} {100 * n / used:3.0f} % | first still: mean {a[:, 0].mean():.3f} s, p90 {np.percentile(a[:, 0], 90):.2f}, in all {a[:, 0].sum():.1f} s = {a[:, 0].sum() / kl:.4f} a kill | walk key down at the swing's end {100 * a[:, 2].mean():3.0f} % | after: mean {a[:, 1].mean():.2f}"
                  + (f" | fired {np.nanmedian(a[:, 3]):.2f} s before free (p10 {np.nanpercentile(a[:, 3], 10):.2f})" if k == "FIRED" else ""))
        print("  seconds from the swing's end to leaving by what the brain was doing, s a kill:", {k: round(float(x) / kl, 3) for k, x in sec.most_common()})
