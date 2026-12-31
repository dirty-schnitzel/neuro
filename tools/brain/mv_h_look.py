"""PLAN-movement, measurement H: LOOK AT THE CASES a detector of mv_h_features.py found - each as a text strip, one
column per 0.1 s: the keys (L R U D), the place (s a r), x and y against the event, the distance to the nearest mob on
our level.

    python tools/brain/mv_h_look.py STREAM KIND [N] [SEED]    KIND: ropefail | ropeok | hesit | pause | react | go | kill |
                                                              jump | lrl | extra | backtrack | takeoff
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_h_lib as H  # noqa: E402
import mv_h_features as F  # noqa: E402


def strip(s, i, a=1.0, b=2.5):
    g = range(max(0, i - int(a / H.DT)), min(len(s.t), i + int(b / H.DT)), 2)
    key = lambda q: "".join(k if m[q] else "" for k, m in zip("LRUD", (s.L, s.R, s.U, s.D))) or "."  # noqa: E731
    f = lambda v: "   ?" if np.isnan(v) else f"{v:4.0f}"  # noqa: E731
    at = {int(np.searchsorted(s.t, t)) for t in s.atk}
    kt = {int(np.searchsorted(s.t, t)) for t in s.kt}
    ev = lambda q: ("A" if q in at or q + 1 in at else "") + ("K" if q in kt or q + 1 in kt else "")  # noqa: E731
    print("   ev   " + " ".join(f"{('|' if q <= i < q + 2 else '') + ev(q):>4s}" for q in g))
    print("   key  " + " ".join(f"{key(q):>4s}" for q in g))
    print("   plc  " + " ".join(f"{s.place[q]:>4s}" for q in g))
    print("   dx   " + " ".join(f(s.x[q] - s.x[i]) for q in g))
    print("   dy   " + " ".join(f(s.y[q] - s.y[i]) for q in g))
    print("   mob  " + " ".join(f(s.mdx[q]) if abs(s.mdx[q]) < 9999 else "   -" for q in g))


def main():
    name, kind = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    s = H.load(name)
    E = F.events(s)
    if kind.startswith("rope"):
        c = [(e["i"], f"rope {e['r']} at dx {-e['dx']:.0f}") for e in F.rope_tries(s) if e["ok"] == (kind == "ropeok")]
    else:
        k = {"hesit": "hesit", "pause": "pause", "react": "react", "go": "go", "kill": "kill", "jump": "jump", "lrl": "lrl_k",
             "extra": "kill", "backtrack": "visit"}[kind]
        c = [(e[0], str(e[1:4])) for e in E[k] if kind not in ("extra", "backtrack")
             or (kind == "extra" and e[3] > 0) or (kind == "backtrack" and e[2])]
    print(f"{name} {kind}: {len(c)} cases")
    for j in sorted(rng.permutation(len(c))[:n]):
        i, txt = c[j]
        print(f"-- t {s.t[i]:.2f} floor {s.node[i]} {txt}")
        strip(s, int(i))


if __name__ == "__main__":
    main()
