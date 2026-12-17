"""WHERE THE TOUCH IS (question 3's side issue): how deep inside a tracked mob's stand body box our feet were when
the game counted a touch (damage_hits_purple.py's hit / MISS events, deduplicated as damage_hits_events.py does),
against the tracked overlaps it did NOT count (>= 1.6 s after the last counted touch, no touch within 0.15 s).

DEPTH at a touch = over the frames [t - 0.1, t], the largest damage_hits_touch.py depth of any overlapping mob
(px inside the box from its nearer edge); a touch with no overlapping mob gets the smallest body GAP instead, as a
negative depth (-gap; our feet's y within 60 px). Also the same with our feet's x against the mob's feet x
(|dx|, centre distance).

    python tools/brain/damage_hits_depth.py      -> printed; OUT/depth.txt
"""
import glob
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import damage_hits_lib as L  # noqa: E402
import damage_hits_touch as TT  # noqa: E402
import damage_hits_events as E  # noqa: E402

OUTL = []


def pr(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUTL.append(s)


def main():
    hp = E.newest("hits*.json")
    d = json.loads(hp.read_text(encoding="utf-8"))
    tdepth, sdepth, tdx, sdx, kinds = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for meta in d["sources"]:
        nm = meta["src"]
        P = E.purple(nm)
        if P is None:
            continue
        g = TT.grp(nm)
        s = L.source(nm)
        ev = E.dedupe(s, sorted(P["events"], key=lambda e: e["t"]))
        cm = [e for e in ev if e["kind"] in ("hit", "miss")]
        ct = [e["t"] for e in cm]
        fr = TT.scan(s, ct)
        ft = np.array([f[0] for f in fr]) if fr else np.zeros(0)
        for e in cm:
            a, b = np.searchsorted(ft, e["t"] - 0.1), np.searchsorted(ft, e["t"] + 1e-6)
            if b > a:
                k = max(range(a, b), key=lambda j: fr[j][4])
                tdepth[g].append(fr[k][4])
                tdx[g].append(abs(fr[k][8] - fr[k][9]))
                kinds[g].append(fr[k][2])
            else:
                tc = L.toucher(s, e["t"], look=0.1)
                tdepth[g].append(-tc[0] if tc else None)
        for f, t in zip(fr, ft):
            import bisect
            j = bisect.bisect_right(ct, t) - 1
            since = t - ct[j] if j >= 0 else 99.0
            nxt = ct[j + 1] - t if j + 1 < len(ct) else 99.0
            if since >= 1.6 and nxt > 0.15:
                sdepth[g].append(f[4])
                sdx[g].append(abs(f[8] - f[9]))
    for g in ("user JJ2", "user BZ", "bot"):
        td = [x for x in tdepth[g] if x is not None]
        pr(f"{g:8} at a counted touch: depth {L.q(td)}; no overlapping mob (-gap) {sorted(x for x in td if x < 0)[:12]}; "
           f"none near {sum(1 for x in tdepth[g] if x is None)}")
        pr(f"{'':8} at a counted touch: |our x - mob x| {L.q(tdx[g])}")
        pr(f"{'':8} overlaps not counted:  depth {L.q(sdepth[g])};  |dx| {L.q(sdx[g])}")
        h1 = np.histogram([x for x in td if x >= 0], bins=[0, 5, 10, 15, 20, 25, 32])[0]
        h2 = np.histogram(sdepth[g], bins=[0, 5, 10, 15, 20, 25, 32])[0]
        pr(f"{'':8} depth bins 0-5-10-15-20-25-32: touches {h1.tolist()}  not counted (frames) {h2.tolist()}")
    out = L.out_path("depth.txt")
    out.write_text("\n".join(OUTL), encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
