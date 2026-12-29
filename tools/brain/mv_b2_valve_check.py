"""Movement plan, B2: the one-way seams foretold by mv_b2_valves.py tested on any capture whose view held them: every track
that passes the seam's x (25 px clear on both sides, within 60 px of its height), each way, and turns within 60 px of it.

    python tools/brain/mv_b2_valve_check.py K4 M1 M2 K3      -> B2/valve_check.json
"""
import numpy as np

import mv_b2_lib as L

NAMES = L.args(("K4", "M1", "M2", "K3"))
import mv_b_data as B  # noqa: E402
from mv_b2_valves import valves  # noqa: E402

for n in NAMES:
    d, r = B.load(n), []
    for v in valves(d["map"], every=True):
        c = dict(left_to_right=0, right_to_left=0, turned_on_the_left=0, turned_on_the_right=0, tracks_near=0)
        for i, (f, x, y, s, st) in d["tr"].items():
            if i not in d["births"]:
                continue
            k = s & (st != 1) & (np.abs(y - v["y"]) < 60) & (np.abs(x - v["x"]) < 300)
            x = x[k][::3]
            if len(x) < 2:
                continue
            c["tracks_near"] += 1
            z = np.where(x < v["x"] - 25, -1, np.where(x > v["x"] + 25, 1, 0))
            z = z[z != 0]
            c["left_to_right"] += int(((z[:-1] == -1) & (z[1:] == 1)).sum())
            c["right_to_left"] += int(((z[:-1] == 1) & (z[1:] == -1)).sum())
            e = np.where(np.abs(x - v["x"]) <= 60, 0, np.where(x < v["x"], -1, 1))
            q = np.nonzero(np.diff(e))[0]
            for a, b in zip(q, q[1:]):
                if e[a + 1] == 0 and e[a] == e[b + 1]:
                    c["turned_on_the_left" if e[a] == -1 else "turned_on_the_right"] += 1
        r.append(dict(x=v["x"], y=v["y"], open_way=v["way"], dead_end=v["dead_end"], **c))
        print(n, r[-1])
    L.save("valve_check", n, r)
