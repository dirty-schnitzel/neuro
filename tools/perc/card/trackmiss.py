"""Why the trackers' numbers through the card are below the exact replay's (PLAN-card-perception step 3): each live mob the
exact run's tracker has on a frame and the card's has not, traced to what the card's FIT did with that mob.

    python tools/perc/card/trackmiss.py CAP EXACT SIM [--window 2925-3182]
EXACT, SIM: names under CARDSIM_ROOT whose graders ran (tools/hw/cardsim_graders.py CAP NAME --truth EXACT).

Every point of a truth chain is a sighting of the exact fit: its opacity and its visible pixels are known. A lost mob-frame
belongs to a stretch of them (one mob, no frame found between); the stretch's cause:
  fading      the card's fit missed the mob on it or in the 0.5 s before, while it was fading (opacity under 0.97)
  small       ... while it was solid with under 200 visible pixels
  window      ... on the frames --window
  solid       ... a solid mob of 200 pixels or more
  tracker     the fit saw it as natively on all of them: the tracker's own doing
Printed too: the same the other way round (the card's tracker has it, the exact one's not), and the mobs' deaths whose credit
differs, with what the fit missed of that mob in the 1.5 s before."""
import argparse
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT, ROOT / "tools" / "perc", ROOT / "tools" / "perc" / "track", ROOT / "tools" / "hw"):
    sys.path.insert(0, str(p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cap")
    ap.add_argument("exact")
    ap.add_argument("sim")
    ap.add_argument("--window", default="0-0")
    a = ap.parse_args()
    from cardsim_dump import SIM, kept_dir
    import cache
    import dump
    import score as S
    from load import ticks
    from oracle import NS
    capf = a.cap.replace("#", "_")
    lo, hi = map(int, a.window.split("-"))
    dump.KEPT = str(kept_dir(a.exact, a.cap))
    cache.path = lambda c: SIM / "graders" / f"truth_{capf}_{a.exact}_chains.pkl"
    tk = ticks(a.cap)
    ch = cache.chains(a.cap, tk)
    fit = {r["n"]: r["facts"]["fit"] or [] for p in sorted(kept_dir(a.sim, a.cap).glob("rows_*.pkl")) for r in pickle.loads(p.read_bytes())}
    rows = {}
    for nm in (a.exact, a.sim):
        res = pickle.loads((SIM / "graders" / nm / f"mobs_{capf}.pkl").read_bytes())
        rows[nm] = {r["n"]: r["mobs"] for r in res["rows"]}
    live = Counter()
    causes, stretches, less = Counter(), defaultdict(list), Counter()
    for ci in S.index(tk, ch):
        typ, run, missed = ci["c"]["type"], [], []             # `missed`: (t, why) of the card's fit on this mob

        def close():
            if not run:
                return
            t0, t1 = run[0][1], run[-1][1]
            why = Counter(w for t, w in missed if t0 - 0.5 <= t <= t1)
            c = why.most_common(1)[0][0] if why else "tracker"
            causes[c] += len(run)
            stretches[c].append((len(run), run[0][0], typ, round(run[0][2]), round(run[0][3])))
            run.clear()
        for i in sorted(ci["pts"]):
            q, k = ci["pts"][i], tk[i]
            n = k["n"]
            sx, sy = q[S.SX], q[S.SY]
            seen = any(m["type"] == typ and abs(m["feet"][0] - sx) <= 5 and abs(m["feet"][1] - sy) <= 5 for m in fit.get(n, ()))
            if not seen:
                o, px = q[S.O], q[NS]
                missed.append((k["t"], "window" if lo <= n <= hi else "fading" if o < 0.97 else "small" if px < 200 else "solid"))
            if S.anim_of(q[S.POSE]).startswith("die"):
                close()
                continue
            e = S.match(rows[a.exact][n], typ, q[S.X], q[S.Y]) is not None
            s = S.match(rows[a.sim][n], typ, q[S.X], q[S.Y]) is not None
            live["all"] += 1
            live["exact"] += e
            live["card"] += s
            if e and not s:
                run.append((n, k["t"], q[S.X], q[S.Y]))
            else:
                close()
                if s and not e:
                    less["the card's tracker alone"] += 1
        close()
    L = live["all"]
    print(f"live mob-frames {L}: exact {100 * live['exact'] / L:.2f} %, card {100 * live['card'] / L:.2f} %; lost {sum(causes.values())}, "
          f"won {sum(less.values())}")
    for c, n in causes.most_common():
        w = sorted(stretches[c], reverse=True)
        print(f"  {c:8s} {n:5d} = {100 * n / L:.2f} points in {len(w)} stretches; the longest (frames, first frame, kind, map x, y): {w[:5]}")


if __name__ == "__main__":
    main()
