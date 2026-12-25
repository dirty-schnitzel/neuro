"""MEASUREMENT A, beside the table: the runs that collapsed, and the table without them.

    python tools/sim/a_collapse.py look CELL VARIANT SEED     where the kills stop in one run: the longest gap, where we were, the brain's state and lines
    python tools/sim/a_collapse.py table                      -> a/table_without_collapsed.json: a_sens.py's interval with every run under 0.78 x the cell's mean left out"""
import json
import sys
import traceback
from collections import Counter

import numpy as np

import a_sens as S


def look(cell, name, seed):
    pos = []

    class L(S.Sens):
        def tick(self):
            ok = super().tick()
            g = self.brain.log.get("goals") or {}
            pos.append((self.wt, round(self.body.x), round(self.body.y), self.sim.b.state, self.brain.log.get("fg"), g.get("combat", {}).get("terms", {}).get("state"),
                        self.brain.situation.place, bool(self.brain.situation.seen)))
            return ok
    keep, S.Sens = S.Sens, L
    try:
        f = S.build(cell, name, seed, cls=type("Q", (L,), {"__init__": lambda self, *a, **k: L.__init__(self, *a, v=S.V[name][1], **k)}))
    except Exception:
        traceback.print_exc()
        print("last", pos[-1])
        return
    finally:
        S.Sens = keep
    t = [0.0] + [x for x, _ in f.exp_steps] + [f.seconds]
    k = int(np.argmax(np.diff(t)))
    a, b = t[k], t[k + 1]
    w = [p for p in pos if a <= p[0] <= b]
    print(f"{cell} {name} {seed}: kills {f.kills}; the longest time with no kill {a:.1f}-{b:.1f} s; the five longest {sorted(np.diff(t).round(1).tolist())[-5:]}")
    print(" body", Counter(p[3] for p in w), "believed", Counter((p[6], p[7]) for p in w), "goal", Counter((p[4], p[5]) for p in w).most_common(5))
    print(" x", min(p[1] for p in w), max(p[1] for p in w), "y", min(p[2] for p in w), max(p[2] for p in w))
    print(" lines", [x for x in f.lines if a <= x[0] <= b][:6], "...", [x for x in f.lines if a <= x[0] <= b][-3:])
    print(" keys", Counter(e["role"] for e in f.sent if a <= e["t"] <= b and e["down"]))


if __name__ == "__main__":
    S.idle()
    if sys.argv[1] == "look":
        look(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    else:
        R = S.read()
        m = {c: np.mean([r["exp_h"] for r in R if r["cell"] == c and r["variant"] == "base"]) for c in S.ALL}
        S.read = lambda: [r for r in R if r["variant"] == "star: at release" or r["exp_h"] >= 0.78 * m[r["cell"]]]
        keep = (S.OUT / "table.json").read_text(encoding="utf-8")
        S.table()
        (S.OUT / "table_without_collapsed.json").write_text((S.OUT / "table.json").read_text(encoding="utf-8"), encoding="utf-8")
        (S.OUT / "table.json").write_text(keep, encoding="utf-8")
