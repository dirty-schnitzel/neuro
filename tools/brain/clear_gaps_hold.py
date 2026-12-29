"""WHY A HOLD OF THE BOT'S ENDS AFTER ONE CAST AND THE USER'S GOES ON; and what each cause of clear_gaps_cases.py is worth. (clear_gaps_lib.py)

    python tools/brain/clear_gaps_hold.py old=H7,H4,H3 new=N3,N1,N2 user=CF,K3 sim=1-40 simuser=user"""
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

FROM = ((0, 100), (100, 150), (150, 300), (300, 999))


def main():
    S = {n: T.load(s) for n, s in (a.split("=") for a in sys.argv[1:])}
    kills = {n: sum(v.kills for h in H for v in G.visits(h)) for n, H in S.items()}
    gaps = {n: [g for h in H for g in G.gaps(h) if g["what"] != "hit"] for n, H in S.items()}
    print("THE NEXT CAST AFTER ONE FROM THE GROUND, no hit between: how often the key stays down, after a first ground shot | after a held cast; by the nearest surviving mob at the swing's end")
    for n, g in gaps.items():
        o = []
        for lo, hi in ((0, 9999), *FROM):
            z = []
            for p in ("ground", "hold"):
                x = [q for q in g if q["p"]["kind"] == p]
                x = [q for q in x if lo == 0 and hi == 9999 or lo <= next((m[0] for m in G.nearest(q["h"], G.at(q["h"], q["e"]))), 998) < hi]
                k = sum(q["q"]["held"] for q in x)
                z.append(f"{k}/{len(x)} {100 * k / max(1, len(x)):.0f} %")
            o.append(f"{'all' if hi == 9999 else f'{lo}-{hi}'}: {z[0]} | {z[1]}")
        run = Counter()
        for h in S[n]:
            for v in G.visits(h):
                k = 0
                for c in [*v.casts, None]:
                    if c is not None and c["held"]:
                        k += 1
                    elif k:
                        run[k] += 1
                        k = 0
        print(f"  {n:8s}" + "   ".join(o) + f"   held casts a hold {dict(sorted(run.items()))}")
    print("\nTHE BOT'S CHOICES WHILE ITS KEY IS PLANTED (the log):")
    for n, H in S.items():
        if not H[0].live or not H[0].bot:
            continue
        off, no, ps, hab = 0, Counter(), [], defaultdict(list)
        for h in H:
            R = [r for r in B.ticks(h.name) if r["t"] is not None]
            for r in R:
                ch = [c for c in r["choices"] if c.get("goal") == "combat"]
                if not ch or not r["hold"]:
                    continue
                o = [q for q in r["options"] if q["name"].startswith("hold")]
                if o:
                    off += 1
                    ps.append(o[0]["p"])
                    no["chosen: " + ch[0]["chosen"].rsplit(" ", 1)[0] + (" at the same mob" if ch[0].get("target") == o[0]["target"] else " at another")] += 1
                    for q in r["options"]:
                        if "kind_habit" in q and q.get("side") == o[0]["side"]:
                            hab[q["name"].rsplit(" ", 1)[0]].append(q["kind_habit"])
                else:
                    no["no hold on offer: " + ch[0]["chosen"].rsplit(" ", 1)[0]] += 1
        print(f"  {n}: on offer {off}, its probability mean {np.mean(ps or [0]):.2f}; {dict(no)}; the habit's shares on that side {({k: round(float(np.mean(v)), 2) for k, v in hab.items()})}")
    print("\nWHAT EACH IS WORTH, s a kill (live old | new against the live user, the simulated against the simulated user)")
    for n, u in (("old", "user"), ("new", "user"), ("sim", "simuser"), ("sim", "user")):
        if n not in S or u not in S:
            continue
        g, r, k = gaps[n], gaps[u], kills[n]
        near = lambda q: next((m[0] for m in G.nearest(q["h"], G.at(q["h"], max(q["e"], q.get("landed", 0) or 0)))), 998)                      # noqa: E731
        cls = lambda q: next(i for i, (lo, hi) in enumerate(((0, 30), (30, 60), (60, 100), (100, 150), (150, 300), (300, 9999))) if lo <= near(q) < hi)   # noqa: E731
        rate, w, mine = defaultdict(list), defaultdict(list), defaultdict(list)
        for q in r:
            rate[cls(q)].append(C.case(q) == "step back")
        for q in g:
            (mine if C.case(q) == "step back" else w)[cls(q)].append(q["w"])
        fewer = 0.0
        for i in range(6):
            N = len(mine[i]) + len(w[i])
            if N and mine[i] and w[i]:
                fewer += (len(mine[i]) - N * np.mean(rate[i] or [0])) * (np.mean(mine[i]) - np.mean(w[i]))
        stand = 0.0
        for q in g:
            if C.case(q) != "step back" or q["q"]["kind"] == "back":
                continue
            D = q["h"].keys.get("right" if q["q"]["side"] > 0 else "left", [])
            A = q["h"].keys.get("left" if q["q"]["side"] > 0 else "right", [])
            t, x = [a for a, _ in D if q["e"] - 0.1 < a <= q["q"]["t"] + 0.01], [b for a, b in A if q["p"]["t"] < b <= q["q"]["t"] + 0.05 and a < q["q"]["t"]]
            if t and x:
                stand += max(0.0, t[-1] - max(x[-1], q["e"]))
        # holds: the user's chance that a held key goes on, by the mob's distance, put on the bot's
        go = {}
        for p in ("ground", "hold"):
            for i in range(6):
                x = [q["q"]["held"] for q in r if q["p"]["kind"] == p and cls(q) == i]
                go[p, i] = np.mean(x) if len(x) >= 5 else 0.0
        by = defaultdict(list)
        for q in g:
            if q["p"]["kind"] in ("ground", "hold") and q["what"] == "same":
                by[q["p"]["kind"], cls(q)].append(q)
        more = 0.0
        for (p, i), x in by.items():
            free = [q["w"] for q in x if not q["q"]["held"] and q["w"] < 0.5]
            want = go[p, i] * len(x) - sum(q["q"]["held"] for q in x)
            more += max(0.0, want) * np.mean(free or [0])
        print(f"  {n} against {u}: steps as rare as the user's at the same distance {fewer / k:.3f}; no stand between the step and the turn {stand / k:.3f}; a key held on as often as the user's (first round only) {more / k:.3f}")


if __name__ == "__main__":
    main()
