"""Movement plan, B2, question 3: the first wave's census of the mobs alive on the whole map (mv_b_alive.census), a
5-minute block: mean and standard deviation.   python tools/brain/mv_b2_census.py K1 K2 REF   -> B2/census.json
"""
import numpy as np

import mv_b2_lib as L

NAMES = L.args()
import mv_b_data as B  # noqa: E402
from mv_b_alive import census  # noqa: E402

for n in NAMES:
    d = B.load(n)
    S = census(d)[1]
    t = d["T"][np.arange(0, len(d["T"]), 30)]
    r = dict(all=[round(float(S.mean()), 1), round(float(S.std()), 1)], blocks=[(int(a), round(float(S[(t >= a) & (t < a + 300)].mean()), 1), round(float(S[(t >= a) & (t < a + 300)].std()), 1)) for a in range(0, int(t[-1]) - 30, 300)])
    print(n, r)
    L.save("census", n, r)
