"""The hits' tables (questions 1, 2, 5 of the threat measurement) pooled from threat_hits.py's hits.json and
threat_casts.py's casts.json: by character and group (fitted / graded / BK / the bot's runs). Printed only.

    python tools/brain/threat_summary.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import threat_lib as tl  # noqa: E402


def main():
    rows = json.loads((tl.OUT / "hits.json").read_text(encoding="utf-8"))
    casts = json.loads((tl.OUT / "casts.json").read_text(encoding="utf-8"))
    groups = {}
    for r in rows:
        who = "JenkinsJob2" if "JenkinsJob2" in r["who"] else r["who"]
        g = r["spec"] if r["group"] == "bot" else f"{who}/{r['group']}"
        groups.setdefault(g, []).append(r)
    print("Q1 pooled: minutes, casts, kills, hits; a minute, per 100 casts, per kill; the share a hit p10/p50/p90 (min-max)")
    for g, rs in groups.items():
        m = sum(r["minutes"] for r in rs)
        c = sum(r["casts"] for r in rs)
        k = sum(r["kills_exp_steps"] for r in rs)
        h = sum(r["hits"] for r in rs)
        sh = [x["share"] for r in rs for x in r["ctx"]]
        s = tl.q(sh)
        print(f"  {g:18} {m:6.1f} min {c:5} casts {k:5} kills {h:3} hits: {h / m:.3f} /min, {100 * h / max(c, 1):.2f} "
              f"/100 casts, {h / max(k, 1):.3f} /kill; share {s}")
        print(f"      skill costs left out: {[x for r in rs for x in r['skill_costs']]}; misreads: "
              f"{[x for r in rs for x in r['misreads']]}")
    print("\nQ2 pooled (each hit's context)")
    for g, rs in groups.items():
        cs = [c for r in rs for c in r["ctx"]]
        if not cs:
            continue
        tc = [c for c in cs if c.get("toucher")]
        cnt = lambda f: dict(Counter(f(c) for c in tc))      # noqa: E731
        print(f"  {g}: hits {len(cs)}, toucher found {len(tc)}")
        print(f"     toucher kind {cnt(lambda c: c['toucher']['name'])}; gap at touch {tl.q([c['toucher']['gap'] for c in tc])}")
        print(f"     side {cnt(lambda c: c['side'])}; place {cnt(lambda c: c['place'])}")
        print(f"     was the last cast's target (<=3 s) {cnt(lambda c: c['was_target_last_3s'])}; shot at before "
              f"{cnt(lambda c: c['shot_at_before'])}")
        print(f"     last key's role {cnt(lambda c: (c['last_key'] or {}).get('role'))}; its dt {tl.q([(c['last_key'] or {}).get('dt') for c in tc])}")
        print(f"     last cast's kind {cnt(lambda c: (c['last_cast'] or {}).get('kind'))}; its dt {tl.q([(c['last_cast'] or {}).get('dt') for c in tc])}")
        print(f"     gap 1 s before {tl.q([c['gap_1s_before'] for c in tc])}; the mob's own speed toward us over 1 s "
              f"{tl.q([c['mob_speed_toward_1s'] for c in tc])}; ours toward it {tl.q([c['our_speed_toward_1s'] for c in tc])}")
        print(f"     knockback px away in 0.6 s {tl.q([c['knock_px_away'] for c in tc])}; >= 20 px: "
              f"{sum((c['knock_px_away'] or 0) >= 20 for c in tc)}; in the air after {sum(bool(c['air_after']) for c in tc)}")
        # Q5
        nk = Counter((c["next_cast"] or {}).get("kind", "no cast in 2 s") for c in tc)
        ns = Counter((c["next_cast"] or {}).get("side", "-") for c in tc)
        fw = Counter((c["first_walk_next_2s"] or {}).get("dir", "no walk") for c in tc)
        print(f"  Q5 {g}: next cast within 2 s {dict(nk)}; its side to the toucher {dict(ns)}; its delay "
              f"{tl.q([(c['next_cast'] or {}).get('dt') for c in tc])}; first walk key {dict(fw)}; first walk's delay "
              f"{tl.q([(c['first_walk_next_2s'] or {}).get('dt') for c in tc])}")
        kinds = Counter()
        for r in rs:
            kinds.update(r["kinds"])
        n = sum(kinds.values())
        print(f"     the ordinary kinds of the same stretches: " + ", ".join(f"{k} {v / n:.2f}" for k, v in kinds.most_common()))
    print("\nQ3 beside: casts followed by a hit within 1.5 s, by the nearest surviving mob's gap band")
    for who in ("JenkinsJob2", "Beeperz"):
        rs = [c for c in casts if c["who"] == who and c["seen"] and c["group"] != "BK"]
        for lo, hi in ((0, 30), (30, 60), (60, 100), (100, 150), (150, 1e9)):
            sub = [c for c in rs if c["near_gap"] is not None and lo <= c["near_gap"] < hi]
            print(f"  {who:12} gap {lo}-{hi if hi < 1e9 else '+'}: {sum(c['hit_within_1.5s'] for c in sub)} of {len(sub)}")


if __name__ == "__main__":
    main()
