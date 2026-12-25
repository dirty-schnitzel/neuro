"""Simulator plan, measurement C, part 2 on Ant Tunnel IV (K4): how many deaths a minute OUT OF VIEW would the world need to give the live mobs in view that were there?
c_supply.py's run (cap 33, our kills and the seen foreign deaths imposed) + `rate` deaths a minute of mobs drawn at random among those outside the recorded picture.

    python tools/sim/c_unseen.py      -> c/unseen_K4.json; also the share of the map's spawn points in the picture and the births seen in it"""
import collections
import json
import random

import numpy as np

import c_supply as C
import c_windows as W

tape = W.Tape("K4")
w = W.World("K4", tape.map_id)
by = collections.defaultdict(list)
for v in tape.tr.values():
    for q in range(int(v.t0), int(v.t1) + 1):
        by[q].append(v)
tape.alive = lambda t: by.get(int(t), ())
base = []
for v in tape.tr.values():
    if v.died is not None:
        q = min(int(np.searchsorted(v.f, np.searchsorted(tape.T, v.died))), len(v.f) - 1)
        base.append(dict(id=v.id, td=v.died, x=float(v.x[q]), y=float(v.y[q]), kind=v.kind, ours=v.id not in tape.foreign))
g = w.graph
cam = tape.cp.cam[::30]
cam = cam[np.isfinite(cam[:, 0])]
inv = np.mean([np.mean((g.spawn_x >= a) & (g.spawn_x < a + 1366) & (g.spawn_y - 20 >= b) & (g.spawn_y - 20 < b + 700)) for a, b in cam])
faded = [e for e in tape.cp.events if e.get("ev") == "mob_new"]
print("spawn points", len(g.spawn_x), "share in the picture, mean over the looks", round(float(inv), 3), "how tracks begin", collections.Counter(e.get("how") for e in faded))
step = C.W.Floors._mobs_step
out = {}
for rate in (0, 20, 40, 80, 160):
    rows = []
    for seed in range(4):
        rng = random.Random(seed)
        tape.dies = sorted(base, key=lambda e: e["td"])
        st = dict(next=float(tape.T[0]))

        def more(self, t, dt):
            step(self, t, dt)
            if rate and t >= st["next"]:
                st["next"] = t + rng.expovariate(rate / 60)
                c = tape.cp.cam[min(int(np.searchsorted(tape.T, t)), len(tape.T) - 1)]
                z = [m for m in self.mobs if not (c[0] <= m["x"] < c[0] + 1366 and c[1] <= m["y"] < c[1] + 700)]
                if z:
                    m = rng.choice(z)
                    self.mobs = [q for q in self.mobs if q is not m]
                    self.deaths_since += 1
        C.W.Floors._mobs_step = more
        L, N, _, _ = C.run(tape, w, 33, seed, True)
        rows.append(C.summary(L, N))
    out[rate] = {k: round(float(np.mean([r[k] for r in rows])), 3) for k in ("view", "band", "near_200", "none_in_view")}
    print(rate, out[rate], flush=True)
(W.OUT / "unseen_K4.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
