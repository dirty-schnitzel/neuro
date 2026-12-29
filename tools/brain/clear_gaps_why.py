"""WHAT THE BOT'S BRAIN WAS AT IN THE GAPS OF ITS LIVE HUNTS, in seconds a kill and a shot (clear_gaps_lib.py: the gaps; clear_gaps_brain.py: the brain's own log).

    python tools/brain/clear_gaps_why.py H7,H4,H3 [--case N ...]        --case: that gap look by look
A gap (the swing's end -> the next attack key) without a hit is cut at THE HAND-OVER, the look at which the shot that ends it was given to the Motor:
  planned   handed over before the swing's end or the landing: all of the gap is the hands' drawn rhythm (after the landing's wait)
  else      every look before it by what the brain was at; and from it to the key: `hand` (the reaction, or an answer drawn)
What it was at: buff | landing | step away | way (a way to another place: `go`), approach, linger - each with a shot on offer in that look or not -, again (a gesture just asked for: `again_t`), swing."""
import argparse
import bisect
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_brain as B  # noqa: E402
import clear_gaps_lib as G  # noqa: E402

SHOTS = ("jump_shot", "ground_shot", "held_shot", "back_shot", "keep")
is_shot = lambda n: "shot" in n or n.startswith("hold")                                             # noqa: E731


def cause(r) -> str:
    if r["fg"] != "combat":
        return f"another goal: {r['fg']}"
    shot = " +shot" if any(is_shot(o["name"]) for o in r["options"]) else ""
    if r["step"] is not None or any(a["act"] == "walk" and a.get("side") and r["best"] and r["best"].startswith("step") for a in r["acts"]):
        return "step away" + shot
    st = r["state"]
    if st == "go":
        return "way" + shot
    if st == "deciding" or st == "wait":
        n = next((c["chosen"] for c in r["choices"] if c.get("goal") == "combat"), None)
        return f"chose: {n.split(' ')[0] if n else 'nothing'}" + shot if n and not is_shot(n) else "a shot chosen, not handed over" if n else "deciding" + shot
    return str(st) + shot


def tell(h, g, R, T) -> dict:
    """{cause: s} of the gap g"""
    e, q, out = g["e"], g["q"], defaultdict(float)
    a, b = bisect.bisect_left(T, g["p"]["t"] - 0.35), bisect.bisect_right(T, q["t"])
    hand = None
    for i in range(b - 1, a - 1, -1):
        if any(x["act"] in SHOTS for x in R[i]["acts"]):
            hand = i
            break
    given = R[hand]["t"] if hand is not None else None
    if given is not None and given <= g["p"]["t"] - 0.02:                   # (it is p's own)
        hand = given = None
    if q["held"]:
        out["hold"] = g["w"]
        return dict(out), "hold", given
    landed = g.get("landed", e)
    out["landing"] = max(0.0, landed - e)
    if given is None:
        out["no hand-over found"] = q["t"] - landed
        return dict(out), "?", given
    act = next(x for x in R[hand]["acts"] if x["act"] in SHOTS)
    if given + 0.01 <= max(e, landed):
        out[f"planned ({act.get('anchor')})"] = q["t"] - landed
        return dict(out), f"planned ({act.get('anchor')})", given
    i0 = bisect.bisect_left(T, landed)
    t0 = landed
    for i in range(i0, hand):
        u = R[i + 1]["t"] if i + 1 < len(T) else q["t"]
        out[cause(R[i])] += min(u, given) - max(t0, landed)
        t0 = u
    out["hand"] = q["t"] - max(t0, landed)
    return dict(out), "surprise", given


