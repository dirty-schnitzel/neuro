"""Letter h: are the legs of a mob's walk whole numbers of its move animation? python tools/sim/h_quant.py -> per kind the move / stand cycle
(client) and the lengths of whole legs (turn to turn), after a hit (off our floor and on it) and never hit."""
import collections, json
import numpy as np
from h_lib import ROOT, idle, load
from h_segs import MAIN, NAMES, allsegs, make
from h_turns import legs, overs


def cyc(k, a):
    j = json.loads((ROOT / f"assets/mcw/mobs/{k}/mob.json").read_text(encoding="utf-8"))
    f = j["framebooks"].get(a) if isinstance(j.get("framebooks"), dict) else None
    return f, j["frames"].get(a)


if __name__ == "__main__":
    idle()
    S = allsegs()
    for k in (19, 21, 29, 6, 11, 23, 9, 7):
        L = collections.defaultdict(list)
        for s in S:
            if s.kind != k:
                continue
            q = legs(s)
            for a, b, w in q[1:-1]:
                L["on" if s.same[a:b].all() else "off", "walk" if w else "stand"].append(s.tau[b] - s.tau[a])
            for o in overs(s):
                if o[2]:
                    L["over", "lag"].append(o[0])
        print(NAMES[k], str(cyc(k, "move"))[:700])
        for z, v in L.items():
            print("  ", z, len(v), np.round(np.sort(v), 2).tolist()[:70])
