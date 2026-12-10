"""Amendment, the shot: a first look at a capture's data (event kinds, mob states and kinds, the HP meter's presence,
the MP falls). Helper of amend_shot.py.

    python tools/brain/amend_shot_probe.py CAP
"""
import collections
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capload import Cap  # noqa: E402

cp = Cap(sys.argv[1])
print(cp.cap, "frames", cp.n, "dur", round(cp.dur / 60, 1), "map", cp.stay.get("map"))
ev = collections.Counter(e.get("kind") or e.get("type") or str(sorted(e))[:40] for e in cp.events)
print("events", ev.most_common(20))
ex = [e for e in cp.events if (e.get("kind") or e.get("type")) == "mob_died"][:3]
print("mob_died sample", ex)
st = collections.Counter()
kinds = collections.Counter()
hpn = 0
tot = 0
for i in range(0, cp.n, 10):
    for m in cp.mobs[i]:
        st[m[5]] += 1
        kinds[m[1]] += 1
        tot += 1
        hpn += m[6] is not None
print("states", st.most_common())
print("kinds", kinds.most_common())
print("hp present", hpn, "of", tot)
mp = [v for v in cp.mp if v is not None]
d = collections.Counter()
for a, b in zip(cp.mp, cp.mp[1:]):
    if a is not None and b is not None and b < a:
        d[a - b] += 1
print("MP falls by size", d.most_common(15))
print("mp_max", collections.Counter(cp.mp_max).most_common(3), "hp_max", collections.Counter(cp.hp_max).most_common(3))
print("keys", collections.Counter(e["key"] for e in cp.keys if e["down"]).most_common(20))
print("place", collections.Counter(cp.place.tolist()))
