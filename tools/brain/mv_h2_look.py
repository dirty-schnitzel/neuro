"""PLAN-movement, measurement H, wave 2: look at the cases of a detector on a card capture, as mv_h_look.py's text
strips, on mv_h2_features.py's streams (the cast times put right).

    python tools/brain/mv_h2_look.py K1 KIND [N] [SEED]     KIND: react | go | lrl_k | nowalk | hesit | pause | kill | jump
(after mv_h2_features.py on that capture)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_features as F  # noqa: E402
import mv_h_look as K  # noqa: E402
import mv_h2_features as M  # noqa: E402


def main():
    name, kind = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    s = M.stream(name, [name] if name not in M.CLAWS else [], True)
    c = F.events(s)[kind]
    if kind == "nowalk":
        c = [e for e in c if e[1] >= 1.0]
    print(f"{name} {kind}: {len(c)} cases")
    for j in sorted(rng.permutation(len(c))[:n]):
        i = int(c[j][0])
        print(f"-- t {s.t[i]:.2f} floor {s.node[i]} {c[j][1:4]}")
        K.strip(s, i, 1.2, 2.0)


if __name__ == "__main__":
    main()
