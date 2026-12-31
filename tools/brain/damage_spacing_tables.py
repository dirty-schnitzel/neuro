"""PLAN-damage's measurement, the TABLES of damage_spacing.py's rows (q1, q2, q4, q5) and damage_spacing_q3.py's (q3c).
Reads OUT/<tag>/; writes OUT/<tag>/<name> (default tables.txt; never over an existing file) and prints it.

    python tools/brain/damage_spacing_tables.py [--tag v1] [--q3 q3c.json] [--name tables.txt]

WHO: JJ2 (JenkinsJob2, Perion Street Corner), Beeperz (M1-M3 Ant Tunnel / Kerning maps, REF Kerning subway: fast
Bubblings), bot (the three runs; THE baseline utility_step2b1b_2 printed apart where it matters). FIT / GRADE =
replay_brain's stretches (counts per stretch are printed so fitted and graded rows can be kept apart).
SEPARATION (Q1): for "step away then shoot back" against every other next action, each condition's AUC (0.5 = no
information; numeric conditions as they are, yes / no ones as 0 / 1; the larger of AUC and 1 - AUC is printed, with
the direction), on the user's rows by character, all gaps 0-150 and the 31-150 px rows alone.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_spacing_lib as L  # noqa: E402

GAPS = L.GAPS
LINES = []


def P(*a):
    LINES.append(" ".join(str(x) for x in a))


def pc(v):
    return L.fmt(L.pct(v))


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    r = np.argsort(np.argsort(allv, kind="mergesort"), kind="mergesort").astype(float)
    # mid-ranks for ties
    for v in np.unique(allv):
        m = allv == v
        r[m] = r[m].mean()
    a = (r[:len(pos)].sum() - len(pos) * (len(pos) - 1) / 2) / (len(pos) * len(neg))
    return float(a)


def table(rows, key, cols, colkey, title, share=True):
    P(f"\n{title}")
    P(f"{'':34s}" + "".join(f"{c:>12s}" for c in cols) + f"{'all':>12s}")
    tot = Counter(r[colkey] for r in rows)
    for k in sorted({r[key] for r in rows}, key=lambda k: -sum(r[key] == k for r in rows)):
        cells = []
        for c in cols:
            n = sum(r[key] == k and r[colkey] == c for r in rows)
            cells.append(f"{n:4d} {n / tot[c]:5.0%}" if share and tot[c] else f"{n:4d}      ")
        n = sum(r[key] == k for r in rows)
        P(f"{str(k)[:34]:34s}" + "".join(f"{c:>12s}" for c in cells) + f"{n:6d} {n / len(rows):5.0%}")
    P(f"{'n':34s}" + "".join(f"{tot[c]:>12d}" for c in cols) + f"{len(rows):>12d}")


def q1(rows):
    P("=" * 100)
    P("Q1. THE NEXT ACTION after a cast with a surviving mob 0-150 px (gap) at the body-free moment")
    P("rows per stretch:", dict(Counter(r["spec"] for r in rows)))
    for who in ("JJ2", "Beeperz", "bot"):
        R = [r for r in rows if r["who"] == who]
        table(R, "cls", GAPS, "band", f"-- {who}: the class by gap band (count, share of the band's rows)")
        if who != "bot":
            for g in ("fit", "grade"):
                Rg = [r for r in R if r["group"] == g]
                P(f"   {g}: n {len(Rg)}; step away {sum(r['cls'] == 'step away then shoot back' for r in Rg)}; "
                  f"past {sum(r['cls'] == 'past then shoot back' for r in Rg)}")
        for cond, f in (("front (the cast's side)", lambda r: "front" if r["front_cast"] else "behind"),
                        ("moving at the cast", lambda r: "moving" if r["moving_cast"] else "still"),
                        ("facing at te (the next action's walk key can have turned it)", lambda r: "front" if r["front"] else "behind"),
                        ("target", lambda r: "target" if r["target"] else "not target"),
                        ("other side mob", lambda r: "other side" if r["other"] else "none"),
                        ("dead zone", lambda r: "dead" if r["dead"] else "shootable")):
            for r in R:
                r["_c"] = f(r)
            vals = sorted({r["_c"] for r in R})
            table(R, "cls", vals, "_c", f"-- {who}: the class by {cond}")
        if who == "bot":
            Rb = [r for r in R if r["spec"] == "bot_2b1b_2"]
            table(Rb, "cls", GAPS, "band", "-- bot, THE BASELINE utility_step2b1b_2 alone, by gap band")
        # the delay from the body free to the next action, per class
        P(f"\n-- {who}: the delay te -> next cast's first key (s), per class (n: min / p10 / p50 / p90 / max)")
        for c in sorted({r["cls"] for r in R}):
            P(f"   {c:32s} {pc([r['delay'] for r in R if r['cls'] == c])}")
        P(f"-- {who}: the next cast hit the focal mob (reaction), per class")
        for c in sorted({r["cls"] for r in R}):
            Rc = [r for r in R if r["cls"] == c and r.get("next_t") is not None]
            if Rc:
                P(f"   {c:32s} {sum(bool(r.get('next_hit_focal')) for r in Rc)} / {len(Rc)}")
    # separation
    P("\n-- SEPARATION of 'step away then shoot back' from the other next actions (AUC, larger of a / 1 - a; + = "
      "higher values -> step away)")
    feats = {"gap": lambda r: r["gap"], "|centre|": lambda r: abs(r["dc"]), "dead zone": lambda r: int(r["dead"]),
             "punch range": lambda r: int(r["punch"]), "front (cast side)": lambda r: int(r["front_cast"]),
             "moving at the cast": lambda r: int(r["moving_cast"]), "target": lambda r: int(r["target"]),
             "gap at the cast": lambda r: r["gap_cast"], "dead zone at the cast": lambda r: None if r["dead_cast"] is None else int(r["dead_cast"]),
             "other side mob": lambda r: int(r["other"]), "room behind": lambda r: r["room"],
             "closing px/s": lambda r: r["closing"], "cast was a jump": lambda r: int(r["kind"] in ("moving jump", "jump in place", "back", "turn in chord")),
             "cast moving jump": lambda r: int(r["kind"] == "moving jump"), "landed/air at te": lambda r: int(r["place"] != "stand"),
             "n near mobs": lambda r: r["n_near"], "cast reacted (focal)": lambda r: int(r["reacted_cast"]),
             "mob kind": lambda r: r["mkind"]}
    for who in ("JJ2", "Beeperz"):
        for lab, R in (("0-150", [r for r in rows if r["who"] == who]),
                       ("31-150", [r for r in rows if r["who"] == who and r["gap"] > 30])):
            pos = [r for r in R if r["cls"] == "step away then shoot back"]
            neg = [r for r in R if r["cls"] != "step away then shoot back"]
            P(f"   {who} {lab}: step away {len(pos)} / other {len(neg)}")
            out = []
            for k, f in feats.items():
                a = auc([f(r) for r in pos if f(r) is not None], [f(r) for r in neg if f(r) is not None])
                if a is not None:
                    out.append((max(a, 1 - a), "+" if a >= 0.5 else "-", k))
            for v, d, k in sorted(out, reverse=True):
                P(f"      {k:24s} {v:.3f} {d}")
            # shares by level for the yes / no conditions
            for k in ("front (cast side)", "target", "moving at the cast", "other side mob", "dead zone", "cast moving jump"):
                f = feats[k]
                s1 = [r for r in R if f(r) == 1]
                s0 = [r for r in R if f(r) == 0]
                a1 = sum(r["cls"] == "step away then shoot back" for r in s1)
                a0 = sum(r["cls"] == "step away then shoot back" for r in s0)
                P(f"      {k:24s} yes {a1}/{len(s1)}  no {a0}/{len(s0)}")


def q2(rows):
    P("\n" + "=" * 100)
    P("Q2. DEAD-ZONE ENTRIES (a surviving near mob enters the zone - no throw can hit it - while we stand)")
    P("rows per stretch:", dict(Counter(r["spec"] for r in rows)))
    for who in ("JJ2", "Beeperz", "bot"):
        for comb in (True, False):
            R = [r for r in rows if r["who"] == who and r["in_combat"] == comb]
            if not R:
                continue
            P(f"\n-- {who}, {'in combat (a cast in the 3 s before)' if comb else 'not in combat'}: n {len(R)}")
            P(f"   cause: {dict(Counter(r['cause'] for r in R))}")
            P(f"   the mob in front of our facing: {sum(r['front'] for r in R)} / {len(R)}; ended: {dict(Counter(r['ended'] for r in R))}")
            P(f"   time in the zone (s): {pc([r['dur'] for r in R])}")
            P(f"   the action that follows: {dict(Counter(r['act_cls'] for r in R).most_common())}")
            N = [r for r in R if r.get("next_delay") is not None]
            P(f"   the next cast: delay to its key-down {pc([r['next_delay'] for r in N])}")
            P(f"                  delay to its first key  {pc([r['next_delay_first_key'] for r in N])}")
            P(f"   kinds {dict(Counter(r['next_kind'] for r in N))}; at the entering mob {sum(r['next_at_mob'] for r in N)}")
            G = [r for r in N if r.get("next_gap") is not None]
            P(f"   the mob's gap at that cast {pc([r['next_gap'] for r in G])}; |centre| {pc([abs(r['next_dc']) for r in G])}")
            P(f"   still in the zone at that cast {sum(bool(r.get('next_dead')) for r in G)} / {len(G)}; "
              f"the mob reacted to it {sum(bool(r.get('next_reacted')) for r in N)} / {len(N)}; "
              f"hit on us within 2 s of the entry {sum(r['hit_on_us_2s'] > 0 for r in R)} / {len(R)}")
            if who == "bot":
                for sp in L.BOTS:
                    P(f"     {sp}: {sum(r['spec'] == sp for r in R)}")
    P("\n-- entries a minute (in combat), by stretch")
    return


def q3(rows, q1rows):
    P("\n" + "=" * 100)
    P("Q3. THE STEP AWAY and THE WALK / HOP PAST THEN TURN (anchored on the shot back: damage_spacing_q3.py)")
    P("events per stretch:")
    for sp in list(L.USER) + list(L.BOTS):
        c = Counter(r["cls"] for r in rows if r["spec"] == sp)
        P(f"   {sp:12s} {L.group(sp):5s} {dict(c)}")
    for who in ("JJ2", "Beeperz", "bot"):
        R = [r for r in rows if r["who"] == who]
        for cls in ("step away", "past"):
            Rc = [r for r in R if r["cls"] == cls]
            if not Rc:
                continue
            subs = [("all", Rc)]
            if cls == "past":
                subs += [("we walked past (us moved >= 10 px, standing at the crossing)",
                          [r for r in Rc if r["who_moved"] == "us" and r["place_at_cross"] == "stand"]),
                         ("we crossed in the air (hop / jump / drop)", [r for r in Rc if r["place_at_cross"] == "air"]),
                         ("the mob walked through us (its move larger)", [r for r in Rc if r["who_moved"] == "mob" and r["place_at_cross"] == "stand"]),
                         ("on a rope / unseen at the crossing", [r for r in Rc if r["place_at_cross"] not in ("stand", "air")])]
            for lab, S in subs:
                P(f"\n-- {who} {cls} [{lab}]: n {len(S)} (fit {sum(r['group'] == 'fit' for r in S)}, grade {sum(r['group'] == 'grade' for r in S)})")
                if not S:
                    continue
                M = [r for r in S if r.get("press")]
                P(f"   with a walk press found: {len(M)}; hop {sum(bool(r.get('hop')) for r in S)}")
                for k, lab2 in (("start_after_prev_cast", "start after the previous cast's key-down (s)"),
                                ("start_after_prev_free", "start after its body free (s)"),
                                ("hold", "the key held (s)"), ("walked", "px walked over the press"),
                                ("start_rel", "the mob's centre at the key-down (+ = on the shot's side)"),
                                ("start_gap", "its gap at the key-down"), ("up_rel", "centre at the key-up"),
                                ("up_gap", "gap at the key-up"), ("shot_rel", "centre at the shot back"),
                                ("shot_gap", "gap at the shot back"), ("room_move", "floor room ahead of the move"),
                                ("cross_before_shot", "crossing -> the shot's first key (s)"),
                                ("us_moved", "our move over the crossing's 0.4 s (px)"),
                                ("mob_moved", "the mob's move over it (px)")):
                    v = [r.get(k) for r in S if r.get(k) is not None]
                    if v:
                        P(f"   {lab2:58s} {pc(v)}")
                for k in ("hold", "walked", "up_gap", "up_rel"):
                    v = np.array([r[k] for r in M if r.get(k) is not None], float)
                    if len(v) >= 5:
                        q10, q50, q90 = np.percentile(np.abs(v), [10, 50, 90])
                        P(f"   spread of {k:8s}: (p90 - p10) / p50 = {(q90 - q10) / max(q50, 1e-6):.2f}  (|values|)")
                P(f"   turn for the shot back: {dict(Counter(r.get('turn') for r in M))}")
                P(f"   already going {sum(bool(r.get('already_going')) for r in M)} / {len(M)}; previous cast at this mob "
                  f"{sum(bool(r.get('prev_at_mob')) for r in M)} / {sum('prev_at_mob' in r for r in M)}")
                P(f"   shot back reacted {sum(bool(r.get('reacted')) for r in S if 'reacted' in r)} / {sum('reacted' in r for r in S)}; "
                  f"hits on us (key-down .. shot + 1.5 s) {sum((r.get('hits_on_us') or 0) > 0 for r in S)} / {len(S)}")
                P(f"   the shot back's kind {dict(Counter(r['kind'] for r in S))}")
    # list the outliers of the step away
    P("\n-- the user's step aways, longest holds / walks (outliers):")
    S = sorted([r for r in rows if r["cls"] == "step away" and r["who"] != "bot" and r.get("hold") is not None],
               key=lambda r: -r["hold"])
    for r in S[:6]:
        P(f"   {r['spec']:6s} {r['t']:9.2f} hold {r['hold']:.2f} walked {r.get('walked')} gap {r.get('start_gap')} -> {r.get('up_gap')}")


def q4(rows):
    P("\n" + "=" * 100)
    P("Q4. MOVING JUMP-SHOTS toward a surviving mob with gap < 150 px at the decision (jump key - 0.3 s)")
    P("rows per stretch:", dict(Counter(r["spec"] for r in rows)))
    for who in ("JJ2", "Beeperz", "bot"):
        for band in (("0-60", 0, 60), ("61-150", 60.01, 150), ("all", 0, 150)):
            R = [r for r in rows if r["who"] == who and band[1] <= r["gap_dec"] <= band[2] and r.get("land")]
            if not R:
                continue
            P(f"\n-- {who}, gap at the decision {band[0]}: n {len(R)}")
            P(f"   take-off: {dict(Counter(r['to'] for r in R))}; landing: {dict(Counter(r['land'] for r in R))}")
            for lab in ("before", "inside", "past"):
                v = [r["land_px"] for r in R if r["land"] == lab]
                if v and lab != "inside":
                    P(f"   landing {lab:6s} by px {pc(v)}")
            P(f"   gap at the decision {pc([r['gap_dec'] for r in R])}; at the jump key {pc([r['gap_key'] for r in R if r['gap_key'] is not None])}")
            P(f"   jump length px {pc([r['jump_len'] for r in R])}")
            for lab in ("before", "inside", "past"):
                S = [r for r in R if r["land"] == lab]
                if S:
                    P(f"   landing {lab:6s}: reacted {sum(r['reacted'] for r in S)} / {len(S)}; hit on us {sum(r['hit_on_us'] > 0 for r in S)}; "
                      f"in the dead zone at the decision {sum(r['dead_dec'] for r in S)}")
        if who == "bot":
            for sp in L.BOTS:
                R = [r for r in rows if r["spec"] == sp and r.get("land")]
                P(f"   {sp}: n {len(R)} landing {dict(Counter(r['land'] for r in R))}")


def q5(rows):
    P("\n" + "=" * 100)
    P("Q5. HOW CLOSE SURVIVING MOBS ARE: casts with a surviving near mob within 30 / 60 px gap at the key-down; frames")
    P(f"{'stretch':12s} {'grp':5s} {'min':>6s} {'casts':>6s} {'<=30':>11s} {'<=60':>11s} {'dead zone':>11s} | {'frames':>7s} {'<=30':>7s} {'<=60':>7s} {'dead':>7s}")
    agg = defaultdict(lambda: Counter())
    for r in rows:
        P(f"{r['spec']:12s} {r['group']:5s} {r['minutes']:6.1f} {r['casts_seen']:6d} {r['casts_30']:4d} {r['casts_30_share']:6.1%} "
          f"{r['casts_60']:4d} {r['casts_60_share']:6.1%} {r['casts_dead']:4d} {r['casts_dead_share']:6.1%} | {r['frames']:7d} "
          f"{r['frames_30_share']:7.2%} {r['frames_60_share']:7.2%} {r['frames_dead_share']:7.2%}")
        k = (r["who"], r["group"]) if r["who"] != "bot" else (r["spec"], "")
        for f in ("casts_seen", "casts_30", "casts_60", "casts_dead", "frames", "frames_30", "frames_60", "frames_dead"):
            agg[k][f] += r[f]
    P("together:")
    for k, a in agg.items():
        P(f"   {str(k):34s} casts {a['casts_seen']:5d}: <=30 {a['casts_30'] / a['casts_seen']:.1%}, <=60 {a['casts_60'] / a['casts_seen']:.1%}, "
          f"dead {a['casts_dead'] / a['casts_seen']:.1%}; frames <=30 {a['frames_30'] / a['frames']:.2%}, <=60 {a['frames_60'] / a['frames']:.2%}, dead {a['frames_dead'] / a['frames']:.2%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--q3", default="q3c.json")
    ap.add_argument("--name", default="tables.txt")
    a = ap.parse_args()
    d = L.OUT / a.tag
    out = d / a.name
    if out.exists():
        raise SystemExit(f"{out} exists")
    r1 = json.loads((d / "q1.json").read_text(encoding="utf-8"))["rows"]
    q1(r1)
    q2(json.loads((d / "q2.json").read_text(encoding="utf-8")))
    q3(json.loads((d / a.q3).read_text(encoding="utf-8")), r1)
    q4(json.loads((d / "q4.json").read_text(encoding="utf-8")))
    q5(json.loads((d / "q5.json").read_text(encoding="utf-8")))
    out.write_text("\n".join(LINES), encoding="utf-8")
    print("\n".join(LINES))
    print("->", out)


if __name__ == "__main__":
    main()
