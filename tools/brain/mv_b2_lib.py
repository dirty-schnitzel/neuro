"""Movement plan, wave 2, measurement B2: the shared loading of the mv_b2_* scripts. Any capture by its short name: REF R2
R3 M1 M2 (the first wave's) or K1 K2 K3 K4 (the card's, through mv_i0_card's adapter; K3 / K4 only when the planner says
their caches are ready). Import this BEFORE any other mv_b_* module (they bind mv_b_data.load at import).

    names = args()                 the capture names of the command line (default K1 K2)
    d, R, view, rows = tab("K1")   mv_b_rounds.table (d also gets d["R0"], d["kills"], d["other"])
    d["kills"]                     our kills: the EXP steps, (t, how many: the step / the map's EXP a kill, at least 1)
    d["other"]                     deaths on screen with no EXP step within -0.9..+0.2 s of the first die pose (the brief, item 6)
    save("name", obj)              -> B2/name.json, merged by capture
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
L_ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import mv_i0_card as I  # noqa: E402

FIRST = ("REF", "R2", "R3", "M1", "M2")
OUT2 = Path(r"F:\dev\maple-corpus\work\movement-plan\B2")
OUT2.mkdir(parents=True, exist_ok=True)


def args(default=("K1", "K2")):
    n = [a for a in sys.argv[1:] if a in FIRST or a in I.CARD] or list(default)
    I.register(*[a for a in n if a in I.CARD])
    I.steps5()
    return n


def exp_kills(d):
    """[(t, count)] of the EXP steps; the count = the step over the commonest step's size, never under 1 when it is
    at least 0.6 of the smallest full kill (smaller steps = shared kills: count 1, flagged by their size)."""
    c = Counter(e[1] for e in d["exp"] if e[1] and e[1] > 0)
    full = [v for v, n in c.items() if n >= 0.05 * sum(c.values())]
    one = min(full)
    out = []
    for t, dv, *_ in d["exp"]:
        if dv and dv > 0:
            out.append((t, max(1, int(round(dv / one))) if len(full) == 1 else 1))
    return out


def tab(n):
    from mv_b_rounds import table
    d, R, view, rows = table(n)
    d["R0"] = R
    d["kills"] = exp_kills(d)
    te = np.array([k[0] for k in d["kills"]])
    d["other"] = [x for x in d["deaths"] if not ((te - x["t"] >= -0.9) & (te - x["t"] <= 0.2)).any()]
    return d, R, view, rows


def pc(v, q=(0, 10, 50, 90, 100)):
    v = np.asarray(v, float)
    return [round(float(x), 2) for x in np.percentile(v, q)] if len(v) else None


def save(name, cap, obj):
    f = OUT2 / f"{name}.json"
    a = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    a[cap] = obj
    f.write_text(json.dumps(a, indent=1, default=float), encoding="utf-8")
