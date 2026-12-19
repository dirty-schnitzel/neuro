"""The damage plan's offset measurement, follow-up splits read from the stored outputs of damage_offset.py (cases_T.pkl)
and damage_offset_bot.py (bot_T.pkl). Reads only; no GPU.

    python tools/brain/damage_offset_more.py --cases v2 --bot v3 [--tag T] [--force]   -> OUT/more_T.txt

  EARLY / LATE WINDOW   a held window (damage_offset.windows) that starts before 0.30 s = early (the rise); one that
                        starts at 0.30 s or later = late (coming back down near the floor before the landing).
  TOO LATE / TOO EARLY  a cast whose own offset is not held while some offset is: its offset lies after (before) the
                        nearest held window.
Everything else: damage_offset.py's docstring.
"""
import argparse
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_offset as D  # noqa: E402

CLASSES = ("close low (centre < 130, on our floor)", "far on our floor (centre >= 130)",
           "above (feet >= 40 px over our floor)", "other (below our floor, or 15-40 px above)")


def early_late(ws):
    return any(a < 0.30 for a, b in ws), any(a >= 0.30 for a, b in ws)


def side(c):
    ws = c["windows"] if "windows" in c else D.windows(c)
    if not ws:
        return "no window"
    w = min(ws, key=lambda w: 0 if w[0] <= c["off"] <= w[1] else min(abs(c["off"] - w[0]), abs(c["off"] - w[1])))
    if w[0] <= c["off"] <= w[1] + D.STEP:
        return "inside"
    return "too late" if c["off"] > w[1] else "too early"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="v2")
    ap.add_argument("--bot", default="v3")
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    with open(D.OUT / f"cases_{a.cases}.pkl", "rb") as fh:
        res = pickle.load(fh)
    with open(D.OUT / f"bot_{a.bot}.pkl", "rb") as fh:
        bot = pickle.load(fh)
    L = []
    P = L.append
    cs = [c for c in res["cases"] if "sweep" in c]
    P(f"damage_offset_more.py: cases_{a.cases}, bot_{a.bot}")
    P("\n=== the user's casts with a known target: early / late held windows, and where the own offset lies")
    for oc in ("hit", "over"):
        for cl in CLASSES:
            for ch in ("JenkinsJob2", "Beeperz"):
                sub = [c for c in cs if c["target"]["outcome"] == oc and D.cls(c) == cl and c["char"] == ch]
                if not sub:
                    continue
                el = Counter(early_late(D.windows(c)) for c in sub)
                sd = Counter(side(c) for c in sub)
                P(f"  [{oc}] {cl} {ch}: n {len(sub)}; (early window, late window): {dict(el)}; own offset: {dict(sd)}")
    P("\n=== the user's hits, close low, by our movement: the early window's end (s)")
    for ch in ("JenkinsJob2", "Beeperz"):
        for kd in ("in place", "moving", "backward", "start"):
            sub = [c for c in cs if c["target"]["outcome"] == "hit" and D.cls(c) == CLASSES[0] and c["char"] == ch
                   and c["kind"] == kd]
            ends = [max(b for a_, b in D.windows(c) if a_ < 0.30) for c in sub if early_late(D.windows(c))[0]]
            if sub:
                P(f"  {ch:12s} {kd:9s} n {len(sub):3d}  window end {D.fq(D.q(ends))}  own off "
                  f"{D.fq(D.q([c['off'] for c in sub]))}")
    P("\n=== the user's hits, close low: the early window's end against the target's centre (d_c, px at the jump key)")
    sub = [c for c in cs if c["target"]["outcome"] == "hit" and D.cls(c) == CLASSES[0] and early_late(D.windows(c))[0]]
    for lo, hi in ((-99, 0), (0, 40), (40, 65), (65, 90), (90, 110), (110, 130)):
        s2 = [c for c in sub if lo <= c["d_c"] < hi]
        ends = [max(b for a_, b in D.windows(c) if a_ < 0.30) for c in s2]
        P(f"  d_c {lo:4d}..{hi:4d}: window end {D.fq(D.q(ends))}; own off {D.fq(D.q([c['off'] for c in s2]))}")
    P("\n=== the bot's jump-shots at a live target that got no reaction, by run group and class")
    groups = {"utility_step2b1 (presumed targets)": lambda r: r["run"] == "utility_step2b1",
              "utility_step2b1b + _2 (logged targets)": lambda r: r["run"] != "utility_step2b1"}
    for gname, gf in groups.items():
        dry = [r for r in bot if gf(r) and r["reacted"] is False and r["alive"]]
        P(f"  --- {gname}: n {len(dry)}")
        for cl in CLASSES + ("ALL",):
            sub = [r for r in dry if cl == "ALL" or D.cls(r) == cl]
            if not sub:
                continue
            sd = Counter(side(r) for r in sub)
            P(f"    {cl}: n {len(sub)}; own held {sum(r['own_held'] for r in sub)}; pool median {sum(r['median_held'] for r in sub)}; "
              f"random {sum(r['pool_share'] for r in sub):.1f}; some pool offset {sum(r['pool_any'] for r in sub)}; any "
              f"offset {sum(bool(r['windows']) for r in sub)}; own offset {dict(sd)}")
            fix = [r for r in sub if not r["own_held"] and r["pool_any"]]
            if fix:
                his = [r["pool_held_offsets"]["max"] for r in fix]
                los = [r["pool_held_offsets"]["min"] for r in fix]
                P(f"      fixable by a pool offset (n {len(fix)}): the held pool offsets' lowest {D.fq(D.q(los))}")
                P(f"      {'':34s} highest {D.fq(D.q(his))}")
                P(f"      {'':34s} the bot's own {D.fq(D.q([r['off'] for r in fix]))}")
        nowin = [r for r in dry if not r["windows"]]
        P(f"    no offset at all holds: n {len(nowin)}; the target's centre d_c {D.fq(D.q([r['d_c'] for r in nowin]))}; "
          f"v {D.fq(D.q([r['v'] for r in nowin]))}")
    P("\n=== the bot's offsets (all jump-shots with a target) against the user's pool at 0.75")
    for gname, gf in groups.items():
        for kd in ("in place", "moving", "backward"):
            sub = [r for r in bot if gf(r) and r["kind"] == kd]
            if sub:
                P(f"  {gname} {kd:9s} off {D.fq(D.q([r['off'] for r in sub]))}")
    p = D.OUT / f"more_{a.tag}.txt"
    if p.exists() and not a.force:
        raise SystemExit(f"{p} exists (--force)")
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
