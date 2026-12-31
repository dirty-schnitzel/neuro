"""PLAN-card-hunt C1: a map's card kit built with the new `fit.unique_pairs` and with the old np.unique(axis=0) - every
CardVoter's tables (uk, start, count, off; the fit's and the drop pass') must be equal. Each build timed too.

    python tools/card_hunt/sort_equal.py [MAP] [--parity 0|1] [--character Neuralz]
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[2]))


def old_unique_pairs(k, o):
    ko = np.unique(np.stack([k, o], 1), axis=0)
    return ko[:, 0], ko[:, 1]


def _np(x):
    return np.zeros(0, np.int64) if x is None else x.cpu().numpy()


def build(map_id, parity, unique):
    from neuro.card import fit
    from neuro.card.live import Maps
    from neuro.config import Config
    made = []
    init = fit.CardVoter.__init__

    def keep(self, *a, **k):
        init(self, *a, **k)
        made.append(self)
    fit.CardVoter.__init__, fit.unique_pairs = keep, unique
    try:
        t = time.perf_counter()
        per, why = Maps(Config(), lambda s: None).perceiver(map_id, parity)
        took = time.perf_counter() - t
    finally:
        fit.CardVoter.__init__ = init
    assert per is not None, why
    return [{n: _np(getattr(v, n, None)) for n in ("uk", "start", "count", "off")} for v in made], took


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("map", type=int, nargs="?", default=10001011)
    ap.add_argument("--parity", type=int, default=0)
    ap.add_argument("--character", default="Neuralz")
    a = ap.parse_args()
    from neuro.card import fit
    from neuro.profile import set_active
    set_active(a.character)
    new, t_new = build(a.map, a.parity, fit.unique_pairs)
    old, t_old = build(a.map, a.parity, old_unique_pairs)
    print(f"map {a.map} parity {a.parity}: {len(new)} voters (new) / {len(old)} (old); the build {t_new:.2f} s new, "
          f"{t_old:.2f} s old (the old one second: some of its loading is cached)")
    same = len(new) == len(old)
    for i, (x, y) in enumerate(zip(new, old)):
        eq = {n: x[n].shape == y[n].shape and bool((x[n] == y[n]).all()) for n in x}
        print(f"  voter {i}: entries {len(x['off'])}, keys {len(x['uk'])}: " + ", ".join(f"{n} {'equal' if v else 'DIFFER'}"
                                                                                     for n, v in eq.items()))
        same &= all(eq.values())
    print("ALL EQUAL" if same else "NOT EQUAL")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
