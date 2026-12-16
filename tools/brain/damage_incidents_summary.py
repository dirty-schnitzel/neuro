"""The tables of damage_incidents.py (its docstring has every definition): reads
F:\\dev\\maple-corpus\\work\\utility-plan\\damage\\incidents\\<run>\\incidents.json of each run and prints one line a
hit, the counts per run (who closed the gap, the verdicts), the close episodes by who closed (with their durations'
spread) and the dead-zone stretches (began / ended / the step away's seconds). Writes summary.txt beside the runs.

    python tools/brain/damage_incidents_summary.py [RUN ...]
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

OUT = Path(r"F:\dev\maple-corpus\work\utility-plan\damage\incidents")
DEFAULT = ("utility_step2b1b_2", "utility_step2b1b", "utility_step2b1")


def q3(v):
    v = [x for x in v if x is not None]
    if not v:
        return "n 0"
    return f"n {len(v)} min {min(v):.2f} med {float(np.median(v)):.2f} max {max(v):.2f}"


def tags(verdict):
    t = []
    for v in verdict:
        head = v.split(":")[0]
        if head in ("NO-HOP", "STEP-AWAY", "SHOT"):
            t.append(head)
    return "+".join(t) or "none"


def main():
    runs = sys.argv[1:] or list(DEFAULT)
    L = []
    for r in runs:
        d = json.loads((OUT / r / "incidents.json").read_text(encoding="utf-8"))
        hits, close, dz = d["hits"], d["close"], d["deadzone"]
        L.append(f"\n===== {r}: hits {len(hits)}")
        for h in hits:
            if h.get("toucher") is None:
                L.append(f"  {h['t']:7.2f} HP {h['hp'][0]}->{h['hp'][1]}  NO TOUCHER within 40 px (min gap {h.get('min_gap')})")
                continue
            cl = h["closing"]
            L.append(f"  {h['t']:7.2f} HP -{h['hp'][0] - h['hp'][1]:<3} {h['kind']:<10} id {h['toucher']:<3} us {h['us'][2]:<5} "
                     f"dx {h['dx']:+5.0f} {h['surface']:<5} seen {h['seen_1s']:<5} closed {cl.get('who'):<6} "
                     f"passed {str(cl.get('passed')):<5} target {str(h['target_in_window']):<5} left {h['casts_left_after']} "
                     f"-> {tags(h['verdict'])}")
        hh = [h for h in hits if h.get("toucher") is not None]
        L.append(f"  who closed: {dict(Counter(h['closing'].get('who') for h in hh))}; no toucher "
                 f"{sum(1 for h in hits if h.get('toucher') is None)}")
        L.append(f"  verdicts: {dict(Counter(tags(h['verdict']) for h in hh))}")
        L.append(f"  avoidable by not hopping {sum('NO-HOP' in tags(h['verdict']) for h in hh)}, by stepping away "
                 f"{sum('STEP-AWAY' in tags(h['verdict']) for h in hh)}, by a killing shot "
                 f"{sum('SHOT' in tags(h['verdict']) for h in hh)}, by none {sum(tags(h['verdict']) == 'none' for h in hh)}")
        L.append(f"  surface {dict(Counter(h['surface'] for h in hh))}; our place {dict(Counter(h['us'][2] for h in hh))}; "
                 f"kinds {dict(Counter(h['kind'] for h in hh))}; target {dict(Counter(h['target_in_window'] for h in hh))}")
        L.append(f"  close episodes (no hit) {len(close)}: who {dict(Counter(c['who'] for c in close))}")
        for w in sorted(set(c["who"] for c in close)):
            cc = [c for c in close if c["who"] == w]
            L.append(f"     {w:<6} {len(cc):3}  durations {q3([c['dur'] for c in cc])}  passed {sum(bool(c['passed']) for c in cc)}"
                     f"  slope {sum(c['surface'] == 'slope' for c in cc)}  died within 1 s after {sum(c['dying_in_1s'] for c in cc)}")
        L.append(f"     (episodes >= 0.2 s: {len([c for c in close if c['dur'] >= 0.2])}, who "
                 f"{dict(Counter(c['who'] for c in close if c['dur'] >= 0.2))})")
        L.append(f"  dead-zone stretches {len(dz)}, {sum(z['dur'] for z in dz):.1f} s, durations {q3([z['dur'] for z in dz])}")
        L.append(f"     began {dict(Counter(z['began'] for z in dz))}")
        geo = [z for z in dz if z["rule_shot_ticks"] == 0]
        L.append(f"     GEOMETRIC (the band's rule offers no shot at that mob on any tick of it): {len(geo)}, "
                 f"{sum(z['dur'] for z in geo):.1f} s; others (a shot by the rule on some ticks, the brain waited): "
                 f"{len(dz) - len(geo)}, {sum(z['dur'] for z in dz if z['rule_shot_ticks']):.1f} s")
        L.append(f"     ended {dict(Counter(z['ended'].split(' (')[0].split(':')[0] for z in dz))}")
        L.append(f"     kinds {dict(Counter(z['kind'] for z in dz))}; surface {dict(Counter(z['surface'] for z in dz))}")
        L.append(f"     step away: time {q3([z['step']['t'] for z in dz if z['step']])}; walk px "
                 f"{q3([z['step']['walk_px'] for z in dz if z['step']])}; what happened (to the next attack key) "
                 f"{q3([z['happened_s'] for z in dz])}; saved {q3([z['saved_s'] for z in dz])}; no position "
                 f"{sum(1 for z in dz if not z['step'])}")
    text = "\n".join(L)
    (OUT / "summary.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
