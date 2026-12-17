"""PLAN-utility step 2a f, a PROTOTYPE for the user's decision (nothing in neuro/ changes): the backward jump-shot's
box keeps only the mobs whose body ALSO reaches in front of where we stand at the decision (`x_cast`, the box's own
near end there), not only after the hop - so a mob behind us that the hop carries us onto is no target. Runs
replay_combat.py's `grade` with that rule patched into the Situation.

    python tools/brain/back_proto_front.py --out DIR

SINCE PLAN-damage D-2 (2026-12-17) the jump-shots have no box in the Situation (Combat's `aims`): run this from a copy of
commit 0bf444a.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import replay_combat as rc  # noqa: E402
from neuro.brain.utility import situation  # noqa: E402

_of = situation.Look.of


def of(self, *a, **kw):
    s = _of(self, *a, **kw)
    if s.f is not None and s.f.box is not None and s.x_cast is not None and len(s.mob_id):
        lo = s.f.box[0]
        for side in (-1, 1):
            i = s.box_back[side]
            if len(i):
                s.box_back[side] = i[(s.mob_x[i] - s.x_cast) * side >= lo - s.mob_half[i]]
    return s


situation.Look.of = of
if __name__ == "__main__":
    sys.argv = [sys.argv[0], "grade", *sys.argv[1:]]
    sys.exit(rc.main())
