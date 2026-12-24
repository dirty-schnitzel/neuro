"""2b-2 offline, item `approach`: two arena_gate.py runs' arena.json side by side, a character's seeds together.

    python tools/brain/b2_approach_arena.py BEFORE.json AFTER.json   -> the table printed

Per character (all seeds): touches a kill (touches / kills), early jump keys, falls, stuck, the rhythm's apart (median /
max over runs), casts at nothing (all / the worst seed), casts a kill (casts / kills), the approaches (n, their walks'
seconds), runs meeting every row.
"""
import json
import statistics as stt
import sys
from collections import Counter, defaultdict


def table(path):
    d = json.load(open(path, encoding="utf-8"))
    by = defaultdict(list)
    for k, r in d.items():
        if isinstance(r, dict) and "touches" in r:
            by[k.rsplit(" seed ", 1)[0]].append(r)
    out = {}
    for who, rs in by.items():
        kills = sum(r["kills"] for r in rs)
        casts = sum(r["casts"] for r in rs)
        out[who] = dict(
            runs=len(rs), met=sum(bool(r["met"]) for r in rs), touches=sum(r["touches"] for r in rs), kills=kills,
            early=sum(r["jumps"]["early"] for r in rs), falls=sum(r["falls"] for r in rs), stuck=sum(r["stuck"] for r in rs),
            rhythm=(stt.median(r["rhythm"]["all"]["apart"] for r in rs), max(r["rhythm"]["all"]["apart"] for r in rs)),
            casts=casts, air=sum(r["air"]["n"] for r in rs), air_worst=max(r["air"]["share"] for r in rs),
            approaches=sum(r["approach"]["approaches"] for r in rs), ap_s=sum(r["approach"]["seconds"] for r in rs),
            dead=max(r["dead"]["longest"] for r in rs), kinds=sum((Counter(r["kinds"]) for r in rs), Counter()))
    return out


def main(a, b):
    A, B = table(a), table(b)
    for who in A:
        for lab, x in (("before", A[who]), ("after ", B.get(who))):
            if x is None:
                continue
            k = x["kinds"]
            print(f"{who:16} {lab} touches {x['touches']}/{x['kills']} = {x['touches'] / x['kills']:.3f}; casts a kill "
                  f"{x['casts'] / x['kills']:.3f}; early {x['early']}; falls {x['falls']}; stuck {x['stuck']}; rhythm apart median "
                  f"{x['rhythm'][0]:.4f} max {x['rhythm'][1]:.4f}; at nothing {x['air']}/{x['casts']} = {x['air'] / x['casts']:.4f} "
                  f"(worst seed {x['air_worst']:.3f}); dead longest {x['dead']}; approaches {x['approaches']} ({x['ap_s']:.0f} s); "
                  f"moving {k.get('moving jump-shot', 0)}, in place {k.get('jump-shot in place', 0)}, ground {k.get('ground shot', 0)}; "
                  f"met {x['met']}/{x['runs']}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
