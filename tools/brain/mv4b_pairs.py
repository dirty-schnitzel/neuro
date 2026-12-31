"""PLAN-movement MV-4b: TWO CHECKOUTS' BRAINS IN THE NEW SIMULATOR (PLAN-simulator), seed by seed: `neuro sim compare` compares two settings of one checkout, this two finished
`neuro sim run`s of two.

    python tools/brain/mv4b_pairs.py mv4b_swamp_simA mv4b_swamp_simB [...]      each later one against the first: the means, the difference with its 95 % interval, * where it leaves out 0

NAME = a folder of <corpus>/work/sim (its runs.jsonl). How a side is made, no branch touched: `git merge-tree --write-tree sim-build COMMIT` gives a tree, `git archive TREE | tar x -C DIR`,
a junction DIR/assets/scene to the main folder's (removed with rmdir before DIR is deleted); then in DIR, with a file {"map": 10003111, "character": {"profile": "Beeperz"},
"player": {"name": "brain"}, "seconds": 600} (Line 1 <Area 1>: 10003061):  python -m neuro sim run FILE --seeds 40 --workers 2 --name NAME   (about 20 s a run)
MV-4b's sides: A fae8aa5a (before), B 4697f881 (the live hunt's), B3 and B4 = B with touch_ahead_s and rope_wait_px 0, C c3114ff5 (the longest wait x 1.5)."""
import json, sys, numpy as np
from math import sqrt
L = {x: {r['seed']: r for r in map(json.loads, open(f'F:/dev/maple-corpus/work/sim/{x}/runs.jsonl')) if not r['error']} for x in sys.argv[1:]}
base = sys.argv[1]
for x in sys.argv[2:]:
    S = sorted(set(L[base]) & set(L[x])); print(f'== {x} against {base}: {len(S)} pairs of {L[x][S[0]]["seconds"]:.0f} s; stops {[r["stop"] for r in L[x].values() if r["stop"]]}, died {sum(r["died"] is not None for r in L[x].values())}')
    def row(name, f):
        a, b = (np.array([f(L[q][s]) for s in S], float) for q in (base, x)); ok = ~(np.isnan(a) | np.isnan(b)); a, b = a[ok], b[ok]; d = b - a
        if not len(d) or not d.std(): return
        h = 2.02 * d.std(ddof=1) / sqrt(len(d)); print(f'  {name:44s} {a.mean():10,.2f} -> {b.mean():10,.2f}   {d.mean():+9,.2f} [{d.mean()-h:+,.2f}, {d.mean()+h:+,.2f}]  {100*d.mean()/a.mean() if a.mean() else 0:+.1f} %{"   *" if abs(d.mean()) > h else ""}')
    for k in L[base][S[0]]['figures']: row(k, lambda r: np.nan if r['figures'][k] is None else r['figures'][k])
    for k in ('kills an hour, by kind', 'kills an hour, by floor'):
        for q in L[base][S[0]]['by'][k]: row(f'{k[:5]}: {q}', lambda r: r['by'][k].get(q, 0) or 0)