def main():
    a = argparse.ArgumentParser()
    a.add_argument("hunts")
    a.add_argument("--case", nargs="*", type=int)
    a.add_argument("--long", type=float, default=0.5)
    a = a.parse_args()
    all_, kills, shots = [], 0, 0
    for n in a.hunts.split(","):
        h, R = G.live(n), B.ticks(n)
        R = [r for r in R if r["t"] is not None]
        T = [r["t"] for r in R]
        for v in G.visits(h):
            kills, shots = kills + v.kills, shots + len(v.casts)
        for g in G.gaps(h):
            c, how, given = tell(h, g, R, T)
            all_.append((n, g, c, how, given, R, T))
    print(f"{a.hunts}: kills {kills}, shots {shots}, gaps {len(all_)}")
    if a.case is not None:
        for k in a.case:
            show(all_[k], k)
        return
    for what in ("same", "other", "hit"):
        S = [x for x in all_ if x[1]["what"] == what]
        print(f"\n== {what}: {len(S)} gaps, {sum(x[1]['w'] for x in S) / kills:.3f} s a kill")
        hows = defaultdict(list)
        for x in S:
            hows[x[3]].append(x[1]["w"])
        for k, v in sorted(hows.items(), key=lambda q: -len(q[1])):
            print(f"   {k:22s} n {len(v):5d}  p10 {np.percentile(v, 10):.2f} p50 {np.median(v):.2f} p90 {np.percentile(v, 90):.2f} mean {np.mean(v):.3f}   {sum(v) / kills:.3f} s a kill")
        by, cnt, lg = defaultdict(float), defaultdict(int), defaultdict(float)
        for x in S:
            for k, s in x[2].items():
                by[k] += s
                cnt[k] += s > 0.01
                lg[k] += s * (x[1]["w"] >= a.long)
        print(f"   {'where the time goes':44s}{'s a kill':>9s}{'gaps':>6s}{'mean':>7s}   in gaps of {a.long} s or more")
        for k, s in sorted(by.items(), key=lambda q: -q[1]):
            if s / kills >= 0.0005:
                print(f"   {k:44s}{s / kills:9.3f}{cnt[k]:6d}{s / max(1, cnt[k]):7.2f}   {lg[k] / kills:.3f}")
    L = sorted((x[1]["w"], i) for i, x in enumerate(all_) if x[1]["what"] != "hit")
    print("\nthe longest gaps without a hit (number, hunt, key, s):", [(i, all_[i][0], round(all_[i][1]["q"]["t"], 2), round(w, 2)) for w, i in L[::-1][:40]])


def show(x, k) -> None:
    n, g, c, how, given, R, T = x
    h = g["h"]
    print(f"\n#{k} {n} {g['what']} w {g['w']:.2f}: from {g['p']['kind']} {g['p']['t']:.2f} (side {g['p']['side']}, end {g['e']:.2f}) to {g['q']['kind']} {g['q']['t']:.2f} side {g['q']['side']}; {how}, given {given}; "
          + ", ".join(f"{a} {b:.2f}" for a, b in c.items() if b > 0.005) + " | " + ", ".join(f"{p} {g[p]:.2f}" for p in ("land", "none_walk", "none_still", "can_walk", "can_still", "later", "lead") if g[p] > 0.005))
    a, b = bisect.bisect_left(T, g["e"] - 0.25), bisect.bisect_right(T, g["q"]["t"] + 0.05)
    for i in range(a, b, 1 if b - a < 40 else 3):
        r = R[i]
        j = G.at(h, r["t"])
        mobs = [(m[0], round(m[1] - h.x[j]), round(m[2] - h.y[j]), ("D" if m[6] else "") + str(m[7])) for m in h.mobs[j] if abs(m[2] - h.y[j]) < 130 and abs(m[1] - h.x[j]) < 480]
        print(f"  {r['t']:.2f} x {h.x[j]:.0f} y {h.y[j]:.0f} {h.place[j]} v {h.vx[j]:.0f} | {r['state']} free {r['free_at']} walk {r['walk']} step {r['step']} app {r['approach']} turned {r['turned']} pick {r['pick']} | "
              + "; ".join(f"{o['name']}>{o.get('target')} V{o['V']} p{o['p']}" for o in r["options"][:6]) + " | " + " ".join(f"{q['act']}{q.get('side', '')}{q.get('move', '')}" for q in r["acts"]) + f" | {mobs}" + f" keys {[(q[1], q[2]) for q in r['keys']]}")


if __name__ == "__main__":
    main()
