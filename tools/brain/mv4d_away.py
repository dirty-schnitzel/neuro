"""PLAN-movement MV-4d c: HOW THE USER BACKS OFF from a mob that lives, on The Murky Swamp II (CF careful, K3 normal), beside the bot's hunt there (SW = 20261227_144410_card_hunt_7).

    python tools/brain/mv4d_away.py            -> OUT/away.json; prints
    python tools/brain/mv4d_away.py fit        ... and the brain style's `combat.back` (combat.py, BACKING OFF): from CF alone, the careful play - it takes precedence where the
                                               two differ (the user, 2026-12-27) -, the moments with a survivor's body under NEAR_PX off: `px` = how far they backed off, sorted;
                                               `habit` = backed off / not, beside the most usual shot's 1. K3's own are printed beside

BETWEEN TWO CASTS: from the moment the body is free after a cast (its key + the swing, or the landing of its flight) - or our coming to this floor - to the next cast's beginning (its jump key's take-off, or its key
from the ground), all on one floor, FAR_S at most. A SURVIVOR = a living body of our height that does not die within 0.95 s of that beginning.
BACKED OFF   at the free moment a survivor's body is within NEAR_PX of us, and we end MOVE_PX or more further from where we were, on the side away from the nearest one, with no cast between
  how        a hop (a flight with no cast in it) or a walk alone;  px: from the free moment's place to the next beginning's;  gap: to that mob's body before / after
  then       the next cast at that side (a shot back) or away; travelling or not; touched from the free moment to the landing of the next cast + 0.3 s
STAYED       the same moments with less than MOVE_PX of movement away: beside it, the share of such moments backed off from"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4d")
NEAR_PX, MOVE_PX, FAR_S, SWING_S, LEVEL = 60.0, 10.0, 4.0, 0.6, 60.0


def moments(z):
    die, live = z.die, ("live", "hit", "tentative")
    out = []
    C = sorted(z.casts, key=lambda c: c["t"])
    for a, b in zip(C, C[1:]):
        fa, fb = (None if c["f"] is None else z.F[c["f"]] for c in (a, b))
        free = max(a["t"] + SWING_S, fa["t1"] if fa else 0.0)
        begin = fb["t0"] if fb is not None and fb["t0"] <= b["t"] + 0.12 else b["t"]
        if not free - 0.05 <= begin <= free + FAR_S:
            continue
        i, j = z.at(free), z.at(max(begin, free))
        if not z.play[i] or z.pl[i] != "s" or z.fl[i] < 0 or (z.pl[i:j + 1] == "r").any() or z.fl[j] != z.fl[i] and z.pl[j] == "s":
            continue
        near = [(max(0.0, abs(m[2] - z.x[i]) - m[4]), m) for m in z.mobs[i] if m[5] in live and abs(m[3] - z.y[i]) < LEVEL and die.get(m[0], 1e9) > begin + 0.95]
        if not near:
            continue
        g0, m = min(near, key=lambda q: q[0])
        if g0 > 150:
            continue
        side = 1 if m[2] >= z.x[i] else -1
        px = (z.x[i] - z.x[j]) * side
        e = next((w for w in z.mobs[j] if w[0] == m[0]), None)
        hop = any(f["t0"] >= free - 0.05 and f["t1"] <= begin + 0.05 and f["a"] == f["b"] and not f.get("shot") for f in z.F[max(0, (a["f"] or 0)):(b["f"] or len(z.F)) + 1])
        end = (fb["t1"] if fb else b["t"]) + 0.3
        others = sum(1 for g, q in near if q[0] != m[0] and (q[2] - z.x[i]) * side < 0 and g < 300)
        out.append({"t": round(free, 2), "g0": round(g0), "g1": None if e is None else round(max(0.0, abs(e[2] - z.x[j]) - e[4])), "px": round(float(px)), "hop": bool(hop), "s": round(begin - free, 2),
                    "back": b["side"] == side, "go": b["kind"] == "jump", "touched": any(free - 0.05 <= h["t"] <= end for h in z.hits), "behind": others, "v": round(m[6] * side)})
    return out


def main():
    import cf_live_lib as V
    q = lambda v: "/".join(f"{x:.0f}" for x in np.percentile(v, (10, 25, 50, 75, 90))) if len(v) else "-"            # noqa: E731
    keep = {}
    for s in ("CF", "K3", "SW"):
        z = V.S(s)
        M = keep[s] = moments(z)
        n = z.play_h * 60
        print(f"\n== {s} ({V.B.WHO[s]}), {n:.1f} play minutes")
        for lo, hi in ((0, 30), (30, 60), (60, 100), (100, 150)):
            w = [m for m in M if lo <= m["g0"] < hi]
            b = [m for m in w if m["px"] >= MOVE_PX]
            print(f"   a survivor's body {lo:3d}-{hi:3d} px off at the free moment: {len(w):3d} = {len(w) / n:.2f}/min; backed off {len(b):3d} = {len(b) / max(1, len(w)):4.0%} (hop {sum(m['hop'] for m in b)}), px {q([m['px'] for m in b])}, "
                  f"gap then {q([m['g1'] for m in b if m['g1'] is not None])}, s {np.median([m['s'] for m in b]) if b else 0:.2f}, touched {sum(m['touched'] for m in b) / max(1, len(b)):.0%}; stayed or went in: touched "
                  f"{np.mean([m['touched'] for m in w if m['px'] < MOVE_PX]) if len(w) > len(b) else 0:.0%}, in under 0.3 s {np.mean([m['s'] < 0.3 for m in w if m['px'] < MOVE_PX]) if len(w) > len(b) else 0:.0%}")
        b = [m for m in M if m["px"] >= MOVE_PX]
        for nm, sel in (("all", lambda m: True), ("walks", lambda m: not m["hop"]), ("hops", lambda m: m["hop"]), ("60 px or more", lambda m: m["px"] >= 60)):
            w = [m for m in b if sel(m)]
            print(f"   backed off, {nm}: {len(w)} = {len(w) / n:.2f}/min, {sum(m['s'] for m in w) / n:.1f} s a minute; px {q([m['px'] for m in w])}; the next cast back at it {np.mean([m['back'] for m in w]) if w else 0:.0%}, travelling "
                  f"{np.mean([m['go'] for m in w]) if w else 0:.0%}; touched {np.mean([m['touched'] for m in w]) if w else 0:.0%}; another mob on the side gone to {np.mean([m['behind'] > 0 for m in w]) if w else 0:.0%}")
    (OUT / "away.json").write_text(json.dumps(keep), encoding="utf-8")
    fits = {}
    for s in ("CF", "K3"):
        w = [m for m in keep[s] if m["g0"] < NEAR_PX]
        b = sorted(float(m["px"]) for m in w if m["px"] >= MOVE_PX)
        fits[s] = {"near_px": NEAR_PX, "px": b, "habit": round(len(b) / (len(w) - len(b)), 3)}
        print(f"\nBACKING OFF, {s}: {len(b)} of {len(w)} moments, habit {fits[s]['habit']}, px {q(b)}")
    if sys.argv[1:] == ["fit"]:
        from datetime import date
        p = HERE.parents[1] / "styles" / "user.brain.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["combat"]["back"] = fits["CF"]
        d["fitted"]["back"] = {"by": "tools/brain/mv4d_away.py fit", "date": date.today().isoformat(), "on": ["CF"], "n": {"backed off": len(fits["CF"]["px"])}}
        p.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\r\n" if b"\r\n" in p.read_bytes() else "\n")
        print("->", p)


if __name__ == "__main__":
    main()
