"""PLAN-damage's measurement, the follow-up cuts of the rows in OUT/<tag>/ (damage_spacing.py, damage_spacing_q3.py).
Writes OUT/<tag>/extra.txt (never over it) and prints it.

    python tools/brain/damage_spacing_extra.py [--tag v3]

  A. Q1: JJ2's step-away share by gap band x another live mob on the other side within R; Q1's dead zone restricted to
     a focal mob ON OUR FLOOR (|feet - floor| <= 25 px).
  B. Q3: does the step away aim at a DISTANCE? the walk against the gap at its key-down (a fixed end distance D gives
     walked ~ D - gap: slope -1; a fixed walk gives slope 0) - least squares and Spearman, per character.
  C. Q4: the mob's own move along the jump (its centre at landing - at take-off, along the travel: - = toward us);
     landings on / past the body split by whether the mob or we made up most of the distance.
  D. Q2: entries a minute in combat by cause, and the entries that are not "appeared".
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_spacing_lib as L  # noqa: E402

LINES = []


def P(*a):
    LINES.append(" ".join(str(x) for x in a))


def spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v3")
    a = ap.parse_args()
    d = L.OUT / a.tag
    out = d / "extra.txt"
    if out.exists():
        raise SystemExit(f"{out} exists")
    q1 = json.loads((d / "q1.json").read_text(encoding="utf-8"))["rows"]
    q2 = json.loads((d / "q2.json").read_text(encoding="utf-8"))
    q3 = json.loads((d / "q3c.json").read_text(encoding="utf-8"))
    q4 = json.loads((d / "q4.json").read_text(encoding="utf-8"))
    q5 = json.loads((d / "q5.json").read_text(encoding="utf-8"))

    P("A. Q1: the step-away share by gap band x another mob on the other side (within R)")
    for who in ("JJ2", "Beeperz", "bot"):
        R = [r for r in q1 if r["who"] == who]
        P(f"  {who}")
        for oth in (False, True):
            cells = []
            for g in L.GAPS:
                S = [r for r in R if r["band"] == g and r["other"] == oth]
                k = sum(r["cls"] == "step away then shoot back" for r in S)
                cells.append(f"{k}/{len(S)}")
            P(f"    other side {'yes' if oth else 'no ':3s}: " + "  ".join(f"{g}: {c}" for g, c in zip(L.GAPS, cells)))
        S = [r for r in R if r["dead"] and abs(r.get("v") or 0) <= 25]
        P(f"    focal in the dead zone AND on our floor: {len(S)} of {len(R)}; classes {dict(Counter(r['cls'] for r in S))}")
        P(f"    focal on our floor (|v| <= 25): {sum(abs(r.get('v') or 0) <= 25 for r in R)} of {len(R)}")

    P("\nB. Q3: the step away - walked px against the gap at its key-down")
    for who in ("JJ2", "Beeperz"):
        S = [r for r in q3 if r["who"] == who and r["cls"] == "step away" and r.get("walked") is not None
             and r.get("start_gap") is not None]
        g = np.array([r["start_gap"] for r in S], float)
        w = np.array([r["walked"] for r in S], float)
        h = np.array([r["hold"] for r in S], float)
        e = np.array([r.get("up_gap", np.nan) for r in S], float)
        sl, ic = np.polyfit(g, w, 1)
        P(f"  {who}: n {len(S)}; walked = {sl:.2f} x gap + {ic:.0f}; Spearman(gap, walked) {spearman(g, w):.2f}; "
          f"Spearman(gap, hold) {spearman(g, h):.2f}; Spearman(gap, end gap) {spearman(g, e[~np.isnan(e)]) if np.all(~np.isnan(e)) else 'n/a'}")
        for lo, hi in ((0, 60), (60, 100), (100, 150)):
            m = (g >= lo) & (g < hi)
            if m.sum():
                P(f"     gap at the key-down {lo}-{hi}: n {m.sum()}, walked p50 {np.median(w[m]):.0f}, hold p50 {np.median(h[m]):.2f}, "
                  f"end gap p50 {np.nanmedian(e[m]):.0f} (p10 {np.nanpercentile(e[m], 10):.0f}, p90 {np.nanpercentile(e[m], 90):.0f})")
        for gr in ("fit", "grade"):
            Sg = [r for r in S if r["group"] == gr]
            if Sg:
                P(f"     {gr}: n {len(Sg)}; hold p50 {np.median([r['hold'] for r in Sg]):.2f}; walked p50 "
                  f"{np.median([r['walked'] for r in Sg]):.0f}; end gap p50 {np.median([r['up_gap'] for r in Sg if r.get('up_gap') is not None]):.0f}")

    P("\nC. Q4: the mob's own move along the jump (centre at landing - at take-off; - = toward us)")
    for who in ("JJ2", "Beeperz", "bot"):
        R = [r for r in q4 if r["who"] == who and r.get("land") and r.get("to_dc") is not None and r.get("land_dc") is not None]
        for r in R:
            r["mob_move"] = r["land_dc"] + r["jump_len"] - r["to_dc"]
        mm = [r["mob_move"] for r in R]
        P(f"  {who}: n {len(R)}; mob move {L.fmt(L.pct(mm))}")
        for lab in ("before", "inside", "past"):
            S = [r for r in R if r["land"] == lab]
            if not S:
                continue
            mob = sum(-r["mob_move"] > r["jump_len"] for r in S)
            P(f"     landing {lab:6s} n {len(S)}: the mob closed more than our jump {mob}; jump len p50 "
              f"{np.median([r['jump_len'] for r in S]):.0f}; gap at the decision p50 {np.median([r['gap_dec'] for r in S]):.0f}")
        S = [r for r in R if r["gap_dec"] <= 60]
        P(f"     gap <= 60 at the decision: n {len(S)}, landing on / past {sum(r['land'] != 'before' for r in S)}; "
          f"of them with the mob still (|move| < 10 px) {sum(r['land'] != 'before' and abs(r['mob_move']) < 10 for r in S)}")
        if who == "JJ2":
            for r in R:
                if r["land"] != "before":
                    P(f"       {r['spec']} {r['t']:.2f} gap {r['gap_dec']} {r['to']}->{r['land']} {r.get('land_px')} mob move {r['mob_move']:.0f} reacted {r['reacted']}")

    P("\nD. Q2: dead-zone entries a minute (in combat), by cause; minutes from q5")
    mins = {r["spec"]: r["minutes"] for r in q5}
    for who, specs in (("JJ2", [s for s in mins if s.startswith("JJ2")]),
                       ("Beeperz", [s for s in mins if not s.startswith(("JJ2", "bot"))]),
                       ("bot_2b1b_2", ["bot_2b1b_2"]), ("bot_2b1b", ["bot_2b1b"]), ("bot_2b1", ["bot_2b1"])):
        R = [r for r in q2 if r["spec"] in specs and r["in_combat"]]
        m = sum(mins[s] for s in specs)
        c = Counter(r["cause"].split(" (")[0] for r in R)
        P(f"  {who:10s} {m:6.1f} min: " + ", ".join(f"{k} {v} ({v / m:.2f}/min)" for k, v in c.most_common()))
        N = [r for r in R if not r["cause"].startswith("appeared")]
        if N:
            G = [r for r in N if r.get("next_delay") is not None]
            P(f"     not 'appeared': n {len(N)}; next cast delay {L.fmt(L.pct([r['next_delay'] for r in G]))}; at the mob "
              f"{sum(r['next_at_mob'] for r in G)}; the mob's gap then {L.fmt(L.pct([r['next_gap'] for r in G if r.get('next_gap') is not None]))}; "
              f"still in the zone {sum(bool(r.get('next_dead')) for r in G)}; reacted {sum(bool(r.get('next_reacted')) for r in G)}; "
              f"hit on us 2 s {sum(r['hit_on_us_2s'] > 0 for r in N)}")
            P(f"     actions {dict(Counter(r['act_cls'] for r in N).most_common())}")
            P(f"     time in the zone {L.fmt(L.pct([r['dur'] for r in N]))}")
    out.write_text("\n".join(LINES), encoding="utf-8")
    print("\n".join(LINES))
    print("->", out)


if __name__ == "__main__":
    main()
