"""The steps back, the hand after them, and the looks in which a mob was in the band and the brain offered no shot. Prints for every side given (LABEL=SPEC).

    python tools/brain/clear_gaps_hand.py old=H7,H4,H3 new=N3,N1,N2 user=CF,K3 sim=1-12 simuser=user"""
import bisect
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clear_gaps_brain as B  # noqa: E402
import clear_gaps_cases as C  # noqa: E402
import clear_gaps_lib as G  # noqa: E402
import clear_gaps_table as T  # noqa: E402
import clear_gaps_why as W  # noqa: E402

q = lambda v: "n %4d  " % len(v) + (" ".join(f"{x:5.2f}" for x in np.percentile(v, [10, 25, 50, 75, 90])) + f"  mean {np.mean(v):.3f}" if len(v) else "")      # noqa: E731


def main():
    S = {}
    for a in sys.argv[1:]:
        n, spec = a.split("=")
        S[n] = T.load(spec)
    print("A STEP BACK (a mob in reach at the swing's end, 12 px or more away from the next shot's side): p10 25 50 75 90")
    for n, H in S.items():
        g = [g for h in H for g in G.gaps(h) if g["what"] != "hit" and C.case(g) == "step back" and g["q"]["kind"] != "back"]
        turn, off, stand = [], [], []
        for x in g:
            D = x["h"].keys.get("right" if x["q"]["side"] > 0 else "left", [])
            A = x["h"].keys.get("left" if x["q"]["side"] > 0 else "right", [])
            t = [a for a, _ in D if x["e"] - 0.1 < a <= x["q"]["t"] + 0.01]
            u = [b for a, b in A if x["p"]["t"] < b <= x["q"]["t"] + 0.05 and a < x["q"]["t"]]
            if t:
                turn.append(x["q"]["t"] - t[-1])
                off.append(t[-1] - x["e"])
                if u:
                    stand.append(t[-1] - u[-1])
        print(f"  {n:8s} the gap {q([x['w'] for x in g])}\n           the swing's end -> the key toward the mob {q(off)}\n           the key away up -> it {q(stand)}\n           it -> the attack key {q(turn)}\n           px {q([-x['dx'] for x in g])}")
    print("\nHITS ON US in the 2 s after the key, by the nearest surviving mob at the gap's start: after a step back | after another shot of ours")
    for n, H in S.items():
        out = []
        for lo, hi in ((0, 60), (60, 100), (100, 150), (150, 300)):
            v = defaultdict(list)
            for h in H:
                for g in G.gaps(h):
                    if g["what"] == "hit" or C.case(g) in ("hold", "buff"):
                        continue
                    m = G.nearest(h, G.at(h, max(g["e"], g.get("landed", 0) or 0)))
                    if m and lo <= m[0][0] < hi:
                        v[C.case(g) == "step back"].append(bool(((h.hits > g["e"]) & (h.hits < g["q"]["t"] + 2)).any()))
            out.append(f"{lo}-{hi}: {len(v[True])} {100 * np.mean(v[True] or [0]):.0f} % | {len(v[False])} {100 * np.mean(v[False] or [0]):.0f} %")
        print(f"  {n:8s}" + "   ".join(out))
    print("\nTHE HAND (handed over with the body free -> the attack key) by what came before it in the gap; live, the bot")
    for n, H in S.items():
        if not H[0].live or not H[0].bot:
            continue
        kills, R = 0, defaultdict(list)
        none, N = defaultdict(float), defaultdict(float)
        for h in H:
            rows = [r for r in B.ticks(h.name) if r["t"] is not None]
            t = [r["t"] for r in rows]
            kills += sum(v.kills for v in G.visits(h))
            for g in G.gaps(h):
                if g["what"] == "hit":
                    continue
                c, how, given = W.tell(h, g, rows, t)
                if how == "surprise":
                    b = {k.replace(" +shot", ""): 0 for k in c if k != "hand"}
                    for k, s in c.items():
                        if k != "hand":
                            b[k.replace(" +shot", "")] += s
                    was = max(b, key=b.get) if b and max(b.values()) > 0.02 else "at once"
                    R[was].append((c.get("hand", 0.0), g, given))
                # looks on the ground in which a mob was in the band and no shot was on offer
                a, z = bisect.bisect_left(t, max(g["e"], g.get("landed", 0) or 0)), bisect.bisect_left(t, min(given or 9e9, g["q"]["t"]))
                for i in range(a, z):
                    r = rows[i]
                    j = G.at(h, t[i])
                    if h.place[j] != "s":
                        continue
                    dt = min(0.05, t[i + 1] - t[i])
                    if any(W.is_shot(o["name"]) for o in r["options"]):
                        N["a shot on offer"] += dt
                        continue
                    L, Rr = G.can(h, j)
                    if not (L or Rr):
                        N["no mob in the band"] += dt
                        continue
                    N["a mob in the band, no shot on offer"] += dt
                    m = [m for m in h.mobs[j] if not m[6] and m[7]]
                    m.sort(key=lambda m: abs(m[1] - h.x[j]))
                    m = m[0]
                    d, side = abs(m[1] - h.x[j]), 1 if m[1] > h.x[j] else -1
                    own = [cc for cc in h.casts if cc["target"] == m[0] and t[i] - 1.1 < cc["t"] < t[i]]
                    turned = r["facing"] and side != r["facing"]
                    fl = h.z.lines.get(int(h.z.fl[j])) if int(h.z.fl[j]) in h.z.lines else None
                    room = None if fl is None else (fl[0][-1] - h.x[j] if side > 0 else h.x[j] - fl[0][0])
                    why = ("no reading of us" if r["state"] == "unseen" else "the turn mark" if m[0] in (r["turned"] or []) else "a star of ours on its way to it" if own else "passed by" if m[0] in (r["passing"] or []) else
                           "a turn, no hop's room to the floor's end, the mob in the punch zone" if turned and room is not None and room < 121 and d < 102 else "a turn, no hop's room" if turned and room is not None and room < 121 else
                           "only 60-100 px off, the punch zone" if d < 102 else "other")
                    none[(why, r["state"])] += dt
        print(f"  {n}")
        for k, v in sorted(R.items(), key=lambda z: -len(z[1])):
            x = [a for a, _, _ in v]
            print(f"     after {k:22s} {q(x)}  {sum(x) / kills:.3f} s a kill | kinds {dict(Counter(g['q']['kind'] for _, g, _ in v).most_common(4))}, turns {sum(g['what'] == 'other' for _, g, _ in v)}")
        print("     before the hand-over, on the ground, s a kill:", {k: round(s / kills, 3) for k, s in N.items()})
        for k, s in sorted(none.items(), key=lambda z: -z[1])[:14]:
            print(f"        {k}: {s / kills:.4f}")


if __name__ == "__main__":
    main()
