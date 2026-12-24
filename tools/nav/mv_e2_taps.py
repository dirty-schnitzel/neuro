"""Movement plan, wave 2, measurement E2: which tap of a double-tapped jump key made the move?

    python tools/nav/mv_e2_taps.py REF K1 K2 K3 M3       # -> E2/taps.json
For every step off a floor by a jump key: the presses within 0.2 s of one another ending at mv_e_lib's (the last one). key -> air
(the middle of the last standing and the first air frame) of moves with ONE tap, against the first and the last tap of a chain.
"""
import collections
import json
import sys

import numpy as np

import mv_e2_lib as Z

if __name__ == "__main__":
    names = sys.argv[1:]
    E = Z.use(names)
    from amend_move_lib import q, qs
    res = {}
    for s in names:
        u = E.load(s)
        gap = np.diff(u.jd)
        by = collections.defaultdict(list)
        for x in u.steps:
            if x["jk"] is None or x["src"] < 0 or x["kind"] not in ("jump", "drop", "grab", "catch") or not u.ok[max(0, x["a"] - 1):x["a"] + 2].all():
                continue
            c = Z.chain(u, x["jk"])
            off = (u.T[x["a"]] + u.T[x["a"] + 1]) / 2
            k = "drop" if x["down"] else "jump"
            if len(c) == 1:
                by[k, "one tap"].append(off - c[0])
            else:
                by[k, "chain, first"].append(off - c[0])
                by[k, "chain, last"].append(off - c[-1])
        print(f"{s}: jump presses {len(u.jd)}, followed by another within 0.2 s {np.mean(gap < .2):.3f}; down held "
              f"{np.mean([u.held(a, 'down') for a, b in zip(u.jd, gap) if b < .2] or [0]):.2f} of those")
        for k, v in sorted(by.items()):
            print("    ", k, qs(q(v)))
            res[f"{s} {k}"] = q(v)
    (Z.OUT / "taps.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
