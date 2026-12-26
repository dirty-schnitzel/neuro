"""PLAN-movement MV-4, measurement C, part 2: mv_s2_stay's moments (after a cast that hit, a live mob left on our level) of every
capture, N5 with them, kept on disk; and THE LOGIT ALONE (form d) with N5 in the fit: the staying share predicted and real, the capture's family
left out; the strength of the toughness input with and without N5.

    python tools/brain/mv4_c_moments.py      -> mv4/c/moments.pkl, stay_alone.json
"""
import ctypes
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mv_s2_kinds as SK  # noqa: E402
import mv_s2_rule as RU  # noqa: E402
import mv_s2_stay as ST  # noqa: E402
import mv_s2_tables as TB  # noqa: E402

OUT = Path(r"F:\dev\maple-corpus\work\movement-plan\mv4\c")
S = ["REF", "K1", "K2", "K3", "K4", "M1", "M2", "M3", "JJ2", "N5"]


def main():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    f = OUT / "moments.pkl"
    if f.exists():
        D = pickle.loads(f.read_bytes())
    else:
        D = {s: ST.moments(s) for s in S}
        D["K4"] = [r for r in D["K4"] if r["floor"] in TB.KEEP["K4"]]
        f.write_bytes(pickle.dumps(D))
    out = {}
    for what in ((), ("kmax",), ("kmax", "lives")):
        for g in S:
            tr = [r for z in S if RU.FAMILY[z] != RU.FAMILY[g] for r in D[z]]
            w = np.array([1 / np.sqrt(len(D[r["s"]])) for r in tr])
            b = ST.fit(ST.X(tr, what), np.array([r["y"] for r in tr], float), w)
            y = np.array([r["y"] for r in D[g]])
            p = ST.prob(ST.X(D[g], what), b)
            out[f"{'+'.join(what) or 'geo'} {g}"] = r = dict(n=len(y), real=round(100 * y.mean(), 1), ci=SK.ci(y, [q["blk"] for q in D[g]]), pred=round(100 * p.mean(), 1),
                                                         loss=round(ST.loss(p, y), 3), bare=round(ST.loss(np.full(len(y), y.mean()), y), 3), b=np.round(b, 2).tolist())
            print(what, g, r)
        A = [r for s in S for r in D[s]]
        w = np.array([1 / np.sqrt(len(D[r["s"]])) for r in A])
        out[f"{'+'.join(what) or 'geo'} all"] = b = np.round(ST.fit(ST.X(A, what), np.array([r["y"] for r in A], float), w), 3).tolist()
        print("ALL", what, b)
    (OUT / "stay_alone.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
